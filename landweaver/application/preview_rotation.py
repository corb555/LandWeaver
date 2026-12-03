"""Bounded rotation of two fixed LandWeaver preview TIFFs.

Paths are built from the configured output directory and fixed region filename.
"""
from __future__ import annotations

from pathlib import Path


class PreviewRotation:
    """Rotate one known preview path, and restore it on a failed render.

    Args:
        current_path: Deterministic preview output path.

    Raises:
        ValueError: If the path does not follow the fixed preview naming contract.
    """

    def __init__(self, current_path: Path) -> None:
        self.current_path = Path(current_path)
        if not self.current_path.name.endswith("_prev.tif"):
            raise ValueError(f"Not a fixed preview TIFF: {self.current_path}")
        self.previous_path = self.current_path.with_name(
            self.current_path.name.removesuffix("_prev.tif") + "_prev1.tif"
        )
        self.rotated = False

    @classmethod
    def for_region(cls, output_directory: Path, region: str) -> "PreviewRotation":
        """Construct rotation paths from the established output directory.

        Args:
            output_directory: Configured render output directory for the region.
            region: Region identifier used as the output filename prefix.

        Returns:
            Rotation for ``<region>_biome_prev.tif`` and ``_prev1.tif``.

        Raises:
            ValueError: If the region is empty or contains path separators.
        """
        if not region or region in {".", ".."} or "/" in region or "\\" in region:
            raise ValueError(f"Invalid preview region identifier: {region!r}")
        return cls(Path(output_directory) / f"{region}_biome_prev.tif")

    def begin(self) -> bool:
        """Replace previous with current immediately before submitting a request.

        Returns:
            True if an existing preview was rotated, otherwise False.
        """
        if not self.current_path.is_file():
            return False
        self.current_path.replace(self.previous_path)
        self.rotated = True
        return True

    def commit(self) -> None:
        """Accept the new preview and keep the rotated previous preview."""
        self.rotated = False

    def rollback(self) -> None:
        """Restore the last successful preview after a terminal render failure."""
        if not self.rotated:
            return
        # A failed render may have left a partial output. The server must have
        # reported a terminal error before this operation is called.
        self.previous_path.replace(self.current_path)
        self.rotated = False
