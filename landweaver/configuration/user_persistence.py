from __future__ import annotations

import os
from pathlib import Path
import tempfile
from typing import Any

from platformdirs import PlatformDirs
from geo_framework.yaml_util import yaml_codec
from geo_framework.yaml_util.yaml_reader import ConfigLoader, ConfigSyntaxError


USER_STATE_FILENAME = "user_state.yml"
MARKERS_SECTION = "markers"


class UserPersistenceError(RuntimeError):
    """Raised when LandWeaver user state cannot be loaded or saved."""


class UserPersistence:
    """Persist LandWeaver user state in one platform-appropriate YAML file."""

    def __init__(self, app_name, storage_path: Path | None = None, ) -> None:
        if storage_path is None:
            storage_path = (
                    PlatformDirs(app_name, appauthor=False).user_state_path / USER_STATE_FILENAME)

        self._storage_path = Path(storage_path)

    @property
    def storage_path(self) -> Path:
        """Return the resolved user-state YAML path."""
        return self._storage_path

    def get_markers(self, region: str) -> dict[str, tuple[float, float]]:
        """Return markers for a Region as ``name -> (row, col)``."""
        region_name = self._require_name(region, "Region")
        document = self._load_document()
        markers = self._get_markers_section(document)

        region_markers = markers.get(region_name, {})
        if region_markers is None:
            return {}
        if not isinstance(region_markers, dict):
            raise UserPersistenceError(
                f"Invalid markers for Region '{region_name}': expected a mapping.")

        result: dict[str, tuple[float, float]] = {}
        for marker_name, value in region_markers.items():
            if not isinstance(marker_name, str) or not marker_name.strip():
                raise UserPersistenceError(f"Invalid marker name in Region '{region_name}'.")

            result[marker_name] = self._parse_position(value, region_name, marker_name, )

        return result

    def set_marker(
            self, region: str, marker_name: str, row: float, col: float, ) -> None:
        """Create or replace a marker for a Region."""
        region_name = self._require_name(region, "Region")
        name = self._require_name(marker_name, "Marker name")
        row_value, col_value = self._validate_position(row, col)

        document = self._load_document()

        markers = document.get(MARKERS_SECTION)
        if markers is None:
            markers = {}
            document[MARKERS_SECTION] = markers
        elif not isinstance(markers, dict):
            raise UserPersistenceError(
                "Invalid LandWeaver user state: 'markers' must be a mapping.")

        region_markers = markers.get(region_name)
        if region_markers is None:
            region_markers = {}
            markers[region_name] = region_markers
        elif not isinstance(region_markers, dict):
            raise UserPersistenceError(
                f"Invalid markers for Region '{region_name}': expected a mapping.")

        region_markers[name] = [row_value, col_value]
        self._save_document(document)

    def delete_marker(self, region: str, marker_name: str) -> bool:
        """Delete a marker, returning whether it existed."""
        region_name = self._require_name(region, "Region")
        name = self._require_name(marker_name, "Marker name")

        document = self._load_document()
        markers = self._get_markers_section(document)

        region_markers = markers.get(region_name)
        if region_markers is None:
            return False
        if not isinstance(region_markers, dict):
            raise UserPersistenceError(
                f"Invalid markers for Region '{region_name}': expected a mapping.")

        if name not in region_markers:
            return False

        del region_markers[name]

        if not region_markers:
            markers.pop(region_name, None)

        self._save_document(document)
        return True

    def _load_document(self) -> dict[str, Any]:
        """Load the complete user-state document.

        A missing or empty file behaves as an empty document.
        """
        if not self._storage_path.exists():
            return {}

        try:
            document = ConfigLoader().parse_value(
                self._storage_path.read_text(encoding="utf-8"),
                config_path=self._storage_path,
            )
        except (OSError, UnicodeError, ConfigSyntaxError) as exc:
            raise UserPersistenceError(
                f"Could not load LandWeaver user state: '{self._storage_path}'.\n{exc}") from exc

        if document is None:
            return {}
        if not isinstance(document, dict):
            raise UserPersistenceError(f"Invalid LandWeaver user state: '{self._storage_path}' "
                                       "must contain a top-level YAML mapping.")

        return document

    def _save_document(self, document: dict[str, Any]) -> None:
        """Atomically write the complete user-state document."""
        parent = self._storage_path.parent

        try:
            parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise UserPersistenceError(
                f"Could not create LandWeaver user-state directory: '{parent}'.") from exc

        temp_path: Path | None = None

        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=parent,
                    prefix=f".{self._storage_path.name}.", suffix=".tmp", delete=False, ) as stream:
                temp_path = Path(stream.name)

                stream.write(yaml_codec.safe_dump(document, sort_keys=False, default_flow_style=False))
                stream.flush()
                os.fsync(stream.fileno())

            os.replace(temp_path, self._storage_path)

        except (OSError, UnicodeError, yaml_codec.YAMLError) as exc:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

            raise UserPersistenceError(
                f"Could not save LandWeaver user state: '{self._storage_path}'.\n{exc}") from exc

    @staticmethod
    def _get_markers_section(document: dict[str, Any]) -> dict[str, Any]:
        """Return the markers section, treating a missing section as empty."""
        markers = document.get(MARKERS_SECTION)

        if markers is None:
            return {}

        if not isinstance(markers, dict):
            raise UserPersistenceError(
                "Invalid LandWeaver user state: 'markers' must be a mapping.")

        return markers

    @staticmethod
    def _require_name(value: str, label: str) -> str:
        name = str(value).strip()
        if not name:
            raise ValueError(f"{label} must not be empty.")
        return name

    @classmethod
    def _parse_position(
            cls, value: Any, region: str, marker_name: str, ) -> tuple[float, float]:
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise UserPersistenceError(f"Invalid marker '{marker_name}' in Region '{region}': "
                                       "expected [row, col].")

        try:
            return cls._validate_position(value[0], value[1])
        except (TypeError, ValueError) as exc:
            raise UserPersistenceError(f"Invalid marker '{marker_name}' in Region '{region}': "
                                       "row and col must be between 0.0 and 1.0.") from exc

    @staticmethod
    def _validate_position(row: float, col: float) -> tuple[float, float]:
        row_value = float(row)
        col_value = float(col)

        if not 0.0 <= row_value <= 1.0:
            raise ValueError("Marker row must be between 0.0 and 1.0.")
        if not 0.0 <= col_value <= 1.0:
            raise ValueError("Marker col must be between 0.0 and 1.0.")

        return row_value, col_value
