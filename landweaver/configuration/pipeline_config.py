"""LiteBuild configuration presentation metadata for the shared YAML editor.

Parsing, validation, editing, and persistence belong to GeoFramework's
``YamlSettingsPanelBase`` and its configured LiteBuild validator.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class PipelineConfig:
    """Describe LiteBuild section navigation without owning configuration state."""

    SECTION_METADATA = {
        "PROJECT": {"navigation": "none", "editor": "form"},
        "GENERAL": {"navigation": "none", "editor": "form"},
        "PARAMETERS": {
            "navigation": "items", "editor": "form", "item_label": "Parameter",
        },
        "WORKFLOW": {
            "navigation": "items", "editor": "custom", "item_label": "Workflow Step",
        },
        "PROFILE_GROUPS": {
            "navigation": "items", "editor": "form", "item_label": "Profile Group",
        },
        "PROFILES": {
            "navigation": "items", "editor": "form", "item_label": "Profile",
        },
    }

    @classmethod
    def section_metadata(cls, section_name: str) -> dict[str, str]:
        """Return GeoFramework's display rules for a LiteBuild section.

        Args:
            section_name: Top-level LiteBuild section key.

        Returns:
            Section editor and navigation metadata.
        """
        return cls.SECTION_METADATA.get(
            section_name, {"navigation": "none", "editor": "yaml", "item_label": ""},
        )

    @classmethod
    def section_item_names(
        cls, section_name: str, section_data: dict[str, Any] | list[Any],
    ) -> list[str]:
        """Return ordered, direct-child names for GeoFramework item navigation.

        Args:
            section_name: Name of the selected section.
            section_data: Current parsed section (including unsaved changes).

        Returns:
            Names of the section's navigable children.

        Raises:
            TypeError: If the section is not a mapping or supported named list.
            ValueError: If an item in a named list has an invalid name.
        """
        if isinstance(section_data, dict):
            return [str(name) for name in section_data]

        if not isinstance(section_data, list):
            raise TypeError(
                f"Configuration section '{section_name}' must be a dictionary "
                "or list to expose named items."
            )

        item_name_field = cls.section_metadata(section_name).get("item_name_field")
        if not item_name_field:
            raise TypeError(
                f"Configuration section '{section_name}' is a list but "
                "does not define an 'item_name_field'."
            )

        names: list[str] = []
        for index, item in enumerate(section_data):
            if not isinstance(item, dict):
                raise ValueError(
                    f"Item {index} in configuration section '{section_name}' "
                    "must be a dictionary."
                )
            if item_name_field not in item:
                raise ValueError(
                    f"Item {index} in configuration section '{section_name}' "
                    f"does not define '{item_name_field}'."
                )
            name = item[item_name_field]
            if not isinstance(name, str) or not name.strip():
                raise ValueError(
                    f"Item {index} in configuration section '{section_name}' "
                    f"must define a non-empty text value for '{item_name_field}'."
                )
            names.append(name)
        return names

    @staticmethod
    def get_command(config: Mapping[str, Any], step_name: str) -> str | None:
        """Return the command configured for a LiteBuild workflow step.

        Args:
            config: Current LiteBuild configuration document.
            step_name: User-defined workflow step name.

        Returns:
            Command text, or ``None`` if the step has no valid command.
        """
        workflow = config.get("WORKFLOW")
        if not isinstance(workflow, Mapping):
            return None
        step = workflow.get(step_name)
        if not isinstance(step, Mapping):
            return None
        rule = step.get("RULE")
        if not isinstance(rule, Mapping):
            return None
        command = rule.get("COMMAND")
        return command if isinstance(command, str) and command.strip() else None

    @classmethod
    def help_metadata(
        cls,
        config: Mapping[str, Any],
        section: str,
        item_name: str | None,
        *,
        field_path: tuple[str | int, ...] | None = None,
    ) -> dict[str, Any]:
        """Provide LiteBuild-specific metadata for documentation resolution.

        Args:
            config: Current configuration document, including unsaved edits.
            section: Selected top-level section.
            item_name: Selected item name, if any.
            field_path: Absolute path to a field, when resolving a tooltip.
                Profile overrides identify their command by the explicit step
                key under PARAMETERS.

        Returns:
            Runtime command metadata, including an option-field marker for
            parameter tooltips, or an empty mapping for other fields.
        """
        if not item_name:
            return {}
        if field_path is not None:
            if field_path[:2] != (section, item_name):
                return {}
            if section == "PROFILES":
                if (len(field_path) < 5 or field_path[2] != "PARAMETERS"
                        or not isinstance(field_path[3], str)):
                    return {}
                step_name = field_path[3]
            elif section == "WORKFLOW":
                if len(field_path) < 4 or field_path[2] != "PARAMETERS":
                    return {}
                step_name = item_name
            elif section == "PARAMETERS" and len(field_path) >= 3:
                step_name = item_name
            else:
                return {}
        elif section in {"WORKFLOW", "PARAMETERS"}:
            step_name = item_name
        else:
            return {}
        command = cls.get_command(config, step_name)
        if not command:
            return {}
        metadata: dict[str, Any] = {"command": command}
        if field_path is not None:
            metadata["parameter_field"] = True
        return metadata
