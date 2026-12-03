"""Qt6 editor for QGIS categorical palettes with theme-registry IDs."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer, QByteArray, QSize
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractItemView, QColorDialog, QComboBox, QHBoxLayout, QHeaderView,
    QLabel, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from landweaver.palette.qml_config import PaletteEntry, QmlPalette

if TYPE_CHECKING:
    from landweaverserver.render.render_config import RenderConfig

CategoryProvider = Callable[[], Mapping[str, int]]
YamlSaveCallback = Callable[[], bool]
COLOR_BUTTON_HEIGHT = 28
TRASH_ICON_SIZE = 18
TRASH_ICON_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"
    viewBox="0 0 24 24" fill="none" stroke="#cccccc" stroke-width="2"
    stroke-linecap="round" stroke-linejoin="round">
    <path d="M3 6h18"/>
    <path d="M8 6V4h8v2"/>
    <path d="M19 6l-1 14H6L5 6"/>
    <path d="M10 10v6M14 10v6"/>
</svg>"""


def _trash_icon() -> QIcon:
    """Hand draw a vector trash icon using QtSvg, instead of using the Lucide asset."""
    renderer = QSvgRenderer(QByteArray(TRASH_ICON_SVG))
    if not renderer.isValid():
        raise ValueError("Invalid embedded trash icon SVG.")
    pixmap = QPixmap(TRASH_ICON_SIZE, TRASH_ICON_SIZE)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        renderer.render(painter)
    finally:
        painter.end()
    return QIcon(pixmap)



class QmlPaletteEditorWidget(QWidget):
    """Edit QML labels, colors, and alpha with class IDs resolved from the theme registry.

    The widget never reads classification files itself. ThemeTab supplies two callbacks:
    ``ensure_yaml_saved`` handles the source editor's save-if-dirty flow, and
    ``category_values_provider`` returns validated authoritative categories from the configured theme registry.
    Existing callers may still pass ``max_columns, config_mgr`` positionally;
    ``max_columns`` is ignored by the new vertical layout.

    Args:
        max_columns: Deprecated horizontal-grid column count.
        config_mgr: Resolver for the ``theme_qml`` configuration file.
        qml_path: Explicit QML path for standalone use or tests.
        category_values_provider: Return validated class-name-to-ID mapping.
        ensure_yaml_saved: Return False if source save/validation was canceled.
    """

    def __init__(
        self,
        max_columns: int | None = None,
        config_mgr: RenderConfig | None = None,
        *,
        qml_path: str | Path | None = None,
        category_values_provider: CategoryProvider | None = None,
        ensure_yaml_saved: YamlSaveCallback | None = None,
    ) -> None:
        super().__init__()
        if qml_path is None and config_mgr is None:
            raise ValueError("Provide either qml_path or config_mgr.")
        self.filename = str(qml_path if qml_path is not None else config_mgr.resolve_file(
            "theme_qml", used_by="Qml Palette Editor"))
        self._palette: QmlPalette | None = None
        self._saved_entries: tuple[PaletteEntry, ...] = ()
        self._is_dirty = False
        self._category_values_provider = category_values_provider
        self._ensure_yaml_saved = ensure_yaml_saved
        self._category_values: dict[str, int] = {}
        self._loading_table = False
        self._labels: dict[int, str] = {}
        self._label_editors: dict[int, QComboBox] = {}
        self._id_items: dict[int, QTableWidgetItem] = {}
        self._color_buttons: dict[int, QPushButton] = {}
        self._remove_icon = _trash_icon()

        root = QVBoxLayout(self)
        self.table = QTableWidget(0, 4, self)
        self.table.setHorizontalHeaderLabels(("Class                       ", "ID", "Color    ", ""))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self.table, stretch=1)

        controls = QHBoxLayout()
        self.btn_save = QPushButton("Save Palette", self)
        self.btn_add = QPushButton("Add Missing Classes", self)
        self.btn_refresh = QPushButton("Refresh IDs", self)
        controls.addWidget(self.btn_save)
        controls.addWidget(self.btn_add)
        controls.addWidget(self.btn_refresh)
        controls.addStretch(1)
        self.status = QLabel("", self)
        controls.addWidget(self.status)
        root.addLayout(controls)
        self.btn_save.clicked.connect(self.on_save)
        self.btn_add.clicked.connect(self.add_missing_classes)
        self.btn_refresh.clicked.connect(self.refresh_category_values)
        self.on_load()

    def set_yaml_callbacks(
        self,
        *,
        category_values_provider: CategoryProvider,
        ensure_yaml_saved: YamlSaveCallback,
    ) -> None:
        """Connect ThemeTab's existing theme-registry validation/save infrastructure.

        Args:
            category_values_provider: Return authoritative class IDs.
            ensure_yaml_saved: Confirm or save pending source edits.
        """
        self._category_values_provider = category_values_provider
        self._ensure_yaml_saved = ensure_yaml_saved
        self.refresh_category_values()

    @property
    def is_dirty(self) -> bool:
        """Whether palette edits remain unsaved."""
        return self._is_dirty

    def _set_dirty(self, dirty: bool) -> None:
        """Update dirty state and save availability."""
        self._is_dirty = dirty
        self.btn_save.setEnabled(dirty)

    def _current_entries(self) -> list[PaletteEntry]:
        """Return staged labels and colors in original QML entry order."""
        if self._palette is None:
            return []
        return [replace(entry, label=self._labels.get(index, entry.label))
                for index, entry in enumerate(self._palette.entries)]

    def _recalculate_dirty(self) -> None:
        """Track changes accurately, including edits reverted to original values."""
        staged = self._current_entries()
        ids_outdated = any(
            entry.label in self._category_values
            and entry.value != str(self._category_values[entry.label])
            for entry in staged
        )
        self._set_dirty(tuple(staged) != self._saved_entries or ids_outdated)

    def on_load(self) -> None:
        """Load the existing QML palette without discarding it on load failure."""
        if self._is_dirty:
            answer = QMessageBox.question(
                self, "Discard palette changes?", "Reload and discard unsaved palette edits?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            palette = QmlPalette(Path(self.filename))
            palette.load()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Palette load failed", str(exc))
            return
        self._palette = palette
        self._saved_entries = tuple(palette.entries)
        self._labels = {index: entry.label for index, entry in enumerate(palette.entries)}
        self._set_dirty(False)
        self._try_refresh_categories()
        self._rebuild_table()
        self.status.setText(Path(self.filename).name)

    def _try_refresh_categories(self) -> bool:
        """Refresh the cached mapping only on successful provider validation."""
        if self._category_values_provider is None:
            return False
        try:
            categories = QmlPalette._validate_categories(self._category_values_provider())
        except (ValueError, TypeError, OSError, KeyError, RuntimeError) as exc:
            self._category_values = {}
            self.status.setText(f"Theme registry unavailable: {exc}")
            return False
        self._category_values = categories
        if self._palette is not None:
            self._recalculate_dirty()
        return True

    def refresh_category_values(self) -> bool:
        """Refresh displayed IDs after theme-registry changes without losing palette edits."""
        success = self._try_refresh_categories()
        self._rebuild_table()
        if success:
            self.status.setText("IDs refreshed from validated theme registry")
        return success

    def _rebuild_table(self) -> None:
        """Display entries by authoritative numeric ID, then class name.

        Unresolved labels have no numeric ID and sort after resolved classes.
        The underlying QML entries retain their original file order.
        """
        if self._palette is None:
            return
        entries = self._current_entries()
        indices = sorted(
            range(len(entries)),
            key=lambda i: (
                self._category_values.get(entries[i].label) is None,
                self._category_values.get(entries[i].label, 0),
                entries[i].label.casefold(),
                i,
            ),
        )
        self._loading_table = True
        try:
            self.table.setRowCount(0)
            self._label_editors.clear()
            self._id_items.clear()
            self._color_buttons.clear()
            self.table.setRowCount(len(indices))
            for row, index in enumerate(indices):
                entry = entries[index]
                name = QComboBox(self.table)
                name.setEditable(True)
                name.addItems(sorted(self._category_values, key=str.casefold))
                name.setCurrentText(entry.label)
                name.setToolTip("Choose a class declared in the configured theme registry")
                name.currentTextChanged.connect(
                    lambda text, source_index=index: self._on_label_changed(source_index, text))
                name.lineEdit().editingFinished.connect(self._sort_after_edit)
                self.table.setCellWidget(row, 0, name)
                self._label_editors[index] = name

                category_id = self._category_values.get(entry.label)
                shown_id = str(category_id) if category_id is not None else ""
                id_item = QTableWidgetItem(shown_id)
                id_item.setFlags(id_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if category_id is None:
                    id_item.setToolTip("Label not found in current validated theme registry")
                self.table.setItem(row, 1, id_item)
                self._id_items[index] = id_item

                button = QPushButton(self.table)
                button.setMinimumHeight(COLOR_BUTTON_HEIGHT)
                self._paint_color_button(button, entry)
                button.clicked.connect(lambda _checked=False, source_index=index:
                                       self._edit_color(source_index))
                self.table.setCellWidget(row, 2, button)
                self._color_buttons[index] = button

                remove = QPushButton(self.table)
                remove.setIcon(self._remove_icon)
                remove.setIconSize(QSize(TRASH_ICON_SIZE, TRASH_ICON_SIZE))
                remove.setToolTip(f"Remove palette entry: {entry.label}")
                remove.setAccessibleName(f"Remove {entry.label}")
                remove.clicked.connect(lambda _checked=False, source_index=index:
                                       self._remove_entry(source_index))
                self.table.setCellWidget(row, 3, remove)
            self.table.resizeRowsToContents()
        finally:
            self._loading_table = False

    def _on_label_changed(self, index: int, name: str) -> None:
        """Stage a label edit and immediately refresh its read-only ID."""
        if self._loading_table:
            return
        self._labels[index] = name
        item = self._id_items.get(index)
        if item is not None:
            category_id = self._category_values.get(name)
            item.setText(str(category_id) if category_id is not None else "")
            item.setToolTip("" if category_id is not None else
                            "Label not found in current validated theme registry")
        self._recalculate_dirty()

    def _sort_after_edit(self) -> None:
        """Queue sorting after Qt completes the active editor's focus event."""
        if not self._loading_table:
            QTimer.singleShot(0, self._rebuild_table)

    def _edit_color(self, index: int) -> None:
        """Edit RGB and alpha for a stable file-order row."""
        if self._palette is None:
            return
        entry = self._palette.entries[index]
        initial = self._entry_qcolor(entry)
        selected = QColorDialog.getColor(
            initial, self, f"Color: {self._labels.get(index, entry.label)}",
            QColorDialog.ColorDialogOption.ShowAlphaChannel,
        )
        if not selected.isValid() or selected.rgba() == initial.rgba():
            return
        self._palette.update_color_at(
            index, color_hex=selected.name(QColor.NameFormat.HexRgb), alpha=selected.alpha())
        self._paint_color_button(self._color_buttons[index], self._current_entries()[index])
        self._recalculate_dirty()

    def _remove_entry(self, index: int) -> None:
        """Remove a QML row while preserving all other staged labels/colors."""
        if self._palette is None:
            return
        staged = self._current_entries()
        staged.pop(index)
        self._palette.entries = staged
        self._labels = {i: entry.label for i, entry in enumerate(staged)}
        self._recalculate_dirty()
        self._rebuild_table()

    def add_missing_classes(self) -> None:
        """Append missing theme-registry classes with explicit placeholder colors."""
        if self._palette is None or not self._try_refresh_categories():
            QMessageBox.warning(self, "Categories unavailable", "Validate the theme registry source before adding classes.")
            return
        previous = self._current_entries()
        existing = {entry.label for entry in previous}
        for name in sorted(self._category_values.keys() - existing, key=str.casefold):
            previous.append(PaletteEntry(name, str(self._category_values[name]), "#000000", 255))
        added = len(previous) - len(self._palette.entries)
        if not added:
            self.status.setText("All theme-registry classes already have palette entries")
            return
        self._palette.entries = previous
        self._labels = {i: entry.label for i, entry in enumerate(previous)}
        self._recalculate_dirty()
        self._rebuild_table()
        self.status.setText(f"Added {added} class(es); choose colors before saving")

    def discard_changes(self) -> bool:
        """Reload persisted palette data and discard staged edits without prompting.

        Returns:
            True if the saved palette was restored; False if loading failed.
        """
        if self._palette is None:
            return True
        try:
            replacement = QmlPalette(Path(self.filename))
            replacement.load()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Palette reload failed", str(exc))
            return False
        self._palette = replacement
        self._saved_entries = tuple(replacement.entries)
        self._labels = {i: entry.label for i, entry in enumerate(replacement.entries)}
        self._set_dirty(False)
        self._try_refresh_categories()
        self._rebuild_table()
        self.status.setText(f"Reloaded: {replacement.qml_path.name}")
        return True

    def on_save(self) -> bool:
        """Save source YAML first; resolve all QML labels/IDs; atomically save QML.

        Returns:
            True if clean or saved, False if validation/save failed or canceled.
        """
        if self._palette is None:
            QMessageBox.warning(self, "Nothing to save", "Load a QML palette first.")
            return False
        if not self._is_dirty:
            return True
        if self._ensure_yaml_saved is None or self._category_values_provider is None:
            QMessageBox.warning(self, "YAML unavailable", "ThemeTab must supply the theme-registry save and category lookup callbacks.")
            return False
        try:
            if not self._ensure_yaml_saved():
                return False
            categories = QmlPalette._validate_categories(self._category_values_provider())
            staged = self._current_entries()
            resolved = QmlPalette.synchronized_entries(staged, categories)
            self._palette.write(entries=resolved)
        except (ValueError, TypeError, KeyError, OSError, RuntimeError) as exc:
            QMessageBox.critical(self, "Palette save failed", str(exc))
            return False
        self._category_values = dict(categories)
        self._labels = {index: entry.label for index, entry in enumerate(self._palette.entries)}
        self._saved_entries = tuple(self._palette.entries)
        self._set_dirty(False)
        self._rebuild_table()
        self.status.setText(f"Saved: {self._palette.qml_path.name}")
        return True

    @staticmethod
    def _entry_qcolor(entry: PaletteEntry) -> QColor:
        """Convert a model entry to a Qt color including alpha."""
        color = QColor(entry.color_hex)
        color.setAlpha(entry.alpha)
        return color

    @classmethod
    def _paint_color_button(cls, button: QPushButton, entry: PaletteEntry) -> None:
        """Render a swatch and describe its current RGBA value."""
        color = cls._entry_qcolor(entry)
        button.setToolTip(f"RGB {entry.color_hex}; alpha {entry.alpha}")
        button.setText("")
        button.setStyleSheet(
            f"QPushButton {{ background-color: rgba({color.red()}, {color.green()}, "
            f"{color.blue()}, {color.alpha()}); border: 1px solid #666; }}")
