## `landweaver`

**Modules:**

Name | Description
---- | -----------
[`application`](#landweaver.application) | 
[`configuration`](#landweaver.configuration) | 
[`external_command_help`](#landweaver.external_command_help) | High-level help content for external tools. These functions are never actually called.
[`helper`](#landweaver.helper) | 
[`lw_client`](#landweaver.lw_client) | 
[`palette`](#landweaver.palette) | 
[`workspace`](#landweaver.workspace) | 

### `landweaver.application`

**Modules:**

Name | Description
---- | -----------
[`app_main_weaver`](#landweaver.application.app_main_weaver) | LandWeaver main window: assemble workspaces and coordinate application state.
[`land_weaver`](#landweaver.application.land_weaver) | 
[`land_weaver_cli`](#landweaver.application.land_weaver_cli) | Command-line client for sending render jobs to the Render Server.
[`preview_bookmarks`](#landweaver.application.preview_bookmarks) | Profile-scoped geographic bookmark selection for Render Preview.
[`preview_rotation`](#landweaver.application.preview_rotation) | Bounded rotation of two fixed LandWeaver preview TIFFs.

#### `landweaver.application.app_main_weaver`

LandWeaver main window: assemble workspaces and coordinate application state.

GeoMainWindow owns the shared window shell, tab host, Console, Status Line,
and save/close lifecycle. This module owns LandWeaver-specific initialization,
configuration dependencies, profile delivery, and cross-tab signals.

**Classes:**

Name | Description
---- | -----------
[`MainWindow`](#landweaver.application.app_main_weaver.MainWindow) | LandWeaver-specific workspace setup and cross-tab coordination.

##### `landweaver.application.app_main_weaver.MainWindow`

```python
MainWindow(render_config_filename: str | Path | None, pipeline_filename: str | Path | None, *, enabled_workspaces: set[str] | None = None) -> None
```

Bases: <code>[GeoMainWindow](#geo_framework.geo_main_window.GeoMainWindow)</code>

LandWeaver-specific workspace setup and cross-tab coordination.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`render_config_valid`](#landweaver.application.app_main_weaver.MainWindow.render_config_valid) | <code>[bool](#bool)</code> | Whether validated render configuration is available to consumers.

###### `landweaver.application.app_main_weaver.MainWindow.render_config_valid`

```python
render_config_valid: bool
```

Whether validated render configuration is available to consumers.

#### `landweaver.application.land_weaver`

**Functions:**

Name | Description
---- | -----------
[`main`](#landweaver.application.land_weaver.main) | Create the application shell, resolve required paths, and start the Qt event loop.

##### `landweaver.application.land_weaver.main`

```python
main() -> int
```

Create the application shell, resolve required paths, and start the Qt event loop.

#### `landweaver.application.land_weaver_cli`

Command-line client for sending render jobs to the Render Server.

**Classes:**

Name | Description
---- | -----------
[`CliRunner`](#landweaver.application.land_weaver_cli.CliRunner) | 

**Functions:**

Name | Description
---- | -----------
[`build_parser`](#landweaver.application.land_weaver_cli.build_parser) | Build the command-line argument parser.
[`build_request_params`](#landweaver.application.land_weaver_cli.build_request_params) | Build  daemon request parameters from CLI arguments.
[`main`](#landweaver.application.land_weaver_cli.main) | Run the render CLI.

##### `landweaver.application.land_weaver_cli.CliRunner`

```python
CliRunner(client: RenderClient, app: QCoreApplication, progress) -> None
```

Bases: <code>[QObject](#PySide6.QtCore.QObject)</code>

**Functions:**

Name | Description
---- | -----------
[`on_status_event`](#landweaver.application.land_weaver_cli.CliRunner.on_status_event) | Translate semantic RenderClient events into concise CLI status output.

###### `landweaver.application.land_weaver_cli.CliRunner.on_status_event`

```python
on_status_event(event: RenderClientEvent) -> None
```

Translate semantic RenderClient events into concise CLI status output.

##### `landweaver.application.land_weaver_cli.build_parser`

```python
build_parser() -> argparse.ArgumentParser
```

Build the command-line argument parser.

**Returns:**

Type | Description
---- | -----------
<code>[ArgumentParser](#argparse.ArgumentParser)</code> | Configured argument parser.

##### `landweaver.application.land_weaver_cli.build_request_params`

```python
build_request_params(args: argparse.Namespace) -> RenderRequest
```

Build  daemon request parameters from CLI arguments.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`args` | <code>[Namespace](#argparse.Namespace)</code> | Parsed and validated arguments. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[RenderRequest](#landweaverserver.contract.protocol.RenderRequest)</code> | Render request parameter dictionary.

##### `landweaver.application.land_weaver_cli.main`

```python
main(argv: Optional[list[str]] = None) -> int
```

Run the render CLI.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`argv` | <code>[Optional](#typing.Optional)[[list](#list)[[str](#str)]]</code> | Optional argv override. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[int](#int)</code> | Process exit code.

#### `landweaver.application.preview_bookmarks`

Profile-scoped geographic bookmark selection for Render Preview.

**Classes:**

Name | Description
---- | -----------
[`PreviewBookmarks`](#landweaver.application.preview_bookmarks.PreviewBookmarks) | Manage a focus selector backed by geographic bookmarks.

##### `landweaver.application.preview_bookmarks.PreviewBookmarks`

```python
PreviewBookmarks(selector: QComboBox, profile: Callable[[], str], parent: QWidget, *, manager: BookmarkManager, fit_contents: Callable[[QComboBox], None] | None = None) -> None
```

Manage a focus selector backed by geographic bookmarks.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`selector` | <code>[QComboBox](#PySide6.QtWidgets.QComboBox)</code> | Focus combo box. | *required*
`profile` | <code>[Callable](#collections.abc.Callable)[[], [str](#str)]</code> | Callback returning the active production profile. | *required*
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget)</code> | Parent for management and diagnostic dialogs. | *required*
`manager` | <code>[BookmarkManager](#geo_framework.bookmark_manager.BookmarkManager)</code> | Project-local geographic bookmark repository. | *required*
`fit_contents` | <code>[Callable](#collections.abc.Callable)[[[QComboBox](#PySide6.QtWidgets.QComboBox)], None] \| None</code> | Optional callback to update selector width. | <code>None</code>

**Functions:**

Name | Description
---- | -----------
[`add_at`](#landweaver.application.preview_bookmarks.PreviewBookmarks.add_at) | Prompt to save or replace a geographic bookmark for the active profile.
[`manage`](#landweaver.application.preview_bookmarks.PreviewBookmarks.manage) | Open management and refresh Focus after edits or explicit selection.
[`reload`](#landweaver.application.preview_bookmarks.PreviewBookmarks.reload) | Reload committed bookmarks, retaining the same-profile selection.
[`selected_bookmark`](#landweaver.application.preview_bookmarks.PreviewBookmarks.selected_bookmark) | Read the current selection afresh, including committed QGIS edits.
[`selected_center`](#landweaver.application.preview_bookmarks.PreviewBookmarks.selected_center) | Return the server's fractional row and column for the selected focus.

###### `landweaver.application.preview_bookmarks.PreviewBookmarks.add_at`

```python
add_at(latitude: float, longitude: float) -> None
```

Prompt to save or replace a geographic bookmark for the active profile.

###### `landweaver.application.preview_bookmarks.PreviewBookmarks.manage`

```python
manage() -> None
```

Open management and refresh Focus after edits or explicit selection.

###### `landweaver.application.preview_bookmarks.PreviewBookmarks.reload`

```python
reload(preferred_name: str | None = None) -> None
```

Reload committed bookmarks, retaining the same-profile selection.

###### `landweaver.application.preview_bookmarks.PreviewBookmarks.selected_bookmark`

```python
selected_bookmark() -> Bookmark | None
```

Read the current selection afresh, including committed QGIS edits.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If a selected bookmark was removed externally.

###### `landweaver.application.preview_bookmarks.PreviewBookmarks.selected_center`

```python
selected_center(reference: Callable[[], Path]) -> tuple[float, float]
```

Return the server's fractional row and column for the selected focus.

The default center does not require opening a raster or manifest.

#### `landweaver.application.preview_rotation`

Bounded rotation of two fixed LandWeaver preview TIFFs.

Paths are built from the configured output directory and fixed region filename.

**Classes:**

Name | Description
---- | -----------
[`PreviewRotation`](#landweaver.application.preview_rotation.PreviewRotation) | Rotate one known preview path, and restore it on a failed render.

##### `landweaver.application.preview_rotation.PreviewRotation`

```python
PreviewRotation(current_path: Path) -> None
```

Rotate one known preview path, and restore it on a failed render.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`current_path` | <code>[Path](#pathlib.Path)</code> | Deterministic preview output path. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the path does not follow the fixed preview naming contract.

**Functions:**

Name | Description
---- | -----------
[`begin`](#landweaver.application.preview_rotation.PreviewRotation.begin) | Replace previous with current immediately before submitting a request.
[`commit`](#landweaver.application.preview_rotation.PreviewRotation.commit) | Accept the new preview and keep the rotated previous preview.
[`for_region`](#landweaver.application.preview_rotation.PreviewRotation.for_region) | Construct rotation paths from the established output directory.
[`rollback`](#landweaver.application.preview_rotation.PreviewRotation.rollback) | Restore the last successful preview after a terminal render failure.

###### `landweaver.application.preview_rotation.PreviewRotation.begin`

```python
begin() -> bool
```

Replace previous with current immediately before submitting a request.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if an existing preview was rotated, otherwise False.

###### `landweaver.application.preview_rotation.PreviewRotation.commit`

```python
commit() -> None
```

Accept the new preview and keep the rotated previous preview.

###### `landweaver.application.preview_rotation.PreviewRotation.for_region`

```python
for_region(output_directory: Path, region: str) -> 'PreviewRotation'
```

Construct rotation paths from the established output directory.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`output_directory` | <code>[Path](#pathlib.Path)</code> | Configured render output directory for the region. | *required*
`region` | <code>[str](#str)</code> | Region identifier used as the output filename prefix. | *required*

**Returns:**

Type | Description
---- | -----------
<code>'PreviewRotation'</code> | Rotation for ``<region>_biome_prev.tif`` and ``_prev1.tif``.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the region is empty or contains path separators.

###### `landweaver.application.preview_rotation.PreviewRotation.rollback`

```python
rollback() -> None
```

Restore the last successful preview after a terminal render failure.

### `landweaver.configuration`

**Modules:**

Name | Description
---- | -----------
[`bookmark_dialog`](#landweaver.configuration.bookmark_dialog) | Project-local bookmark repository for LandWeaver.
[`bookmark_migration`](#landweaver.configuration.bookmark_migration) | Explicit, non-destructive migration of legacy fractional bookmarks.
[`build_preview_controller`](#landweaver.configuration.build_preview_controller) | Prepare geographically restricted LiteBuild configurations without executing them.
[`config_document copy`](#landweaver.configuration.config_document copy) | Generic editable YAML configuration document.
[`pipeline_config`](#landweaver.configuration.pipeline_config) | LiteBuild configuration presentation metadata for the shared YAML editor.
[`user_persistence`](#landweaver.configuration.user_persistence) | 

#### `landweaver.configuration.bookmark_dialog`

Project-local bookmark repository for LandWeaver.

**Functions:**

Name | Description
---- | -----------
[`project_bookmark_manager`](#landweaver.configuration.bookmark_dialog.project_bookmark_manager) | Return the current project's geographic bookmark repository.

##### `landweaver.configuration.bookmark_dialog.project_bookmark_manager`

```python
project_bookmark_manager() -> BookmarkManager
```

Return the current project's geographic bookmark repository.

#### `landweaver.configuration.bookmark_migration`

Explicit, non-destructive migration of legacy fractional bookmarks.

**Classes:**

Name | Description
---- | -----------
[`LegacyMarkerSource`](#landweaver.configuration.bookmark_migration.LegacyMarkerSource) | Existing UserPersistence marker-reading interface.

**Functions:**

Name | Description
---- | -----------
[`migrate_profile_bookmarks`](#landweaver.configuration.bookmark_migration.migrate_profile_bookmarks) | Import legacy markers using explicitly confirmed original raster geometry.

##### `landweaver.configuration.bookmark_migration.LegacyMarkerSource`

Bases: <code>[Protocol](#typing.Protocol)</code>

Existing UserPersistence marker-reading interface.

##### `landweaver.configuration.bookmark_migration.migrate_profile_bookmarks`

```python
migrate_profile_bookmarks(source: LegacyMarkerSource, manager: BookmarkManager, profile: str, original_raster: str | Path) -> int
```

Import legacy markers using explicitly confirmed original raster geometry.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`source` | <code>[LegacyMarkerSource](#landweaver.configuration.bookmark_migration.LegacyMarkerSource)</code> | Existing user persistence instance. | *required*
`manager` | <code>[BookmarkManager](#geo_framework.bookmark_manager.BookmarkManager)</code> | Geographic bookmark destination. | *required*
`profile` | <code>[str](#str)</code> | Legacy region and production profile name. | *required*
`original_raster` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Raster whose geometry the legacy markers refer to. Caller must confirm this is the original geometry, not a cropped preview. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[int](#int)</code> | Number of newly imported bookmarks. Existing names and legacy YAML are
<code>[int](#int)</code> | unchanged. Repeating the import is safe.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the raster lacks a CRS or a marker is invalid.
<code>[BookmarkError](#BookmarkError)</code> | If the destination cannot be read or written.

#### `landweaver.configuration.build_preview_controller`

Prepare geographically restricted LiteBuild configurations without executing them.

**Classes:**

Name | Description
---- | -----------
[`BuildPreviewController`](#landweaver.configuration.build_preview_controller.BuildPreviewController) | Generate a preview configuration using the existing LiteBuild schema.
[`BuildPreviewPlan`](#landweaver.configuration.build_preview_controller.BuildPreviewPlan) | Arguments for the existing build launcher, with diagnostic geometry.

**Functions:**

Name | Description
---- | -----------
[`create_preview_document`](#landweaver.configuration.build_preview_controller.create_preview_document) | Clone one profile and override its effective extent, without mutating input.
[`is_preview_config`](#landweaver.configuration.build_preview_controller.is_preview_config) | Identify reserved generated configuration filenames.
[`preview_config_path`](#landweaver.configuration.build_preview_controller.preview_config_path) | Return the stable, sibling BUILD_ filename for an authoritative YAML.

##### `landweaver.configuration.build_preview_controller.BuildPreviewController`

```python
BuildPreviewController(bookmark_manager: BookmarkManager | None = None) -> None
```

Generate a preview configuration using the existing LiteBuild schema.

The caller owns save protection, process launching and UI presentation.
The working directory is the project root; this class never changes it.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`bookmark_manager` | <code>[BookmarkManager](#geo_framework.bookmark_manager.BookmarkManager) \| None</code> | Optional shared repository. Defaults to the project's config/bookmarks.gpkg, relative to the working directory. | <code>None</code>

**Functions:**

Name | Description
---- | -----------
[`prepare`](#landweaver.configuration.build_preview_controller.BuildPreviewController.prepare) | Validate and publish preview YAML, returning existing launcher arguments.

###### `landweaver.configuration.build_preview_controller.BuildPreviewController.prepare`

```python
prepare(config_path: str | Path, profile_name: str, target_step: str, *, bookmark_name: str | None = None) -> BuildPreviewPlan
```

Validate and publish preview YAML, returning existing launcher arguments.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Latest saved authoritative build configuration. | *required*
`profile_name` | <code>[str](#str)</code> | Selected production profile. | *required*
`target_step` | <code>[str](#str)</code> | Selected workflow target, preserved unchanged. | *required*
`bookmark_name` | <code>[str](#str) \| None</code> | Selected bookmark name, or None for Center. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[BuildPreviewPlan](#landweaver.configuration.build_preview_controller.BuildPreviewPlan)</code> | Launch plan. No build is started.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | Invalid preview request or unsafe destination.
<code>[OSError](#OSError)</code> | File access or publication failed.
<code>[ConfigError](#ConfigError)</code> | Source or generated YAML fails shared validation.
<code>[BookmarkError](#BookmarkError)</code> | Repository could not be read.

##### `landweaver.configuration.build_preview_controller.BuildPreviewPlan`

```python
BuildPreviewPlan(config_path: Path, profile_name: str, target_step: str, full_extent: Extent, preview_extent: Extent, crs: str) -> None
```

Arguments for the existing build launcher, with diagnostic geometry.

##### `landweaver.configuration.build_preview_controller.create_preview_document`

```python
create_preview_document(config: dict, config_path: str | Path, profile_name: str, target_step: str, bookmark: Bookmark | None = None) -> tuple[dict, BuildPreviewPlan]
```

Clone one profile and override its effective extent, without mutating input.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config` | <code>[dict](#dict)</code> | Authoritative, schema-validated LiteBuild document. | *required*
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Authoritative BUILD_ YAML path. | *required*
`profile_name` | <code>[str](#str)</code> | Production profile (not a profile group). | *required*
`target_step` | <code>[str](#str)</code> | Exact workflow target selected by the user. | *required*
`bookmark` | <code>[Bookmark](#geo_framework.bookmark_manager.Bookmark) \| None</code> | Geographic focus in this profile, or None for Center. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[dict](#dict), [BuildPreviewPlan](#landweaver.configuration.build_preview_controller.BuildPreviewPlan)]</code> | Generated configuration and immutable launch plan.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the focus, configuration, extent or CRS is invalid, or if a workflow-level parameter would override the preview extent.

##### `landweaver.configuration.build_preview_controller.is_preview_config`

```python
is_preview_config(path: str | Path) -> bool
```

Identify reserved generated configuration filenames.

##### `landweaver.configuration.build_preview_controller.preview_config_path`

```python
preview_config_path(path: str | Path) -> Path
```

Return the stable, sibling BUILD_ filename for an authoritative YAML.

#### `landweaver.configuration.config_document copy`

Generic editable YAML configuration document.

Provides the `ConfigDocument` class, which serves as a schema-agnostic, in-memory
abstraction over editable YAML configuration files with Cerberus validation, dirty-state
tracking, atomic persistence, automatic file archiving, and path-based key manipulation.

**Classes:**

Name | Description
---- | -----------
[`ConfigDocument`](#landweaver.configuration.config_document copy.ConfigDocument) | Editable, schema-validated YAML configuration document.

##### `landweaver.configuration.config_document copy.ConfigDocument`

```python
ConfigDocument(config_path: Path, data: dict[str, Any], *, schema: dict[str, Any], validator_class: Optional[Type[Validator]] = None) -> None
```

Editable, schema-validated YAML configuration document.

Maintains an in-memory dictionary representation of a YAML configuration file.
Supports dotted-path querying and mutation, nested container pruning, schema
validation/normalization via Cerberus, and atomic persistence with versioned
backups through `ArchiveManager`.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`_data`](#landweaver.configuration.config_document copy.ConfigDocument._data) | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | The underlying mutable configuration dictionary.
[`_dirty`](#landweaver.configuration.config_document copy.ConfigDocument._dirty) | <code>[bool](#bool)</code> | Flag indicating whether in-memory modifications have occurred since initialization or the last save.
[`_config_path`](#landweaver.configuration.config_document copy.ConfigDocument._config_path) | <code>[Path](#pathlib.Path)</code> | Resolved absolute filesystem path to the target file.
[`_schema`](#landweaver.configuration.config_document copy.ConfigDocument._schema) | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Cerberus schema definition dictionary used for validation.
[`_validator_class`](#landweaver.configuration.config_document copy.ConfigDocument._validator_class) | <code>[Type](#typing.Type)[[Validator](#cerberus.Validator)] \| None</code> | Optional custom Cerberus `Validator` subclass.
[`_archive_manager`](#landweaver.configuration.config_document copy.ConfigDocument._archive_manager) | <code>[ArchiveManager](#landweaver.helper.io_support.ArchiveManager)</code> | Manager responsible for archiving backups on save.

**Functions:**

Name | Description
---- | -----------
[`get_section`](#landweaver.configuration.config_document copy.ConfigDocument.get_section) | Return the contents of a top-level configuration section.
[`get_value`](#landweaver.configuration.config_document copy.ConfigDocument.get_value) | Retrieve a nested setting using a dotted path notation.
[`load`](#landweaver.configuration.config_document copy.ConfigDocument.load) | Load a configuration with strict or editor-tolerant validation.
[`mark_dirty`](#landweaver.configuration.config_document copy.ConfigDocument.mark_dirty) | Update the document dirty state.
[`save`](#landweaver.configuration.config_document copy.ConfigDocument.save) | Persist the configuration atomically and create a rolling backup.
[`section_item_names`](#landweaver.configuration.config_document copy.ConfigDocument.section_item_names) | Extract display names of items within a section.
[`section_metadata`](#landweaver.configuration.config_document copy.ConfigDocument.section_metadata) | Return UI editor metadata for a top-level configuration section.
[`set_value`](#landweaver.configuration.config_document copy.ConfigDocument.set_value) | Set, update, or remove a value within an item using a dotted path.
[`validate`](#landweaver.configuration.config_document copy.ConfigDocument.validate) | Validate the in-memory configuration against the Cerberus schema.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[Path](#pathlib.Path)</code> | Filesystem path to the configuration file. Tilde (`~`) and relative paths are automatically expanded and resolved. | *required*
`data` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Validated and normalized configuration mapping. | *required*
`schema` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Cerberus validation schema dictionary. | *required*
`validator_class` | <code>[Optional](#typing.Optional)[[Type](#typing.Type)[[Validator](#cerberus.Validator)]]</code> | Optional custom `cerberus.Validator` subclass defining custom validation rules or data types. | <code>None</code>

###### `landweaver.configuration.config_document copy.ConfigDocument.config_dir`

```python
config_dir: Path
```

Return the directory containing the configuration file.

**Returns:**

Name | Type | Description
---- | ---- | -----------
`Path` | <code>[Path](#pathlib.Path)</code> | Absolute directory path.

###### `landweaver.configuration.config_document copy.ConfigDocument.config_path`

```python
config_path: Path
```

Return the resolved absolute filesystem path for this configuration file.

**Returns:**

Name | Type | Description
---- | ---- | -----------
`Path` | <code>[Path](#pathlib.Path)</code> | Absolute file path.

###### `landweaver.configuration.config_document copy.ConfigDocument.data`

```python
data: dict[str, Any]
```

Return the root in-memory configuration dictionary.

<details class="warning" open markdown="1">
<summary>Warning</summary>

Directly mutating this dictionary bypasses dirty-state tracking.
Callers performing programmatic edits should prefer `set_value()`
or explicitly invoke `mark_dirty()`.

</details>

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | dict[str, Any]: Mutable underlying configuration data.

###### `landweaver.configuration.config_document copy.ConfigDocument.dirty`

```python
dirty: bool
```

Return whether the document has unsaved in-memory changes.

**Returns:**

Name | Type | Description
---- | ---- | -----------
`bool` | <code>[bool](#bool)</code> | True if modified since last load/save, False otherwise.

###### `landweaver.configuration.config_document copy.ConfigDocument.load_error`

```python
load_error: Exception | None
```

Return the parsing or schema error retained during tolerant loading.

###### `landweaver.configuration.config_document copy.ConfigDocument.load_ok`

```python
load_ok: bool
```

Whether the document was loaded without parsing or schema errors.

###### `landweaver.configuration.config_document copy.ConfigDocument.schema`

```python
schema: dict[str, Any]
```

Return the Cerberus validation schema associated with this document.

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | dict[str, Any]: Schema definition dictionary.

###### `landweaver.configuration.config_document copy.ConfigDocument.schema_valid`

```python
schema_valid: bool
```

Whether the loaded document passed schema validation.

###### `landweaver.configuration.config_document copy.ConfigDocument.source_text`

```python
source_text: str
```

Return source text retained by tolerant loading.

###### `landweaver.configuration.config_document copy.ConfigDocument.yaml_valid`

```python
yaml_valid: bool
```

Whether YAML parsing succeeded when loading the document.

###### `landweaver.configuration.config_document copy.ConfigDocument.get_section`

```python
get_section(section_name: str, default: Any = None) -> Any
```

Return the contents of a top-level configuration section.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section_name` | <code>[str](#str)</code> | Name of the top-level section key. | *required*
`default` | <code>[Any](#typing.Any)</code> | Value returned if `section_name` is not present in the document. | <code>None</code>

**Returns:**

Name | Type | Description
---- | ---- | -----------
`Any` | <code>[Any](#typing.Any)</code> | Section data (typically `dict` or `list`), or `default` if absent.

###### `landweaver.configuration.config_document copy.ConfigDocument.get_value`

```python
get_value(section: str, item_key: str | int, path: str, default: Any = None) -> Any
```

Retrieve a nested setting using a dotted path notation.

Traverses nested dictionaries starting from `self._data[section][item_key]`.
If any intermediate key or the target key does not exist, returns `default`.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section` | <code>[str](#str)</code> | Top-level configuration section key. | *required*
`item_key` | <code>[str](#str) \| [int](#int)</code> | Dictionary key or zero-based list index locating the parent item. | *required*
`path` | <code>[str](#str)</code> | Dot-delimited key path to the target setting (e.g., `'camera.resolution.width'`). | *required*
`default` | <code>[Any](#typing.Any)</code> | Fallback value returned if the section, item, or path cannot be resolved. | <code>None</code>

**Returns:**

Name | Type | Description
---- | ---- | -----------
`Any` | <code>[Any](#typing.Any)</code> | The value at the specified path, or `default` if not found.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If `path` is empty or contains empty segments (e.g., `'a..b'`).
<code>[TypeError](#TypeError)</code> | If `section` or intermediate path containers are not dictionary structures.

<details class="example" open markdown="1">
<summary>Example</summary>

>>> doc.get_value("renders", "primary_view", "camera.fov", default=60)
75

</details>

###### `landweaver.configuration.config_document copy.ConfigDocument.load`

```python
load(file_path: Path | str, *, schema: dict[str, Any], validator_class: Optional[Type[Validator]] = None, strict: bool = True) -> Self
```

Load a configuration with strict or editor-tolerant validation.

Strict loading preserves the original behavior: ``ConfigLoader.read``
validates and normalizes the document, raising on invalid configuration.
Tolerant loading retains the exact source text and returns an editable
document even if YAML parsing or schema validation fails.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`file_path` | <code>[Path](#pathlib.Path) \| [str](#str)</code> | YAML configuration path. | *required*
`schema` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Cerberus document schema. | *required*
`validator_class` | <code>[Optional](#typing.Optional)[[Type](#typing.Type)[[Validator](#cerberus.Validator)]]</code> | Optional custom Cerberus validator. | <code>None</code>
`strict` | <code>[bool](#bool)</code> | Raise on invalid YAML/schema when True (default). When False, retain parsing and validation failures in ``load_error``. | <code>True</code>

**Returns:**

Type | Description
---- | -----------
<code>[Self](#typing.Self)</code> | A document containing normalized data on successful validation, or
<code>[Self](#typing.Self)</code> | original parsed data (or an empty mapping on parsing failure) in
<code>[Self](#typing.Self)</code> | tolerant mode.

**Raises:**

Type | Description
---- | -----------
<code>[OSError](#OSError)</code> | If the file cannot be read.
<code>[ConfigError](#geo_framework.yaml_util.yaml_reader.ConfigError)</code> | If strict loading fails validation or parsing.

###### `landweaver.configuration.config_document copy.ConfigDocument.mark_dirty`

```python
mark_dirty(dirty: bool = True) -> None
```

Update the document dirty state.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`dirty` | <code>[bool](#bool)</code> | True to mark the document as modified/unsaved, False to mark as clean. | <code>True</code>

###### `landweaver.configuration.config_document copy.ConfigDocument.save`

```python
save(config_path: Path | str | None = None) -> None
```

Persist the configuration atomically and create a rolling backup.

Execution steps:
1. Resolves target save path (defaults to `self.config_path`).
2. Cleans/normalizes data copy using `build_save_copy()`.
3. Archives the existing file at the target path if present via `ArchiveManager`.
4. Writes YAML atomically to disk using `write_yaml_atomic()`.
5. Updates `self._data` to the cleaned save copy.
6. Updates `self._config_path` and clears the dirty flag (`dirty=False`).

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[Path](#pathlib.Path) \| [str](#str) \| None</code> | Optional alternative file path to save to. If omitted, overwrites the current `self._config_path`. | <code>None</code>

**Raises:**

Type | Description
---- | -----------
<code>[IOError](#IOError)</code> | If writing or archiving fails.
<code>[YAMLError](#yaml.YAMLError)</code> | If serialization fails.

###### `landweaver.configuration.config_document copy.ConfigDocument.section_item_names`

```python
section_item_names(section_name: str, section_data: dict[str, Any] | list[Any]) -> list[str]
```

Extract display names of items within a section.

- For mapping sections (`dict`), returns the list of dictionary keys as strings.
- For sequence sections (`list`), queries `section_metadata(section_name)` for an
  `item_name_field` property and extracts that string field from each dictionary item.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section_name` | <code>[str](#str)</code> | Name of the section being inspected. | *required*
`section_data` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)] \| [list](#list)[[Any](#typing.Any)]</code> | Current section contents (dict or list), typically from live in-memory | *required*

**Returns:**

Type | Description
---- | -----------
<code>[list](#list)[[str](#str)]</code> | list[str]: Ordered list of item names.

**Raises:**

Type | Description
---- | -----------
<code>[TypeError](#TypeError)</code> | If `section_data` is neither a dict nor a list, if a list section does not define `item_name_field` in its metadata, or if an item in a list section is not a dictionary.
<code>[KeyError](#KeyError)</code> | If a list item dictionary is missing the `item_name_field`.
<code>[ValueError](#ValueError)</code> | If a list item's `item_name_field` is empty or not a string.

###### `landweaver.configuration.config_document copy.ConfigDocument.section_metadata`

```python
section_metadata(section_name: str) -> dict[str, Any]
```

Return UI editor metadata for a top-level configuration section.

Defines how a section is presented in configuration editors. By default,
indicates whole-section editing (`mode='section'`). Subclasses override
this to specify item-level navigation (e.g., `mode='items'`, `item_name_field='name'`).

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section_name` | <code>[str](#str)</code> | Top-level section name to inspect. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | dict[str, Any]: Metadata mapping containing at least: - `'mode'` (str): Editing mode (e.g., `'section'`, `'items'`). - `'item_label'` (str): Display label for individual items. - Optional `'item_name_field'` (str): Key used to name items in list sections.

###### `landweaver.configuration.config_document copy.ConfigDocument.set_value`

```python
set_value(section: str, item_key: str | int, path: str, value: Any) -> bool
```

Set, update, or remove a value within an item using a dotted path.

Behavior:
- **Set/Update:** If `value` is non-empty and differs from the current value, creates
  any missing intermediate dictionaries, sets the value, marks the document dirty,
  and returns `True`.
- **No-Op:** If the target already contains `value`, returns `False` without marking dirty.
- **Remove:** If `value` is `None` or `""` (empty string), the target key is deleted if
  present, any newly empty ancestor dictionaries created along the path are pruned,
  the document is marked dirty, and returns `True`. If the key wasn't present,
  returns `False`.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section` | <code>[str](#str)</code> | Top-level configuration section key. | *required*
`item_key` | <code>[str](#str) \| [int](#int)</code> | Dictionary key or zero-based list index locating the item. If `section` is a dictionary and `item_key` does not exist, it is created. | *required*
`path` | <code>[str](#str)</code> | Dot-delimited key path (e.g., `'camera.resolution.width'`). | *required*
`value` | <code>[Any](#typing.Any)</code> | Value to assign. Setting to `None` or `""` removes the key. | *required*

**Returns:**

Name | Type | Description
---- | ---- | -----------
`bool` | <code>[bool](#bool)</code> | `True` if the configuration was modified (or a key was removed), `False` if no change occurred.

**Raises:**

Type | Description
---- | -----------
<code>[KeyError](#KeyError)</code> | If `section` does not exist in `self._data`.
<code>[TypeError](#TypeError)</code> | If an existing intermediate path component is not a dictionary, or if the section is an unsupported container type.
<code>[ValueError](#ValueError)</code> | If `path` is empty or malformed.

###### `landweaver.configuration.config_document copy.ConfigDocument.validate`

```python
validate(*, normalize: bool = False) -> dict[str, Any]
```

Validate the in-memory configuration against the Cerberus schema.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`normalize` | <code>[bool](#bool)</code> | If True, applies Cerberus schema normalization rules (e.g., default values, type coercions) and returns the normalized dictionary. If False, validates in-place without applying default additions to the output. | <code>False</code>

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | dict[str, Any]: The validated (and optionally normalized) configuration dictionary.

**Raises:**

Type | Description
---- | -----------
<code>[ConfigError](#geo_framework.yaml_util.yaml_reader.ConfigError)</code> | If validation fails against the schema.

#### `landweaver.configuration.pipeline_config`

LiteBuild configuration presentation metadata for the shared YAML editor.

Parsing, validation, editing, and persistence belong to GeoFramework's
``YamlSettingsPanelBase`` and its configured LiteBuild validator.

**Classes:**

Name | Description
---- | -----------
[`PipelineConfig`](#landweaver.configuration.pipeline_config.PipelineConfig) | Describe LiteBuild section navigation without owning configuration state.

##### `landweaver.configuration.pipeline_config.PipelineConfig`

Describe LiteBuild section navigation without owning configuration state.

**Functions:**

Name | Description
---- | -----------
[`get_command`](#landweaver.configuration.pipeline_config.PipelineConfig.get_command) | Return the command configured for a LiteBuild workflow step.
[`help_metadata`](#landweaver.configuration.pipeline_config.PipelineConfig.help_metadata) | Provide LiteBuild-specific metadata for documentation resolution.
[`section_item_names`](#landweaver.configuration.pipeline_config.PipelineConfig.section_item_names) | Return ordered, direct-child names for GeoFramework item navigation.
[`section_metadata`](#landweaver.configuration.pipeline_config.PipelineConfig.section_metadata) | Return GeoFramework's display rules for a LiteBuild section.

###### `landweaver.configuration.pipeline_config.PipelineConfig.get_command`

```python
get_command(config: Mapping[str, Any], step_name: str) -> str | None
```

Return the command configured for a LiteBuild workflow step.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)]</code> | Current LiteBuild configuration document. | *required*
`step_name` | <code>[str](#str)</code> | User-defined workflow step name. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[str](#str) \| None</code> | Command text, or ``None`` if the step has no valid command.

###### `landweaver.configuration.pipeline_config.PipelineConfig.help_metadata`

```python
help_metadata(config: Mapping[str, Any], section: str, item_name: str | None, *, field_path: tuple[str | int, ...] | None = None) -> dict[str, Any]
```

Provide LiteBuild-specific metadata for documentation resolution.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)]</code> | Current configuration document, including unsaved edits. | *required*
`section` | <code>[str](#str)</code> | Selected top-level section. | *required*
`item_name` | <code>[str](#str) \| None</code> | Selected item name, if any. | *required*
`field_path` | <code>[tuple](#tuple)[[str](#str) \| [int](#int), ...] \| None</code> | Absolute path to a field, when resolving a tooltip. Profile overrides identify their command by the explicit step key under PARAMETERS. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Runtime command metadata, including an option-field marker for
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | parameter tooltips, or an empty mapping for other fields.

###### `landweaver.configuration.pipeline_config.PipelineConfig.section_item_names`

```python
section_item_names(section_name: str, section_data: dict[str, Any] | list[Any]) -> list[str]
```

Return ordered, direct-child names for GeoFramework item navigation.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section_name` | <code>[str](#str)</code> | Name of the selected section. | *required*
`section_data` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)] \| [list](#list)[[Any](#typing.Any)]</code> | Current parsed section (including unsaved changes). | *required*

**Returns:**

Type | Description
---- | -----------
<code>[list](#list)[[str](#str)]</code> | Names of the section's navigable children.

**Raises:**

Type | Description
---- | -----------
<code>[TypeError](#TypeError)</code> | If the section is not a mapping or supported named list.
<code>[ValueError](#ValueError)</code> | If an item in a named list has an invalid name.

###### `landweaver.configuration.pipeline_config.PipelineConfig.section_metadata`

```python
section_metadata(section_name: str) -> dict[str, str]
```

Return GeoFramework's display rules for a LiteBuild section.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`section_name` | <code>[str](#str)</code> | Top-level LiteBuild section key. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [str](#str)]</code> | Section editor and navigation metadata.

#### `landweaver.configuration.user_persistence`

**Classes:**

Name | Description
---- | -----------
[`UserPersistence`](#landweaver.configuration.user_persistence.UserPersistence) | Persist LandWeaver user state in one platform-appropriate YAML file.
[`UserPersistenceError`](#landweaver.configuration.user_persistence.UserPersistenceError) | Raised when LandWeaver user state cannot be loaded or saved.

##### `landweaver.configuration.user_persistence.UserPersistence`

```python
UserPersistence(app_name, storage_path: Path | None = None) -> None
```

Persist LandWeaver user state in one platform-appropriate YAML file.

**Functions:**

Name | Description
---- | -----------
[`delete_marker`](#landweaver.configuration.user_persistence.UserPersistence.delete_marker) | Delete a marker, returning whether it existed.
[`get_markers`](#landweaver.configuration.user_persistence.UserPersistence.get_markers) | Return markers for a Region as ``name -> (row, col)``.
[`set_marker`](#landweaver.configuration.user_persistence.UserPersistence.set_marker) | Create or replace a marker for a Region.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`storage_path`](#landweaver.configuration.user_persistence.UserPersistence.storage_path) | <code>[Path](#pathlib.Path)</code> | Return the resolved user-state YAML path.

###### `landweaver.configuration.user_persistence.UserPersistence.storage_path`

```python
storage_path: Path
```

Return the resolved user-state YAML path.

###### `landweaver.configuration.user_persistence.UserPersistence.delete_marker`

```python
delete_marker(region: str, marker_name: str) -> bool
```

Delete a marker, returning whether it existed.

###### `landweaver.configuration.user_persistence.UserPersistence.get_markers`

```python
get_markers(region: str) -> dict[str, tuple[float, float]]
```

Return markers for a Region as ``name -> (row, col)``.

###### `landweaver.configuration.user_persistence.UserPersistence.set_marker`

```python
set_marker(region: str, marker_name: str, row: float, col: float) -> None
```

Create or replace a marker for a Region.

##### `landweaver.configuration.user_persistence.UserPersistenceError`

Bases: <code>[RuntimeError](#RuntimeError)</code>

Raised when LandWeaver user state cannot be loaded or saved.

### `landweaver.external_command_help`

High-level help content for external tools. These functions are never actually called.

**Functions:**

Name | Description
---- | -----------
[`gdal_raster_stack`](#landweaver.external_command_help.gdal_raster_stack) | Combine raster bands into a single multiband dataset.
[`gdal_translate`](#landweaver.external_command_help.gdal_translate) | Convert or modify a raster dataset.
[`gdaldem_hillshade`](#landweaver.external_command_help.gdaldem_hillshade) | Generate a terrain hillshade from an elevation raster.
[`gdaldem_slope`](#landweaver.external_command_help.gdaldem_slope) | Calculate terrain steepness from an elevation raster.
[`gdalwarp`](#landweaver.external_command_help.gdalwarp) | Reproject, resample, or align raster datasets.
[`mkdir`](#landweaver.external_command_help.mkdir) | Create directories.

#### `landweaver.external_command_help.gdal_raster_stack`

```python
gdal_raster_stack() -> None
```

Combine raster bands into a single multiband dataset.

Creates a virtual raster (VRT) or a physical raster dataset
containing bands from the input datasets.

See the GDAL documentation for details and configuration options.

#### `landweaver.external_command_help.gdal_translate`

```python
gdal_translate() -> None
```

Convert or modify a raster dataset.

Supports format conversion, cropping, resampling, band selection,
and changes to pixel values or data types.

See the GDAL documentation for details and configuration options.

#### `landweaver.external_command_help.gdaldem_hillshade`

```python
gdaldem_hillshade() -> None
```

Generate a terrain hillshade from an elevation raster.

Simulates illumination of the terrain using configured lighting
parameters and a shading algorithm.

See the GDAL documentation for details and configuration options.

#### `landweaver.external_command_help.gdaldem_slope`

```python
gdaldem_slope() -> None
```

Calculate terrain steepness from an elevation raster.

Produces a raster of slope values in degrees or percent grade.

See the GDAL documentation for details and configuration options.

#### `landweaver.external_command_help.gdalwarp`

```python
gdalwarp() -> None
```

Reproject, resample, or align raster datasets.

Transforms rasters between coordinate systems and can set the
output extent, resolution, and pixel grid.

See the GDAL documentation for details and configuration options.

#### `landweaver.external_command_help.mkdir`

```python
mkdir() -> None
```

Create directories.

### `landweaver.helper`

**Modules:**

Name | Description
---- | -----------
[`get_with_default`](#landweaver.helper.get_with_default) | Find Python calls that use .get(key, default).
[`image_area`](#landweaver.helper.image_area) | Full-resolution, viewport-driven rendered GeoTIFF viewer.
[`inspect_point`](#landweaver.helper.inspect_point) | 
[`io_support`](#landweaver.helper.io_support) | File I/O support for LandWeaver render settings.
[`job_eta`](#landweaver.helper.job_eta) | 
[`landweaver_help_mapper`](#landweaver.helper.landweaver_help_mapper) | Map LandWeaver editor contexts and LiteBuild commands to Help references.
[`manifest_refresh`](#landweaver.helper.manifest_refresh) | Client-owned metadata refresh for explicitly selected LiteBuild workflows.
[`photo_finish_settings`](#landweaver.helper.photo_finish_settings) | Immutable configuration for LandWeaver's Pillow display adjustments.
[`preview_reference`](#landweaver.helper.preview_reference) | Resolve the full reference raster using the established render contract.
[`preview_settings`](#landweaver.helper.preview_settings) | Shared LandWeaver preview size policy for Build and Render.
[`raster_point`](#landweaver.helper.raster_point) | 
[`raster_view_source`](#landweaver.helper.raster_view_source) | Windowed, display-oriented access to a rendered RGB GeoTIFF.

#### `landweaver.helper.get_with_default`

Find Python calls that use .get(key, default).

Recursively scans every ``.py`` file beneath a root directory and reports
calls with two or more positional arguments, for example::

    params.get("start", 0.0)
    config.get("enabled", False)

<details class="usage" open markdown="1">
<summary>Usage</summary>

python get_with_default.py [ROOT]

</details>

**Classes:**

Name | Description
---- | -----------
[`GetWithDefaultChecker`](#landweaver.helper.get_with_default.GetWithDefaultChecker) | Collect calls matching ``something.get(key, default)``.
[`GetWithDefaultLint`](#landweaver.helper.get_with_default.GetWithDefaultLint) | Recursively lint Python source files for ``.get(key, default)`` calls.

##### `landweaver.helper.get_with_default.GetWithDefaultChecker`

```python
GetWithDefaultChecker() -> None
```

Bases: <code>[NodeVisitor](#ast.NodeVisitor)</code>

Collect calls matching ``something.get(key, default)``.

##### `landweaver.helper.get_with_default.GetWithDefaultLint`

```python
GetWithDefaultLint(root: Path) -> None
```

Recursively lint Python source files for ``.get(key, default)`` calls.

**Functions:**

Name | Description
---- | -----------
[`run`](#landweaver.helper.get_with_default.GetWithDefaultLint.run) | Scan all Python files and print filename + line for every match.

###### `landweaver.helper.get_with_default.GetWithDefaultLint.run`

```python
run() -> int
```

Scan all Python files and print filename + line for every match.

#### `landweaver.helper.image_area`

Full-resolution, viewport-driven rendered GeoTIFF viewer.

The visible portion of the source TIFF is sampled on demand. Unlike a preview
pixmap, no fixed 2000-pixel intermediate image limits zoom-in detail.

**Classes:**

Name | Description
---- | -----------
[`ImageArea`](#landweaver.helper.image_area.ImageArea) | View native-resolution GeoTIFF windows with zoom, pan and image clicks.
[`ImageState`](#landweaver.helper.image_area.ImageState) | Identify the source of the displayed render.

##### `landweaver.helper.image_area.ImageArea`

```python
ImageArea(parent: Optional[QWidget] = None) -> None
```

Bases: <code>[QScrollArea](#PySide6.QtWidgets.QScrollArea)</code>

View native-resolution GeoTIFF windows with zoom, pan and image clicks.

Click coordinates are always reported against the original raster dimensions
so RenderTab's bookmarks and geographic inspection remain exact.

**Functions:**

Name | Description
---- | -----------
[`clear_image`](#landweaver.helper.image_area.ImageArea.clear_image) | Close the active TIFF, preserving the user's preferred zoom level.
[`closeEvent`](#landweaver.helper.image_area.ImageArea.closeEvent) | Release GDAL resources when the Qt widget closes.
[`mouseMoveEvent`](#landweaver.helper.image_area.ImageArea.mouseMoveEvent) | Pan by adjusting scrollbars; only exposed image regions are fetched.
[`mousePressEvent`](#landweaver.helper.image_area.ImageArea.mousePressEvent) | Start a pan or capture an original-image pixel for inspection.
[`mouseReleaseEvent`](#landweaver.helper.image_area.ImageArea.mouseReleaseEvent) | Complete pan or dispatch the source coordinate of a right-click.
[`resizeEvent`](#landweaver.helper.image_area.ImageArea.resizeEvent) | Refit the raster after resize events settle.
[`sample_display_fraction`](#landweaver.helper.image_area.ImageArea.sample_display_fraction) | Sample a visible geographic target using the normal Inspect display path.
[`set_image`](#landweaver.helper.image_area.ImageArea.set_image) | Reject legacy pixmaps: they cannot provide lossless source zoom.
[`set_photo_finish`](#landweaver.helper.image_area.ImageArea.set_photo_finish) | Preview unsaved photographic changes without writing source TIFFs.
[`set_raster`](#landweaver.helper.image_area.ImageArea.set_raster) | Open a GeoTIFF and show it without a downsampled intermediate image.
[`set_trace_fraction`](#landweaver.helper.image_area.ImageArea.set_trace_fraction) | Locate the crosshair using normalized coordinates of the active raster.
[`set_trace_position`](#landweaver.helper.image_area.ImageArea.set_trace_position) | Show or clear the crosshair in native raster column/row coordinates.
[`sizeHint`](#landweaver.helper.image_area.ImageArea.sizeHint) | Keep the viewer's preferred outer size independent of raster geometry.
[`viewportSizeHint`](#landweaver.helper.image_area.ImageArea.viewportSizeHint) | Use the scroll-area default rather than the virtual raster canvas size.
[`wheelEvent`](#landweaver.helper.image_area.ImageArea.wheelEvent) | Queue mouse-anchored zoom, rereading the full-resolution TIFF.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`inspection_sample_rgb`](#landweaver.helper.image_area.ImageArea.inspection_sample_rgb) | <code>[tuple](#tuple)[[int](#int), [int](#int), [int](#int)] \| None</code> | Return the painted RGB captured at the last valid right-click.

###### `landweaver.helper.image_area.ImageArea.inspection_sample_rgb`

```python
inspection_sample_rgb: tuple[int, int, int] | None
```

Return the painted RGB captured at the last valid right-click.

###### `landweaver.helper.image_area.ImageArea.clear_image`

```python
clear_image() -> None
```

Close the active TIFF, preserving the user's preferred zoom level.

###### `landweaver.helper.image_area.ImageArea.closeEvent`

```python
closeEvent(event) -> None
```

Release GDAL resources when the Qt widget closes.

###### `landweaver.helper.image_area.ImageArea.mouseMoveEvent`

```python
mouseMoveEvent(event) -> None
```

Pan by adjusting scrollbars; only exposed image regions are fetched.

###### `landweaver.helper.image_area.ImageArea.mousePressEvent`

```python
mousePressEvent(event) -> None
```

Start a pan or capture an original-image pixel for inspection.

###### `landweaver.helper.image_area.ImageArea.mouseReleaseEvent`

```python
mouseReleaseEvent(event) -> None
```

Complete pan or dispatch the source coordinate of a right-click.

###### `landweaver.helper.image_area.ImageArea.resizeEvent`

```python
resizeEvent(event) -> None
```

Refit the raster after resize events settle.

###### `landweaver.helper.image_area.ImageArea.sample_display_fraction`

```python
sample_display_fraction(row: float, col: float) -> tuple[int, int, int] | None
```

Sample a visible geographic target using the normal Inspect display path.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`row` | <code>[float](#float)</code> | Normalized row of the active raster. | *required*
`col` | <code>[float](#float)</code> | Normalized column of the active raster. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[int](#int), [int](#int), [int](#int)] \| None</code> | Display RGB including Photo Finish, or None if not visible.

###### `landweaver.helper.image_area.ImageArea.set_image`

```python
set_image(pixmap: QPixmap, image_state: ImageState) -> None
```

Reject legacy pixmaps: they cannot provide lossless source zoom.

###### `landweaver.helper.image_area.ImageArea.set_photo_finish`

```python
set_photo_finish(settings: PhotoFinishSettings | None) -> None
```

Preview unsaved photographic changes without writing source TIFFs.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`settings` | <code>[PhotoFinishSettings](#landweaver.helper.photo_finish_settings.PhotoFinishSettings) \| None</code> | Validated display settings or None for original image. | *required*

###### `landweaver.helper.image_area.ImageArea.set_raster`

```python
set_raster(path: str | Path, image_state: ImageState) -> None
```

Open a GeoTIFF and show it without a downsampled intermediate image.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Existing rendered GeoTIFF. | *required*
`image_state` | <code>[ImageState](#landweaver.helper.image_area.ImageState)</code> | Whether it is a preview or full render. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[OSError](#OSError)</code> | If the raster cannot be read.
<code>[ValueError](#ValueError)</code> | If the TIFF's bands or data format are unsupported.

###### `landweaver.helper.image_area.ImageArea.set_trace_fraction`

```python
set_trace_fraction(row: float, col: float) -> None
```

Locate the crosshair using normalized coordinates of the active raster.

###### `landweaver.helper.image_area.ImageArea.set_trace_position`

```python
set_trace_position(position: tuple[float, float] | None) -> None
```

Show or clear the crosshair in native raster column/row coordinates.

###### `landweaver.helper.image_area.ImageArea.sizeHint`

```python
sizeHint() -> QSize
```

Keep the viewer's preferred outer size independent of raster geometry.

###### `landweaver.helper.image_area.ImageArea.viewportSizeHint`

```python
viewportSizeHint() -> QSize
```

Use the scroll-area default rather than the virtual raster canvas size.

###### `landweaver.helper.image_area.ImageArea.wheelEvent`

```python
wheelEvent(event) -> None
```

Queue mouse-anchored zoom, rereading the full-resolution TIFF.

##### `landweaver.helper.image_area.ImageState`

Bases: <code>[Enum](#enum.Enum)</code>

Identify the source of the displayed render.

#### `landweaver.helper.inspect_point`

**Functions:**

Name | Description
---- | -----------
[`apply_contrast`](#landweaver.helper.inspect_point.apply_contrast) | Apply contrast around the 0.5 midpoint and clamp to 0..1.
[`calculate_factor_value`](#landweaver.helper.inspect_point.calculate_factor_value) | Calculate a deterministic inspection approximation for a sampled source.
[`inspect_reference_raster`](#landweaver.helper.inspect_point.inspect_reference_raster) | Sample one raster band at an EPSG:3857 point.
[`inspect_sources`](#landweaver.helper.inspect_point.inspect_sources) | Inspect configured source rasters at one EPSG:3857 point.
[`inspect_sources_at_latlon`](#landweaver.helper.inspect_point.inspect_sources_at_latlon) | Inspect configured source rasters at one EPSG:4326 latitude/longitude.
[`normalize_step`](#landweaver.helper.inspect_point.normalize_step) | Normalize values into the 0..1 range between min_v and max_v.

##### `landweaver.helper.inspect_point.apply_contrast`

```python
apply_contrast(signal: np.ndarray, contrast: float) -> np.ndarray
```

Apply contrast around the 0.5 midpoint and clamp to 0..1.

##### `landweaver.helper.inspect_point.calculate_factor_value`

```python
calculate_factor_value(raw_value: float | str, factor_spec: dict[str, Any]) -> float | None
```

Calculate a deterministic inspection approximation for a sampled source.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`raw_value` | <code>[float](#float) \| [str](#str)</code> | Sampled source value. | *required*
`factor_spec` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Configured factor operation and parameters. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[float](#float) \| None</code> | Normalized density before clustering, mapped signal after contrast,
<code>[float](#float) \| None</code> | or None for unavailable values or unsupported operations.

##### `landweaver.helper.inspect_point.inspect_reference_raster`

```python
inspect_reference_raster(file_path: Path, x_3857: float, y_3857: float, *, band: int = 1) -> float | str
```

Sample one raster band at an EPSG:3857 point.

##### `landweaver.helper.inspect_point.inspect_sources`

```python
inspect_sources(x_3857: float, y_3857: float, *, config_path: str | Path = None, pipeline_path: str | Path | None = None) -> dict[str, dict[str, Any]]
```

Inspect configured source rasters at one EPSG:3857 point.

The Region and inspection entries come from ``blend_editor`` in render.yml.
Each entry identifies the source raster to sample and the factor whose
deterministic start/full + contrast mapping should be calculated.

Noise and other spatial shaping are intentionally not applied.
Density factors are represented by normalized canopy density before clustering.

Inspection samples the configured source-data region, which can differ from
the region used to render the displayed image. Raster paths use the same
manifest/standalone resolution contract as the rendering server.

<details class="configuration" open markdown="1">
<summary>Configuration</summary>

region:
    Required source-data region or build profile to inspect, under
    the project's ``build`` directory. This can differ from the
    region of the displayed render. Manifest mode uses this profile's
    manifest and the configured consuming step.
source:
    Required logical raster source name for this inspection entry.
    Resolve it using the render configuration's manifest or standalone
    source declarations and sample the selected geographic location.
factor:
    Required name of a factor declared in the top-level ``factors``
    mapping. Its ``band`` parameter selects the sampled raster band
    (default 1). For ``mapped_signal``, inspection uses ``zero_at``,
    ``full_at`` and ``contrast`` to calculate an approximate factor
    value. For ``density``, inspection returns normalized density before
    spatial clustering. Other operations return no calculated factor value. Noise,
    gamma and other spatial shaping are not evaluated by inspection.

</details>

##### `landweaver.helper.inspect_point.inspect_sources_at_latlon`

```python
inspect_sources_at_latlon(latitude: float, longitude: float, *, config_path: str | Path = None, pipeline_path: str | Path | None = None) -> dict[str, dict[str, Any]]
```

Inspect configured source rasters at one EPSG:4326 latitude/longitude.

##### `landweaver.helper.inspect_point.normalize_step`

```python
normalize_step(val: np.ndarray, min_v: float, max_v: float) -> np.ndarray
```

Normalize values into the 0..1 range between min_v and max_v.

#### `landweaver.helper.io_support`

File I/O support for LandWeaver render settings.

This module contains reusable helpers for Phase 2.2:

* Safe YAML writing.
* Archive rotation.
* Snippet loading and expansion.
* Safe config/item name validation.

**Classes:**

Name | Description
---- | -----------
[`ArchiveManager`](#landweaver.helper.io_support.ArchiveManager) | Manages daily FIFO archives for render configuration files.
[`SettingsIoError`](#landweaver.helper.io_support.SettingsIoError) | Raised when render settings file I/O fails.
[`SnippetError`](#landweaver.helper.io_support.SnippetError) | Raised when snippet lookup, expansion, or parsing fails.
[`SnippetLibrary`](#landweaver.helper.io_support.SnippetLibrary) | Loads and expands YAML snippets for structural config creation.

**Functions:**

Name | Description
---- | -----------
[`build_save_copy`](#landweaver.helper.io_support.build_save_copy) | Build a clean copy of master data for persistence.
[`deep_copy_config`](#landweaver.helper.io_support.deep_copy_config) | Return a deep copy of a render config dictionary.
[`validate_safe_name`](#landweaver.helper.io_support.validate_safe_name) | Validate a safe LandWeaver item/config name.
[`write_yaml_atomic`](#landweaver.helper.io_support.write_yaml_atomic) | Write YAML atomically by writing a temp file and replacing the target.

##### `landweaver.helper.io_support.ArchiveManager`

```python
ArchiveManager(archives_per_day: int = DEFAULT_ARCHIVES_PER_DAY) -> None
```

Manages daily FIFO archives for render configuration files.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`archives_per_day`](#landweaver.helper.io_support.ArchiveManager.archives_per_day) | <code>[int](#int)</code> | Maximum number of archive files to keep per config per day, including the locked first item.

**Functions:**

Name | Description
---- | -----------
[`archive_current_file`](#landweaver.helper.io_support.ArchiveManager.archive_current_file) | Archive the current config file before overwriting it.

###### `landweaver.helper.io_support.ArchiveManager.archive_current_file`

```python
archive_current_file(config_path: Path) -> Path | None
```

Archive the current config file before overwriting it.

The first archive for the day is protected. Remaining archive slots use a
FIFO policy.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[Path](#pathlib.Path)</code> | Current live YAML config path. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[Path](#pathlib.Path) \| None</code> | Path to the archive file that was written, or ``None`` if the config
<code>[Path](#pathlib.Path) \| None</code> | file does not yet exist.

**Raises:**

Type | Description
---- | -----------
<code>[SettingsIoError](#landweaver.helper.io_support.SettingsIoError)</code> | If archive creation or rotation fails.

##### `landweaver.helper.io_support.SettingsIoError`

Bases: <code>[RuntimeError](#RuntimeError)</code>

Raised when render settings file I/O fails.

##### `landweaver.helper.io_support.SnippetError`

Bases: <code>[RuntimeError](#RuntimeError)</code>

Raised when snippet lookup, expansion, or parsing fails.

##### `landweaver.helper.io_support.SnippetLibrary`

```python
SnippetLibrary(snippet_path: Path)
```

Loads and expands YAML snippets for structural config creation.

**Functions:**

Name | Description
---- | -----------
[`expand`](#landweaver.helper.io_support.SnippetLibrary.expand) | Expand and parse a snippet.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`snippet_path` | <code>[Path](#pathlib.Path)</code> | Path to ``snippets.yml``. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[SnippetError](#landweaver.helper.io_support.SnippetError)</code> | If snippets cannot be loaded or are malformed.

###### `landweaver.helper.io_support.SnippetLibrary.expand`

```python
expand(key: str, *, name: str | None = None) -> dict[str, Any]
```

Expand and parse a snippet.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`key` | <code>[str](#str)</code> | Snippet key, such as ``system.new_config``. | *required*
`name` | <code>[str](#str) \| None</code> | Optional user-provided item/config name to replace ``__NAME__``. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Parsed YAML dictionary.

**Raises:**

Type | Description
---- | -----------
<code>[SnippetError](#landweaver.helper.io_support.SnippetError)</code> | If the key is missing or parsing fails.

##### `landweaver.helper.io_support.build_save_copy`

```python
build_save_copy(master_data: dict[str, Any]) -> dict[str, Any]
```

Build a clean copy of master data for persistence.

This performs garbage collection on the save copy only. The caller should not
replace master data until archive and write have succeeded.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`master_data` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Current in-memory master configuration. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Cleaned configuration dictionary suitable for writing to disk.

##### `landweaver.helper.io_support.deep_copy_config`

```python
deep_copy_config(config_data: dict[str, Any]) -> dict[str, Any]
```

Return a deep copy of a render config dictionary.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_data` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Source render configuration. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | A detached copy suitable for mutation.

##### `landweaver.helper.io_support.validate_safe_name`

```python
validate_safe_name(name: str, *, label: str = 'name') -> None
```

Validate a safe LandWeaver item/config name.

Names are intentionally strict because they may become YAML keys, file stems,
or render-config identifiers.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`name` | <code>[str](#str)</code> | Candidate name to validate. | *required*
`label` | <code>[str](#str)</code> | Human-readable name used in error messages. | <code>'name'</code>

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the name is empty or violates naming rules.

##### `landweaver.helper.io_support.write_yaml_atomic`

```python
write_yaml_atomic(path: Path, data: dict[str, Any]) -> None
```

Write YAML atomically by writing a temp file and replacing the target.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[Path](#pathlib.Path)</code> | Destination YAML path. | *required*
`data` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | YAML-compatible dictionary. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[SettingsIoError](#landweaver.helper.io_support.SettingsIoError)</code> | If writing or replacing the file fails.

#### `landweaver.helper.job_eta`

**Classes:**

Name | Description
---- | -----------
[`JobEta`](#landweaver.helper.job_eta.JobEta) | Estimate remaining time from  progress samples.

##### `landweaver.helper.job_eta.JobEta`

```python
JobEta() -> None
```

Estimate remaining time from  progress samples.

**Functions:**

Name | Description
---- | -----------
[`format_eta`](#landweaver.helper.job_eta.JobEta.format_eta) | Format ETA as HH:MM:SS or MM:SS.
[`reset`](#landweaver.helper.job_eta.JobEta.reset) | Reset estimator state for a new job.
[`update`](#landweaver.helper.job_eta.JobEta.update) | Update estimator and return remaining seconds.

###### `landweaver.helper.job_eta.JobEta.format_eta`

```python
format_eta(seconds: Optional[float]) -> str
```

Format ETA as HH:MM:SS or MM:SS.

###### `landweaver.helper.job_eta.JobEta.reset`

```python
reset() -> None
```

Reset estimator state for a new job.

###### `landweaver.helper.job_eta.JobEta.update`

```python
update(progress_pct: float) -> Optional[float]
```

Update estimator and return remaining seconds.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`progress_pct` | <code>[float](#float)</code> | Progress percentage in the range 0..100. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[Optional](#typing.Optional)[[float](#float)]</code> | Estimated remaining seconds, or None if not enough information.

#### `landweaver.helper.landweaver_help_mapper`

Map LandWeaver editor contexts and LiteBuild commands to Help references.

Render documentation uses explicit application mappings. LiteBuild Help uses the
selected workflow item's current ``RULE.COMMAND`` supplied as runtime metadata;
user-editable workflow step names are never treated as operation identifiers.

**Functions:**

Name | Description
---- | -----------
[`create_documentation_provider`](#landweaver.helper.landweaver_help_mapper.create_documentation_provider) | Load the package catalogs used by both LandWeaver YAML editors.
[`map_help_context`](#landweaver.helper.landweaver_help_mapper.map_help_context) | Resolve a YAML context to package-qualified documentation topics.
[`map_parameter_help`](#landweaver.helper.landweaver_help_mapper.map_parameter_help) | Resolve a field to its catalog ``Configuration`` documentation key.

##### `landweaver.helper.landweaver_help_mapper.create_documentation_provider`

```python
create_documentation_provider() -> CatalogProvider
```

Load the package catalogs used by both LandWeaver YAML editors.

**Returns:**

Type | Description
---- | -----------
<code>[CatalogProvider](#geo_framework.catalog_provider.CatalogProvider)</code> | Provider for application, rendering, build, raster and vector documentation.

##### `landweaver.helper.landweaver_help_mapper.map_help_context`

```python
map_help_context(context_key: str, meta: Mapping[str, Any] | None = None) -> tuple[HelpRef, ...]
```

Resolve a YAML context to package-qualified documentation topics.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`context_key` | <code>[str](#str)</code> | Editor context such as ``WORKFLOW.Relief-RayshadeCast``. | *required*
`meta` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)] \| None</code> | Optional current configuration metadata; ``command`` is the selected item's unexpanded ``RULE.COMMAND`` string. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[HelpRef](#geo_framework.catalog_provider.HelpRef)</code> | Ordered Help references, from overview through common specification to
<code>...</code> | operation-specific help. Unrecognized command options return no mapping;
<code>[tuple](#tuple)[[HelpRef](#geo_framework.catalog_provider.HelpRef), ...]</code> | workflow structural help remains available.

##### `landweaver.helper.landweaver_help_mapper.map_parameter_help`

```python
map_parameter_help(context_key: str, parameter_name: str, meta: Mapping[str, Any] | None = None) -> HelpRef | None
```

Resolve a field to its catalog ``Configuration`` documentation key.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`context_key` | <code>[str](#str)</code> | Editor context for the selected item. | *required*
`parameter_name` | <code>[str](#str)</code> | Exact field name, including hyphens. | *required*
`meta` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)] \| None</code> | Optional current workflow command metadata. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[HelpRef](#geo_framework.catalog_provider.HelpRef) \| None</code> | Documentation reference, or ``None`` if the field cannot be mapped.

#### `landweaver.helper.manifest_refresh`

Client-owned metadata refresh for explicitly selected LiteBuild workflows.

**Functions:**

Name | Description
---- | -----------
[`get_manifest`](#landweaver.helper.manifest_refresh.get_manifest) | Return a current LiteBuild manifest, regenerating metadata only when stale.

##### `landweaver.helper.manifest_refresh.get_manifest`

```python
get_manifest(*, manifest_path: str | Path, litebuild_yaml: str | Path, profile_name: str, final_step_name: str) -> Path
```

Return a current LiteBuild manifest, regenerating metadata only when stale.

The common path only checks filesystem metadata. An unchanged regenerated
manifest retains its original mtime, preserving normal render reuse.
A separate freshness marker prevents repeated parsing of an unchanged YAML.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`manifest_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Expected profile manifest location. | *required*
`litebuild_yaml` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | LiteBuild workflow configuration file. | *required*
`profile_name` | <code>[str](#str)</code> | Profile used to resolve the workflow. | *required*
`final_step_name` | <code>[str](#str)</code> | Final workflow consumer step. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[Path](#pathlib.Path)</code> | Absolute path to the up-to-date manifest.

**Raises:**

Type | Description
---- | -----------
<code>[FileNotFoundError](#FileNotFoundError)</code> | If the LiteBuild configuration is missing.
<code>[ValueError](#ValueError)</code> | If metadata generation produces an unexpected path.
<code>[OSError](#OSError)</code> | If reading or writing the manifest fails.

#### `landweaver.helper.photo_finish_settings`

Immutable configuration for LandWeaver's Pillow display adjustments.

**Classes:**

Name | Description
---- | -----------
[`PhotoFinishSettings`](#landweaver.helper.photo_finish_settings.PhotoFinishSettings) | Validated settings for the Pillow display adjustments.

##### `landweaver.helper.photo_finish_settings.PhotoFinishSettings`

```python
PhotoFinishSettings(enabled: bool = True, shadows: float = 0.0, highlights: float = 0.0, gamma: float = DEFAULT_GAMMA, contrast: float = 0.0, sharpen: float = 0.0, saturation: float = 0.0) -> None
```

Validated settings for the Pillow display adjustments.

Parameters follow familiar photo-editor conventions. Zero is neutral for
all controls except gamma; gamma 1.0 is neutral and values above 1 brighten
midtones. Only contrast and saturation are implemented by the current viewer.
Other fields are retained for existing configuration files and must be neutral
when enabled.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`enabled` | <code>[bool](#bool)</code> | Whether to apply any adjustments. | <code>True</code>
`shadows` | <code>[float](#float)</code> | Shadow correction in [-100, 100]; positive lifts shadows. | <code>0.0</code>
`highlights` | <code>[float](#float)</code> | Highlight correction in [-100, 100]; negative darkens. | <code>0.0</code>
`gamma` | <code>[float](#float)</code> | Midtone gamma in [0.5, 1.5]; values above 1 brighten. | <code>[DEFAULT_GAMMA](#landweaver.helper.photo_finish_settings.DEFAULT_GAMMA)</code>
`contrast` | <code>[float](#float)</code> | Tonal contrast in [-100, 100]; positive increases contrast. | <code>0.0</code>
`saturation` | <code>[float](#float)</code> | Color intensity adjustment in [-100, 100]. | <code>0.0</code>
`sharpen` | <code>[float](#float)</code> | Edge-aware luminance sharpening strength in [0, 100]. | <code>0.0</code>

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If settings are out of range or non-finite.
<code>[TypeError](#TypeError)</code> | If a field has an incompatible type.

**Functions:**

Name | Description
---- | -----------
[`from_mapping`](#landweaver.helper.photo_finish_settings.PhotoFinishSettings.from_mapping) | Construct settings from a mapping, optionally under ``photo_finish``.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`is_neutral`](#landweaver.helper.photo_finish_settings.PhotoFinishSettings.is_neutral) | <code>[bool](#bool)</code> | Whether applying these settings leaves every source pixel unchanged.

###### `landweaver.helper.photo_finish_settings.PhotoFinishSettings.is_neutral`

```python
is_neutral: bool
```

Whether applying these settings leaves every source pixel unchanged.

###### `landweaver.helper.photo_finish_settings.PhotoFinishSettings.from_mapping`

```python
from_mapping(config: Mapping[str, object]) -> 'PhotoFinishSettings'
```

Construct settings from a mapping, optionally under ``photo_finish``.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config` | <code>[Mapping](#typing.Mapping)[[str](#str), [object](#object)]</code> | Flat parameter mapping or mapping with ``photo_finish`` key. Missing parameters use neutral defaults. Unknown keys are errors. | *required*

**Returns:**

Type | Description
---- | -----------
<code>'PhotoFinishSettings'</code> | Immutable validated settings.

**Raises:**

Type | Description
---- | -----------
<code>[TypeError](#TypeError)</code> | If config or its section is not a mapping.
<code>[ValueError](#ValueError)</code> | If unknown keys or invalid values are supplied.

#### `landweaver.helper.preview_reference`

Resolve the full reference raster using the established render contract.

**Functions:**

Name | Description
---- | -----------
[`resolve_preview_reference`](#landweaver.helper.preview_reference.resolve_preview_reference) | Resolve the current profile's DEM without requiring a completed render.

##### `landweaver.helper.preview_reference.resolve_preview_reference`

```python
resolve_preview_reference(config_path: str | Path, profile: str, *, pipeline_path: str | Path | None = None) -> Path
```

Resolve the current profile's DEM without requiring a completed render.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Saved authoritative render configuration. | *required*
`profile` | <code>[str](#str)</code> | Selected production profile. | *required*
`pipeline_path` | <code>[str](#str) \| [Path](#pathlib.Path) \| None</code> | Explicit selected BUILD configuration for manifest refresh. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[Path](#pathlib.Path)</code> | Path of the full anchor raster used by rendering.

#### `landweaver.helper.preview_settings`

Shared LandWeaver preview size policy for Build and Render.

#### `landweaver.helper.raster_point`

**Functions:**

Name | Description
---- | -----------
[`fractional_to_geographic`](#landweaver.helper.raster_point.fractional_to_geographic) | Convert normalized raster coordinates to WGS84 latitude and longitude.
[`geographic_to_fractional`](#landweaver.helper.raster_point.geographic_to_fractional) | Convert a WGS84 point into the full raster's normalized position.
[`image_pixel_to_latlon`](#landweaver.helper.raster_point.image_pixel_to_latlon) | Return lat/lon for a pixel in an image derived from a raster.
[`raster_pixel_to_latlon`](#landweaver.helper.raster_point.raster_pixel_to_latlon) | Return the latitude/longitude at the center of one raster pixel.
[`target_in_preview`](#landweaver.helper.raster_point.target_in_preview) | Check a geographic target against the server's exact preview window.

##### `landweaver.helper.raster_point.fractional_to_geographic`

```python
fractional_to_geographic(raster_path: str | Path, row: float, col: float) -> tuple[float, float]
```

Convert normalized raster coordinates to WGS84 latitude and longitude.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`raster_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Georeferenced raster represented by the fractions. | *required*
`row` | <code>[float](#float)</code> | Normalized vertical coordinate. | *required*
`col` | <code>[float](#float)</code> | Normalized horizontal coordinate. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[float](#float), [float](#float)]</code> | Geographic (latitude, longitude) in degrees.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the raster or fractions are invalid.

##### `landweaver.helper.raster_point.geographic_to_fractional`

```python
geographic_to_fractional(raster_path: str | Path, latitude: float, longitude: float) -> tuple[float, float]
```

Convert a WGS84 point into the full raster's normalized position.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`raster_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Full reference raster, not a cropped preview. | *required*
`latitude` | <code>[float](#float)</code> | Geographic latitude in degrees. | *required*
`longitude` | <code>[float](#float)</code> | Geographic longitude in degrees. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[float](#float), [float](#float)]</code> | Fractional (row, column) measured from the raster's upper-left corner.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the location or raster geometry is invalid.

##### `landweaver.helper.raster_point.image_pixel_to_latlon`

```python
image_pixel_to_latlon(raster_path: str | Path, x: int, y: int, *, image_width: int, image_height: int) -> tuple[float, float]
```

Return lat/lon for a pixel in an image derived from a raster.

``image_width`` and ``image_height`` describe the image coordinate system
containing ``x`` and ``y``. They may be the raster's native dimensions or a
uniformly/non-uniformly downsampled display image.

The center of the selected image pixel is mapped proportionally into the
source raster's pixel-coordinate space, then through the raster's affine
transform and CRS.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`raster_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Georeferenced source raster represented by the image. | *required*
`x` | <code>[int](#int)</code> | Zero-based image column. | *required*
`y` | <code>[int](#int)</code> | Zero-based image row. | *required*
`image_width` | <code>[int](#int)</code> | Width of the image containing ``x``. | *required*
`image_height` | <code>[int](#int)</code> | Height of the image containing ``y``. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[float](#float), [float](#float)]</code> | ``(latitude, longitude)`` in EPSG:4326.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If dimensions are invalid, the raster has no CRS, or the image pixel is outside the supplied image dimensions.

##### `landweaver.helper.raster_point.raster_pixel_to_latlon`

```python
raster_pixel_to_latlon(raster_path: str | Path, row: int, col: int) -> tuple[float, float]
```

Return the latitude/longitude at the center of one raster pixel.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`raster_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Georeferenced raster to inspect. | *required*
`row` | <code>[int](#int)</code> | Zero-based raster row. | *required*
`col` | <code>[int](#int)</code> | Zero-based raster column. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[float](#float), [float](#float)]</code> | ``(latitude, longitude)`` in EPSG:4326.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the raster has no CRS or the pixel is outside the raster.

##### `landweaver.helper.raster_point.target_in_preview`

```python
target_in_preview(raster_path: str | Path, latitude: float, longitude: float, *, render_fraction: float, row_focus: float, col_focus: float) -> bool
```

Check a geographic target against the server's exact preview window.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`raster_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Full render anchor raster. | *required*
`latitude` | <code>[float](#float)</code> | WGS84 latitude. | *required*
`longitude` | <code>[float](#float)</code> | WGS84 longitude. | *required*
`render_fraction` | <code>[float](#float)</code> | Requested preview fraction. | *required*
`row_focus` | <code>[float](#float)</code> | Normalized vertical focus. | *required*
`col_focus` | <code>[float](#float)</code> | Normalized horizontal focus. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if the target belongs to the requested output window.

#### `landweaver.helper.raster_view_source`

Windowed, display-oriented access to a rendered RGB GeoTIFF.

The file remains authoritative: zoom and pan reread the required native pixels,
never an already downsized preview. No georeferencing is changed.

**Classes:**

Name | Description
---- | -----------
[`RasterViewSource`](#landweaver.helper.raster_view_source.RasterViewSource) | Read bounded on-screen tiles directly from a raster dataset.

##### `landweaver.helper.raster_view_source.RasterViewSource`

```python
RasterViewSource(path: str | Path) -> None
```

Read bounded on-screen tiles directly from a raster dataset.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Source GeoTIFF path. RGB(A) input supports uint8 and uint16; display pixels are converted to uint8. Single-band previews accept numeric data. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the file has unsupported bands or pixel data.
<code>[RasterioIOError](#rasterio.errors.RasterioIOError)</code> | If the dataset cannot be opened.

**Functions:**

Name | Description
---- | -----------
[`close`](#landweaver.helper.raster_view_source.RasterViewSource.close) | Release the open GDAL dataset.
[`read_display`](#landweaver.helper.raster_view_source.RasterViewSource.read_display) | Read display pixels using an explicit, immutable settings snapshot.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`height`](#landweaver.helper.raster_view_source.RasterViewSource.height) | <code>[int](#int)</code> | Return the native raster height.
[`width`](#landweaver.helper.raster_view_source.RasterViewSource.width) | <code>[int](#int)</code> | Return the native raster width.

###### `landweaver.helper.raster_view_source.RasterViewSource.height`

```python
height: int
```

Return the native raster height.

###### `landweaver.helper.raster_view_source.RasterViewSource.width`

```python
width: int
```

Return the native raster width.

###### `landweaver.helper.raster_view_source.RasterViewSource.close`

```python
close() -> None
```

Release the open GDAL dataset.

###### `landweaver.helper.raster_view_source.RasterViewSource.read_display`

```python
read_display(*, left: int, top: int, width: int, height: int, scale: float, settings: PhotoFinishSettings | None = None) -> np.ndarray
```

Read display pixels using an explicit, immutable settings snapshot.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`left` | <code>[int](#int)</code> | Horizontal position in display pixels. | *required*
`top` | <code>[int](#int)</code> | Vertical position in display pixels. | *required*
`width` | <code>[int](#int)</code> | Display window width. | *required*
`height` | <code>[int](#int)</code> | Display window height. | *required*
`scale` | <code>[float](#float)</code> | Display pixels per native raster pixel. | *required*
`settings` | <code>[PhotoFinishSettings](#landweaver.helper.photo_finish_settings.PhotoFinishSettings) \| None</code> | Applied photographic adjustments, or None for raw pixels. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[ndarray](#numpy.ndarray)</code> | Contiguous uint8 RGB(A) display array.

### `landweaver.lw_client`

**Modules:**

Name | Description
---- | -----------
[`challenge`](#landweaver.lw_client.challenge) | Lightweight HMAC-SHA256 Challenge-Response Authentication Framework.
[`daemon_launcher`](#landweaver.lw_client.daemon_launcher) | Out-of-process daemon launcher and socket readiness probe for LandWeaver.
[`render_client`](#landweaver.lw_client.render_client) | Asynchronous PySide6 local socket client for the LandWeaver render daemon.

#### `landweaver.lw_client.challenge`

Lightweight HMAC-SHA256 Challenge-Response Authentication Framework.

This module provides primitive functions to perform zero-knowledge proof of a
pre-shared secret (PSK) using a challenge-response protocol:
1. Generates cryptographically strong, unpredictable nonces (challenges).
2. Computes HMAC-SHA256 digests over a challenge using a pre-shared secret.
3. Verifies responses in constant time (`hmac.compare_digest`) to prevent
   side-channel timing attacks.
4. Authenticates client process possession of the secret,
  not individual user identity.

THIS MODULE IS NOT SUITABLE FOR:
------------------------------------
1. Transport Security & Privacy:
   - This framework DOES NOT encrypt communication data.
   - It MUST be run over an encrypted transport (e.g., TLS) to prevent packet
     sniffing and post-authentication session hijacking.

2. Full Session Management:
   - It only authenticates a single exchange. It DOES NOT issue, sign, or manage
     post-authentication session tokens (e.g., JWTs, cookies, or TLS sessions).

3. User Password Authentication:
   - Do NOT use this as a replacement for password hashing algorithms (Argon2,
     bcrypt, PBKDF2) or PAKE protocols (Password-Authenticated Key Exchange).

4. Stateful Replay Attack Prevention (Out-of-the-box):
   - `generate_challenge_nonce()` produces nonces, but this module DOES NOT
     maintain server-side state.
   - The caller MUST maintain a server-side cache  of issued nonces,
     enforce short time-to-live (TTL) bounds, and mark nonces as consumed upon
     verification to prevent replay attacks.

5. Complex Multi-User / Enterprise Key Management:
   - It relies on simple environment variables for secrets, making it unsuitable
     for dynamic multi-tenant systems without wrapping it in a key management
     system (KMS) or database lookup.

**Functions:**

Name | Description
---- | -----------
[`compute_auth_response`](#landweaver.lw_client.challenge.compute_auth_response) | Compute the expected HMAC-SHA256 response for a challenge.
[`generate_challenge_nonce`](#landweaver.lw_client.challenge.generate_challenge_nonce) | Generate a cryptographically strong per-connection nonce.
[`get_shared_secret`](#landweaver.lw_client.challenge.get_shared_secret) | Return the pre-shared secret from the environment.
[`verify_challenge_response`](#landweaver.lw_client.challenge.verify_challenge_response) | Verify a client response against the expected HMAC in constant time.

##### `landweaver.lw_client.challenge.compute_auth_response`

```python
compute_auth_response(challenge: str, keyname: str = DEFAULT_KEYNAME) -> str
```

Compute the expected HMAC-SHA256 response for a challenge.

The client proves possession of the shared secret by returning the
HMAC of the server-provided challenge.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`challenge` | <code>[str](#str)</code> | One-time server nonce. | *required*
`keyname` | <code>[str](#str)</code> | Environment variable name for the pre-shared secret. | <code>[DEFAULT_KEYNAME](#landweaver.lw_client.challenge.DEFAULT_KEYNAME)</code>

**Returns:**

Type | Description
---- | -----------
<code>[str](#str)</code> | Hex-encoded HMAC-SHA256 digest.

##### `landweaver.lw_client.challenge.generate_challenge_nonce`

```python
generate_challenge_nonce() -> str
```

Generate a cryptographically strong per-connection nonce.

**Returns:**

Type | Description
---- | -----------
<code>[str](#str)</code> | Hex-encoded 32-character nonce string (16 random bytes).

##### `landweaver.lw_client.challenge.get_shared_secret`

```python
get_shared_secret(keyname: str = DEFAULT_KEYNAME) -> str
```

Return the pre-shared secret from the environment.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`keyname` | <code>[str](#str)</code> | Environment variable name holding the secret. | <code>[DEFAULT_KEYNAME](#landweaver.lw_client.challenge.DEFAULT_KEYNAME)</code>

**Returns:**

Type | Description
---- | -----------
<code>[str](#str)</code> | Shared secret string.

**Raises:**

Type | Description
---- | -----------
<code>[RuntimeError](#RuntimeError)</code> | If the environment variable is missing or empty.

##### `landweaver.lw_client.challenge.verify_challenge_response`

```python
verify_challenge_response(challenge: str, client_response: str, keyname: str = DEFAULT_KEYNAME) -> bool
```

Verify a client response against the expected HMAC in constant time.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`challenge` | <code>[str](#str)</code> | One-time server nonce. | *required*
`client_response` | <code>[str](#str)</code> | Client-provided hex digest. | *required*
`keyname` | <code>[str](#str)</code> | Environment variable name for the pre-shared secret. | <code>[DEFAULT_KEYNAME](#landweaver.lw_client.challenge.DEFAULT_KEYNAME)</code>

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if the response is valid, otherwise False.

#### `landweaver.lw_client.daemon_launcher`

Out-of-process daemon launcher and socket readiness probe for LandWeaver.

Provides `ensure_render_daemon()`, which ensures that a background `lw-server` render
daemon is online and accepting connections on a specified `QLocalSocket` endpoint.

Architecture & Startup Workflow:
--------------------------------
1. **Phase 1: Readiness Probe (`_can_connect`)**:
   Attaches a temporary `QLocalSocket` to `socket_name`. If the connection succeeds,
   returns immediately with `already_running=True` without spawning a new process.

2. **Phase 2: Detached Process Launch (`_launch_detached`)**:
   If no server responds, spawns the daemon binary specified by `daemon_cmd` as a detached
   session (`start_new_session=True`, `close_fds=True`, `stdin=DEVNULL`).
   stdout/stderr streams are combined and redirected into an unlinked `tempfile.TemporaryFile`
   to capture startup logs without risking pipe buffer deadlocks.

3. **Phase 3: Readiness Verification Loop (`_wait_for_ready`)**:
   Polls `_can_connect()` every `poll_interval_s` until `startup_timeout_s` is reached.
   Simultaneously checks `process.poll()` for early process crashes.
   If the daemon exits or times out, reads the captured output tail from the temporary file
   and raises `RenderDaemonError` with a detailed diagnostic report.

IPC Transport Support:
----------------------
- **Linux/macOS**: `socket_name` is typically an absolute path to a Unix domain socket
  (e.g., `/tmp/landweaver.sock`).
- **Windows**: `socket_name` is typically a named pipe identifier (e.g., `landweaver_socket`).

Usage Guide:
------------------------------
```python
try:
    result = ensure_render_daemon(
        socket_name="landweaver_socket",
        daemon_cmd=["lw-server", "--config", "config/settings.yml"],
        startup_timeout_s=12.0,
        working_dir="/path/to/project",
    )
    if result.already_running:
        print("Connected to existing daemon.")
    elif result.started:
        print(f"Launched new daemon process (PID {result.pid}).")
except RenderDaemonError as exc:
    print(f"Daemon startup failed:
{exc}")
```

**Classes:**

Name | Description
---- | -----------
[`DaemonLauncher`](#landweaver.lw_client.daemon_launcher.DaemonLauncher) | Container holding the spawned process handle and temporary log capture stream.
[`DaemonStartupResult`](#landweaver.lw_client.daemon_launcher.DaemonStartupResult) | Result container describing the operational state of the render daemon.
[`RenderDaemonError`](#landweaver.lw_client.daemon_launcher.RenderDaemonError) | Raised when the render daemon cannot be launched, fails during startup, or times out.

**Functions:**

Name | Description
---- | -----------
[`ensure_render_daemon`](#landweaver.lw_client.daemon_launcher.ensure_render_daemon) | Ensure the render daemon is running and actively accepting IPC connections.

##### `landweaver.lw_client.daemon_launcher.DaemonLauncher`

```python
DaemonLauncher(process: subprocess.Popen[bytes], output: IO[bytes]) -> None
```

Container holding the spawned process handle and temporary log capture stream.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`process`](#landweaver.lw_client.daemon_launcher.DaemonLauncher.process) | <code>[Popen](#subprocess.Popen)</code> | Active subprocess handle for the detached daemon.
[`output`](#landweaver.lw_client.daemon_launcher.DaemonLauncher.output) | <code>[IO](#typing.IO)[[bytes](#bytes)]</code> | Binary temporary file stream capturing combined stdout/stderr.

##### `landweaver.lw_client.daemon_launcher.DaemonStartupResult`

```python
DaemonStartupResult(already_running: bool, started: bool, socket_name: str, pid: int | None = None) -> None
```

Result container describing the operational state of the render daemon.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`already_running`](#landweaver.lw_client.daemon_launcher.DaemonStartupResult.already_running) | <code>[bool](#bool)</code> | True if an existing daemon instance was already accepting socket
[`started`](#landweaver.lw_client.daemon_launcher.DaemonStartupResult.started) | <code>[bool](#bool)</code> | True if this invocation successfully launched a new background daemon
[`socket_name`](#landweaver.lw_client.daemon_launcher.DaemonStartupResult.socket_name) | <code>[str](#str)</code> | Local socket name or Unix socket filesystem path probed during startup.
[`pid`](#landweaver.lw_client.daemon_launcher.DaemonStartupResult.pid) | <code>[int](#int) \| None</code> | Process ID of the newly spawned daemon, or None if an existing daemon

##### `landweaver.lw_client.daemon_launcher.RenderDaemonError`

Bases: <code>[RuntimeError](#RuntimeError)</code>

Raised when the render daemon cannot be launched, fails during startup, or times out.

##### `landweaver.lw_client.daemon_launcher.ensure_render_daemon`

```python
ensure_render_daemon(socket_name: str, daemon_cmd: Sequence[str], startup_timeout_s: float = DEFAULT_STARTUP_TIMEOUT_S, poll_interval_s: float = DEFAULT_POLL_INTERVAL_S, connect_timeout_ms: int = DEFAULT_CONNECT_TIMEOUT_MS, working_dir: str | None = None) -> DaemonStartupResult
```

Ensure the render daemon is running and actively accepting IPC connections.

First attempts a non-destructive `QLocalSocket` connection test. If an active server
responds, returns a `DaemonStartupResult` with `already_running=True`. Otherwise, spawns a
detached daemon process and blocks until the socket endpoint becomes ready or timeout occurs.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`socket_name` | <code>[str](#str)</code> | Local socket identifier (named pipe name or Unix domain socket path). | *required*
`daemon_cmd` | <code>[Sequence](#typing.Sequence)[[str](#str)]</code> | Execution command array (e.g., `["lw-server", "--config", "settings.yml"]`). | *required*
`startup_timeout_s` | <code>[float](#float)</code> | Maximum total seconds to wait for daemon socket readiness (default: | <code>[DEFAULT_STARTUP_TIMEOUT_S](#landweaver.lw_client.daemon_launcher.DEFAULT_STARTUP_TIMEOUT_S)</code>
`poll_interval_s` | <code>[float](#float)</code> | Sleep duration in seconds between readiness probe attempts (default: | <code>[DEFAULT_POLL_INTERVAL_S](#landweaver.lw_client.daemon_launcher.DEFAULT_POLL_INTERVAL_S)</code>
`connect_timeout_ms` | <code>[int](#int)</code> | Per-probe socket connection attempt timeout in milliseconds (default: | <code>[DEFAULT_CONNECT_TIMEOUT_MS](#landweaver.lw_client.daemon_launcher.DEFAULT_CONNECT_TIMEOUT_MS)</code>
`working_dir` | <code>[str](#str) \| None</code> | Optional filesystem working directory for the spawned daemon process. | <code>None</code>

**Returns:**

Name | Type | Description
---- | ---- | -----------
`DaemonStartupResult` | <code>[DaemonStartupResult](#landweaver.lw_client.daemon_launcher.DaemonStartupResult)</code> | Object indicating whether the daemon was reused or freshly started.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If `socket_name` is whitespace or `daemon_cmd` is empty.
<code>[RenderDaemonError](#landweaver.lw_client.daemon_launcher.RenderDaemonError)</code> | If the process fails to launch, exits prematurely, or fails socket

#### `landweaver.lw_client.render_client`

Asynchronous PySide6 local socket client for the LandWeaver render daemon.

Provides the `RenderClient` QObject, which manages inter-process communication (IPC)
between the LandWeaver client/GUI and the background `lw-server` render daemon via
a `QLocalSocket` transport.

**Classes:**

Name | Description
---- | -----------
[`RenderClient`](#landweaver.lw_client.render_client.RenderClient) | Qt local-socket client that manages communications with the LandWeaver render daemon.
[`RenderClientEvent`](#landweaver.lw_client.render_client.RenderClientEvent) | Semantic lifecycle events emitted by RenderClient for presentation layers.

##### `landweaver.lw_client.render_client.RenderClient`

```python
RenderClient(socket_name: str, parent: Optional[QObject] = None) -> None
```

Bases: <code>[QObject](#PySide6.QtCore.QObject)</code>

Qt local-socket client that manages communications with the LandWeaver render daemon.

Translates IPC socket events into Qt signals, allowing GUI tabs or headless scripts
to monitor rendering progress, logs, completion, and error states without blocking
the main event loop.

<details class="qt-signals" open markdown="1">
<summary>Qt Signals</summary>

status_event (Signal[RenderClientEvent]): Semantic server/render lifecycle event intended
for presentation layers such as RenderTab. The event contains no user-facing text.
progress_received (Signal[str, float, int]): Emitted with request ID, progress
percentage (0.0 to 100.0), and estimated remaining seconds (-1 if unknown).
message_event (Signal[str]): Human-readable diagnostic/log text. This is not authoritative
application status.
job_finished (Signal[bool, str]): Emitted upon job completion as `(success_flag,
output_file_path)`.
error_occurred (Signal[int, str]): Emitted on IPC or server error as `(Severity_enum_int,
formatted_error_msg)`.
connection_changed (Signal[bool]): Low-level socket transport observation. Connection
state must not be interpreted as daemon availability.

</details>

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`socket_name`](#landweaver.lw_client.render_client.RenderClient.socket_name) | <code>[str](#str)</code> | Endpoint identifier (named pipe or Unix socket file path).
[`CONNECT_TIMEOUT_MS`](#landweaver.lw_client.render_client.RenderClient.CONNECT_TIMEOUT_MS) | <code>[int](#int)</code> | Maximum time in milliseconds to wait for socket connection (
[`AUTH_TIMEOUT_MS`](#landweaver.lw_client.render_client.RenderClient.AUTH_TIMEOUT_MS) | <code>[int](#int)</code> | Reserved timeout for handshake operations (1000ms).

**Functions:**

Name | Description
---- | -----------
[`connect_to_daemon`](#landweaver.lw_client.render_client.RenderClient.connect_to_daemon) | Establish or verify a QLocalSocket connection to the daemon endpoint.
[`request_render`](#landweaver.lw_client.render_client.RenderClient.request_render) | Serialize and send a render request job over the local socket IPC.
[`request_report`](#landweaver.lw_client.render_client.RenderClient.request_report) | Submit a metadata report request without changing render job state.
[`shutdown`](#landweaver.lw_client.render_client.RenderClient.shutdown) | Safely disconnect and tear down the underlying socket connection.
[`start_render_daemon`](#landweaver.lw_client.render_client.RenderClient.start_render_daemon) | Ensure the `lw-server` daemon process is running and accepting connections.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`socket_name` | <code>[str](#str)</code> | Local server endpoint name or Unix domain socket path. | *required*
`parent` | <code>[Optional](#typing.Optional)[[QObject](#PySide6.QtCore.QObject)]</code> | Optional parent QObject for Qt memory management. | <code>None</code>

###### `landweaver.lw_client.render_client.RenderClient.connect_to_daemon`

```python
connect_to_daemon() -> bool
```

Establish or verify a QLocalSocket connection to the daemon endpoint.

Handles socket state checks:
- If already `ConnectedState`, returns True immediately.
- If `ConnectingState`, blocks up to `CONNECT_TIMEOUT_MS` waiting for connection.
- Otherwise, resets the socket and initiates a fresh `connectToServer` call.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if connected and ready for I/O; False on connection failure or empty socket name.

<details class="emits" open markdown="1">
<summary>Emits</summary>

error_occurred (int, str): Emitted with `Severity.FATAL` if socket name is empty.

</details>

###### `landweaver.lw_client.render_client.RenderClient.request_render`

```python
request_render(*, params: RenderRequest) -> bool
```

Serialize and send a render request job over the local socket IPC.

Ensures a daemon connection, increments the internal job ID, formats the payload
as newline-delimited JSON, and flushes the socket buffer.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`params` | <code>[RenderRequest](#landweaverserver.contract.protocol.RenderRequest)</code> | Validated `RenderRequest` dataclass instance containing render parameters. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if request payload bytes were successfully written and flushed; False otherwise.

<details class="emits" open markdown="1">
<summary>Emits</summary>

status_event (RenderClientEvent): Reports successful or failed request submission.
message_event (str): Diagnostic request information for logs.
error_occurred (int, str): Emitted with `Severity.CANCEL` if socket write/flush fails.

</details>

###### `landweaver.lw_client.render_client.RenderClient.request_report`

```python
request_report(*, params: ReportRequest) -> bool
```

Submit a metadata report request without changing render job state.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`params` | <code>[ReportRequest](#landweaverserver.contract.protocol.ReportRequest)</code> | Server-side render configuration identifier. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | Whether the request was written to the connected local socket.

###### `landweaver.lw_client.render_client.RenderClient.shutdown`

```python
shutdown() -> None
```

Safely disconnect and tear down the underlying socket connection.

Blocks Qt signals on the socket prior to aborting to prevent late teardown
signal emissions or runtime errors during application destruction.

###### `landweaver.lw_client.render_client.RenderClient.start_render_daemon`

```python
start_render_daemon(working_dir: str | Path | None = None, config_path: str | Path | None = None) -> bool
```

Ensure the `lw-server` daemon process is running and accepting connections.

Checks if a server is already listening on `self.socket_name`. If not, spawns
`lw-server --config <config_path>` as a background daemon process.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`working_dir` | <code>[str](#str) \| [Path](#pathlib.Path) \| None</code> | Working directory for the daemon process. Defaults to `Path.cwd()`. | <code>None</code>
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path) \| None</code> | Server configuration file path passed to `--config`. Defaults to | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if the daemon is reachable or successfully launched; False on launch/validation
<code>[bool](#bool)</code> | failure.

<details class="emits" open markdown="1">
<summary>Emits</summary>

status_event (RenderClientEvent): Reports checking, already-running, started, or
startup-failed outcomes.
message_event (str): Human-readable daemon diagnostics for logs.
error_occurred (int, str): Emitted with `Severity.CANCEL` if daemon startup fails.

</details>

##### `landweaver.lw_client.render_client.RenderClientEvent`

Bases: <code>[Enum](#enum.Enum)</code>

Semantic lifecycle events emitted by RenderClient for presentation layers.

### `landweaver.palette`

**Modules:**

Name | Description
---- | -----------
[`color_ramp`](#landweaver.palette.color_ramp) | Parser and serializer for GDAL DEM color-relief text files.
[`color_table`](#landweaver.palette.color_table) | 
[`gradient_widget`](#landweaver.palette.gradient_widget) | Shared numeric color-ramp preview with an inspected-value marker.
[`inspection_values`](#landweaver.palette.inspection_values) | Shared presentation of configured inspection results.
[`managed_color_table`](#landweaver.palette.managed_color_table) | 
[`palette_buffer`](#landweaver.palette.palette_buffer) | 
[`palette_editor`](#landweaver.palette.palette_editor) | 
[`palette_manager`](#landweaver.palette.palette_manager) | 
[`palette_selection`](#landweaver.palette.palette_selection) | Identify independently editable ramps in a LandWeaver render configuration.
[`qml_config`](#landweaver.palette.qml_config) | Read, validate, and atomically update the color palette in QGIS QML styles.
[`qml_palette_editor`](#landweaver.palette.qml_palette_editor) | Qt6 editor for QGIS categorical palettes with theme-registry IDs.
[`single_palette_editor`](#landweaver.palette.single_palette_editor) | Single-ramp editor for the LandWeaver Palette workspace.

#### `landweaver.palette.color_ramp`

Parser and serializer for GDAL DEM color-relief text files.

Provides I/O support for GDAL color ramp text files formatted as:
`<elevation/value> <red> <green> <blue> [<alpha>]`

Delimiters can be spaces, tabs, or commas. Comment lines (starting with `#`) and
no-data entries (starting with `nv`) are preserved in `misc_lines` during loading
and written at the top of the output file during saving.

Format Specifications:
- Elevation/Value: Floating-point number or integer.
- Red, Green, Blue: Integers in the range [0, 255].
- Alpha (Optional): Integer in the range [0, 255] (defaults to 255/opaque if omitted).
- Comments & No-Data: Lines beginning with `#` or `nv` are stored in `misc_lines`.

**Classes:**

Name | Description
---- | -----------
[`ColorRamp`](#landweaver.palette.color_ramp.ColorRamp) | Handles loading, parsing, sorting, and saving GDAL DEM color-relief text files.

##### `landweaver.palette.color_ramp.ColorRamp`

```python
ColorRamp() -> None
```

Handles loading, parsing, sorting, and saving GDAL DEM color-relief text files.

Maintains raw metadata/comment lines (`misc_lines`) alongside parsed color stops
sorted in ascending order by elevation.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`misc_lines`](#landweaver.palette.color_ramp.ColorRamp.misc_lines) | <code>[list](#list)[[str](#str)]</code> | Preserved comment lines (`#...`) and no-data rules (`nv...`).
[`_data`](#landweaver.palette.color_ramp.ColorRamp._data) | <code>[list](#list)[[tuple](#tuple)[[float](#float), [int](#int), [int](#int), [int](#int), [int](#int)]]</code> | Parsed color stops formatted as `(elevation, red, green, blue, alpha)`, sorted ascending by elevation.

**Functions:**

Name | Description
---- | -----------
[`load`](#landweaver.palette.color_ramp.ColorRamp.load) | Load and parse a GDAL color-relief text file.
[`save`](#landweaver.palette.color_ramp.ColorRamp.save) | Save color ramp data back to GDAL color-relief text format.

###### `landweaver.palette.color_ramp.ColorRamp.load`

```python
load(path: Path) -> None
```

Load and parse a GDAL color-relief text file.

Reads comment lines (`#`) and no-data directives (`nv`) into `misc_lines`,
parses valid color stops into `_data`, and sorts stops in ascending order by elevation.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[Path](#pathlib.Path)</code> | Path to the input GDAL color text file. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[FileNotFoundError](#FileNotFoundError)</code> | If the specified file path does not exist.
<code>[OSError](#OSError)</code> | If an error occurs reading the file.

###### `landweaver.palette.color_ramp.ColorRamp.save`

```python
save(path: Path, data: list[list[float | int]]) -> None
```

Save color ramp data back to GDAL color-relief text format.

Writes preserved metadata/comment lines (`misc_lines`) followed by
space-separated color stop rows sorted ascending by elevation.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[Path](#pathlib.Path)</code> | Target file path to write. | *required*
`data` | <code>[list](#list)[[list](#list)[[float](#float) \| [int](#int)]]</code> | List of color stop rows formatted as `[elevation, r, g, b, a]`. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[OSError](#OSError)</code> | If an error occurs writing the file.

#### `landweaver.palette.color_table`

**Classes:**

Name | Description
---- | -----------
[`ClickableLabel`](#landweaver.palette.color_table.ClickableLabel) | QLabel that emits a clicked signal.
[`ColorTableHeader`](#landweaver.palette.color_table.ColorTableHeader) | Header widget for the color table editor.
[`ColorTableWidget`](#landweaver.palette.color_table.ColorTableWidget) | Table showing managed palette colors and diagnostics.
[`HsvShiftDialog`](#landweaver.palette.color_table.HsvShiftDialog) | Dialog for shifting hue, saturation, and value for a palette column.
[`ZZManagedColorTable`](#landweaver.palette.color_table.ZZManagedColorTable) | Composite widget bundling the grouped header with the color table.

**Functions:**

Name | Description
---- | -----------
[`format_hsv_percent`](#landweaver.palette.color_table.format_hsv_percent) | Converts 0-255 scale to a 0-100 percentage string.

##### `landweaver.palette.color_table.ClickableLabel`

Bases: <code>[QLabel](#PySide6.QtWidgets.QLabel)</code>

QLabel that emits a clicked signal.

**Functions:**

Name | Description
---- | -----------
[`mousePressEvent`](#landweaver.palette.color_table.ClickableLabel.mousePressEvent) | Emit clicked on left mouse press.

###### `landweaver.palette.color_table.ClickableLabel.mousePressEvent`

```python
mousePressEvent(event: QMouseEvent) -> None
```

Emit clicked on left mouse press.

##### `landweaver.palette.color_table.ColorTableHeader`

```python
ColorTableHeader(labels, parent = None)
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Header widget for the color table editor.

##### `landweaver.palette.color_table.ColorTableWidget`

```python
ColorTableWidget(manager: BlendedPaletteManager, parent = None)
```

Bases: <code>[QTableWidget](#PySide6.QtWidgets.QTableWidget)</code>

Table showing managed palette colors and diagnostics.

**Functions:**

Name | Description
---- | -----------
[`palette_rows_height`](#landweaver.palette.color_table.ColorTableWidget.palette_rows_height) | Return the exact height of the color rows in logical pixels.
[`refresh`](#landweaver.palette.color_table.ColorTableWidget.refresh) | Rebuild the table rows from the current manager data.
[`shift_palette_column`](#landweaver.palette.color_table.ColorTableWidget.shift_palette_column) | Open the shift dialog for an editable palette column.
[`update_live_mixes`](#landweaver.palette.color_table.ColorTableWidget.update_live_mixes) | Update blend outputs without rebuilding the table.

###### `landweaver.palette.color_table.ColorTableWidget.palette_rows_height`

```python
palette_rows_height() -> int
```

Return the exact height of the color rows in logical pixels.

###### `landweaver.palette.color_table.ColorTableWidget.refresh`

```python
refresh()
```

Rebuild the table rows from the current manager data.

###### `landweaver.palette.color_table.ColorTableWidget.shift_palette_column`

```python
shift_palette_column(col_idx: int) -> None
```

Open the shift dialog for an editable palette column.

###### `landweaver.palette.color_table.ColorTableWidget.update_live_mixes`

```python
update_live_mixes()
```

Update blend outputs without rebuilding the table.

##### `landweaver.palette.color_table.HsvShiftDialog`

```python
HsvShiftDialog(title: str, parent = None)
```

Bases: <code>[QDialog](#PySide6.QtWidgets.QDialog)</code>

Dialog for shifting hue, saturation, and value for a palette column.

**Functions:**

Name | Description
---- | -----------
[`get_values`](#landweaver.palette.color_table.HsvShiftDialog.get_values) | Return hue, saturation, and value shifts.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`title` | <code>[str](#str)</code> | Dialog title suffix identifying the target column. | *required*
`parent` |  | Optional parent widget. | <code>None</code>

###### `landweaver.palette.color_table.HsvShiftDialog.get_values`

```python
get_values() -> tuple[int, int, int]
```

Return hue, saturation, and value shifts.

**Returns:**

Type | Description
---- | -----------
<code>[tuple](#tuple)[[int](#int), [int](#int), [int](#int)]</code> | Tuple of hue degrees, saturation percent points, and value percent points.

##### `landweaver.palette.color_table.ZZManagedColorTable`

```python
ZZManagedColorTable(manager, table_labels, parent = None)
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Composite widget bundling the grouped header with the color table.

##### `landweaver.palette.color_table.format_hsv_percent`

```python
format_hsv_percent(val_0_255)
```

Converts 0-255 scale to a 0-100 percentage string.

#### `landweaver.palette.gradient_widget`

Shared numeric color-ramp preview with an inspected-value marker.

**Classes:**

Name | Description
---- | -----------
[`BlendedGradientWidget`](#landweaver.palette.gradient_widget.BlendedGradientWidget) | Display the manager's current blended palette.
[`RampGradientWidget`](#landweaver.palette.gradient_widget.RampGradientWidget) | Display a continuous ramp on a linear numeric axis.

##### `landweaver.palette.gradient_widget.BlendedGradientWidget`

```python
BlendedGradientWidget(manager, height_hint = 264)
```

Bases: <code>[RampGradientWidget](#landweaver.palette.gradient_widget.RampGradientWidget)</code>

Display the manager's current blended palette.

##### `landweaver.palette.gradient_widget.RampGradientWidget`

```python
RampGradientWidget(parent = None)
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Display a continuous ramp on a linear numeric axis.

**Functions:**

Name | Description
---- | -----------
[`set_buffer`](#landweaver.palette.gradient_widget.RampGradientWidget.set_buffer) | Set the editable ramp and its display height.
[`set_inspected_value`](#landweaver.palette.gradient_widget.RampGradientWidget.set_inspected_value) | Update the marker without altering the ramp.
[`set_preview_height`](#landweaver.palette.gradient_widget.RampGradientWidget.set_preview_height) | Match the palette table height.

###### `landweaver.palette.gradient_widget.RampGradientWidget.set_buffer`

```python
set_buffer(buffer, row_count: int, row_height: int = 24) -> None
```

Set the editable ramp and its display height.

###### `landweaver.palette.gradient_widget.RampGradientWidget.set_inspected_value`

```python
set_inspected_value(value: float | None) -> None
```

Update the marker without altering the ramp.

###### `landweaver.palette.gradient_widget.RampGradientWidget.set_preview_height`

```python
set_preview_height(height: int) -> None
```

Match the palette table height.

#### `landweaver.palette.inspection_values`

Shared presentation of configured inspection results.

**Classes:**

Name | Description
---- | -----------
[`InspectionValuesWidget`](#landweaver.palette.inspection_values.InspectionValuesWidget) | Display configured raw and mapped values, plus the current ramp color.

**Functions:**

Name | Description
---- | -----------
[`ramp_inspection_value`](#landweaver.palette.inspection_values.ramp_inspection_value) | Return the raw input for ramps explicitly backed by the same raw source.

##### `landweaver.palette.inspection_values.InspectionValuesWidget`

```python
InspectionValuesWidget(specs, parent = None, *, show_sampled: bool = False)
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Display configured raw and mapped values, plus the current ramp color.

**Functions:**

Name | Description
---- | -----------
[`apply_results`](#landweaver.palette.inspection_values.InspectionValuesWidget.apply_results) | Display values in configuration order.
[`set_color`](#landweaver.palette.inspection_values.InspectionValuesWidget.set_color) | Update the calculated palette color without changing the sample.
[`set_sampled_color`](#landweaver.palette.inspection_values.InspectionValuesWidget.set_sampled_color) | Set the fixed sampled display color for the current inspection.

###### `landweaver.palette.inspection_values.InspectionValuesWidget.apply_results`

```python
apply_results(results)
```

Display values in configuration order.

###### `landweaver.palette.inspection_values.InspectionValuesWidget.set_color`

```python
set_color(rgba)
```

Update the calculated palette color without changing the sample.

###### `landweaver.palette.inspection_values.InspectionValuesWidget.set_sampled_color`

```python
set_sampled_color(rgb)
```

Set the fixed sampled display color for the current inspection.

##### `landweaver.palette.inspection_values.ramp_inspection_value`

```python
ramp_inspection_value(config, ramp_refs, results)
```

Return the raw input for ramps explicitly backed by the same raw source.

Ambiguous or unavailable bindings produce no marker. Never infer an
elevation from a factor name or use a normalized value as a ramp coordinate.

#### `landweaver.palette.managed_color_table`

**Classes:**

Name | Description
---- | -----------
[`ClickableHeaderLabel`](#landweaver.palette.managed_color_table.ClickableHeaderLabel) | Clickable header label used for interactive edit columns.
[`DiagnosticsHeaderPanel`](#landweaver.palette.managed_color_table.DiagnosticsHeaderPanel) | Header panel for saturation and brightness diagnostic columns.
[`EditHeaderPanel`](#landweaver.palette.managed_color_table.EditHeaderPanel) | Header panel for editable source palette columns.
[`GroupedColorTableHeader`](#landweaver.palette.managed_color_table.GroupedColorTableHeader) | Composite grouped header for the managed color table.
[`HeaderSectionWidths`](#landweaver.palette.managed_color_table.HeaderSectionWidths) | Logical table-column groupings for the composite header.
[`ManagedColorTable`](#landweaver.palette.managed_color_table.ManagedColorTable) | Composite widget bundling the grouped header with the managed color table.
[`MixHeaderPanel`](#landweaver.palette.managed_color_table.MixHeaderPanel) | Header panel for the mix/output columns.

##### `landweaver.palette.managed_color_table.ClickableHeaderLabel`

Bases: <code>[QLabel](#PySide6.QtWidgets.QLabel)</code>

Clickable header label used for interactive edit columns.

**Functions:**

Name | Description
---- | -----------
[`mousePressEvent`](#landweaver.palette.managed_color_table.ClickableHeaderLabel.mousePressEvent) | Emit ``clicked`` on left-button press.

###### `landweaver.palette.managed_color_table.ClickableHeaderLabel.mousePressEvent`

```python
mousePressEvent(event: QMouseEvent) -> None
```

Emit ``clicked`` on left-button press.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`event` | <code>[QMouseEvent](#PySide6.QtGui.QMouseEvent)</code> | Mouse press event. | *required*

##### `landweaver.palette.managed_color_table.DiagnosticsHeaderPanel`

```python
DiagnosticsHeaderPanel(labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None
```

Bases: <code>[_HeaderPanelBase](#landweaver.palette.managed_color_table._HeaderPanelBase)</code>

Header panel for saturation and brightness diagnostic columns.

##### `landweaver.palette.managed_color_table.EditHeaderPanel`

```python
EditHeaderPanel(labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None
```

Bases: <code>[_HeaderPanelBase](#landweaver.palette.managed_color_table._HeaderPanelBase)</code>

Header panel for editable source palette columns.

##### `landweaver.palette.managed_color_table.GroupedColorTableHeader`

```python
GroupedColorTableHeader(labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Composite grouped header for the managed color table.

**Functions:**

Name | Description
---- | -----------
[`set_column_stretches`](#landweaver.palette.managed_color_table.GroupedColorTableHeader.set_column_stretches) | Backward-compatible wrapper for width synchronization.
[`sync_from_table`](#landweaver.palette.managed_color_table.GroupedColorTableHeader.sync_from_table) | Position each group at the exact physical table-column boundary.

###### `landweaver.palette.managed_color_table.GroupedColorTableHeader.set_column_stretches`

```python
set_column_stretches(table) -> None
```

Backward-compatible wrapper for width synchronization.

###### `landweaver.palette.managed_color_table.GroupedColorTableHeader.sync_from_table`

```python
sync_from_table(table) -> None
```

Position each group at the exact physical table-column boundary.

##### `landweaver.palette.managed_color_table.HeaderSectionWidths`

```python
HeaderSectionWidths(elev: tuple[int, ...] = (0,), mix: tuple[int, ...] = (1, 2, 3), spacer_1: tuple[int, ...] = (4,), edit: tuple[int, ...] = (5, 6, 7, 8), spacer_2: tuple[int, ...] = (9,)) -> None
```

Logical table-column groupings for the composite header.

##### `landweaver.palette.managed_color_table.ManagedColorTable`

```python
ManagedColorTable(manager: BlendedPaletteManager, table_labels: dict[str, dict[str, str]], parent = None) -> None
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Composite widget bundling the grouped header with the managed color table.

This widget keeps the header and table visually synchronized while exposing
a small proxy API used by the surrounding editor code.

**Functions:**

Name | Description
---- | -----------
[`cellWidget`](#landweaver.palette.managed_color_table.ManagedColorTable.cellWidget) | Return the widget at the specified table cell.
[`clear_selection_tracking`](#landweaver.palette.managed_color_table.ManagedColorTable.clear_selection_tracking) | Clear last-edited selection tracking in the internal table.
[`currentRow`](#landweaver.palette.managed_color_table.ManagedColorTable.currentRow) | Return the current selected row index.
[`get_elev_at_row`](#landweaver.palette.managed_color_table.ManagedColorTable.get_elev_at_row) | Return the elevation value at a given row.
[`refresh`](#landweaver.palette.managed_color_table.ManagedColorTable.refresh) | Refresh the table contents and re-sync header widths.
[`resizeEvent`](#landweaver.palette.managed_color_table.ManagedColorTable.resizeEvent) | Reapply exact header positions after Qt distributes column widths.
[`rowCount`](#landweaver.palette.managed_color_table.ManagedColorTable.rowCount) | Return the total number of rows in the table.
[`update_live_mixes`](#landweaver.palette.managed_color_table.ManagedColorTable.update_live_mixes) | Update mix/output cells without rebuilding the full table.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`header`](#landweaver.palette.managed_color_table.ManagedColorTable.header) | <code>[GroupedColorTableHeader](#landweaver.palette.managed_color_table.GroupedColorTableHeader)</code> | Expose the grouped header widget when direct access is needed.
[`header_height`](#landweaver.palette.managed_color_table.ManagedColorTable.header_height) | <code>[int](#int)</code> | Return grouped header height for aligning the gradient preview.
[`palette_rows_height`](#landweaver.palette.managed_color_table.ManagedColorTable.palette_rows_height) | <code>[int](#int)</code> | Return swatch-row height for aligning the gradient preview.
[`table`](#landweaver.palette.managed_color_table.ManagedColorTable.table) | <code>[ColorTableWidget](#landweaver.palette.color_table.ColorTableWidget)</code> | Expose the internal table widget when direct access is needed.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`manager` | <code>[BlendedPaletteManager](#landweaver.palette.palette_manager.BlendedPaletteManager)</code> | Palette manager backing the table. | *required*
`table_labels` | <code>[dict](#dict)[[str](#str), [dict](#dict)[[str](#str), [str](#str)]]</code> | External header labels, for example::<br>{     "range1": {"low": "Arid", "high": "Humid"},     "range2": {"low": "Base", "high": "Forest"}, } | *required*
`parent` |  | Optional parent widget. | <code>None</code>

###### `landweaver.palette.managed_color_table.ManagedColorTable.header`

```python
header: GroupedColorTableHeader
```

Expose the grouped header widget when direct access is needed.

**Returns:**

Type | Description
---- | -----------
<code>[GroupedColorTableHeader](#landweaver.palette.managed_color_table.GroupedColorTableHeader)</code> | Internal ``GroupedColorTableHeader`` instance.

###### `landweaver.palette.managed_color_table.ManagedColorTable.header_height`

```python
header_height: int
```

Return grouped header height for aligning the gradient preview.

###### `landweaver.palette.managed_color_table.ManagedColorTable.palette_rows_height`

```python
palette_rows_height: int
```

Return swatch-row height for aligning the gradient preview.

###### `landweaver.palette.managed_color_table.ManagedColorTable.table`

```python
table: ColorTableWidget
```

Expose the internal table widget when direct access is needed.

**Returns:**

Type | Description
---- | -----------
<code>[ColorTableWidget](#landweaver.palette.color_table.ColorTableWidget)</code> | Internal ``ColorTableWidget`` instance.

###### `landweaver.palette.managed_color_table.ManagedColorTable.cellWidget`

```python
cellWidget(row: int, col: int)
```

Return the widget at the specified table cell.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`row` | <code>[int](#int)</code> | Table row index. | *required*
`col` | <code>[int](#int)</code> | Table column index. | *required*

**Returns:**

Type | Description
---- | -----------
 | The cell widget, or ``None`` if no widget is present.

###### `landweaver.palette.managed_color_table.ManagedColorTable.clear_selection_tracking`

```python
clear_selection_tracking() -> None
```

Clear last-edited selection tracking in the internal table.

This prevents refresh logic from attempting to re-highlight a row that
may have been deleted or otherwise changed.

###### `landweaver.palette.managed_color_table.ManagedColorTable.currentRow`

```python
currentRow() -> int
```

Return the current selected row index.

**Returns:**

Type | Description
---- | -----------
<code>[int](#int)</code> | Current row index.

###### `landweaver.palette.managed_color_table.ManagedColorTable.get_elev_at_row`

```python
get_elev_at_row(row: int) -> float
```

Return the elevation value at a given row.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`row` | <code>[int](#int)</code> | Table row index. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[float](#float)</code> | Elevation value.

###### `landweaver.palette.managed_color_table.ManagedColorTable.refresh`

```python
refresh() -> None
```

Refresh the table contents and re-sync header widths.

###### `landweaver.palette.managed_color_table.ManagedColorTable.resizeEvent`

```python
resizeEvent(event) -> None
```

Reapply exact header positions after Qt distributes column widths.

###### `landweaver.palette.managed_color_table.ManagedColorTable.rowCount`

```python
rowCount() -> int
```

Return the total number of rows in the table.

**Returns:**

Type | Description
---- | -----------
<code>[int](#int)</code> | Row count.

###### `landweaver.palette.managed_color_table.ManagedColorTable.update_live_mixes`

```python
update_live_mixes() -> None
```

Update mix/output cells without rebuilding the full table.

##### `landweaver.palette.managed_color_table.MixHeaderPanel`

```python
MixHeaderPanel(labels: dict[str, dict[str, str]], parent: QWidget | None = None) -> None
```

Bases: <code>[_HeaderPanelBase](#landweaver.palette.managed_color_table._HeaderPanelBase)</code>

Header panel for the mix/output columns.

#### `landweaver.palette.palette_buffer`

**Classes:**

Name | Description
---- | -----------
[`PaletteBuffer`](#landweaver.palette.palette_buffer.PaletteBuffer) | Manage data for a single GDAL color-relief file.

##### `landweaver.palette.palette_buffer.PaletteBuffer`

```python
PaletteBuffer(name: str)
```

Manage data for a single GDAL color-relief file.

This class stores explicit palette stops and provides:
- exact stop access
- interpolated sampling between stops
- mutation helpers for adding, updating, deleting, and transforming stops

**Functions:**

Name | Description
---- | -----------
[`apply_hsv_shift`](#landweaver.palette.palette_buffer.PaletteBuffer.apply_hsv_shift) | Apply an HSV shift to all explicit palette stops.
[`delete_stop`](#landweaver.palette.palette_buffer.PaletteBuffer.delete_stop) | Delete an explicit stop.
[`get_color_at`](#landweaver.palette.palette_buffer.PaletteBuffer.get_color_at) | Sample the palette at an elevation using linear interpolation.
[`get_exact_color_at`](#landweaver.palette.palette_buffer.PaletteBuffer.get_exact_color_at) | Return the exact stored stop color at an elevation.
[`has_stop`](#landweaver.palette.palette_buffer.PaletteBuffer.has_stop) | Return whether an explicit stop exists at an elevation.
[`iter_stops`](#landweaver.palette.palette_buffer.PaletteBuffer.iter_stops) | Iterate explicit palette stops.
[`load_from_config`](#landweaver.palette.palette_buffer.PaletteBuffer.load_from_config) | Populate buffer from a ColorConfig instance.
[`update_or_add_stop`](#landweaver.palette.palette_buffer.PaletteBuffer.update_or_add_stop) | Update an existing stop or insert a new one.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`elevations`](#landweaver.palette.palette_buffer.PaletteBuffer.elevations) | <code>[List](#typing.List)[[float](#float)]</code> | Return explicit stop elevations.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`name` | <code>[str](#str)</code> | Human-readable buffer name. | *required*

###### `landweaver.palette.palette_buffer.PaletteBuffer.elevations`

```python
elevations: List[float]
```

Return explicit stop elevations.

###### `landweaver.palette.palette_buffer.PaletteBuffer.apply_hsv_shift`

```python
apply_hsv_shift(hue_shift_deg: int = 0, sat_shift_pct: int = 0, val_shift_pct: int = 0) -> None
```

Apply an HSV shift to all explicit palette stops.

Hue wraps in degrees. Saturation and value shifts are interpreted as
percentage-point adjustments and clamped before conversion back into
Qt's 0..255 HSV channel scale.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`hue_shift_deg` | <code>[int](#int)</code> | Hue delta in degrees. | <code>0</code>
`sat_shift_pct` | <code>[int](#int)</code> | Saturation delta in percentage points. | <code>0</code>
`val_shift_pct` | <code>[int](#int)</code> | Value delta in percentage points. | <code>0</code>

###### `landweaver.palette.palette_buffer.PaletteBuffer.delete_stop`

```python
delete_stop(elev: float) -> None
```

Delete an explicit stop.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`elev` | <code>[float](#float)</code> | Elevation to delete. | *required*

###### `landweaver.palette.palette_buffer.PaletteBuffer.get_color_at`

```python
get_color_at(target_elev: float) -> Tuple[int, int, int, int]
```

Sample the palette at an elevation using linear interpolation.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`target_elev` | <code>[float](#float)</code> | Elevation to sample. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[Tuple](#typing.Tuple)[[int](#int), [int](#int), [int](#int), [int](#int)]</code> | Interpolated RGBA tuple.

###### `landweaver.palette.palette_buffer.PaletteBuffer.get_exact_color_at`

```python
get_exact_color_at(elev: float) -> Tuple[int, int, int, int] | None
```

Return the exact stored stop color at an elevation.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`elev` | <code>[float](#float)</code> | Elevation to look up. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[Tuple](#typing.Tuple)[[int](#int), [int](#int), [int](#int), [int](#int)] \| None</code> | Exact RGBA tuple if found, otherwise None.

###### `landweaver.palette.palette_buffer.PaletteBuffer.has_stop`

```python
has_stop(elev: float) -> bool
```

Return whether an explicit stop exists at an elevation.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`elev` | <code>[float](#float)</code> | Elevation to test. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if an explicit stop exists.

###### `landweaver.palette.palette_buffer.PaletteBuffer.iter_stops`

```python
iter_stops() -> Iterator[Tuple[float, Tuple[int, int, int, int]]]
```

Iterate explicit palette stops.

**Yields:**

Type | Description
---- | -----------
<code>[Tuple](#typing.Tuple)[[float](#float), [Tuple](#typing.Tuple)[[int](#int), [int](#int), [int](#int), [int](#int)]]</code> | Tuples of ``(elevation, (r, g, b, a))`` for each explicit stop.

###### `landweaver.palette.palette_buffer.PaletteBuffer.load_from_config`

```python
load_from_config(color_config, path: Path) -> None
```

Populate buffer from a ColorConfig instance.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`color_config` |  | Loaded color configuration object. | *required*
`path` | <code>[Path](#pathlib.Path)</code> | Source file path. | *required*

###### `landweaver.palette.palette_buffer.PaletteBuffer.update_or_add_stop`

```python
update_or_add_stop(elev: float, r: int, g: int, b: int, a: int) -> None
```

Update an existing stop or insert a new one.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`elev` | <code>[float](#float)</code> | Elevation of the stop. | *required*
`r` | <code>[int](#int)</code> | Red channel. | *required*
`g` | <code>[int](#int)</code> | Green channel. | *required*
`b` | <code>[int](#int)</code> | Blue channel. | *required*
`a` | <code>[int](#int)</code> | Alpha channel. | *required*

#### `landweaver.palette.palette_editor`

**Classes:**

Name | Description
---- | -----------
[`BlendedPaletteEditorWidget`](#landweaver.palette.palette_editor.BlendedPaletteEditorWidget) | 

##### `landweaver.palette.palette_editor.BlendedPaletteEditorWidget`

```python
BlendedPaletteEditorWidget(manager: BlendedPaletteManager, *, pipeline_path: str | Path | None = None)
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

**Functions:**

Name | Description
---- | -----------
[`apply_inspection_results`](#landweaver.palette.palette_editor.BlendedPaletteEditorWidget.apply_inspection_results) | Display inspection values and set the blend sliders from factor results.
[`on_inspect`](#landweaver.palette.palette_editor.BlendedPaletteEditorWidget.on_inspect) | Inspect the manually entered point and apply the returned values.
[`on_save`](#landweaver.palette.palette_editor.BlendedPaletteEditorWidget.on_save) | Save every modified palette managed by this editor.
[`refresh_ui`](#landweaver.palette.palette_editor.BlendedPaletteEditorWidget.refresh_ui) | Called by MainWindow after loading files.

###### `landweaver.palette.palette_editor.BlendedPaletteEditorWidget.apply_inspection_results`

```python
apply_inspection_results(results: dict, *, latitude: float | None = None, longitude: float | None = None, sampled_rgb: tuple[int, int, int] | None = None) -> None
```

Display inspection values and set the blend sliders from factor results.

###### `landweaver.palette.palette_editor.BlendedPaletteEditorWidget.on_inspect`

```python
on_inspect(x_3857: float, y_3857: float) -> None
```

Inspect the manually entered point and apply the returned values.

###### `landweaver.palette.palette_editor.BlendedPaletteEditorWidget.on_save`

```python
on_save() -> None
```

Save every modified palette managed by this editor.

###### `landweaver.palette.palette_editor.BlendedPaletteEditorWidget.refresh_ui`

```python
refresh_ui()
```

Called by MainWindow after loading files.

#### `landweaver.palette.palette_manager`

**Classes:**

Name | Description
---- | -----------
[`BlendedPaletteManager`](#landweaver.palette.palette_manager.BlendedPaletteManager) | Manage four color palettes and visualize their two-factor blend.
[`PaletteBinding`](#landweaver.palette.palette_manager.PaletteBinding) | Connect a manager buffer slot to a configured ramp.
[`PaletteManagerBase`](#landweaver.palette.palette_manager.PaletteManagerBase) | Shared palette-manager lifecycle.
[`PaletteRepository`](#landweaver.palette.palette_manager.PaletteRepository) | Shared file access for palette managers.
[`SinglePaletteManager`](#landweaver.palette.palette_manager.SinglePaletteManager) | Manage one editable palette.

##### `landweaver.palette.palette_manager.BlendedPaletteManager`

```python
BlendedPaletteManager(config_mgr: RenderConfig)
```

Bases: <code>[PaletteManagerBase](#landweaver.palette.palette_manager.PaletteManagerBase)</code>

Manage four color palettes and visualize their two-factor blend.

The ``blend_editor`` section of render.yml is application metadata for the
Blend workspace and point inspection. It names the palette files and the
two blend axes; it does not define the server's compositing pipeline.
Adjust the two sliders to explore intermediate colors, or inspect a map
location to populate the configured factor controls from sampled values.

<details class="configuration" open markdown="1">
<summary>Configuration</summary>

type:
    Blend editor layout. Must be ``four_way_blend`` for the supported
    two-axis, four-palette editor.
factors:
    Mapping of exactly two named blend axes, in YAML order. Each axis
    defines distinct ``low`` and ``high`` endpoint labels. The first
    axis groups the palettes; the second selects within each group.
low:
    Nonempty label for the low endpoint of this blend axis. Must
    differ from ``high`` and match a key in the palette mapping.
high:
    Nonempty label for the high endpoint of this blend axis. Must
    differ from ``low`` and match a key in the palette mapping.
palettes:
    Two-by-two mapping of four palette file references. Outer keys
    match the first axis endpoints and inner keys match the second
    axis endpoints. Each leaf names a color ramp under ``files``.
inspect:
    Mapping of named raster inspection entries. Each entry identifies
    a source and factor to inspect and may bind the result to a blend
    axis through ``controls``. The palette manager accepts omission;
    point inspection requires at least one entry.
controls:
    Optional name of a blend axis declared in ``blend_editor.factors``.
    The inspected factor value updates that axis's slider. At most one
    inspection entry may control each axis. Omit to inspect a value
    without controlling a blend slider.

</details>

**Functions:**

Name | Description
---- | -----------
[`calculate_row`](#landweaver.palette.palette_manager.BlendedPaletteManager.calculate_row) | Calculate source and blended colors for one elevation.
[`format_label`](#landweaver.palette.palette_manager.BlendedPaletteManager.format_label) | Convert a configured identifier to a display label.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`config_path`](#landweaver.palette.palette_manager.BlendedPaletteManager.config_path) | <code>[Path](#pathlib.Path)</code> | Return the active render configuration path.
[`table_labels`](#landweaver.palette.palette_manager.BlendedPaletteManager.table_labels) | <code>[dict](#dict)[[str](#str), [dict](#dict)[[str](#str), [str](#str)]]</code> | Return configured endpoint labels for the blended color table.

###### `landweaver.palette.palette_manager.BlendedPaletteManager.config_path`

```python
config_path: Path
```

Return the active render configuration path.

###### `landweaver.palette.palette_manager.BlendedPaletteManager.table_labels`

```python
table_labels: dict[str, dict[str, str]]
```

Return configured endpoint labels for the blended color table.

###### `landweaver.palette.palette_manager.BlendedPaletteManager.calculate_row`

```python
calculate_row(elev: float) -> dict
```

Calculate source and blended colors for one elevation.

###### `landweaver.palette.palette_manager.BlendedPaletteManager.format_label`

```python
format_label(value: str) -> str
```

Convert a configured identifier to a display label.

##### `landweaver.palette.palette_manager.PaletteBinding`

```python
PaletteBinding(ramp_ref: str, used_by: str) -> None
```

Connect a manager buffer slot to a configured ramp.

##### `landweaver.palette.palette_manager.PaletteManagerBase`

```python
PaletteManagerBase(config_mgr: RenderConfig)
```

Bases: <code>[ABC](#abc.ABC)</code>

Shared palette-manager lifecycle.

**Functions:**

Name | Description
---- | -----------
[`get_master_elevations`](#landweaver.palette.palette_manager.PaletteManagerBase.get_master_elevations) | Return the sorted union of elevations across managed palettes.
[`reload_palette_files`](#landweaver.palette.palette_manager.PaletteManagerBase.reload_palette_files) | Reload managed palettes from the current configuration.
[`save_all_palettes`](#landweaver.palette.palette_manager.PaletteManagerBase.save_all_palettes) | Save every modified managed palette.
[`save_palette_files`](#landweaver.palette.palette_manager.PaletteManagerBase.save_palette_files) | Save every modified managed palette.
[`start`](#landweaver.palette.palette_manager.PaletteManagerBase.start) | Resolve and load all palettes required by this manager.
[`sync_elevation_change`](#landweaver.palette.palette_manager.PaletteManagerBase.sync_elevation_change) | Change an elevation across every palette managed together.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`is_dirty`](#landweaver.palette.palette_manager.PaletteManagerBase.is_dirty) | <code>[bool](#bool)</code> | Return True when any managed palette has unsaved changes.

###### `landweaver.palette.palette_manager.PaletteManagerBase.is_dirty`

```python
is_dirty: bool
```

Return True when any managed palette has unsaved changes.

###### `landweaver.palette.palette_manager.PaletteManagerBase.get_master_elevations`

```python
get_master_elevations() -> list[float]
```

Return the sorted union of elevations across managed palettes.

###### `landweaver.palette.palette_manager.PaletteManagerBase.reload_palette_files`

```python
reload_palette_files() -> str
```

Reload managed palettes from the current configuration.

###### `landweaver.palette.palette_manager.PaletteManagerBase.save_all_palettes`

```python
save_all_palettes() -> None
```

Save every modified managed palette.

###### `landweaver.palette.palette_manager.PaletteManagerBase.save_palette_files`

```python
save_palette_files() -> str
```

Save every modified managed palette.

###### `landweaver.palette.palette_manager.PaletteManagerBase.start`

```python
start() -> None
```

Resolve and load all palettes required by this manager.

###### `landweaver.palette.palette_manager.PaletteManagerBase.sync_elevation_change`

```python
sync_elevation_change(old_elev: float, new_elev: float) -> None
```

Change an elevation across every palette managed together.

##### `landweaver.palette.palette_manager.PaletteRepository`

```python
PaletteRepository(config_mgr: RenderConfig)
```

Shared file access for palette managers.

**Functions:**

Name | Description
---- | -----------
[`format_label`](#landweaver.palette.palette_manager.PaletteRepository.format_label) | Convert a configuration identifier to a display label.
[`load_buffer`](#landweaver.palette.palette_manager.PaletteRepository.load_buffer) | Load one ramp file into a new PaletteBuffer.
[`reload_buffer`](#landweaver.palette.palette_manager.PaletteRepository.reload_buffer) | Reload one existing buffer from disk.
[`resolve_ramp`](#landweaver.palette.palette_manager.PaletteRepository.resolve_ramp) | Resolve and validate one configured ramp file.
[`save_buffer`](#landweaver.palette.palette_manager.PaletteRepository.save_buffer) | Save one dirty PaletteBuffer.

###### `landweaver.palette.palette_manager.PaletteRepository.format_label`

```python
format_label(value: str) -> str
```

Convert a configuration identifier to a display label.

###### `landweaver.palette.palette_manager.PaletteRepository.load_buffer`

```python
load_buffer(ramp_ref: str, path: Path) -> PaletteBuffer
```

Load one ramp file into a new PaletteBuffer.

###### `landweaver.palette.palette_manager.PaletteRepository.reload_buffer`

```python
reload_buffer(buffer: PaletteBuffer, path: Path) -> None
```

Reload one existing buffer from disk.

###### `landweaver.palette.palette_manager.PaletteRepository.resolve_ramp`

```python
resolve_ramp(ramp_ref: str, *, used_by: str) -> Path
```

Resolve and validate one configured ramp file.

###### `landweaver.palette.palette_manager.PaletteRepository.save_buffer`

```python
save_buffer(buffer: PaletteBuffer, *, buffer_key: str) -> bool
```

Save one dirty PaletteBuffer.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True when the buffer was saved.

##### `landweaver.palette.palette_manager.SinglePaletteManager`

```python
SinglePaletteManager(config_mgr: RenderConfig, ramp_ref: str, *, used_by: str = 'palette_editor')
```

Bases: <code>[PaletteManagerBase](#landweaver.palette.palette_manager.PaletteManagerBase)</code>

Manage one editable palette.

**Functions:**

Name | Description
---- | -----------
[`calculate_row`](#landweaver.palette.palette_manager.SinglePaletteManager.calculate_row) | Return the palette color at one elevation.
[`select_palette`](#landweaver.palette.palette_manager.SinglePaletteManager.select_palette) | Select and load another configured palette.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`buffer`](#landweaver.palette.palette_manager.SinglePaletteManager.buffer) | <code>[PaletteBuffer](#landweaver.palette.palette_buffer.PaletteBuffer)</code> | Return the single managed palette buffer.
[`label`](#landweaver.palette.palette_manager.SinglePaletteManager.label) | <code>[str](#str)</code> | Return the display label for the selected palette.

###### `landweaver.palette.palette_manager.SinglePaletteManager.buffer`

```python
buffer: PaletteBuffer
```

Return the single managed palette buffer.

###### `landweaver.palette.palette_manager.SinglePaletteManager.label`

```python
label: str
```

Return the display label for the selected palette.

###### `landweaver.palette.palette_manager.SinglePaletteManager.calculate_row`

```python
calculate_row(elev: float) -> dict
```

Return the palette color at one elevation.

###### `landweaver.palette.palette_manager.SinglePaletteManager.select_palette`

```python
select_palette(ramp_ref: str, *, used_by: str | None = None) -> None
```

Select and load another configured palette.

#### `landweaver.palette.palette_selection`

Identify independently editable ramps in a LandWeaver render configuration.

Blend-managed ramps share a common elevation grid and must be edited through
Blend rather than the single-ramp editor.

**Functions:**

Name | Description
---- | -----------
[`available_single_palettes`](#landweaver.palette.palette_selection.available_single_palettes) | Return color-ramp references not managed by the Blend editor.

##### `landweaver.palette.palette_selection.available_single_palettes`

```python
available_single_palettes(surfaces: Mapping[str, Any], files: Mapping[str, Any], blend_editor: Mapping[str, Any] | None) -> list[str]
```

Return color-ramp references not managed by the Blend editor.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`surfaces` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)]</code> | Render configuration's surface definitions. | *required*
`files` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)]</code> | Logical-file registry. | *required*
`blend_editor` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [Any](#typing.Any)] \| None</code> | Optional Blend editor configuration. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[list](#list)[[str](#str)]</code> | Sorted, unique references to separately editable color ramps.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If Blend palette declarations are malformed. In this case the caller must not offer any potentially shared ramps for editing.

#### `landweaver.palette.qml_config`

Read, validate, and atomically update the color palette in QGIS QML styles.

The category registry is supplied by the caller; this module does not depend on
GeoRasterTools, YAML, Qt, or LandWeaver.

**Classes:**

Name | Description
---- | -----------
[`PaletteEntry`](#landweaver.palette.qml_config.PaletteEntry) | A single QML palette entry, in its original file order.
[`QmlPalette`](#landweaver.palette.qml_config.QmlPalette) | Manage only the ``colorPalette`` element of an existing QGIS QML file.

##### `landweaver.palette.qml_config.PaletteEntry`

```python
PaletteEntry(label: str, value: str, color_hex: str, alpha: int) -> None
```

A single QML palette entry, in its original file order.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`label`](#landweaver.palette.qml_config.PaletteEntry.label) | <code>[str](#str)</code> | Class name (matched exactly against the YAML class registry).
[`value`](#landweaver.palette.qml_config.PaletteEntry.value) | <code>[str](#str)</code> | Decimal class ID stored as a string in QML.
[`color_hex`](#landweaver.palette.qml_config.PaletteEntry.color_hex) | <code>[str](#str)</code> | RGB color, in ``#RRGGBB`` form.
[`alpha`](#landweaver.palette.qml_config.PaletteEntry.alpha) | <code>[int](#int)</code> | Opacity from 0 to 255.

##### `landweaver.palette.qml_config.QmlPalette`

```python
QmlPalette(qml_path: Path) -> None
```

Manage only the ``colorPalette`` element of an existing QGIS QML file.

**Functions:**

Name | Description
---- | -----------
[`add_missing_classes`](#landweaver.palette.qml_config.QmlPalette.add_missing_classes) | Append palette entries for YAML classes absent from the palette.
[`load`](#landweaver.palette.qml_config.QmlPalette.load) | Parse palette entries without altering the rest of the QML document.
[`set_entry`](#landweaver.palette.qml_config.QmlPalette.set_entry) | Replace one entry by stable file-order index.
[`synchronize`](#landweaver.palette.qml_config.QmlPalette.synchronize) | Resolve all QML IDs from YAML; do not mutate on validation failure.
[`synchronized_entries`](#landweaver.palette.qml_config.QmlPalette.synchronized_entries) | Return a fully validated palette with IDs derived from YAML.
[`update_color`](#landweaver.palette.qml_config.QmlPalette.update_color) | Update the color of one uniquely named palette entry.
[`update_color_at`](#landweaver.palette.qml_config.QmlPalette.update_color_at) | Change color without depending on potentially edited class names.
[`update_values`](#landweaver.palette.qml_config.QmlPalette.update_values) | Legacy API for changing IDs; ThemeTab must use :meth:`synchronize`.
[`value_for_label`](#landweaver.palette.qml_config.QmlPalette.value_for_label) | Return the stored numeric ID for a named entry.
[`write`](#landweaver.palette.qml_config.QmlPalette.write) | Atomically replace the QML file after fully formatting palette entries.

###### `landweaver.palette.qml_config.QmlPalette.add_missing_classes`

```python
add_missing_classes(categories: Mapping[str, int]) -> int
```

Append palette entries for YAML classes absent from the palette.

Newly created classes use black/opaque as an explicit placeholder.
Existing entries, including their colors and order, are preserved.

###### `landweaver.palette.qml_config.QmlPalette.load`

```python
load() -> None
```

Parse palette entries without altering the rest of the QML document.

###### `landweaver.palette.qml_config.QmlPalette.set_entry`

```python
set_entry(index: int, entry: PaletteEntry) -> None
```

Replace one entry by stable file-order index.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`index` | <code>[int](#int)</code> | Entry's file-order index. | *required*
`entry` | <code>[PaletteEntry](#landweaver.palette.qml_config.PaletteEntry)</code> | New entry, including any staged label or color changes. | *required*

###### `landweaver.palette.qml_config.QmlPalette.synchronize`

```python
synchronize(categories: Mapping[str, int]) -> None
```

Resolve all QML IDs from YAML; do not mutate on validation failure.

###### `landweaver.palette.qml_config.QmlPalette.synchronized_entries`

```python
synchronized_entries(entries: Sequence[PaletteEntry], categories: Mapping[str, int]) -> list[PaletteEntry]
```

Return a fully validated palette with IDs derived from YAML.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`entries` | <code>[Sequence](#collections.abc.Sequence)[[PaletteEntry](#landweaver.palette.qml_config.PaletteEntry)]</code> | Staged palette entries in original QML file order. | *required*
`categories` | <code>[Mapping](#collections.abc.Mapping)[[str](#str), [int](#int)]</code> | Validated YAML class name-to-ID mapping. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[list](#list)[[PaletteEntry](#landweaver.palette.qml_config.PaletteEntry)]</code> | New entries with canonical IDs, without changing ``entries``.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If names, coverage, colors, or IDs are invalid.

###### `landweaver.palette.qml_config.QmlPalette.update_color`

```python
update_color(*, label: str, color_hex: str, alpha: int) -> None
```

Update the color of one uniquely named palette entry.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`label` | <code>[str](#str)</code> | Existing palette label. | *required*
`color_hex` | <code>[str](#str)</code> | RGB hexadecimal color. | *required*
`alpha` | <code>[int](#int)</code> | Opacity from 0 to 255. | *required*

###### `landweaver.palette.qml_config.QmlPalette.update_color_at`

```python
update_color_at(index: int, *, color_hex: str, alpha: int) -> None
```

Change color without depending on potentially edited class names.

###### `landweaver.palette.qml_config.QmlPalette.update_values`

```python
update_values(values: dict[str, str]) -> None
```

Legacy API for changing IDs; ThemeTab must use :meth:`synchronize`.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If an ID is malformed or duplicated.
<code>[KeyError](#KeyError)</code> | If a supplied label does not exist.

###### `landweaver.palette.qml_config.QmlPalette.value_for_label`

```python
value_for_label(label: str) -> int
```

Return the stored numeric ID for a named entry.

###### `landweaver.palette.qml_config.QmlPalette.write`

```python
write(out_path: Path | None = None, *, entries: Sequence[PaletteEntry] | None = None) -> None
```

Atomically replace the QML file after fully formatting palette entries.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`out_path` | <code>[Path](#pathlib.Path) \| None</code> | Optional alternative output destination. | <code>None</code>
`entries` | <code>[Sequence](#collections.abc.Sequence)[[PaletteEntry](#landweaver.palette.qml_config.PaletteEntry)] \| None</code> | Optional fully validated staged entries; committed in memory only after the file write succeeds. | <code>None</code>

**Raises:**

Type | Description
---- | -----------
<code>[RuntimeError](#RuntimeError)</code> | If the palette has not been loaded.
<code>[OSError](#OSError)</code> | If the atomic replacement fails.

#### `landweaver.palette.qml_palette_editor`

Qt6 editor for QGIS categorical palettes with theme-registry IDs.

**Classes:**

Name | Description
---- | -----------
[`QmlPaletteEditorWidget`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget) | Edit QML labels, colors, and alpha with class IDs resolved from the theme registry.

##### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget`

```python
QmlPaletteEditorWidget(max_columns: int | None = None, config_mgr: RenderConfig | None = None, *, qml_path: str | Path | None = None, category_values_provider: CategoryProvider | None = None, ensure_yaml_saved: YamlSaveCallback | None = None) -> None
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Edit QML labels, colors, and alpha with class IDs resolved from the theme registry.

The widget never reads classification files itself. ThemeTab supplies two callbacks:
``ensure_yaml_saved`` handles the source editor's save-if-dirty flow, and
``category_values_provider`` returns validated authoritative categories from the configured theme registry.
Existing callers may still pass ``max_columns, config_mgr`` positionally;
``max_columns`` is ignored by the new vertical layout.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`max_columns` | <code>[int](#int) \| None</code> | Deprecated horizontal-grid column count. | <code>None</code>
`config_mgr` | <code>[RenderConfig](#landweaverserver.render.render_config.RenderConfig) \| None</code> | Resolver for the ``theme_qml`` configuration file. | <code>None</code>
`qml_path` | <code>[str](#str) \| [Path](#pathlib.Path) \| None</code> | Explicit QML path for standalone use or tests. | <code>None</code>
`category_values_provider` | <code>[CategoryProvider](#landweaver.palette.qml_palette_editor.CategoryProvider) \| None</code> | Return validated class-name-to-ID mapping. | <code>None</code>
`ensure_yaml_saved` | <code>[YamlSaveCallback](#landweaver.palette.qml_palette_editor.YamlSaveCallback) \| None</code> | Return False if source save/validation was canceled. | <code>None</code>

**Functions:**

Name | Description
---- | -----------
[`add_missing_classes`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.add_missing_classes) | Append missing theme-registry classes with explicit placeholder colors.
[`discard_changes`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.discard_changes) | Reload persisted palette data and discard staged edits without prompting.
[`on_load`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.on_load) | Load the existing QML palette without discarding it on load failure.
[`on_save`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.on_save) | Save source YAML first; resolve all QML labels/IDs; atomically save QML.
[`refresh_category_values`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.refresh_category_values) | Refresh displayed IDs after theme-registry changes without losing palette edits.
[`set_yaml_callbacks`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.set_yaml_callbacks) | Connect ThemeTab's existing theme-registry validation/save infrastructure.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`is_dirty`](#landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.is_dirty) | <code>[bool](#bool)</code> | Whether palette edits remain unsaved.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.is_dirty`

```python
is_dirty: bool
```

Whether palette edits remain unsaved.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.add_missing_classes`

```python
add_missing_classes() -> None
```

Append missing theme-registry classes with explicit placeholder colors.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.discard_changes`

```python
discard_changes() -> bool
```

Reload persisted palette data and discard staged edits without prompting.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if the saved palette was restored; False if loading failed.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.on_load`

```python
on_load() -> None
```

Load the existing QML palette without discarding it on load failure.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.on_save`

```python
on_save() -> bool
```

Save source YAML first; resolve all QML labels/IDs; atomically save QML.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True if clean or saved, False if validation/save failed or canceled.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.refresh_category_values`

```python
refresh_category_values() -> bool
```

Refresh displayed IDs after theme-registry changes without losing palette edits.

###### `landweaver.palette.qml_palette_editor.QmlPaletteEditorWidget.set_yaml_callbacks`

```python
set_yaml_callbacks(*, category_values_provider: CategoryProvider, ensure_yaml_saved: YamlSaveCallback) -> None
```

Connect ThemeTab's existing theme-registry validation/save infrastructure.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`category_values_provider` | <code>[CategoryProvider](#landweaver.palette.qml_palette_editor.CategoryProvider)</code> | Return authoritative class IDs. | *required*
`ensure_yaml_saved` | <code>[YamlSaveCallback](#landweaver.palette.qml_palette_editor.YamlSaveCallback)</code> | Confirm or save pending source edits. | *required*

#### `landweaver.palette.single_palette_editor`

Single-ramp editor for the LandWeaver Palette workspace.

The editor uses :class:`SinglePaletteManager` and the same palette-buffer
operations as the Blend editor. Rendering and editing stay independent of the
render configuration's YAML editor.

**Classes:**

Name | Description
---- | -----------
[`SinglePaletteEditor`](#landweaver.palette.single_palette_editor.SinglePaletteEditor) | Edit a configured GDAL color ramp, with a synchronized gradient.

##### `landweaver.palette.single_palette_editor.SinglePaletteEditor`

```python
SinglePaletteEditor(config_mgr: object, parent: QWidget | None = None) -> None
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Edit a configured GDAL color ramp, with a synchronized gradient.

**Functions:**

Name | Description
---- | -----------
[`apply_inspection_results`](#landweaver.palette.single_palette_editor.SinglePaletteEditor.apply_inspection_results) | Display the shared inspection without changing selected palette.
[`refresh_from_disk`](#landweaver.palette.single_palette_editor.SinglePaletteEditor.refresh_from_disk) | Reload the selected palette when returning from another workspace.
[`save`](#landweaver.palette.single_palette_editor.SinglePaletteEditor.save) | Save only the selected palette, leaving other palettes untouched.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`is_dirty`](#landweaver.palette.single_palette_editor.SinglePaletteEditor.is_dirty) | <code>[bool](#bool)</code> | Whether the active ramp contains unsaved edits.

###### `landweaver.palette.single_palette_editor.SinglePaletteEditor.is_dirty`

```python
is_dirty: bool
```

Whether the active ramp contains unsaved edits.

###### `landweaver.palette.single_palette_editor.SinglePaletteEditor.apply_inspection_results`

```python
apply_inspection_results(results: dict) -> None
```

Display the shared inspection without changing selected palette.

###### `landweaver.palette.single_palette_editor.SinglePaletteEditor.refresh_from_disk`

```python
refresh_from_disk() -> bool
```

Reload the selected palette when returning from another workspace.

###### `landweaver.palette.single_palette_editor.SinglePaletteEditor.save`

```python
save() -> bool
```

Save only the selected palette, leaving other palettes untouched.

### `landweaver.workspace`

**Modules:**

Name | Description
---- | -----------
[`blend_tab`](#landweaver.workspace.blend_tab) | 
[`build_preview_tab`](#landweaver.workspace.build_preview_tab) | LandWeaver-specific preview actions on the shared LiteBuild workspace.
[`noise_tab`](#landweaver.workspace.noise_tab) | Read-only LandWeaver noise-profile preview workspace.
[`palette_tab`](#landweaver.workspace.palette_tab) | LandWeaver palette workspace: elevation ramps and thematic QML palette.
[`palette_tab copy`](#landweaver.workspace.palette_tab copy) | 
[`photo_finish_settings_panel`](#landweaver.workspace.photo_finish_settings_panel) | GeoFramework configuration editor for Photo Finish settings.
[`render_report_html`](#landweaver.workspace.render_report_html) | Render a LandWeaver JSON render report as standalone HTML.
[`render_settings_panel`](#landweaver.workspace.render_settings_panel) | Render-settings YAML editor panel.
[`render_tab`](#landweaver.workspace.render_tab) | 
[`theme_settings_panel`](#landweaver.workspace.theme_settings_panel) | Edit thematic classification YAML using GeoFramework's shared contract.
[`theme_tab`](#landweaver.workspace.theme_tab) | Theme workspace: source-specific YAML plus source-independent palette.
[`trace_tab`](#landweaver.workspace.trace_tab) | Read-only configuration and actual Pixel Trace results.

#### `landweaver.workspace.blend_tab`

**Classes:**

Name | Description
---- | -----------
[`BlendPaletteTab`](#landweaver.workspace.blend_tab.BlendPaletteTab) | 

##### `landweaver.workspace.blend_tab.BlendPaletteTab`

```python
BlendPaletteTab(config_mgr: RenderConfig, parent: QWidget | None = None, *, pipeline_path: str | Path | None = None) -> None
```

Bases: <code>[WorkspaceTab](#geo_framework.workspace_tab.WorkspaceTab)</code>

**Functions:**

Name | Description
---- | -----------
[`apply_inspection`](#landweaver.workspace.blend_tab.BlendPaletteTab.apply_inspection) | Apply a Render inspection to the blended-palette editor.
[`showEvent`](#landweaver.workspace.blend_tab.BlendPaletteTab.showEvent) | Refresh clean palette buffers after edits in the Palette workspace.

###### `landweaver.workspace.blend_tab.BlendPaletteTab.apply_inspection`

```python
apply_inspection(inspection: object) -> None
```

Apply a Render inspection to the blended-palette editor.

###### `landweaver.workspace.blend_tab.BlendPaletteTab.showEvent`

```python
showEvent(event: object) -> None
```

Refresh clean palette buffers after edits in the Palette workspace.

#### `landweaver.workspace.build_preview_tab`

LandWeaver-specific preview actions on the shared LiteBuild workspace.

**Classes:**

Name | Description
---- | -----------
[`BuildPreviewTab`](#landweaver.workspace.build_preview_tab.BuildPreviewTab) | Add geographic preview execution without changing the build engine.

##### `landweaver.workspace.build_preview_tab.BuildPreviewTab`

Bases: <code>[BuildTab](#geo_framework.litebuild_tab.litebuild_tab.BuildTab)</code>

Add geographic preview execution without changing the build engine.

**Functions:**

Name | Description
---- | -----------
[`init_ui`](#landweaver.workspace.build_preview_tab.BuildPreviewTab.init_ui) | Add fixed-size preview controls and target output presentation.
[`refresh_preview_focus`](#landweaver.workspace.build_preview_tab.BuildPreviewTab.refresh_preview_focus) | Refresh committed project bookmarks without silently changing focus.
[`run_preview`](#landweaver.workspace.build_preview_tab.BuildPreviewTab.run_preview) | Prepare and launch the explicit saved PROJECT.TARGET_STEP.
[`showEvent`](#landweaver.workspace.build_preview_tab.BuildPreviewTab.showEvent) | Refresh external bookmark edits when returning to Build.

###### `landweaver.workspace.build_preview_tab.BuildPreviewTab.init_ui`

```python
init_ui() -> None
```

Add fixed-size preview controls and target output presentation.

###### `landweaver.workspace.build_preview_tab.BuildPreviewTab.refresh_preview_focus`

```python
refresh_preview_focus(*_args) -> None
```

Refresh committed project bookmarks without silently changing focus.

###### `landweaver.workspace.build_preview_tab.BuildPreviewTab.run_preview`

```python
run_preview() -> None
```

Prepare and launch the explicit saved PROJECT.TARGET_STEP.

###### `landweaver.workspace.build_preview_tab.BuildPreviewTab.showEvent`

```python
showEvent(event) -> None
```

Refresh external bookmark edits when returning to Build.

#### `landweaver.workspace.noise_tab`

Read-only LandWeaver noise-profile preview workspace.

Profiles are loaded from the saved render configuration. The exact production
noise generator runs in a worker thread, without the render daemon or shared
memory; the resulting image is shown in the Render tab's ImageArea widget.

**Classes:**

Name | Description
---- | -----------
[`NoiseCacheEntry`](#landweaver.workspace.noise_tab.NoiseCacheEntry) | Retain a temporary raster and the exact parameters used to generate it.
[`NoiseGenerationWorker`](#landweaver.workspace.noise_tab.NoiseGenerationWorker) | Generate one production noise field without blocking the Qt event loop.
[`NoiseTab`](#landweaver.workspace.noise_tab.NoiseTab) | Display production noise profiles from the saved LandWeaver render YAML.

**Functions:**

Name | Description
---- | -----------
[`write_noise_preview`](#landweaver.workspace.noise_tab.write_noise_preview) | Write a native-resolution display raster for the shared image viewer.

##### `landweaver.workspace.noise_tab.NoiseCacheEntry`

```python
NoiseCacheEntry(params: NoiseParams, path: Path) -> None
```

Retain a temporary raster and the exact parameters used to generate it.

##### `landweaver.workspace.noise_tab.NoiseGenerationWorker`

```python
NoiseGenerationWorker(params: NoiseParams, parent: QWidget | None = None) -> None
```

Bases: <code>[QThread](#PySide6.QtCore.QThread)</code>

Generate one production noise field without blocking the Qt event loop.

**Functions:**

Name | Description
---- | -----------
[`run`](#landweaver.workspace.noise_tab.NoiseGenerationWorker.run) | Generate and deliver the field, reporting failures via Qt signals.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`params` | <code>[NoiseParams](#landweaverserver.render.noise_library.NoiseParams)</code> | Parameters used to generate the production noise field. | *required*
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget) \| None</code> | Qt parent for lifetime management. | <code>None</code>

###### `landweaver.workspace.noise_tab.NoiseGenerationWorker.run`

```python
run() -> None
```

Generate and deliver the field, reporting failures via Qt signals.

##### `landweaver.workspace.noise_tab.NoiseTab`

```python
NoiseTab(config_path: str | Path, *, console_service: ConsoleService | None = None, status_service: StatusService | None = None, parent: QWidget | None = None) -> None
```

Bases: <code>[WorkspaceTab](#geo_framework.workspace_tab.WorkspaceTab)</code>

Display production noise profiles from the saved LandWeaver render YAML.

This tab intentionally offers no YAML editor. The Render tab remains the
sole configuration editor, and the noise profiles reload on tab activation.

**Functions:**

Name | Description
---- | -----------
[`has_unsaved_changes`](#landweaver.workspace.noise_tab.NoiseTab.has_unsaved_changes) | Report that a preview-only tab never contains unsaved settings.
[`refresh_profiles`](#landweaver.workspace.noise_tab.NoiseTab.refresh_profiles) | Read and validate the latest saved render YAML and noise profiles.
[`save_if_dirty`](#landweaver.workspace.noise_tab.NoiseTab.save_if_dirty) | Satisfy GeoMainWindow's workspace lifecycle protocol.
[`showEvent`](#landweaver.workspace.noise_tab.NoiseTab.showEvent) | Reload the saved file on activation, preserving the selected name.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Path to the saved ``render.yml``. | *required*
`console_service` | <code>[ConsoleService](#geo_framework.status_service.ConsoleService) \| None</code> | Optional shared application console. | <code>None</code>
`status_service` | <code>[StatusService](#geo_framework.status_service.StatusService) \| None</code> | Optional shared application status publisher. | <code>None</code>
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget) \| None</code> | Optional Qt parent widget. | <code>None</code>

###### `landweaver.workspace.noise_tab.NoiseTab.has_unsaved_changes`

```python
has_unsaved_changes() -> bool
```

Report that a preview-only tab never contains unsaved settings.

###### `landweaver.workspace.noise_tab.NoiseTab.refresh_profiles`

```python
refresh_profiles() -> bool
```

Read and validate the latest saved render YAML and noise profiles.

###### `landweaver.workspace.noise_tab.NoiseTab.save_if_dirty`

```python
save_if_dirty() -> bool
```

Satisfy GeoMainWindow's workspace lifecycle protocol.

###### `landweaver.workspace.noise_tab.NoiseTab.showEvent`

```python
showEvent(event) -> None
```

Reload the saved file on activation, preserving the selected name.

##### `landweaver.workspace.noise_tab.write_noise_preview`

```python
write_noise_preview(noise: np.ndarray, path: Path) -> None
```

Write a native-resolution display raster for the shared image viewer.

The fixed [-0.5, +0.5] display interval preserves contrast differences
between profiles. RGB bands contain identical grayscale values; the
raster uses local pixel coordinates, not a geographic CRS.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`noise` | <code>[ndarray](#numpy.ndarray)</code> | Finite, nonempty two-dimensional production noise field. | *required*
`path` | <code>[Path](#pathlib.Path)</code> | Destination TIFF in the tab's private temporary directory. | *required*

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the noise array is invalid.
<code>[RasterioError](#rasterio.errors.RasterioError)</code> | If the preview cannot be written.

#### `landweaver.workspace.palette_tab`

LandWeaver palette workspace: elevation ramps and thematic QML palette.

**Classes:**

Name | Description
---- | -----------
[`PaletteSectionPanel`](#landweaver.workspace.palette_tab.PaletteSectionPanel) | Host a palette editor using the standard GeoFramework section header.
[`PaletteTab`](#landweaver.workspace.palette_tab.PaletteTab) | Provide a selected hypsometric ramp and the existing thematic editor.

##### `landweaver.workspace.palette_tab.PaletteSectionPanel`

```python
PaletteSectionPanel(title: str, editor: QWidget, parent: QWidget | None = None) -> None
```

Bases: <code>[CollapsiblePanel](#geo_framework.collapsible_panel.CollapsiblePanel)</code>

Host a palette editor using the standard GeoFramework section header.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`title` | <code>[str](#str)</code> | Text displayed in the collapsible section header. | *required*
`editor` | <code>[QWidget](#PySide6.QtWidgets.QWidget)</code> | Existing palette editor widget. | *required*
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget) \| None</code> | Parent widget. | <code>None</code>

##### `landweaver.workspace.palette_tab.PaletteTab`

```python
PaletteTab(config_mgr: RenderConfig, parent: QWidget | None = None) -> None
```

Bases: <code>[WorkspaceTab](#geo_framework.workspace_tab.WorkspaceTab)</code>

Provide a selected hypsometric ramp and the existing thematic editor.

**Functions:**

Name | Description
---- | -----------
[`apply_inspection`](#landweaver.workspace.palette_tab.PaletteTab.apply_inspection) | Receive the same sampled values as the Blend workspace.
[`has_unsaved_changes`](#landweaver.workspace.palette_tab.PaletteTab.has_unsaved_changes) | Report unsaved changes in  editable palette.
[`save_if_dirty`](#landweaver.workspace.palette_tab.PaletteTab.save_if_dirty) | Persist every dirty palette before GeoMainWindow allows navigation.
[`showEvent`](#landweaver.workspace.palette_tab.PaletteTab.showEvent) | Refresh clean ramp data when returning from the Blend workspace.

###### `landweaver.workspace.palette_tab.PaletteTab.apply_inspection`

```python
apply_inspection(inspection: object) -> None
```

Receive the same sampled values as the Blend workspace.

###### `landweaver.workspace.palette_tab.PaletteTab.has_unsaved_changes`

```python
has_unsaved_changes() -> bool
```

Report unsaved changes in  editable palette.

###### `landweaver.workspace.palette_tab.PaletteTab.save_if_dirty`

```python
save_if_dirty() -> bool
```

Persist every dirty palette before GeoMainWindow allows navigation.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | ``True`` if all pending changes were saved; ``False`` if none
<code>[bool](#bool)</code> | were pending. A failed save raises to block tab navigation.

###### `landweaver.workspace.palette_tab.PaletteTab.showEvent`

```python
showEvent(event: object) -> None
```

Refresh clean ramp data when returning from the Blend workspace.

#### `landweaver.workspace.palette_tab copy`

**Classes:**

Name | Description
---- | -----------
[`RoundedPanel`](#landweaver.workspace.palette_tab copy.RoundedPanel) | Rounded dark-theme panel with a subtle light-gray outline.

##### `landweaver.workspace.palette_tab copy.RoundedPanel`

```python
RoundedPanel(title: str, content: QWidget, parent: QWidget | None = None) -> None
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Rounded dark-theme panel with a subtle light-gray outline.

#### `landweaver.workspace.photo_finish_settings_panel`

GeoFramework configuration editor for Photo Finish settings.

The panel uses the standard YAML editor, history, validation, and recovery
behaviors. Photographic display adjustments are implemented by the raster viewer.

**Classes:**

Name | Description
---- | -----------
[`PhotoFinishSettingsPanel`](#landweaver.workspace.photo_finish_settings_panel.PhotoFinishSettingsPanel) | Edit photo_finish.yml through the standard GeoFramework YAML editor.

**Functions:**

Name | Description
---- | -----------
[`ensure_photo_finish_config`](#landweaver.workspace.photo_finish_settings_panel.ensure_photo_finish_config) | Create a neutral Photo Finish configuration only when absent.
[`read_photo_finish_config`](#landweaver.workspace.photo_finish_settings_panel.read_photo_finish_config) | Read saved Photo Finish settings using the editor's schema and reader.

##### `landweaver.workspace.photo_finish_settings_panel.PhotoFinishSettingsPanel`

```python
PhotoFinishSettingsPanel(config_path: str | Path, config_error: Exception | None = None, parent: QWidget | None = None) -> None
```

Bases: <code>[YamlSettingsPanelBase](#geo_framework.yaml_util.yaml_settings_panel_base.YamlSettingsPanelBase)</code>

Edit photo_finish.yml through the standard GeoFramework YAML editor.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Existing Photo Finish YAML file. | *required*
`config_error` | <code>[Exception](#Exception) \| None</code> | Optional pre-discovered configuration problem. | <code>None</code>
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget) \| None</code> | Parent QWidget. | <code>None</code>

##### `landweaver.workspace.photo_finish_settings_panel.ensure_photo_finish_config`

```python
ensure_photo_finish_config(path: str | Path) -> Path
```

Create a neutral Photo Finish configuration only when absent.

Never overwrite an existing file, even when its YAML is invalid: the
generic editor must offer its normal recovery experience.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Target configuration path in the render configuration directory. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[Path](#pathlib.Path)</code> | Resolved configuration path.

**Raises:**

Type | Description
---- | -----------
<code>[OSError](#OSError)</code> | If the file cannot be created or accessed.

##### `landweaver.workspace.photo_finish_settings_panel.read_photo_finish_config`

```python
read_photo_finish_config(path: str | Path) -> dict
```

Read saved Photo Finish settings using the editor's schema and reader.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Configuration file to validate. | *required*

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)</code> | Validated configuration mapping.

#### `landweaver.workspace.render_report_html`

Render a LandWeaver JSON render report as standalone HTML.

The server owns execution order and dependency relationships. This presenter
formats only the supplied JSON and never consults rendering configuration,
source registries, or runtime config. Optional help comes from the existing
GeoFramework documentation provider.

**Functions:**

Name | Description
---- | -----------
[`generate_render_html`](#landweaver.workspace.render_report_html.generate_render_html) | Generate a self-contained readable render report from server JSON.

##### `landweaver.workspace.render_report_html.generate_render_html`

```python
generate_render_html(report_json: Mapping[str, Any], documentation_provider: Any = None) -> str
```

Generate a self-contained readable render report from server JSON.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`report_json` | <code>[Mapping](#typing.Mapping)[[str](#str), [Any](#typing.Any)]</code> | The v1 ``landweaver_render`` report received from the server. | *required*
`documentation_provider` | <code>[Any](#typing.Any)</code> | Optional GeoFramework catalog lookup for Step 7. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[str](#str)</code> | Complete HTML document, including a Mermaid-enhanced graph and a full
<code>[str](#str)</code> | readable textual fallback.

**Raises:**

Type | Description
---- | -----------
<code>[TypeError](#TypeError)</code> | If the report is not a mapping.
<code>[ValueError](#ValueError)</code> | If the report is not a supported v1 structural report or the version is unsupported.

#### `landweaver.workspace.render_settings_panel`

Render-settings YAML editor panel.

**Classes:**

Name | Description
---- | -----------
[`RenderSettingsPanel`](#landweaver.workspace.render_settings_panel.RenderSettingsPanel) | Edit the LandWeaver render configuration.

##### `landweaver.workspace.render_settings_panel.RenderSettingsPanel`

```python
RenderSettingsPanel(config_path, config_error, orchestrator: Optional[object] = None, parent: Optional[QWidget] = None) -> None
```

Bases: <code>[YamlSettingsPanelBase](#geo_framework.yaml_util.yaml_settings_panel_base.YamlSettingsPanelBase)</code>

Edit the LandWeaver render configuration.

Generic YAML editing behavior is provided by ``YamlSettingsPanelBase``.
This panel owns render-specific validation, section labels, and
orchestrator synchronization.

#### `landweaver.workspace.render_tab`

**Classes:**

Name | Description
---- | -----------
[`RenderTab`](#landweaver.workspace.render_tab.RenderTab) | Tab for editting settings, rendering and previewing  TIFF rasters.

**Functions:**

Name | Description
---- | -----------
[`add_labeled_field`](#landweaver.workspace.render_tab.add_labeled_field) | Add a label + field pair to a horizontal layout.
[`augment_render_error`](#landweaver.workspace.render_tab.augment_render_error) | Add user guidance to known Render Server errors.
[`fit_combo_contents`](#landweaver.workspace.render_tab.fit_combo_contents) | Reserve width for item text and decoration in the control and popup.

##### `landweaver.workspace.render_tab.RenderTab`

```python
RenderTab(config_path, config_error = None, *, render_enabled: bool = True, orchestrator: Optional[object] = None, parent: Optional[QWidget] = None, console_service: ConsoleService | None = None, status_service: StatusService | None = None, preview_output_directory: str | Path | None = None, pipeline_path: str | Path | None = None) -> None
```

Bases: <code>[ConfigWorkspaceTab](#geo_framework.config_workspace_tab.ConfigWorkspaceTab)</code>

Tab for editting settings, rendering and previewing  TIFF rasters.

**Functions:**

Name | Description
---- | -----------
[`bind_ui_preferences`](#landweaver.workspace.render_tab.RenderTab.bind_ui_preferences) | Bind workspace preferences and restore the last project profile.
[`create_action_panel`](#landweaver.workspace.render_tab.RenderTab.create_action_panel) | Create the combined render and preview control panel.
[`create_image_panel`](#landweaver.workspace.render_tab.RenderTab.create_image_panel) | Create the image preview panel.
[`enable_rendering`](#landweaver.workspace.render_tab.RenderTab.enable_rendering) | Activate Edit + Render mode when required dependencies are available.
[`has_unsaved_changes`](#landweaver.workspace.render_tab.RenderTab.has_unsaved_changes) | Include edits from either configuration in the tab-leave contract.
[`on_render_done`](#landweaver.workspace.render_tab.RenderTab.on_render_done) | Schedule loading of the rendered TIFF after the UI can repaint.
[`on_trace_clicked`](#landweaver.workspace.render_tab.RenderTab.on_trace_clicked) | Submit a preview carrying the selected geographic trace target.
[`save_if_dirty`](#landweaver.workspace.render_tab.RenderTab.save_if_dirty) | Resolve unsaved changes in both configurations before rendering/leaving.
[`set_external_config_error`](#landweaver.workspace.render_tab.RenderTab.set_external_config_error) | Display an error discovered during application startup.
[`set_target_profiles`](#landweaver.workspace.render_tab.RenderTab.set_target_profiles) | Provide TargetProfiles and activate rendering when possible.
[`start_render`](#landweaver.workspace.render_tab.RenderTab.start_render) | Send a render request to the daemon and track its display state.

**Attributes:**

Name | Type | Description
---- | ---- | -----------
[`render_active`](#landweaver.workspace.render_tab.RenderTab.render_active) | <code>[bool](#bool)</code> | Return whether the workspace is operating in Edit + Render mode.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` |  | Render configuration file. | *required*
`config_error` |  | Optional configuration error discovered during startup. | <code>None</code>
`render_enabled` | <code>[bool](#bool)</code> | Whether this workspace may activate rendering. | <code>True</code>
`orchestrator` | <code>[Optional](#typing.Optional)[[object](#object)]</code> | Optional UI orchestrator used by RenderSettingsPanel. | <code>None</code>
`parent` | <code>[Optional](#typing.Optional)[[QWidget](#PySide6.QtWidgets.QWidget)]</code> | Optional parent widget. | <code>None</code>

###### `landweaver.workspace.render_tab.RenderTab.render_active`

```python
render_active: bool
```

Return whether the workspace is operating in Edit + Render mode.

###### `landweaver.workspace.render_tab.RenderTab.bind_ui_preferences`

```python
bind_ui_preferences(settings: QSettings, key: str) -> None
```

Bind workspace preferences and restore the last project profile.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`settings` | <code>[QSettings](#PySide6.QtCore.QSettings)</code> | Application-owned preference store. | *required*
`key` | <code>[str](#str)</code> | Stable workspace preference namespace. | *required*

###### `landweaver.workspace.render_tab.RenderTab.create_action_panel`

```python
create_action_panel() -> CollapsiblePanel
```

Create the combined render and preview control panel.

###### `landweaver.workspace.render_tab.RenderTab.create_image_panel`

```python
create_image_panel() -> CollapsiblePanel
```

Create the image preview panel.

###### `landweaver.workspace.render_tab.RenderTab.enable_rendering`

```python
enable_rendering(profiles: list[str], groups: list[str]) -> bool
```

Activate Edit + Render mode when required dependencies are available.

Rendering requires a valid render configuration, rendering to be enabled,
and TargetProfiles containing at least one region.

**Returns:**

Type | Description
---- | -----------
<code>[bool](#bool)</code> | True when Edit + Render mode is active.

###### `landweaver.workspace.render_tab.RenderTab.has_unsaved_changes`

```python
has_unsaved_changes() -> bool
```

Include edits from either configuration in the tab-leave contract.

###### `landweaver.workspace.render_tab.RenderTab.on_render_done`

```python
on_render_done(output) -> None
```

Schedule loading of the rendered TIFF after the UI can repaint.

###### `landweaver.workspace.render_tab.RenderTab.on_trace_clicked`

```python
on_trace_clicked() -> None
```

Submit a preview carrying the selected geographic trace target.

###### `landweaver.workspace.render_tab.RenderTab.save_if_dirty`

```python
save_if_dirty() -> bool
```

Resolve unsaved changes in both configurations before rendering/leaving.

###### `landweaver.workspace.render_tab.RenderTab.set_external_config_error`

```python
set_external_config_error(error: ConfigError) -> None
```

Display an error discovered during application startup.

###### `landweaver.workspace.render_tab.RenderTab.set_target_profiles`

```python
set_target_profiles(profiles: list[str], groups: list[str]) -> None
```

Provide TargetProfiles and activate rendering when possible.

TargetProfiles are required for rendering because every render request
requires a region. Supplying them transitions a valid, render-enabled
workspace from Edit Only to Edit + Render mode.

###### `landweaver.workspace.render_tab.RenderTab.start_render`

```python
start_render(params: RenderRequest, image_state: ImageState) -> None
```

Send a render request to the daemon and track its display state.

##### `landweaver.workspace.render_tab.add_labeled_field`

```python
add_labeled_field(parent_layout: QHBoxLayout, label_text: str, widget: QWidget) -> None
```

Add a label + field pair to a horizontal layout.

##### `landweaver.workspace.render_tab.augment_render_error`

```python
augment_render_error(error_message: str) -> str
```

Add user guidance to known Render Server errors.

##### `landweaver.workspace.render_tab.fit_combo_contents`

```python
fit_combo_contents(combo: QComboBox) -> None
```

Reserve width for item text and decoration in the control and popup.

Call after populating or replacing items so saved marker names and region
names determine the required width.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`combo` | <code>[QComboBox](#PySide6.QtWidgets.QComboBox)</code> | Combo box whose items have been populated. | *required*

#### `landweaver.workspace.theme_settings_panel`

Edit thematic classification YAML using GeoFramework's shared contract.

**Classes:**

Name | Description
---- | -----------
[`ThemeSettingsPanel`](#landweaver.workspace.theme_settings_panel.ThemeSettingsPanel) | Standard YAML editor for any ThemeReclassify source.

**Functions:**

Name | Description
---- | -----------
[`validate_theme_candidate`](#landweaver.workspace.theme_settings_panel.validate_theme_candidate) | Validate an editor candidate with the shared classification contract.

##### `landweaver.workspace.theme_settings_panel.ThemeSettingsPanel`

```python
ThemeSettingsPanel(config_path: str | Path, config_error: Exception | None = None, parent: QWidget | None = None, *, documentation_provider = None) -> None
```

Bases: <code>[YamlSettingsPanelBase](#geo_framework.yaml_util.yaml_settings_panel_base.YamlSettingsPanelBase)</code>

Standard YAML editor for any ThemeReclassify source.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path)</code> | Classification configuration file. | *required*
`config_error` | <code>[Exception](#Exception) \| None</code> | Existing configuration error, if any. | <code>None</code>
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget) \| None</code> | Parent widget. | <code>None</code>
`documentation_provider` |  | Optional Help catalog provider. | <code>None</code>

##### `landweaver.workspace.theme_settings_panel.validate_theme_candidate`

```python
validate_theme_candidate(document: dict[str, Any], *, config_path: str | Path | None = None) -> dict[str, Any]
```

Validate an editor candidate with the shared classification contract.

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`document` | <code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Parsed candidate configuration. | *required*
`config_path` | <code>[str](#str) \| [Path](#pathlib.Path) \| None</code> | Path supplied by the editor; not needed for validation. | <code>None</code>

**Returns:**

Type | Description
---- | -----------
<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code> | Validated classification configuration.

**Raises:**

Type | Description
---- | -----------
<code>[ValueError](#ValueError)</code> | If the candidate violates the shared contract.

#### `landweaver.workspace.theme_tab`

Theme workspace: source-specific YAML plus source-independent palette.

The left editor selects a configured classification source.
The right QML palette editor synchronizes against the merged theme registry
configured in ``render.yml``.

**Classes:**

Name | Description
---- | -----------
[`ThemeTab`](#landweaver.workspace.theme_tab.ThemeTab) | Coordinate the theme source editor and shared QML palette editor.

##### `landweaver.workspace.theme_tab.ThemeTab`

```python
ThemeTab(config_mgr: RenderConfig, parent: QWidget | None = None, *, documentation_provider = None, config_error: Exception | None = None)
```

Bases: <code>[ConfigWorkspaceTab](#geo_framework.config_workspace_tab.ConfigWorkspaceTab)</code>

Coordinate the theme source editor and shared QML palette editor.

The ``theme_registry`` section of render.yml is application metadata for
the Theme workspace, not a rendering operation. Select a classification
source to edit its YAML definitions. The shared palette combines category
values from all configured sources, not just the currently selected one.

<details class="configuration" open markdown="1">
<summary>Configuration</summary>

sources:
    Nonempty list of unique, nonblank logical file keys declared
    under ``files``. Each identifies a classification YAML file.
    List order determines the source selector order, with the first
    source selected initially. All listed sources contribute category
    values to the shared palette referenced by ``files.theme_qml``.

</details>

**Parameters:**

Name | Type | Description | Default
---- | ---- | ----------- | -------
`config_mgr` | <code>[RenderConfig](#landweaverserver.render.render_config.RenderConfig)</code> | Validated RenderConfig owning the configured file paths. | *required*
`parent` | <code>[QWidget](#PySide6.QtWidgets.QWidget) \| None</code> | Parent widget. | <code>None</code>
`documentation_provider` |  | Optional GeoFramework Help catalog provider. | <code>None</code>

**Functions:**

Name | Description
---- | -----------
[`has_unsaved_changes`](#landweaver.workspace.theme_tab.ThemeTab.has_unsaved_changes) | Check staged edits in both YAML and QML editors.
[`save_if_dirty`](#landweaver.workspace.theme_tab.ThemeTab.save_if_dirty) | Use the normal YAML lifecycle, then protect unsaved QML edits.

###### `landweaver.workspace.theme_tab.ThemeTab.has_unsaved_changes`

```python
has_unsaved_changes() -> bool
```

Check staged edits in both YAML and QML editors.

###### `landweaver.workspace.theme_tab.ThemeTab.save_if_dirty`

```python
save_if_dirty() -> bool
```

Use the normal YAML lifecycle, then protect unsaved QML edits.

#### `landweaver.workspace.trace_tab`

Read-only configuration and actual Pixel Trace results.

**Classes:**

Name | Description
---- | -----------
[`TraceSwatch`](#landweaver.workspace.trace_tab.TraceSwatch) | Paint nine un-interpolated color squares with central RGB and tooltip.
[`TraceTab`](#landweaver.workspace.trace_tab.TraceTab) | Display the saved current render config and latest correlated trace.

**Functions:**

Name | Description
---- | -----------
[`number`](#landweaver.workspace.trace_tab.number) | Format finite diagnostic values without clipping their precision.
[`swatch_widget`](#landweaver.workspace.trace_tab.swatch_widget) | Create a centered neighborhood with optional name and RGB label.
[`validate_rgb`](#landweaver.workspace.trace_tab.validate_rgb) | Reject malformed neighborhoods before constructing display widgets.

##### `landweaver.workspace.trace_tab.TraceSwatch`

```python
TraceSwatch(rgb, parent = None)
```

Bases: <code>[QWidget](#PySide6.QtWidgets.QWidget)</code>

Paint nine un-interpolated color squares with central RGB and tooltip.

##### `landweaver.workspace.trace_tab.TraceTab`

```python
TraceTab(config_path: Path, parent = None)
```

Bases: <code>[ConfigWorkspaceTab](#geo_framework.config_workspace_tab.ConfigWorkspaceTab)</code>

Display the saved current render config and latest correlated trace.

**Functions:**

Name | Description
---- | -----------
[`apply_results`](#landweaver.workspace.trace_tab.TraceTab.apply_results) | Replace the output without navigating away from the active tab.
[`reload_config`](#landweaver.workspace.trace_tab.TraceTab.reload_config) | Refresh the current saved configuration, retaining read-only mode.

###### `landweaver.workspace.trace_tab.TraceTab.apply_results`

```python
apply_results(result)
```

Replace the output without navigating away from the active tab.

###### `landweaver.workspace.trace_tab.TraceTab.reload_config`

```python
reload_config(*_args)
```

Refresh the current saved configuration, retaining read-only mode.

##### `landweaver.workspace.trace_tab.number`

```python
number(value)
```

Format finite diagnostic values without clipping their precision.

##### `landweaver.workspace.trace_tab.swatch_widget`

```python
swatch_widget(rgb, name = None, *, show_rgb = True)
```

Create a centered neighborhood with optional name and RGB label.

##### `landweaver.workspace.trace_tab.validate_rgb`

```python
validate_rgb(rgb)
```

Reject malformed neighborhoods before constructing display widgets.

