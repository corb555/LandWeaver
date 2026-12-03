from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QVBoxLayout, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QWidget

from landweaver.palette.color_table import ColorTableWidget
from landweaver.palette.palette_manager import BlendedPaletteManager


class ManagedColorTable(QWidget):
    """Composite widget bundling the grouped header with the managed color table.

    This widget keeps the header and table visually synchronized while exposing
    a small proxy API used by the surrounding editor code.
    """

    data_modified = Signal()

    def __init__(
            self, manager: BlendedPaletteManager, table_labels: dict[str, dict[str, str]],
            parent=None, ) -> None:
        """Initialize the managed color table composite.

        Args:
            manager: Palette manager backing the table.
            table_labels: External header labels, for example::

                {
                    "range1": {"low": "Arid", "high": "Humid"},
                    "range2": {"low": "Base", "high": "Forest"},
                }

            parent: Optional parent widget.
        """
        super().__init__(parent)
        self.mgr = manager

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)

        self._table = ColorTableWidget(self.mgr, self)
        self._table.horizontalHeader().sectionResized.connect(
            lambda *_: self._sync_header_to_table())
        self._header = GroupedColorTableHeader(table_labels, self)
        # These are presentation headings, not additional table columns.
        self._section_titles = QWidget(self)
        self._section_titles.setFixedHeight(24)
        self._view_title = QLabel("View Blended Results", self._section_titles)
        self._edit_title = QLabel("Edit Colors", self._section_titles)
        for title in (self._view_title, self._edit_title):
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            title.setStyleSheet(
                "color: #BBC0C6; font-size: 11px; font-weight: 600; "
                "background: transparent; border: none;"
            )

        self._wire_signals()
        self._assemble()
        self._sync_header_to_table()

    def _wire_signals(self) -> None:
        """Connect internal signals between header, table, and wrapper."""
        self._table.data_modified.connect(self.data_modified.emit)
        self._header.edit_column_requested.connect(self._table.shift_palette_column)

    def _assemble(self) -> None:
        """Assemble the header and table into the composite layout."""
        self._layout.addWidget(self._section_titles)
        self._layout.addWidget(self._header)
        self._layout.addWidget(self._table)

    def _sync_header_to_table(self) -> None:
        """Synchronize grouped header widths with the table columns."""
        self._header.sync_from_table(self._table)
        self._align_section_titles()

    def _align_section_titles(self) -> None:
        """Align group titles to the swatch columns, not to guessed widths."""
        table = self._table
        viewport_offset = table.viewport().x()
        for label, first, last in (
            (self._view_title, 1, 3),
            (self._edit_title, 5, 8),
        ):
            left = viewport_offset + table.columnViewportPosition(first)
            width = sum(table.columnWidth(col) for col in range(first, last + 1))
            label.setGeometry(left, 0, width, self._section_titles.height())

    def resizeEvent(self, event) -> None:
        """Reapply exact header positions after Qt distributes column widths."""
        super().resizeEvent(event)
        QTimer.singleShot(0, self._sync_header_to_table)

    def refresh(self) -> None:
        """Refresh the table contents and re-sync header widths."""
        self._table.refresh()
        self._sync_header_to_table()

    def update_live_mixes(self) -> None:
        """Update mix/output cells without rebuilding the full table."""
        self._table.update_live_mixes()

    def get_elev_at_row(self, row: int) -> float:
        """Return the elevation value at a given row.

        Args:
            row: Table row index.

        Returns:
            Elevation value.
        """
        return self._table._get_elev_at_row(row)

    def cellWidget(self, row: int, col: int):
        """Return the widget at the specified table cell.

        Args:
            row: Table row index.
            col: Table column index.

        Returns:
            The cell widget, or ``None`` if no widget is present.
        """
        return self._table.cellWidget(row, col)

    def rowCount(self) -> int:
        """Return the total number of rows in the table.

        Returns:
            Row count.
        """
        return self._table.rowCount()

    def currentRow(self) -> int:
        """Return the current selected row index.

        Returns:
            Current row index.
        """
        return self._table.currentRow()

    def clear_selection_tracking(self) -> None:
        """Clear last-edited selection tracking in the internal table.

        This prevents refresh logic from attempting to re-highlight a row that
        may have been deleted or otherwise changed.
        """
        self._table.last_edited_elev = None
        self._table.last_edited_col = None
        self._table.refresh()

    @property
    def palette_rows_height(self) -> int:
        """Return swatch-row height for aligning the gradient preview."""
        return self._table.palette_rows_height()

    @property
    def header_height(self) -> int:
        """Return grouped header height for aligning the gradient preview."""
        return self._section_titles.height() + self._header.height()

    @property
    def table(self) -> ColorTableWidget:
        """Expose the internal table widget when direct access is needed.

        Returns:
            Internal ``ColorTableWidget`` instance.
        """
        return self._table

    @property
    def header(self) -> GroupedColorTableHeader:
        """Expose the grouped header widget when direct access is needed.

        Returns:
            Internal ``GroupedColorTableHeader`` instance.
        """
        return self._header


class ClickableHeaderLabel(QLabel):
    """Clickable header label used for interactive edit columns."""

    clicked = Signal()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Emit ``clicked`` on left-button press.

        Args:
            event: Mouse press event.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


@dataclass(frozen=True)
class HeaderSectionWidths:
    """Logical table-column groupings for the composite header."""

    elev: tuple[int, ...] = (0,)
    mix: tuple[int, ...] = (1, 2, 3)
    spacer_1: tuple[int, ...] = (4,)
    edit: tuple[int, ...] = (5, 6, 7, 8)
    spacer_2: tuple[int, ...] = (
        9,)  # diagnostics: tuple[int, ...] = (10, 11, 12, 13, 14, 15, 16, 17)


class _HeaderPanelBase(QWidget):
    """Base class for visually distinct header panels."""
    ROW_COUNT = 2
    GROUP_ROW = 0
    COLUMN_ROW = 1

    def __init__(
            self, panel_bg: str, panel_border: str, parent: QWidget | None = None, ) -> None:
        """Initialize the panel base.

        Args:
            panel_bg: Background color for the outer panel.
            panel_border: Border color for the outer panel.
            parent: Optional parent widget.
        """
        super().__init__(parent)

        self.setObjectName(self.__class__.__name__)
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(0)  # No gaps within a group.
        self._grid.setVerticalSpacing(0)

        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(f"""
            #{self.objectName()} {{
                background-color: {panel_bg};
                border: 1px solid {panel_border};
                border-radius: 6px;
            }}
            """)

        # Square-corner label styles for all non-clickable headers.
        self._base_label_style = """
            QLabel {
                background-color: #2E2E2E;
                color: #DDDDDD;
                border: 0px solid #222222;
                border-radius: 0px;
                padding: 2px 4px;
                font-size: 10px;
                font-weight: bold;
            }
        """
        self._hint_label_style = """
            QLabel {
                background-color: #2B2B2B;
                color: #A8A8A8;
                border: 1px solid #202020;
                border-radius: 0px;
                padding: 2px 4px;
                font-size: 9px;
                font-style: italic;
            }
        """

        # Clickable source-palette headers advertise the column-wide HSV editor.
        self._edit_clickable_style = """
            QLabel {
                background-color: #46505A;
                color: #F4F7FA;
                border: 1px solid #667788;
                border-radius: 8px;
                padding: 2px 4px;
                font-size: 10px;
                font-weight: bold;
            }
            QLabel:hover {
                background-color: #617286;
                color: #FFFFFF;
                border: 2px solid #67A7F3;
                font-weight: 800;
            }
        """
        self._sat_label_style = """
            QLabel {
                background-color: #333333;
                color: #AAAAAA;
                border: 1px solid #222222;
                border-radius: 0px;
                padding: 2px 4px;
                font-size: 10px;
                font-weight: bold;
            }
        """
        self._diag_label_style = """
            QLabel {
                background-color: #333333;
                color: #88FF88;
                border: 1px solid #222222;
                border-radius: 0px;
                padding: 2px 4px;
                font-size: 10px;
                font-weight: bold;
            }
        """

    def _style_for_role(self, role: str) -> str:
        """Return the style sheet for a semantic role.

        Args:
            role: Style role name.

        Returns:
            Style sheet string.
        """
        style_map = {
            "base": self._base_label_style, "hint": self._hint_label_style,
            "edit_clickable": self._edit_clickable_style, "sat": self._sat_label_style,
            # "diag": self._diag_label_style,
        }
        return style_map.get(role, self._base_label_style)

    def _add_label(
            self, text: str, row: int, col: int, *, row_span: int = 1, col_span: int = 1,
            role: str = "base", ) -> QLabel:
        """Add a non-clickable header label.

        Args:
            text: Label text.
            row: Grid row.
            col: Grid column.
            row_span: Grid row span.
            col_span: Grid column span.
            role: Style role.

        Returns:
            Created label.
        """
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumWidth(0)
        label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        label.setStyleSheet(self._style_for_role(role))
        self._grid.addWidget(label, row, col, row_span, col_span)
        return label

    def _add_clickable_label(
            self, text: str, row: int, col: int, *, callback, tooltip: str,
            role: str = "edit_clickable", ) -> QLabel:
        """Add a clickable header label.

        Args:
            text: Label text.
            row: Grid row.
            col: Grid column.
            callback: Callback invoked when clicked.
            tooltip: Tooltip text.
            role: Style role.

        Returns:
            Created label.
        """
        label = ClickableHeaderLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumWidth(0)
        label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        label.setCursor(Qt.CursorShape.PointingHandCursor)
        label.setToolTip(tooltip)
        label.setStyleSheet(self._style_for_role(role))
        label.clicked.connect(callback)
        self._grid.addWidget(label, row, col)
        return label

    def _set_equal_column_stretch(self, column_count: int) -> None:
        """Set equal stretch for all logical columns in the panel.

        Args:
            column_count: Number of logical columns in the panel.
        """
        for col in range(column_count):
            self._grid.setColumnStretch(col, 1)

    def sync_widths_from_table(self, table, table_columns: tuple[int, ...]) -> None:
        """Mirror logical column widths from the underlying table.

        Args:
            table: Backing table widget.
            table_columns: Physical table columns represented by this panel.
        """
        for logical_col, table_col in enumerate(table_columns):
            self._grid.setColumnMinimumWidth(logical_col, table.columnWidth(table_col))
            self._grid.setColumnStretch(logical_col, 0)

        total_width = sum(table.columnWidth(col) for col in table_columns)
        self.setFixedWidth(total_width)


class _ElevHeaderPanel(_HeaderPanelBase):
    """Single-column Elev header panel."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(panel_bg="#262626", panel_border="#1E1E1E", parent=parent)
        self._add_label("", self.GROUP_ROW, 0)
        self._add_label("Elev", self.COLUMN_ROW, 0)
        self._set_equal_column_stretch(1)


class MixHeaderPanel(_HeaderPanelBase):
    """Header panel for the mix/output columns."""

    COLUMN_COUNT = 3

    def __init__(self, labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None:
        super().__init__(panel_bg="#262626", panel_border="#1E1E1E", parent=parent)
        self.labels = labels
        self._build()
        self._set_equal_column_stretch(self.COLUMN_COUNT)

    def _build(self) -> None:
        self._add_label("", self.GROUP_ROW, 0, col_span=self.COLUMN_COUNT)

        self._add_label("Final", self.COLUMN_ROW, 0)
        self._add_label(self.labels["range1"]["high"], self.COLUMN_ROW, 1)
        self._add_label(self.labels["range1"]["low"], self.COLUMN_ROW, 2)


class EditHeaderPanel(_HeaderPanelBase):
    """Header panel for editable source palette columns."""

    edit_column_requested = Signal(int)

    COLUMN_COUNT = 4
    START_TABLE_COLUMN = 5

    def __init__(self, labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None:
        super().__init__(panel_bg="#22303A", panel_border="#4A6275", parent=parent)
        self.labels = labels
        self._build()
        self._set_equal_column_stretch(self.COLUMN_COUNT)

    def _build(self) -> None:
        self._add_label(self.labels["range1"]["high"], self.GROUP_ROW, 0, col_span=2)
        self._add_label(self.labels["range1"]["low"], self.GROUP_ROW, 2, col_span=2)

        column_texts = [f"{self.labels['range2']['low']} ↕", f"{self.labels['range2']['high']} ↕",
            f"{self.labels['range2']['low']} ↕", f"{self.labels['range2']['high']} ↕", ]

        for logical_col, text in enumerate(column_texts):
            table_col = self.START_TABLE_COLUMN + logical_col
            self._add_clickable_label(text, self.COLUMN_ROW, logical_col, callback=lambda
                col_idx=table_col: self.edit_column_requested.emit(col_idx),
                                      tooltip="Shift hue, saturation, and brightness for this "
                                              "palette", )


class DiagnosticsHeaderPanel(_HeaderPanelBase):
    """Header panel for saturation and brightness diagnostic columns."""

    COLUMN_COUNT = 8

    def __init__(self, labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None:
        super().__init__(panel_bg="#262626", panel_border="#1E1E1E", parent=parent)
        self.labels = labels
        self._build()
        self._set_equal_column_stretch(self.COLUMN_COUNT)

    def _build(self) -> None:
        self._add_label("", self.TITLE_ROW, 0, col_span=self.COLUMN_COUNT)
        self._add_label("Saturation", self.HINT_ROW, 0, col_span=4, role="sat")
        self._add_label("Brightness", self.HINT_ROW, 4, col_span=4, role="diag")

        self._add_label(self.labels["range1"]["high"], self.GROUP_ROW, 0, col_span=2, role="sat")
        self._add_label(self.labels["range1"]["low"], self.GROUP_ROW, 2, col_span=2, role="sat")
        self._add_label(self.labels["range1"]["high"], self.GROUP_ROW, 4, col_span=2, role="diag")
        self._add_label(self.labels["range1"]["low"], self.GROUP_ROW, 6, col_span=2, role="diag")

        repeated_range2 = [self.labels["range2"]["low"], self.labels["range2"]["high"],
                           self.labels["range2"]["low"], self.labels["range2"]["high"],
                           self.labels["range2"]["low"], self.labels["range2"]["high"],
                           self.labels["range2"]["low"], self.labels["range2"]["high"], ]

        for col, text in enumerate(repeated_range2):
            role = "sat" if col < 4 else "diag"
            self._add_label(text, self.COLUMN_ROW, col, role=role)


class _SpacerHeaderPanel(QWidget):
    """Header panel matching a table spacer column."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(self.__class__.__name__)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(f"""
            #{self.objectName()} {{
                background-color: #222222;
                border-left: 1px solid #111111;
                border-right: 1px solid #111111;
                border-top: none;
                border-bottom: none;
            }}
            """)

    def sync_widths_from_table(self, table, table_columns: tuple[int, ...]) -> None:
        """Sync spacer width from the matching table column."""
        total_width = sum(table.columnWidth(col) for col in table_columns)
        self.setFixedWidth(total_width)


class GroupedColorTableHeader(QWidget):
    """Composite grouped header for the managed color table."""

    edit_column_requested = Signal(int)

    SECTION_WIDTHS = HeaderSectionWidths()

    def __init__(
            self, labels: dict[str, dict[str, str]], parent: QWidget | None = None, ) -> None:
        super().__init__(parent)
        self.labels = labels

        # The table is the sole geometry authority. A QHBoxLayout can silently
        # expand header panels to fit label minimum sizes, misaligning swatches.
        self.setFixedHeight(36)
        self._elev_panel = _ElevHeaderPanel(self)
        self._mix_panel = MixHeaderPanel(self.labels, self)
        self._spacer_1 = _SpacerHeaderPanel(self)
        self._edit_panel = EditHeaderPanel(self.labels, self)
        self._spacer_2 = _SpacerHeaderPanel(self)
        self._edit_panel.edit_column_requested.connect(self.edit_column_requested.emit)

    def sync_from_table(self, table) -> None:
        """Position each group at the exact physical table-column boundary."""
        groups = (
            (self._elev_panel, self.SECTION_WIDTHS.elev),
            (self._mix_panel, self.SECTION_WIDTHS.mix),
            (self._spacer_1, self.SECTION_WIDTHS.spacer_1),
            (self._edit_panel, self.SECTION_WIDTHS.edit),
            (self._spacer_2, self.SECTION_WIDTHS.spacer_2),
        )
        offset = table.viewport().x()
        for panel, columns in groups:
            first = columns[0]
            x = offset + table.columnViewportPosition(first)
            width = sum(table.columnWidth(col) for col in columns)
            panel.setGeometry(x, 0, width, self.height())
            panel.sync_widths_from_table(table, columns)
            panel.setFixedHeight(self.height())

    def set_column_stretches(self, table) -> None:
        """Backward-compatible wrapper for width synchronization."""
        self.sync_from_table(table)
