from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QColor, QMouseEvent
from PySide6.QtWidgets import (QVBoxLayout, QTableWidget, QLineEdit, QWidget, QGridLayout, QLabel,
                               QDialog, QDialogButtonBox, QSpinBox, QHeaderView, QPushButton,
                               QColorDialog, QSizePolicy, QAbstractItemView, )

from landweaver.palette.palette_manager import BlendedPaletteManager

SPACER_COLS = 1
ELEV_COLS = 1
MIX_COLS = 3
PALETTE_COLS = 4
TOTAL_COLS = ELEV_COLS + MIX_COLS + PALETTE_COLS + 2  # View/edit gap and trailing spacer.
ROW_HEIGHT = 24
ELEVATION_WIDTH = 96
GROUP_SPACER_WIDTH = 16
TRAILING_SPACER_WIDTH = 8
EDIT_ARROW = "▶"



class ColorTableWidget(QTableWidget):
    """Table showing managed palette colors and diagnostics."""

    data_modified = Signal()

    EDITABLE_COLUMNS = {
        5: "group1_pal1", 6: "group1_pal2", 7: "group2_pal1", 8: "group2_pal2",
    }

    MIX_COLUMNS = {
        1: "final", 2: "group1_mix", 3: "group2_mix",
    }

    def __init__(
            self, manager: BlendedPaletteManager, parent=None, ):
        super().__init__(parent)
        self.mgr = manager
        self.setObjectName("blendPaletteColorTable")
        self.setShowGrid(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        # Blend-only table rules; generic QTableWidget themes must not add padding.
        self.setStyleSheet("""
            QTableWidget#blendPaletteColorTable {
                background: #202124;
                border: 0;
                padding: 0;
                gridline-color: transparent;
            }
            QTableWidget#blendPaletteColorTable::item {
                border: 0;
                padding: 0;
                margin: 0;
            }
        """)
        self.setColumnCount(TOTAL_COLS)

        self.last_edited_elev = None
        self.last_edited_col = None

        self._setup_resizing()
        self.horizontalHeader().hide()
        self.verticalHeader().hide()

    def refresh(self):
        """Rebuild the table rows from the current manager data."""
        elevations = sorted(self.mgr.get_master_elevations(), reverse=True, )
        self.setRowCount(len(elevations))

        for row_idx, elevation in enumerate(elevations):
            data = self.mgr.calculate_row(elevation)

            edit_elev = QLineEdit(str(elevation))
            edit_elev.setObjectName("blendElevationCell")
            # Keep the marker out of the swatches (and out of the editable number).
            if elevation == self.last_edited_elev:
                marker = QLabel(EDIT_ARROW, edit_elev)
                marker.setObjectName("blendLastEditedArrow")
                marker.setStyleSheet("color: #C9D4DF; background: transparent; border: 0;")
                marker.setGeometry(2, 0, 12, ROW_HEIGHT)
                marker.setAlignment(Qt.AlignmentFlag.AlignVCenter)
                edit_elev.setTextMargins(15, 0, 0, 0)
                marker.show()
            edit_elev.editingFinished.connect(
                lambda r=row_idx, old_e=elevation: self._on_elev_edit(r, old_e, ))
            self.setCellWidget(row_idx, 0, edit_elev)

            self._update_mix_cells(row_idx, data)

            self.setCellWidget(row_idx, 4, self._create_spacer(), )
            self.setCellWidget(row_idx, 9, self._create_spacer(), )

            for col_idx, buffer_key in self.EDITABLE_COLUMNS.items():
                color_button = self._create_color_button(elevation, buffer_key, data[buffer_key],
                                                         col_idx, )
                self.setCellWidget(row_idx, col_idx, color_button, )

        self._apply_last_edit_highlight()
        self._update_content_height()

    def shift_palette_column(self, col_idx: int) -> None:
        """Open the shift dialog for an editable palette column."""
        buffer_key = self.EDITABLE_COLUMNS.get(col_idx)
        if buffer_key is None:
            return

        title = self._header_title_for_column(col_idx)
        dialog = HsvShiftDialog(title=title, parent=self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        hue_shift_deg, sat_shift_pct, val_shift_pct = dialog.get_values()

        if (hue_shift_deg == 0 and sat_shift_pct == 0 and val_shift_pct == 0):
            return

        self.mgr.buffers[buffer_key].apply_hsv_shift(hue_shift_deg=hue_shift_deg,
                                                     sat_shift_pct=sat_shift_pct,
                                                     val_shift_pct=val_shift_pct, )

        self.last_edited_elev = None
        self.last_edited_col = col_idx

        self.refresh()
        self.data_modified.emit()

    def _header_title_for_column(self, col_idx: int) -> str:
        """Return the configured display name for an editable column."""
        buffer_key = self.EDITABLE_COLUMNS.get(col_idx)

        titles = {
            "group1_pal1": (f"{self.mgr.group1_label} "
                            f"{self.mgr.palette1_label}"),
            "group1_pal2": (f"{self.mgr.group1_label} "
                            f"{self.mgr.palette2_label}"),
            "group2_pal1": (f"{self.mgr.group2_label} "
                            f"{self.mgr.palette1_label}"),
            "group2_pal2": (f"{self.mgr.group2_label} "
                            f"{self.mgr.palette2_label}"),
        }

        return titles.get(buffer_key, f"Column {col_idx}")

    def _apply_last_edit_highlight(self) -> None:
        """Track the edited row without painting over the palette colors."""
        if self.last_edited_elev is None:
            return
        for row in range(self.rowCount()):
            if self._get_elev_at_row(row) == self.last_edited_elev:
                # Preserve the current row for Insert/Delete actions.
                self.setCurrentCell(row, 0)
                break

    def _update_content_height(self) -> None:
        """Size the table to its rows instead of stretching to the window."""
        self.setFixedHeight(self.rowCount() * ROW_HEIGHT + 2 * self.frameWidth())

    def palette_rows_height(self) -> int:
        """Return the exact height of the color rows in logical pixels."""
        return sum(self.rowHeight(row) for row in range(self.rowCount()))

    def update_live_mixes(self):
        """Update blend outputs without rebuilding the table."""
        for row in range(self.rowCount()):
            elevation = self._get_elev_at_row(row)
            data = self.mgr.calculate_row(elevation)
            self._update_mix_cells(row, data)

    def _update_mix_cells(self, row: int, data: dict) -> None:
        """Update final, group 1, and group 2 blend output cells."""
        for col_idx, data_key in self.MIX_COLUMNS.items():
            color = QColor(*data[data_key])

            label = QLabel()
            label.setObjectName("paletteMixCell")
            label.setStyleSheet(f"background-color: {color.name()}; "
                                "border: 1px solid #45484b; "
                                "border-radius: 0; "
                                "padding: 0; "
                                "margin: 0;")

            self.setCellWidget(row, col_idx, label)

    def _on_elev_edit(self, row, old_e):
        try:
            new_e = float(self.cellWidget(row, 0).text())
            if new_e != old_e:
                self.last_edited_elev = new_e
                self.last_edited_col = 0

                self.mgr.sync_elevation_change(old_e, new_e)
                self.refresh()
                self.data_modified.emit()
        except ValueError:
            self.refresh()

    def _create_spacer(self):
        lbl = QLabel()
        lbl.setStyleSheet("background-color: #222; border-left: 1px solid #111;")
        return lbl

    def _setup_resizing(self):
        h = self.horizontalHeader()
        v = self.verticalHeader()

        v.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        v.setDefaultSectionSize(ROW_HEIGHT)
        v.setMinimumSectionSize(20)

        h.setMinimumSectionSize(TRAILING_SPACER_WIDTH)
        self.setColumnWidth(0, ELEVATION_WIDTH)
        self.setColumnWidth(4, GROUP_SPACER_WIDTH)
        self.setColumnWidth(9, TRAILING_SPACER_WIDTH)

        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        for i in [4, 9]:
            h.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
        for i in [1, 2, 3, 5, 6, 7, 8]:
            h.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)

    def _create_color_button(self, elev, buf_key, rgba, col_idx):
        btn = QPushButton()
        btn.setObjectName("blendPaletteColorCell")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setToolTip(f"Click to edit {self._header_title_for_column(col_idx)} at {elev:g} m")
        btn.setStyleSheet(f"background-color: {QColor(*rgba).name()}; "
                          "border: 1px solid #45484b; "
                          "border-radius: 0; "
                          "padding: 0; "
                          "margin: 0;")

        if not self.mgr.buffers[buf_key].has_stop(elev):
            btn.setText("auto")
            btn.setStyleSheet(btn.styleSheet() + "color: rgba(255,255,255,80); font-size: 9px;")

        btn.clicked.connect(lambda: self._on_color_click(buf_key, elev, col_idx))
        return btn

    def _on_color_click(self, buf_key, elev, col_idx):
        current = self.mgr.buffers[buf_key].get_color_at(elev)
        dialog = QColorDialog(QColor(*current), self)
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)

        if dialog.exec() and dialog.currentColor().isValid() and dialog.currentColor() != QColor(*current):
            self.last_edited_elev = elev
            self.last_edited_col = col_idx

            new = dialog.currentColor()
            self.mgr.buffers[buf_key].update_or_add_stop(elev, new.red(), new.green(), new.blue(),
                                                         new.alpha())
            self.refresh()
            self.data_modified.emit()

    def _get_elev_at_row(self, row):
        return float(self.cellWidget(row, 0).text())


class ColorTableHeader(QWidget):
    """Header widget for the color table editor."""

    edit_column_requested = Signal(int)

    SAT_START_COL = 10
    SAT_END_COL = 13
    DIAG_START_COL = 14
    SPACER_COLUMNS = (4, 9)
    DIAG_MIN_WIDTH = 42
    SPACER_MIN_WIDTH = 12
    EDITABLE_HEADER_COLUMNS = {5, 6, 7, 8}

    def __init__(self, labels, parent=None):
        super().__init__(parent)

        zzz = xyz

        self.layout = QGridLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setHorizontalSpacing(1)
        self.layout.setVerticalSpacing(0)

        self.base_style = """
            QLabel {
                background-color: #333;
                color: #ddd;
                border: 1px solid #222;
                padding: 1px;
                font-size: 10px;
                font-weight: bold;
            }
        """
        self.diag_style = self.base_style + "QLabel { color: #88ff88; }"
        self.sat_style = self.base_style + "QLabel { color: #aaa; }"
        self.clickable_style = self.base_style + """
            QLabel:hover {
                background-color: #46515f;
                color: #ffffff;
                border: 1px solid #67A7F3;
            }
        """

        self.labels = labels
        self.row_1_groups = [  # ELEV
            {"text": "", "row": 0, "col": 0, "col_span": 1, "style": "base"},
            # MIX Columns (span 3)
            {"text": "Outputs", "row": 0, "col": 1, "col_span": 3, "style": "base"},  # separator
            {"text": "", "row": 0, "col": 4, "col_span": 1, "style": "base"},  # Edit columns
            {"text": "--EDIT--", "row": 0, "col": 5, "col_span": 4, "style": "base"},  # separator
            {"text": "", "row": 0, "col": 9, "col_span": 1, "style": "base"},
            # Saturation/Brightness Values (span 4 times 2)
            {"text": "Saturation", "row": 0, "col": 10, "col_span": 4, "style": "sat"},
            {"text": "Brightness", "row": 0, "col": 14, "col_span": 4, "style": "diag"}, ]

        self.row_2_groups = [  # ELEV
            {"text": "", "row": 1, "col": 0, "col_span": 1, "style": "base"},
            # "MIX" COLUMNS (span 3)
            {"text": "Mix", "row": 1, "col": 1, "col_span": 3, "style": "base"},  # Separator
            {"text": "", "row": 1, "col": 4, "col_span": 1, "style": "base"},
            # EDIT COLUMNS - (span 2 times 2)
            {
                "text": self.labels["range1"]["high"], "row": 1, "col": 5, "col_span": 2,
                "style": "base",
            }, {
                "text": self.labels["range1"]["low"], "row": 1, "col": 7, "col_span": 2,
                "style": "base",
            },  # Separator
            {"text": "", "row": 1, "col": 9, "col_span": 1, "style": "base"},
            # Saturation/Brightness Values (span 2 times 4)
            {
                "text": self.labels["range1"]["high"], "row": 1, "col": 10, "col_span": 2,
                "style": "sat",
            }, {
                "text": self.labels["range1"]["low"], "row": 1, "col": 12, "col_span": 2,
                "style": "sat",
            }, {
                "text": self.labels["range1"]["high"], "row": 1, "col": 14, "col_span": 2,
                "style": "diag",
            }, {
                "text": self.labels["range1"]["low"], "row": 1, "col": 16, "col_span": 2,
                "style": "diag",
            }, ]

        self.row_3_columns = [  # ELEV
            "Elev", # "MIX" COLUMNS
            "Final", self.labels["range1"]["high"], self.labels["range1"]["low"], # Separator
            "", # EDIT Columns
            f"{self.labels['range2']['low']} ZZZZ↕", f"{self.labels['range2']['high']} ↕",
            f"{self.labels['range2']['low']} ↕", f"{self.labels['range2']['high']} ↕", # Separator
            "", # Saturation/Brightness Values
            self.labels["range2"]["low"], self.labels["range2"]["high"],
            self.labels["range2"]["low"], self.labels["range2"]["high"],
            self.labels["range2"]["low"], self.labels["range2"]["high"],
            self.labels["range2"]["low"], self.labels["range2"]["high"], ]

        self.flex_columns = (1, 2, 3, 5, 6, 7, 8)
        self.fixed_diag_columns = tuple(range(10, 18))

        self._build_header()

    def _get_style(self, style_name: str) -> str:
        style_map = {
            "base": self.base_style, "sat": self.sat_style, "diag": self.diag_style,
        }
        return style_map.get(style_name, self.base_style)

    def _add_label(
            self, text: str, row: int, col: int, row_span: int = 1, col_span: int = 1,
            style: str | None = None, clickable: bool = False, ) -> QLabel:
        """Create and add a styled header label."""
        lbl = ClickableLabel(text) if clickable else QLabel(text)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(self.clickable_style if clickable else (style or self.base_style))

        if clickable:
            lbl.setCursor(Qt.CursorShape.PointingHandCursor)
            lbl.setToolTip("Shift hue, saturation, and brightness for this palette")
            lbl.clicked.connect(lambda col_idx=col: self.edit_column_requested.emit(col_idx))

        self.layout.addWidget(lbl, row, col, row_span, col_span)
        return lbl

    def _add_group_labels(self, groups: list[dict]) -> None:
        for group in groups:
            self._add_label(text=group["text"], row=group["row"], col=group["col"],
                            row_span=group.get("row_span", 1), col_span=group.get("col_span", 1),
                            style=self._get_style(group.get("style", "base")), )

    def _column_style(self, col: int) -> str:
        if self.SAT_START_COL <= col <= self.SAT_END_COL:
            return self.sat_style
        if col >= self.DIAG_START_COL:
            return self.diag_style
        return self.base_style

    def _build_header(self) -> None:
        """Build the three-row header."""
        self._add_group_labels(self.row_1_groups)
        self._add_group_labels(self.row_2_groups)

        for col, text in enumerate(self.row_3_columns):
            self._add_label(text, 2, col, 1, 1, self._column_style(col),
                            clickable=col in self.EDITABLE_HEADER_COLUMNS, )

    def set_column_stretches(self, table) -> None:
        self.layout.setColumnStretch(0, 0)
        self.layout.setColumnMinimumWidth(0, table.columnWidth(0))

        for col in self.SPACER_COLUMNS:
            self.layout.setColumnStretch(col, 0)
            self.layout.setColumnMinimumWidth(col, self.SPACER_MIN_WIDTH)

        for col in self.flex_columns:
            self.layout.setColumnStretch(col, 1)

        for col in self.fixed_diag_columns:
            self.layout.setColumnStretch(col, 0)
            self.layout.setColumnMinimumWidth(col, self.DIAG_MIN_WIDTH)


class ZZManagedColorTable(QWidget):
    """Composite widget bundling the grouped header with the color table."""

    data_modified = Signal()

    def __init__(self, manager, table_labels, parent=None):
        super().__init__(parent)
        self.mgr = manager

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._table = ColorTableWidget(self.mgr)
        self._header = ColorTableHeader(table_labels)

        self._header.set_column_stretches(self._table)

        self._table.data_modified.connect(self.data_modified.emit)
        self._header.edit_column_requested.connect(self._table.shift_palette_column)

        layout.addWidget(self._header)
        layout.addWidget(self._table)

    def refresh(self):
        self._table.refresh()

    def update_live_mixes(self):
        self._table.update_live_mixes()

    def get_elev_at_row(self, row):
        return self._table._get_elev_at_row(row)

    def cellWidget(self, row, col):
        return self._table.cellWidget(row, col)

    def rowCount(self):
        return self._table.rowCount()

    def currentRow(self):
        return self._table.currentRow()

    def clear_selection_tracking(self):
        self._table.last_edited_elev = None
        self._table.last_edited_col = None


class HsvShiftDialog(QDialog):
    """Dialog for shifting hue, saturation, and value for a palette column."""

    SPIN_HEIGHT = 32
    SPIN_WIDTH = 100
    SPIN_BUTTON_WIDTH = 24
    CONTROL_FONT_SIZE = 13
    GRID_SPACING = 10

    def __init__(self, title: str, parent=None):
        """Initialize the HSV shift dialog.

        Args:
            title: Dialog title suffix identifying the target column.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self.setWindowTitle(f"Shift Hue, Sat, Value — {title}")
        self.setModal(True)

        layout = QVBoxLayout(self)

        grid = QGridLayout()
        grid.setSpacing(self.GRID_SPACING)
        layout.addLayout(grid)

        self.hue_spin = QSpinBox()
        self.hue_spin.setRange(-180, 180)
        self.hue_spin.setValue(0)
        self.hue_spin.setSuffix("°")

        self.sat_spin = QSpinBox()
        self.sat_spin.setRange(-100, 100)
        self.sat_spin.setValue(0)
        self.sat_spin.setSuffix("%")

        self.val_spin = QSpinBox()
        self.val_spin.setRange(-100, 100)
        self.val_spin.setValue(0)
        self.val_spin.setSuffix("%")

        # Scope larger hit targets to this dialog, not the application theme.
        for spin in (self.hue_spin, self.sat_spin, self.val_spin):
            spin.setMinimumHeight(self.SPIN_HEIGHT)
            spin.setMinimumWidth(self.SPIN_WIDTH)
            spin.setStyleSheet(f"""
                QSpinBox {{
                    font-size: {self.CONTROL_FONT_SIZE}px;
                    padding-right: {self.SPIN_BUTTON_WIDTH + 4}px;
                }}
                QSpinBox::up-button, QSpinBox::down-button {{
                    width: {self.SPIN_BUTTON_WIDTH}px;
                    subcontrol-origin: border;
                }}
                QSpinBox::up-button {{ subcontrol-position: top right; }}
                QSpinBox::down-button {{ subcontrol-position: bottom right; }}
                QSpinBox::up-arrow, QSpinBox::down-arrow {{
                    width: 12px;
                    height: 8px;
                }}
            """)

        grid.addWidget(QLabel("Hue:"), 0, 0)
        grid.addWidget(self.hue_spin, 0, 1)
        grid.addWidget(QLabel("Sat:"), 1, 0)
        grid.addWidget(self.sat_spin, 1, 1)
        grid.addWidget(QLabel("Val:"), 2, 0)
        grid.addWidget(self.val_spin, 2, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Shift")
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    def get_values(self) -> tuple[int, int, int]:
        """Return hue, saturation, and value shifts.

        Returns:
            Tuple of hue degrees, saturation percent points, and value percent points.
        """
        return (self.hue_spin.value(), self.sat_spin.value(), self.val_spin.value(),)


class ClickableLabel(QLabel):
    """QLabel that emits a clicked signal."""

    clicked = Signal()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Emit clicked on left mouse press."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


def format_hsv_percent(val_0_255):
    """Converts 0-255 scale to a 0-100 percentage string."""
    pct = round((val_0_255 / 255.0) * 100)
    return f"{pct}%"
