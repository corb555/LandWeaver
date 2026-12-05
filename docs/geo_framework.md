# Geo Application Framework 

## 1. Introduction

**GeoFramework is a reusable PySide6 desktop application framework for the GeoSuite map-making applications.** 

It provides a consistent user experience, common visual style, and reusable application components for the GeoSuite desktop applications.

The framework serves two primary purposes:

1. **Consistent user experience and style:** Establishes common layouts, navigation, controls, styling, and interaction patterns so that all GeoSuite applications look and behave consistently.
2. **Reusable tools and infrastructure:** Provides shared components for YAML configuration editing, validation, workflow execution, progress monitoring, console logging, status reporting, and result presentation. These capabilities are implemented once and reused across applications.

By centralizing common functionality, GeoFramework reduces duplicated code, simplifies maintenance, and accelerates development of new applications.

**GeoFramework provides the application infrastructure; each application owns its domain-specific processing and visualization.**
### 1.1 Framework Features

GeoFramework provides reusable components for common desktop application requirements:

- **Application shell:** Main window, configurable tabs, consistent styling, persistent window settings, and shared status bar.
- **YAML configuration editing:** Structured navigation, YAML and form editing, validation, error reporting, save/revert, and unsaved-change management.
- **Configurable workspaces:** Standardized layouts combining configuration panels, application-specific actions, and result displays.
- **LiteBuild integration:** Execute declarative build pipelines, select profiles and groups, monitor execution, view progress, and stop builds.
- **Console and diagnostics:** Application-wide logging with severity classification, source filtering, searching, error reporting, and 
retained session history.
- **Progress and status reporting:** Structured build events, progress indicators, transient tool progress, and application-wide status notifications.
- **Extensibility:** Support for application-specific controls, visualization widgets, and custom tabs without modifying the shared framework.

### 1.2 Why Use GeoFramework?

The GeoSuite applications share a common interaction model despite performing very different processing tasks:

1. Edit and validate YAML configuration.
2. Execute a LiteBuild pipeline or application-specific operation.
3. Monitor execution and review diagnostics.
4. Inspect results and iteratively refine settings.

Without a shared framework, each application would need to independently implement and maintain configuration editors, execution controls, 
progress displays, consoles, status reporting, and window management. 

GeoFramework centralizes these capabilities to provide three primary benefits:

- **Consistency:** Applications share familiar controls, layouts, and behavior, reducing the effort required to learn and use different tools.
- **Reuse and maintainability:** Common functionality is implemented once. Improvements and bug fixes benefit all applications rather 
than requiring duplicated changes.
- **Faster application development:** New applications can concentrate on their domain-specific processing and visualization instead of 
rebuilding desktop infrastructure.

**The architectural boundary is deliberate:** GeoFramework owns the common application infrastructure and user interaction patterns. Each 
application retains ownership of its processing engines, configuration semantics, and domain-specific presentation.

This separation makes GeoSuite applications easier to develop, maintain, and extend while preserving the flexibility required by different 
mapping workflows.

GeoFramework is used by GeoSuite applications with different processing responsibilities:

- **LandWeaver** — raster processing and rendering.
- **ImportanceRank** — geographic feature processing and importance ranking.
- **GeoVectorData** — vector-data processing and OMT/Postgres preparation.
---

## 2. Design Principles

- **Config-driven** — applications define YAML-backed tabs and behavior declaratively where practical.
- **Composable** — applications can combine standard Config Tabs, a LiteBuild Tab, and custom tabs.
- **Domain-neutral** — the framework should not know about raster rendering, ranking algorithms, OSM extraction, or Postgres internals.
- **Extensible** — applications can add custom action controls, custom result widgets, and fully custom tabs.
- **Consistent** — all applications should present the same overall interaction model.
- **Incrementally adoptable** — existing applications should be migrated without requiring a large rewrite of their engines.
- **Explicit** — application-specific behavior should be registered/configured rather than inferred through hidden conventions.

---
# 3. Application Structure

Each application consists of a top-level window containing a configurable set of tabs.

Typical application structure:

```text
Application Window
├── Config Tab(s)
├── LiteBuild Tab (optional)
└── Custom Tab(s) (optional)
```

Examples:

### LandWeaver

```text
LandWeaver
├── Render Config Tab
├── LiteBuild Tab
├── Palette Tab
└── Blend Tab
```

### ImportanceRank

```text
ImportanceRank
├── Features Config Tab
├── Model Config Tab
├── Tiers Config Tab
├── Item Name Weights Config Tab
├── Subcategory Weights Config Tab
└── LiteBuild Tab
```

### GeoVectorData

```text
GeoVectorData
├── Config Tab(s)
├── LiteBuild Tab
└── Optional Custom Tab(s)
```

The framework must support any number of Config Tabs and Custom Tabs. Applications determine which tabs are enabled and their order at 
initialization. Disabled tabs are not constructed; separate workflows do not require placeholder tabs.

## Layout

```text
┌──────────────────────────────────────────────┐
│ Tab Bar (main)                               │
├──────────────────────────────────────────────┤
│ Tab Panel (tab-specific display)             │
├──────────────────────────────────────────────┤
│ Console (main; collapsible and resizable)    │
├──────────────────────────────────────────────┤
│ Status Line (main)                           │
└──────────────────────────────────────────────┘
```

The Console and Status Line belong to the application window, **outside** the tab widget. Switching tabs does not recreate either component or 
discard console history.

The framework provides structured `StatusService` and `ConsoleService` interfaces. Application components publish short status messages or 
detailed console records through these services rather than accessing the status bar or console widget directly.

## Adding a New Tab

Adding a workspace tab is an **application-level operation**. `GeoMainWindow` hosts and manages registered tabs, but it does not discover them or decide which are enabled. In applications with a command-line `--tabs` selector, **both the entry point and the main-window assembly must be updated**. Registering a tab in the main window alone does not make it appear.

### 1. Implement the workspace

Create an application-owned widget, normally derived from `WorkspaceTab` for a custom or read-only view, or `ConfigWorkspaceTab` when using the standard YAML editor and configuration workspace layout. Use the provided `ConsoleService` and `StatusService` for diagnostics rather than creating tab-local console or status bars.

Every registered tab must implement the `GeoMainWindow` lifecycle contract:

```python
has_unsaved_changes() -> bool
save_if_dirty() -> bool
```

A read-only tab returns `False` and `True`, respectively. An editing tab must commit or decline outstanding changes through its existing editor lifecycle. `GeoMainWindow` checks these methods when switching tabs and closing the application.

### 2. Enable the workspace in the application entry point

In applications that use an explicit workspace list (LandWeaver's `land_weaver.py`, for example), add the identifier to **all relevant startup settings**:

- `WORKSPACE_NAMES`: allows the name in `--tabs` validation.
- Default `--tabs` value: includes the tab in an ordinary launch, if it should appear by default.
- Configuration-dependency sets, such as `RENDER_CONFIG_WORKSPACES` or `PIPELINE_WORKSPACES`: ensure required file selection and initialization occur when this tab is enabled independently.
- `--tabs` help text: document the accepted workspace identifier.

For a read-only Noise workspace that consumes the saved render configuration, the LandWeaver settings are conceptually:

```python
WORKSPACE_NAMES = ("config", "render", "noise", "palette", "blend", "build")
RENDER_CONFIG_WORKSPACES = frozenset(
    {"config", "render", "noise", "palette", "blend"}
)
# Include "noise" in the argparse default tab set when enabled by default.
```

A workspace can be optional, but then it must be explicitly enabled by the selected startup configuration or `--tabs` argument.

### 3. Construct and register the tab in the application main window

In the application `MainWindow` (LandWeaver's `app_main_weaver.py`), import the new tab, initialize its attribute, add an initializer to `_initialize_workspaces()` in the desired display order, and register the widget using the **actual GeoFramework API**:

```python
self.noise_tab = NoiseTab(
    config_path=self._render_config_path,
    console_service=self.console_service,
    status_service=self.status_service,
)
self.register_tab("Noise", self.noise_tab)
```

Guard construction with the workspace identifier (`"noise" in self.enabled_workspaces`) and check required configuration paths. Pass application-specific dependencies explicitly; `GeoMainWindow` itself remains domain-neutral. The ordering of `register_tab()` calls determines the displayed tab order.

### 4. Verify the complete startup path

Test both an ordinary launch and an explicit `--tabs` selection. Confirm that the tab appears, its dependencies are available, leaving an editing tab saves or blocks navigation correctly, and the Console and Status Line are still shared. Also test startup with the tab disabled and with required configuration missing or invalid. An optional tab must not silently disappear because the entry-point default or parser allowlist was overlooked.

**Responsibility boundary:** GeoFramework provides `register_tab()`, the tab-hosting shell, shared services, and lifecycle enforcement. The application defines workspace names, CLI defaults, dependency requirements, widget creation, and tab order.

---

---

## 4. Components

The framework provides a reusable PySide6 application shell (`GeoMainWindow`) with the following responsibilities:

| Component                   | Responsibility                                                                                                                                                 |
|-----------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Main Window                 | Provide the `QMainWindow` shell and `QTabWidget` for application-defined tabs.                                                                                 |
| Status and Console Services | Create and connect the shared `StatusService`, `ConsoleService`, and `ConsoleModel`.                                                                           |
| Main Layout                 | Arrange the tab bar, tab content, collapsible Console, and application-wide Status Line.                                                                       |
| Console Management          | Handle expansion, collapse, splitter resizing, and initial collapsed state.                                                                                    |
| Window Persistence          | Restore and save window geometry using `QSettings`, with application-specific identity.                                                                        |
| Tab Registration            | Register application-defined tabs, preserve their order, and manage common lifecycle interactions.                                                             |
| Unsaved Changes             | Coordinate tab transitions and application exit, allowing tabs to block navigation when edits cannot be committed.                                             |
| Unavailable Workspace       | Provide a standard placeholder for tabs that cannot initialize, including an error description and optional suggested resolution.                              |
| Application Styling 	       | Provide and apply a consistent application-wide Qt stylesheet (APP_STYLE), including standard colors, fonts, controls, panels, tabs, Console, and Status Line. |

## Boundaries

1. GeoFramework owns the shell, not the application configuration.

Applications specify their window identity, tabs, ordering, and initial configuration. GeoFramework provides the 
infrastructure to display and manage them.

2. GeoFramework coordinates unsaved changes but doesn't implement saving or validation.

Each tab determines whether its contents can be safely committed or discarded. GeoFramework respects that decision 
and prevents navigation when necessary.


---

# 4. Config Tab

A **Config Tab** represents one YAML configuration file. LandWeaver currently uses one  YAML-backed tab; ImportanceRank uses five.

A Config Tab is a standardized workspace that **coordinates** configuration editing, validation, optional execution, and optional result 
presentation. It does not implement any application-specific processing.

## Layout

```text
┌──────────────────────────────────────────────┐
│ Tab Bar (main)                               │
├──────────────────────────────────────────────┤
│ Action Bar | Optional Custom Actions         │
├──────────────────────────────────────────────┤
│ Config Panel │ Optional Result Widget(s)     │
│              │                               │
├──────────────────────────────────────────────┤
│ Console (main)                               │
├──────────────────────────────────────────────┤
│ Status Line (main)                           │
└──────────────────────────────────────────────┘
```

For editing-only tabs, the result area may be omitted or adapted by the application. The Config Panel remains usable without a Run action 
or result widget.

## Responsibilities

A Config Tab coordinates:

- The configuration document and its lifecycle, including save/revert and dirty-state handling.
- Section/item selection and YAML/form editing through the shared YAML editor.
- Validation through the shared validator, which returns structured diagnostics.
- An optional primary operation supplied by the application.
- Optional application-supplied result widgets.
- Publication of concise status notifications and detailed console records through application-wide services.

Ownership is deliberately separated:

| Responsibility                                    | Owner                                            |
|---------------------------------------------------|--------------------------------------------------|
| Layout, action-bar integration, and tab lifecycle | GeoFramework `ConfigTab`                         |
| YAML/form editing and local source highlighting   | Shared YAML editor                               |
| YAML, schema, and semantic validation             | Shared validator                                 |
| What to do with validation diagnostics            | Calling component / GeoFramework editor workflow |
| Run operation and domain-specific behavior        | Application                                      |
| Result widgets and their contents                 | Application                                      |
| Status and console routing/presentation           | Application-wide GeoFramework services and shell |

The validator does not publish Qt signals or write to the Console. It returns structured results; the caller decides whether to block an 
and how to report problems.

---

# 5. Config Tab Action Bar

A Config Tab can provide a standard Action Bar containing optional selection, execution, and application-specific controls:

```text
[Optional selector: <item>]    [Optional primary action]    <Custom Actions>
```

The framework owns:

- Hosting and layout of configured controls.
- Standard selector and primary-action widgets when requested.
- Spacing and enabled/disabled state.
- Common execution-state behavior, when a primary operation is provided.

The application defines:

- Whether a selector is needed, its contents, and terminology.
- Whether a primary action exists, its label, and its behavior.
- Optional custom controls and their callbacks.

A Config Tab may be **editing-only**. Neither a selector nor a Run button is required merely because the tab edits a YAML file.

## ConfigMeta

The framework should support `ConfigMeta` for identifying YAML configuration documents:

```python
@dataclass(frozen=True)
class ConfigMeta:
    suffix: str
    schema: Any
    mandatory: bool = False
```

- **suffix** — Stable configuration-type identifier; used as the editor/dirty-state key and as a basis for tab naming.
- **schema** — The Cerberus schema for the YAML document. Semantic validators are configured separately as part of the shared validation pipeline.
- **mandatory** — Whether the absence of this configuration is an error.

Some applications, such as ImportanceRank, use a filename convention of `{category}_{suffix}.yml`. This is an **application-specific resolver convention**, not a GeoFramework requirement. Other applications, including LandWeaver, may resolve their configuration filenames differently.

`ConfigMeta` describes the configuration document itself. Result widgets, run actions, and custom controls are specified separately.

## Examples

### ImportanceRank

```text
Category: [geology ▼]    [Rank]
```

### LandWeaver

```text
Raster: [USWest ▼]    [Full Render]    <Preview controls>
```

---

# 6. Custom Action Area

Each Config Tab may host an optional application-defined extension region in its Action Bar.

For example, LandWeaver may supply:

```text
Preview size
Render fraction
Center
Preview
Full Render
Marker controls
```

These are LandWeaver controls, not GeoFramework features. The framework is responsible only for hosting them in a consistent layout and 
integrating with common tab state where appropriate. It must not embed LandWeaver-specific settings or rendering behavior.

---

# 7. Config Panel

The Config Panel occupies the left side of a Config Tab. Its primary responsibility is configuration editing.

Typical structure:

```text
Config Panel
├── Save / Revert
├── Section Selector
├── Optional Item Selector
├── YAML Editor / Form Editor
├── Optional Related Configuration
└── Inline Error Highlighting
```

`YamlSettingsPanelBase` owns persistent, per-configuration validation diagnostics and displays them in a 
local **Errors (N)** tab next to **Output**. The Errors page has an error list, details viewer, and source-navigation behavior. 
It emits `error_count_changed(int)`. `ConfigWorkspaceTab` forwards that count and marks its parent tab with `⚠` when errors exist. 
There is no application-wide validation-error aggregator. Runtime logs and process diagnostics can still go to the shared Console; local 
configuration errors do not have to be copied there. The editor can also highlight relevant source lines.

## Editing modes

**Normal mode:** The configuration has passed authoritative validation. The editor presents one section or item at a time, using YAML or forms as 
appropriate. Before a modified editing context is left, the complete spliced candidate document must pass validation. Only a valid candidate can 
replace the known-good document; failed edits remain visible for correction in their original editing context.

**Recovery mode:** A configuration that fails validation on initial load opens as the **entire original YAML source** in a raw-text editor. 
Constrained section/item navigation and form editing are unavailable until full validation succeeds. After successful validation, the editor 
can establish a known-good baseline and enter Normal mode.

The shared validator returns structured diagnostics independent of presentation or workflow. The  settings panel handles local error 
presentation and source highlighting. Console and status publishing are separate caller decisions.

For source-location mapping, ruamel source positions must be derived from the **new spliced candidate document being validated**, not from the 
prior known-good YAML. Insertions or deletions can change the correct line and column. The original baseline remains useful for structural 
comparison but is not the source-location authority for the candidate.

---

# 8. Result Area

The right side of a Config Tab may contain one or more application-supplied result widgets. The framework treats this as a lightweight hosting 
interface and must not assume results are images or tables.

Examples:

### LandWeaver

```text
RasterDisplayWidget
```

### ImportanceRank

```text
TableDisplayWidget
```

### GeoVectorData

```text
TableDisplayWidget
DatabaseSummaryWidget
FeaturePreviewWidget
```

The framework is responsible for:

- Hosting one or more application-supplied widgets.
- Managing their layout, resizing, and visibility.
- Coordinating shared busy/enabled state where appropriate.

Applications own result updates, presentation details, and specialized interactions.

Possible widget methods include:

```python
clear()
set_busy(...)
set_result(...)
set_error(...)
```

These are **illustrative**, not a mandatory framework interface. 

---

# 9. Shared Result Widgets


## RasterDisplayWidget

Reusable raster/image presentation widget supporting functionality already present in LandWeaver where appropriate.

Potential responsibilities:

- display raster result
- resize/scale
- scroll/pan
- markers or coordinates where required by the host application
- loading/error state

Domain-specific render controls should remain outside the widget.

## TableDisplayWidget

Reusable data-table presentation widget.

Potential responsibilities:

- sortable columns
- configurable visible columns
- row selection
- search/find
- result count
- refresh/load
- optional formatting hooks

ImportanceRank and GeoVectorData should use this where their needs overlap.

---
## 10. Status Line and Severity

`GeoMainWindow` creates a `StatusService`, connects it to a `QStatusBar` presenter, and publishes an initial `Application: Ready` message. 
Application code may receive the service explicitly. `WorkspaceTab` also declares `status_message = Signal(str, int)`, which is a 
separate tab-level signal and **not** itself the structured status service.

 `StatusMessage` is an immutable, slotted dataclass with 
`source`, `text`, `severity` (default INFO), and `duration_ms` (default 0). `StatusService.publish(source, text, severity=INFO, *, 
duration_ms=0)` checks types, rejects blank source/text and negative durations, trims surrounding whitespace, and emits 
`message_changed(StatusMessage)`. `StatusBarPresenter` ignores DEBUG status messages and displays other severities as 
`"{source}: {text}"` using `QStatusBar.showMessage` with the supplied duration. Zero means the message remains until 
replaced; duration is independent of severity. Severity icons/colors are **not** implemented in this presenter. 
`connect_status_bar` creates and connects the presenter. Example usage verified in `RenderTab`:

```python
self._status.publish("Render", "Rendering…", MessageSeverity.INFO, duration_ms=0)
self._status.publish("Render", "Render failed", MessageSeverity.ERROR)
```

The `MessageSeverity` enum defines `DEBUG`, `INFO`, `SUCCESS`, `WARNING`, and `ERROR` (lowercase string values). Severity describes the nature of a message, not necessarily the result of a subprocess. In `GeoMainWindow`, an `ERROR` **status** message or an `ERROR` **console** record automatically expands the application Console. Warnings do not automatically expand it. This reaction is independent of tab-local YAML error counts.

`RenderTab` uses INFO status notifications for renderer startup, readiness, progress state, and completion. Its `error_message()` and `warning_message()` helpers publish the matching severity to **both** Console and Status; `info_message()` also publishes to both. `status_message()` publishes status only, with an explicit duration. `RenderClientEvent` values are translated into human-readable status text in the tab.

### Severity and display filtering

`ConsolePanel` implements an INFO-and-above threshold by default. The four selectable thresholds are `DEBUG`, `INFO`, `WARNING`, and `ERROR`; `SUCCESS` has the same filtering rank as `INFO`. Filtering does not modify the retained model records and should not be confused with runtime severity classification. `ConsoleService.success()` currently calls `log(..., MessageSeverity.INFO)`, **not** `SUCCESS`; consumers can publish a true SUCCESS record using `log(..., MessageSeverity.SUCCESS)` directly. The visible level column prints each record's actual severity, including `SUCCESS`.

## 11. Console —

The application has **one shared Console** outside the main tab widget. `GeoMainWindow` constructs `ConsoleService`, `ConsoleModel`, 
and `ConsolePanel`, connects the service to the model, and places the panel inside a collapsible `CollapsiblePanel` and 
vertical `QSplitter`. The Console starts collapsed; expanding it allocates an initial height from the splitter, while 
later toggles respect its current expanded state. Tab changes do not discard retained messages. ERROR records/status messages 
expand the Console automatically.

### Responsibilities and records

- `ConsoleService` is the producer-facing entry point; `RenderTab` calls `log(source, text, severity)` and the main window calls `.error(source, text, details=...)`. It offers `log`, `info`, `success`, `warning`, `error`, `debug`, and `clear`. `log` validates types and nonblank strings, trims the source, strips **only trailing** CR/LF from text, and emits `record_added`; it does not split a multiline message, parse control sequences, or assign severity from content. `clear()` emits `clear_requested`; `connect_console_model()` connects publishing and clearing signals to model slots.
- `ConsoleModel` retains bounded history and emits `record_added` / `cleared` notifications. The default retention limit is **10,000 records** (`deque(maxlen=max_records)`, configurable to any positive integer). `ConsoleRecord` is an immutable, slotted dataclass with `source`, `text`, `severity` (default INFO), local timezone-aware `timestamp`, and optional `details`. Oldest records expire when the limit is reached; `records()` returns a tuple snapshot.
- `ConsolePanel` subscribes to the model and presents records in a `QTreeWidget` with **Time, Level, Source, Message** columns. Time is displayed to **whole seconds** (`%H:%M:%S`), not milliseconds.
- Double-click opens a separate, read-only dialog showing the full message and optional multi-line `details`. This is **not an expandable inline tree of tracebacks**.
- The controls provide minimum severity, source selection, case-insensitive search across source/text/details, **Clear Log**, and **Export**. Copying selected rows uses the standard Copy shortcut and tab-separated columns. Export writes the retained model records with ISO timestamps and any details, not only filtered visible rows.
- Rendering is batched during full rebuilds (`250` model records per scheduled batch); new records are queued while rebuilding. The view mirrors the model's deque capacity and expires old displayed items individually.
- The panel scrolls to the bottom on appended records and after rebuild. 


### Configuration errors versus runtime errors

Per-tab YAML diagnostics live in the local `Errors (N)` page owned by `YamlSettingsPanelBase`; they should not be confused with the 
application Console's chronological runtime events. `ConfigWorkspaceTab` displays a warning marker on a tab with persistent 
configuration errors. `GeoMainWindow` opens the Console when a service publishes an ERROR, but it does not aggregate per-tab 
validation counts into global console errors.

# 12. LiteBuild Tab — 

`BuildTab` is a `ConfigWorkspaceTab` combining a `BuildSettingsPanel` on the left, an action bar, and build progress panels on the right. 
It creates `LiteBuildProcess`, `BuildStatusDecoder`, and `BuildStatusModel` as separate transport, decoding, and state-management
components. It receives injected `ConsoleService` and `StatusService` instances and publishes to the shared application Console 
and status line; configuration validation errors remain local to the settings panel.

The action bar contains a **Profile** selector, **Build**, **Report**, a **Group** selector, **Build Group**, **Stop**, and 
**Clear console on build** checkbox. Profiles and groups are discovered via `get_build_targets(pipeline_config_path)`. 
The selectors retain an existing selection when it remains valid. Applications may block 
single-profile builds with `set_profile_build_availability(allowed, reason)`, independently of Report and Build Group.

The initial build panels are collapsed. Starting a profile build expands the profile panel; starting a group build expands both group 
and profile panels. Save-if-dirty is required before execution. The settings panel becomes read-only during a build or report, and 
the controls are restored after process completion. The console-clear checkbox uses `QSettings` key `GeoFramework/clear_console_on_build`, 
defaults to enabled, and clears the shared console for a new build (not for a Report invocation).

## Execution and structured status route

```text
BuildTab
  └── LiteBuildProcess (QProcess, litebuild-cli)
        ├── stdout: newline-buffered text → classify → ConsoleService
        └── stderr:
              ├── build: newline-buffered NDJSON
              │     ├── type=log → ConsoleService
              │     └── typed event dictionary → BuildStatusDecoder
              │                                    ├── BuildStatusModel → progress panels
              │                                    └── BuildTab → milestones/status line
              └── report: newline-buffered text → classify → ConsoleService
```

Normal build invocations include `--status-format ndjson`; `--describe` report invocations do not. `LiteBuildProcess` launches the external `litebuild-cli` executable with `QProcess`, maintains separate UTF-8 stdout/stderr text buffers, and drains residual output at exit. Standard output is routed to the Console as text even in NDJSON mode. In build mode, stderr is treated as NDJSON where possible, with malformed or non-object JSON falling back to ordinary tool-text logging. This is an actual implementation choice, not a general rule that stderr means ERROR.

For a structured `type=log` record, the transport uses the supplied `level` (`debug`, `info`, `success`, `warning`/`warn`, `error`), 
defaulting unknown levels to INFO. A nonblank structured `source` overrides a source extracted from a leading `[StepName]` prefix. 
Optional string `details` are preserved. The transport removes *known matching leading severity presentation prefixes* but leaves other 
content intact. Structured severity is authoritative and is not reclassified from the message text.

For ordinary tool text, `_extract_log_source` moves a recognized leading `[StepName]` prefix into `ConsoleRecord.source`, defaulting to 
`Build`; `classify_tool_line` assigns severity based on leading message markers. The classifier explicitly does **not** treat stderr as 
ERROR. Known matching leading severity decorations may then be removed for a cleaner Console message. `ConsoleService` and `ConsolePanel` 
themselves neither classify nor parse output.

`BuildStatusDecoder` converts structured event dictionaries through LiteBuild's `from_json` into typed messages. Decode failures 
emit `decode_error` rather than raising through the Qt event loop. `BuildStatusModel` stores profile/group/step state, not raw log 
records; it supports parallel active steps and emits state changes after supported events. Decode and protocol failures are surfaced 
as ERROR notifications by `BuildTab`.

## Three distinct kinds of progress

1. **Build progress:** Typed `BuildStart`, `ProfileStart`, `StepStart`, `StepProgress`, finish, stop, and skip messages update `BuildStatusModel`. Progress is represented by dedicated `BuildGroupPanel` and `BuildProfilePanel`, without scraping console text.
2. **Transient child-tool progress:** Typed `StepOutputProgress` messages update `BuildProfilePanel.set_tool_progress(name, text)`, which **replaces a single label** rather than appending records. These messages are intentionally excluded from `BuildStatusModel.apply`. The label strips ANSI escape sequences and nonprintable characters, preserves printable progress-bar text, and clears on step/profile/build termination and on process completion.
3. **Chronological diagnostics:** Structured `type=log` messages, LiteBuild permanent child-tool lines (forwarded through its logger), and ordinary outer stdout/stderr lines become retained Console records with source, severity, time, text, and optional details. Bare-CR child repaints do not enter the permanent logger. The Console is not an animated terminal and does not rewrite old rows.

The profile progress bar uses a frozen time estimate when the typed model supplies valid timing information; otherwise it falls back to completed/executed step counts. It displays elapsed and estimated remaining time where possible. Completed profiles reach 100%; running progress is capped below 100%, while failed or stopped profiles do not imply completion.

## Carriage returns (`\r`)

The **LiteBuild executor  implements CR-aware capture of child-tool output** in `_stream_tool_output()`; this is distinct from how the 
GeoFramework `LiteBuildProcess` transport reads LiteBuild's own stdout/stderr.

1. `BuildExecutor._run_single_command()` launches a tool with `subprocess.Popen(..., stdout=PIPE, stderr=STDOUT, text=False, bufsize=0)`. Child stdout and stderr are **merged** into one binary stream. `_stream_tool_output()` decodes incrementally as UTF-8, replacing invalid byte sequences and retaining a pending-CR flag across read chunks.
2. A complete **LF (`\n`)** line is committed through `_log_tool_line()` into the permanent `BuildLogger` transcript. **CRLF (`\r\n`)** is treated as **one permanent line ending**; it is not a repaint event.
3. A **bare CR (`\r`)**, once determined not to be followed by LF, denotes a *transient terminal repaint*. The current buffer is sent to the optional `progress` callback and discarded rather than logged. At EOF, pending-CR text is likewise sent to progress; a final unterminated buffer **without** pending CR is logged as a permanent record. Blank buffer content is not emitted. The parser's treatment of CR across binary chunk boundaries is deliberate.
4. Workers use `progress_queue.put((step_name, text))` for these transient repaints. A coordinator thread forwards queue items as typed `StepOutputProgress(name, text)` through `StatusEmitter`. The status emitter serializes each event to one flushed, locked NDJSON line on stderr. This transport is independent of `BuildLogger`.
5. In GeoFramework, `LiteBuildProcess` parses stderr NDJSON into event dictionaries; `BuildStatusDecoder` converts the `event: "step_output_progress"` payload into `StepOutputProgress`. `BuildTab._on_tool_progress_event()` sends this to `BuildProfilePanel.set_tool_progress()`, which **replaces** a single transient label. It excludes this event from `BuildStatusModel.apply`; other step/terminal events clear the label.

Thus, **a child tool's carriage-return progress is already handled end-to-end** when the output is captured by `BuildExecutor` and the 
CLI invocation has structured status enabled. It does not create hundreds of retained Console records. Its transient output also is **not** 
preserved in the permanent BuildLogger transcript.

## Child-tool severity and human-readable logging

LiteBuild deliberately separates **persistent text diagnostics** (`BuildLogger`) from **typed execution/progress events** (`StatusEmitter`). 
`BuildLogger.LogLevel` defines DEBUG (10), INFO (20), WARNING (30), and ERROR (40), and applies a configured minimum level. File-based loggers 
use `FileLock` for interprocess writes; `log()` writes a logical record with exactly one trailing newline. `write_raw()` preserves CR/LF 
exactly for callers that intentionally use it; the executor's normal child-tool path uses `log()`, not raw repaint bytes. Worker processes 
get a process-local logger targeting the same locked transcript file.

`_log_tool_line()` classifies permanent child lines using leading prefixes such as `❌`, `ERROR `, `CRITICAL `, `⚠`, `WARNING `, `WARN `, and `DEBUG `. It also carries **ERROR severity across multi-line Python tracebacks** using `_ToolTracebackState`, rather than treating stack frames as ordinary INFO. It passes `show_level=False` to `BuildLogger`, preserving the child's displayed prefixes rather than adding a second set. The logger's level still filters records, and the prefixed `[StepName]` source is retained for the downstream GUI adapter. This is a best-effort producer classification; it does not infer failure merely from a child writing to stderr, which is merged with stdout.

Separately, `severity_formatter.format_severity_lines()` can decorate a multi-line diagnostic with a full severity label on the **first nonempty line** and a symbol on subsequent nonempty lines. INFO has no prefix; WARNING uses `⚠️ WARNING` then `⚠️`; ERROR uses `❌ ERROR` then `❌`; CRITICAL uses `❌ CRITICAL` then `❌`; DEBUG uses `DEBUG` on each nonempty line. Blank lines and existing indentation are preserved. `SeverityFormatter` adapts this convention to Python's standard `logging`, and `configure_logging()` configures it at a CLI entrypoint. The GUI can classify individual prefixed lines, while **structured NDJSON `type=log` levels remain authoritative** when present.

The `status_message` module provides frozen, slotted dataclasses for build, group, profile, step, and progress events. `StepOutputProgress` is explicitly defined as **uninterpreted carriage-return tool output, not a log record**. Its `to_json` / `from_json` machinery uses an `event` discriminator; `StatusEmitter` writes a complete NDJSON record and flushes under a thread lock. The `type=log` branch in GeoFramework's transport is a separate structured logging envelope, not a typed `status_message` event.

## Severity, terminal events, and failure reconciliation

`LiteBuildProcess` owns process-level startup, stop-request, system error, and final process-outcome messages. `BuildTab` owns step/profile milestone notifications (SUCCESS or ERROR) and status-decoding/protocol diagnostics. The process stores terminal build events from NDJSON and uses both the exit code and authoritative terminal information for its final Console/status notification. A process error is logged once by the transport, and its completion path avoids repeating the same process error. `BuildTab._process_finished()` avoids posting another duplicate process-failure record.

`BuildStatusModel.finalize_process(exit_code)` independently reconciles the progress display: if a process ends unexpectedly, still-running steps become **INTERRUPTED**, not automatically FAILED; pending/active profile and group states are finalized, and earlier completed profiles are preserved. An exit code of zero without a valid terminal status is treated as a protocol failure by the model. Process outcome logging and progress-state reconciliation are distinct responsibilities; do not imply the two components have identical terminal-state criteria in every edge case.

## Report and cooperative Stop

**Report** invokes `litebuild-cli` with `--describe` and an output-file argument. It runs through the same QProcess transport, but without the NDJSON status protocol; the Stop button is therefore disabled for that invocation. The report output destination is supplied by the current command arguments; the supplied files do not establish a separate embedded report viewer.

**Stop** sends a compact JSON `{"command":"stop"}` line to LiteBuild's stdin only when a process is active and using NDJSON. It is cooperative: the GUI does not directly kill the process or running child jobs. The Stop button changes to *Stopping…* and is disabled once the request is accepted. Stop, build completion, and failures are represented in the structured state model and status panels.

---

# 17. Custom Tabs

Applications may register tabs that do not follow the Config Tab or LiteBuild Tab model.

Initial examples:

- LandWeaver Palette Tab
- LandWeaver Blend Tab

Custom tabs are fully application-owned widgets hosted by the common application shell.

---

# 18. Shared Components

The shared framework contains the following visible components:

```text
Application Shell
Tab Bar
Config Tab
LiteBuild Tab
Action Bar
Config Panel
YAML Editor
Console
Status Line
Group Progress Widget
Item Progress Widget
RasterDisplayWidget
TableDisplayWidget
```

It includes the non-visual infrastructure for:

```text
tab registration
configuration document lifecycle
validation integration
execution lifecycle
status/event routing
result delivery
console/log routing
application settings
```

---

# 21. Framework Boundary

The central architectural rule is:

> The framework owns interaction patterns and application lifecycle.  
> Applications own domain processing and domain meaning.

The framework may know:

```text
item
group
config document
run
build
result
progress
status
console
validation
```

It should not know:

```text
raster
peak
rank
TF-IDF
OSM
Postgres
palette
hillshade
volcanic field
```

Application-specific terminology may be supplied for display without changing the underlying framework model.
---

# 22. Subsystem Orchestration:
--------------------------------------
1. **Tab Lifecycle Contract**:
   Every workspace tab registered with `MainWindow` MUST implement the following protocol:
   - `has_unsaved_changes() -> bool`: Returns True if the tab has unpersisted edits.
   - `save_if_dirty() -> bool`: Prompts or executes a save if dirty; returns True on success.
   Read-only tabs must implement both as no-ops returning `False` for has_unsaved_changes and True for save_if_dirty.

2. **Optional Shared Dependencies**:
   - `render_config_mgr` (`RenderConfig2`): Required by Config/Render, Palette, and Blend.
   - `target_profiles` (`TargetProfiles`): Required only by Render and LiteBuild.

3. **Graceful Error Degradation**:
   Workspace dependencies are initialized independently. A render configuration error leaves
   the Render editor available while dependent workspaces show  startup errors.

4. **Session State Persistence**:
   Window geometry, size, and maximized states are saved to and restored from `QSettings`
   using the organization key `LandWeaver`.
   
5. Applications register workspace tabs with `self.register_tab(label, tab_widget)`; the application entry point must also enable optional workspace identifiers.

6. Target profile updates are distributed via `set_target_profiles(profiles, groups)` on tabs
implementing that setter.   

---

# 23. Packaging 

The framework is a separate Python project/repository.

---
