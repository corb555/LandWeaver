"""Read-only configuration and actual Pixel Trace results."""
from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QAbstractItemView, QGridLayout, QHeaderView, QLabel,
                               QScrollArea, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)
from geo_framework.config_workspace_tab import ConfigWorkspaceTab
from geo_framework.yaml_util.yaml_reader import ConfigError
from landweaver.workspace.render_settings_panel import RenderSettingsPanel

NEIGHBOR_SIZE = 3
SAMPLE_SIZE = 18
SURFACE_COLUMNS = 6
SURFACE_GRID_SPACING = 4
BUFFER_COLUMN_PADDING = 12
RGB_MAX = 255


def number(value):
    """Format finite diagnostic values without clipping their precision."""
    return f"{value:.3f}" if value is not None else "—"


def validate_rgb(rgb):
    """Reject malformed neighborhoods before constructing display widgets."""
    if not isinstance(rgb, list) or len(rgb) != NEIGHBOR_SIZE:
        raise ValueError("Expected a 3×3 RGB neighborhood.")
    for row in rgb:
        if not isinstance(row, list) or len(row) != NEIGHBOR_SIZE:
            raise ValueError("Expected three samples per row.")
        for sample in row:
            if sample is not None and (not isinstance(sample, list) or len(sample) != 3
                    or any(type(v) not in (int, float) or not math.isfinite(v) for v in sample)):
                raise ValueError("Invalid RGB sample.")


class TraceSwatch(QWidget):
    """Paint nine un-interpolated color squares with central RGB and tooltip."""

    def __init__(self, rgb, parent=None):
        super().__init__(parent)
        self.rgb = rgb
        self.setFixedSize(NEIGHBOR_SIZE * SAMPLE_SIZE, NEIGHBOR_SIZE * SAMPLE_SIZE)
        self.setToolTip("\n".join(" | ".join(str(sample) if sample is not None else "—"
                                                for sample in row) for row in rgb))

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            for y, row in enumerate(self.rgb):
                for x, sample in enumerate(row):
                    color = (QColor(*[max(0, min(RGB_MAX, round(v))) for v in sample])
                             if sample is not None else self.palette().mid().color())
                    painter.fillRect(x*SAMPLE_SIZE, y*SAMPLE_SIZE, SAMPLE_SIZE, SAMPLE_SIZE, color)
        finally:
            painter.end()


def swatch_widget(rgb, name=None, *, show_rgb=True):
    """Create a centered neighborhood with optional name and RGB label."""
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(4, 3, 4, 3)
    layout.setSpacing(3)
    if name is not None:
        label = QLabel(name)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        layout.addWidget(label, alignment=Qt.AlignmentFlag.AlignHCenter)
    layout.addWidget(TraceSwatch(rgb), alignment=Qt.AlignmentFlag.AlignHCenter)

    return widget


class TraceTab(ConfigWorkspaceTab):
    """Display the saved current render config and latest correlated trace."""

    def __init__(self, config_path: Path, parent=None):
        panel = RenderSettingsPanel(config_path, None)
        super().__init__(panel, parent=parent)
        self._config_path = Path(config_path)
        self._trace_result = None
        panel.set_read_only_mode(True, reason="Edit rendering configuration in the Render tab.")
        self._output = QScrollArea()
        self._output.setWidgetResizable(True)
        self.set_output_panel(self._output)
        self.apply_results(None)

    @Slot(object)
    def reload_config(self, *_args):
        """Refresh the current saved configuration, retaining read-only mode."""
        self.settings_panel._load_yaml(self._config_path)
        self.settings_panel.set_read_only_mode(True, reason="Edit rendering configuration in the Render tab.")
        if self._trace_result is not None:
            self.apply_results(self._trace_result)

    @Slot(object)
    def apply_results(self, result):
        """Replace the output without navigating away from the active tab."""
        self._trace_result = result
        content = QWidget()
        layout = QVBoxLayout(content)
        try:
            if result is None:
                layout.addWidget(QLabel("Select a Trace Target in Render and click Trace."))
            else:
                self._populate(layout, result)
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            # Do not present incomplete results as a successful trace.
            content.deleteLater()
            content = QWidget()
            layout = QVBoxLayout(content)
            error = QLabel(f"Invalid Pixel Trace results: {exc}")
            error.setTextFormat(Qt.TextFormat.PlainText)
            error.setWordWrap(True)
            layout.addWidget(error)
        layout.addStretch(1)
        self._output.setWidget(content)

    def _step_descriptions(self):
        """Return unambiguous descriptions from the current read-only config.

        Returns:
            Mapping keyed by pipeline step name and operation.
        """
        document = self.settings_panel.validated_candidate()
        descriptions = {}
        for step in document["pipeline"]:
            if step.get("hidden") or not step.get("enabled", True):
                continue
            key = (step["name"], step["op"])
            descriptions[key] = "" if key in descriptions else step.get("desc", "")
        return descriptions

    def _populate(self, layout, result):
        """Build dynamic surface and buffer columns in execution order."""
        surfaces, steps = result["surfaces"], result["pipeline"]
        for rgb in surfaces.values():
            validate_rgb(rgb)
        destinations = []
        for step in steps:
            if type(step["active"]) is not bool:
                raise ValueError("Expected a boolean active flag.")
            if step["active"]:
                validate_rgb(step["rgb"])
            elif step["rgb"] is not None:
                raise ValueError("Inactive step must have null RGB.")
            factor = step["factor"]
            if factor is not None and (type(factor) not in (int, float) or not math.isfinite(factor)):
                raise ValueError("Invalid effective factor.")
            if ("surface" in step) == ("buffer" in step):
                raise ValueError("Expected exactly one destination.")
            if "buffer" in step and step["buffer"] not in destinations:
                destinations.append(step["buffer"])
        grid = QGridLayout()
        grid.setSpacing(SURFACE_GRID_SPACING)
        grid.setAlignment(Qt.AlignmentFlag.AlignLeft)
        for i, (name, rgb) in enumerate(surfaces.items()):
            grid.addWidget(swatch_widget(rgb, name, show_rgb=False),
                           i // SURFACE_COLUMNS, i % SURFACE_COLUMNS)
        layout.addLayout(grid)
        layout.addWidget(QLabel(" "))
        try:
            descriptions = self._step_descriptions()
        except (ConfigError, OSError, KeyError, TypeError, ValueError) as exc:
            descriptions = {}
            warning = QLabel(f"Step descriptions unavailable: {exc}")
            warning.setTextFormat(Qt.TextFormat.PlainText)
            warning.setWordWrap(True)
            layout.addWidget(warning)
        headings = ["Step", "Factor"] + destinations + ["Description"]
        table = QTableWidget(len(steps), len(headings))
        table.setHorizontalHeaderLabels(headings)
        table.setWordWrap(True)
        description_col = len(headings) - 1
        table.verticalHeader().hide()
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setStretchLastSection(False)
        buffer_width = 0
        for row, step in enumerate(steps):
            item = QTableWidgetItem(step["name"])
            item.setToolTip(step["op"])
            table.setItem(row, 0, item)
            factor = QTableWidgetItem(number(step["factor"]))
            factor.setToolTip("Effective conditioned factor at center pixel" if step["active"]
                              else "Neutral factor across the traced neighborhood; no contribution")
            table.setItem(row, 1, factor)
            desc = descriptions.get((step["name"], step["op"]), "")
            description = QTableWidgetItem(desc)
            description.setToolTip(desc)
            table.setItem(row, description_col, description)
            if "surface" in step:
                item.setToolTip(f"{step['op']} — {step['surface']}")
            elif step["active"]:
                col = 2 + destinations.index(step["buffer"])
                swatch = swatch_widget(step["rgb"])
                table.setCellWidget(row, col, swatch)
                buffer_width = max(buffer_width, swatch.sizeHint().width())
        header = table.horizontalHeader()
        for col in range(2, description_col):
            buffer_width = max(buffer_width, header.sectionSizeHint(col))
        for col in range(2, description_col):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(col, buffer_width + BUFFER_COLUMN_PADDING)
        header.setSectionResizeMode(description_col, QHeaderView.ResizeMode.Stretch)

        def resize_rows(*_args):
            """Fit wrapped descriptions without changing compact buffer widths."""
            table.resizeRowsToContents()
            table.setMinimumHeight(
                header.height() + sum(table.rowHeight(i) for i in range(len(steps)))
                + 2 * table.frameWidth() + table.horizontalScrollBar().sizeHint().height()
            )

        header.sectionResized.connect(resize_rows)
        resize_rows()
        layout.addWidget(table)
