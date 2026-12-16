"""Full-resolution, viewport-driven rendered GeoTIFF viewer.

The visible portion of the source TIFF is sampled on demand. Unlike a preview
pixmap, no fixed 2000-pixel intermediate image limits zoom-in detail.
"""

from __future__ import annotations

import logging
from enum import Enum, auto
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QPoint, QSize, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QImage, QPainter, QPixmap, QColor, QPen
from PySide6.QtWidgets import QAbstractScrollArea, QScrollArea, QWidget

from landweaver.helper.raster_view_source import RasterViewSource
from landweaver.helper.photo_finish_settings import PhotoFinishSettings


LOGGER = logging.getLogger(__name__)

ZOOM_DEBOUNCE_MS = 40
RESIZE_DEBOUNCE_MS = 100
ZOOM_STEP = 1.15
MIN_ZOOM_FACTOR = 0.1
MAX_ZOOM_FACTOR = 32.0
MAX_WIDGET_DIMENSION = 16_000_000
TRACE_CROSSHAIR_RADIUS = 9


class ImageState(Enum):
    """Identify the source of the displayed render."""

    FULL_RENDER = auto()
    PREVIEW = auto()


class _RasterCanvas(QWidget):
    """Paint only the exposed rectangle from its native-resolution dataset."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.source: RasterViewSource | None = None
        self.photo_finish: PhotoFinishSettings | None = None
        self.scale = 1.0
        self.trace_position: tuple[float, float] | None = None
        self._cache_key: tuple[int, int, int, int, float] | None = None
        self._cache_image: QImage | None = None

    def configure(self, source: RasterViewSource | None, scale: float) -> None:
        """Replace the source/scale and invalidate only the viewport cache."""
        self.source = source
        self.scale = scale
        self._cache_key = None
        self._cache_image = None
        self.update()

    def invalidate_pixels(self) -> None:
        """Refresh pixels without resetting zoom, scroll position, or source."""
        self._cache_key = None
        self._cache_image = None
        self.update()

    def sample_display_rgb(self, point: QPoint) -> tuple[int, int, int] | None:
        """Sample the painted image at a canvas-local logical pixel.

        Args:
            point: Selected logical position on the raster canvas.

        Returns:
            Display RGB, or None when no painted sample is available.
        """
        if self.source is None or not self.rect().contains(point):
            return None
        rgb = self._cached_rgb(point)
        if rgb is None:
            # A partial repaint may have replaced the cached window. Refresh the
            # visible area through the normal display path, not a 1-pixel read
            # (Photo Finish can depend on the surrounding image).
            self.repaint(self.visibleRegion().boundingRect())
            rgb = self._cached_rgb(point)
        return rgb

    def _cached_rgb(self, point: QPoint) -> tuple[int, int, int] | None:
        """Return the physical image pixel at the selected logical position."""
        image, key = self._cache_image, self._cache_key
        if image is None or key is None:
            return None
        left, top, _, _, _ = key
        dpr = image.devicePixelRatio()
        x = round(point.x() * dpr) - left
        y = round(point.y() * dpr) - top
        if not (0 <= x < image.width() and 0 <= y < image.height()):
            return None
        color = image.pixelColor(x, y)
        if not color.isValid() or color.alpha() == 0:
            return None
        return color.red(), color.green(), color.blue()

    def paintEvent(self, event) -> None:
        """Draw a native-source window that matches the exposed canvas area."""
        source = self.source
        if source is None:
            return
        rect = event.rect().intersected(self.rect())
        if rect.isEmpty():
            return
        # Rasterio returns physical display pixels. On Retina/HiDPI screens
        # one Qt logical pixel may contain two or more device pixels. Sampling
        # only at logical resolution would throw away visible terrain detail.
        dpr = self.devicePixelRatioF()
        left = round(rect.x() * dpr)
        top = round(rect.y() * dpr)
        width = max(1, round(rect.width() * dpr))
        height = max(1, round(rect.height() * dpr))
        key = (left, top, width, height, self.scale * dpr)
        try:
            if key != self._cache_key:
                rgb = source.read_display(
                    left=left, top=top, width=width,
                    height=height, scale=self.scale * dpr,
                    settings=self.photo_finish,
                )
                channels = rgb.shape[2]
                fmt = (QImage.Format.Format_RGBA8888 if channels == 4
                       else QImage.Format.Format_RGB888)
                self._cache_image = QImage(
                    rgb.data, rgb.shape[1], rgb.shape[0], rgb.strides[0], fmt,
                ).copy()
                if self._cache_image.isNull():
                    raise ValueError("Unable to construct raster display image.")
                self._cache_image.setDevicePixelRatio(dpr)
                self._cache_key = key
            painter = QPainter(self)
            try:
                painter.drawImage(rect.topLeft(), self._cache_image)
                if self.trace_position is not None:
                    col, row = self.trace_position
                    x, y = round(col * self.scale), round(row * self.scale)
                    radius = TRACE_CROSSHAIR_RADIUS
                    # Paint an overlay, never alter cached pixels used by Inspect.
                    for color, width in (("black", 3), ("white", 1)):
                        painter.setPen(QPen(QColor(color), width))
                        painter.drawLine(x - radius, y, x + radius, y)
                        painter.drawLine(x, y - radius, x, y + radius)
            finally:
                painter.end()
        except Exception as exc:
            LOGGER.exception("Unable to display raster %s", source.path)
            # A failed I/O or conversion should be visible to the caller rather
            # than silently substituting the last tile. Qt's event loop does not
            # reliably propagate paint exceptions, so show an error in the view.
            self._cache_key = None
            self._cache_image = None
            painter = QPainter(self)
            try:
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter,
                                 f"Unable to read this raster region: {exc}")
            finally:
                painter.end()


class ImageArea(QScrollArea):
    """View native-resolution GeoTIFF windows with zoom, pan and image clicks.

    Click coordinates are always reported against the original raster dimensions
    so RenderTab's bookmarks and geographic inspection remain exact.
    """

    marker_position_selected = Signal(float, float)
    image_position_selected = Signal(int, int, int, int)
    zoom_started = Signal()
    zoom_finished = Signal()
    pan_started = Signal()
    pan_finished = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._source: RasterViewSource | None = None
        self._image_state: ImageState | None = None
        self._zoom_factor = 1.0
        self._scale = 1.0
        self._dragging = False
        self._drag_start = QPoint()
        self._h_start = 0
        self._v_start = 0
        self._pending_image_position: tuple[int, int, int, int] | None = None
        self._inspection_sample: tuple[int, int, int] | None = None
        self._zoom_anchor: QPoint | None = None
        self._zoom_native_anchor: tuple[float, float] | None = None

        self._canvas = _RasterCanvas()
        self.setWidgetResizable(False)
        self.setSizeAdjustPolicy(QAbstractScrollArea.SizeAdjustPolicy.AdjustIgnored)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMouseTracking(True)
        self.setWidget(self._canvas)

        self._zoom_timer = QTimer(self)
        self._zoom_timer.setSingleShot(True)
        self._zoom_timer.setInterval(ZOOM_DEBOUNCE_MS)
        self._zoom_timer.timeout.connect(self._apply_pending_zoom)
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(RESIZE_DEBOUNCE_MS)
        self._resize_timer.timeout.connect(self._apply_pending_resize)

    def sizeHint(self) -> QSize:
        """Keep the viewer's preferred outer size independent of raster geometry."""
        return QAbstractScrollArea.sizeHint(self)

    def viewportSizeHint(self) -> QSize:
        """Use the scroll-area default rather than the virtual raster canvas size."""
        return QAbstractScrollArea.viewportSizeHint(self)

    def set_photo_finish(self, settings: PhotoFinishSettings | None) -> None:
        """Preview unsaved photographic changes without writing source TIFFs.

        Args:
            settings: Validated display settings or None for original image.
        """
        if settings is not None and not isinstance(settings, PhotoFinishSettings):
            raise TypeError("Expected PhotoFinishSettings or None.")
        self._canvas.photo_finish = settings
        self._canvas.invalidate_pixels()

    def set_trace_position(self, position: tuple[float, float] | None) -> None:
        """Show or clear the crosshair in native raster column/row coordinates."""
        self._canvas.trace_position = position
        self._canvas.update()

    def set_trace_fraction(self, row: float, col: float) -> None:
        """Locate the crosshair using normalized coordinates of the active raster."""
        if self._source is None or not (0 <= row < 1 and 0 <= col < 1):
            self.set_trace_position(None)
            return
        self.set_trace_position((col * self._source.width, row * self._source.height))

    def set_raster(self, path: str | Path, image_state: ImageState) -> None:
        """Open a GeoTIFF and show it without a downsampled intermediate image.

        Args:
            path: Existing rendered GeoTIFF.
            image_state: Whether it is a preview or full render.

        Raises:
            OSError: If the raster cannot be read.
            ValueError: If the TIFF's bands or data format are unsupported.
        """
        source = RasterViewSource(path)
        old = self._source
        self._zoom_timer.stop()
        self._resize_timer.stop()
        self.set_trace_position(None)
        self._source = source
        self._image_state = image_state
        self._pending_image_position = None
        self._inspection_sample = None
        self._zoom_anchor = None
        self._zoom_native_anchor = None
        self._update_image()
        if old is not None:
            old.close()

    def set_image(self, pixmap: QPixmap, image_state: ImageState) -> None:
        """Reject legacy pixmaps: they cannot provide lossless source zoom."""
        raise TypeError("ImageArea now requires set_raster(path, image_state).")

    def clear_image(self) -> None:
        """Close the active TIFF, preserving the user's preferred zoom level."""
        self._zoom_timer.stop()
        self._resize_timer.stop()
        self._pending_image_position = None
        self._inspection_sample = None
        self._zoom_anchor = None
        self._zoom_native_anchor = None
        old = self._source
        self.set_trace_position(None)
        self._source = None
        self._image_state = None
        self._canvas.configure(None, 1.0)
        self._canvas.resize(self.viewport().size())
        if old is not None:
            old.close()

    def closeEvent(self, event) -> None:
        """Release GDAL resources when the Qt widget closes."""
        self.clear_image()
        super().closeEvent(event)

    def _fit_scale(self) -> float:
        """Calculate fit scale independently of automatic scrollbar visibility.

        Using the current viewport size would feed scrollbar visibility back
        into the canvas dimensions, potentially causing repeated resize and
        repaint events. The maximum viewport size provides a stable reference
        for both fit and zoom calculations.
        """
        if self._source is None:
            return 1.0
        viewport = self.maximumViewportSize()
        return min(viewport.width() / self._source.width,
                   viewport.height() / self._source.height)

    def _bounded_zoom_factor(self, zoom: float) -> float:
        """Avoid Qt's maximum widget dimension while permitting native zoom."""
        source = self._source
        if source is None:
            return max(MIN_ZOOM_FACTOR, min(MAX_ZOOM_FACTOR, zoom))
        fit = max(self._fit_scale(), 1e-9)
        safe_zoom = min(MAX_WIDGET_DIMENSION / (fit * source.width),
                        MAX_WIDGET_DIMENSION / (fit * source.height))
        return max(MIN_ZOOM_FACTOR, min(MAX_ZOOM_FACTOR, safe_zoom, zoom))

    def wheelEvent(self, event) -> None:
        """Queue mouse-anchored zoom, rereading the full-resolution TIFF."""
        if self._source is None:
            super().wheelEvent(event)
            return
        delta = event.angleDelta().y()
        if delta == 0:
            event.ignore()
            return
        old_zoom = self._zoom_factor
        zoom = self._bounded_zoom_factor(
            old_zoom * (ZOOM_STEP if delta > 0 else 1.0 / ZOOM_STEP))
        if abs(zoom - old_zoom) < 1e-6:
            event.accept()
            return
        anchor = event.position().toPoint()
        if self._zoom_native_anchor is None:
            self._zoom_native_anchor = self._native_point(anchor)
        self._zoom_anchor = anchor
        self._zoom_factor = zoom
        if not self._zoom_timer.isActive():
            self.zoom_started.emit()
        self._zoom_timer.start()
        event.accept()

    @Slot()
    def _apply_pending_zoom(self) -> None:
        """Apply the last requested zoom, retaining the anchored source point."""
        try:
            self._update_image(anchor=self._zoom_anchor,
                               native_anchor=self._zoom_native_anchor)
        finally:
            self._zoom_anchor = None
            self._zoom_native_anchor = None
            self.zoom_finished.emit()

    def _update_image(self, *, anchor: QPoint | None = None,
                      native_anchor: tuple[float, float] | None = None) -> None:
        """Resize only the virtual canvas; never enlarge an intermediate pixmap."""
        source = self._source
        if source is None:
            return
        self._zoom_factor = self._bounded_zoom_factor(self._zoom_factor)
        self._scale = max(1e-9, self._fit_scale() * self._zoom_factor)
        width = max(1, int(round(source.width * self._scale)))
        height = max(1, int(round(source.height * self._scale)))
        # A transient layout resize can settle back to the same geometry.
        # Keep the existing raster cache in that case; source replacement and
        # actual zoom changes still invalidate it normally.
        if self._canvas.source is not source or self._canvas.scale != self._scale:
            self._canvas.configure(source, self._scale)
        if self._canvas.size() != QSize(width, height):
            self._canvas.resize(width, height)
        if anchor is not None and native_anchor is not None:
            self.horizontalScrollBar().setValue(int(native_anchor[0] * self._scale - anchor.x()))
            self.verticalScrollBar().setValue(int(native_anchor[1] * self._scale - anchor.y()))

    def sample_display_fraction(self, row: float, col: float) -> tuple[int, int, int] | None:
        """Sample a visible geographic target using the normal Inspect display path.

        Args:
            row: Normalized row of the active raster.
            col: Normalized column of the active raster.

        Returns:
            Display RGB including Photo Finish, or None if not visible.
        """
        if self._source is None or not (0 <= row < 1 and 0 <= col < 1):
            return None
        point = QPoint(round(col * self._source.width * self._scale),
                       round(row * self._source.height * self._scale))
        if not self._canvas.visibleRegion().contains(point):
            return None
        return self._canvas.sample_display_rgb(point)

    @property
    def inspection_sample_rgb(self) -> tuple[int, int, int] | None:
        """Return the painted RGB captured at the last valid right-click."""
        return self._inspection_sample

    def mousePressEvent(self, event) -> None:
        """Start a pan or capture an original-image pixel for inspection."""
        if event.button() == Qt.MouseButton.RightButton:
            point = event.position().toPoint()
            self._pending_image_position = self._image_pixel_position(point)
            self._inspection_sample = None
            if self._pending_image_position is not None:
                canvas_point = self._canvas.mapFrom(self.viewport(), point)
                self._inspection_sample = self._canvas.sample_display_rgb(canvas_point)
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_start = event.position().toPoint()
            self._h_start = self.horizontalScrollBar().value()
            self._v_start = self.verticalScrollBar().value()
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            self.pan_started.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        """Pan by adjusting scrollbars; only exposed image regions are fetched."""
        if self._dragging:
            delta = event.position().toPoint() - self._drag_start
            self.horizontalScrollBar().setValue(self._h_start - delta.x())
            self.verticalScrollBar().setValue(self._v_start - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        """Complete pan or dispatch the source coordinate of a right-click."""
        if event.button() == Qt.MouseButton.RightButton:
            position = self._pending_image_position
            self._pending_image_position = None
            event.accept()
            if position is not None:
                QTimer.singleShot(0, lambda p=position:
                                  self.image_position_selected.emit(*p))
            return
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            self.viewport().unsetCursor()
            self.pan_finished.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def resizeEvent(self, event) -> None:
        """Refit the raster after resize events settle."""
        super().resizeEvent(event)
        if self._source is not None:
            self._resize_timer.start()

    @Slot()
    def _apply_pending_resize(self) -> None:
        """Update display geometry after the viewport has settled."""
        self._update_image()

    def _native_point(self, viewport_point: QPoint) -> tuple[float, float]:
        """Map a viewport position to fractional native-raster coordinates."""
        point = self._canvas.mapFrom(self.viewport(), viewport_point)
        return point.x() / self._scale, point.y() / self._scale

    def _image_pixel_position(self, viewport_point: QPoint) -> tuple[int, int, int, int] | None:
        """Report exact original-raster image coordinates for a right-click."""
        source = self._source
        if source is None:
            return None
        x, y = self._native_point(viewport_point)
        if not 0 <= x < source.width or not 0 <= y < source.height:
            return None
        return int(x), int(y), source.width, source.height

    def _normalized_image_position(self, viewport_point: QPoint) -> tuple[float, float] | None:
        """Map the viewport location to normalized full-raster row and column."""
        native = self._image_pixel_position(viewport_point)
        if native is None:
            return None
        x, y, width, height = native
        return y / height, x / width
