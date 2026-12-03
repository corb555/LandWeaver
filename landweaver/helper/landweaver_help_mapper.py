"""Map LandWeaver editor contexts and LiteBuild commands to Help references.

Render documentation uses explicit application mappings. LiteBuild Help uses the
selected workflow item's current ``RULE.COMMAND`` supplied as runtime metadata;
user-editable workflow step names are never treated as operation identifiers.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
import logging
import re

from geo_framework.documentation_provider import DocumentationProvider, HelpRef
from types import MappingProxyType
from typing import Any

from geo_framework.yaml_util.command_help_mapper import (
    CommandHelpPattern,
    resolve_command_help,
)

LANDWEAVER_SERVER = "LandWeaverServer"
GEO_VECTOR_TOOLS = "GeoVectorTools"
GEO_RASTER_TOOLS = "GeoRasterTools"
EXTERNAL_COMMANDS = "LandWeaver"
LITEBUILD_SECTIONS = frozenset({"PARAMETERS", "WORKFLOW"})


FACTOR_OVERVIEW = "factor_library.FactorLibrary"
COMPOSITING_OVERVIEW = "compositing_library.CompositingLibrary"
SURFACE_OVERVIEW = "surface_library"
NOISE_OVERVIEW = "noise_engine.NoiseEngine"
THEME_OVERVIEW = "theme_engine.ThemeEngine"
FILE_OVERVIEW = "file_resolver.FileResolver"
RASTER_SOURCE_OVERVIEW = "raster_source_resolver.RasterSourceResolver"

_FACTOR_OPERATIONS: Mapping[str, str] = MappingProxyType({
    name: f"{FACTOR_OVERVIEW}.{name}"
    for name in (
        "mapped_signal", "raw_source", "theme_composite", "categorical_mask",
        "constrained_signal", "protected_shaping", "noise_overlay",
        "specular_highlights", "proximity_power", "edge_fade",
        "terrain_shading", "effective_snow_elevation", "snow_mask",
    )
})

_PIPELINE_OPERATIONS: Mapping[str, str] = MappingProxyType({
    name: f"{COMPOSITING_OVERVIEW}.{method}"
    for name, method in {
        "blend_surfaces": "blend_surfaces", "create_buffer": "create_buffer",
        "output_buffer": "output_buffer", "blend_overlay": "blend_overlay_op",
        "blend_buffers": "blend_buffers", "alpha_over": "alpha_over_op",
        "multiply": "multiply_op", "gradient_fill": "gradient_fill",
        "adjust_tone": "adjust_tone", "specular_highlights": "specular_highlights",
    }.items()
})

_SURFACE_OPERATIONS: Mapping[str, str] = MappingProxyType({
    "theme": "surface_library.theme_operator",
    "ramp": "surface_library.ramp_operator",
})
_MODIFIER_OPERATIONS: Mapping[str, str] = MappingProxyType({
    "color_mottle": "surface_library.mottle_color",
})

_SECTION_HELP: Mapping[str, tuple[str, Mapping[str, str]]] = MappingProxyType({
    "files": (FILE_OVERVIEW, MappingProxyType({})),
    "sources": (RASTER_SOURCE_OVERVIEW, MappingProxyType({})),
    "manifest": (RASTER_SOURCE_OVERVIEW, MappingProxyType({})),
    "factors": (FACTOR_OVERVIEW, _FACTOR_OPERATIONS),
    "pipeline": (COMPOSITING_OVERVIEW, _PIPELINE_OPERATIONS),
    "surfaces": (SURFACE_OVERVIEW, _SURFACE_OPERATIONS),
    "modifiers": (SURFACE_OVERVIEW, _MODIFIER_OPERATIONS),
    "noise_profiles": (NOISE_OVERVIEW, MappingProxyType({})),
    "theme_factors": (THEME_OVERVIEW, MappingProxyType({})),
    "theme_composite": (THEME_OVERVIEW, MappingProxyType({})),
})

# External executables have no registered GeoFramework command metadata.
_COMMAND_PATTERNS = (
    CommandHelpPattern(
        r"^gdal\s+raster\s+(?P<operation>[\w-]+)\b",
        EXTERNAL_COMMANDS, "external_commands.gdal_raster_{operation}",
    ),
    CommandHelpPattern(
        r"^gdaldem\s+(?P<operation>[\w-]+)\b",
        EXTERNAL_COMMANDS, "external_commands.gdaldem_{operation}",
    ),
    CommandHelpPattern(
        r'^"?\{SCRIPTS_DIR\}/(?P<operation>[\w-]+)\.sh\b',
        EXTERNAL_COMMANDS, "external_commands.{operation}",
    ),
    CommandHelpPattern(
        r"^(?P<operation>[\w-]+)\b",
        EXTERNAL_COMMANDS, "external_commands.{operation}",
    ),
)


@lru_cache(maxsize=2)
def _command_provider(package: str) -> DocumentationProvider | None:
    """Load one installed CLI catalog without importing command implementations."""
    try:
        return DocumentationProvider.from_packages({package: package})
    except (OSError, ValueError) as exc:
        logging.getLogger(__name__).warning("Cannot load %s Help catalog: %s", package, exc)
        return None


def _registered_package(command: str) -> str | None:
    """Recognize the owned CLI namespace before external command matching."""
    match = re.match(r'^\s*["\']?(geo-raster|geo-vector)["\']?(?=\s|$)', command)
    if match is None:
        return None
    return GEO_RASTER_TOOLS if match.group(1) == "geo-raster" else GEO_VECTOR_TOOLS


def _context_parts(context_key: str) -> list[str]:
    """Return valid editor context components, or an empty list."""
    if not isinstance(context_key, str) or not context_key:
        return []
    parts = context_key.split(".")
    return parts if len(parts) <= 3 and all(p and p == p.strip() for p in parts) else []


def map_help_context(
    context_key: str,
    meta: Mapping[str, Any] | None = None,
) -> tuple[HelpRef, ...]:
    """Resolve a YAML context to package-qualified documentation topics.

    Args:
        context_key: Editor context such as ``WORKFLOW.Relief-RayshadeCast``.
        meta: Optional current configuration metadata; ``command`` is the
            selected item's unexpanded ``RULE.COMMAND`` string.

    Returns:
        Ordered Help references. Missing or unrecognized commands return none.
    """
    parts = _context_parts(context_key)
    if not parts:
        return ()

    if parts[0] in LITEBUILD_SECTIONS:
        if len(parts) != 2 or not isinstance(meta, Mapping):
            return ()
        command = meta.get("command")
        if not isinstance(command, str):
            return ()
        package = _registered_package(command)
        if package is not None:
            provider = _command_provider(package)
            ref = provider.resolve_command(command) if provider is not None else None
            return (ref,) if ref is not None else ()
        match = resolve_command_help(command, _COMMAND_PATTERNS)
        return (HelpRef(match.package, match.key),) if match is not None else ()

    entry = _SECTION_HELP.get(parts[0])
    if entry is None:
        return ()

    overview, operations = entry
    refs = [HelpRef(LANDWEAVER_SERVER, overview)]
    if len(parts) == 3:
        operation_key = operations.get(parts[2])
        if operation_key:
            refs.append(HelpRef(LANDWEAVER_SERVER, operation_key))
    return tuple(refs)


def map_parameter_help(
    context_key: str,
    parameter_name: str,
    meta: Mapping[str, Any] | None = None,
) -> HelpRef | None:
    """Resolve a field to its catalog ``Configuration`` documentation key.

    Args:
        context_key: Editor context for the selected item.
        parameter_name: Exact field name, including hyphens.
        meta: Optional current workflow command metadata.

    Returns:
        Documentation reference, or ``None`` if the field cannot be mapped.
    """
    if (not isinstance(parameter_name, str) or not parameter_name
            or parameter_name != parameter_name.strip()
            or "." in parameter_name):
        return None

    parts = _context_parts(context_key)
    refs = map_help_context(context_key, meta)
    if not parts or not refs:
        return None
    if parts[0] in LITEBUILD_SECTIONS:
        operation_ref = refs[0]
    elif len(parts) == 3 and len(refs) > 1:
        operation_ref = refs[-1]
    else:
        return None
    ref = operation_ref.configuration(parameter_name)
    if operation_ref.package in {GEO_RASTER_TOOLS, GEO_VECTOR_TOOLS} and "-" in parameter_name:
        provider = _command_provider(operation_ref.package)
        if provider is not None and provider.get_help_text(ref) is None:
            normalized = operation_ref.configuration(parameter_name.replace("-", "_"))
            if provider.get_help_text(normalized) is not None:
                return normalized
    return ref
