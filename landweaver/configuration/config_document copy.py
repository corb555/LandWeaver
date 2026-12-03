"""Generic editable YAML configuration document.

Provides the `ConfigDocument` class, which serves as a schema-agnostic, in-memory
abstraction over editable YAML configuration files with Cerberus validation, dirty-state
tracking, atomic persistence, automatic file archiving, and path-based key manipulation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Type, Self

from cerberus import Validator
import yaml

from geo_framework.yaml_util.yaml_reader import ConfigError, ConfigLoader
from landweaver.helper.io_support import (ArchiveManager, build_save_copy, write_yaml_atomic, )

ARCHIVES_PER_DAY = 10


class ConfigDocument:
    """Editable, schema-validated YAML configuration document.

    Maintains an in-memory dictionary representation of a YAML configuration file.
    Supports dotted-path querying and mutation, nested container pruning, schema
    validation/normalization via Cerberus, and atomic persistence with versioned
    backups through `ArchiveManager`.

    Attributes:
        _data (dict[str, Any]): The underlying mutable configuration dictionary.
        _dirty (bool): Flag indicating whether in-memory modifications have occurred
            since initialization or the last save.
        _config_path (Path): Resolved absolute filesystem path to the target file.
        _schema (dict[str, Any]): Cerberus schema definition dictionary used for validation.
        _validator_class (Type[Validator] | None): Optional custom Cerberus `Validator` subclass.
        _archive_manager (ArchiveManager): Manager responsible for archiving backups on save.
    """

    def __init__(
            self, config_path: Path, data: dict[str, Any], *, schema: dict[str, Any],
            validator_class: Optional[Type[Validator]] = None, ) -> None:
        """Initialize a new `ConfigDocument` instance.

        Args:
            config_path: Filesystem path to the configuration file. Tilde (`~`) and
                relative paths are automatically expanded and resolved.
            data: Validated and normalized configuration mapping.
            schema: Cerberus validation schema dictionary.
            validator_class: Optional custom `cerberus.Validator` subclass defining
                custom validation rules or data types.
        """
        self._data = data
        self._dirty = False
        self._config_path = config_path.expanduser().resolve()
        self._schema = schema
        self._validator_class = validator_class
        self._archive_manager = ArchiveManager(archives_per_day=ARCHIVES_PER_DAY)
        self._source_text = ""
        self._load_error: Exception | None = None
        self._yaml_valid = True
        self._schema_valid = True

    @classmethod
    def _from_loaded_data(
            cls, config_path: Path, data: dict[str, Any], *, schema: dict[str, Any],
            validator_class: Optional[Type[Validator]] = None, ) -> Self:
        """Instantiate a `ConfigDocument` from pre-parsed and validated data.

        Internal factory method used by loader routines to construct instances.

        Args:
            config_path: Resolved filesystem path to the source configuration file.
            data: Parsed, validated, and normalized configuration dictionary.
            schema: Cerberus validation schema dictionary.
            validator_class: Optional custom `cerberus.Validator` subclass.

        Returns:
            A new instance of `ConfigDocument` (or subclass).
        """
        return cls(config_path=config_path, data=data, schema=schema,
                   validator_class=validator_class, )

    @classmethod
    def load(
        cls,
        file_path: Path | str,
        *,
        schema: dict[str, Any],
        validator_class: Optional[Type[Validator]] = None,
        strict: bool = True,
    ) -> Self:
        """Load a configuration with strict or editor-tolerant validation.

        Strict loading preserves the original behavior: ``ConfigLoader.read``
        validates and normalizes the document, raising on invalid configuration.
        Tolerant loading retains the exact source text and returns an editable
        document even if YAML parsing or schema validation fails.

        Args:
            file_path: YAML configuration path.
            schema: Cerberus document schema.
            validator_class: Optional custom Cerberus validator.
            strict: Raise on invalid YAML/schema when True (default). When
                False, retain parsing and validation failures in ``load_error``.

        Returns:
            A document containing normalized data on successful validation, or
            original parsed data (or an empty mapping on parsing failure) in
            tolerant mode.

        Raises:
            OSError: If the file cannot be read.
            ConfigError: If strict loading fails validation or parsing.
        """
        config_path = Path(file_path).expanduser().resolve()
        loader = (
            ConfigLoader(schema=schema)
            if validator_class is None
            else ConfigLoader(schema=schema, validator_class=validator_class)
        )

        if strict:
            parsed = loader.read(config_path, normalize=True)
            return cls._from_loaded_data(
                config_path, parsed, schema=schema, validator_class=validator_class
            )

        source_text = config_path.read_text(encoding="utf-8")
        try:
            parsed = yaml.safe_load(source_text)
        except yaml.YAMLError as exc:
            return cls._tolerant_document(
                config_path, {}, schema, validator_class,
                source_text, exc, yaml_valid=False,
            )

        if parsed is None:
            parsed = {}
        if not isinstance(parsed, dict):
            return cls._tolerant_document(
                config_path, {}, schema, validator_class,
                source_text,
                ValueError("Configuration YAML must contain a top-level mapping."),
                yaml_valid=True,
            )

        try:
            validated = loader.validate(parsed, config_path=config_path, normalize=True)
        except ConfigError as exc:
            return cls._tolerant_document(
                config_path, parsed, schema, validator_class,
                source_text, exc, yaml_valid=True,
            )

        document = cls._from_loaded_data(
            config_path,
            validated if isinstance(validated, dict) else parsed,
            schema=schema,
            validator_class=validator_class,
        )
        document._source_text = source_text
        return document

    @classmethod
    def _tolerant_document(
        cls,
        config_path: Path,
        data: dict[str, Any],
        schema: dict[str, Any],
        validator_class: Optional[Type[Validator]],
        source_text: str,
        error: Exception,
        *,
        yaml_valid: bool,
    ) -> Self:
        """Construct an editable document carrying a load failure."""
        document = cls._from_loaded_data(
            config_path, data, schema=schema, validator_class=validator_class
        )
        document._source_text = source_text
        document._load_error = error
        document._yaml_valid = yaml_valid
        document._schema_valid = False
        return document

    @property
    def source_text(self) -> str:
        """Return source text retained by tolerant loading."""
        return self._source_text

    @property
    def load_error(self) -> Exception | None:
        """Return the parsing or schema error retained during tolerant loading."""
        return self._load_error

    @property
    def yaml_valid(self) -> bool:
        """Whether YAML parsing succeeded when loading the document."""
        return self._yaml_valid

    @property
    def schema_valid(self) -> bool:
        """Whether the loaded document passed schema validation."""
        return self._schema_valid

    @property
    def load_ok(self) -> bool:
        """Whether the document was loaded without parsing or schema errors."""
        return self._load_error is None

    def _get_item_container(
            self, section: str, item_key: str | int, *, create: bool = False, ) -> dict[str, Any]:
        """Retrieve the mutable dictionary container for an item in a section.

        Resolves either:
        - A dictionary entry when `self._data[section]` is a `dict` (keyed by `str(item_key)`).
        - A list entry when `self._data[section]` is a `list` (indexed by `int(item_key)`).

        Args:
            section: Top-level configuration section key.
            item_key: Item identifier. Dictionary key name (string) or zero-based list
                index (integer or integer-coercible string).
            create: If True and `section` is a dictionary, creates an empty dictionary
                entry at `item_key` if it does not already exist. Has no effect on lists.

        Returns:
            dict[str, Any]: The nested dictionary container representing the item.

        Raises:
            KeyError: If `section` is missing from the document, or if `item_key` is not
                present in a dictionary section and `create=False`.
            ValueError: If `section` is a list but `item_key` cannot be parsed as an integer.
            IndexError: If `section` is a list and `int(item_key)` is out of bounds.
            TypeError: If `section` is neither a `dict` nor a `list`, or if the resolved
                item within the section is not a `dict`.
        """
        if section not in self._data:
            raise KeyError(f"Configuration section '{section}' does not exist.")

        section_data = self._data[section]

        if isinstance(section_data, list):
            try:
                index = int(item_key)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Item key {item_key!r} is not a valid index for "
                                 f"the '{section}' list.") from exc

            if index < 0 or index >= len(section_data):
                raise IndexError(f"Index {index} is outside the '{section}' list.")

            item = section_data[index]

            if not isinstance(item, dict):
                raise TypeError(f"Item {index} in the '{section}' list must be "
                                "a dictionary.")

            return item

        if isinstance(section_data, dict):
            dictionary_key = str(item_key)

            if dictionary_key not in section_data:
                if not create:
                    raise KeyError(f"Item '{dictionary_key}' does not exist in "
                                   f"the '{section}' section.")

                section_data[dictionary_key] = {}

            item = section_data[dictionary_key]

            if not isinstance(item, dict):
                raise TypeError(f"Item '{dictionary_key}' in the '{section}' section "
                                "must be a dictionary.")

            return item

        raise TypeError(f"Configuration section '{section}' must be a dictionary "
                        "or list.")

    def get_value(
            self, section: str, item_key: str | int, path: str, default: Any = None, ) -> Any:
        """Retrieve a nested setting using a dotted path notation.

        Traverses nested dictionaries starting from `self._data[section][item_key]`.
        If any intermediate key or the target key does not exist, returns `default`.

        Args:
            section: Top-level configuration section key.
            item_key: Dictionary key or zero-based list index locating the parent item.
            path: Dot-delimited key path to the target setting (e.g., `'camera.resolution.width'`).
            default: Fallback value returned if the section, item, or path cannot be resolved.

        Returns:
            Any: The value at the specified path, or `default` if not found.

        Raises:
            ValueError: If `path` is empty or contains empty segments (e.g., `'a..b'`).
            TypeError: If `section` or intermediate path containers are not dictionary structures.

        Example:
            >>> doc.get_value("renders", "primary_view", "camera.fov", default=60)
            75
        """
        try:
            current: Any = self._get_item_container(section, item_key, )
        except (KeyError, IndexError):
            return default

        for part in self._split_path(path):
            if not isinstance(current, dict) or part not in current:
                return default

            current = current[part]

        return current

    def set_value(
            self, section: str, item_key: str | int, path: str, value: Any, ) -> bool:
        """Set, update, or remove a value within an item using a dotted path.

        Behavior:
        - **Set/Update:** If `value` is non-empty and differs from the current value, creates
          any missing intermediate dictionaries, sets the value, marks the document dirty,
          and returns `True`.
        - **No-Op:** If the target already contains `value`, returns `False` without marking dirty.
        - **Remove:** If `value` is `None` or `""` (empty string), the target key is deleted if
          present, any newly empty ancestor dictionaries created along the path are pruned,
          the document is marked dirty, and returns `True`. If the key wasn't present,
          returns `False`.

        Args:
            section: Top-level configuration section key.
            item_key: Dictionary key or zero-based list index locating the item.
                If `section` is a dictionary and `item_key` does not exist, it is created.
            path: Dot-delimited key path (e.g., `'camera.resolution.width'`).
            value: Value to assign. Setting to `None` or `""` removes the key.

        Returns:
            bool: `True` if the configuration was modified (or a key was removed), `False`
                if no change occurred.

        Raises:
            KeyError: If `section` does not exist in `self._data`.
            TypeError: If an existing intermediate path component is not a dictionary, or if
                the section is an unsupported container type.
            ValueError: If `path` is empty or malformed.
        """
        section_data = self._data.get(section)

        if section_data is None:
            raise KeyError(f"Configuration section '{section}' does not exist.")

        create_item = isinstance(section_data, dict)
        container = self._get_item_container(section, item_key, create=create_item, )

        path_parts = self._split_path(path)
        parent = container

        for part in path_parts[:-1]:
            existing = parent.get(part)

            if existing is None:
                parent[part] = {}
                existing = parent[part]
            elif not isinstance(existing, dict):
                raise TypeError(f"Cannot set '{path}' because intermediate setting "
                                f"'{part}' is not a dictionary.")

            parent = existing

        target_key = path_parts[-1]
        remove_value = value is None or value == ""

        if remove_value:
            if target_key not in parent:
                return False

            del parent[target_key]
            self._prune_empty_ancestors(container, path_parts[:-1], )
            self.mark_dirty()
            return True

        if target_key in parent and parent[target_key] == value:
            return False

        parent[target_key] = value
        self.mark_dirty()
        return True

    def get_section(
            self, section_name: str, default: Any = None, ) -> Any:
        """Return the contents of a top-level configuration section.

        Args:
            section_name: Name of the top-level section key.
            default: Value returned if `section_name` is not present in the document.

        Returns:
            Any: Section data (typically `dict` or `list`), or `default` if absent.
        """
        return self._data.get(section_name, default)

    def validate(self, *, normalize: bool = False) -> dict[str, Any]:
        """Validate the in-memory configuration against the Cerberus schema.

        Args:
            normalize: If True, applies Cerberus schema normalization rules (e.g., default
                values, type coercions) and returns the normalized dictionary. If False,
                validates in-place without applying default additions to the output.

        Returns:
            dict[str, Any]: The validated (and optionally normalized) configuration dictionary.

        Raises:
            ConfigError: If validation fails against the schema.
        """
        if self._validator_class is None:
            loader = ConfigLoader(schema=self._schema)
        else:
            loader = ConfigLoader(schema=self._schema, validator_class=self._validator_class, )

        validated = loader.validate(self._data, config_path=self._config_path,
                                    normalize=normalize, )

        return validated if isinstance(validated, dict) else self._data

    @property
    def data(self) -> dict[str, Any]:
        """Return the root in-memory configuration dictionary.

        Warning:
            Directly mutating this dictionary bypasses dirty-state tracking.
            Callers performing programmatic edits should prefer `set_value()`
            or explicitly invoke `mark_dirty()`.

        Returns:
            dict[str, Any]: Mutable underlying configuration data.
        """
        return self._data

    @property
    def config_path(self) -> Path:
        """Return the resolved absolute filesystem path for this configuration file.

        Returns:
            Path: Absolute file path.
        """
        return self._config_path

    @property
    def config_dir(self) -> Path:
        """Return the directory containing the configuration file.

        Returns:
            Path: Absolute directory path.
        """
        return self._config_path.parent

    @property
    def dirty(self) -> bool:
        """Return whether the document has unsaved in-memory changes.

        Returns:
            bool: True if modified since last load/save, False otherwise.
        """
        return self._dirty

    @property
    def schema(self) -> dict[str, Any]:
        """Return the Cerberus validation schema associated with this document.

        Returns:
            dict[str, Any]: Schema definition dictionary.
        """
        return self._schema

    @classmethod
    def section_metadata(cls, section_name: str) -> dict[str, Any]:
        """Return UI editor metadata for a top-level configuration section.

        Defines how a section is presented in configuration editors. By default,
        indicates whole-section editing (`mode='section'`). Subclasses override
        this to specify item-level navigation (e.g., `mode='items'`, `item_name_field='name'`).

        Args:
            section_name: Top-level section name to inspect.

        Returns:
            dict[str, Any]: Metadata mapping containing at least:
                - `'mode'` (str): Editing mode (e.g., `'section'`, `'items'`).
                - `'item_label'` (str): Display label for individual items.
                - Optional `'item_name_field'` (str): Key used to name items in list sections.
        """
        return getattr(cls, "SECTION_METADATA", {}).get(
            section_name,
            {
                "navigation": "none",
                "editor": "yaml",
                "item_label": "",
            },
        )

    @classmethod
    def section_item_names(
            cls, section_name: str, section_data: dict[str, Any] | list[Any], ) -> list[str]:
        """Extract display names of items within a section.

        - For mapping sections (`dict`), returns the list of dictionary keys as strings.
        - For sequence sections (`list`), queries `section_metadata(section_name)` for an
          `item_name_field` property and extracts that string field from each dictionary item.

        Args:
            section_name: Name of the section being inspected.
            section_data: Current section contents (dict or list), typically from live in-memory
            data.

        Returns:
            list[str]: Ordered list of item names.

        Raises:
            TypeError: If `section_data` is neither a dict nor a list, if a list section
                does not define `item_name_field` in its metadata, or if an item in a list
                section is not a dictionary.
            KeyError: If a list item dictionary is missing the `item_name_field`.
            ValueError: If a list item's `item_name_field` is empty or not a string.
        """
        metadata = cls.section_metadata(section_name)
        item_name_field = metadata.get("item_name_field")

        if isinstance(section_data, dict):
            return [str(name) for name in section_data.keys()]

        if isinstance(section_data, list):
            if not item_name_field:
                raise TypeError(f"Configuration section '{section_name}' is a list but "
                                "does not define an 'item_name_field'.")

            item_names: list[str] = []

            for index, item in enumerate(section_data):
                if not isinstance(item, dict):
                    raise TypeError(f"Item {index} in configuration section "
                                    f"'{section_name}' must be a dictionary.")

                if item_name_field not in item:
                    raise KeyError(f"Item {index} in configuration section "
                                   f"'{section_name}' does not define "
                                   f"'{item_name_field}'.")

                item_name = item[item_name_field]

                if not isinstance(item_name, str) or not item_name.strip():
                    raise ValueError(f"Item {index} in configuration section "
                                     f"'{section_name}' must define a non-empty text "
                                     f"value for '{item_name_field}'.")

                item_names.append(item_name)

            return item_names

        raise TypeError(f"Configuration section '{section_name}' must be a dictionary "
                        "or list to expose named items.")

    def mark_dirty(self, dirty: bool = True) -> None:
        """Update the document dirty state.

        Args:
            dirty: True to mark the document as modified/unsaved, False to mark as clean.
        """
        self._dirty = dirty

    def save(
            self, config_path: Path | str | None = None, ) -> None:
        """Persist the configuration atomically and create a rolling backup.

        Execution steps:
        1. Resolves target save path (defaults to `self.config_path`).
        2. Cleans/normalizes data copy using `build_save_copy()`.
        3. Archives the existing file at the target path if present via `ArchiveManager`.
        4. Writes YAML atomically to disk using `write_yaml_atomic()`.
        5. Updates `self._data` to the cleaned save copy.
        6. Updates `self._config_path` and clears the dirty flag (`dirty=False`).

        Args:
            config_path: Optional alternative file path to save to. If omitted,
                overwrites the current `self._config_path`.

        Raises:
            IOError: If writing or archiving fails.
            yaml.YAMLError: If serialization fails.
        """
        if self._load_error is not None:
            raise RuntimeError(
                "Cannot save a configuration with unresolved load errors using "
                "the structured save path. Validate repaired source and create "
                "a valid document before saving."
            )

        target_path = Path(
            config_path if config_path is not None else self._config_path).expanduser().resolve()

        save_copy = build_save_copy(self._data)

        if target_path.is_file():
            self._archive_manager.archive_current_file(target_path)

        write_yaml_atomic(target_path, save_copy, )

        self._data = save_copy
        self._set_config_path(target_path)
        self.mark_dirty(False)

    def _set_config_path(self, config_path: Path) -> None:
        """Update the document's active target configuration file path.

        Args:
            config_path: New filesystem path. Automatically expanded and resolved.
        """
        self._config_path = config_path.expanduser().resolve()

    @staticmethod
    def _split_path(path: str) -> list[str]:
        """Validate and split a dot-delimited configuration path into components.

        Args:
            path: Non-empty dot-separated path string (e.g., `'parent.child.key'`).

        Returns:
            list[str]: Sequence of individual key path segments.

        Raises:
            ValueError: If `path` is not a string, is empty/whitespace, or contains
                empty segments (such as leading/trailing dots or consecutive dots `'a..b'`).
        """
        if not isinstance(path, str) or not path.strip():
            raise ValueError("Configuration value path cannot be empty.")

        parts = path.split(".")

        if any(not part for part in parts):
            raise ValueError(f"Configuration value path is invalid: {path!r}")

        return parts

    @staticmethod
    def _prune_empty_ancestors(
            root: dict[str, Any], path: list[str], ) -> None:
        """Delete trailing empty dictionary structures along a traversal path.

        Iterates backwards through the hierarchy defined by `path` starting from
        `root`, deleting intermediate dictionary nodes that have become empty after
        a value removal. Traversal stops at the first non-empty parent dictionary.

        Args:
            root: The root container dictionary holding the path hierarchy.
            path: List of sequential dictionary keys leading to the modified location.
        """
        if not path:
            return

        parents: list[tuple[dict[str, Any], str]] = []
        current = root

        for part in path:
            child = current.get(part)

            if not isinstance(child, dict):
                return

            parents.append((current, part))
            current = child

        for parent, key in reversed(parents):
            child = parent.get(key)

            if isinstance(child, dict) and not child:
                del parent[key]
            else:
                break
