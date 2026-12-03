"""LandWeaver palette workspace: elevation ramps and thematic QML palette."""

from __future__ import annotations

from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget, QScrollArea

from geo_framework.workspace_tab import WorkspaceTab
from geo_framework.collapsible_panel import CollapsiblePanel
from landweaver.palette.single_palette_editor import SinglePaletteEditor
from landweaverserver.render.render_config import RenderConfig


class PaletteTab(WorkspaceTab):
    """Provide a selected hypsometric ramp and the existing thematic editor."""

    def __init__(self, config_mgr: RenderConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        viewport = QScrollArea(self)
        viewport.setWidgetResizable(True)
        viewport.setFrameShape(QScrollArea.Shape.NoFrame)
        body = QWidget(viewport)
        content = QVBoxLayout(body)
        content.setContentsMargins(14, 14, 14, 14)
        content.setSpacing(12)

        self.palette_editor = SinglePaletteEditor(config_mgr, body)
        ramp_panel = PaletteSectionPanel("Hypsometric Palette", self.palette_editor, body)
        ramp_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        content.addWidget(ramp_panel)
        content.addStretch(1)

        viewport.setWidget(body)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(viewport)

    def apply_inspection(self, inspection: object) -> None:
        """Receive the same sampled values as the Blend workspace."""
        if isinstance(inspection, dict) and isinstance(inspection.get("results"), dict):
            self.palette_editor.apply_inspection_results(inspection["results"])

    def showEvent(self, event: object) -> None:
        """Refresh clean ramp data when returning from the Blend workspace."""
        super().showEvent(event)
        if not self.palette_editor.is_dirty:
            self.palette_editor.refresh_from_disk()

    def has_unsaved_changes(self) -> bool:
        """Report unsaved changes in  editable palette."""
        return self.palette_editor.is_dirty

    def save_if_dirty(self) -> bool:
        """Persist every dirty palette before GeoMainWindow allows navigation.

        Returns:
            ``True`` if all pending changes were saved; ``False`` if none
            were pending. A failed save raises to block tab navigation.
        """
        if not self.has_unsaved_changes():
            return False
        if self.palette_editor.is_dirty and not self.palette_editor.save():
            raise RuntimeError("Hypsometric palette changes could not be saved")
        return True


class PaletteSectionPanel(CollapsiblePanel):
    """Host a palette editor using the standard GeoFramework section header.

    Args:
        title: Text displayed in the collapsible section header.
        editor: Existing palette editor widget.
        parent: Parent widget.
    """

    def __init__(self, title: str, editor: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(title=title, expanded=True)
        if parent is not None:
            self.setParent(parent)
        self.content_layout.addWidget(editor)
