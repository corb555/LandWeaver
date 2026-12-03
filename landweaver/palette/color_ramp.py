"""Parser and serializer for GDAL DEM color-relief text files.

Provides I/O support for GDAL color ramp text files formatted as:
`<elevation/value> <red> <green> <blue> [<alpha>]`

Delimiters can be spaces, tabs, or commas. Comment lines (starting with `#`) and
no-data entries (starting with `nv`) are preserved in `misc_lines` during loading
and written at the top of the output file during saving.

Format Specifications:
- Elevation/Value: Floating-point number or integer.
- Red, Green, Blue: Integers in the range [0, 255].
- Alpha (Optional): Integer in the range [0, 255] (defaults to 255/opaque if omitted).
- Comments & No-Data: Lines beginning with `#` or `nv` are stored in `misc_lines`.
"""

from __future__ import annotations

from pathlib import Path
import re


class ColorRamp:
    """Handles loading, parsing, sorting, and saving GDAL DEM color-relief text files.

    Maintains raw metadata/comment lines (`misc_lines`) alongside parsed color stops
    sorted in ascending order by elevation.

    Attributes:
        misc_lines (list[str]): Preserved comment lines (`#...`) and no-data rules (`nv...`).
        _data (list[tuple[float, int, int, int, int]]): Parsed color stops formatted as
            `(elevation, red, green, blue, alpha)`, sorted ascending by elevation.
    """

    def __init__(self) -> None:
        """Initialize an empty ColorRamp instance."""
        self.misc_lines: list[str] = []
        self._data: list[tuple[float, int, int, int, int]] = []

    def load(self, path: Path) -> None:
        """Load and parse a GDAL color-relief text file.

        Reads comment lines (`#`) and no-data directives (`nv`) into `misc_lines`,
        parses valid color stops into `_data`, and sorts stops in ascending order by elevation.

        Args:
            path: Path to the input GDAL color text file.

        Raises:
            FileNotFoundError: If the specified file path does not exist.
            OSError: If an error occurs reading the file.
        """
        self.misc_lines = []
        data: list[tuple[float, int, int, int, int]] = []

        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                # Capture comments and No-Data markers
                if line.startswith("#") or line.startswith("nv"):
                    self.misc_lines.append(line)
                    continue

                try:
                    parsed = self._parse_gdal_line(line)
                    if parsed:
                        data.append(parsed)
                except ValueError as e:
                    print(f"⚠️ Skipping invalid line in {path.name}: {line} ({e})")

        # Sort by elevation ascending for the Buffer's interpolation logic
        self._data = sorted(data, key=lambda x: x[0])

    def save(self, path: Path, data: list[list[float | int]]) -> None:
        """Save color ramp data back to GDAL color-relief text format.

        Writes preserved metadata/comment lines (`misc_lines`) followed by
        space-separated color stop rows sorted ascending by elevation.

        Args:
            path: Target file path to write.
            data: List of color stop rows formatted as `[elevation, r, g, b, a]`.

        Raises:
            OSError: If an error occurs writing the file.
        """
        with open(path, "w", encoding="utf-8") as f:
            # 1. Write preserved metadata/comments
            for line in self.misc_lines:
                f.write(line + "\n")

            # 2. Write color data sorted ascending by elevation
            for row in sorted(data, key=lambda x: x[0]):
                elev, r, g, b, a = row
                # Standard GDAL format is space-separated
                f.write(f"{elev} {int(r)} {int(g)} {int(b)} {int(a)}\n")

    @staticmethod
    def _parse_gdal_line(line: str) -> tuple[float, int, int, int, int] | None:
        """Parse a single 'elevation red green blue [alpha]' text line.

        Supports space, tab, or comma delimiters.

        Args:
            line: Raw line text from a GDAL color file.

        Returns:
            A tuple of `(elevation, r, g, b, a)` if successfully parsed, or `None` if
            the line contains fewer than 4 tokens.

        Raises:
            ValueError: If color components are outside [0, 255] or numeric parsing fails.
        """
        # Split by comma, tab, or space
        parts = re.split(r"[,\t\s]+", line.strip())

        if len(parts) < 4:
            return None

        try:
            # Parse elevation as float
            elevation = float(parts[0])
            # Parse RGB
            r, g, b = [int(p) for p in parts[1:4]]
            # Parse Alpha if exists, else default to 255 (Opaque)
            a = int(parts[4]) if len(parts) > 4 else 255

            # Validation
            if not all(0 <= c <= 255 for c in (r, g, b, a)):
                raise ValueError("Color values must be 0-255")

            return (elevation, r, g, b, a)
        except ValueError as err:
            raise ValueError("Invalid numeric format") from err
