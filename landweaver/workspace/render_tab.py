from __future__ import annotations

import json
from dataclasses import replace
import logging
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from landweaver.helper.photo_finish_settings import PhotoFinishSettings

from geo_framework.status_service import MessageSeverity, ConsoleService, StatusService
from landweaver.application.preview_rotation import PreviewRotation
from PySide6.QtCore import QSettings, Signal, Slot, QTimer, QSignalBlocker
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QWidget,
                               QProgressBar, QComboBox, QSizePolicy, QVBoxLayout,
                               QPushButton, QFrame, QMenu, )

from landweaver.application.preview_bookmarks import PreviewBookmarks
from landweaver.configuration.bookmark_dialog import project_bookmark_manager
from landweaver.helper.preview_reference import resolve_preview_reference
from landweaver.helper.manifest_refresh import get_manifest
from landweaverserver.render.render_config import RenderConfig
from landweaver.helper.preview_settings import DEFAULT_PREVIEW_SIZE, PREVIEW_SIZE_OPTIONS
from rasterio.errors import RasterioError
from pyproj.exceptions import ProjError
from landweaver.lw_client.render_client import RenderClient, RenderClientEvent
from geo_framework.yaml_util.yaml_reader import ConfigError
from landweaverserver.common.yml_reader import ConfigError as ServerConfigError
from landweaverserver.contract.protocol import RenderRequest, ReportRequest
from landweaver.helper.image_area import ImageArea, ImageState
from landweaver.helper.inspect_point import inspect_sources_at_latlon
from landweaver.helper.raster_point import (
    image_pixel_to_latlon, geographic_to_fractional, target_in_preview,
)
from landweaver.helper.job_eta import JobEta
from geo_framework.collapsible_panel import CollapsiblePanel
from geo_framework.stylesheet import STYLE_COLORS
from geo_framework.config_workspace_tab import ConfigWorkspaceTab
from geo_framework.documentation_viewer import DocumentationViewer
from geo_framework.catalog_provider import CatalogProvider
from landweaver.workspace.render_report_html import generate_render_html
from landweaver.workspace.render_settings_panel import RenderSettingsPanel
from landweaver.workspace.photo_finish_settings_panel import (
    PHOTO_FINISH_FILENAME, PhotoFinishSettingsPanel, ensure_photo_finish_config,
)



# Extra logical pixels for popup checkmarks, arrows, borders, and style padding.
COMBO_CONTENT_PADDING_PX = 64
RENDER_ACTION_BAR_HEIGHT = 64
RENDER_ACTION_BAR_MARGINS = (5, 10, 5, 10)
RENDER_ACTION_BAR_SPACING = 8
WORKSPACE_FORM = "form"
WORKSPACE_YAML = "yaml"
WORKSPACE_TUNING = "photo_finish"
WORKSPACE_MODES = (("Form View", WORKSPACE_FORM), ("YAML View", WORKSPACE_YAML),
                   ("Tuning", WORKSPACE_TUNING))


def fit_combo_contents(combo: QComboBox) -> None:
    """Reserve width for item text and decoration in the control and popup.

    Call after populating or replacing items so saved marker names and region
    names determine the required width.

    Args:
        combo: Combo box whose items have been populated.
    """
    combo.ensurePolished()
    view = combo.view()
    view.ensurePolished()
    metrics = (combo.fontMetrics(), view.fontMetrics())
    text_width = max(
        (metric.horizontalAdvance(combo.itemText(index))
         for index in range(combo.count()) for metric in metrics),
        default=0,
    )
    content_width = text_width + COMBO_CONTENT_PADDING_PX
    combo.setMinimumWidth(max(combo.sizeHint().width(), content_width))
    view.setMinimumWidth(content_width)

def add_labeled_field(
        parent_layout: QHBoxLayout, label_text: str, widget: QWidget, ) -> None:
    """Add a label + field pair to a horizontal layout."""
    parent_layout.addWidget(QLabel(label_text))
    parent_layout.addWidget(widget)


SOCKET_NAME = "/tmp/land_weaver.sock"

LOGGER = logging.getLogger(__name__)

MILLISECONDS_PER_SECOND = 1000.0
PREVIEW_LOAD_DELAY_MS = 50
STATUS_MESSAGE_DURATION_MS = 5000
RENDER_LOCK_MESSAGE = "Rendering in progress — editing and saving are disabled."
PREVIEW_TIMEOUT_MS = 60_000
PIXEL_TRACE_FILENAME = "pixel_trace.json"

class RenderTab(ConfigWorkspaceTab):
    """Tab for editting settings, rendering and previewing  TIFF rasters."""

    inspection_ready = Signal(object)
    trace_results_changed = Signal(object)

    PREVIEW_MIN_HEIGHT = 10

    def __init__(
            self, config_path, config_error=None, *, render_enabled: bool = True,
            orchestrator: Optional[object] = None,
            parent: Optional[QWidget] = None,
            console_service: ConsoleService | None = None,
            status_service: StatusService | None = None,
            preview_output_directory: str | Path | None = None,
            pipeline_path: str | Path | None = None,
    ) -> None:
        """Initialize the render workspace.

        Args:
            config_path: Render configuration file.
            config_error: Optional configuration error discovered during startup.
            render_enabled: Whether this workspace may activate rendering.
            orchestrator: Optional UI orchestrator used by RenderSettingsPanel.
            parent: Optional parent widget.
        """
        # The generic workspace owns the editor/output splitter and tab lifecycle.
        # Construct the render-specific YAML editor before handing it to the base.
        settings_panel = RenderSettingsPanel(
            config_path, config_error, orchestrator=orchestrator,
        )
        super().__init__(settings_panel=settings_panel, parent=parent)
        self.render_settings_panel = settings_panel
        self.photo_finish_settings_panel: PhotoFinishSettingsPanel | None = None
        self._active_config_editor = "render"
        self._editor_selectors: dict[str, QComboBox] = {}
        self._install_editor_selector(settings_panel, "render")
        self._install_docs_placeholder(settings_panel)

        self._console = console_service
        self._status = status_service
        self._external_issues = None
        self._config_path = config_path
        self._pipeline_path = Path(pipeline_path).resolve() if pipeline_path is not None else None
        self._profile_settings: QSettings | None = None
        self._profile_preference_key: str | None = None
        self._preview_size_key: str | None = None
        self._config_error = config_error
        self._orchestrator = orchestrator
        self._render_enabled = bool(render_enabled)
        self._render_active = False
        self._render_busy = False
        self._active_request_id: str | None = None
        self._preview_timeout = QTimer(self)
        self._preview_timeout.setSingleShot(True)
        self._preview_timeout.timeout.connect(self._on_preview_timeout)

        self.image_panel = None
        self.image_area: ImageArea | None = None
        self._photo_finish_apply_button: QPushButton | None = None
        self.render_panel = None
        self.render_client = None
        self.eta_estimator = None
        self.process = None
        self.output_fname = None
        self._pending_image_state: ImageState | None = None
        self._pending_profile: str | None = None
        self._displayed_image_state: ImageState | None = None
        self._displayed_output_path: Path | None = None
        self._displayed_profile: str | None = None
        # Caller supplies the renderer's established output directory; never infer it.
        self._preview_output_directory = (
            Path(preview_output_directory).expanduser().resolve()
            if preview_output_directory is not None else None
        )
        self._preview_rotation: PreviewRotation | None = None
        self._trace_target: tuple[float, float] | None = None
        self.trace_results: dict | None = None
        self.trace_result_request_id: str | None = None
        self._pending_trace = False

    def _install_docs_placeholder(self, panel: QWidget) -> None:
        """Install the HTML report generator in the existing Docs tab."""
        container = QWidget(panel)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        self._docs_generate_button = QPushButton("Generate Render Report", container)
        self._docs_generate_button.clicked.connect(self._on_generate_report)
        layout.addWidget(self._docs_generate_button)

        self._docs_viewer = DocumentationViewer(container)
        self._docs_viewer.show_message("Choose Generate Render Report to document the current render configuration.")
        layout.addWidget(self._docs_viewer, 1)
        panel.set_docs_widget(container)

    @Slot()
    def _on_generate_report(self) -> None:
        """Request the structural JSON for client-side HTML presentation."""
        if self._render_busy:
            self._docs_viewer.show_message("Complete the current render before requesting a report.")
            return
        if not self.save_if_dirty():
            return
        if self.render_client is None or not self.render_client.start_render_daemon():
            self._docs_viewer.show_message("The render server is unavailable.")
            return

        config_path = Path(self._config_path).expanduser().resolve()
        try:
            request = ReportRequest(config_file=config_path.name,
                                    config_dir=str(config_path.parent))
        except ValueError as exc:
            self._docs_viewer.show_message(f"Cannot request report: {exc}")
            return
        if not self.render_client.request_report(params=request):
            self._docs_viewer.show_message("Unable to submit report request.")
            return
        self._docs_generate_button.setEnabled(False)
        self._docs_viewer.show_message("Report requested…")

    @Slot(str, object)
    def _on_report_received(self, request_id: str, report: object) -> None:
        """Present a correlated structural report as standalone HTML.

        Args:
            request_id: Correlated server request identifier.
            report: JSON-compatible structural report dictionary.
        """
        self._docs_generate_button.setEnabled(True)
        try:
            provider = CatalogProvider.from_packages(
                {"LandWeaverServer": "landweaverserver"}
            )
        except (OSError, ValueError) as exc:
            # Documentation is optional. The structural report remains useful
            # even when the installed server package lacks its help catalog.
            self.info_message(f"Render documentation unavailable: {exc}")
            provider = None
        try:
            html = generate_render_html(report, documentation_provider=provider)
        except (TypeError, ValueError) as exc:
            self._docs_viewer.show_message(f"Cannot format render report: {exc}")
            self.warning_message(f"Report {request_id} formatting failed: {exc}")
            return
        self._docs_viewer.show_html(html)
        self.status_message(f"Report {request_id} received", STATUS_MESSAGE_DURATION_MS)

    @Slot(str, str)
    def _on_report_failed(self, request_id: str, message: str) -> None:
        """Show a transport/request failure without altering render state."""
        self._docs_generate_button.setEnabled(True)
        self._docs_viewer.show_message(f"Report request failed: {message}")
        self.warning_message(f"Report request {request_id or '(local)'} failed: {message}")

    def _install_editor_selector(self, panel: QWidget, editor_name: str) -> None:
        """Install the workspace mode selector in the existing editor toolbar.

        The selector belongs to RenderTab, not to the GeoFramework editor.
        Each editor retains its own document, validation, and history state.

        Args:
            panel: An existing YAML settings editor.
            editor_name: Logical editor identifier (``render`` or ``photo_finish``).
        """
        mode_selector = QComboBox(panel)
        mode_selector.setObjectName("renderConfigurationSelector")
        for label, mode in WORKSPACE_MODES:
            mode_selector.addItem(label, mode)
        selected = panel.editor_view if editor_name == "render" else WORKSPACE_TUNING
        mode_selector.setCurrentIndex(mode_selector.findData(selected))
        mode_selector.setToolTip("Choose Form View, YAML View, or image Tuning")
        if editor_name == "render":
            panel.editor_view_changed.connect(self._on_render_editor_view_changed)
        mode_selector.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        fit_combo_contents(mode_selector)

        if editor_name == "photo_finish":
            button = QPushButton("Apply", panel)
            button.setToolTip("Apply current settings to the displayed image without saving")
            button.clicked.connect(self._apply_photo_finish)
            self._photo_finish_apply_button = button
            panel.add_toolbar_action(button)
        panel.install_toolbar_view_selector(mode_selector)
        mode_selector.activated.connect(
            lambda _index, source=editor_name: self._on_editor_selected(source)
        )
        self._editor_selectors[editor_name] = mode_selector

    def _on_editor_selected(self, source: str) -> None:
        """Switch configuration editors using their existing save contract.

        Args:
            source: Identifier of the selector that initiated the switch.
        """
        selector = self._editor_selectors[source]
        mode = selector.currentData()
        if mode not in (WORKSPACE_FORM, WORKSPACE_YAML, WORKSPACE_TUNING):
            self._sync_editor_selectors()
            return
        previous = self._active_config_editor
        destination = "photo_finish" if mode == WORKSPACE_TUNING else "render"
        if self._render_busy:
            self._sync_editor_selectors()
            return
        if destination == previous:
            if destination == "render":
                self.render_settings_panel.request_editor_view(mode)
            self._sync_editor_selectors()
            return

        outgoing = self.settings_panel
        if not outgoing.save_if_dirty():
            self._sync_editor_selectors()
            return

        # GeoFramework's save-if-dirty contract allows Discard without
        # resetting the in-memory editor. Restore that saved baseline before
        # hiding it so discarded edits cannot reappear on the next switch.
        if outgoing.has_unsaved_changes():
            if outgoing.file_path is None or not outgoing._load_yaml(outgoing.file_path):
                self._sync_editor_selectors()
                return

        if destination == "photo_finish":
            try:
                if self.photo_finish_settings_panel is None:
                    config_path = Path(self._config_path).expanduser().resolve().with_name(
                        PHOTO_FINISH_FILENAME
                    )
                    if not config_path.exists():
                        ensure_photo_finish_config(config_path)
                    self.photo_finish_settings_panel = PhotoFinishSettingsPanel(config_path)
                    self._install_editor_selector(
                        self.photo_finish_settings_panel, "photo_finish"
                    )
                incoming = self.photo_finish_settings_panel
            except (OSError, ValueError, ConfigError) as exc:
                QMessageBox.warning(self, "Photo Finish", f"Cannot open Photo Finish: {exc}")
                self._sync_editor_selectors()
                return
        else:
            incoming = self.render_settings_panel

        self.set_settings_panel(incoming)
        self._active_config_editor = destination
        if destination == "render":
            incoming.request_editor_view(mode)
        self._sync_editor_selectors()
        self._set_editor_read_only(self._render_busy)

    def _update_photo_finish_button(self) -> None:
        """Enable Apply only when a completed raster is available."""
        if self._photo_finish_apply_button is not None:
            self._photo_finish_apply_button.setEnabled(
                not self._render_busy and self._displayed_output_path is not None
            )

    @Slot()
    def _apply_photo_finish(self) -> None:
        """Apply validated unsaved settings without saving or rendering.

        The viewer retains the last explicitly applied settings across raster
        loads. Editor changes alone never modify the displayed image.
        """
        panel = self.photo_finish_settings_panel
        if (self._render_busy or self.image_area is None or panel is None
                or self._displayed_output_path is None):
            LOGGER.error("Cannot apply Photo Finish: no displayed raster, editor unavailable, or render busy.")
            return
        try:
            candidate = panel.validated_candidate()
            settings = PhotoFinishSettings.from_mapping(candidate)
            if settings.enabled and (settings.shadows != 0 or settings.highlights != 0
                                     or settings.gamma != 1.0 or settings.sharpen != 0):
                raise ValueError("Pillow Photo Finish supports contrast and saturation only. Set shadows, "
                                 "highlights and sharpen to 0, and gamma to 1.0.")
            self.image_area.set_photo_finish(settings)
        except Exception as exc:
            LOGGER.exception("Cannot apply Photo Finish")
            QMessageBox.warning(self, "Photo Finish", f"Cannot apply Photo Finish: {exc}")
            self.warning_message(f"Photo Finish settings not applied: {exc}")
            return
        self.status_message("Photo Finish refresh requested", STATUS_MESSAGE_DURATION_MS)

    @Slot(str)
    def _on_render_editor_view_changed(self, _view: str) -> None:
        """Follow automatic fallback, recovery, and navigation view changes."""
        self._sync_editor_selectors()

    def _sync_editor_selectors(self) -> None:
        """Reflect the actual active workspace without recursive navigation."""
        selected = (WORKSPACE_TUNING if self._active_config_editor == "photo_finish"
                    else self.render_settings_panel.editor_view)
        for combo in self._editor_selectors.values():
            with QSignalBlocker(combo):
                combo.setCurrentIndex(combo.findData(selected))

    def _set_editor_read_only(self, busy: bool) -> None:
        """Apply the render lock to both independent configuration editors."""
        for panel in (self.render_settings_panel, self.photo_finish_settings_panel):
            if panel is not None:
                panel.set_read_only_mode(
                    busy, reason=RENDER_LOCK_MESSAGE if busy else None,
                )
        for selector in self._editor_selectors.values():
            selector.setEnabled(not busy)
        self._update_photo_finish_button()

    def has_unsaved_changes(self) -> bool:
        """Include edits from either configuration in the tab-leave contract."""
        return any(
            panel is not None and panel.has_unsaved_changes()
            for panel in (self.render_settings_panel, self.photo_finish_settings_panel)
        )

    def save_if_dirty(self) -> bool:
        """Resolve unsaved changes in both configurations before rendering/leaving."""
        for panel in (self.render_settings_panel, self.photo_finish_settings_panel):
            if panel is None:
                continue
            if not panel.save_if_dirty():
                return False
            if panel.has_unsaved_changes():
                if panel.file_path is None or not panel._load_yaml(panel.file_path):
                    return False
        return True

    @property
    def render_active(self) -> bool:
        """Return whether the workspace is operating in Edit + Render mode."""
        return self._render_active

    def enable_rendering(self, profiles: list[str], groups: list[str]) -> bool:
        """Activate Edit + Render mode when required dependencies are available.

        Rendering requires a valid render configuration, rendering to be enabled,
        and TargetProfiles containing at least one region.

        Returns:
            True when Edit + Render mode is active.
        """
        del groups

        if not self._render_enabled or self._config_error is not None:
            return False

        if not profiles:
            return False

        if not self._render_active:
            self._activate_render_mode()

        self._set_profiles(profiles)
        return True

    def _activate_render_mode(self) -> None:
        """Create rendering controls, image workspace, log, and RenderClient."""
        self.render_panel = self.create_action_panel()
        self.image_panel = self.create_image_panel()

        self.set_output_panel(self.image_panel)

        self.render_panel.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Maximum,
        )

        self.image_panel.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        self.set_action_panel(self.render_panel)

        self.btn_preview.clicked.connect(self.on_preview_clicked)
        self.btn_trace.clicked.connect(self.on_trace_clicked)
        self.render_settings_panel.file_saved.connect(self._update_trace_button)
        self.size_combo.currentIndexChanged.connect(self._update_trace_button)
        self.center_combo.currentIndexChanged.connect(self._update_trace_button)
        self.btn_render.clicked.connect(self.on_render_clicked)
        self.region_combo.currentTextChanged.connect(self._on_region_changed)
        self.region_combo.activated.connect(self._remember_active_profile)
        self.btn_manage_markers.clicked.connect(self._show_bookmark_dialog)

        self.image_area.image_position_selected.connect(self._on_image_position_selected)
        self.image_area.zoom_started.connect(self._on_image_zoom_started)
        self.image_area.zoom_finished.connect(self._on_image_zoom_finished)
        self.image_area.pan_started.connect(self._on_image_pan_started)
        self.image_area.pan_finished.connect(self._on_image_pan_finished)

        self.eta_estimator = JobEta()
        self.render_client = RenderClient(SOCKET_NAME, self)

        self.render_client.status_event.connect(self._on_render_client_status)
        self.render_client.message_event.connect(self._append_log)
        self.render_client.progress_received.connect(self._on_render_progress)
        self.render_client.job_finished.connect(self._on_render_finished)
        self.render_client.error_occurred.connect(self._on_render_error)
        self.render_client.report_received.connect(self._on_report_received)
        self.render_client.report_failed.connect(self._on_report_failed)

        self._render_active = True

        # Defer renderer startup until the Qt event loop begins so the window paints first.
        QTimer.singleShot(0, self.render_client.start_render_daemon)

    def _set_render_busy(self, busy: bool) -> None:
        """Protect the shared configuration during Preview and Full Render.

        Args:
            busy: Whether a submitted render is awaiting its terminal outcome.
        """
        self._render_busy = busy
        self._docs_generate_button.setEnabled(
            not busy and (self.render_client is None or
                          self.render_client.active_report_request_id is None)
        )
        self._set_editor_read_only(busy)
        self.btn_preview.setEnabled(not busy)
        self.btn_render.setEnabled(not busy)
        # Render parameters cannot be changed while a job is outstanding.
        for control in (self.region_combo, self.size_combo, self.center_combo, self.btn_manage_markers):
            control.setEnabled(not busy)
        self._update_trace_button()

    def _rollback_preview_rotation(self) -> None:
        """Restore the previous successful TIFF after a terminal preview failure."""
        rotation = self._preview_rotation
        self._preview_rotation = None
        if rotation is not None:
            try:
                rotation.rollback()
            except OSError as exc:
                self.error_message(f"Could not restore previous preview TIFF: {exc}")

    def _commit_preview_rotation(self) -> None:
        """Keep the previous fixed TIFF after a successful preview."""
        if self._preview_rotation is not None:
            self._preview_rotation.commit()
        self._preview_rotation = None

    def _finish_render_request(self) -> None:
        """Release the shared render lock after terminal success or failure."""
        self._preview_timeout.stop()
        self._pending_image_state = None
        self._pending_profile = None
        self._pending_trace = False
        self._active_request_id = None
        if self._render_busy:
            self._set_render_busy(False)

    @Slot()
    def _on_preview_timeout(self) -> None:
        """Allow explicit recovery if an unresponsive preview blocks editing."""
        if not self._render_busy or self._pending_image_state is not ImageState.PREVIEW:
            return
        answer = QMessageBox.warning(
            self, "Preview Unresponsive",
            "The preview has not completed. Unlocking may allow the server to "
            "read a later configuration. Unlock editing anyway?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._finish_render_request()
        else:
            self._preview_timeout.start(PREVIEW_TIMEOUT_MS)

    def bind_ui_preferences(self, settings: QSettings, key: str) -> None:
        """Bind workspace preferences and restore the last project profile.

        Args:
            settings: Application-owned preference store.
            key: Stable workspace preference namespace.
        """
        super().bind_ui_preferences(settings, key)
        self._profile_settings = settings
        self._preview_size_key = f"{key}/preview_size"
        if self._render_active:
            self._restore_preview_size()
        if self._config_path is None:
            return
        config_directory = Path(self._config_path).expanduser().resolve().parent
        project_key = quote(str(config_directory), safe="")
        self._profile_preference_key = f"{key}/projects/{project_key}/active_profile"
        # Registration may occur before or after the profile selector is populated.
        if self._render_active:
            profiles = [self.region_combo.itemText(i) for i in range(self.region_combo.count())]
            self._set_profiles(profiles, restore_saved=True)

    def _saved_profile(self) -> str:
        """Return the stored profile name, or an empty string if unavailable."""
        if self._profile_settings is None or self._profile_preference_key is None:
            return ""
        return self._profile_settings.value(self._profile_preference_key, "", type=str)

    def _set_profiles(self, profiles: list[str], *, restore_saved: bool = False) -> None:
        """Populate profiles without persisting transient combo-box selections.

        Args:
            profiles: Available render profile names.
            restore_saved: Prefer the persisted profile during initial binding.
        """
        current_profile = self.region_combo.currentText()
        sorted_profiles = sorted(profiles, key=str.casefold)
        saved = self._saved_profile()
        candidates = (saved, current_profile) if restore_saved else (current_profile, saved)
        selected = next((name for name in candidates if name in sorted_profiles), "")
        with QSignalBlocker(self.region_combo):
            self.region_combo.clear()
            self.region_combo.addItems(sorted_profiles)
            if selected:
                self.region_combo.setCurrentText(selected)
        fit_combo_contents(self.region_combo)
        self.bookmarks.reload()
        if self.get_region() != current_profile:
            self._clear_trace_target()
        self._update_trace_button()

    @Slot(int)
    def _remember_active_profile(self, index: int) -> None:
        """Persist only deliberate profile selections, not list refreshes."""
        if self._profile_settings is None or self._profile_preference_key is None:
            return
        if 0 <= index < self.region_combo.count():
            profile = self.region_combo.itemText(index)
            if profile:
                self._profile_settings.setValue(self._profile_preference_key, profile)

    def _restore_preview_size(self) -> None:
        """Restore a supported preview fraction without triggering selection signals."""
        if self._profile_settings is None or self._preview_size_key is None:
            return
        try:
            size = float(self._profile_settings.value(self._preview_size_key, DEFAULT_PREVIEW_SIZE))
        except (TypeError, ValueError):
            size = DEFAULT_PREVIEW_SIZE
        index = self.size_combo.findData(size)
        if index < 0:
            index = self.size_combo.findData(DEFAULT_PREVIEW_SIZE)
        with QSignalBlocker(self.size_combo):
            self.size_combo.setCurrentIndex(index)
        if hasattr(self, "btn_trace"):
            self._update_trace_button()

    @Slot(int)
    def _remember_preview_size(self, index: int) -> None:
        """Persist deliberate preview size selections across sessions."""
        if (self._profile_settings is not None and self._preview_size_key is not None
                and 0 <= index < self.size_combo.count()):
            self._profile_settings.setValue(self._preview_size_key, self.size_combo.itemData(index))

    def create_action_panel(self) -> CollapsiblePanel:
        """Create the combined render and preview control panel."""
        group = CollapsiblePanel(title="Render", expanded=True, show_header=False)
        group.setFixedHeight(RENDER_ACTION_BAR_HEIGHT)
        # Override this instance's default CollapsiblePanel surface only.
        # The shared editor toolbar and other panels retain their own styling.
        group.content_area.setObjectName("renderActionBarContent")
        group.content_area.setStyleSheet(f"""
            QFrame#renderActionBarContent {{
                background-color: {STYLE_COLORS['panel_subtle']};
                border: 1px solid {STYLE_COLORS['border']};
                border-radius: 6px;
            }}
            QLabel {{ border: none; background: transparent; }}
        """)
        group.content_layout.setContentsMargins(0, 0, 0, 0)
        group.content_layout.setSpacing(0)
        panel_layout = QHBoxLayout()
        panel_layout.setContentsMargins(*RENDER_ACTION_BAR_MARGINS)
        # Explicit spacing: the enclosing content layout intentionally uses zero.
        panel_layout.setSpacing(RENDER_ACTION_BAR_SPACING)

        # Region controls.
        self.region_combo = QComboBox()
        self.btn_render = QPushButton("Full Render")

        # Render progress.
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setMinimumWidth(220)
        self.remaining_time = QLabel()

        # Preview controls
        self.btn_preview = QPushButton("Preview")
        self.btn_trace = QPushButton("Trace")
        self.btn_trace.setEnabled(False)
        self.btn_trace.setToolTip("Set a trace target in the rendered image first.")

        self.size_combo = QComboBox()
        for label, value in sorted(PREVIEW_SIZE_OPTIONS, key=lambda item: item[0].casefold()):
            self.size_combo.addItem(label, value)
        self.size_combo.setCurrentIndex(self.size_combo.findData(DEFAULT_PREVIEW_SIZE))
        self._restore_preview_size()
        self.size_combo.activated.connect(self._remember_preview_size)

        self.center_combo = QComboBox()
        self.center_combo.addItem("Center", (0.5, 0.5))

        self.btn_manage_markers = QPushButton("Bookmarks...")
        self.btn_manage_markers.setToolTip("Manage geographic bookmarks")

        # Assemble the  control row.
        add_labeled_field(panel_layout, "Profile:", self.region_combo)
        panel_layout.addWidget(self.btn_render)
        panel_layout.addStretch()
        panel_layout.addWidget(self.btn_preview)
        panel_layout.addWidget(self.btn_trace)
        panel_layout.addWidget(QLabel("Size:"))
        panel_layout.addWidget(self.size_combo)
        panel_layout.addWidget(QLabel("Focus:"))
        panel_layout.addWidget(self.center_combo)
        panel_layout.addWidget(self.btn_manage_markers)
        panel_layout.addStretch()

        panel_layout.addWidget(self.progress_bar)
        panel_layout.addWidget(self.remaining_time)

        for combo in (self.region_combo, self.size_combo, self.center_combo):
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToContents
            )
            combo.setSizePolicy(
                QSizePolicy.Policy.Minimum,
                QSizePolicy.Policy.Fixed,
            )
            fit_combo_contents(combo)

        self.bookmarks = PreviewBookmarks(
            selector=self.center_combo,
            profile=self.get_region,
            parent=self,
            manager=project_bookmark_manager(),
            fit_contents=fit_combo_contents,
        )
        group.add_layout(panel_layout)
        return group

    def create_image_panel(self) -> CollapsiblePanel:
        """Create the image preview panel."""
        group = CollapsiblePanel(title="Image", expanded=True, show_header=False)

        self.image_area = ImageArea()
        self.image_area.setFrameShape(QFrame.Shape.NoFrame)
        self.image_area.setMinimumHeight(self.PREVIEW_MIN_HEIGHT)
        self.image_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding, )

        group.add_widget(self.image_area)
        return group

    def _clear_preview(self) -> None:
        """Clear the currently displayed render image."""
        self.image_area.clear_image()
        self._displayed_image_state = None
        self._displayed_output_path = None
        self._displayed_profile = None
        self._update_photo_finish_button()

    @Slot()
    def _on_image_zoom_started(self) -> None:
        """Report an in-progress image zoom operation."""
        self.status_message("Zooming…", 0)

    @Slot()
    def _on_image_zoom_finished(self) -> None:
        """Report completion of an image zoom operation."""
        self.status_message("Ready", 5000)

    @Slot()
    def _on_image_pan_started(self) -> None:
        """Report an in-progress image pan operation."""
        self.status_message("Panning…", 0)

    @Slot()
    def _on_image_pan_finished(self) -> None:
        """Report completion of an image pan operation."""
        self.status_message("Ready", 5000)

    @Slot(object)
    def _on_render_client_status(self, event: RenderClientEvent) -> None:
        """Translate semantic RenderClient events into user-facing application status."""
        if event == RenderClientEvent.SERVER_CHECKING:
            self.status_message("Preparing Renderer…", 5000)
        elif event in (RenderClientEvent.SERVER_STARTED,
            RenderClientEvent.SERVER_ALREADY_RUNNING,
            ):
            self.status_message("Ready", 5000)
        elif event == RenderClientEvent.SERVER_START_FAILED:
            self.status_message("Renderer unavailable", 5000)
        elif event == RenderClientEvent.RENDER_SUBMITTED:
            region = self.region_combo.currentText().strip()
            if self._pending_image_state == ImageState.PREVIEW:
                message = f"Rendering preview for {region}…" if region else "Rendering preview…"
            else:
                message = f"Rendering {region}…" if region else "Rendering…"
            self.status_message(message, 0)
        elif event == RenderClientEvent.RENDER_SUBMIT_FAILED:
            self.status_message("Unable to start render", 7000)
        elif event == RenderClientEvent.RENDER_COMPLETE:
            self.status_message("Render complete", 5000)

    @Slot(str, float)
    def _on_render_progress(self, request_id: str, perc: float) -> None:
        """Handle progress only for the active render request."""
        if request_id != self._active_request_id or not self._render_busy:
            return
        self.progress_bar.setValue(int(round(perc)))
        eta_text = self.eta_estimator.format_eta(self.eta_estimator.update(perc))
        self.remaining_time.setText(eta_text)

    @Slot(str, bool, str)
    def _on_render_finished(self, request_id: str, success: bool, output_path: str) -> None:
        """Handle completion only for the active render request."""
        if request_id != self._active_request_id or not self._render_busy:
            return
        if not success:
            self._rollback_preview_rotation()
            self._finish_render_request()
            self.error_message("Render failed without an output file.")
            return

        self.info_message(f"Render complete: {output_path}")
        self.progress_bar.setValue(100)
        self.remaining_time.setText("00:00")
        self.eta_estimator.reset()
        self.on_render_done(output_path)

    @Slot(str, int, str)
    def _on_render_error(self, request_id: str, severity: int, error_message: str) -> None:
        """Handle correlated server errors and existing local client errors."""
        if request_id and (request_id != self._active_request_id or not self._render_busy):
            return
        self.status_message("Render failed", 5000)
        self.remaining_time.setText("--")
        self.progress_bar.setValue(0)
        self.eta_estimator.reset()
        self._rollback_preview_rotation()
        self._finish_render_request()
        if severity < 2:
            error_message = augment_render_error(error_message)
            self.error_message(f"Region: {self.region_combo.currentText()}\n❌  {error_message}. \n")
        else:
            self.error_message(
                f"Server: {error_message}. \nRegion: {self.region_combo.currentText()}")

    @Slot()
    def _show_bookmark_dialog(self) -> None:
        """Manage project bookmarks and update the Focus selector."""
        if not self._render_busy:
            self.bookmarks.manage()
            self._update_trace_button()

    def get_region(self):
        return self.region_combo.currentText().strip()

    def _render_request_params(self, preview_flag: bool) -> RenderRequest:
        """Collect and validate current render request parameters."""
        region = self.region_combo.currentText().strip()

        config_path = Path(self._config_path).expanduser().resolve()
        try:
            render_config = RenderConfig.load(config_path)
            manifest_file = None
            if render_config.uses_manifest:
                if self._pipeline_path is None:
                    raise ValueError("Manifest refresh requires the selected BUILD configuration.")
                manifest_file = f"{region}_manifest.yml"
                get_manifest(
                    manifest_path=Path("build") / region / manifest_file,
                    litebuild_yaml=self._pipeline_path,
                    profile_name=region,
                    final_step_name=render_config.manifest_step,
                )
        except (OSError, ValueError, ConfigError, ServerConfigError, RuntimeError) as exc:
            raise ValueError(f"Cannot prepare render inputs: {exc}") from exc

        if preview_flag:
            output_suffix = "_biome_prev"

            try:
                percent = float(self.size_combo.currentData())
                row, col = self.bookmarks.selected_center(
                    lambda: resolve_preview_reference(
                         self._config_path, region, pipeline_path=self._pipeline_path))
            except (TypeError, ValueError, OSError, ConfigError, ServerConfigError,
                    RuntimeError, RasterioError, ProjError) as exc:
                raise ValueError(f"Cannot prepare Preview focus: {exc}") from exc
        else:
            output_suffix = "_biome"
            percent = 1.0
            row = 0.0
            col = 0.0

        return RenderRequest(
            config_file=config_path.name,
            config_dir=str(config_path.parent),
            manifest_file=manifest_file,
            region=region,
            output_suffix=output_suffix,
            render_fraction=percent,
            preview_center_vertical=row,
            preview_center_horizontal=col,
        )

    def start_render(self, params: RenderRequest, image_state: ImageState) -> None:
        """Send a render request to the daemon and track its display state."""
        self.progress_bar.setValue(0)
        self.remaining_time.setText("")
        self.eta_estimator.reset()
        self._clear_preview()
        self._pending_image_state = image_state
        self._pending_profile = params.region
        self._pending_trace = params.pixel_trace is not None
        if self._pending_trace:
            self.trace_results = None
            self.trace_result_request_id = None
            self.trace_results_changed.emit(None)
        self._set_render_busy(True)

        if not self.render_client.request_render(params=params):
            self._rollback_preview_rotation()
            self._finish_render_request()
            QMessageBox.critical(self, "Render Error",
                                 "Could not start Render.  See console details.", )
            return

        self._active_request_id = self.render_client.active_request_id
        self.progress_bar.setValue(1)
        if image_state is ImageState.PREVIEW:
            self._preview_timeout.start(PREVIEW_TIMEOUT_MS)

    @Slot()
    def on_preview_clicked(self) -> None:
        self._submit_preview(trace=False)

    @Slot()
    def on_trace_clicked(self) -> None:
        """Submit a preview carrying the selected geographic trace target."""
        self._submit_preview(trace=True)

    def _submit_preview(self, *, trace: bool) -> None:
        """Use the existing preview save, validation and rotation lifecycle."""
        if self._render_busy:
            return
        if not self.save_if_dirty():
            # todo at least update the status bar for the love of mike
            print("'SAVE IF DIRTY' FAILED!")
            return
        # The daemon may have exited after its idle timeout; ensure it is available for this job.
        if not self.render_client.start_render_daemon():
            return

        try:
            params = self._render_request_params(preview_flag=True)
            if trace:
                target = self._trace_target
                if target is None or not self._trace_target_in_preview(params):
                    raise ValueError("Trace target is outside the requested preview or not selected.")
                params = replace(params, pixel_trace={"latitude": target[0], "longitude": target[1]})
        except (ValueError, OSError, RuntimeError, TypeError, ConfigError,
                ServerConfigError, RasterioError, ProjError) as exc:
            if trace:
                self._update_trace_button()
            QMessageBox.warning(self, "Invalid Render Parameters", str(exc))
            return

        # The server output directory is an explicit integration setting. Never
        # infer it from the YAML configuration directory or a previous response.
        if self._preview_output_directory is not None:
            try:
                rotation = PreviewRotation.for_region(
                    self._preview_output_directory, params.region
                )
                rotation.begin()
                self._preview_rotation = rotation
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Preview Rotation", str(exc))
                return
        self.start_render(params, ImageState.PREVIEW)

    @Slot()
    def on_render_clicked(self) -> None:
        if self._render_busy:
            return
        if not self.save_if_dirty():
            return
        # The daemon may have exited after its idle timeout; ensure it is available for this job.
        if not self.render_client.start_render_daemon():
            return

        try:
            params = self._render_request_params(preview_flag=False)
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid Render Parameters", str(exc))
            return
        self.start_render(params, ImageState.FULL_RENDER)

    @Slot()
    def _on_socket_ready_read(self) -> None:
        """Read and process server responses."""
        if self._socket is None:
            return

        while self._socket.canReadLine():
            raw_line = bytes(self._socket.readLine()).decode("utf-8").strip()
            if not raw_line:
                continue
            try:
                message = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                self.info_message(f"\n❌ Invalid JSON from server: {exc}")
                continue

            self._handle_daemon_message(message)

    def set_target_profiles(self, profiles: list[str], groups: list[str]) -> None:
        """Provide TargetProfiles and activate rendering when possible.

        TargetProfiles are required for rendering because every render request
        requires a region. Supplying them transitions a valid, render-enabled
        workspace from Edit Only to Edit + Render mode.
        """
        self.enable_rendering(profiles, groups)

    @Slot(str)
    def _on_region_changed(self, _region: str) -> None:
        """Reload Preview Markers for the newly selected Region."""
        self.bookmarks.reload()
        self._clear_trace_target()
        self._update_trace_button()

    def _clear_trace_target(self) -> None:
        """Clear the selected geographic location on a profile change."""
        self._trace_target = None
        self.trace_results = None
        self.trace_result_request_id = None
        self.trace_results_changed.emit(None)
        if self.image_area is not None:
            self.image_area.set_trace_position(None)

    def _trace_target_in_preview(self, params: RenderRequest | None = None) -> bool:
        """Validate against the requested anchor window, not the displayed TIFF."""
        if self._trace_target is None:
            return False
        reference = resolve_preview_reference(
            self._config_path, self.get_region(), pipeline_path=self._pipeline_path)
        if params is None:
            fraction = float(self.size_combo.currentData())
            row, col = self.bookmarks.selected_center(lambda: reference)
        else:
            fraction = params.render_fraction
            row, col = params.preview_center_vertical, params.preview_center_horizontal
        return target_in_preview(reference, *self._trace_target,
                                 render_fraction=fraction, row_focus=row, col_focus=col)

    def _update_trace_button(self, *_args) -> None:
        """Enable Trace only for an idle render with an in-bounds target."""
        if not hasattr(self, "btn_trace"):
            return
        enabled = False
        message = "Set a trace target in the rendered image first."
        if self._render_busy:
            message = "Rendering in progress."
        elif self._trace_target is not None:
            try:
                enabled = self._trace_target_in_preview()
                message = ("Render a preview with the selected trace target."
                           if enabled else "Trace target is outside the requested preview.")
            except (OSError, ValueError, RuntimeError, TypeError, ConfigError,
                    ServerConfigError, RasterioError, ProjError) as exc:
                message = f"Cannot validate trace target: {exc}"
        self.btn_trace.setEnabled(enabled)
        self.btn_trace.setToolTip(message)

    @Slot(int, int, int, int)
    def _on_image_position_selected(
            self, x: int, y: int, image_width: int, image_height: int, ) -> None:
        """Show actions available for the selected point in the displayed render."""
        image_state = self._displayed_image_state
        if image_state is None or self._displayed_output_path is None:
            return

        sampled_rgb = self.image_area.inspection_sample_rgb if self.image_area else None
        menu = QMenu(self)

        save_marker_action = None
        if (not self._render_busy and self._displayed_profile == self.get_region()
                and image_state in (ImageState.FULL_RENDER, ImageState.PREVIEW)):
            save_marker_action = menu.addAction("Save Preview Center…")

        trace_action = None
        if (not self._render_busy and self._displayed_profile == self.get_region()):
            trace_action = menu.addAction("Set Trace Target")
        inspect_action = menu.addAction("Inspect Here")
        selected_action = menu.exec(QCursor.pos())

        if selected_action is None:
            return

        if selected_action == save_marker_action:
            try:
                latitude, longitude = image_pixel_to_latlon(
                    self._displayed_output_path, x, y,
                    image_width=image_width, image_height=image_height,
                )
            except (ValueError, OSError, RasterioError, ProjError) as exc:
                QMessageBox.warning(self, "Save Bookmark", str(exc))
                return
            self.bookmarks.add_at(latitude, longitude)
            self._update_trace_button()
            return

        if selected_action == trace_action:
            try:
                self._trace_target = image_pixel_to_latlon(
                    self._displayed_output_path, x, y,
                    image_width=image_width, image_height=image_height)
                self.image_area.set_trace_position((x + 0.5, y + 0.5))
                self._update_trace_button()
                self.info_message(f"Trace target: {self._trace_target[0]:.6f}, "
                                  f"{self._trace_target[1]:.6f}")
            except (ValueError, OSError, RasterioError, ProjError) as exc:
                QMessageBox.warning(self, "Set Trace Target", str(exc))
            return

        if selected_action == inspect_action:
            self._inspect_image_position(
                x=x,
                y=y,
                image_width=image_width,
                image_height=image_height,
                sampled_rgb=sampled_rgb,
            )

    def _inspect_image_position(
            self, *, x: int, y: int, image_width: int, image_height: int,
            sampled_rgb: tuple[int, int, int] | None = None, ) -> None:
        """Inspect source factors and the captured display color at a render pixel."""
        output_path = self._displayed_output_path
        if output_path is None:
            return

        try:
            latitude, longitude = image_pixel_to_latlon(
                output_path,
                x,
                y,
                image_width=image_width,
                image_height=image_height,
            )
        except (OSError, ValueError, RasterioError, ProjError) as exc:
            self.error_message(f"Inspect Here failed: {exc}")
            return
        self._inspect_geographic_position(latitude, longitude, sampled_rgb=sampled_rgb,
                                          activate_blend=True)

    def _inspect_geographic_position(
            self, latitude: float, longitude: float, *,
            sampled_rgb: tuple[int, int, int] | None,
            activate_blend: bool,
    ) -> None:
        """Publish source inspection results through the shared palette workflow.

        Args:
            latitude: Selected WGS84 latitude.
            longitude: Selected WGS84 longitude.
            sampled_rgb: Displayed RGB at the target, if available.
            activate_blend: Whether to navigate to Blend after updating palettes.
        """
        try:
            results = inspect_sources_at_latlon(
                latitude, longitude, config_path=self._config_path,
                pipeline_path=self._pipeline_path,
            )
        except (ServerConfigError, ConfigError, OSError, ValueError, RuntimeError,
                RasterioError, ProjError, MemoryError) as exc:
            self.error_message(f"Inspect Here failed: {exc}")
            return

        self.info_message(
            f"Inspect Here: lat/lon=({latitude:.6f}, {longitude:.6f})"
        )

        for inspect_name, result in results.items():
            self.info_message(
                f"  {inspect_name}: "
                f"raw={result.get('raw')}  "
                f"factor={result.get('factor')}"
            )

        self.inspection_ready.emit({
            "latitude": latitude,
            "longitude": longitude,
            "results": results,
            "sampled_rgb": sampled_rgb,
            "activate_blend": activate_blend,
        })

    def set_external_config_error(
            self, error: ConfigError, ) -> None:
        """Display an error discovered during application startup."""
        print(error)

    def _handle_daemon_message(self, message: dict) -> None:
        """Handle one daemon response message."""
        msg_type = message.get("msg")

        if msg_type == "complete":
            out_path = message.get("path", "")
            self.info_message(f"Render complete: {out_path}")
            self.progress_bar.setValue(100)
            self.remaining_time.setText("0s")
            self.eta_estimator.reset()
            self.on_render_done(out_path)
        elif msg_type == "progress":
            perc = message.get("progress")
            self.progress_bar.setValue(perc)
            eta_text = self.eta_estimator.format_eta(self.eta_estimator.update(perc))
            self.remaining_time.setText(eta_text)
        elif msg_type == "error":
            error_message = message.get("message", " server error")
            print(f"call augment {error_message}")
            error_message = augment_render_error(error_message)
            self.remaining_time.setText("--")
            self.progress_bar.setValue(0)
            self.eta_estimator.reset()
            self.error_message(f"\n'{error_message}'")
        else:
            self.warning_message(f" Unknown message type: {msg_type}")

    def _append_log(self, text: str) -> None:
        """Append a line of text to the response log."""
        self.info_message(text)

    def on_render_done(self, output) -> None:
        """Schedule loading of the rendered TIFF after the UI can repaint."""
        self.image_panel.set_expanded(True)
        output_path = Path(output)
        if not output_path.exists():
            self._rollback_preview_rotation()
            self._finish_render_request()
            self.info_message(f" Rendered image not found: {output_path}")
            return

        self.status_message("Loading image…", 0)
        # Allow the status bar and expanded workspace to paint before loading.
        QTimer.singleShot(
            PREVIEW_LOAD_DELAY_MS,
            lambda path=output_path: self._load_render_image(path),
        )

    def _load_render_image(self, output_path: Path) -> None:
        """Display the original GeoTIFF through windowed native raster reads.

        Args:
            output_path: Completed output TIFF to display.
        """
        image_state = self._pending_image_state or ImageState.PREVIEW
        try:
            self.image_area.set_raster(output_path, image_state)
        except Exception as exc:
            self._rollback_preview_rotation()
            self._finish_render_request()
            self.error_message(f"Unable to load rendered image: {exc}")
            return

        self._displayed_image_state = image_state
        self._displayed_output_path = output_path
        self._displayed_profile = self._pending_profile
        trace_target = self._trace_target if self._pending_trace else None
        trace_fraction = None
        if trace_target is not None:
            try:
                row, col = geographic_to_fractional(output_path, *trace_target)
                self.image_area.set_trace_fraction(row, col)
                trace_fraction = (row, col)
            except (ValueError, OSError, RasterioError, ProjError) as exc:
                self.warning_message(f"Cannot display trace target: {exc}")
        if self._pending_trace:
            self._load_trace_results(output_path)
        if image_state is ImageState.PREVIEW:
            self._commit_preview_rotation()
        self._finish_render_request()
        self._update_photo_finish_button()
        self.status_message("Ready", STATUS_MESSAGE_DURATION_MS)
        if trace_target is not None:
            sampled_rgb = (self.image_area.sample_display_fraction(*trace_fraction)
                           if trace_fraction is not None else None)
            self._inspect_geographic_position(*trace_target, sampled_rgb=sampled_rgb,
                                              activate_blend=False)

    def _load_trace_results(self, output_path: Path) -> None:
        """Load the diagnostic for the active successful Trace response."""
        path = output_path.parent / PIXEL_TRACE_FILENAME
        try:
            with path.open(encoding="utf-8") as stream:
                result = json.load(stream)
            if (not isinstance(result, dict)
                    or set(result) != {"pixel", "surfaces", "pipeline"}
                    or not isinstance(result["pixel"], list)
                    or len(result["pixel"]) != 2
                    or not all(type(value) is int and value >= 0 for value in result["pixel"])
                    or not isinstance(result["surfaces"], dict)
                    or not isinstance(result["pipeline"], list)
                    or not result["pipeline"]):
                raise ValueError("Invalid Pixel Trace diagnostic structure.")
        except (OSError, ValueError) as exc:
            self.warning_message(f"Cannot load Pixel Trace results: {exc}")
            return
        self.trace_results = result
        self.trace_result_request_id = self._active_request_id
        self.trace_results_changed.emit(result)
        self.info_message(f"Pixel Trace results: {path}")

    def error_message(self, text):
        self._console.log("Render", f"❌Error {text}", MessageSeverity.ERROR)
        self._status.publish("Render", f"❌Error {text}", MessageSeverity.ERROR)

    def warning_message(self, text):
        self._console.log("Render", f"⚠️Warning {text}", MessageSeverity.WARNING)
        self._status.publish("Render", f"⚠️Warning {text}", MessageSeverity.WARNING)

    def info_message(self, text):
        self._console.log("Render", f"{text}", MessageSeverity.INFO)
        self._status.publish("Render", f"{text}", MessageSeverity.INFO)

    def status_message(self, text, duration):
        self._status.publish("Render", f"{text}", MessageSeverity.INFO, duration_ms=duration)

def augment_render_error(error_message: str) -> str:
    """Add user guidance to known Render Server errors."""

    if "[DRIVER_MISSING]" in error_message:
        return ("Required Drivers are missing for this region.\n"
                "Run Build for the region before rendering.\n\n"
                f"{error_message}")

    if "[CONFIG_ASSET_MISSING]" in error_message:
        return ("A required Render configuration file is missing.\n"
                "Check the Render Settings and configured asset files.\n\n"
                f"{error_message}")

    if "[OUTPUT_PATH_ERROR]" in error_message:
        return ("The Render output location could not be created or accessed.\n"
                "Check the configured output path and permissions.\n\n"
                f"{error_message}")

    return error_message
