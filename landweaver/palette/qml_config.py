"""Read, validate, and atomically update the color palette in QGIS QML styles.

The category registry is supplied by the caller; this module does not depend on
GeoRasterTools, YAML, Qt, or LandWeaver.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

PALETTE_ENTRY_TAG = "paletteEntry"
COLOR_PALETTE_CLOSE = "</colorPalette>"
COLOR_PALETTE_BLOCK_RE = re.compile(
    r"(?P<open><colorPalette\b[^>]*>)(?P<body>.*?)(?P<close></colorPalette>)",
    flags=re.DOTALL | re.IGNORECASE,
)
COLOR_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\Z")
MAX_CLASS_VALUE = 255
DEFAULT_COLOR = "#000000"
DEFAULT_ALPHA = 255


@dataclass(frozen=True, slots=True)
class PaletteEntry:
    """A single QML palette entry, in its original file order.

    Attributes:
        label: Class name (matched exactly against the YAML class registry).
        value: Decimal class ID stored as a string in QML.
        color_hex: RGB color, in ``#RRGGBB`` form.
        alpha: Opacity from 0 to 255.
    """

    label: str
    value: str
    color_hex: str
    alpha: int


class QmlPalette:
    """Manage only the ``colorPalette`` element of an existing QGIS QML file."""

    def __init__(self, qml_path: Path) -> None:
        self.qml_path = Path(qml_path)
        self._raw_text: str | None = None
        self._open_tag_text: str | None = None
        self.entries: list[PaletteEntry] = []

    def load(self) -> None:
        """Parse palette entries without altering the rest of the QML document."""
        text = self.qml_path.read_text(encoding="utf-8")
        match = COLOR_PALETTE_BLOCK_RE.search(text)
        if match is None:
            raise ValueError(f"No <colorPalette> block found in {self.qml_path}")
        wrapped = f"<root>{match.group('open')}{match.group('body')}{match.group('close')}</root>"
        try:
            root = ET.fromstring(wrapped)
        except ET.ParseError as exc:
            raise ValueError(f"Invalid colorPalette XML in {self.qml_path}: {exc}") from exc
        palette = root.find("colorPalette")
        if palette is None:
            raise ValueError(f"Missing colorPalette in {self.qml_path}")
        entries = []
        for element in palette.findall(PALETTE_ENTRY_TAG):
            try:
                alpha = int(element.get("alpha", str(DEFAULT_ALPHA)))
            except ValueError as exc:
                raise ValueError(f"Invalid alpha in palette entry {element.get('label')!r}") from exc
            entries.append(PaletteEntry(
                label=element.get("label", ""),
                value=element.get("value", ""),
                color_hex=element.get("color", DEFAULT_COLOR),
                alpha=alpha,
            ))
        self._raw_text = text
        self._open_tag_text = match.group("open")
        self.entries = entries

    def set_entry(self, index: int, entry: PaletteEntry) -> None:
        """Replace one entry by stable file-order index.

        Args:
            index: Entry's file-order index.
            entry: New entry, including any staged label or color changes.
        """
        self.entries[index] = entry

    def update_color(self, *, label: str, color_hex: str, alpha: int) -> None:
        """Update the color of one uniquely named palette entry.

        Args:
            label: Existing palette label.
            color_hex: RGB hexadecimal color.
            alpha: Opacity from 0 to 255.
        """
        matches = [i for i, item in enumerate(self.entries) if item.label == label]
        if len(matches) != 1:
            raise KeyError(f"Palette label must occur exactly once: {label!r}")
        self.update_color_at(matches[0], color_hex=color_hex, alpha=alpha)

    def update_color_at(self, index: int, *, color_hex: str, alpha: int) -> None:
        """Change color without depending on potentially edited class names."""
        if not COLOR_HEX_RE.fullmatch(color_hex):
            raise ValueError(f"Invalid RGB hex color: {color_hex!r}")
        if isinstance(alpha, bool) or not isinstance(alpha, int) or not 0 <= alpha <= DEFAULT_ALPHA:
            raise ValueError(f"Alpha must be an integer from 0 to {DEFAULT_ALPHA}.")
        self.entries[index] = replace(self.entries[index], color_hex=color_hex, alpha=alpha)

    def add_missing_classes(self, categories: Mapping[str, int]) -> int:
        """Append palette entries for YAML classes absent from the palette.

        Newly created classes use black/opaque as an explicit placeholder.
        Existing entries, including their colors and order, are preserved.
        """
        validated = self._validate_categories(categories)
        current = {entry.label for entry in self.entries}
        missing = sorted(validated.keys() - current, key=str.casefold)
        self.entries.extend(PaletteEntry(name, str(validated[name]), DEFAULT_COLOR, DEFAULT_ALPHA)
                            for name in missing)
        return len(missing)

    @staticmethod
    def _validate_categories(categories: Mapping[str, int]) -> dict[str, int]:
        """Validate the caller-supplied, already YAML-validated class registry."""
        if not isinstance(categories, Mapping) or not categories:
            raise ValueError("A nonempty validated YAML class registry is required.")
        result: dict[str, int] = {}
        used: set[int] = set()
        for name, value in categories.items():
            if not isinstance(name, str) or not name or name != name.strip():
                raise ValueError(f"Invalid YAML category name: {name!r}")
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_CLASS_VALUE:
                raise ValueError(f"Invalid YAML class ID for {name!r}: {value!r}")
            if value in used:
                raise ValueError(f"Duplicate YAML class ID: {value}")
            used.add(value)
            result[name] = value
        return result

    @classmethod
    def synchronized_entries(
        cls, entries: Sequence[PaletteEntry], categories: Mapping[str, int],
    ) -> list[PaletteEntry]:
        """Return a fully validated palette with IDs derived from YAML.

        Args:
            entries: Staged palette entries in original QML file order.
            categories: Validated YAML class name-to-ID mapping.

        Returns:
            New entries with canonical IDs, without changing ``entries``.

        Raises:
            ValueError: If names, coverage, colors, or IDs are invalid.
        """
        authoritative = cls._validate_categories(categories)
        labels = [entry.label for entry in entries]
        duplicates = sorted(label for label, count in Counter(labels).items() if count > 1)
        if duplicates:
            raise ValueError(f"Duplicate QML class labels: {', '.join(duplicates)}")
        unknown = sorted(set(labels) - authoritative.keys())
        missing = sorted(authoritative.keys() - set(labels))
        if unknown or missing:
            messages = []
            if unknown:
                messages.append(f"QML labels missing from YAML: {', '.join(unknown)}")
            if missing:
                messages.append(f"YAML classes missing from QML: {', '.join(missing)}")
            raise ValueError("; ".join(messages))
        updated = []
        for entry in entries:
            if not COLOR_HEX_RE.fullmatch(entry.color_hex):
                raise ValueError(f"Invalid RGB color for {entry.label!r}: {entry.color_hex!r}")
            if (isinstance(entry.alpha, bool) or not isinstance(entry.alpha, int)
                    or not 0 <= entry.alpha <= DEFAULT_ALPHA):
                raise ValueError(f"Invalid alpha for {entry.label!r}: {entry.alpha!r}")
            updated.append(replace(entry, value=str(authoritative[entry.label])))
        return updated

    def synchronize(self, categories: Mapping[str, int]) -> None:
        """Resolve all QML IDs from YAML; do not mutate on validation failure."""
        self.entries = self.synchronized_entries(self.entries, categories)

    def update_values(self, values: dict[str, str]) -> None:
        """Legacy API for changing IDs; ThemeTab must use :meth:`synchronize`.

        Raises:
            ValueError: If an ID is malformed or duplicated.
            KeyError: If a supplied label does not exist.
        """
        known = {entry.label for entry in self.entries}
        unknown = values.keys() - known
        if unknown:
            raise KeyError(f"Unknown palette labels: {', '.join(sorted(unknown))}")
        updated = [replace(entry, value=values.get(entry.label, entry.value)) for entry in self.entries]
        ids = [entry.value for entry in updated]
        if any(not re.fullmatch(r"(?:0|[1-9][0-9]*)", value) for value in ids):
            raise ValueError("QML category IDs must be nonnegative decimal integers.")
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate QML category IDs.")
        self.entries = updated

    def write(self, out_path: Path | None = None, *, entries: Sequence[PaletteEntry] | None = None) -> None:
        """Atomically replace the QML file after fully formatting palette entries.

        Args:
            out_path: Optional alternative output destination.
            entries: Optional fully validated staged entries; committed in memory
                only after the file write succeeds.

        Raises:
            RuntimeError: If the palette has not been loaded.
            OSError: If the atomic replacement fails.
        """
        if self._raw_text is None or self._open_tag_text is None:
            raise RuntimeError("QmlPalette.write() called before load().")
        items = list(self.entries if entries is None else entries)
        match = COLOR_PALETTE_BLOCK_RE.search(self._raw_text)
        if match is None:
            raise ValueError(f"No <colorPalette> block found in {self.qml_path}")
        start = match.start("open")
        line_start = self._raw_text.rfind("\n", 0, start) + 1
        indent_match = re.match(r"[ \t]*", self._raw_text[line_start:start])
        indent = indent_match.group(0) if indent_match else ""
        body = self._format_palette_entries(items, indent=f"{indent}  ")
        block = f"{self._open_tag_text}\n{body}\n{indent}{COLOR_PALETTE_CLOSE}"
        new_text = f"{self._raw_text[:start]}{block}{self._raw_text[match.end('close'):]}"
        target = Path(out_path) if out_path is not None else self.qml_path
        target.parent.mkdir(parents=True, exist_ok=True)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                             dir=target.parent, prefix=f".{target.name}.",
                                             suffix=".tmp", delete=False) as stream:
                temp_path = Path(stream.name)
                if target.exists():
                    os.chmod(temp_path, target.stat().st_mode & 0o777)
                stream.write(new_text)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, target)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
        self._raw_text = new_text if target == self.qml_path else self._raw_text
        self.entries = items

    @staticmethod
    def _format_palette_entries(entries: Sequence[PaletteEntry], *, indent: str) -> str:
        """Serialize entries in original order without changing unrelated QML."""
        return "\n".join(
            f'{indent}<paletteEntry color="{_xml_escape(entry.color_hex)}" '
            f'label="{_xml_escape(entry.label)}" value="{_xml_escape(entry.value)}" '
            f'alpha="{entry.alpha}"/>'
            for entry in entries
        )

    def value_for_label(self, label: str) -> int:
        """Return the stored numeric ID for a named entry."""
        entry = next((entry for entry in self.entries if entry.label == label), None)
        if entry is None:
            raise KeyError(f"Palette label not found: {label}")
        return int(entry.value)


def _xml_escape(value: str) -> str:
    """Escape XML attribute metacharacters."""
    return (value.replace("&", "&amp;").replace('"', "&quot;")
            .replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;"))
