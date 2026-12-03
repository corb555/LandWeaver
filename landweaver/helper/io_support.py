"""File I/O support for LandWeaver render settings.

This module contains reusable helpers for Phase 2.2:

* Safe YAML writing.
* Archive rotation.
* Snippet loading and expansion.
* Safe config/item name validation.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any

from geo_framework.yaml_util import yaml_codec
from geo_framework.yaml_util.yaml_reader import ConfigLoader, ConfigSyntaxError

SAFE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
SNIPPET_NAME_MARKER = "__NAME__"
DEFAULT_ARCHIVES_PER_DAY = 10
YAML_SUFFIXES = {".yml", ".yaml"}


class SettingsIoError(RuntimeError):
    """Raised when render settings file I/O fails."""


class SnippetError(RuntimeError):
    """Raised when snippet lookup, expansion, or parsing fails."""


def validate_safe_name(name: str, *, label: str = "name") -> None:
    """Validate a safe LandWeaver item/config name.

    Names are intentionally strict because they may become YAML keys, file stems,
    or render-config identifiers.

    Args:
        name: Candidate name to validate.
        label: Human-readable name used in error messages.

    Raises:
        ValueError: If the name is empty or violates naming rules.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{label} is required.")

    if name.startswith("_"):
        raise ValueError(f"{label} must not start with '_' because that prefix is reserved "
                         "for system-generated items.")

    if not SAFE_NAME_PATTERN.fullmatch(name):
        raise ValueError(f"{label} must start with a lowercase letter and contain only "
                         "lowercase letters, numbers, and underscores.")


def deep_copy_config(config_data: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy of a render config dictionary.

    Args:
        config_data: Source render configuration.

    Returns:
        A detached copy suitable for mutation.
    """
    return copy.deepcopy(config_data)


def _is_deleted_mapping(value: Any) -> bool:
    """Return whether a dictionary item is marked for deletion."""
    return isinstance(value, dict) and "_deletion_id" in value


def _is_hidden_system_mapping(value: Any) -> bool:
    """Return whether a dictionary item is hidden/editor-only."""
    return isinstance(value, dict) and value.get("hidden") is True


def _strip_editor_metadata(value: Any) -> Any:
    """Recursively remove editor-only metadata from persisted data.

    Deleted mappings are removed by the caller. Surviving dictionaries should not
    persist transient editor keys.

    Args:
        value: Arbitrary YAML-compatible value.

    Returns:
        Cleaned value.
    """
    if isinstance(value, list):
        cleaned_items = []
        for item in value:
            if _is_deleted_mapping(item) or _is_hidden_system_mapping(item):
                continue
            cleaned_items.append(_strip_editor_metadata(item))
        return cleaned_items

    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for key, child in value.items():
            if key in {"_deletion_id", "_original_buffer"}:
                continue

            if _is_deleted_mapping(child) or _is_hidden_system_mapping(child):
                continue

            cleaned[key] = _strip_editor_metadata(child)

        # Do not persist hidden=False. It is editor metadata, not render meaning.
        if cleaned.get("hidden") is False:
            cleaned.pop("hidden", None)

        return cleaned

    return value


def build_save_copy(master_data: dict[str, Any]) -> dict[str, Any]:
    """Build a clean copy of master data for persistence.

    This performs garbage collection on the save copy only. The caller should not
    replace master data until archive and write have succeeded.

    Args:
        master_data: Current in-memory master configuration.

    Returns:
        Cleaned configuration dictionary suitable for writing to disk.
    """
    return _strip_editor_metadata(deep_copy_config(master_data))


def write_yaml_atomic(path: Path, data: dict[str, Any]) -> None:
    """Write YAML atomically by writing a temp file and replacing the target.

    Args:
        path: Destination YAML path.
        data: YAML-compatible dictionary.

    Raises:
        SettingsIoError: If writing or replacing the file fails.
    """
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.stem}_", suffix=path.suffix,
                                         delete=False, ) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(yaml_codec.safe_dump(
                data, sort_keys=False, allow_unicode=True, default_flow_style=False))

        temp_path.replace(path)

    except (OSError, UnicodeError, yaml_codec.YAMLError) as exc:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
        raise SettingsIoError(f"Failed to write settings file '{path}': {exc}") from exc


@dataclass(frozen=True)
class ArchiveManager:
    """Manages daily FIFO archives for render configuration files.

    Attributes:
        archives_per_day: Maximum number of archive files to keep per config per
            day, including the locked first item.
    """

    archives_per_day: int = DEFAULT_ARCHIVES_PER_DAY

    def archive_current_file(self, config_path: Path) -> Path | None:
        """Archive the current config file before overwriting it.

        The first archive for the day is protected. Remaining archive slots use a
        FIFO policy.

        Args:
            config_path: Current live YAML config path.

        Returns:
            Path to the archive file that was written, or ``None`` if the config
            file does not yet exist.

        Raises:
            SettingsIoError: If archive creation or rotation fails.
        """
        config_path = config_path.expanduser().resolve()

        if not config_path.exists():
            return None

        if config_path.suffix.lower() not in YAML_SUFFIXES:
            raise SettingsIoError(f"Refusing to archive non-YAML config file: '{config_path}'")

        archive_dir = config_path.parent / "archive"
        archive_dir.mkdir(parents=True, exist_ok=True)

        today = datetime.now().strftime("%Y%m%d")
        stem = config_path.stem
        existing = self._archives_for_day(archive_dir, today, stem)

        self._rotate_if_needed(existing)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_path = archive_dir / f"{timestamp}_{config_path.name}"

        try:
            shutil.copy2(config_path, archive_path)
        except OSError as exc:
            raise SettingsIoError(
                f"Failed to archive '{config_path}' to '{archive_path}': {exc}") from exc

        return archive_path

    def _archives_for_day(self, archive_dir: Path, day: str, stem: str) -> list[Path]:
        """Return archive files matching this config and day."""
        matches = list(archive_dir.glob(f"{day}_*_{stem}.yml"))
        matches.extend(archive_dir.glob(f"{day}_*_{stem}.yaml"))
        return sorted(matches)

    def _rotate_if_needed(self, archives: list[Path]) -> None:
        """Delete the oldest unlocked archives if the daily cap is reached."""
        if self.archives_per_day < 1:
            raise SettingsIoError("archives_per_day must be at least 1.")

        if len(archives) < self.archives_per_day:
            return

        # First archive of the day is locked as the baseline.
        unlocked = archives[1:]

        while len(archives) >= self.archives_per_day and unlocked:
            delete_path = unlocked.pop(0)
            try:
                delete_path.unlink()
            except OSError as exc:
                raise SettingsIoError(f"Failed to rotate archive '{delete_path}': {exc}") from exc

            archives.remove(delete_path)


class SnippetLibrary:
    """Loads and expands YAML snippets for structural config creation."""

    def __init__(self, snippet_path: Path):
        """Initialize the snippet library.

        Args:
            snippet_path: Path to ``snippets.yml``.

        Raises:
            SnippetError: If snippets cannot be loaded or are malformed.
        """
        self._snippet_path = snippet_path.expanduser().resolve()
        self._snippets = self._load_snippets(self._snippet_path)

    def expand(self, key: str, *, name: str | None = None) -> dict[str, Any]:
        """Expand and parse a snippet.

        Args:
            key: Snippet key, such as ``system.new_config``.
            name: Optional user-provided item/config name to replace
                ``__NAME__``.

        Returns:
            Parsed YAML dictionary.

        Raises:
            SnippetError: If the key is missing or parsing fails.
        """
        raw_snippet = self._snippets.get(key)
        if raw_snippet is None:
            raise SnippetError(f"Snippet '{key}' was not found.")

        if not isinstance(raw_snippet, str):
            raise SnippetError(f"Snippet '{key}' must be a literal YAML string.")

        expanded = raw_snippet

        if name is not None:
            validate_safe_name(name, label="snippet name")
            expanded = expanded.replace(SNIPPET_NAME_MARKER, name)

        if SNIPPET_NAME_MARKER in expanded:
            raise SnippetError(f"Snippet '{key}' still contains unresolved marker "
                               f"'{SNIPPET_NAME_MARKER}'.")

        try:
            parsed = ConfigLoader().parse_value(expanded)
        except ConfigSyntaxError as exc:
            raise SnippetError(f"Snippet '{key}' is not valid YAML: {exc}") from exc

        if not isinstance(parsed, dict):
            raise SnippetError(f"Snippet '{key}' must parse to a dictionary.")

        return parsed

    @staticmethod
    def _load_snippets(path: Path) -> dict[str, str]:
        """Load the snippet dictionary from disk."""
        if not path.exists():
            raise SnippetError(f"Snippet file does not exist: '{path}'")

        try:
            data = ConfigLoader().parse_value(
                path.read_text(encoding="utf-8"), config_path=path)
            if data is None:
                data = {}
        except (OSError, UnicodeError) as exc:
            raise SnippetError(f"Failed to read snippet file '{path}': {exc}") from exc
        except ConfigSyntaxError as exc:
            raise SnippetError(f"Snippet file '{path}' is invalid YAML: {exc}") from exc

        if not isinstance(data, dict):
            raise SnippetError(f"Snippet file '{path}' must contain a dictionary.")

        for key, value in data.items():
            if not isinstance(key, str):
                raise SnippetError("Snippet keys must be strings.")
            if not isinstance(value, str):
                raise SnippetError(f"Snippet '{key}' must be a literal string.")

        return data
