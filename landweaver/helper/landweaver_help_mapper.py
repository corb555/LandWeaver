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

from geo_framework.catalog_provider import CatalogProvider, HelpRef
from types import MappingProxyType
from typing import Any

from geo_framework.yaml_util.command_help_mapper import (
    CommandHelpPattern,
    resolve_command_help,
)

LANDWEAVER_SERVER = "LandWeaverServer"
GEO_VECTOR_TOOLS = "GeoVectorTools"
GEO_RASTER_TOOLS = "GeoRasterTools"
LANDWEAVER = "LandWeaver"
EXTERNAL_COMMANDS = LANDWEAVER
LITEBUILD = "LiteBuild"
_COMMAND_GENERATOR = "command_generator.CommandGenerator"
_BUILD_SECTION_HELP = MappingProxyType({
    "PROJECT": ("schema.YAMLSection",),
    "DIR": ("namespace_resolver.NamespaceResolver",),
    "VARS": ("namespace_resolver.NamespaceResolver",),
    "DOCS": ("build_reporter.BuildReporter",),
    "PROVENANCE": ("provenance.ProvenanceEntry",),
    "PROFILE_GROUPS": ("build_engine.BuildEngine.resolve_profile_group",),
    "PROFILES": ("build_planner.BuildPlanner", _COMMAND_GENERATOR),
    "WORKFLOW": ("dependency_graph.DependencyGraph", _COMMAND_GENERATOR),
    "PARAMETERS": (_COMMAND_GENERATOR,),
})
_BUILD_ITEM_SECTIONS = frozenset({"WORKFLOW", "PARAMETERS", "PROFILES", "PROFILE_GROUPS"})

# Recognize only the explicit directory-creation prelude used by Build rules.
# Arbitrary shell pipelines are not parsed or guessed at.
_MKDIR_PRELUDE = re.compile(
    r'^\s*mkdir\s+-p\s+"[^"\n]+"(?:\s+"[^"\n]+")*\s*&&\s*'
    r'(?P<command>["\']?(?:geo-raster|geo-vector)["\']?(?=\s|$).*)',
    re.DOTALL,
)


FACTOR_OVERVIEW = "factor_library.FactorLibrary"
COMPOSITING_OVERVIEW = "compositing_library.CompositingLibrary"
SURFACE_OVERVIEW = "surface_library"
NOISE_OVERVIEW = "noise_engine.NoiseEngine"
THEME_OVERVIEW = "theme_engine.ThemeEngine"
FILE_OVERVIEW = "file_resolver.FileResolver"
RASTER_SOURCE_OVERVIEW = "source_resolver.SourceResolver"

_FACTOR_OPERATIONS: Mapping[str, str] = MappingProxyType({
    name: f"{FACTOR_OVERVIEW}.{name}"
    for name in (
        "mapped_signal", "raw_source", "theme_composite", "categorical_mask",
        "constrained_signal", "protected_shaping", "noise_overlay",
        "specular_highlights", "proximity_power", "edge_fade",
        "terrain_shading", "effective_snow_elevation", "snow_mask", "density", "cliff_mask",
    )
})

_PIPELINE_OPERATIONS: Mapping[str, str] = MappingProxyType({
    name: f"{COMPOSITING_OVERVIEW}.{name}"
    for name in (
        "blend_surfaces", "create_buffer", "output_buffer", "blend_overlay",
        "blend_buffers", "alpha_over", "multiply", "gradient_fill",
        "adjust_tone", "specular_highlights",
    )
})

_SURFACE_OPERATIONS: Mapping[str, str] = MappingProxyType({
    name: f"{SURFACE_OVERVIEW}.{name}" for name in ("theme", "ramp")
})
_MODIFIER_OPERATIONS: Mapping[str, str] = MappingProxyType({
    "color_mottle": "surface_library.color_mottle",
})

_NO_OPERATIONS: Mapping[str, str] = MappingProxyType({})

# Display order is overview, shared specification, then selected operation.
# HelpResolver searches the same references in reverse for field tooltips.
_SECTION_HELP: Mapping[str, tuple[tuple[str, ...], Mapping[str, str]]] = MappingProxyType({
    "files": ((FILE_OVERVIEW,), _NO_OPERATIONS),
    "sources": ((RASTER_SOURCE_OVERVIEW,), _NO_OPERATIONS),
    "manifest": ((RASTER_SOURCE_OVERVIEW,), _NO_OPERATIONS),
    "factors": ((FACTOR_OVERVIEW, "keys.FactorSpec"), _FACTOR_OPERATIONS),
    "pipeline": ((COMPOSITING_OVERVIEW, "keys.BlendSpec"), _PIPELINE_OPERATIONS),
    "surfaces": ((SURFACE_OVERVIEW, "keys.SurfaceSpec"), _SURFACE_OPERATIONS),
    "modifiers": ((SURFACE_OVERVIEW, "keys.SurfaceModifierSpec"), _MODIFIER_OPERATIONS),
    "noise_profiles": ((NOISE_OVERVIEW, "keys.NoiseSpec"), _NO_OPERATIONS),
    "source_specs": (("keys.SourceRndrSpec",), _NO_OPERATIONS),
    "theme_factors": ((THEME_OVERVIEW,), _NO_OPERATIONS),
    "theme_composite": ((THEME_OVERVIEW,), _NO_OPERATIONS),
})

# External executables have no registered GeoFramework command metadata.
_COMMAND_PATTERNS = (
    CommandHelpPattern(
        r"^gdal\s+raster\s+(?P<operation>[\w-]+)\b",
        EXTERNAL_COMMANDS, "external_command_help.gdal_raster_{operation}",
    ),
    CommandHelpPattern(
        r"^gdaldem\s+(?P<operation>[\w-]+)\b",
        EXTERNAL_COMMANDS, "external_command_help.gdaldem_{operation}",
    ),
    CommandHelpPattern(
        r'^"?\{SCRIPTS_DIR\}/(?P<operation>[\w-]+)\.sh\b',
        EXTERNAL_COMMANDS, "external_command_help.{operation}",
    ),
    CommandHelpPattern(
        r"^(?P<operation>[\w-]+)\b",
        EXTERNAL_COMMANDS, "external_command_help.{operation}",
    ),
)


def create_documentation_provider() -> CatalogProvider:
    """Load the package catalogs used by both LandWeaver YAML editors.

    Returns:
        Provider for application, rendering, build, raster and vector documentation.
    """
    return CatalogProvider.from_packages({
        LANDWEAVER: "landweaver",
        LITEBUILD: "LiteBuild",
        LANDWEAVER_SERVER: "landweaverserver",
        GEO_VECTOR_TOOLS: "GeoVectorTools",
        GEO_RASTER_TOOLS: "GeoRasterTools",
    })


@lru_cache(maxsize=2)
def _command_provider(package: str) -> CatalogProvider | None:
    """Load one installed CLI catalog without importing command implementations."""
    try:
        return CatalogProvider.from_packages({package: package})
    except (OSError, ValueError) as exc:
        logging.getLogger(__name__).warning("Cannot load %s Help catalog: %s", package, exc)
        return None


def _registered_package(command: str) -> str | None:
    """Recognize the owned CLI namespace before external command matching."""
    match = re.match(r'^\s*["\']?(geo-raster|geo-vector)["\']?(?=\s|$)', command)
    if match is None:
        return None
    return GEO_RASTER_TOOLS if match.group(1) == "geo-raster" else GEO_VECTOR_TOOLS


def _operation_reference(command: Any) -> HelpRef | None:
    """Resolve a configured command without interpreting arbitrary shell code."""
    if not isinstance(command, str) or not command.strip():
        return None
    prelude = _MKDIR_PRELUDE.match(command)
    if prelude is not None:
        command = prelude.group("command")
    package = _registered_package(command)
    if package is not None:
        provider = _command_provider(package)
        return provider.resolve_command(command) if provider is not None else None
    match = resolve_command_help(command, _COMMAND_PATTERNS)
    return HelpRef(match.package, match.key) if match is not None else None


def _build_references(context_key: str, meta: Mapping[str, Any] | None) -> tuple[HelpRef, ...]:
    """Map shared LiteBuild fields separately from command option fields.

    Profile identities may contain dots, so split only the section prefix.
    The adapter supplies command metadata for the exact workflow step and marks
    actual option fields; no operation is inferred from an editable step name.
    """
    section, separator, item = context_key.partition(".")
    if section not in _BUILD_SECTION_HELP:
        return ()
    if separator and (section not in _BUILD_ITEM_SECTIONS or not item.strip()):
        return ()
    shared = tuple(HelpRef(LITEBUILD, key) for key in _BUILD_SECTION_HELP[section])
    metadata = meta if isinstance(meta, Mapping) else {}
    if metadata.get("parameter_field") or (section == "PARAMETERS" and separator):
        operation = _operation_reference(metadata.get("command"))
        return (operation,) if operation is not None else ()
    if section == "WORKFLOW" and separator:
        operation = _operation_reference(metadata.get("command"))
        return (*shared, operation) if operation is not None else shared
    return shared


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
        Ordered Help references, from overview through common specification to
        operation-specific help. Unrecognized command options return no mapping;
        workflow structural help remains available.
    """
    if isinstance(context_key, str) and context_key.partition(".")[0] in _BUILD_SECTION_HELP:
        return _build_references(context_key, meta)

    parts = _context_parts(context_key)
    if not parts:
        return ()

    if parts == ["blend_editor"]:
        # The blend configuration controls both palette mixing and inspection.
        # These are existing, explicitly identified application documentation topics.
        return (
            HelpRef(LANDWEAVER, "palette.palette_manager.BlendedPaletteManager"),
            HelpRef(LANDWEAVER, "helper.inspect_point.inspect_sources"),
        )

    if parts == ["theme_registry"]:
        return (HelpRef(LANDWEAVER, "workspace.theme_tab.ThemeTab"),)

    entry = _SECTION_HELP.get(parts[0])
    if entry is None:
        return ()

    topics, operations = entry
    refs = [HelpRef(LANDWEAVER_SERVER, topic) for topic in topics]
    if len(parts) == 3 and operations:
        operation_key = operations.get(parts[2])
        if operation_key is None:
            # An overview alone would conceal the missing operation mapping.
            # An empty result produces the editor's missing-mapping diagnostic.
            return ()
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

    if isinstance(context_key, str) and context_key.partition(".")[0] in _BUILD_SECTION_HELP:
        refs = _build_references(context_key, meta)
        if len(refs) == 1:
            return refs[0].configuration(parameter_name)
        return None

    parts = _context_parts(context_key)
    refs = map_help_context(context_key, meta)
    if not parts or not refs:
        return None
    if len(parts) == 3 and len(refs) > 1:
        operation_ref = refs[-1]
    else:
        return None
    return operation_ref.configuration(parameter_name)
