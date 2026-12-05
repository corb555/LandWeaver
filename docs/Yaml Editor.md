# Improved YAML Configuration Editing

## Background

LandWeaver generates naturalistic geo-rasters using a large, complex YAML configuration file. The intended user is a GIS analyst or map 
designer who may have limited or no YAML expertise.

Even for an experienced YAML user, syntax errors in a large configuration can be difficult to diagnose. A YAML parser often reports 
the location where parsing finally became impossible rather than the location of the edit that actually caused the problem. In a 
large file, those locations can be far apart.

The YML Editor therefore does not normally expose the entire configuration as one unrestricted YAML document. Its custom editor 
presents a relatively small section or item at a time. Depending on the structure, that editing target may be shown as a form or 
as raw YAML.

In normal editing mode, the configuration has passed the complete validation pipeline before a section or item is presented.
The YML Editor therefore starts each constrained editing context from a known-good configuration and knows precisely which
portion the user is modifying. If initial validation fails, it instead opens the original complete source in a raw-text
recovery mode without assuming a known-good baseline.

This creates an opportunity to provide much stronger error handling than a general-purpose YAML editor.
ruamel.yaml can retain source locations and relate Cerberus document paths to source lines and columns.

The validator is shared by GeoFramework, LiteBuild, and LandWeaverServer. It returns structured diagnostics, not formatted
notifications or UI actions. LandWeaverServer performs its own strict validation and may serialize those diagnostics in
its existing NDJSON response protocol; the client reconstructs the same diagnostic objects and reuses its local reporting.
Full-file line/column and semantic paths belong to the shared diagnostics; local section/item positions are derived by the editor.

## Problem

The YML Editor does not currently make full use of this constrained editing model.

A malformed edit can be accepted when the user moves to another section, allowing the invalid YAML to propagate into the editor's 
working document. The user may then edit several additional sections before an operation such as Save, Preview, or Full Render 
finally performs authoritative validation.

By that point, The YML Editor has lost the most useful information it originally had: **which editing context introduced the error**.

A typical example is a very small edit:

```yaml
contrast: 0.8
```

accidentally becoming:

```yaml
contrast:1.0
```

The user may switch sections and continue working without seeing a blocking error. Later, validation can report a YAML syntax error at a full-document line far from the original `contrast` setting. Because  The YML Editor  normally shows only a small section of the configuration, that full-file line number may be difficult to relate back to the user's earlier edit.

Indentation errors have a similar problem. A one-space indentation mistake can be almost impossible to see visually, yet it may change the YAML structure or cause the parser to fail much later in the document.

These are trivial editing mistakes, but the current behavior can turn them into lengthy debugging problems.

The central problem is therefore not simply that YAML errors occur. It is that **the YML Editor currently allows a local error made in a known-good editing context to lose its locality before validation reports it**.

## Goals

The high-level goal is to turn YAML failures from **full-document debugging problems into local editing problems** by taking advantage of The YML Editor's constrained, known-good editing model.

### Preserve a known-good configuration state

In normal mode, every constrained editing target begins from a configuration known to be valid.

A failed edit must never become the baseline for subsequent editing contexts. Only a successfully validated candidate
may establish a new known-good state. The invalid candidate remains in the active editor so the user can repair it.

If the document is invalid on initial load, open the complete, unchanged YAML source in **Recovery mode** (raw-text editing).
Do not construct section/item navigation or form editors from an invalid document. After full validation succeeds, establish
a known-good baseline and switch to normal constrained editing. A failed edit made during normal editing must **not**
force a transition to Recovery mode: it stays in the active section or item.

### Validate before leaving an editing context

The YML Editor should validate changes when the user attempts to leave the current editing context rather than allowing malformed YAML to propagate into later sections.

Leaving can include actions such as:

* selecting another section or item
* switching application tabs
* saving
* starting a Preview
* starting a Full Render
* exiting the application

If validation fails, the user should remain in the editing context that introduced the error.

This allows The YML Editor to know that the failure was caused by the current edit even when the YAML parser reports the problem later in the document.

### Make  YAML conventions explicit and enforceable

The YML Editor YAML should have a formal indentation convention:

* spaces only
* indentation must use multiples of two spaces

Odd indentation is a configuration syntax error, not merely a formatting warning.

This gives the editor a simple and reliable way to catch common one-space indentation mistakes locally.

### Provide shared, structured, navigable validation information

The shared validator should return a serializable validation result containing normalized configuration on success and
structured diagnostics on failure. Callers decide how to handle those diagnostics. Fields include, where available:

* semantic/document path
* source line and column
* human-readable location
* validation type or rule
* message
* suggestion
* severity
* stable diagnostic code
* configuration filename (without exposing unnecessary server filesystem paths)

The result and diagnostic structures must support lossless JSON serialization/deserialization, preserving mixed string/integer
semantic path components. The UI should not need to parse human-readable exception messages to determine where an error occurred.

YAML parser locations and Cerberus document paths should be related back to the original YAML source whenever possible.

### Localize errors to the visible editing target

The YML Editor should use the known relationship between the visible snippet and the complete configuration to translate full-document locations into local editor locations.

If the parser reports an error within the current snippet, the editor should navigate directly to the corresponding local line and column.

If the parser reports an error after the current snippet, The YML Editor still knows that the current edit caused the failure because the document was valid before that edit. The later parser location should therefore not be presented as though it were necessarily the location of the mistake.

Instead, the user should be kept in the current editing target and told that the edit caused YAML parsing or validation to fail later in the document.

### Candidate-document source-location invariant
Every authoritative validation operation must use a consistent snapshot of the complete candidate YAML document.
1. Construct the complete candidate source by splicing the current editor changes into the working document.
2. Parse that candidate using ruamel.yaml, retaining source line and column metadata.
3. Validate the parsed candidate using Cerberus and semantic validation.
4. Resolve diagnostic document paths against the ruamel structure created from that exact candidate, not the original known-good document.
5. Translate the resulting candidate-document source positions into local editor positions using the current editing target's location in the spliced candidate.
The original known-good document may be used for structural comparisons and safe repair, but must never be used as the source-location authority for validating an edited candidate.
There is one further detail worth including: if YAML parsing fails, there may be no complete ruamel structure available. In that case, the validator reports the parser's available source positions, while the editor uses its knowledge of the current editing target to localize the failure.

### Safely repair a small set of unambiguous mistakes

Because each raw-YAML editing target begins from known-good source, The YML Editor can remember selected structural information about that baseline.

This may allow the editor to safely repair a very small set of mistakes when the intended structure is unambiguous. The primary example is restoring a missing space after a YAML mapping separator that was already known to be a mapping separator in the valid baseline.

The editor should not become a general YAML formatter or attempt to infer arbitrary structural intent.

In particular:

* arbitrary indentation should not be auto-corrected
* scalar content should not be rewritten merely because it contains a colon
* ambiguous structural changes should be left to YAML parsing and schema validation

### Improve contextual navigation, reporting, and recovery

Validation errors should be reported in terms of the editing context the user can actually see. Under GeoFramework, the
YAML editor does not own a separate results panel: it can focus/highlight the relevant source while the application status
service receives a concise summary via a signal and the shared console window receives detailed diagnostics. The validator
returns data only and never emits Qt signals or chooses a presentation destination.

Where possible, The YML Editor should:

* focus the offending local line
* highlight the relevant location
* distinguish direct syntax errors from schema errors
* identify formal indentation violations clearly
* surface useful structural-change hints when validation fails
* avoid directing the user to a misleading full-document line outside the current snippet

The goal is not merely to report that the configuration is invalid, but to make the next corrective action obvious.

## Design constraints

Shared ruamel.yaml parsing, Cerberus schema validation, and domain semantic validation remain authoritative. The editor does not replace them or attempt to independently determine arbitrary YAML semantics.

Lifecycle detection and editor policy should remain separate. The component that observes a section change, tab change, application close, Preview request, or other leave event is responsible for detecting that event. The YAML editor is responsible for applying one consistent validate/repair/commit policy and determining whether the transition may continue.

The existing distinction between form-based editing and raw-YAML editing should also remain. Form editors participate in the same validation and leave lifecycle, but raw-YAML-specific structural snapshots, source-line diagnostics, and constrained repairs should only be applied where appropriate.

### Shared validation and client/server responsibilities

The validation system is independent of UI frameworks, execution engines, and output destinations:

* **Shared validator:** apply the two-space indentation contract, parse with ruamel.yaml and retain source provenance,
  validate/normalize with Cerberus, apply domain semantic validation, and return a structured `ValidationResult` with
  diagnostics. Its generic core can serve different domains; render-specific semantic rules belong to a domain extension.
* **GeoFramework caller:** decide whether to allow an edit/transition; translate full-document positions into current
  editor coordinates; emit concise status messages via the application status signal; and send diagnostic details to the
  framework console. Highlighting and focus remain in the editor.
* **LiteBuild caller:** handle the same result through its CLI/build lifecycle and chosen reporting format.
* **LandWeaverServer caller:** validate strictly before constructing renderer runtime specifications; reject invalid
  render requests; serialize diagnostics in the **existing NDJSON client/server protocol**. The server does not format
  Qt messages or determine editor navigation.
* **LandWeaver client receiving a server response:** deserialize the diagnostic payload back into the shared model and
  pass it through the same status/console/editor reporting path used for local validation. A complete diagnostic list may
  travel in one NDJSON message, associated with its originating render request.

The render request identifies its configuration by **filename**, not an arbitrary directory used for file access. The
server resolves the file using its own configured render-config directory. A future request may also include the
client's expected directory **solely for comparison** against the server's configured directory; a mismatch rejects the
request. The server must never use the client-supplied directory for file access. Filename traversal and escaping
symlinks must be rejected. The client and server run as separate processes on the same host and intentionally share
local configuration and raster files; remote-machine deployment is not required.

### Initial-load recovery and mode transitions

* **Normal mode:** a fully validated baseline exists. Present constrained section/item editors and forms. Validate the
  complete candidate before committing any editing target or permitting a dependent action.
* **Recovery mode:** initial loading fails indentation, YAML parsing, schema, or semantic validation. Display the entire
  original document as raw YAML, preserving source exactly; use full-document coordinates, permit corrections and
  revalidation, and prevent Preview/Full Render while invalid. Do not infer editable section/item structure from an
  invalid document.
* **Recovery → Normal:** a successful full validation establishes the first known-good baseline and permits normal
  section/item navigation without discarding corrected source.
* **Normal edit fails:** keep the user in the current editing target, preserve the invalid candidate separately from
  the known-good baseline, and block the requested transition; do not enter Recovery mode.

### Validation and commit transaction

The editor prepares a candidate without mutating its known-good baseline, applies only permitted unambiguous repairs,
validates the **complete** candidate, and commits it only if validation succeeds. Otherwise the user's current edit is
retained in place for correction and the baseline remains unchanged. Lightweight feedback may run while typing, but
full semantic validation is required before the commit/leave decision rather than on every keystroke.

## Intended outcome

The YML Editor has information that a generic YAML editor does not:

* the source was known-good before editing began
* the current editing scope is known
* the relationship between that scope and the full document is known
* the application controls when the user leaves that scope
* validation can provide structured source and semantic locations
* the editor can retain limited information about the original structure

The improved editor should use that information to ensure that a small local mistake remains a **small local problem**.

A malformed edit should be detected before the user moves on, should never silently become the baseline for later work, and should be presented using the editing context in which it was created rather than forcing the user to debug the entire YAML document.


## A) YAML editor specs

### 1. YAML validation strategy and contract

* Defines the authoritative validation pipeline:

  * The YML Editor indentation rules
  * ruamel.yaml parsing with source-location provenance
  * Cerberus schema validation and normalization
  * domain semantic validation
* Defines  The YML Editor indentation contract:

  * spaces only
  * indentation must always use an even number of spaces
  * odd indentation is a blocking syntax error, not merely a style warning
* Defines the structured validation/error model exposed to callers:

  * semantic/document path
  * source line/column where available
  * human-readable location
  * message
  * suggestion
  * severity
  * validation rule/type and stable code where useful
  * JSON/NDJSON-safe serialization of complete results and diagnostics
* Defines how ruamel.yaml source locations and Cerberus document paths are mapped back to YAML source.
* Defines fallback source-location behavior for errors involving missing fields or parent-level schema failures.
* Defines the **known-good document invariant** and initial-load Recovery mode:

  * constrained editing targets are presented only from a validated normal-mode baseline
  * an invalid initial document opens intact in full-document raw-text Recovery mode
  * only successful validation/commit establishes a new known-good state
  * failed validation must never mutate the known-good document or discard the edited candidate
* The shared validator is presentation-independent and execution-independent: callers own reporting, gating,
  navigation, and transport. The generic validator belongs in shared configuration infrastructure, with
  domain-specific semantic validation kept separate from GeoFramework UI code.

### 2. “Leave” detection and handling

* Defines what counts as leaving an editing context:

  * section change
  * item change
  * tab change
  * application exit
  * Preview
  * Full Render
  * Save where applicable
* Defines which component detects each leave event.
* Defines a common editor-level leave/commit operation invoked by those callers.
* Defines the sequence for leave:

  * prepare current editor candidate
  * perform any allowed constrained repair
  * validate
  * commit only on success
  * allow or block the requested transition
* Defines allow/block/cancel behavior.
* Defines how dirty-state/save behavior interacts with leave.
* A failed leave must leave the current editing target and known-good document state intact.
* This is lifecycle/control-flow policy, not YAML-specific error presentation.

### 3. YAML editor error handling

* Defines how raw YAML editors respond to validation success and failure.
* Defines source-span and full-document-to-local-line translation.
* Defines known-good structural snapshots for applicable raw-YAML editing modes.
* Defines safe `: ` auto-repair using known structural mapping separators.
* Defines indentation diagnostics:

  * odd indentation is a direct validation error
  * even-numbered indentation changes are allowed structurally but may be surfaced as diagnostic hints when validation fails
  * arbitrary indentation is never auto-corrected
* Defines handling for parser/validator locations:

  * inside the current snippet
  * after the current snippet
  * unexpectedly before the current snippet
* Defines local editor navigation and highlighting, and delegates application reporting to GeoFramework:
  concise status-line signals and detailed console diagnostics. The YAML editor must not own a replacement
  validation-results panel once GeoFramework reporting is available.
* Defines behavior differences for:

  * form editor
  * item YAML
  * section YAML
  * multi-section YAML
  * full-YAML mode
* Form editors participate in the leave/validation contract but generally do not use raw-YAML structural repair or snapshot logic.

---

# B) High-level work items

### 1. Improve the shared validator’s source-location data

* Preserve structured Cerberus `document_path`.
* Add YAML source line/column where possible by mapping parsed YAML nodes back to source text.
* Keep these concepts distinct:

  * semantic/document path
  * source location
  * human-readable location
* Preserve ruamel.yaml line/column information as structured data.
* Define source-location fallback behavior for missing fields and parent-level errors.
* Avoid relying on parsing human-readable error strings for navigation.

### 2. Define and implement the common validation result and diagnostic contract

* Defined by YAML validation spec #1.
* Update the shared validation result/error objects to expose the agreed structured fields.
* Keep all consumers independent of ruamel.yaml and Cerberus internals.
* Include normalized data on success and stable, typed diagnostics on failure.
* Provide lossless serialization/deserialization to JSON-compatible objects, used for LandWeaverServer NDJSON
  responses as well as ordinary in-process validation.
* Keep display routing and execution decisions outside the validator.

### 3. Integrate domain semantic validation and server transport

* Define a shared, Qt-independent validation pipeline with pluggable domain semantic checks.
* Ensure GeoFramework, LiteBuild, and LandWeaverServer consume the same structured result contract while retaining
  their own validation rules where domains differ.
* LandWeaverServer strictly revalidates the configuration it loads; it never trusts prior client validation.
* Return serialized diagnostic lists over existing request-correlated NDJSON messages, not formatted display text.
* Reconstruct the same diagnostic model client-side and reuse normal GeoFramework reporting.
* Resolve render configuration by server-controlled directory plus validated filename. A future client-supplied
  directory serves only as a consistency check, never as a file access path.

### 4. Add initial-load Recovery mode

* If initial full validation fails, display original full-document text in the raw YAML editor.
* Disable section/item navigation and forms until validation succeeds; retain full-file line/column diagnostics.
* Send a concise status summary through the framework status signal and details to its console.
* Keep source text editable and revalidatable; do not permit Preview or Full Render while invalid.
* On successful full validation, establish the known-good baseline and enter normal constrained editing.
* A newly invalid edit during normal mode remains local and does not trigger Recovery mode.

### 5. Add editor-target source metadata

* When an editable target is presented, record where it came from in the authoritative full document.
* Track enough source information to translate full-document validator locations into local editor locations.
* Support:

  * section targets
  * item targets
  * multi-section targets
  * full-document targets
* Keep this metadata tied to the current known-good baseline.

### 6. Add known-good structural snapshots for raw YAML editors

* Record baseline indentation for existing lines for later change diagnostics.
* Record actual YAML mapping separators structurally using YAML parsing/tokenization rather than textual colon scanning.
* Do not treat arbitrary colons inside scalar values as mapping separators.
* Use baseline information only where the current edited target can still be confidently related to that known-good baseline.
* Do not apply raw-YAML snapshot logic to form-backed editors unless there is a specific need.
* Do not use snapshots to automatically restore arbitrary indentation.

### 7. Implement constrained auto-repair and local structural checks

* Safely restore missing whitespace after a mapping separator when the known-good baseline proves that separator is structural.
* Do not modify scalar colons such as `"12:30"`.
* Enforce the YML Editor indentation contract:

  * tabs invalid
  * odd leading-space counts invalid
* Do not auto-correct indentation.
* Treat valid even-numbered indentation changes as diagnostic hints when later validation fails.

### 8. Fix current section/item leave validation

* Treat this as a specific existing behavioral fix.
* Section/item switching must validate the complete candidate configuration before accepting the edited target.
* If validation fails:

  * remain in the current section/item
  * do not commit it as the new known-good state
* Only successful validation allows the section/item transition.
* Verify that malformed YAML can no longer be committed and then carried through several subsequent sections before Save discovers it.

### 9. Generalize the editor-level leave/commit lifecycle

* Create one common editor operation for leaving the current editing context.
* Have all relevant callers invoke it:

  * section selection
  * item selection
  * application tab change
  * Preview
  * Full Render
  * Save
  * application close
* The module that observes the event remains responsible for detecting it.
* `YamlSettingsPanelBase` owns validation/repair/commit policy and returns whether the transition may continue.
* Failed leave must not mutate the known-good document.

### 10. Improve error navigation and messaging

* If the reported source error is inside the active snippet:

  * translate it to local line/column
  * navigate/focus the corresponding location
* If the parser reports an error after the active snippet:

  * state that the current edit caused parsing/validation to fail later in the document
  * do not imply that the later reported line is the likely edit location
  * keep the user in the current target
  * surface structural-drift hints where useful
* If an error is unexpectedly reported before the active snippet:

  * treat that as an invariant/state issue requiring special handling rather than misleading navigation
* Improve highlighting so formal indentation violations are visually obvious as well as validation-blocking.

### 11. Handle editor modes explicitly

* **Form editor**

  * structured serialization
  * participates in common validation/leave lifecycle
  * no normal raw-YAML repair/snapshot behavior
* **Single item/section YAML**

  * strongest source localization
  * known-good snapshot
  * safe mapping-space repair
  * indentation diagnostics
* **Multi-section YAML**

  * source-range-aware localization where possible
  * reduced assumptions where edits cross structural boundaries
* **Full YAML / Recovery mode**

  * authoritative whole-document validation
  * normal source line/column navigation
  * fewer constrained-editor assumptions

### 12. Verify lifecycle and failure coverage

Test malformed edits while leaving through:

* section selector
* item selector
* application tab switch
* Preview
* Full Render
* Save
* application close

Also explicitly test:

* missing space after a structural mapping colon
* scalar colons such as `"12:30"`
* odd indentation
* intentional even-level indentation changes
* errors whose parser location is inside the snippet
* errors whose parser location occurs later in the document
* schema errors on existing fields
* required/missing-field schema errors
* form-backed editing
* initially malformed or schema/semantically invalid configurations entering Recovery mode
* successful recovery transitioning to section/item navigation without losing edits
* client and server producing equivalent structured diagnostics on the same invalid render configuration
* NDJSON diagnostic serialization/deserialization preserving document paths, locations, codes, and suggestions
* server rejection of mismatched expected config directory or unsafe filename
* concise GeoFramework status-line message and detailed console reporting with source highlighting

Primary acceptance criterion:

> **Malformed YAML must never silently propagate through multiple editing contexts. Every successful leave preserves the invariant that the committed document is known-good.**

## Testing — Fuzz Injection

Our suite of geo tools depends heavily on large, complex YAML configuration files. Safe editing and trustworthy diagnostics are critical product requirements: if users cannot confidently modify configurations and recover from mistakes, the tools will be difficult to use successfully. This justifies investing in a dedicated, automated **YAML fuzz injector** alongside conventional unit and integration tests.

### Purpose and approach

The fuzz injector starts with **known-good, fully validated YAML files** drawn from representative LandWeaver, LiteBuild, and other geo-tool configurations. It introduces a controlled mutation, runs the **shared authoritative validator**, and checks the returned structured diagnostics against an expected outcome. The aim is not simply to confirm that invalid YAML is rejected; it is to verify that the **diagnostic is correct, actionable, and located accurately**, including source line and column whenever the location is knowable.

Each test case must record the original file, mutation type, random seed, exact edit location and changed text, expected validation category/code, and expected source position or permitted location range. A deterministic seed and saved mutated artifact must make every failure reproducible.

### Mutation categories

Prefer **one mutation per case** initially so the expected causal error is unambiguous. Add multi-mutation cases separately to test error aggregation and resilience without making precise expectations artificially brittle.

* **YAML syntax:** remove the space after a known mapping colon, break quotes or brackets, corrupt list markers, introduce duplicate keys, or alter indentation.
* **Indentation conventions:** introduce tabs or odd leading-space counts; separately exercise structurally valid even-space changes.
* **Schema violations:** delete required fields, change scalar types, introduce unknown keys, or supply out-of-range or otherwise invalid values.
* **Semantic violations:** change references to nonexistent factors, surfaces, sources, modifiers, or pipeline targets; introduce invalid combinations that pass parsing and basic schema checks.
* **Non-errors and ambiguity:** mutate comments, whitespace, quoted colons such as `"12:30"`, and legitimate values to verify the validator does not report false positives or incorrectly infer a repair.
* **Source-location drift:**
- Insert lines before and within an edited section.
- Delete lines before and within an edited section.
- Change the number of lines in a mapping or list.
- Verify that Cerberus and semantic diagnostic locations correspond to the new candidate, including the correct line and column.
- Verify that translating those locations into the visible editor yields the correct local position.

### Diagnostic correctness and location checks

The test harness compares the validator's structured result with an independently defined expectation, including:

* Correct success/failure status, severity, validation stage, and rule/code.
* Correct semantic `document_path` for schema and semantic errors.
* Correct **full-file line and column** for errors with an identifiable offending token or node; use a documented parent/nearest-node fallback for missing fields or errors without an exact token.
* Consistent one-based line/column conventions and accurate source mapping after insertions or deletions shift subsequent lines.
* Helpful messages and suggestions without incorrectly claiming the parser's eventual failure point is necessarily the location of the edit.
* Correct distinction between an actual source location and the editor's **local section/item position**, which must be derived by the caller rather than invented by the validator.

**Important:** A YAML parser may report the point where parsing became impossible, not the injected error location. The fuzz injector must record and compare both the **mutation origin** and the **reported diagnostic position**. A test must not automatically fail merely because these differ; instead, assert the appropriate contract for that mutation: exact token location when available, a defensible fallback, or an explicit later-parser-location result that the constrained editor can contextualize.

### Editor and client/server integration checks

In addition to direct validator tests, run selected injected cases through the editor lifecycle: initial-load Recovery mode, section/item leave blocking, preservation of the known-good baseline, local cursor/highlight translation, and successful correction. Confirm that an invalid edit never becomes the baseline for a subsequent editing context.

Run equivalent invalid render configurations through local and LandWeaverServer validation and compare the **structured diagnostic content**. Round-trip those diagnostics through the existing NDJSON transport format and verify that no paths, line/column values, codes, severities, or suggestions are lost. GeoFramework, LiteBuild, and the server remain responsible for how they display or act on the resulting diagnostics.

### Execution, coverage, and acceptance

* Maintain a curated corpus of real, known-good configuration files and a version-controlled set of deterministic mutation cases with expected results.
* Support seeded random mutations to discover additional failures; preserve every interesting failure as a small reproducible regression case.
* Report coverage by mutation category, validation stage, configuration type, and diagnostic-location outcome; track false negatives, false positives, incorrect paths, and inaccurate line/column reporting separately.
* Never modify production configuration files: fuzz only isolated copies, and make it easy to inspect the before/after diff and returned diagnostics.
* Include the deterministic corpus in routine regression tests; run larger randomized campaigns separately as validation and editor behavior evolve.

**Primary acceptance criterion:** A known-good YAML configuration subjected to a deliberate invalid mutation should produce a reliable, structured, useful diagnostic, with a correct semantic path and the most accurate defensible source location. Failures must be reproducible, and the editor must retain enough context to help the user correct the actual edit.

Overall responsibility remains nicely segmented:

**The shared validator returns authoritative structured results; the editor state tracks known-good content and the current editing target; the leave mechanism commits only validated candidates; and each caller independently handles diagnostics and execution decisions. GeoFramework reports via its status line and console, while LandWeaverServer transports the same diagnostics over NDJSON.**


# YAML Editor — Navigation and Related Sections

## 1. Overview

The YAML editor has two complementary navigation capabilities:

1. **Arbitrary-depth navigation:** Allow users to navigate and edit YAML sections at any depth in the document hierarchy.
2. **Semantic Related sections:** Identify and display configuration sections that are logically related, even when they are located in different branches of the YAML hierarchy.

These enhancements address a fundamental usability problem: **the structure of a YAML file does not necessarily match how users think about the configuration.**

For example, a user tuning the `RasterizeRivers` step wants to inspect its workflow definition, default parameters, and profile-specific overrides without manually navigating between `WORKFLOW`, `PARAMETERS`, and `PROFILES`.

The YAML document remains the authoritative source of configuration. Related sections are alternative views into that document, not copies of its data.

## 2. Design Principles

- **Generic framework:** GeoFramework must not contain hardcoded knowledge of LiteBuild steps, profiles, or LandWeaver noise definitions.
- **Single source of truth:** All editing operates on the same underlying YAML document.
- **Schema-driven semantics:** Applications describe relationships using metadata in their existing Cerberus schemas.
- **Structural navigation remains available:** Users can always navigate according to the original YAML hierarchy.
- **Preserve YAML fidelity:** Retain comments, ordering, quoting, and formatting wherever possible.
- **Reuse existing editing infrastructure:** Related sections use the same forms, validation, dirty-state tracking, and Save/Revert behavior as ordinary sections.
- **Progressive enhancement:** Existing schemas without semantic metadata continue to work.

---

# Part A — Arbitrary-Depth YAML Navigation

## 3. Current Limitation

The current editor supports navigation through a limited number of YAML hierarchy levels.

This works for simple documents but becomes restrictive for deeper configuration structures.

For example:

```yaml
PROFILES:
  USWest:
    PARAMETERS:
      CreateMbtiles:
        minzoom: 4
        maxzoom: 9
```

The user should be able to navigate directly to:

`PROFILES → USWest → PARAMETERS → CreateMbtiles`

The editor then displays only the selected section:

```yaml
CreateMbtiles:
  minzoom: 4
  maxzoom: 9
```

The depth of the YAML structure should not determine whether a section is independently editable.

## 4. Navigation Model

Represent the selected section as an arbitrary-length path of mapping keys.

Example:

```python
selected_path = (
    "PROFILES",
    "USWest",
    "PARAMETERS",
    "CreateMbtiles",
)
```

Navigation should be generated dynamically from the parsed YAML document.

### Behavior

- The first selector displays top-level YAML keys.
- Selecting a mapping containing child mappings makes another navigation level available.
- Navigation continues for as many levels as the document supports.
- When an ancestor changes, incompatible descendant selections are cleared.
- A selected node displays its own editable section.
- Mapping entries containing scalar values or scalar lists are valid leaf sections.
- Navigation must preserve the existing section-editor behavior.

For the initial implementation, navigation follows mapping keys. Navigating individual sequence elements by index is not required.

## 5. Navigation Presentation

The interface should not become excessively wide when navigating deeply nested structures.

The recommended presentation is a compact hierarchy of selectors or breadcrumbs, with the active path clearly visible.

Example:

`PROFILES / USWest / PARAMETERS / CreateMbtiles`

The implementation may retain dropdown selectors for choosing siblings while using breadcrumbs to communicate the complete path.

The selected section's content remains in the existing YAML/form editor.

### Navigation Refresh

When the document changes:

- Newly added mapping entries become available for navigation.
- Deleted entries disappear.
- Renamed keys update the available paths.
- The editor attempts to preserve the currently selected path.
- If the selected path no longer exists, navigate to the nearest existing ancestor.

Navigation must not require saving the document first.

## 6. Editing and Validation

Selecting a deeper section must not introduce a separate editing mechanism.

All changes continue through the existing document/session infrastructure.

Requirements:

- Edits affect only the selected YAML node.
- Existing strict/tolerant parsing and validation behavior remains authoritative.
- Validation errors retain their original file and line information.
- Unsaved changes remain tracked at document level.
- Save/Revert continues to operate on the complete document.
- Invalid YAML must not cause silent data loss or navigation to the wrong node.

If the document cannot be parsed sufficiently to identify its hierarchy, the editor should retain its existing raw editing and diagnostic behavior rather than fabricate navigation paths.

---

# Part B — Semantic Related Sections

## 7. Motivation

YAML organizes data structurally, but users frequently work with concepts that span multiple branches.

Consider this LiteBuild configuration:

```yaml
WORKFLOW:
  RasterizeRivers:
    REQUIRES:
      - ExtractAlignRivers
      - CreateDEM
    RULE:
      COMMAND: river-rasterize ... {PARAMETERS}

PARAMETERS:
  RasterizeRivers:
    min_width_m: 3
    max_width_m: 120

PROFILES:
  USWest:
    PARAMETERS:
      RasterizeRivers:
        max_width_m: 30
```

These three `RasterizeRivers` sections are semantically related:

- The workflow entry defines the executable step.
- The default parameters configure it.
- The profile entry overrides its parameters for USWest.

The user should be able to discover these relationships without knowing their physical YAML locations.

The existing Related panel already demonstrates this pattern for LandWeaver configuration, where a theme factor references a noise profile.

The enhancement generalizes that mechanism.

## 8. Semantic Schema Metadata

Extend the application's Cerberus schema with editor-specific semantic annotations.

Use a dedicated `x_editor` namespace:

```yaml
x_editor:
  semantic_type: step_name
  semantic_role: definition
```

### Semantic Type

`semantic_type` identifies the logical kind of an entity.

Examples:

- `step_name`
- `noise_profile`
- `theme_factor`

The values are application-defined strings.

GeoFramework does not need to know what these types mean.

### Semantic Role

`semantic_role` identifies how a node participates in a relationship.

Initially support:

- `definition` — Declares an identifiable entity.
- `reference` — Refers to an entity identified elsewhere.

Definitions and references having the same semantic type and identifier can be related.

For example:

```yaml
WORKFLOW:
  type: dict
  keysrules:
    type: string
    x_editor:
      semantic_type: step_name
      semantic_role: definition

PARAMETERS:
  type: dict
  keysrules:
    type: string
    x_editor:
      semantic_type: step_name
      semantic_role: reference
```

Here, the **mapping key** supplies the identifier.

`RasterizeRivers` under `WORKFLOW` defines an entity, while `RasterizeRivers` under `PARAMETERS` references that entity.

The same annotations can appear at arbitrary schema depths, including beneath `PROFILES/{profile}/PARAMETERS`.

### Scalar References

The same mechanism must support scalar values referring to named entities.

For example:

```yaml
noise_id:
  type: string
  x_editor:
    semantic_type: noise_profile
    semantic_role: reference
```

The YAML value, such as `fine_smooth`, supplies the identifier.

This preserves the existing LandWeaver relationship use case.

### Metadata Location

Annotations attach to the schema rule describing the actual value or key.

- In `keysrules`, the annotation describes mapping keys.
- On a scalar field, the annotation describes the scalar value.
- In nested mapping or sequence schemas, annotations may appear recursively.

The schema walker must retain enough context to distinguish key-based identifiers from value-based identifiers.

## 9. Cerberus Compatibility

The editor-specific annotations are not validation rules.

GeoFramework should maintain two representations:

**Extended schema**

The complete application schema, including `x_editor` metadata.

**Validation schema**

A cleaned representation containing only standard Cerberus rules and any existing registered application-specific validation rules.

Before passing the schema to Cerberus, recursively remove `x_editor` metadata from a copy.

This preprocessing must handle nested schema structures, including:

- `schema`
- `keysrules`
- `valuesrules`
- Nested dictionary and list definitions
- Logical validation-rule branches, where applicable

The preprocessing must not modify the original extended schema.

The same cleaned schema should be used consistently wherever Cerberus validates configuration data.

Existing Cerberus validation semantics must remain unchanged.

## 10. Related-Section Discovery

GeoFramework builds a semantic index from the parsed YAML document and its extended schema.

Conceptually, each indexed occurrence includes:

```python
SemanticOccurrence(
    semantic_type="step_name",
    semantic_role="reference",
    identifier="RasterizeRivers",
    path=("PARAMETERS", "RasterizeRivers"),
)
```

The index contains occurrences, not duplicated YAML content.

### Discovery Rules

1. Walk the YAML document alongside its schema.
2. Identify nodes carrying semantic annotations.
3. Extract their identifier from the mapping key or scalar value, as appropriate.
4. Record their complete YAML path.
5. Group occurrences by semantic type and identifier.
6. Expose matching occurrences to the Related panel.

A selected node may have multiple related occurrences.

Relationships are bidirectional: selecting a definition finds references, and selecting a reference finds its definition and other references.

Do not relate nodes solely because their text matches. Their semantic types must also match.

### Schema Resolution

The semantic walker must support dynamic mappings described by Cerberus `keysrules` and `valuesrules`.

This is essential for documents whose keys are application-defined names, such as:

`WORKFLOW/RasterizeRivers`

and

`PROFILES/USWest/PARAMETERS/RasterizeRivers`

The relationship index must use the current document, including unsaved but successfully parsed edits.

If schema resolution is ambiguous or a section cannot be parsed, omit unreliable relationships rather than guessing.

## 11. Related Panel Presentation

Retain the existing collapsible Related panel.

When a section is selected, discover its semantic relationships and display the corresponding configuration sections.

For `WORKFLOW/RasterizeRivers`, Related could present:

**Default Parameters**

`PARAMETERS / RasterizeRivers`

**Profile Override — USWest**

`PROFILES / USWest / PARAMETERS / RasterizeRivers`

**Profile Override — USWest2**

`PROFILES / USWest2 / PARAMETERS / RasterizeRivers`

The panel should:

- Clearly identify the source path of each related section.
- Reuse existing YAML/form presentation components.
- Allow navigation to a related section.
- Avoid duplicating the currently selected section.
- Preserve the ability to collapse the panel.
- Remain compact when no related sections exist.

### Managing Many Related Occurrences

A step may have overrides in many profiles.

To avoid an excessively long Related panel, group occurrences by their logical context when that context is available.

For LiteBuild, the application can supply a profile selector or grouping label through a small integration adapter.

The initial generic implementation may simply list discovered occurrences with their YAML paths.

The relationship engine must not hardcode profile-specific grouping behavior.

## 12. Related Editing Behavior

Related sections represent live views into the same document.

They must not maintain independent configuration copies.

Requirements:

- Editing a related section updates its original YAML node.
- All changes use the existing validation pipeline.
- Related edits participate in ordinary dirty-state tracking.
- Save/Revert operates on the full document.
- A related section and its hierarchy-based view always resolve to the same underlying node.
- Invalid edits must not silently corrupt unrelated sections.

For the initial implementation, Related may offer navigation to a related section rather than an additional inline editor.

Inline editing can be enabled where the existing Related infrastructure already supports it safely.

The primary objective is semantic discovery and navigation, not introducing a second editing system.

## 13. Missing Related Sections

There is an important distinction between an existing reference and a potential reference.

For example, `PROFILES/USWest/PARAMETERS/RasterizeRivers` may not exist yet.

A semantic index of actual YAML nodes can discover only existing sections.

The first implementation should not attempt to infer or create missing sections automatically.

Future application-specific enhancements may define:

- Valid containers for additional references.
- Profile-specific override creation.
- Template-based insertion.
- Creation of an override containing only modified values.

These features must be explicitly driven by application rules, not inferred from matching identifier names alone.

---

# Part C — Integration and Architecture

## 14. Component Responsibilities

| Component | Responsibility |
|---|---|
| YAML document/session | Own the authoritative parsed and editable document |
| Hierarchy navigator | Resolve and select arbitrary-depth YAML paths |
| Schema metadata extractor | Retain and interpret `x_editor` annotations |
| Cerberus schema preprocessor | Produce the validation-only schema |
| Semantic index | Discover definitions and references |
| Related panel | Present related occurrences and provide navigation |
| Application integration | Supply semantic annotations and optional presentation context |
| Existing validator | Enforce syntax, schema, and semantic correctness |

Navigation and Related must share the same document session and path-resolution mechanism.

The semantic index can be rebuilt when the document changes. Initially, prefer a straightforward full rebuild over a complicated incremental index.

For typical configuration files, this should be inexpensive.

Avoid rebuilding the index on every keystroke if parsing is already debounced by the existing editor.

## 15. Relationship to Copy/Paste Below

The previously discussed Copy/Paste enhancement remains a separate feature.

Its contract is:

- Copy a structurally supported named YAML section.
- Navigate to another section.
- Paste the copied section as a sibling immediately below the selected entry.
- Match the destination's indentation.
- Reject duplicate sibling keys.
- Select the newly inserted section.
- Treat insertion as one undoable operation.

Arbitrary-depth navigation makes this feature considerably more useful.

Related navigation may eventually provide convenient access to the destination, but the mechanisms should remain independent.

The Related feature does not require implementing Copy/Paste, and Copy/Paste does not require semantic annotations.

## 16. Acceptance Tests

### Arbitrary-Depth Navigation

1. Navigate to a top-level mapping.
2. Navigate to a mapping four or more levels deep.
3. Display and edit a selected deep section.
4. Change an ancestor selection and correctly reset descendants.
5. Add, rename, and delete mapping entries; verify navigation updates.
6. Preserve selected paths after ordinary edits.
7. Fall back safely when the document cannot be parsed.
8. Preserve comments, formatting, validation, and dirty-state behavior.

### Schema Metadata

1. Load an extended Cerberus schema containing `x_editor`.
2. Strip metadata recursively before validation.
3. Retain the complete extended schema for editor use.
4. Verify schemas without annotations behave as before.
5. Verify metadata under `keysrules`, `valuesrules`, and nested `schema`.
6. Verify ordinary Cerberus errors remain unchanged.

### Related Discovery

1. Identify a mapping-key definition of type `step_name`.
2. Find matching key-based references in other mappings.
3. Find references several hierarchy levels deep.
4. Identify a scalar reference such as `noise_id`.
5. Verify references with different semantic types do not match.
6. Navigate from a definition to its references.
7. Navigate from a reference to its definition.
8. Refresh relationships after document edits.
9. Avoid showing duplicate occurrences.
10. Handle missing or malformed sections safely.

### Related Editing

1. Open a related section and verify it resolves to the original document node.
2. Modify a related value and verify the hierarchy view reflects the change.
3. Verify ordinary validation and dirty-state behavior.
4. Verify Save/Revert remains consistent.
5. Confirm no independent copy of the related data is persisted.

## 17. Implementation Sequence

### Phase 1 — Arbitrary-Depth Navigation

Generalize the existing section selector to resolve arbitrary mapping paths.

Preserve the existing editor, validation, and document session mechanisms.

### Phase 2 — Extended Schema Metadata

Introduce `x_editor` annotations and a recursive schema preprocessor.

Confirm that existing applications remain compatible with Cerberus validation.

### Phase 3 — Semantic Index and Related Navigation

Index semantic definitions and references and connect the results to the existing Related panel.

Initially emphasize discovery and navigation rather than automatic editing or creation.

### Phase 4 — Application Integration

Annotate LiteBuild step names and LandWeaver noise-profile references.

Verify that the same generic mechanism supports both applications.

### Phase 5 — Optional Enhancements

Consider richer related-section presentation, profile filtering, missing-override creation, and Copy/Paste Below as independently scoped enhancements.

---

## 18. Non-Goals

The initial implementation will not:

- Introduce a new YAML document model.
- Change LiteBuild or LandWeaver configuration formats.
- Replace Cerberus validation.
- Support arbitrary semantic relationship expressions or queries.
- Infer relationships from matching strings without schema annotations.
- Automatically create missing references or overrides.
- Require per-sequence-element navigation.
- Introduce a separate unified effective-parameter editor.
- Depend on Copy/Paste implementation.

## Summary

The two enhancements address different but complementary needs.

**Arbitrary-depth navigation** lets users reach any supported YAML mapping directly.

**Semantic Related sections** let users discover relevant configuration without needing to understand where it lives in the YAML hierarchy.

The schema's `x_editor` annotations provide a reusable way to express these relationships while keeping the generic editor independent of application-specific concepts.

Together, these changes extend the existing GeoFramework YAML editor rather than replace it.
