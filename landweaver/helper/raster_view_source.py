"""Windowed, display-oriented access to a rendered RGB GeoTIFF.

The file remains authoritative: zoom and pan reread the required native pixels,
never an already downsized preview. No georeferencing is changed.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import Window

from landweaver.helper.photo_finish_settings import PhotoFinishSettings
from PIL import Image, ImageEnhance


SUPPORTED_BANDS = frozenset({1, 3, 4})
MAX_READ_PIXELS = 16_000_000
ADJUSTMENT_PERCENT_SCALE = 100.0


class RasterViewSource:
    """Read bounded on-screen tiles directly from a raster dataset.

    Args:
        path: Source GeoTIFF path. RGB(A) input supports uint8 and uint16; display pixels
            are converted to uint8. Single-band previews accept numeric data.

    Raises:
        ValueError: If the file has unsupported bands or pixel data.
        rasterio.errors.RasterioIOError: If the dataset cannot be opened.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._dataset = rasterio.open(self.path)
        try:
            if self._dataset.count not in SUPPORTED_BANDS:
                raise ValueError(
                    f"Unsupported raster band count {self._dataset.count}; expected 1, 3 or 4."
                )
            if self._dataset.count > 1 and any(dtype not in ('uint8', 'uint16') for dtype in self._dataset.dtypes):
                raise ValueError(f"RGB(A) preview requires uint8 or uint16 bands, got {self._dataset.dtypes}.")
        except Exception:
            self.close()
            raise

    @property
    def width(self) -> int:
        """Return the native raster width."""
        return self._dataset.width

    @property
    def height(self) -> int:
        """Return the native raster height."""
        return self._dataset.height

    def close(self) -> None:
        """Release the open GDAL dataset."""
        if not self._dataset.closed:
            self._dataset.close()

    def read_display(self, *, left: int, top: int, width: int,
                     height: int, scale: float,
                     settings: PhotoFinishSettings | None = None) -> np.ndarray:
        """Read display pixels using an explicit, immutable settings snapshot.

        Args:
            left: Horizontal position in display pixels.
            top: Vertical position in display pixels.
            width: Display window width.
            height: Display window height.
            scale: Display pixels per native raster pixel.
            settings: Applied photographic adjustments, or None for raw pixels.

        Returns:
            Contiguous uint8 RGB(A) display array.
        """
        pixels = self._read_raw_display(left=left, top=top, width=width,
                                        height=height, scale=scale)
        if settings is None or not settings.enabled:
            return pixels
        if (settings.shadows != 0 or settings.highlights != 0
                or settings.gamma != 1.0 or settings.sharpen != 0):
            raise ValueError("Pillow Photo Finish supports contrast and saturation only; reset other adjustments.")
        if settings.contrast == 0 and settings.saturation == 0:
            return pixels
        if self._dataset.count == 1:
            raise ValueError("Photo Finish requires an RGB or RGBA raster; got one band.")
        return self._apply_color_adjustments(pixels, settings.contrast, settings.saturation)

    @staticmethod
    def _apply_color_adjustments(pixels: np.ndarray, contrast: float,
                                 saturation: float) -> np.ndarray:
        """Apply RGB contrast and compensate its effect on channel separation.

        The contrast reference is the sampled display window. Reciprocal color
        scaling compensates for contrast before the requested saturation is
        applied. Clipping and rounding limit exact compensation. At zero
        contrast factor the image is uniform gray and cannot recover color.

        Args:
            pixels: Contiguous uint8 RGB or RGBA display pixels.
            contrast: Contrast adjustment in [-100, 100], with zero neutral.
            saturation: Desired color adjustment in [-100, 100], zero neutral.

        Returns:
            Contiguous uint8 pixels with the original channel count.
        """
        if contrast == 0 and saturation == 0:
            return pixels
        contrast_factor = 1.0 + contrast / ADJUSTMENT_PERCENT_SCALE
        saturation_factor = 1.0 + saturation / ADJUSTMENT_PERCENT_SCALE
        image = Image.fromarray(pixels[..., :3])
        if contrast_factor != 1.0:
            image = ImageEnhance.Contrast(image).enhance(contrast_factor)
        if contrast_factor > 0:
            color_factor = saturation_factor / contrast_factor
            if color_factor != 1.0:
                image = ImageEnhance.Color(image).enhance(color_factor)
        corrected = np.asarray(image)
        if pixels.shape[2] == 4:
            corrected = np.dstack((corrected, pixels[..., 3]))
        return np.ascontiguousarray(corrected)

    def _read_raw_display(self, *, left: int, top: int, width: int,
                     height: int, scale: float) -> np.ndarray:
        """Read an exposed canvas rectangle at its displayed resolution.

        Args:
            left: Horizontal rectangle position in displayed canvas pixels.
            top: Vertical rectangle position in displayed canvas pixels.
            width: Requested display width in pixels.
            height: Requested display height in pixels.
            scale: Display pixels per native raster pixel.

        Returns:
            Contiguous uint8 array shaped ``(height, width, 3|4)``. For a
            single-band raster, returns grayscale RGB. At native resolution
            pixels are copied directly; downscaling uses averaged samples to
            avoid aliasing, while zoom-in uses nearest-neighbor native pixels.

        Raises:
            ValueError: If dimensions, scale, or bounds are invalid.
        """
        if (scale <= 0 or not np.isfinite(scale) or width <= 0 or height <= 0
                or width * height > MAX_READ_PIXELS or left < 0 or top < 0):
            raise ValueError("Invalid or excessive raster display window.")

        # The caller supplies a rectangle wholly within the virtual canvas.
        if (left + width > int(np.ceil(self.width * scale)) + 1
                or top + height > int(np.ceil(self.height * scale)) + 1):
            raise ValueError("Display window extends outside the raster canvas.")

        window = Window(left / scale, top / scale, width / scale, height / scale)
        if scale < 1.0:
            resampling = Resampling.average
        elif scale > 1.0:
            resampling = Resampling.nearest
        else:
            resampling = Resampling.nearest

        count = self._dataset.count
        data = self._dataset.read(
            indexes=list(range(1, count + 1)), window=window,
            out_shape=(count, height, width),
            resampling=resampling, boundless=True, fill_value=0,
        )
        if count == 1:
            gray = data[0]
            if gray.dtype != np.uint8:
                # Match legacy behavior for non-RGB diagnostic rasters:
                # normalize the displayed sample, not the underlying GeoTIFF.
                finite = np.isfinite(gray)
                if np.any(finite):
                    low = float(np.min(gray[finite]))
                    high = float(np.max(gray[finite]))
                    gray = (np.clip((gray.astype(np.float32) - low)
                                    * (255.0 / (high - low)), 0, 255).astype(np.uint8)
                            if high > low else np.zeros(gray.shape, dtype=np.uint8))
                else:
                    gray = np.zeros(gray.shape, dtype=np.uint8)
            data = np.stack((gray, gray, gray), axis=0)

        result = np.ascontiguousarray(np.moveaxis(data, 0, -1))
        if result.dtype == np.uint16:
            result = np.rint(result.astype(np.float64) / 257.0).astype(np.uint8)
        return result

    def __enter__(self) -> 'RasterViewSource':
        """Return the opened raster source."""
        return self

    def __exit__(self, *_exc: object) -> None:
        """Close the raster when leaving a context manager."""
        self.close()
