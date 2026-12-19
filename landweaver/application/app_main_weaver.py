"""LandWeaver main window: assemble workspaces and coordinate application state.

GeoMainWindow owns the shared window shell, tab host, Console, Status Line,
and save/close lifecycle. This module owns LandWeaver-specific initialization,
configuration dependencies, profile delivery, and cross-tab signals.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from geo_framework.icons import get_icon
from geo_framework.workspace_banner import WorkspaceBanner
from landweaver.helper.landweaver_help_mapper import create_documentation_provider, map_help_context
from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from geo_framework.geo_main_window import GeoMainWindow, UnavailableWorkspaceTab
from geo_framework.litebuild_client.target_profiles import TargetProfiles
from geo_framework.litebuild_tab.litebuild_tab import BuildTab
from geo_framework.status_service import MessageSeverity
from geo_framework.stylesheet import APP_STYLE
from geo_framework.yaml_util.yaml_reader import ConfigError
from landweaverserver.common.yml_reader import ConfigError as ServerConfigError
from landweaverserver.render.render_config import RenderConfig

from landweaver.workspace.build_preview_tab import BuildPreviewTab
from landweaver.workspace.blend_tab import BlendPaletteTab
from landweaver.workspace.palette_tab import PaletteTab
from landweaver.workspace.render_tab import RenderTab
from landweaver.workspace.trace_tab import TraceTab
from landweaver.workspace.noise_tab import NoiseTab
from landweaver.workspace.theme_tab import ThemeTab


# Application Identity & Window Constraints
APP_NAME: Final[str] = "Land Weaver"
WINDOW_TITLE: Final[str] = APP_NAME
ORGANIZATION_NAME: Final[str] = "LandWeaver"

DEFAULT_WIDTH: Final[int] = 1600
DEFAULT_HEIGHT: Final[int] = 1200
MIN_WIDTH: Final[int] = 900
MIN_HEIGHT: Final[int] = 500

RENDER_CONFIG_WORKSPACES: Final[frozenset[str]] = frozenset(
    {"config", "render", "palette", "blend", "noise", "theme"}
)


# Centralized hero-banner copy, indexed by workspace label.
WORKSPACE_BANNERS: Final[dict[str, tuple[str, str]]] = {
    "Render": (
        "Terrain Rendering",
        "Interactively tune shading, lighting, and palette styles using preprocessed data, then preview or render the final GeoTIFF raster.",
    ),
    "Config": (
        "Render Configuration",
        "Edit the terrain rendering configuration.",
    ),
    "Noise": (
        "Noise Profiles",
        "View procedural noise patterns.",
    ),
    "Palette": (
        "Palette Editor",
        "Set individual colors for theme rasters, or edit the elevation-based color ramp of a single palette.",
    ),
    "Blend": (
        "Palette Blending",
        "Edit four related elevation-based color ramps and use sliders to preview their combined colors.",
    ),
    "Theme": (
        "Thematic Classification",
        "Edit categorical reclassification rules and their synchronized QML colors.",
    ),
    "Pipeline": (
        "Map Build Pipeline",
        "Execute the end-to-end pipeline: data preprocessing, map rendering, and packaging into map tiles such as MBTiles.",
    ),
}



class MainWindow(GeoMainWindow):
    """LandWeaver-specific workspace setup and cross-tab coordination."""

    def __init__(
        self,
        render_config_filename: str | Path | None,
        pipeline_filename: str | Path | None,
        *,
        enabled_workspaces: set[str] | None = None,
    ) -> None:
        super().__init__(
            app_name=APP_NAME,
            organization_name=ORGANIZATION_NAME,
            title=WINDOW_TITLE,
            app_style=APP_STYLE,
            default_size=(DEFAULT_WIDTH, DEFAULT_HEIGHT),
            minimum_size=(MIN_WIDTH, MIN_HEIGHT),
        )

        # Paths and configuration state
        self.config_dir = Path("config")
        self.enabled_workspaces = enabled_workspaces or set()
        self.pipeline_path = (
            self.config_dir / Path(pipeline_filename)
            if pipeline_filename is not None else None
        )
        self._render_config_path = (
            self.config_dir / Path(render_config_filename)
            if render_config_filename is not None else None
        )

        self.target_profiles: TargetProfiles | None = None
        self.render_config_mgr: RenderConfig | None = None
        self.render_config_error: Exception | None = None
        self._build_config_needs_repair = False

        # Registered workspaces (may be disabled or unavailable)
        self.render_tab: QWidget | None = None
        self.trace_tab: TraceTab | None = None
        self.noise_tab: QWidget | None = None
        self.palette_tab: QWidget | None = None
        self.blend_tab: QWidget | None = None
        self.build_tab: QWidget | None = None
        self.theme_tab: QWidget | None = None

        # Register project-wide history and any explicitly selected configurations
        # outside that directory. GeoFramework owns shutdown and retention policy.
        self.register_history_directory(self.config_dir)
        for config_path in (self._render_config_path, self.pipeline_path):
            if config_path is not None:
                self.register_history_directory(config_path.parent)

        self._initialize_workspaces()
        self._initialize_target_profiles()
        self._connect_application_signals()
        self.tabs.setMinimumHeight(200)
        print("Landweaver started")

    # ---------- Workspaces ----------

    def _initialize_workspaces(self) -> None:
        """Create the editor before validation, then its dependent workspaces."""
        self._initialize_render_workspace()
        self._initialize_render_config()
        self._initialize_trace_workspace()
        self._initialize_noise_workspace()
        self._initialize_palette_workspace()
        self._initialize_blend_workspace()
        self._initialize_theme_workspace()
        self._initialize_build_workspace()

    def _initialize_render_workspace(self) -> None:
        """Create Render/Config first so invalid YAML can be repaired in place.

        The same RenderTab implements Config-only and Render-enabled modes.
        """
        if not ({"config", "render"} & self.enabled_workspaces):
            return
        if self._render_config_path is None:
            raise RuntimeError("Config/Render workspace requires a render configuration path.")

        render_enabled = "render" in self.enabled_workspaces
        label = "Render" if render_enabled else "Config"
        tab = RenderTab(
            config_path=self._render_config_path,
            pipeline_path=self.pipeline_path,
            render_enabled=render_enabled,
            console_service=self.console_service,
            status_service=self.status_service,
        )
        self.render_tab = tab
        self.register_tab(label, tab)

    def _initialize_trace_workspace(self) -> None:
        """Register diagnostics alongside the Render workspace."""
        if "render" not in self.enabled_workspaces or not isinstance(self.render_tab, RenderTab):
            return
        self.trace_tab = TraceTab(self._render_config_path)
        self.render_tab.trace_results_changed.connect(self.trace_tab.apply_results)
        self.render_tab.render_settings_panel.file_saved.connect(self.trace_tab.reload_config)
        self.register_tab("Trace", self.trace_tab)

    def _initialize_noise_workspace(self) -> None:
        """Register a read-only noise preview using the saved render config."""
        if "noise" not in self.enabled_workspaces:
            return
        if self._render_config_path is None:
            raise RuntimeError("Noise workspace requires a render configuration path.")

        tab = NoiseTab(
            config_path=self._render_config_path,
            console_service=self.console_service,
            status_service=self.status_service,
        )
        self.noise_tab = tab
        self.register_tab("Noise", tab)

    def _initialize_palette_workspace(self) -> None:
        if "palette" not in self.enabled_workspaces:
            return

        if not self.render_config_valid:
            tab = self._render_config_dependency_error_tab("Palette")
        else:
            try:
                tab = PaletteTab(self.render_config_mgr)
            except Exception as exc:
                self.console_service.error("Palette", "Palette startup failed", details=str(exc))
                tab = UnavailableWorkspaceTab(
                    "Palette Startup Error", str(exc),
                    suggestion="Correct the palette configuration in the Render tab.",
                )
        self.palette_tab = tab
        self.register_tab("Palette", tab)

    def _initialize_blend_workspace(self) -> None:
        if "blend" not in self.enabled_workspaces:
            return

        if not self.render_config_valid:
            tab = self._render_config_dependency_error_tab("Blend")
        else:
            try:
                tab = BlendPaletteTab(self.render_config_mgr, pipeline_path=self.pipeline_path)
            except Exception as exc:
                self.console_service.error("Blend", "Blend startup failed", details=str(exc))
                tab = UnavailableWorkspaceTab(
                    "Blend Startup Error", str(exc),
                    suggestion="Go to the Render tab and edit the 'blend_editor' section.",
                )
        self.blend_tab = tab
        self.register_tab("Blend", tab)

    def _initialize_theme_workspace(self) -> None:
        """Create the Theme editor and retain it when its own YAML is invalid.

        A validated RenderConfig is needed only to locate the theme files.
        ThemeSettingsPanel owns YAML validation and RECOVERY mode, just as
        RenderSettingsPanel does for render.yml. Do not replace that editor
        with an unavailable workspace when its document needs repair.
        """
        if "theme" not in self.enabled_workspaces:
            return

        if not self.render_config_valid:
            # The theme file locations are defined in render.yml. Without a
            # valid RenderConfig we cannot resolve them; repair Render first.
            tab = self._render_config_dependency_error_tab("Theme")
        else:
            tab = ThemeTab(self.render_config_mgr, parent=self)
            editor = tab.yaml_editor
            if editor.file_path is not None:
                self.register_history_directory(Path(editor.file_path).parent)
            if hasattr(editor, "is_in_recovery") and (editor.is_in_recovery or editor.error_count):
                self.console_service.error(
                    "Theme", "Theme reclassification configuration invalid",
                    details=f"Correct the YAML in the Theme editor: {editor.file_path}",
                )
                self.status_service.publish(
                    "Theme", "Theme reclassification configuration invalid",
                    MessageSeverity.ERROR,
                )

        self.theme_tab = tab
        self.register_tab("Theme", tab)

    def closeEvent(self, event) -> None:
        """Keep the window alive while a noncancelable DEM download runs."""
        build = getattr(self, 'build_tab', None)
        if isinstance(build, BuildPreviewTab) and build.dem_panel.busy:
            QMessageBox.information(self, 'DEM Download',
                                    'A DEM download is in progress. Close LandWeaver after it finishes.')
            event.ignore()
            return
        super().closeEvent(event)

    def _initialize_build_workspace(self) -> None:
        if "build" not in self.enabled_workspaces:
            return

        if self.pipeline_path is None:
            tab = UnavailableWorkspaceTab(
                "Build Configuration Error", "Build requires a pipeline configuration path."
            )
        else:
            try:
                tab = BuildPreviewTab(
                    self,
                    self.pipeline_path,
                    console_service=self.console_service,
                    status_service=self.status_service,
                    documentation_provider=create_documentation_provider(),
                    documentation_key_mapper=map_help_context
                )
            except MemoryError as exc:
                self.console_service.error("Build", "Build startup failed", details=str(exc))
                tab = UnavailableWorkspaceTab(
                    "Build Startup Error", str(exc),
                    suggestion="Correct the pipeline configuration and try again.",
                )
        self.build_tab = tab
        self.register_tab(
            "Build", tab, icon=get_icon("hammer"))


    def _render_config_dependency_error_tab(self, workspace_name: str) -> QWidget:
        """Provide a placeholder when validated render configuration is unavailable."""
        detail = (
            str(self.render_config_error)
            if self.render_config_error is not None
            else "The render configuration is unavailable."
        )
        return UnavailableWorkspaceTab(
            f"{workspace_name} Configuration Error", detail,
            suggestion="Go to the Render tab and correct the render configuration.",
        )

    # ---------- Configuration ----------

    @property
    def render_config_valid(self) -> bool:
        """Whether validated render configuration is available to consumers."""
        return self.render_config_mgr is not None

    def _initialize_render_config(self) -> None:
        """Load render config without preventing the editor from opening on errors."""
        if not (self.enabled_workspaces & RENDER_CONFIG_WORKSPACES):
            return
        if self._render_config_path is None:
            raise RuntimeError("An enabled workspace requires a render configuration path.")

        self.render_config_error = None
        self.render_config_mgr = None
        try:
            self.render_config_mgr = RenderConfig.load(self._render_config_path)
        except (ConfigError, ServerConfigError, OSError) as exc:
            self.render_config_error = exc

        if self.render_config_error is not None:
            self.console_service.error(
                "Config", "Render configuration invalid", details=str(self.render_config_error)
            )
            self.status_service.publish(
                "Config", "Render configuration invalid", MessageSeverity.ERROR
            )
            setter = getattr(self.render_tab, "set_external_config_error", None)
            if callable(setter):
                setter(self.render_config_error)

    # ---------- Build profiles ----------

    def _initialize_target_profiles(self) -> None:
        """Load target profiles only when Render or Build requires them."""
        render_needs_profiles = "render" in self.enabled_workspaces and self.render_config_valid
        build_needs_profiles = "build" in self.enabled_workspaces
        if not (render_needs_profiles or build_needs_profiles):
            return
        if self.pipeline_path is None:
            return

        self.target_profiles = TargetProfiles(self.pipeline_path)
        self._refresh_target_profiles()

    def _refresh_target_profiles(self) -> bool:
        """Reload targets only when the Build configuration is valid.

        GeoFramework's YAML editor owns invalid-configuration diagnostics and
        Recovery mode. Do not load the same invalid file through LiteBuild or
        interrupt recovery with a separate modal warning. A successful editor
        Save invokes this method again through ``pipeline_config_saved``.

        Returns:
            Whether valid targets were loaded and delivered to Render.
        """
        if self.target_profiles is None:
            return False

        if isinstance(self.build_tab, BuildTab) and (
            self.build_tab.is_in_recovery or self.build_tab.error_count > 0
        ):
            return False

        try:
            self.target_profiles.load()
        except (ValueError, FileNotFoundError, RuntimeError) as exc:
            # No modal dialog: configuration errors are repaired in the editor.
            # Preserve diagnostics for cases without an active Build editor.
            self.status_service.publish(
                "Config", "Could not load target profiles.", MessageSeverity.ERROR
            )
            self.console_service.error(
                "Config", "Could not load target profiles", details=str(exc)
            )
            return False

        if (
            "render" in self.enabled_workspaces
            and self.render_tab is not None
            and self.render_config_valid
        ):
            profiles = self.target_profiles.get_profile_list()
            self.render_tab.set_target_profiles(profiles, [])
        return True

    # ---------- Cross-workspace signals ----------

    def _connect_application_signals(self) -> None:
        """Connect integrations only when both participating tabs support them."""
        inspection_signal = getattr(self.render_tab, "inspection_ready", None)
        if inspection_signal is not None:
            inspection_signal.connect(self._on_render_inspection_ready)

        if isinstance(self.build_tab, BuildTab):
            self.build_tab.pipeline_config_saved.connect(self._on_pipeline_config_saved)
            self.build_tab.error_count_changed.connect(self._refresh_build_config_status)
            self.build_tab.file_saved.connect(self._refresh_build_config_status)
            self._refresh_build_config_status()

            if isinstance(self.render_tab, RenderTab) and self.render_tab.render_active:
                self.build_tab.profile_changed.connect(self._on_build_profile_changed)
                self.render_tab.region_combo.currentTextChanged.connect(
                    self._on_render_profile_changed
                )
                # Establish the same initial selection in both workspaces.
                self._on_build_profile_changed(self.build_tab.profile_combo.currentText())

    def _refresh_build_config_status(self, *_args) -> None:
        """Gate individual builds on the pipeline editor's existing validation.

        Render configuration is independent of the LiteBuild pipeline and does
        not determine whether Build may run.
        """
        if not isinstance(self.build_tab, BuildTab):
            return

        needs_repair = (self.build_tab.is_in_recovery or self.build_tab.error_count > 0)
        self.build_tab.set_profile_build_availability(
            allowed=not needs_repair,
            reason="Build unavailable: Build Settings configuration requires correction."
            if needs_repair else "",
        )
        if needs_repair:
            self.status_service.publish(
                "Config", "Build Settings configuration error — Build disabled.",
                MessageSeverity.ERROR,
            )
        elif self._build_config_needs_repair:
            self.status_service.publish(
                "Config", "Build Settings configuration valid — Build available.",
                MessageSeverity.SUCCESS,
            )
        self._build_config_needs_repair = needs_repair

    def _on_build_profile_changed(self, profile_name: str) -> None:
        """Select the corresponding Render region for a Build profile."""
        if not isinstance(self.render_tab, RenderTab) or not self.render_tab.render_active:
            return
        combo = self.render_tab.region_combo
        index = combo.findText(profile_name)
        if index >= 0 and index != combo.currentIndex():
            # Emit the normal Render selection event to refresh preview markers.
            combo.setCurrentIndex(index)

    def _on_render_profile_changed(self, profile_name: str) -> None:
        """Select the corresponding Build profile without feedback signals."""
        if not isinstance(self.build_tab, BuildTab):
            return
        combo = self.build_tab.profile_combo
        index = combo.findText(profile_name)
        if index >= 0 and index != combo.currentIndex():
            with QSignalBlocker(combo):
                combo.setCurrentIndex(index)
            self.build_tab.refresh_preview_focus()

    def _on_pipeline_config_saved(self) -> None:
        """Refresh Render profiles after Build Settings saves the pipeline YAML."""
        if self._refresh_target_profiles() and isinstance(self.build_tab, BuildTab):
            self._on_build_profile_changed(self.build_tab.profile_combo.currentText())

    def _on_render_inspection_ready(self, inspection: object) -> None:
        """Update both palette workspaces; navigate only for explicit Inspect."""
        if not isinstance(inspection, dict):
            return
        for tab in (self.palette_tab, self.blend_tab):
            apply_inspection = getattr(tab, "apply_inspection", None)
            if callable(apply_inspection):
                apply_inspection(inspection)
        if (inspection["activate_blend"]
                and callable(getattr(self.blend_tab, "apply_inspection", None))):
            self.tabs.setCurrentWidget(self.blend_tab)


def _select_yaml_file(title: str, filters: str) -> str | None:
    """Open an interactive file picker and return the selected YAML path."""
    filename, _ = QFileDialog.getOpenFileName(None, title, "../configuration", filters)
    return filename or None
