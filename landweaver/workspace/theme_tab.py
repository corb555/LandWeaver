"""Theme workspace: source-specific YAML plus source-independent palette.

The left editor selects a configured classification source.
The right QML palette editor synchronizes against the merged theme registry
configured in ``render.yml``.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from geo_framework.classification import merge_category_value_sources
from geo_framework.config_workspace_tab import ConfigWorkspaceTab
from landweaver.palette.qml_palette_editor import QmlPaletteEditorWidget
from landweaver.workspace.theme_settings_panel import ThemeSettingsPanel
from landweaverserver.render.render_config import RenderConfig


class _UnavailableEditor(QWidget):
    """Non-fatal placeholder for an unconfigured or missing theme file."""

    def __init__(self, title: str, details: str) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        label = QLabel(f"{title} unavailable:\n{details}", self)
        label.setWordWrap(True)
        layout.addWidget(label)
        layout.addStretch()

    def has_unsaved_changes(self) -> bool:
        """Unavailable editors cannot contain staged changes."""
        return False

    def save_if_dirty(self) -> bool:
        """An unavailable editor has nothing to save."""
        return True


class ThemeTab(ConfigWorkspaceTab):
    """Coordinate the theme source editor and shared QML palette editor.

    The ``theme_registry`` section of render.yml is application metadata for
    the Theme workspace, not a rendering operation. Select a classification
    source to edit its YAML definitions. The shared palette combines category
    values from all configured sources, not just the currently selected one.

    Configuration:
        sources:
            Nonempty list of unique, nonblank logical file keys declared
            under ``files``. Each identifies a classification YAML file.
            List order determines the source selector order, with the first
            source selected initially. All listed sources contribute category
            values to the shared palette referenced by ``files.theme_qml``.

    Args:
        config_mgr: Validated RenderConfig owning the configured file paths.
        parent: Parent widget.
        documentation_provider: Optional GeoFramework Help catalog provider.
    """

    def __init__(self, config_mgr: RenderConfig, parent: QWidget | None = None,
                 *, documentation_provider=None, config_error: Exception | None = None):
        self._config_mgr = config_mgr
        self._documentation_provider = documentation_provider
        self._yaml_issue = None
        self._source_keys = []
        try:
            registry = config_mgr.get_global("theme_registry", {})
            keys = registry.get("sources") if isinstance(registry, dict) else None
            if (not isinstance(keys, list) or not keys or
                    any(not isinstance(key, str) or not key.strip() for key in keys)
                    or len(set(keys)) != len(keys)):
                raise ValueError("theme_registry.sources must contain unique file keys.")
            self._source_keys = list(keys)
            editor = self._make_editor(keys[0], config_error)
        except (OSError, ValueError, KeyError) as exc:
            self._yaml_issue = str(exc)
            editor = _UnavailableEditor("Theme registry", str(exc))
        super().__init__(editor, parent)
        self.yaml_editor = editor
        self._active_index = 0
        self.palette_editor = None
        controls = QWidget(self)
        layout = QHBoxLayout(controls)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Theme source:"))
        self.source_selector = QComboBox(controls)
        for key in self._source_keys:
            self.source_selector.addItem(key, key)
        self.source_selector.setEnabled(len(self._source_keys) > 1)
        layout.addWidget(self.source_selector)
        layout.addStretch()
        self.set_action_panel(controls)
        self.source_selector.currentIndexChanged.connect(self._switch_source)
        self._connect_editor(editor)
        try:
            path = config_mgr.resolve_file("theme_qml", used_by="Theme QML Palette", require_exists=True)
            self.palette_editor = QmlPaletteEditorWidget(qml_path=path)
        except (OSError, ValueError, KeyError) as exc:
            self.set_output_panel(_UnavailableEditor("QML palette", str(exc)))
        else:
            self.set_output_panel(self.palette_editor)
            self.palette_editor.set_yaml_callbacks(
                ensure_yaml_saved=self._save_yaml_before_palette,
                category_values_provider=self._category_values,
            )
            self._refresh_palette_from_yaml()

    def _make_editor(self, key: str, config_error=None) -> QWidget:
        """Construct the source editor or a recoverable missing-file placeholder."""
        try:
            path = self._config_mgr.resolve_file(key, used_by="Theme Registry", require_exists=True)
        except (OSError, ValueError, KeyError) as exc:
            return _UnavailableEditor(key, str(exc))
        return ThemeSettingsPanel(path, config_error,
                                  documentation_provider=self._documentation_provider)

    def _connect_editor(self, editor: QWidget) -> None:
        if isinstance(editor, ThemeSettingsPanel):
            editor.configuration_changed.connect(self._refresh_palette_from_yaml)

    def _switch_source(self, index: int) -> None:
        """Save or discard the active source before replacing its editor."""
        if index < 0 or index == self._active_index:
            return
        old = self.yaml_editor
        if not old.save_if_dirty():
            with QSignalBlocker(self.source_selector):
                self.source_selector.setCurrentIndex(self._active_index)
            return
        try:
            replacement = self._make_editor(self._source_keys[index])
        except Exception as exc:
            QMessageBox.critical(self, "Theme source unavailable", str(exc))
            with QSignalBlocker(self.source_selector):
                self.source_selector.setCurrentIndex(self._active_index)
            return
        if isinstance(old, ThemeSettingsPanel):
            old.configuration_changed.disconnect(self._refresh_palette_from_yaml)
        self.set_settings_panel(replacement)
        self.yaml_editor = replacement
        self._active_index = index
        self._connect_editor(replacement)
        old.deleteLater()
        self._refresh_palette_from_yaml()

    def _category_values(self) -> dict[str, int]:
        """Resolve and merge every configured source, not just the selected one."""
        if not self._source_keys:
            raise ValueError(self._yaml_issue or "No theme sources configured.")
        paths = []
        for key in self._source_keys:
            try:
                paths.append(Path(self._config_mgr.resolve_file(
                    key, used_by="Theme Registry", require_exists=True)))
            except Exception as exc:
                raise ValueError(f"Theme registry source {key!r}: {exc}") from exc
        return merge_category_value_sources(paths)

    def _refresh_palette_from_yaml(self, *_args) -> None:
        """Refresh the shared palette without discarding staged palette edits."""
        if self.palette_editor is not None:
            self.palette_editor.refresh_category_values()

    def _save_yaml_before_palette(self) -> bool:
        """Complete YAML's existing save-if-dirty workflow before QML save."""
        if not isinstance(self.yaml_editor, ThemeSettingsPanel):
            QMessageBox.warning(
                self, "YAML unavailable", self._yaml_issue or "Theme YAML is unavailable."
            )
            return False
        if not self.yaml_editor.save_if_dirty():
            return False
        if self.yaml_editor.has_unsaved_changes():
            QMessageBox.warning(
                self,
                "YAML not saved",
                "Save or revert pending theme-registry edits before saving the QML palette.",
            )
            return False
        return not self.yaml_editor.is_in_recovery and not self.yaml_editor.error_count

    def has_unsaved_changes(self) -> bool:
        """Check staged edits in both YAML and QML editors."""
        return super().has_unsaved_changes() or bool(
            self.palette_editor is not None and self.palette_editor.is_dirty
        )

    def save_if_dirty(self) -> bool:
        """Use the normal YAML lifecycle, then protect unsaved QML edits."""
        if not super().save_if_dirty():
            return False
        palette = self.palette_editor
        if palette is None or not palette.is_dirty:
            return True

        response = QMessageBox.warning(
            self,
            "Unsaved Theme Palette",
            "The QML palette has unsaved changes.",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if response == QMessageBox.StandardButton.Save:
            return palette.on_save()
        if response == QMessageBox.StandardButton.Discard:
            return palette.discard_changes()
        return False
