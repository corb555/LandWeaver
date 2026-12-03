"""Explicit, non-destructive migration of legacy fractional bookmarks."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import rasterio
from pyproj import Transformer
from geo_framework.bookmark_manager import Bookmark, BookmarkManager


class LegacyMarkerSource(Protocol):
    """Existing UserPersistence marker-reading interface."""

    def get_markers(self, region: str) -> dict[str, tuple[float, float]]: ...


def migrate_profile_bookmarks(source: LegacyMarkerSource, manager: BookmarkManager,
                              profile: str, original_raster: str | Path) -> int:
    """Import legacy markers using explicitly confirmed original raster geometry.

    Args:
        source: Existing user persistence instance.
        manager: Geographic bookmark destination.
        profile: Legacy region and production profile name.
        original_raster: Raster whose geometry the legacy markers refer to.
            Caller must confirm this is the original geometry, not a cropped preview.

    Returns:
        Number of newly imported bookmarks. Existing names and legacy YAML are
        unchanged. Repeating the import is safe.

    Raises:
        ValueError: If the raster lacks a CRS or a marker is invalid.
        BookmarkError: If the destination cannot be read or written.
    """
    markers = source.get_markers(profile)
    if not markers:
        return 0
    bookmarks = []
    with rasterio.open(original_raster) as raster:
        if raster.crs is None:
            raise ValueError(f'Original raster has no CRS: {original_raster}')
        transformer = Transformer.from_crs(raster.crs, 'EPSG:4326', always_xy=True)
        for name, (row, col) in markers.items():
            if not (0 <= row <= 1 and 0 <= col <= 1):
                raise ValueError(f'Invalid fractional marker: {name}')
            x, y = raster.transform * (col * raster.width, row * raster.height)
            lon, lat = transformer.transform(x, y, errcheck=True)
            bookmarks.append(Bookmark(profile, name, lat, lon))
    return manager.import_missing(bookmarks)
