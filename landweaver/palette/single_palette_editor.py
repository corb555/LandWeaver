"""Single-ramp editor for the LandWeaver Palette workspace.

The editor uses :class:`SinglePaletteManager` and the same palette-buffer
operations as the Blend editor. Rendering and editing stay independent of the
render configuration's YAML editor.
"""

from __future__ import annotations

from collections.abc import Mapping
import math

from PySide6.QtCore import Qt, Signal, QSignalBlocker, QEvent
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QColorDialog, QDialog, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QSizePolicy,
    QTableWidget, QVBoxLayout, QWidget,
)

from landweaver.palette.color_table import HsvShiftDialog
from landweaver.palette.gradient_widget import RampGradientWidget
from landweaver.palette.inspection_values import InspectionValuesWidget, ramp_inspection_value
from landweaver.palette.palette_manager import SinglePaletteManager
from landweaver.palette.palette_selection import available_single_palettes


ROW_HEIGHT = 24
ELEVATION_WIDTH = 106
GRADIENT_WIDTH = 155
SWATCH_WIDTH = 180
TABLE_BORDER = "#45484b"
EDIT_ARROW = "▶"


class _SingleRampTable(QTableWidget):
    """Elevation and editable-color columns with no swatch selection overlay."""

    modified = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._buffer = None
        self._last_edited: float | None = None
        self._selected_elevation: float | None = None
        self.setObjectName("singlePaletteColorTable")
        self.setColumnCount(2)
        self.setShowGrid(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.verticalHeader().hide()
        self.horizontalHeader().hide()
        self.setStyleSheet("""
            QTableWidget#singlePaletteColorTable {
                background: #202124; border: 0; padding: 0;
            }
            QTableWidget#singlePaletteColorTable::item {
                border: 0; padding: 0; margin: 0;
            }
        """)
        horizontal = self.horizontalHeader()
        horizontal.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        horizontal.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.setColumnWidth(0, ELEVATION_WIDTH)
        self.setColumnWidth(1, SWATCH_WIDTH)
        self.setFixedWidth(ELEVATION_WIDTH + SWATCH_WIDTH + 2 * self.frameWidth())
        vertical = self.verticalHeader()
        vertical.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        vertical.setDefaultSectionSize(ROW_HEIGHT)
        vertical.setMinimumSectionSize(ROW_HEIGHT)

    def set_buffer(self, buffer: object) -> None:
        """Select the editable buffer and reset last-edit navigation."""
        self._buffer = buffer
        self._last_edited = None
        self._selected_elevation = None
        self.refresh()

    def refresh(self) -> None:
        """Reconstruct editor rows without changing underlying palette data."""
        elevations = sorted(self._buffer.elevations, reverse=True) if self._buffer else []
        self.setRowCount(len(elevations))
        for row, elevation in enumerate(elevations):
            value = QLineEdit(str(elevation), self)
            value.setObjectName("singlePaletteElevation")
            value.setToolTip("Elevation (meters). Editing changes this color stop's elevation.")
            if elevation == self._last_edited:
                arrow = QLabel(EDIT_ARROW, value)
                arrow.setStyleSheet("color: #C9D4DF; background: transparent; border: 0")
                arrow.setGeometry(2, 0, 14, ROW_HEIGHT)
                arrow.setAlignment(Qt.AlignmentFlag.AlignVCenter)
                value.setTextMargins(16, 0, 0, 0)
            value.editingFinished.connect(
                lambda old=elevation, widget=value: self._rename_elevation(old, widget.text())
            )
            value.setProperty("palette_elevation", elevation)
            value.installEventFilter(self)
            self.setCellWidget(row, 0, value)

            color = QColor(*self._buffer.get_color_at(elevation))
            swatch = QPushButton(self)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            swatch.setToolTip(f"Click to edit color at {elevation:g} m")
            swatch.setStyleSheet(
                f"background-color: {color.name(QColor.NameFormat.HexArgb)}; "
                f"border: 1px solid {TABLE_BORDER}; border-radius: 0; "
                "padding: 0; margin: 0;"
            )
            swatch.clicked.connect(lambda checked=False, e=elevation: self._edit_color(e))
            self.setCellWidget(row, 1, swatch)
        self.setFixedHeight(len(elevations) * ROW_HEIGHT + 2 * self.frameWidth())

    def eventFilter(self, watched: object, event: object) -> bool:
        """Track the elevation row clicked without painting a selection."""
        if (event.type() == QEvent.Type.MouseButtonPress
                and isinstance(watched, QLineEdit)
                and watched.property("palette_elevation") is not None):
            self._selected_elevation = float(watched.property("palette_elevation"))
        return super().eventFilter(watched, event)

    def selected_elevation(self) -> float | None:
        """Return the selected elevation for insertion and deletion."""
        return self._selected_elevation

    def _rename_elevation(self, old: float, entry: str) -> None:
        """Rename a stop, rejecting duplicates and invalid numbers."""
        try:
            new = float(entry)
            if not math.isfinite(new):
                raise ValueError("Elevation must be finite")
            if new == old:
                return
            if new in self._buffer.elevations:
                raise ValueError("This elevation already exists")
            for stop in self._buffer._data:
                if stop[0] == old:
                    stop[0] = new
                    break
            else:
                raise ValueError("Color stop not found")
            self._buffer._data.sort(key=lambda stop: stop[0])
            self._buffer.is_dirty = True
            self._last_edited = self._selected_elevation = new
            self.refresh()
            self.modified.emit()
        except (ValueError, TypeError) as exc:
            QMessageBox.warning(self, "Invalid Elevation", str(exc))
            self.refresh()

    def _edit_color(self, elevation: float) -> None:
        """Edit a color using the same native Qt picker as Blend."""
        original = QColor(*self._buffer.get_color_at(elevation))
        dialog = QColorDialog(original, self)
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        chosen = dialog.currentColor()
        if not chosen.isValid() or chosen == original:
            return
        self._buffer.update_or_add_stop(
            elevation, chosen.red(), chosen.green(), chosen.blue(), chosen.alpha()
        )
        self._last_edited = self._selected_elevation = elevation
        self.refresh()
        self.modified.emit()

    def insert_stop(self) -> None:
        """Insert an interpolated stop after the selected elevation."""
        elevations = sorted(self._buffer.elevations, reverse=True)
        selected = self._selected_elevation
        if selected in elevations:
            index = elevations.index(selected)
            new = ((selected + elevations[index + 1]) / 2
                   if index + 1 < len(elevations) else selected - 100)
        else:
            new = elevations[-1] - 100 if elevations else 1000.0
        if new in self._buffer.elevations:
            QMessageBox.warning(self, "Duplicate Elevation", f"Stop {new:g} already exists.")
            return
        self._buffer.update_or_add_stop(new, *self._buffer.get_color_at(new))
        self._last_edited = self._selected_elevation = new
        self.refresh()
        self.modified.emit()

    def delete_stop(self) -> None:
        """Delete the currently selected stop, keeping at least two."""
        selected = self._selected_elevation
        if selected is None:
            QMessageBox.information(self, "Select Elevation", "Click an elevation row first.")
            return
        if len(self._buffer.elevations) <= 2:
            QMessageBox.warning(self, "Minimum Stops", "At least two color stops are required.")
            return
        self._buffer.delete_stop(selected)
        self._selected_elevation = self._last_edited = None
        self.refresh()
        self.modified.emit()

    def shift_all(self, title: str) -> None:
        """Apply an HSV shift to the complete selected palette."""
        dialog = HsvShiftDialog(title=title, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        hue, saturation, value = dialog.get_values()
        if not any((hue, saturation, value)):
            return
        self._buffer.apply_hsv_shift(
            hue_shift_deg=hue, sat_shift_pct=saturation, val_shift_pct=value
        )
        self._last_edited = None
        self.refresh()
        self.modified.emit()


class SinglePaletteEditor(QWidget):
    """Edit a configured GDAL color ramp, with a synchronized gradient."""

    saved = Signal(str)

    def __init__(self, config_mgr: object, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config_mgr = config_mgr
        self._manager: SinglePaletteManager | None = None
        self._active_ref: str | None = None
        self.setObjectName("singlePaletteEditor")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        selector = QHBoxLayout()
        selector.setSpacing(8)
        selector.addWidget(QLabel("Palette:"))
        self.palette_combo = QComboBox(self)
        self.palette_combo.setMinimumWidth(235)
        selector.addWidget(self.palette_combo)
        selector.addStretch(1)
        layout.addLayout(selector)

        table_row = QHBoxLayout()
        table_row.setContentsMargins(0, 4, 0, 0)
        table_row.setSpacing(12)
        self.gradient = RampGradientWidget(self)
        self.table = _SingleRampTable(self)
        table_column = QVBoxLayout()
        table_column.setContentsMargins(0, 0, 0, 0)
        table_column.setSpacing(0)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(0)
        elevation_label = QLabel("Elevation (m)", self)
        elevation_label.setFixedWidth(ELEVATION_WIDTH)
        elevation_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.color_header = QPushButton("Color  ↕", self)
        self.color_header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.color_header.setToolTip("Click to shift hue, saturation or brightness for all colors")
        header.addWidget(elevation_label)
        self.color_header.setFixedWidth(SWATCH_WIDTH)
        header.addWidget(self.color_header)
        table_column.addLayout(header)
        table_column.addWidget(self.table)
        table_column.addStretch()

        gradient_column = QVBoxLayout()
        gradient_column.setContentsMargins(0, 0, 0, 0)
        gradient_column.setSpacing(0)
        gradient_column.addSpacing(self.color_header.sizeHint().height())
        gradient_column.addWidget(self.gradient)
        gradient_column.addStretch()
        table_row.addLayout(gradient_column)
        table_row.addLayout(table_column)
        table_row.addStretch(1)
        layout.addLayout(table_row)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.save_button = QPushButton("Save", self)
        self.insert_button = QPushButton("Insert Elevation Row", self)
        self.delete_button = QPushButton("Delete Selected Row", self)
        for button in (self.save_button, self.insert_button, self.delete_button):
            actions.addWidget(button)
        actions.addStretch(1)
        layout.addLayout(actions)
        self._inspection = {}
        blend = config_mgr.get_section("blend_editor") or {}
        self.inspection_values = InspectionValuesWidget(blend.get("inspect", {}), self)
        layout.addWidget(self.inspection_values)
        self.status = QLabel("", self)
        layout.addWidget(self.status)

        self.table.modified.connect(self._on_change)
        self.color_header.clicked.connect(self._shift_column)
        self.save_button.clicked.connect(self.save)
        self.insert_button.clicked.connect(self.table.insert_stop)
        self.delete_button.clicked.connect(self.table.delete_stop)
        self.palette_combo.currentIndexChanged.connect(self._on_palette_selected)
        layout.addStretch(1)

        self._populate_palettes()

    @property
    def is_dirty(self) -> bool:
        """Whether the active ramp contains unsaved edits."""
        return self._manager is not None and self._manager.is_dirty

    def _available_refs(self) -> list[str]:
        """Offer only ramps outside the shared-elevation Blend palette set."""
        surfaces = self._config_mgr.get_section("surfaces")
        files = self._config_mgr.get_section("files")
        blend_editor = self._config_mgr.get_section("blend_editor")
        if not isinstance(surfaces, Mapping) or not isinstance(files, Mapping):
            return []
        return available_single_palettes(surfaces, files, blend_editor)

    def _populate_palettes(self) -> None:
        """Update available ramps, retaining the active selection when allowed."""
        try:
            refs = self._available_refs()
        except ValueError as exc:
            # Fail closed: an invalid Blend declaration must not expose a
            # shared-elevation palette through the independent editor.
            refs = []
            empty_message = f"Invalid Blend palette configuration: {exc}"
        else:
            empty_message = "No independently editable color ramps are configured."

        current = self._active_ref if self._active_ref in refs else None
        target = current or (refs[0] if refs else None)
        with QSignalBlocker(self.palette_combo):
            self.palette_combo.clear()
            for ref in refs:
                self.palette_combo.addItem(ref.replace("_", " ").title(), ref)
            if target:
                self.palette_combo.setCurrentIndex(refs.index(target))

        if target:
            self._load_palette(target)
            self.palette_combo.setEnabled(True)
            self.color_header.setEnabled(True)
            self.insert_button.setEnabled(True)
            self.delete_button.setEnabled(True)
        else:
            self._manager = None
            self._active_ref = None
            self.table.set_buffer(None)
            self.gradient.set_buffer(None, 0)
            self.palette_combo.setEnabled(False)
            self.color_header.setEnabled(False)
            self.insert_button.setEnabled(False)
            self.delete_button.setEnabled(False)
            self.save_button.setEnabled(False)
            self.status.setText(empty_message)

    def _load_palette(self, ref: str) -> bool:
        """Load one palette into a new manager without touching other buffers."""
        try:
            manager = SinglePaletteManager(self._config_mgr, ref)
            manager.start()
        except Exception as exc:
            self._set_error(f"Unable to load {ref}: {exc}")
            return False
        self._manager = manager
        self._active_ref = ref
        self.table.set_buffer(manager.buffer)
        self._on_change()
        return True

    def _set_error(self, message: str) -> None:
        self.status.setText(message)
        QMessageBox.warning(self, "Palette Editor", message)

    def _on_palette_selected(self, index: int) -> None:
        """Protect unsaved work before navigating to another palette."""
        ref = self.palette_combo.itemData(index)
        if not ref or ref == self._active_ref:
            return
        previous = self._active_ref
        if self.is_dirty:
            choice = QMessageBox.question(
                self, "Unsaved Palette Changes",
                "Save changes before switching palettes?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if choice == QMessageBox.StandardButton.Cancel:
                self._restore_selection(previous)
                return
            if choice == QMessageBox.StandardButton.Save and not self.save():
                self._restore_selection(previous)
                return
        if not self._load_palette(ref):
            self._restore_selection(previous)

    def _restore_selection(self, ref: str | None) -> None:
        with QSignalBlocker(self.palette_combo):
            index = self.palette_combo.findData(ref)
            if index >= 0:
                self.palette_combo.setCurrentIndex(index)

    def _on_change(self) -> None:
        if self._manager is None:
            return
        self.gradient.set_buffer(self._manager.buffer, self.table.rowCount(), ROW_HEIGHT)
        self._update_inspected_color()
        self.save_button.setEnabled(self.is_dirty)
        self.status.setText("Unsaved changes" if self.is_dirty else "")

    def apply_inspection_results(self, results: dict) -> None:
        """Display the shared inspection without changing selected palette."""
        self._inspection = results
        self.inspection_values.apply_results(results)
        self._update_inspected_color()

    def _update_inspected_color(self) -> None:
        value = ramp_inspection_value(self._config_mgr, [self._active_ref], self._inspection) if self._manager else None
        self.gradient.set_inspected_value(value)
        self.inspection_values.set_color(self._manager.buffer.get_color_at(value) if value is not None else None)

    def _shift_column(self) -> None:
        if self._manager is not None:
            self.table.shift_all(self._manager.label)

    def save(self) -> bool:
        """Save only the selected palette, leaving other palettes untouched."""
        if self._manager is None or not self.is_dirty:
            return True
        try:
            message = self._manager.save_palette_files()
        except Exception as exc:
            self._set_error(f"Save failed: {exc}")
            return False
        self._on_change()
        self.status.setText(message)
        self.saved.emit(self._active_ref or "")
        return True

    def refresh_from_disk(self) -> bool:
        """Reload the selected palette when returning from another workspace."""
        if self.is_dirty:
            return False
        if self._active_ref is None:
            return True
        self._populate_palettes()
        return self._manager is not None or self.palette_combo.count() == 0
