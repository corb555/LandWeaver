from __future__ import annotations

from pathlib import Path

from affine import AffineError
from pyproj import Transformer
from pyproj.exceptions import ProjError
from rasterio.errors import RasterioError

import rasterio
from landweaverserver.render.preview_extent import calculate_preview_window
from rasterio.warp import transform
from geo_framework.preview_extent import checked_fraction, projected_bookmark


def raster_pixel_to_latlon(
        raster_path: str | Path,
        row: int,
        col: int,
) -> tuple[float, float]:
    """Return the latitude/longitude at the center of one raster pixel.

    Args:
        raster_path: Georeferenced raster to inspect.
        row: Zero-based raster row.
        col: Zero-based raster column.

    Returns:
        ``(latitude, longitude)`` in EPSG:4326.

    Raises:
        ValueError: If the raster has no CRS or the pixel is outside the raster.
    """
    raster_path = Path(raster_path)

    with rasterio.open(raster_path) as src:
        _require_georeferenced(src, raster_path)

        if row < 0 or row >= src.height or col < 0 or col >= src.width:
            raise ValueError(
                f"Raster pixel is outside '{raster_path}': "
                f"row={row}, col={col}, "
                f"size={src.width}x{src.height}."
            )

        map_x, map_y = src.xy(row, col, offset="center")
        return _map_point_to_latlon(map_x, map_y, src.crs)


def image_pixel_to_latlon(
        raster_path: str | Path,
        x: int,
        y: int,
        *,
        image_width: int,
        image_height: int,
) -> tuple[float, float]:
    """Return lat/lon for a pixel in an image derived from a raster.

    ``image_width`` and ``image_height`` describe the image coordinate system
    containing ``x`` and ``y``. They may be the raster's native dimensions or a
    uniformly/non-uniformly downsampled display image.

    The center of the selected image pixel is mapped proportionally into the
    source raster's pixel-coordinate space, then through the raster's affine
    transform and CRS.

    Args:
        raster_path: Georeferenced source raster represented by the image.
        x: Zero-based image column.
        y: Zero-based image row.
        image_width: Width of the image containing ``x``.
        image_height: Height of the image containing ``y``.

    Returns:
        ``(latitude, longitude)`` in EPSG:4326.

    Raises:
        ValueError: If dimensions are invalid, the raster has no CRS, or the
            image pixel is outside the supplied image dimensions.
    """
    raster_path = Path(raster_path)

    if image_width <= 0 or image_height <= 0:
        raise ValueError(
            f"Image dimensions must be positive, got "
            f"{image_width}x{image_height}."
        )

    if x < 0 or x >= image_width or y < 0 or y >= image_height:
        raise ValueError(
            f"Image pixel is outside image: "
            f"x={x}, y={y}, size={image_width}x{image_height}."
        )

    with rasterio.open(raster_path) as src:
        _require_georeferenced(src, raster_path)

        # Map the center of the displayed image pixel into the source raster's
        # continuous pixel-coordinate space. This remains correct when the TIFF
        # was downsampled for display.
        raster_col = (x + 0.5) * src.width / image_width
        raster_row = (y + 0.5) * src.height / image_height

        map_x, map_y = src.transform * (raster_col, raster_row)
        return _map_point_to_latlon(map_x, map_y, src.crs)


def _map_point_to_latlon(
        map_x: float,
        map_y: float,
        source_crs,
) -> tuple[float, float]:
    """Transform one map-coordinate point to EPSG:4326."""
    longitudes, latitudes = transform(
        source_crs,
        "EPSG:4326",
        [map_x],
        [map_y],
    )
    return float(latitudes[0]), float(longitudes[0])


def _require_georeferenced(src, raster_path: Path) -> None:
    """Require the raster information needed for geographic conversion."""
    if src.crs is None:
        raise ValueError(f"Raster has no CRS: '{raster_path}'.")


def geographic_to_fractional(
        raster_path: str | Path, latitude: float, longitude: float,
) -> tuple[float, float]:
    """Convert a WGS84 point into the full raster's normalized position.

    Args:
        raster_path: Full reference raster, not a cropped preview.
        latitude: Geographic latitude in degrees.
        longitude: Geographic longitude in degrees.

    Returns:
        Fractional (row, column) measured from the raster's upper-left corner.

    Raises:
        ValueError: If the location or raster geometry is invalid.
    """
    try:
        with rasterio.open(raster_path) as src:
            _require_georeferenced(src, Path(raster_path))
            x, y = projected_bookmark(latitude, longitude, src.crs)
            col, row = ~src.transform * (x, y)
            return checked_fraction(row / src.height), checked_fraction(col / src.width)
    except (RasterioError, ProjError, OSError, ArithmeticError, AffineError) as exc:
        raise ValueError(f"Cannot locate bookmark in '{raster_path}': {exc}") from exc


def fractional_to_geographic(
        raster_path: str | Path, row: float, col: float,
) -> tuple[float, float]:
    """Convert normalized raster coordinates to WGS84 latitude and longitude.

    Args:
        raster_path: Georeferenced raster represented by the fractions.
        row: Normalized vertical coordinate.
        col: Normalized horizontal coordinate.

    Returns:
        Geographic (latitude, longitude) in degrees.

    Raises:
        ValueError: If the raster or fractions are invalid.
    """
    try:
        with rasterio.open(raster_path) as src:
            _require_georeferenced(src, Path(raster_path))
            x, y = src.transform * (checked_fraction(col) * src.width,
                                    checked_fraction(row) * src.height)
            lon, lat = Transformer.from_crs(src.crs, "EPSG:4326", always_xy=True).transform(
                x, y, errcheck=True)
            return float(lat), float(lon)
    except (RasterioError, ProjError, OSError, ArithmeticError, AffineError) as exc:
        raise ValueError(f"Cannot convert position in '{raster_path}': {exc}") from exc


def target_in_preview(
        raster_path: str | Path, latitude: float, longitude: float, *,
        render_fraction: float, row_focus: float, col_focus: float,
) -> bool:
    """Check a geographic target against the server's exact preview window.

    Args:
        raster_path: Full render anchor raster.
        latitude: WGS84 latitude.
        longitude: WGS84 longitude.
        render_fraction: Requested preview fraction.
        row_focus: Normalized vertical focus.
        col_focus: Normalized horizontal focus.

    Returns:
        True if the target belongs to the requested output window.
    """
    try:
        with rasterio.open(raster_path) as src:
            _require_georeferenced(src, Path(raster_path))
            x, y = projected_bookmark(latitude, longitude, src.crs)
            col, row = ~src.transform * (x, y)
            if render_fraction == 1.0:
                return 0 <= col < src.width and 0 <= row < src.height
            window = calculate_preview_window(src, render_fraction, col_focus, row_focus)
            return (window.col_off <= col < window.col_off + window.width
                    and window.row_off <= row < window.row_off + window.height)
    except (RasterioError, ProjError, OSError, ArithmeticError, AffineError) as exc:
        raise ValueError(f"Cannot validate trace target in '{raster_path}': {exc}") from exc
