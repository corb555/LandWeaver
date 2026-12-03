from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import rasterio
from rasterio.transform import from_bounds
from rasterio.warp import transform

from raster_point import image_pixel_to_latlon, raster_pixel_to_latlon


def _assert_close(actual: tuple[float, float], expected: tuple[float, float]) -> None:
    assert abs(actual[0] - expected[0]) < 1e-6, (actual, expected)
    assert abs(actual[1] - expected[1]) < 1e-6, (actual, expected)


def main() -> None:
    # Synthetic EPSG:3857 raster whose geographic answers can be calculated
    # independently from its affine transform.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "known.tif"

        width = 1000
        height = 500
        left = -13_600_000.0
        bottom = 5_800_000.0
        right = -13_400_000.0
        top = 6_000_000.0
        affine = from_bounds(left, bottom, right, top, width, height)

        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            width=width,
            height=height,
            count=1,
            dtype="uint8",
            crs="EPSG:3857",
            transform=affine,
        ) as dst:
            dst.write(np.zeros((1, height, width), dtype=np.uint8))

        # Raster upper-left pixel center.
        map_x, map_y = affine * (0.5, 0.5)
        lon, lat = transform("EPSG:3857", "EPSG:4326", [map_x], [map_y])
        expected_ul = (lat[0], lon[0])
        _assert_close(raster_pixel_to_latlon(path, 0, 0), expected_ul)

        # Raster center pixel.
        row = height // 2
        col = width // 2
        map_x, map_y = affine * (col + 0.5, row + 0.5)
        lon, lat = transform("EPSG:3857", "EPSG:4326", [map_x], [map_y])
        expected_center = (lat[0], lon[0])
        _assert_close(raster_pixel_to_latlon(path, row, col), expected_center)

        # Raster lower-right pixel center.
        row = height - 1
        col = width - 1
        map_x, map_y = affine * (col + 0.5, row + 0.5)
        lon, lat = transform("EPSG:3857", "EPSG:4326", [map_x], [map_y])
        expected_lr = (lat[0], lon[0])
        _assert_close(raster_pixel_to_latlon(path, row, col), expected_lr)

        # Verify downsampled display coordinates map to the same geographic
        # area. A 500x250 display represents the 1000x500 raster.
        display_width = 500
        display_height = 250
        x = 250
        y = 125

        raster_col = (x + 0.5) * width / display_width
        raster_row = (y + 0.5) * height / display_height
        map_x, map_y = affine * (raster_col, raster_row)
        lon, lat = transform("EPSG:3857", "EPSG:4326", [map_x], [map_y])
        expected_display_center = (lat[0], lon[0])

        _assert_close(
            image_pixel_to_latlon(
                path,
                x,
                y,
                image_width=display_width,
                image_height=display_height,
            ),
            expected_display_center,
        )

        print("upper-left:", raster_pixel_to_latlon(path, 0, 0))
        print("center:", raster_pixel_to_latlon(path, height // 2, width // 2))
        print("lower-right:", raster_pixel_to_latlon(path, height - 1, width - 1))
        print(
            "downsampled display center:",
            image_pixel_to_latlon(
                path,
                250,
                125,
                image_width=500,
                image_height=250,
            ),
        )
        print("All synthetic coordinate checks passed.")


if __name__ == "__main__":
    main()
