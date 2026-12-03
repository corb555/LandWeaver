"""GeoFramework configuration editor for Photo Finish settings.

The panel uses the standard YAML editor, history, validation, and recovery
behaviors. Photographic display adjustments are implemented by the raster viewer.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QWidget

from geo_framework.yaml_util.yaml_reader import ConfigLoader
from geo_framework.yaml_util.yaml_settings_panel_base import YamlSettingsPanelBase


PHOTO_FINISH_FILENAME = "photo_finish.yml"
DEFAULT_PHOTO_FINISH_YAML = (
    "photo_finish:\n"
    "  enabled: true\n"
    "  shadows: 0\n"
    "  highlights: 0\n"
    "  gamma: 1.0\n"
    "  contrast: 0\n"
    "  saturation: 0\n"
    "  sharpen: 0\n"
)


def _adjustment(minimum: float, maximum: float, step: float) -> dict:
    """Build one optional numeric field with opt-in slider metadata.

    Args:
        minimum: Minimum accepted parameter value.
        maximum: Maximum accepted parameter value.
        step: Preferred slider increment.

    Returns:
        Cerberus rules for a numeric adjustment.
    """
    return {
        "type": "number", "required": False, "min": minimum, "max": maximum,
        "meta": {"widget": "slider", "step": step},
    }


PHOTO_FINISH_SCHEMA = {
    "photo_finish": {
        "type": "dict", "required": True, "schema": {
            "enabled": {"type": "boolean", "required": False},
            "shadows": _adjustment(-100, 100, 1),
            "highlights": _adjustment(-100, 100, 1),
            "gamma": _adjustment(0.5, 1.5, 0.05),
            "contrast": _adjustment(-100, 100, 1),
            "saturation": _adjustment(-100, 100, 1),
            "sharpen": _adjustment(0, 100, 1),
        },
    },
}


def ensure_photo_finish_config(path: str | Path) -> Path:
    """Create a neutral Photo Finish configuration only when absent.

    Never overwrite an existing file, even when its YAML is invalid: the
    generic editor must offer its normal recovery experience.

    Args:
        path: Target configuration path in the render configuration directory.

    Returns:
        Resolved configuration path.

    Raises:
        OSError: If the file cannot be created or accessed.
    """
    config_path = Path(path).expanduser().resolve()
    with config_path.open("x", encoding="utf-8") as stream:
        stream.write(DEFAULT_PHOTO_FINISH_YAML)
    return config_path


def read_photo_finish_config(path: str | Path) -> dict:
    """Read saved Photo Finish settings using the editor's schema and reader.

    Args:
        path: Configuration file to validate.

    Returns:
        Validated configuration mapping.
    """
    config_path = Path(path)
    return ConfigLoader(schema=PHOTO_FINISH_SCHEMA).validate_text(
        config_path.read_text(encoding="utf-8"), config_path=config_path,
        normalize=False,
    )


class PhotoFinishSettingsPanel(YamlSettingsPanelBase):
    """Edit photo_finish.yml through the standard GeoFramework YAML editor."""

    def __init__(
        self,
        config_path: str | Path,
        config_error: Exception | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Initialize the schema-driven editor.

        Args:
            config_path: Existing Photo Finish YAML file.
            config_error: Optional pre-discovered configuration problem.
            parent: Parent QWidget.
        """
        super().__init__(
            config_path,
            config_error,
            validator=ConfigLoader(schema=PHOTO_FINISH_SCHEMA),
            domain="Photo Finish",
            history_enabled=True,
            parent=parent,
        )
