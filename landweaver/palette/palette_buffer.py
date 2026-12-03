from bisect import bisect_left
import math
from pathlib import Path
from typing import Iterator, List, Tuple

from PySide6.QtGui import QColor


class PaletteBuffer:
    """Manage data for a single GDAL color-relief file.

    This class stores explicit palette stops and provides:
    - exact stop access
    - interpolated sampling between stops
    - mutation helpers for adding, updating, deleting, and transforming stops
    """

    DEFAULT_RGBA = (0, 0, 0, 255)
    HUE_UNDEFINED = -1
    HSV_MAX = 255
    PERCENT_MIN = 0
    PERCENT_MAX = 100
    ELEV_ABS_TOL = 1e-5

    def __init__(self, name: str):
        """Initialize the palette buffer.

        Args:
            name: Human-readable buffer name.
        """
        self.misc_lines = None
        self.file_path = None
        self.name = name
        self._data: List[List] = []
        self.is_dirty = False

    def load_from_config(self, color_config, path: Path) -> None:
        """Populate buffer from a ColorConfig instance.

        Args:
            color_config: Loaded color configuration object.
            path: Source file path.
        """
        self.file_path = path
        self.misc_lines = (color_config.misc_lines if hasattr(color_config, "misc_lines") else [])
        self._data = sorted([list(row) for row in color_config._data], key=lambda x: x[0])
        self.is_dirty = False

    @property
    def elevations(self) -> List[float]:
        """Return explicit stop elevations."""
        return [row[0] for row in self._data]

    def iter_stops(self) -> Iterator[Tuple[float, Tuple[int, int, int, int]]]:
        """Iterate explicit palette stops.

        Yields:
            Tuples of ``(elevation, (r, g, b, a))`` for each explicit stop.
        """
        for row in self._data:
            yield row[0], tuple(row[1:5])

    def has_stop(self, elev: float) -> bool:
        """Return whether an explicit stop exists at an elevation.

        Args:
            elev: Elevation to test.

        Returns:
            True if an explicit stop exists.
        """
        return any(math.isclose(row[0], elev, abs_tol=self.ELEV_ABS_TOL) for row in self._data)

    def get_exact_color_at(self, elev: float) -> Tuple[int, int, int, int] | None:
        """Return the exact stored stop color at an elevation.

        Args:
            elev: Elevation to look up.

        Returns:
            Exact RGBA tuple if found, otherwise None.
        """
        for row in self._data:
            if math.isclose(row[0], elev, abs_tol=self.ELEV_ABS_TOL):
                return tuple(row[1:5])
        return None

    def get_color_at(self, target_elev: float) -> Tuple[int, int, int, int]:
        """Sample the palette at an elevation using linear interpolation.

        Args:
            target_elev: Elevation to sample.

        Returns:
            Interpolated RGBA tuple.
        """
        if not self._data:
            return self.DEFAULT_RGBA

        elevs = self.elevations

        if target_elev <= elevs[0]:
            return tuple(self._data[0][1:])
        if target_elev >= elevs[-1]:
            return tuple(self._data[-1][1:])

        idx = bisect_left(elevs, target_elev)

        if elevs[idx] == target_elev:
            return tuple(self._data[idx][1:])

        low_row = self._data[idx - 1]
        high_row = self._data[idx]

        dist = high_row[0] - low_row[0]
        frac = (target_elev - low_row[0]) / dist

        return tuple(int(round(low_row[i] * (1 - frac) + high_row[i] * frac)) for i in range(1, 5))

    def update_or_add_stop(self, elev: float, r: int, g: int, b: int, a: int) -> None:
        """Update an existing stop or insert a new one.

        Args:
            elev: Elevation of the stop.
            r: Red channel.
            g: Green channel.
            b: Blue channel.
            a: Alpha channel.
        """
        for i, row in enumerate(self._data):
            if math.isclose(row[0], elev, abs_tol=self.ELEV_ABS_TOL):
                self._data[i] = [elev, r, g, b, a]
                self.is_dirty = True
                return

        self._data.append([elev, r, g, b, a])
        self._data.sort(key=lambda x: x[0])
        self.is_dirty = True

    def delete_stop(self, elev: float) -> None:
        """Delete an explicit stop.

        Args:
            elev: Elevation to delete.
        """
        self._data = [row for row in self._data if
                      not math.isclose(row[0], elev, abs_tol=self.ELEV_ABS_TOL)]
        self.is_dirty = True

    def apply_hsv_shift(
            self, hue_shift_deg: int = 0, sat_shift_pct: int = 0, val_shift_pct: int = 0, ) -> None:
        """Apply an HSV shift to all explicit palette stops.

        Hue wraps in degrees. Saturation and value shifts are interpreted as
        percentage-point adjustments and clamped before conversion back into
        Qt's 0..255 HSV channel scale.

        Args:
            hue_shift_deg: Hue delta in degrees.
            sat_shift_pct: Saturation delta in percentage points.
            val_shift_pct: Value delta in percentage points.
        """
        if not self._data:
            return

        for row in self._data:
            elev, r, g, b, a = row
            shifted = self._shift_rgba_hsv((r, g, b, a), hue_shift_deg=hue_shift_deg,
                                           sat_shift_pct=sat_shift_pct,
                                           val_shift_pct=val_shift_pct, )
            row[1:5] = list(shifted)

        self.is_dirty = True

    @classmethod
    def _shift_rgba_hsv(
            cls, rgba: Tuple[int, int, int, int], hue_shift_deg: int, sat_shift_pct: int,
            val_shift_pct: int, ) -> Tuple[int, int, int, int]:
        """Return an RGBA tuple with HSV shifts applied.

        Args:
            rgba: Input RGBA tuple.
            hue_shift_deg: Hue delta in degrees.
            sat_shift_pct: Saturation delta in percentage points.
            val_shift_pct: Value delta in percentage points.

        Returns:
            Shifted RGBA tuple.
        """
        color = QColor(*rgba)
        hue, sat, val, alpha = color.getHsv()

        if hue == cls.HUE_UNDEFINED:
            hue = 0

        new_hue = (hue + hue_shift_deg) % 360
        new_sat = cls._shift_hsv_channel_percent(sat, sat_shift_pct)
        new_val = cls._shift_hsv_channel_percent(val, val_shift_pct)

        shifted = QColor.fromHsv(new_hue, new_sat, new_val, alpha)
        return shifted.red(), shifted.green(), shifted.blue(), shifted.alpha()

    @classmethod
    def _shift_hsv_channel_percent(cls, current_0_255: int, delta_pct: int) -> int:
        """Shift a Qt HSV channel by percentage points.

        Args:
            current_0_255: Current Qt HSV channel value in 0..255.
            delta_pct: Percentage-point delta to apply.

        Returns:
            Shifted channel value in 0..255.
        """
        current_pct = round((current_0_255 / cls.HSV_MAX) * cls.PERCENT_MAX)
        new_pct = max(cls.PERCENT_MIN, min(cls.PERCENT_MAX, current_pct + delta_pct))
        return round((new_pct / cls.PERCENT_MAX) * cls.HSV_MAX)
