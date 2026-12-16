from pathlib import Path

from PySide6.QtWidgets import QSizePolicy, QWidget, QVBoxLayout

from landweaverserver.render.render_config import RenderConfig
from landweaver.palette.palette_editor import BlendedPaletteEditorWidget
from landweaver.palette.palette_manager import BlendedPaletteManager
from geo_framework.workspace_error_panel import WorkspaceErrorPanel
from geo_framework.workspace_tab import WorkspaceTab
from geo_framework.collapsible_panel import CollapsiblePanel


class BlendPaletteTab(WorkspaceTab):
    def __init__(
            self, config_mgr: RenderConfig, parent: QWidget | None = None, *,
            pipeline_path: str | Path | None = None
    ) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        self.palette_manager = None
        self.palette_editor = None

        try:
            self.palette_manager = BlendedPaletteManager(config_mgr)
            self.palette_manager.start()
            self.palette_editor = BlendedPaletteEditorWidget(self.palette_manager, pipeline_path=pipeline_path)

        except Exception as exc:
            print(f"Blend Tab Error: {exc}")

            error_panel = WorkspaceErrorPanel(
                "Blend Editor Configuration Error",
                str(exc),
                suggestion=(
                    "To correct this, go to the Render tab and edit the "
                    "'blend_editor' section."
                ),
            )

            layout.addWidget(error_panel)
            layout.addStretch()
            return

        biome_panel = CollapsiblePanel(title="Blend Palettes", expanded=True)
        biome_panel.content_layout.addWidget(self.palette_editor)
        biome_panel.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        layout.addWidget(biome_panel)

    def showEvent(self, event: object) -> None:
        """Refresh clean palette buffers after edits in the Palette workspace."""
        super().showEvent(event)
        if self.palette_manager is None or self.palette_manager.is_dirty:
            return
        try:
            self.palette_manager.reload_palette_files()
            if self.palette_editor is not None:
                self.palette_editor.refresh_ui()
        except Exception as exc:
            print(f"Blend palette refresh failed: {exc}")

    def apply_inspection(self, inspection: object) -> None:
        """Apply a Render inspection to the blended-palette editor."""
        if not isinstance(inspection, dict):
            return

        results = inspection.get("results")
        if not isinstance(results, dict):
            return

        if self.palette_editor is None:
            return

        latitude = inspection.get("latitude")
        longitude = inspection.get("longitude")

        self.palette_editor.apply_inspection_results(
            results,
            latitude=latitude,
            longitude=longitude,
            sampled_rgb=inspection.get("sampled_rgb"),
        )

    def has_unsaved_changes(self) -> bool:
        return self.palette_manager is not None and self.palette_manager.is_dirty

    def save_if_dirty(self) -> bool:
        if self.palette_manager is None or not self.palette_manager.is_dirty:
            return False

        self.palette_manager.save_palette_files()
        return True
