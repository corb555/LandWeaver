"""Render-settings YAML editor panel."""

from __future__ import annotations

import logging
from typing import Any, Optional
from geo_framework.documentation_provider import DocumentationProvider

from geo_framework.yaml_util.yaml_settings_panel_base import YamlSettingsPanelBase
from landweaver.helper.landweaver_help_mapper import map_help_context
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

        # Documentation is a development-generated LandWeaverServer package resource. Read it
        # once here; the shared editor never assumes an application-specific
        # catalog location. as_file supports non-filesystem package resources.
        documentation_provider = DocumentationProvider.from_packages({"LandWeaverServer": "landweaverserver", "GeoVectorTools": "GeoVectorTools","GeoRasterTools": "GeoRasterTools"})

        super().__init__(config_path, config_error, validator=ConfigLoader(schema=RENDER_SCHEMA),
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
