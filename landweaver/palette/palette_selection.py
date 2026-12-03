"""Identify independently editable ramps in a LandWeaver render configuration.

Blend-managed ramps share a common elevation grid and must be edited through
Blend rather than the single-ramp editor.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def available_single_palettes(
    surfaces: Mapping[str, Any],
    files: Mapping[str, Any],
    blend_editor: Mapping[str, Any] | None,
) -> list[str]:
    """Return color-ramp references not managed by the Blend editor.

    Args:
        surfaces: Render configuration's surface definitions.
        files: Logical-file registry.
        blend_editor: Optional Blend editor configuration.

    Returns:
        Sorted, unique references to separately editable color ramps.

    Raises:
        ValueError: If Blend palette declarations are malformed. In this case
            the caller must not offer any potentially shared ramps for editing.
    """
    reserved: set[str] = set()
    if blend_editor is not None:
        if not isinstance(blend_editor, Mapping):
            raise ValueError("blend_editor must be a mapping")
        palettes = blend_editor.get("palettes", {})
        if not isinstance(palettes, Mapping):
            raise ValueError("blend_editor.palettes must be a mapping")
        for group_name, group in palettes.items():
            if not isinstance(group, Mapping):
                raise ValueError(f"blend_editor.palettes.{group_name} must be a mapping")
            for name in group.values():
                if not isinstance(name, str) or not name:
                    raise ValueError("Blend palette references must be nonempty strings")
                reserved.add(name)

    refs = {
        ref
        for surface in surfaces.values()
        if isinstance(surface, Mapping) and surface.get("op") == "ramp"
        for ref in [surface.get("color_ramp")]
        if isinstance(ref, str) and ref in files and ref not in reserved
    }
    return sorted(refs)
