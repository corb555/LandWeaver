"""Shared numeric color-ramp preview with an inspected-value marker."""
import math
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QLinearGradient, QColor, QPen
from PySide6.QtWidgets import QWidget, QSizePolicy


class RampGradientWidget(QWidget):
    """Display a continuous ramp on a linear numeric axis."""

    RAMP_WIDTH = 120
    AXIS_WIDTH = 72
    MARKER_WIDTH = 78
    TICK_SPACING = 32
    PADDING = 9

    def __init__(self, parent=None):
        super().__init__(parent)
        self._buffer = None
        self._inspected = None
        self.setFixedWidth(self.AXIS_WIDTH + self.RAMP_WIDTH + self.MARKER_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def set_preview_height(self, height: int) -> None:
        """Match the palette table height."""
        self.setFixedHeight(max(1, height))

    def set_buffer(self, buffer, row_count: int, row_height: int = 24) -> None:
        """Set the editable ramp and its display height."""
        self._buffer = buffer
        self.set_preview_height(row_count * row_height)
        self.update()

    def set_inspected_value(self, value: float | None) -> None:
        """Update the marker without altering the ramp."""
        self._inspected = value if isinstance(value, (int, float)) and math.isfinite(value) else None
        self.update()

    def elevations(self):
        return sorted(self._buffer.elevations) if self._buffer is not None else []

    def color_at(self, value):
        return self._buffer.get_color_at(value)

    def paintEvent(self, event):
        elevations = self.elevations()
        if not elevations:
            return
        painter = QPainter(self)
        low, high = elevations[0], elevations[-1]
        span = high - low
        top = min(self.PADDING, self.height() / 4)
        height = max(1, self.height() - 2 * top)
        left = self.AXIS_WIDTH
        right = left + self.RAMP_WIDTH
        def position(value):
            return top + height * (1 - (value-low)/span) if span else top + height/2
        gradient = QLinearGradient(0, top, 0, top+height)
        for value in elevations:
            gradient.setColorAt(1-(value-low)/span if span else 0, QColor(*self.color_at(value)))
        if not span:
            gradient.setColorAt(1, QColor(*self.color_at(low)))
        painter.fillRect(QRectF(left, top, self.RAMP_WIDTH, height), gradient)
        painter.setPen(self.palette().text().color())
        count = max(1, int(height/self.TICK_SPACING))
        if span:
            magnitude = 10 ** math.floor(math.log10(span/count))
            step = next(magnitude*n for n in (1,2,5,10) if magnitude*n >= span/count)
            ticks = [i*step for i in range(math.ceil(low/step), math.floor(high/step)+1)]
        else:
            ticks = [low]
        for value in ticks:
            y = position(value)
            painter.drawLine(left-5, round(y), left, round(y))
            painter.drawText(QRectF(0,y-9,left-8,18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{value:g}")
        value = self._inspected
        if value is not None:
            y = position(min(high,max(low,value)))
            #painter.setPen(QPen(QColor("white"), 1, Qt.PenStyle.DashLine))
            #painter.drawLine(left,round(y),right,round(y))
            #painter.setPen(self.palette().text().color())
            painter.drawText(QRectF(right+4,y-9,self.MARKER_WIDTH-4,18), Qt.AlignmentFlag.AlignVCenter, f"◀ {value:g}")


class BlendedGradientWidget(RampGradientWidget):
    """Display the manager's current blended palette."""

    def __init__(self, manager, height_hint=264):
        super().__init__()
        self.manager = manager
        self.set_preview_height(height_hint)

    def elevations(self):
        return self.manager.get_master_elevations()

    def color_at(self, value):
        return self.manager.calculate_row(value)["final"]
