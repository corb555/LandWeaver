Configuration Module Refactor — Revised High-Level Design
Status: Server cleanup and ruamel migration complete
Next phase: Consolidate LandWeaver configuration handling and GeoFramework editing integration.
1. Purpose
Simplify configuration handling across LandWeaverServer, LandWeaver, and GeoFramework by establishing clear ownership, eliminating duplicate classes, and using one authoritative interpretation of configuration data.

The current implementation has three overlapping rendering configuration classes:
- LandWeaverServer RenderConfig — authoritative rendering configuration.
- LandWeaver RenderConfig — older duplicate of the Server class.
- LandWeaver RenderConfig2 — tolerant configuration class used by editing and palette tools.
LandWeaver also contains an editable ConfigDocument that overlaps with both Server configuration loading and GeoFramework editing functionality.

The refactor eliminates these redundancies without redesigning the rendering engine.
Objectives
1. One authoritative rendering configuration implementation.
2. Consistent YAML parsing and validation between client and Server.
3. Generic configuration editing in GeoFramework.
4. Strict separation between application integration and reusable infrastructure.
5. Minimal changes to the functioning Server.
2. Architectural Boundaries
2.1 Three domains
Domain	Responsibility
LandWeaverServer	Generic raster rendering, runtime configuration, source resolution, and job execution
GeoFramework	Generic PySide6 application infrastructure, configuration editing, recovery, and history
LandWeaver	Application-specific UI, workflow integration, configuration selection, palettes, and inspection

LandWeaver may depend on both LandWeaverServer and GeoFramework.

Neither LandWeaverServer nor GeoFramework may depend on LandWeaver. They also must not depend on each other.
2.2 Server organization
LandWeaverServer has two major subsystems:
- Pipeline: Orchestrates jobs, workers, shared memory, execution, and data movement.
- Render: Implements raster-rendering behavior using an engine/library architecture.
The Render subsystem legitimately contains domain abstractions including pipelines of rendering operations, factors, surfaces, noise, and compositing.

These are generic rendering concepts, not LandWeaver application-specific functionality.

The refactor does not change this organization or the engine/library pattern.
2.3 Dependency direction
#chatgpt-mermaid-_r_ok0_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_ok0_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_ok0_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_ok0_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_ok0_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_ok0_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_ok0_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_ok0_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_ok0_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_ok0_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok0_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok0_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_ok0_ p{margin:0;}#chatgpt-mermaid-_r_ok0_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_ok0_ .label text,#chatgpt-mermaid-_r_ok0_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ .node rect,#chatgpt-mermaid-_r_ok0_ .node circle,#chatgpt-mermaid-_r_ok0_ .node ellipse,#chatgpt-mermaid-_r_ok0_ .node polygon,#chatgpt-mermaid-_r_ok0_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .rough-node .label text,#chatgpt-mermaid-_r_ok0_ .node .label text,#chatgpt-mermaid-_r_ok0_ .image-shape .label,#chatgpt-mermaid-_r_ok0_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_ok0_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .rough-node .label,#chatgpt-mermaid-_r_ok0_ .node .label,#chatgpt-mermaid-_r_ok0_ .image-shape .label,#chatgpt-mermaid-_r_ok0_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_ok0_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_ok0_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok0_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok0_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-_r_ok0_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_ok0_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_ok0_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_ok0_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-_r_ok0_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_ok0_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok0_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_ok0_ .icon-shape,#chatgpt-mermaid-_r_ok0_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_ok0_ .icon-shape p,#chatgpt-mermaid-_r_ok0_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-_r_ok0_ .icon-shape .label rect,#chatgpt-mermaid-_r_ok0_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_ok0_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_ok0_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_ok0_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_ok0_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_ok0_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_ok0_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_ok0_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_ok0_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok0_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_ok0_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok0_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_ok0_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_ok0_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_ok0_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_ok0_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .node rect,#chatgpt-mermaid-_r_ok0_ .node circle,#chatgpt-mermaid-_r_ok0_ .node ellipse,#chatgpt-mermaid-_r_ok0_ .node polygon,#chatgpt-mermaid-_r_ok0_ .node path{fill:rgb(0, 40, 77);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_ok0_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_ok0_ .mermaid-decision .label-container{fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_ok0_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_ok0_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok0_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}LandWeaverApplication integrationLandWeaverServerRendering + configurationGeoFrameworkEditing + history





3. Configuration Model
The design distinguishes three related responsibilities.
Responsibility	Owner	Implementation
YAML parsing	LandWeaverServer shared loader	ruamel.yaml
Rendering semantics and validation	LandWeaverServer	RenderConfig
Editing and persistence	GeoFramework	Generic configuration editor

LandWeaver connects these components without implementing another configuration model.
3.1 Common YAML semantics
LandWeaverServer has now migrated from PyYAML to ruamel.yaml.

Both client and Server must use the same parsing and validation behavior when interpreting rendering configurations.

LandWeaver accesses the Server's canonical configuration loader rather than maintaining an independent parser.

GeoFramework may use ruamel directly for generic structured editing, but the application's strict validation determines whether a configuration is valid for rendering.
3.2 Property structure versus text structure
The editor must preserve the configuration's logical property structure:
- Mappings and sequences.
- Keys and scalar values.
- Scalar data types.
- Unedited properties.
- List ordering and any other ordering with semantic significance.
The editor is not required to preserve the original textual presentation, including comments, whitespace, quotation choices, and indentation style.

This simplifies structured editing and serialization.

Recovery mode is the exception: the original raw text must remain available until a valid document can be reconstructed.
4. Target Module Ownership
Domain	Existing module	Decision
Server	common/yml_reader.py	Retain — ruamel migration complete
Server	render/config_document.py	Retain — read-only
Server	render/render_config.py	Retain — authoritative
GeoFramework	Configuration editor and history modules	Retain and adapt
LandWeaver	configuration/render_config.py	Eliminate
LandWeaver	configuration/render_config2.py	Eliminate
LandWeaver	configuration/config_document.py	Eliminate after migration
LandWeaver	Application configuration adapter	Add only if necessary

No new generic configuration framework is proposed. Reuse the existing Server loader and GeoFramework editor.
5. LandWeaverServer Configuration
5.1 ConfigLoader
Located in landweaverserver/common/yml_reader.py.

Responsibilities:
- Parse YAML with ruamel.yaml.
- Resolve !include references.
- Enforce existing project YAML conventions.
- Apply Cerberus schema validation.
- Apply normalization when requested.
- Translate syntax and validation errors into actionable diagnostics.
The existing public interfaces remain:
- read()
- read_yaml()
- parse_yaml()
- validate_text()
- validate()
Status: The ruamel migration is complete and working.

The uploaded Render and LiteBuild configurations have also passed YAML 1.2 compatibility comparisons.
5.2 ConfigDocument
Located in landweaverserver/render/config_document.py.

This remains a generic, read-only abstraction supporting configuration loading and section access.

Its unused editing functionality was removed in the previous refactor step.

Status: Cleanup complete and regression-tested.
5.3 RenderConfig
Located in landweaverserver/render/render_config.py.

This remains the single authoritative rendering configuration class.

Responsibilities include:
- Strict loading and validation.
- Construction of rendering runtime specifications.
- Representation of rendering factors, surfaces, noise, and operations.
- Asset file resolution.
- Raster source resolution.
- Support for standalone and manifest-based source definitions.
The Server consumes configurations but does not edit or persist them.

No substantial changes to the Server's RenderConfig are planned.
6. GeoFramework Configuration Editor
GeoFramework owns the generic editing experience.

It must not import Server or LandWeaver implementation classes.

LandWeaver supplies the necessary schema, loader, validation behavior, and application-specific metadata through an integration interface.
6.1 Normal loading
On opening a configuration:
1. Run the application-supplied strict loader.
2. If successful, initialize structured section editing.
3. If unsuccessful due to parsing or configuration validation, enter Recovery mode.
The normal editor works with a structured YAML property tree using ruamel.

It does not need a tolerant rendering configuration class.
6.2 Document states
There are exactly two document states:
State	Definition
NORMAL	A valid configuration was successfully loaded
RECOVERY	The existing configuration file could not be loaded successfully because of parsing or validation failure

An invalid edited section is not a separate document state.
6.3 Normal editing
Normal editing retains the existing GeoFramework editor functionality:
- Section selection.
- DETAILS and FULL editing views.
- YAML and form editing.
- Related-section information.
- Dirty-state tracking.
- Validation diagnostics.
- Save, Revert, and navigation.
- Configuration history.
Editing is based on a previously validated configuration baseline.

The editor constructs a complete candidate document by applying the current edits to that baseline.
6.4 Invalid Section
An Invalid Section occurs when a user modifies a successfully loaded configuration and Save validation fails.

Required behavior:
- Remain in NORMAL state.
- Remain in the current editing mode and section.
- Preserve the user's invalid edits.
- Display validation diagnostics.
- Do not write invalid configuration to disk.
- Do not enter Recovery mode.
There are two ways to exit the invalid condition:
Action	Behavior
Revert	Discard unsaved edits and restore the last successfully loaded or saved baseline
Fix + Save	Correct the configuration until complete validation succeeds, then save

Revert does not need revalidation because the baseline was previously validated.
6.5 Recovery mode
Recovery mode is entered when the existing configuration file cannot be loaded successfully.

Because section boundaries and properties may be unreliable, the editor displays the entire raw YAML document.

Required behavior:
- Preserve original YAML text.
- Display the complete document.
- Disable section-based and form editing.
- Allow manual correction of the raw YAML.
- Validate the complete candidate on Save.
- Preserve unsuccessful edits and remain in Recovery mode if validation fails.
- Persist a successful repair and return to NORMAL state.
6.6 State transitions
#chatgpt-mermaid-_r_ok7_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_ok7_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_ok7_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_ok7_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_ok7_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_ok7_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_ok7_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_ok7_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_ok7_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_ok7_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok7_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok7_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_ok7_ p{margin:0;}#chatgpt-mermaid-_r_ok7_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_ok7_ .label text,#chatgpt-mermaid-_r_ok7_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ .node rect,#chatgpt-mermaid-_r_ok7_ .node circle,#chatgpt-mermaid-_r_ok7_ .node ellipse,#chatgpt-mermaid-_r_ok7_ .node polygon,#chatgpt-mermaid-_r_ok7_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .rough-node .label text,#chatgpt-mermaid-_r_ok7_ .node .label text,#chatgpt-mermaid-_r_ok7_ .image-shape .label,#chatgpt-mermaid-_r_ok7_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_ok7_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .rough-node .label,#chatgpt-mermaid-_r_ok7_ .node .label,#chatgpt-mermaid-_r_ok7_ .image-shape .label,#chatgpt-mermaid-_r_ok7_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_ok7_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_ok7_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok7_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok7_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-_r_ok7_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_ok7_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_ok7_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_ok7_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-_r_ok7_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_ok7_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_ok7_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_ok7_ .icon-shape,#chatgpt-mermaid-_r_ok7_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_ok7_ .icon-shape p,#chatgpt-mermaid-_r_ok7_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-_r_ok7_ .icon-shape .label rect,#chatgpt-mermaid-_r_ok7_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_ok7_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_ok7_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_ok7_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_ok7_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_ok7_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_ok7_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_ok7_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_ok7_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok7_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_ok7_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_ok7_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_ok7_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_ok7_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_ok7_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_ok7_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .node rect,#chatgpt-mermaid-_r_ok7_ .node circle,#chatgpt-mermaid-_r_ok7_ .node ellipse,#chatgpt-mermaid-_r_ok7_ .node polygon,#chatgpt-mermaid-_r_ok7_ .node path{fill:rgb(0, 40, 77);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_ok7_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_ok7_ .mermaid-decision .label-container{fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_ok7_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_ok7_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_ok7_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Load configurationStrict load valid?NORMALRECOVERYEdit sectionSave validationPersist; update baselineInvalid SectionEdit raw YAMLValidate and SaveYesNoPassFailRevertFix and SaveFailPass





7. Strict Validation Contract
The client validates a configuration before saving or submitting work.

The Server independently validates it before rendering.

Both must reach the same validation result using the same rules.

Validation includes:
1. YAML parsing.
2. Cerberus schema validation.
3. Normalization and defaults.
4. Rendering-specific cross-field validation.
5. Construction of a valid runtime configuration.
Schema validation alone is insufficient.

For example, the Server enforces mutual exclusivity between standalone sources and manifest.
7.1 Candidate validation
GeoFramework must validate a complete unsaved configuration without overwriting the authoritative file.

LandWeaver supplies the application-specific validation mechanism.

The validation API must preserve relevant configuration path context, especially for relative assets and !include references.

The exact interface is deferred to implementation design.
7.2 No duplicate validation rules
LandWeaver and GeoFramework must not reproduce the Server's render-specific validation logic.

The Server's implementation remains authoritative.
8. LandWeaver Integration
LandWeaver owns application-specific configuration integration.

It supplies:
- Configuration paths and selection.
- The strict rendering configuration loader.
- Full candidate validation.
- Rendering section metadata and application-specific editor presentation.
- Palette integration.
- Render workspace integration.
- Interactive raster inspection.
LandWeaver does not need its own RenderConfig class.
8.1 Consumer migration
Known consumers include:
Consumer	Target behavior
app_main_weaver.py	Use canonical Server configuration
render_settings_panel.py	Integrate GeoFramework editing and strict validation
palette_tab.py	Remove RenderConfig2 dependency
palette_manager.py	Use canonical configuration
qml_palette_editor.py	Use canonical configuration
inspect_point.py	Use canonical source resolution
blend_tab.py	Replace duplicate client RenderConfig

Migration should proceed incrementally, with tests after each group.
9. Source Resolution
The Server's RenderConfig.resolve_source() remains authoritative.

It supports:
Mode	Behavior
Standalone	Resolve source definitions using configured paths and region conventions
Manifest	Resolve logical inputs using validated LiteBuild manifest outputs

LandWeaver must not duplicate either resolution mechanism.
Inspect Here
The existing inspection path uses obsolete source-resolution behavior from RenderConfig2.

It must be migrated to the Server resolver.

The updated implementation must:
1. Identify the current render configuration and region.
2. Resolve configured logical sources.
3. Support standalone and manifest modes.
4. Sample the appropriate raster sources.
5. Evaluate inspection factors.
6. Present results in the Blend workspace.
7. Report errors gracefully without uncaught exceptions escaping Qt.
10. Persistence and History
GeoFramework owns configuration saving and history.

The existing behavior is retained:
- Validate before writing.
- Save to the authoritative configuration filename.
- Archive successful versions.
- Maintain Back/Forward history.
- Restore historical configurations through the standard validation mechanism.
- Preserve unsaved edits when validation fails.
The Server never saves or archives input configuration files.

Structured serialization may change textual formatting but must not silently change configuration semantics.
11. Implementation Plan — Updated
Step	Work	Status
1	Remove unused Server ConfigDocument editing functionality	Complete
2	Migrate Server YAML parsing to ruamel	Complete
3	Define strict-load and unsaved-candidate validation interface	Next
4	Integrate GeoFramework structured editing and raw Recovery fallback	Planned
5	Migrate LandWeaver consumers away from RenderConfig2	Planned
6	Migrate remaining consumers away from duplicate client RenderConfig	Planned
7	Update Inspect Here to use canonical source resolution	Planned
8	Remove obsolete LandWeaver configuration classes	Planned
9	Run full integration and negative-path regression tests	Planned

The implementation should avoid simultaneous changes to multiple domains whenever practical.
12. Acceptance Criteria
The refactor is complete when:
- Exactly one authoritative rendering RenderConfig exists.
- Client and Server interpret render YAML identically.
- Both use ruamel-based parsing.
- Client and Server apply the same strict render validation rules.
- GeoFramework has no dependencies on Server or LandWeaver.
- LandWeaver owns all application-specific integration.
- Duplicate client configuration classes are eliminated.
- Normal editing operates on structured YAML properties.
- Original YAML formatting need not be preserved.
- Invalid initial files enter Recovery mode.
- Invalid unsaved edits remain in Normal mode.
- Revert restores the validated baseline without writing.
- Successful Save updates the validated baseline and history.
- Standalone and manifest source resolution use the Server implementation.
- Inspect Here works with both modes.
- The Server never modifies input configuration files.
- Existing rendering and GUI behavior remains functional.

Remaining design decision
There is really only one architectural interface left to settle before implementation:

How does LandWeaver provide GeoFramework with strict validation of an unsaved candidate using the Server's authoritative RenderConfig logic?

Everything else can build around that contract.

My preference is a small LandWeaver integration adapter rather than new configuration classes or duplicated validation logic. This retains the existing Server architecture and keeps GeoFramework completely generic.