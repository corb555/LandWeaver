"""Render-settings YAML editor panel."""

from __future__ import annotations

import logging
from copy import deepcopy
from collections.abc import Mapping
from typing import Any, Optional

from geo_framework.yaml_util.yaml_settings_panel_base import YamlSettingsPanelBase
from geo_framework.catalog_provider import CatalogProvider
from landweaver.helper.landweaver_help_mapper import (
    COMPOSITING_OVERVIEW, LANDWEAVER_SERVER, create_documentation_provider, map_help_context,
)
from geo_framework.yaml_util.yaml_reader import ConfigError, ConfigLoader
from landweaverserver.common.yml_reader import ConfigError as ServerConfigError
from landweaverserver.contract.schema import RENDER_SCHEMA, SectionName
from landweaverserver.render.render_config import RenderConfig
from PySide6.QtWidgets import QSizePolicy, QWidget

# Currently unused:
SECTION_DESCRIPTIONS = {
    SectionName.FILES: "palettes and style files", SectionName.SOURCES: "raster sources",
    SectionName.SURFACES: "renderable surfaces",
    SectionName.MODIFIERS: "surface color and texture adjustments",
    SectionName.FACTORS: "mask and blending factors", SectionName.BLEND_EDITOR: "editor settings",
    SectionName.PIPELINE: "rendering operations", SectionName.OUTPUT: "output settings",
    SectionName.NOISE_PROFILES: "",
}

RELATED_SECTIONS = {
    SectionName.SURFACES: "modifiers", SectionName.MODIFIERS: "noise_profiles",
    SectionName.THEME_FACTORS: "noise_profiles",
}

LOGGER = logging.getLogger(__name__)


def _render_editor_schema(provider: CatalogProvider) -> dict[str, Any]:
    """Bind published compositing parameter contracts to the editor schema.

    The server's schema remains unchanged; RenderConfig owns semantic validation.
    Both namespaces must be explicitly published for every allowed operation,
    including operations with no parameters. If a contract is missing, retain
    the unresolved selector so the existing YAML fallback remains available.

    Args:
        provider: Package-owned documentation and parameter schema provider.

    Returns:
        Independent editor schema with the published selectors bound when complete.
    """
    schema = deepcopy(RENDER_SCHEMA)
    fields = schema["pipeline"]["schema"]["schema"]
    namespaces = ("params", "system_params")
    schemas = {namespace: {} for namespace in namespaces}
    for operation in fields["op"]["allowed"]:
        key = f"{COMPOSITING_OVERVIEW}.{operation}"
        contract = provider.get_parameter_schema(key, catalog=LANDWEAVER_SERVER)
        if not isinstance(contract, Mapping) or any(
                not isinstance(contract.get(namespace), Mapping) for namespace in namespaces):
            LOGGER.error(
                "Cannot bind pipeline form schemas: missing or invalid parameter contract "
                "%s:%s (expected params and system_params). Regenerate the server catalog.",
                LANDWEAVER_SERVER, key,
            )
            return schema
        for namespace in namespaces:
            schemas[namespace][operation] = contract[namespace]
    for namespace in namespaces:
        fields[namespace]["meta"]["schemas"] = schemas[namespace]
    return schema


class RenderSettingsPanel(YamlSettingsPanelBase):
    """Edit the LandWeaver render configuration.

    Generic YAML editing behavior is provided by ``YamlSettingsPanelBase``.
    This panel owns render-specific validation, section labels, and
    orchestrator synchronization.
    """

    def __init__(
            self, config_path, config_error, orchestrator: Optional[object] = None,
            parent: Optional[QWidget] = None, ) -> None:
        self.orchestrator = orchestrator

        # Load the same package-owned catalogs used by the Build editor.
        documentation_provider = create_documentation_provider()

        super().__init__(config_path, config_error, validator=ConfigLoader(schema=_render_editor_schema(documentation_provider)),
            domain=" ", config_class=RenderConfig,
            candidate_validator=RenderConfig.from_data, validator_error_type=ServerConfigError,
            history_enabled=True,
            documentation_provider=documentation_provider,
            documentation_key_mapper=map_help_context, parent=parent, )

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding, )

    def _section_label(self, section_name: str) -> str:
        """Return the render-specific section selector label."""
        # description = SECTION_DESCRIPTIONS.get(section_name)

        if section_name and len(section_name) > 0:
            return section_name
        return ""

    def _related_section_name(self, section_name: str) -> str | None:
        """Return the read-only reference section shown with a render section."""
        return RELATED_SECTIONS.get(section_name)

    def _after_file_loaded(self, document: dict[str, Any]) -> None:
        """Notify the application that the render configuration is available."""
        del document
        self._sync_orchestrator()

    def _after_file_saved(self) -> None:
        """Notify the application after the saved render configuration changes."""
        self._sync_orchestrator()

    def _sync_orchestrator(self) -> None:
        """Notify the UI orchestrator only when the render configuration is valid."""
        if self.orchestrator is None or self.file_path is None:
            return

        update_panels = getattr(self.orchestrator, "update_panels", None, )

        if not callable(update_panels):
            return

        try:
            document = RenderConfig.load(self.file_path)
        except (ConfigError, ServerConfigError, OSError):
            # Do not publish a configuration that changed or became invalid
            # between GeoFramework's validated save and this notification.
            return

        update_panels(document)
