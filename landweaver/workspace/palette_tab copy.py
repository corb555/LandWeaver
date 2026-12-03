from PySide6.QtWidgets import QSizePolicy, QWidget, QVBoxLayout, QLabel

from landweaverserver.render.render_config import RenderConfig
from landweaver.palette.qml_palette_editor import QmlPaletteEditorWidget
from geo_framework.workspace_tab import WorkspaceTab


# TODO - we need to be able to add/delete categories from the QML palette.  this is a little
# tricky because its a somewhat complex document.

# TODO - add support to edit a single palette


class PaletteTab(WorkspaceTab):
    def __init__(
            self, config_mgr: RenderConfig, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # Create QML editor
        qml_editor = QmlPaletteEditorWidget(12, config_mgr, )

        qml_panel = RoundedPanel("Theme Palette", qml_editor)

        # Let it grow or shrink, but cap it at its maximum size hint
        qml_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        layout.addWidget(qml_panel)

        # PUSHES EVERYTHING UP: Add a stretchable spacer at the bottom
        layout.addStretch(1)


    def has_unsaved_changes(self) -> bool:
        return False

    def save_if_dirty(self) -> bool:
        return False


class RoundedPanel(QWidget):
    """Rounded dark-theme panel with a subtle light-gray outline."""

    def __init__(self, title: str, content: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 16)
        root.setSpacing(10)

        header = QLabel(title)
        header.setObjectName("panelTitle")
        root.addWidget(header)

        root.addWidget(content)

        self.setObjectName("roundedPanel")
        self.setStyleSheet("""
                    QWidget#roundedPanel {
                        /* Slightly lifted fill so it reads as a panel on dark backgrounds */
                        background: rgba(255, 255, 255, 0.04);
                        /* Hairline light-gray outline */
                        border: 1px solid rgba(255, 255, 255, 0.16);
                        border-radius: 12px;
                    }
                    QLabel#panelTitle {
                        color: rgba(255, 255, 255, 0.85);
                        font-size: 12px;
                        font-weight: 600;
                    }
                    """)
