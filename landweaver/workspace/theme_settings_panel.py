"""Edit thematic classification YAML using GeoFramework's shared contract."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtWidgets import QWidget

from geo_framework.classification import (
    THEME_RECLASSIFY_SCHEMA,
    load_theme_config,
    validate_theme_config,
)
from geo_framework.yaml_util.yaml_reader import ConfigLoader
from geo_framework.yaml_util.yaml_settings_panel_base import YamlSettingsPanelBase


def validate_theme_candidate(
    document: dict[str, Any], *, config_path: str | Path | None = None,
) -> dict[str, Any]:
    """Validate an editor candidate with the shared classification contract.

    Args:
        document: Parsed candidate configuration.
        config_path: Path supplied by the editor; not needed for validation.

    Returns:
        Validated classification configuration.

    Raises:
        ValueError: If the candidate violates the shared contract.
    """
    return validate_theme_config(document)


class ThemeSettingsPanel(YamlSettingsPanelBase):
    """Standard YAML editor for any ThemeReclassify source.

    Args:
        config_path: Classification configuration file.
        config_error: Existing configuration error, if any.
        parent: Parent widget.
        documentation_provider: Optional Help catalog provider.
    """

    def __init__(
        self,
        config_path: str | Path,
        config_error: Exception | None = None,
        parent: QWidget | None = None,
        *,
        documentation_provider=None,
    ) -> None:
        super().__init__(
            config_path,
            config_error,
            validator=ConfigLoader(schema=THEME_RECLASSIFY_SCHEMA),
            domain="Theme Reclassification",
            strict_loader=load_theme_config,
            candidate_validator=validate_theme_candidate,
            history_enabled=True,
            documentation_provider=documentation_provider,
            parent=parent,
        )
