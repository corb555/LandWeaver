"""Read-only LandWeaver noise-profile preview workspace.

Profiles are loaded from the saved render configuration. The exact production
noise generator runs in a worker thread, without the render daemon or shared
memory; the resulting image is shown in the Render tab's ImageArea widget.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from geo_framework.workspace_tab import WorkspaceTab
import numpy as np
import rasterio
from rasterio.transform import from_origin
from PySide6.QtCore import QThread, Signal, Slot, Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel,
    QSizePolicy, QVBoxLayout, QWidget,
)

from geo_framework.status_service import ConsoleService, MessageSeverity, StatusService
from geo_framework.yaml_util.yaml_reader import ConfigLoader
from landweaver.helper.image_area import ImageArea, ImageState
from landweaverserver.contract.schema import RENDER_SCHEMA
from landweaverserver.render.noise_library import (
    DEFAULT_NOISE_SEED, NoiseParams, generate_noise_profile,
)


NOISE_CENTER = 0.5
GRAYSCALE_MAX = 255


@dataclass(frozen=True, slots=True)
class NoiseCacheEntry:
    """Retain a temporary raster and the exact parameters used to generate it."""

    params: NoiseParams
    path: Path


class NoiseGenerationWorker(QThread):
    """Generate one production noise field without blocking the Qt event loop."""

    generated = Signal(object)
    failed = Signal(str)

    def __init__(self, params: NoiseParams, parent: QWidget | None = None) -> None:
        """Create a worker with the complete immutable generation parameters.

        Args:
            params: Parameters used to generate the production noise field.
            parent: Qt parent for lifetime management.
        """
        super().__init__(parent)
        self._params = params

    def run(self) -> None:
        """Generate and deliver the field, reporting failures via Qt signals."""
        try:
            result = generate_noise_profile(self._params)
            self.generated.emit(result)
        except Exception as exc:
            self.failed.emit(f"Noise generation failed: {exc}")


def write_noise_preview(noise: np.ndarray, path: Path) -> None:
    """Write a native-resolution display raster for the shared image viewer.

    The fixed [-0.5, +0.5] display interval preserves contrast differences
    between profiles. RGB bands contain identical grayscale values; the
    raster uses local pixel coordinates, not a geographic CRS.

    Args:
        noise: Finite, nonempty two-dimensional production noise field.
        path: Destination TIFF in the tab's private temporary directory.

    Raises:
        ValueError: If the noise array is invalid.
        rasterio.errors.RasterioError: If the preview cannot be written.
    """
    values = np.asarray(noise)
    if values.ndim != 2 or not all(values.shape) or not np.isfinite(values).all():
        raise ValueError("Noise must be a nonempty, finite two-dimensional array.")
    gray = np.ascontiguousarray(
        np.clip((values + NOISE_CENTER) * GRAYSCALE_MAX, 0, GRAYSCALE_MAX).astype(np.uint8)
    )
    height, width = gray.shape
    with rasterio.open(
        path, "w", driver="GTiff", width=width, height=height,
        count=3, dtype=gray.dtype, photometric="RGB", compress="deflate",
        transform=from_origin(0, height, 1, 1),
    ) as dataset:
        for band in dataset.indexes:
            dataset.write(gray, band)


class NoiseTab(WorkspaceTab):
    """Display production noise profiles from the saved LandWeaver render YAML.

    This tab intentionally offers no YAML editor. The Render tab remains the
    sole configuration editor, and the noise profiles reload on tab activation.
    """

    def __init__(
        self,
        config_path: str | Path,
        *,
        console_service: ConsoleService | None = None,
        status_service: StatusService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Initialize the read-only noise preview workspace.

        Args:
            config_path: Path to the saved ``render.yml``.
            console_service: Optional shared application console.
            status_service: Optional shared application status publisher.
            parent: Optional Qt parent widget.
        """
        super().__init__(parent)
        self._config_path = Path(config_path).expanduser()
        self._console = console_service
        self._status = status_service
        self._profiles: dict[str, NoiseParams] = {}
        self._descriptions: dict[str, str] = {}
        self._worker: NoiseGenerationWorker | None = None
        self._cache: dict[str, NoiseCacheEntry] = {}
        self._preview_directory = TemporaryDirectory(prefix="landweaver-noise-")
        self._active_name: str | None = None
        self._active_params: NoiseParams | None = None

        self.profile_combo = QComboBox(self)
        self.profile_combo.currentTextChanged.connect(self._on_selection_changed)
        self.description_label = QLabel(self)
        self.description_label.setWordWrap(True)
        self.description_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        actions = QWidget(self)
        action_layout = QHBoxLayout(actions)
        action_layout.setContentsMargins(8, 6, 8, 6)
        action_layout.addWidget(QLabel("Noise:", actions))
        action_layout.addWidget(self.profile_combo)
        action_layout.addStretch(1)

        self.image_area = ImageArea()
        self.image_area.setFrameShape(QFrame.Shape.NoFrame)
        self.image_area.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(actions)

        layout.addWidget(self.description_label)
        layout.addWidget(self.image_area, 1)

        self.refresh_profiles()

    def has_unsaved_changes(self) -> bool:
        """Report that a preview-only tab never contains unsaved settings."""
        return False

    def save_if_dirty(self) -> bool:
        """Satisfy GeoMainWindow's workspace lifecycle protocol."""
        return True

    def showEvent(self, event) -> None:
        """Reload the saved file on activation, preserving the selected name."""
        super().showEvent(event)
        if self.refresh_profiles():
            self._show_selected()

    def refresh_profiles(self) -> bool:
        """Read and validate the latest saved render YAML and noise profiles."""
        selected = self.profile_combo.currentText()
        try:
            config = ConfigLoader(schema=RENDER_SCHEMA).read(self._config_path, normalize=True)
            raw_profiles = config.get("noise_profiles", {})
            if not isinstance(raw_profiles, dict):
                raise ValueError("'noise_profiles' must be a mapping.")
            seed = int(config.get("seed", DEFAULT_NOISE_SEED))
            profiles: dict[str, NoiseParams] = {}
            descriptions: dict[str, str] = {}
            for name, settings in raw_profiles.items():
                if not isinstance(settings, dict):
                    raise ValueError(f"Noise profile '{name}' must be a mapping.")
                if settings.get("hidden", False):
                    continue
                try:
                    profiles[str(name)] = NoiseParams.from_profile(settings, base_seed=seed)
                except (TypeError, ValueError, KeyError) as exc:
                    raise ValueError(f"Noise profile '{name}': {exc}") from exc
                descriptions[str(name)] = str(settings.get("desc", ""))
        except Exception as exc:
            # The saved configuration may be invalid while the Render editor is
            # in recovery mode. Keep existing choices and explain the problem.
            self._clear_preview()
            self._report_error(f"Cannot load noise profiles from '{self._config_path}': {exc}")
            return False

        self._profiles = profiles
        self._descriptions = descriptions
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItems(list(profiles))
        if selected in profiles:
            self.profile_combo.setCurrentText(selected)
        self.profile_combo.blockSignals(False)
        self._update_description(self.profile_combo.currentText())
        return True

    @Slot(str)
    def _update_description(self, name: str) -> None:
        """Show the selected profile's YAML description."""
        desc = (self._descriptions.get(name) or "").strip()
        self.description_label.setText(desc or "No noise profiles")
        self.description_label.setIndent(12)

    @Slot(str)
    def _on_selection_changed(self, name: str) -> None:
        """Update the description and preview when the selected profile changes."""
        self._update_description(name)
        self._show_selected()

    def _clear_preview(self) -> None:
        """Remove an image that does not represent the current selection."""
        self.image_area.clear_image()

    def _show_selected(self) -> None:
        """Display a fresh cached preview or schedule its generation."""
        name = self.profile_combo.currentText()
        params = self._profiles.get(name)
        if params is None:
            self._clear_preview()
            return

        cached = self._cache.get(name)
        if cached is not None and cached.params == params and cached.path.is_file():
            try:
                self.image_area.set_raster(cached.path, ImageState.PREVIEW)
            except (OSError, ValueError, rasterio.errors.RasterioError) as exc:
                self._report_error(f"Cannot open cached noise '{name}': {exc}")
            else:
                self._publish(f"Loaded cached noise '{name}'", MessageSeverity.INFO)
                return

        self._clear_preview()
        if self._worker is not None:
            # Generation is serialized. Completion rechecks the *latest*
            # selection, so a queued older selection never replaces it.
            return

        self._active_name = name
        self._active_params = params
        self._publish(f"Generating noise '{name}'…", MessageSeverity.INFO)
        worker = NoiseGenerationWorker(params, self)
        self._worker = worker
        worker.generated.connect(self._on_generated)
        worker.failed.connect(self._report_error)
        worker.finished.connect(self._on_finished)
        worker.start()

    @Slot(object)
    def _on_generated(self, noise: np.ndarray) -> None:
        """Cache the completed preview and display it only if still selected."""
        try:
            name, params = self._active_name, self._active_params
            if name is None or params is None:
                raise RuntimeError("Noise generation completed without active parameters")
            path = Path(self._preview_directory.name) / f"{uuid4().hex}.tif"
            write_noise_preview(noise, path)
            previous = self._cache.get(name)
            self._cache[name] = NoiseCacheEntry(params=params, path=path)
            if self.profile_combo.currentText() == name and self._profiles.get(name) == params:
                self.image_area.set_raster(path, ImageState.PREVIEW)
                self._publish(f"Generated noise '{name}'", MessageSeverity.SUCCESS)
            if previous is not None:
                previous.path.unlink(missing_ok=True)
        except (OSError, ValueError, RuntimeError, rasterio.errors.RasterioError) as exc:
            self._report_error(f"Noise preview failed: {exc}")

    @Slot()
    def _on_finished(self) -> None:
        """Finalize generation and honor the most recently selected profile."""
        worker = self._worker
        completed_name, completed_params = self._active_name, self._active_params
        self._worker = None
        self._active_name = None
        self._active_params = None
        if worker is not None:
            worker.deleteLater()

        name = self.profile_combo.currentText()
        params = self._profiles.get(name)
        # Do not automatically retry a failed generation for the same request.
        # Switching profiles or re-entering the tab can initiate a retry.
        if params is not None and (name != completed_name or params != completed_params):
            self._show_selected()

    def _publish(self, message: str, severity: MessageSeverity) -> None:
        """Publish one noise status notification through application services."""
        if self._console is not None:
            self._console.log("Noise", message, severity)
        if self._status is not None:
            self._status.publish("Noise", message, severity)

    def _report_error(self, message: str) -> None:
        """Surface noise configuration or generation failures."""
        self._publish(message, MessageSeverity.ERROR)
