# LandWeaver — Theme Tab

High-level specification and implementation plan · Revised November 12, 2026

## 1. Purpose

LandWeaver can use thematic category rasters to extract and render select features. This involves two related operations:

1. **Reclassification** — Converts a category raster with detailed source-data categories into a smaller set of meaningful geographic classes, 
such as rock, playa, water, glacier, etc. Each class has a unique numeric ID used in the resulting raster.
2. **Color assignment** — Assign colors to those classes using a standard QGIS QML palette. QGIS and the rendering pipeline use 
the numeric class IDs to associate raster values with their corresponding colors.

The Theme Tab allows a user to define the reclassification and the colors to be used.

These operations are configured in separate files. The 
class names and numeric IDs must remain consistent between them. The Theme tab ensures color assignments stay synchronized with the authoritative YAML configuration.

### Theme Workspace

Create a  **Theme** tab in LandWeaver that brings these related configuration tasks into a single workspace.
The Theme workspace provides a single location for maintaining categorical themes.

The tab  contains two editors displayed side by side:

- **Theme Reclassification YAML Editor (left panel)** 
- Defines categorical classes, their names, numeric IDs, source-data mappings, and 
reclassification rules. 
- This file is authoritative for class names and IDs.
- Defines output options for the reclassified raster
- Uses the standard GeoFramework YAML editor

- **QML Palette (right panel)**
  - Defines display colors and transparency for all declared YAML classes, including `void` and `default`.
  - Shows read-only class IDs derived from validated YAML; revalidates them on palette save.

  
### Design Principles

- **Reuse existing components.** Use the standard GeoFramework YAML editor and the  QML Palette editor.
- **Keep the tab simple.** ThemeTab is primarily responsible for layout, file initialization, and coordination between the editors.
- **Maintain a single source of truth.** The reclassification YAML owns class IDs; the QML palette references them by class name.
- **Enforce consistency.** Each YAML class has exactly one QML entry. Saving the QML palette validates class coverage and synchronizes IDs against YAML. Unknown, missing, or duplicate labels are errors.
- **Preserve working semantics.** Reuse the recently cleaned-up `void` and `default` behavior; verify the existing raster and alpha contracts before changing parsing or schema logic.
- **Preserve pipeline responsibilities.** LiteBuild performs reclassification, while LandWeaver Render consumes the resulting 
categorical raster and QML palette. The Theme tab edits their configuration but does not execute either pipeline.

## 2. Layout

## Theme

LandWeaver

Theme Reclassification

GeoFramework YAML editor

Section: classes

rock

value: 2

ids: [...]

Save · Revert · History

QML Palette

QmlPaletteEditorWidget

rock

ID: 2

playa

ID: 3

water

ID: 4

Save Palette

Conceptual layout. Actual UI reuses existing widgets and the standard GeoFramework splitter.

The two panes should be independently scrollable, with a draggable splitter.

## 3. Component architecture


| Component                | Responsibility                                                                              |
|--------------------------|---------------------------------------------------------------------------------------------|
| `ThemeTab`               | Layout, initialization, and coordination                                                    |
| `ThemeSettingsPanel`     | Existing GeoFramework YAML editing functionality, specialized for the reclassification file |
| `QmlPaletteEditorWidget` | Edit QML labels, colors, and alpha; display IDs                                             |
| `QmlPalette`             | Read/write QML and perform palette ID resolution                                            |

`ThemeTab` should inherit from `ConfigWorkspaceTab`.

Desired structure: construct the settings panel, pass it to `ConfigWorkspaceTab`, then 
install the right-hand panel using `set_output_panel()`.

## 4. YAML editor

The left pane should use the standard GeoFramework YAML editor, including its existing capabilities:

- YAML editing and form editing where supported.
- Validation using the appropriate schema.
- Save, Revert, and configuration history.
- Dirty-state protection.
- Standard section navigation and tooltips.

The reclassification YAML should be resolved using the registered configuration file identifier `theme_reclassify`.

Because the file contains class definitions and reclassification parameters, the existing YAML editor should own all editing 
and persistence behavior.

No custom YAML editing controls are needed for `ThemeTab`.

## 5. QML palette editor

Place the existing `QmlPaletteEditorWidget` into the right pane.
Display palette entries as a vertically scrolling table with editable class names, read-only numeric IDs, and color-picker
controls. Offer YAML-defined class names through a dropdown or completion list. Sort the display alphabetically by class name without changing the stored QML entry order; re-sort immediately after a label edit while retaining the edited row and its unsaved values.

Every YAML class must have exactly one palette entry, including `void` and `default`. These special classes have user-editable colors/alpha just like other entries; their output IDs and raster validity semantics still come exclusively from YAML.

The palette editor continues to own color, alpha, dirty-state tracking, and its Save button.

Resolve the QML file using the existing `theme_qml` configuration identifier.

## 6. YAML authority and QML synchronization

The reclassification YAML is the single source of truth for class IDs.

The QML palette may edit the name associated with an entry, but it may not independently assign an ID.
The assigned name must match an entry in the YAML config. Editing a QML label does not rename the corresponding YAML class: it reassigns that palette row to another existing YAML class. The label must match a class name in the authoritative YAML configuration at save time.

**Coverage contract:** Palette labels and YAML class names must form an exact one-to-one set, including `void` and `default`. Unknown QML labels, duplicate QML labels, or YAML classes missing from QML all prevent palette save. A missing class may be added as a new palette entry; do not create it silently or choose a color without user action.

**Displayed IDs:** On tab load and after a successful YAML Save/Revert/History navigation, refresh IDs from validated YAML. A label edit refreshes that row's displayed ID immediately if the name resolves, otherwise marks it unresolved without silently assigning an ID. Never adopt IDs from invalid, unsaved YAML. On palette Save, revalidate against the latest saved YAML regardless of what the UI currently displays.

### Save behavior

QML Save must first invoke the YAML editor's existing save-if-dirty workflow. If the YAML cannot be validated and saved, cancel QML Save without writing either file.

**The two files are not a single transaction.** YAML Save is independent. If QML Save first saves valid YAML changes and subsequent QML validation fails, those YAML changes remain saved; the original QML file remains unchanged and the editor retains its unsaved palette edits.

When the user clicks Save Palette:

1. Resolve or save pending YAML edits using the existing YAML editor workflow.
2. Read the current validated reclassification configuration.
3. Validate the YAML class registry, then ensure QML labels are an exact one-to-one match (including `void` and `default`).
4. Reject duplicate QML labels, unknown labels, missing YAML classes, or unresolved IDs.
5. Retrieve each authoritative YAML class ID and update the corresponding QML `value` in memory.
6. Validate all entries before writing the QML file.
7. Atomically replace the QML file only if every entry passes validation; retain the stored entry order.

For example:

```
classes:
  - name: rock
    value: 2
```

Produces:

```
<paletteEntry color="#73716c" label="rock" value="2" alpha="255"/>
```

If the QML label is changed to `granite` but YAML has no `granite` class, the save fails with a clear error identifying the 
unmatched label.

No partial QML writes. A failed validation or write leaves the original QML file unchanged and preserves the user's unsaved palette edits. If YAML was already saved successfully, do not roll it back.


### Additional validation

The shared YAML validator must reject duplicate class names, duplicate class IDs, missing IDs, and non-integer IDs. The QML synchronization layer must reject unknown labels, missing class entries, duplicate QML labels, and any attempt to save an unresolved ID. It must not independently reimplement YAML domain validation.

## 7. File ownership and pipeline integration

The Theme tab edits configuration; it does not perform reclassification or rendering.

| File               | Used by                                                |
| ------------------ | ------------------------------------------------------ |
| `theme_reclassify` | LiteBuild reclassification processing and Theme editor |
| `theme_qml`        | LandWeaver rendering and Theme editor                  |

Changes to YAML class IDs will affect the next LiteBuild reclassification. The Theme tab does not rerun 
LiteBuild.

## 8. Error handling

The Theme tab should report errors through the standard application status and error reporting mechanisms.

Required error cases include missing or unreadable YAML/QML files, invalid YAML, duplicate class names or IDs, QML labels absent from YAML, YAML classes absent from QML, duplicate QML labels, failed writes, and attempts to save while the YAML editor contains invalid unsaved changes.

If either file identifier is missing or its target file is unreadable, report the problem through standard status/error reporting and disable the affected editor gracefully. Do not block LandWeaver startup, create replacement files, or silently substitute files from another project.

Both editors must preserve their unsaved work when validation or persistence fails. A QML write must be atomic; a failure cannot partially overwrite the saved palette.


## Architectural recommendations

Keep `ThemeTab` deliberately small. 

The only new behavior of substance is the lookup performed when saving the QML palette. That belongs in the palette/configuration 
layer, not as a large collection of methods on `ThemeTab`.

Before implementation, confirm how `land` and `river` are represented in the actual authoritative class registry and verify that the recently completed `void`/`default` semantics match the current parser. Every QML label must resolve to a YAML class, and every YAML class must have a QML entry.

**Ownership:** GeoRasterTools owns the reclassification schema and pure-Python semantic validation; GeoFramework owns generic editor/validation mechanisms; LandWeaver coordinates the editors; `QmlPalette` owns QML parsing, validation against a supplied class registry, and persistence. The UI must not import raster-processing dependencies merely to obtain class IDs.

## Sample Snippet
```yaml
classes:
  - name: void
    value: 0
    ids: [-9999, 32767]
    nodata: true

  - name: default
    value: 1
    ids: []

  - name: rock
    value: 2
    ids: [4458, 7733, 7734]

  - name: playa
    value: 3
    ids: [9004, 9008]

```

# Implementation Plan

## 1. Objective

Create a new **Theme** tab in LandWeaver that provides a unified workspace for configuring categorical raster reclassification and its 
associated QML color palette.

The implementation consists of five phases:

1. Verify and formalize the existing `void`/`default` semantics and explicit output-class declarations.
2. Create a shared Cerberus schema for the reclassification YAML.
3. Refactor `reclassify.py` to use the schema and new class declarations.
4. Convert the existing QML Palette editor to a vertical layout with YAML-authoritative class IDs.
5. Create `ThemeTab`, combining the existing GeoFramework YAML editor and QML Palette editor.

The implementation should reuse existing infrastructure and avoid introducing new editing frameworks or unnecessary abstraction layers.

## 2. Phase 1 — Verify and Formalize Reclassification YAML

### 2.1 Class definitions

All output raster categories must be explicitly declared in the `classes` list, including NoData and default categories.

Illustrative structure; `void` and `default` have already been addressed in the recent reclassification cleanup. Verify the current implementation and installed YAML before making changes:

```yaml
classes:
  - name: void
    value: 0
    ids: [-9999, 32767]
    nodata: true

  - name: default
    value: 1
    ids: []

  - name: rock
    value: 2
    ids: [4458, 7733, 7734]

  - name: playa
    value: 3
    ids: [9004, 9008]

options:
  tile_size: 256
  compress: deflate
  alpha:
    enabled: true
    on: 255
    off: 0
```

These are illustrative source IDs; retain the actual mappings from the existing configuration. Do not reintroduce duplicate legacy options or change the working semantics of `void`, `default`, alpha, or source NoData merely to match this example.

### 2.2 Class semantics

- Every class requires `name`, `value`, and `ids`.
- `name` is unique and nonempty.
- `value` is a unique integer from 0 through 255.
- `ids` is always a list, even when empty.
- `default` is a reserved name identifying the fallback class for valid, unmatched source pixels.
- Exactly one class has `nodata: true`, identifying the output NoData class.
- Ordinary classes require nonempty `ids`.
- The default class requires `ids: []`.
- The NoData class may have `ids: []` when NoData comes entirely from source raster metadata.
- Negative source IDs are permitted for NoData declarations, not ordinary classes.

The NoData class must also include values identified by the source raster's NoData metadata.

### 2.3 Confirm redundant options are removed

Verify that the completed cleanup removed `options.default_value`, `options.nodata_value`, and `options.input_nodata` from the authoritative YAML contract. Do not remove them again or introduce an incompatible second interpretation.

Derive the corresponding effective values from class declarations and source raster metadata as already implemented, subject to regression testing.

Retain the existing processing, compression, alpha, and diagnostic options.


---

## 3. Phase 2 — Create Cerberus Schema

### 3.1 Shared schema

Create a Cerberus schema for the reclassification configuration, following existing GeoFramework schema conventions.

The schema and semantic validator must be owned by GeoRasterTools and usable by both:

- GeoFramework's YAML editor, without importing raster-processing dependencies.
- The `reclassify.py` runtime.

### 3.2 Declarative validation

Cerberus should validate:

- Required top-level sections.
- Required class fields.
- Field types and numeric ranges.
- Nested lists and dictionaries.
- Processing options and their constraints.
- Alpha configuration.
- Source-category checking configuration.
- Unsupported or misspelled configuration keys.

Retain appropriate existing defaults for ordinary processing options.

Class IDs must be explicitly specified.

### 3.3 Custom domain validation

Implement a small pure-Python validation function for relationships that are not conveniently expressed in Cerberus.

It must enforce:

- Exactly one default class.
- Exactly one NoData class.
- Unique class names.
- Unique output IDs.
- No duplicate source IDs across classes.
- Valid source IDs for each class type.
- No conflicting default/NoData declarations.
- Existing `source_check` cross-field invariants.

The same validation must be available to the YAML editor and the runtime. Cerberus success alone must not incorrectly indicate a valid configuration when a domain-level invariant fails. Keep the semantic validator pure Python and separate from raster I/O.

### 3.4 GeoFramework integration

Register the schema for the Theme YAML editor using the existing schema-loading mechanism.

The editor should provide standard validation, Save, Revert, History, and documentation support.

The existing generic form renderer does not support lists of mappings. Therefore, the `classes` section can initially use YAML View. Do not extend the form editor as part of this implementation.

**Deliverable:** Shared Cerberus schema and domain-validation function.

**Acceptance:** Invalid configurations are rejected consistently by the Theme editor and reclassification engine.

---

## 4. Phase 3 — Refactor `reclassify.py`

### 4.1 Replace manual YAML validation

Refactor `_parse_reclass_config()` only as needed to use the existing, verified category semantics:

1. Validate and normalize the configuration with the shared Cerberus schema.
2. Perform custom domain validation.
3. Construct the existing runtime dataclasses from the validated configuration.

Separate validation from conversion so that the Theme tab can validate the YAML without constructing raster-processing objects.

### 4.2 Update runtime construction

Derive:

- `default_value` from the class named `default`.
- `nodata_value` from the class marked `nodata: true`.
- `input_nodata` from that class's `ids`, augmented by source GeoTIFF NoData metadata.
- Ordinary `ReclassRule` objects from the remaining class declarations.

Retain the current separation of NoData, defaulted pixels, and explicitly matched pixels. First capture regression expectations from the working implementation; do not redesign those semantics during ThemeTab integration.

### 4.3 Preserve processing behavior

Avoid changes to:

- `IntegerLutMapper`
- Block-by-block raster processing
- GeoTIFF writing
- Alpha raster generation
- Compression and tiling
- Unmapped-ID reporting

The new configuration must produce the same raster values and validity/alpha behavior as the existing configuration for equivalent inputs.

### 4.4 Expose class IDs

Provide a small validated lookup function:

```python
def get_category_values(
    config: Mapping[str, Any],
) -> dict[str, int]:
    """Return the authoritative class-name-to-ID mapping."""
```

This function must return all declared classes, including `void` and `default`.

The QML editor will use it on load, after successful YAML lifecycle transitions, on label edits, and again when saving. This lookup must be usable without initializing raster-processing objects.

**Deliverable:** Updated `reclassify.py` and reclassification tests.

**Acceptance:** Raster output is unchanged for equivalent configurations, all class IDs are explicit, and the authoritative name-to-ID mapping 
is available independently of raster processing.

---

## 5. Phase 4 — Update QML Palette Editor

### 5.1 Vertical layout

Replace the current horizontal palette grid with a vertical table.

Each entry should display:

| Name   | ID  | Color        |
|--------|-----|--------------|
| rock   | 2   | Color picker |
| playa  | 3   | Color picker |
| water  | 4   | Color picker |

Requirements:

- Name is editable, with a dropdown or completion list of validated YAML class names; editing reassigns the row, not the YAML class.
- ID is read-only and refreshes on tab load, YAML Save/Revert/History, and matching label edits.
- Color is editable using the existing color picker.
- Alpha remains editable using the existing color-picker behavior.
- Entries are displayed alphabetically by name, without changing their order in the QML file. Re-sort after label edits, preserving row identity and unsaved values.
- Every declared YAML class, including `void` and `default`, must have exactly one QML entry.
- Colors and alpha remain editable for `void` and `default`; QML cannot change their raster semantics.
- The editor scrolls vertically when needed.
- Dirty-state tracking remains functional.

The revised editor should be independent of how the containing Theme tab is laid out.

### 5.2 QML Save behavior

The reclassification YAML owns class names and IDs.

When the user saves the QML palette:

1. Invoke the Theme YAML editor's existing save-if-dirty workflow.
2. Cancel if YAML validation or saving fails.
3. Obtain the latest saved, validated class-name-to-ID mapping.
4. Require exact one-to-one coverage between the YAML class names and QML labels.
5. Reject missing or unknown labels, duplicate QML labels, and unresolved IDs.
6. Update every QML entry's `value` from the authoritative mapping.
7. Validate every entry before persistence.
8. Atomically write QML only after all entries pass validation, preserving stored entry order.

A successful YAML Save is not rolled back if subsequent QML validation fails. The original QML file and palette edits must remain intact after QML validation/write failure.

Editing a QML label does not rename the YAML class.

A failed save must preserve the original QML file and all unsaved palette changes.

### 5.3 Component responsibility

Keep QML parsing and writing inside `QmlPalette`.

Keep UI layout, editing, and dirty-state tracking inside `QmlPaletteEditorWidget`.

Use a supplied validated lookup or save callback to coordinate with the Theme YAML editor. Do not introduce a direct dependency on `ThemeTab` inside the palette model. Validate against a supplied category mapping; keep YAML schema/domain rules in GeoRasterTools.

**Deliverables:**

- Updated `qml_palette_editor.py`
- Updated `qml_config.py`
- QML palette regression tests

**Acceptance:** The editor displays entries vertically, supports editing labels and colors, and saves only when every label resolves to an authoritative YAML ID.

---

## 6. Phase 5 — Create Theme Tab

### 6.1 Architecture

Follow the existing `BuildTab` / `ConfigWorkspaceTab` pattern.

Components:

| Component                | Responsibility                       |
|--------------------------|--------------------------------------|
| `ThemeTab`               | Layout, initialization, coordination |
| `ThemeSettingsPanel`     | Standard GeoFramework YAML editing   |
| `QmlPaletteEditorWidget` | QML palette editing                  |
| `QmlPalette`             | QML parsing, validation, persistence |

`ThemeTab` should inherit from `ConfigWorkspaceTab`.

### 6.2 Layout

Use the existing two-pane workspace:

**Left pane — Theme Reclassification**

- Existing GeoFramework YAML editor.
- Standard validation, history, and save behavior.
- Configuration resolved through `theme_reclassify`.

**Right pane — QML Palette**

- Updated vertical QML Palette editor.
- Configuration resolved through `theme_qml`.

Use the existing horizontal splitter, independent scrolling, and workspace styling.

### 6.3 Initialization

Follow the Build tab's composition pattern:

1. Construct `ThemeSettingsPanel`.
2. Pass it to `ConfigWorkspaceTab`.
3. Construct `QmlPaletteEditorWidget`.
4. Install the palette editor using `set_output_panel()`.
5. Connect YAML save coordination and the palette's authoritative ID lookup, refreshing displayed IDs following successful YAML Save/Revert/History and label edits.

No custom splitter or independent workspace framework is required.

### 6.4 Save and navigation

Retain the YAML editor's existing lifecycle, validation, history, and dirty-state protections.

The palette editor maintains its own dirty state and Save button.

Both editors must participate in the application's tab-switch and shutdown protection so that unsaved palette changes cannot be discarded silently.

Treat YAML and QML as independent persistence operations. The palette's atomic save is conditional on validated YAML, but no cross-file rollback or transaction manager is required.

### 6.5 Registration

Add Theme to LandWeaver's application tab registration.

Use the existing configuration-file resolution infrastructure for both files.

The reclassification YAML is an upstream LiteBuild configuration file, not a direct Render input. The Theme tab must not require it to be declared as a false `Render-LandWeaver.INPUTS` dependency.

If either registered file cannot be resolved or read, disable the affected editor and report the error without preventing application startup or generating replacement configuration files.

**Deliverables:**

- `theme_tab.py`
- Thin `ThemeSettingsPanel` specialization
- LandWeaver tab registration changes
- Integration tests

**Acceptance:** Theme behaves like the existing Build and Render workspaces while containing substantially less orchestration code.

---

## 7. Testing and Verification

### Configuration tests

Verify valid configurations, required fields, empty default `ids`, NoData declarations, duplicate identifiers, invalid numeric ranges, negative source values, and `source_check` constraints.

### Raster regression tests

Compare existing and updated reclassification outputs for equivalent inputs.

Verify:

- Explicit source matches.
- Valid unmatched pixels.
- Source NoData values.
- GeoTIFF NoData metadata.
- Alpha values for valid, defaulted, and NoData pixels.

### Palette tests

Verify label editing and completion, immediate alphabetical re-sorting, row-identity preservation, color editing, read-only ID refresh, successful name-to-ID resolution, duplicate labels, missing YAML classes in QML, unknown QML labels, `void`/`default` coverage, dirty-state tracking, and atomic failed-save preservation.

### Theme integration tests

Verify both editors load correctly, YAML Save works independently, QML Save uses the latest validated saved YAML, ID displays refresh after Save/Revert/History, tab navigation protects unsaved changes, missing files disable only the affected editor, and a QML validation/write failure leaves the QML file unchanged even when a preceding YAML Save succeeded.

---

## 8. Explicitly Out of Scope

- Any tool execution such as Litebuild.  This is edit only.
- Bidirectional QML/YAML synchronization.
- Changes to the underlying raster-processing algorithms.
- Generic form-editor support for lists of dictionaries.

## 9. Final Acceptance Criteria

Implementation is complete when:

1. Every output category has an explicit YAML name and ID.
2. The same Cerberus schema validates configuration in GeoFramework and the reclassification runtime.
3. Reclassification preserves existing raster and alpha behavior.
4. The QML Palette editor displays entries vertically with editable names, read-only IDs, and editable colors.
5. QML IDs display from validated YAML and refresh after YAML lifecycle changes and label edits; QML Save obtains all IDs again from saved, validated YAML.
6. QML and YAML classes have exact one-to-one coverage, including `void` and `default`; unknown, missing, or duplicate labels prevent QML persistence.
7. Theme displays the existing YAML and QML editors side by side.
8. Existing save, validation, history, and dirty-state protections remain intact; QML writes are atomic and YAML saves are independent.
9. No new rendering or processing dependencies are introduced.
10. The Theme tab remains a thin composition and coordination layer.