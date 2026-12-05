
# Map Creation Tool Suite

## Overview

This tool suite is being built to create maps within the open-source MapLibre ecosystem. The goal is to provide an open-source 
map-production workflow supporting two environments:  an interactive map creation environment and a production environment that can run on a standard 
static web server.

Creating a modern map from raw geospatial data normally requires coordinating many separate steps and tools: preparing raster sources, 
extracting and enriching vector data, ranking and filtering features, loading a spatial database, creating a stylesheet, serving 
dynamic tiles during development, generating static tile archives, and adapting styles for production.

The suite simplifies this process by combining those steps into two integrated desktop applications and automated end-to-end data pipelines.

Key features include:

* **Integrated workflow** — The GUIs coordinate the complete map-production process so the user can focus on map design rather than manually wiring together a collection of independent GIS and mapping tools.
* **Repeatable configuration** — Map behavior and processing parameters are stored in configuration files, allowing the same map to be rebuilt later with the same settings and producing repeatable automated results.
* **Automated pipelines** — LiteBuild pipelines perform the preparation, transformation, rendering, ranking, database, and publication steps required to turn raw source data into map-ready artifacts.
* **Interactive development** — MapLibre GL JS, Maputnik, Martin, and PostGIS provide a live environment for tuning styles and inspecting changes.
* **Static production** — Final vector and raster data are converted to PMTiles so the finished map can run from a standard static web server without requiring a production database or tile server.

The system has two primary user-facing desktop applications:

* **LandWeaver** — raster data preparation, styling, rendering, and publication.
* **MapVectorWeaver ** — vector data extraction, enrichment, ranking, database publication, and static vector-tile generation.

These two applications are the primary products a map creator interacts with. 
Supporting packages such as LiteBuild, GeoRasterUtil, ImportanceScore, OSMExtract, the shared configuration editor, and common 
GUI infrastructure remain independently useful tools, and are installed automatically 
as application dependencies.

While both applications are designed to build complementary layers for MapLibre web maps, **LandWeaver and  MapVectorWeaver are completely independent**:

* **Raster-Only Users:** Can run **LandWeaver** standalone to produce styled GeoTIFFs, raster MBTiles, or raster PMTiles.
* **Vector-Only Users:** Can run MapVectorWeaver standalone to extract OSM data, calculate feature rankings, and generate vector PMTiles alongside a production stylesheet.
* **Combined Web Maps:** Users creating a complete map simply reference both independently generated PMTiles archives inside a standard MapLibre stylesheet.

LandWeaver and MapVectorWeaver cover the two major data domains required by the map:

```text
Raster data                         Vector data
     ↓                                  ↓
LandWeaver                      MapVectorWeaver
     ↓                                  ↓
Raster PMTiles                  Vector PMTiles
          \                      /
           \                    /
              MapLibre GL JS
```

Both applications follow the same overall pattern:

* configuration-driven editing,
* domain-specific tuning and inspection,
* a results display,
* and reproducible LiteBuild pipelines that convert raw source data into map-ready artifacts.

The shared application pattern is described in Appendix A.

---

# 1. LandWeaver

## Purpose

LandWeaver is the raster-map creation application.

Its purpose is to provide one complete environment for turning raw geographic rasters into styled, map-ready raster products. It combines interactive visual design with a reproducible production pipeline so that the same configuration used to tune a raster can also be used to regenerate final TIFF, MBTiles, and PMTiles artifacts.

LandWeaver owns the workflow from raw raster datasets through styled production output.

## Status

LandWeaver is largely complete and already in active use.

## Interactive Responsibilities

LandWeaver provides the GUI for configuring and visually tuning naturalistic raster rendering.

Capabilities include:

* YAML-backed configuration editing,
* raster style settings,
* palette editing,
* blend configuration,
* theme and factor configuration,
* source configuration,
* preview rendering,
* full raster rendering,
* domain-specific editors such as Blend and Palette panels.

The primary result display is a rendered raster preview.

```text
Raster configuration
        ↓
Render
        ↓
Raster preview
```

The interactive environment allows a map designer to tune the raster visually without manually executing the underlying processing pipeline.

## Build Responsibilities

LandWeaver uses the shared LiteBuild Build GUI to run the raster preparation and publication pipeline.

The Build GUI does not understand raster processing. It launches a configured LiteBuild pipeline and displays its execution state.

A typical LandWeaver pipeline performs:

```text
Raw DEM
Raw precipitation
LANDFIRE EVT
LANDFIRE canopy
Lithology
Other driver rasters
        ↓
alignment / preparation / normalization
        ↓
LandWeaver rendering
        ↓
GeoTIFF
        ↓
MBTiles
        ↓
PMTiles
```

The resulting artifacts can be used by:

* Martin / Maputnik development environments,
* MapLibre GL JS,
* static production hosting.

---

# 2. MapVectorWeaver

## Purpose

MapVectorWeaver is the vector-map creation application for the GeoMaps vector workflow and, eventually, other OpenMapTiles-based MapLibre workflows.

Its purpose is to coordinate the many operations required to turn raw OpenStreetMap data into useful map layers.

Raw OSM data is not directly suitable for the finished map. An OSM extract contains far more features than a particular map requires, metadata quality varies widely between features, and OSM itself does not determine which mountains, placenames, geysers, viewpoints, or other entities deserve visual prominence.

Creating useful vector-map data therefore requires additional operations:

```text
Raw OSM extract
        ↓
Select map-relevant feature categories
        ↓
Add external enrichment
        ↓
Rank features by cartographic importance
        ↓
Publish ranked data to the development GIS database
        ↓
Generate vector tiles
        ↓
Generate static production PMTiles
```

The workflow also spans several otherwise independent tools and environments:

* OSM extraction,
* Wikipedia/Wikidata enrichment,
* prominence and other enhancement datasets,
* ImportanceScore ranking,
* PostGIS,
* Martin,
* Maputnik,
* `martin-cp`,
* MBTiles,
* PMTiles,
* production stylesheet transformation.

Without a coordinating application, the user would need to understand and manually connect all of these systems.

MapVectorWeaver therefore serves as the vector counterpart to LandWeaver:

```text
LandWeaver
Raw raster data → styled raster → raster PMTiles

MapVectorWeaver
Raw vector data → enriched/ranked data → vector PMTiles
```

> **Current OMT note:** The existing GeoMaps environment uses a reduced OpenMapTiles-compatible schema with project-specific extensions. Appendix B describes those differences and the future path toward supporting a standard OMT environment.

## Interactive Vector Configuration and Ranking

MapVectorWeaver provides the interactive environment for selecting OSM categories, configuring enrichment and ranking, and inspecting the resulting ranked data.

The basic workflow is:

```text
Extract OSM data by category
        ↓
Configure ranking
        ↓
Rank
        ↓
Inspect ranked CSV / table
```

The configuration area contains YAML-backed classification and ranking settings.

The results area displays the ranked dataset and associated diagnostics so changes to the ranking model can be evaluated immediately.

Domain-specific editing panels may include:

* classification,
* ranking model,
* feature weights,
* tier configuration,
* item-name weights,
* subcategory weights,
* enrichment configuration,
* ranking diagnostics.

This interactive ranking environment is built on ImportanceScore. MapVectorWeaver adds the map-specific extraction, enrichment, GIS, tile-generation, and publication workflow around it.

A future addition will incorporate tooling for creating and maintaining Martin access functions as part of the vector-data environment.

## Build Tab Responsibilities

MapVectorWeaver uses the shared LiteBuild Build GUI.

Its purpose is not to implement the vector pipeline itself. The host application provides pipeline configuration and resolves the LiteBuild profile that should run. The Build GUI launches LiteBuild and reports execution state.

MapVectorWeaver therefore does not need to know the internal operations contained in a particular build definition.

A typical vector pipeline performs:

```text
Raw OSM data
        ↓
OSM extraction
        ↓
External enrichment generation
        ↓
Wikipedia / Wikidata / prominence / other enrichment
        ↓
ImportanceScore ranking
        ↓
GIS / PostGIS update
        ↓
Martin development tile sources
        ↓
martin-cp
        ↓
vector MBTiles
        ↓
PMTiles
        ↓
static production vector data
```

This keeps application workflow separate from build implementation.

## Development and Production Styles

MapVectorWeaver must also bridge the live development environment and the static production environment.

During development, the master style is edited with Maputnik against Martin:

```text
style.json
        ↓
Martin dynamic vector URIs
        ↓
PostGIS
```

This development `style.json` remains the authoritative stylesheet.

Production does not run PostGIS or Martin. Instead, the vector data is materialized as PMTiles and the pipeline derives a static version of the stylesheet:

```text
style.json
Martin dynamic URIs
        ↓
style transformation
        ↓
pmtiles_style.json
static PMTiles URIs
```

The production stylesheet is therefore a generated artifact, not a separately maintained style.

This prevents development and production styles from drifting apart while allowing the same cartographic design to operate against different vector-delivery mechanisms.

---

# 3. ImportanceScore

## Purpose

ImportanceScore is a generic feature-ranking tool.

Its purpose is to apply configurable importance models to tabular data, allow the user to tune those models interactively, inspect the 
resulting rankings, and produce ranked output.

> Configure an importance model, apply it to input data, inspect the results, and produce ranked output.

## Refactor

The existing ImportanceScore application currently contains both generic ranking behavior and assumptions belonging to the 
GeoMaps vector workflow.

It will be cloned and separated into:

```text
Current ImportanceScore GUI
        │
        ├── Generic ImportanceScore
        │
        └── MapVectorWeaver
```

The generic ImportanceScore application retains:

* model configuration,
* feature weighting,
* derived features,
* classification/tiering,
* ranking execution,
* ranked-table inspection.

Map-specific extraction, enrichment, GIS publication, tile generation, and style publication move to MapVectorWeaver.

---

# 4. Shared Configuration Editor

## Purpose

The shared configuration editor provides reusable configuration-editing infrastructure for applications built around 
structured YAML configuration.

Its purpose is to solve configuration editing, validation, navigation, dirty-state management, and error recovery once, rather 
than maintaining separate implementations in LandWeaver and MapVectorWeaver.

The editor is being extracted from the mature LandWeaver configuration system.

## Responsibilities

The editor owns generic behavior such as:

* YAML section and item editing,
* form-based configuration editing,
* raw YAML editing,
* schema-validation integration,
* syntax validation,
* dirty-state management,
* save/discard behavior,
* known-good configuration state,
* leave-time validation,
* localized validation errors,
* navigation to configuration problems,
* structured error presentation.

It does not contain raster or vector domain logic.

Applications provide:

* schemas,
* section definitions,
* domain-specific forms,
* specialized editor panels.

## Configuration Editing Contract

The editor maintains a known-good configuration invariant:

```text
Known-good configuration
        ↓
User edits current target
        ↓
Attempt to leave target
        ↓
Validate candidate
        ↓
Success ─────→ commit new known-good state
Failure ─────→ remain in current editing target
```

A malformed edit therefore cannot silently propagate through several editing contexts before finally being discovered during Save or Render.

---

# 5. LiteBuild Build GUI

## Purpose

The LiteBuild Build GUI is a small reusable graphical front end for executing LiteBuild pipelines.

Its purpose is to allow GUI applications to expose sophisticated build pipelines without implementing domain-specific build logic.

It is embedded as the Build tab in both LandWeaver and MapVectorWeaver.

## Key Design Rule

The Build GUI knows LiteBuild, not the domain represented by the pipeline.

It receives a LiteBuild configuration and a resolved profile and runs it.

## Responsibilities

The Build GUI may provide:

* pipeline configuration/editing,
* resolved profile display,
* pipeline execution,
* step status,
* progress reporting,
* logs,
* failure presentation,
* success state,
* output artifact reporting,
* cancellation where supported.

Conceptually:

```text
Host Application
        ↓
LiteBuild configuration + resolved profile
        ↓
Shared Build GUI
        ↓
LiteBuild engine
```

## Profile Resolution

Applications may derive LiteBuild profiles differently.

LandWeaver currently behaves approximately as:

```text
Region
   ↓
LiteBuild profile
```

MapVectorWeaver currently uses:

```text
Region + Category
        ↓
resolved LiteBuild profile
```

That difference belongs to the host application.

The shared Build GUI receives only the resolved profile and therefore remains independent of application semantics.

We will use a callback/strategy if profile resolution is the only variation,
We will use subclasses if the apps also need different controls, validation, or build-tab behavior.

---

# 6. PanelBase / AppPanels

## Purpose

PanelBase provides the common contract for an individual configuration-oriented application panel or tab.

Its purpose is to standardize how a panel participates in configuration lifecycle, validation, dirty-state handling, and application 
coordination without requiring every panel to reimplement those behaviors.

PanelBase operates at the **individual panel level**.

## Responsibilities

PanelBase/AppPanels may provide:

* common panel lifecycle,
* access to application configuration,
* dirty-state notification,
* validation-issue handling,
* save/leave integration,
* standard panel layout,
* configuration refresh,
* shared toolbar/status behavior,
* coordination with the configuration editor.

It provides infrastructure rather than domain semantics.

For example:

```text
PanelBase
    |
    +-- RasterSettingsPanel
    +-- PalettePanel
    +-- BlendPanel
    +-- RankingSettingsPanel
    +-- FeatureWeightsPanel
```

The base knows how a panel participates in the application.

The subclass knows what the panel means.

---

# 7. Shared Application Framework

## Purpose

The shared application framework coordinates the application as a whole.

Where PanelBase defines how an individual panel behaves, the application framework manages the collection of panels, the main window, 
application-level configuration state, and lifecycle events.

Its purpose is to provide only the common shell demonstrably shared by LandWeaver and MapVectorWeaver.

It should not become a general-purpose desktop GUI framework.

## Likely Responsibilities

The application framework may provide:

* main application window,
* tab registration,
* application-level configuration lifecycle,
* integration with the shared configuration editor,
* integration with PanelBase,
* integration with the LiteBuild Build GUI,
* global save/dirty state,
* application-level leave handling,
* common menus/actions,
* common validation presentation,
* configuration/result split-pane layout.

The framework coordinates components; it does not interpret their domain data.

The result area should remain deliberately generic.

The application framework only needs the contract:

> The host application supplies a result widget.

LandWeaver supplies a raster viewer.

MapVectorWeaver supplies a ranked-table viewer.

The framework should not attempt to invent a universal result-data model.

---

# 8. GeoRasterUtil

## Purpose

GeoRasterUtil is the standalone raster-processing command-line toolkit currently named GDALHelper.

Its purpose is to provide small, reusable raster operations that can be used independently or composed into larger LiteBuild pipelines.

It is a foundational processing package beneath LandWeaver, but it is also useful independently to GIS users.

## Responsibilities

Capabilities include operations such as:

* raster alignment,
* subset generation,
* reclassification,
* feathering,
* vignette operations,
* raster blending,
* MBTiles generation,
* PMTiles conversion.

For example, the current vector publication process uses:

```bash
gdal-helper create_pmtiles \
    build/uswest.mbtiles \
    build/uswest.pmtiles
```

This command will move under the GeoRasterUtil name as part of the package rename.

GeoRasterUtil will be the first package prepared for public GitHub and PyPI release because it is already mature, easy to use independently, 
and straightforward to document.

---

# 9. OSMExtract and Other Processing Packages

## Purpose

The lower-level processing packages perform focused operations used by the two top-level applications.

Their purpose is to remain small, composable, scriptable command-line tools rather than becoming embedded application logic.

MapVectorWeaver may orchestrate tools including:

* OSMExtract,
* ImportanceScore,
* Wikipedia acquisition and validation tools,
* prominence enrichment tools,
* GIS database update tools,
* Martin / `martin-cp`,
* GeoRasterUtil.

The responsibility boundaries are:

```text
MapVectorWeaver
    owns the workflow

LiteBuild
    owns orchestration

Processing packages
    perform individual operations
```

These tools remain usable independently even though normal application installation will pull them in automatically as dependencies.

---

# Package and Application Relationship

## Purpose

The package structure separates **user-facing applications** from **reusable infrastructure and processing components**.

The applications compose these packages rather than depending on a deep inheritance hierarchy.

Conceptually:

```text
                    Shared infrastructure
          ┌─────────────────────────────────┐
          │ Configuration Editor            │
          │ PanelBase / AppPanels           │
          │ Application Framework           │
          │ LiteBuild Build GUI             │
          └─────────────────────────────────┘
                  ↑                    ↑
                  │                    │
           LandWeaver          MapVectorWeaver
                  │                    │
             GeoRasterUtil        ImportanceScore
                                   OSMExtract
                                   enrichment tools
                                   GIS / Martin tools

                        LiteBuild
                           ↑
                  both applications
```


---

# Installation Model

## Purpose

The installation model hides implementation complexity from normal users.

A map creator should not have to manually install and understand every utility involved in the processing pipeline.

Instead, the normal installation story becomes:

```text
Install raster application
    → LandWeaver
    → dependencies installed automatically

Install vector application
    → MapVectorWeaver
    → dependencies installed automatically
```

PyPI dependencies install the required supporting packages, potentially including:

* LiteBuild,
* GeoRasterUtil,
* ImportanceScore,
* OSMExtract,
* shared configuration editor,
* PanelBase/application framework,
* other processing utilities.


This creates two clear layers.

### User-facing applications

* LandWeaver
* MapVectorWeaver

### Reusable infrastructure and processing packages

* GeoRasterUtil
* LiteBuild
* ImportanceScore
* OSMExtract
* configuration editor
* PanelBase / application framework
* enrichment utilities

### General GIS Utilities
> Note: the complete map-production environment also depends on several native GIS and database tools that are installed 
separately from PyPI.

* **Required by LandWeaver (Raster):**
  * `GDAL / ogr2ogr` — Raster transformations, reprojections, and GeoTIFF operations.

* **Required by MapVectorWeaver (Vector):**
  * `PostgreSQL / PostGIS` — Live spatial database for vector ingestion and ranking.
  * `osmium-tool` — Multi-region OSM PBF merging and filtering.
  * `imposm3` — Fast OSM ingestion into OpenMapTiles-compatible PostGIS schemas.
  * `Martin / martin-cp` — Dynamic vector tile serving (dev) and static PMTiles generation (prod).

---

# Overall Design Principle

The system consists of **two complete map-creation applications built from reusable lower-level tools**.

```text
Raster world                         Vector world

Raw raster data                      Raw OSM/external data
      ↓                                      ↓
 LandWeaver                          MapVectorWeaver
      ↓                                      ↓
Raster inspection                    Ranking inspection
      ↓                                      ↓
LiteBuild pipeline                   LiteBuild pipeline
      ↓                                      ↓
TIFF / MBTiles / PMTiles             PostGIS / MBTiles / PMTiles
```

Both applications share:

* the same configuration-editing model,
* the same Build execution model,
* the same general GUI conventions,
* the same application lifecycle concepts.

Their domain-specific behavior remains independent.

The result is a system that is easier to develop, easier to package, easier to install, and substantially easier for a new user to understand.

---

# Appendix A — Common Application Pattern

## Purpose

The common application pattern defines the shared user experience of LandWeaver and MapVectorWeaver without requiring their domain-specific panels to behave identically.

Both applications use the same high-level interaction model:

```text
Configuration editing
        ↓
Domain-specific processing
        ↓
Results inspection
        ↓
LiteBuild production pipeline
        ↓
Map-ready artifacts
```

The applications share reusable GUI and infrastructure components rather than maintaining separate implementations of configuration editing, panel lifecycle, and build execution.

The goal is for the applications to feel like members of the same tool family while retaining their domain-specific workflows.

A common tab layout is:

```text
┌─────────────────────────────┬─────────────────────────────┐
│ Configuration               │ Results                     │
│                             │                             │
│ YAML editor                 │ Domain-specific display     │
│ Form editor                 │                             │
│ Domain-specific controls    │ LandWeaver: raster image    │
│                             │ Vector: ranked table         │
└─────────────────────────────┴─────────────────────────────┘
```

Individual tabs may vary, but the common model is:

* configuration editing on the left,
* results or preview on the right,
* domain-specific tabs where appropriate,
* a shared LiteBuild Build tab.

Interactive applications remain convenient for visual tuning, while the underlying processing remains implemented as command-line tools and reproducible LiteBuild pipelines.

---

# Appendix B — OpenMapTiles Compatibility and GeoMaps Extensions

## Purpose

This appendix defines the relationship between the current GeoMaps vector schema and standard OpenMapTiles.

The distinction is important because GeoMaps deliberately follows OMT conventions where useful while implementing only the subset required by the geology map and adding domain-specific extensions.

The current system is best described as:

> **An OMT-compatible subset with GeoMaps-specific extensions and a different ranking model.**

It is structurally close to OMT, but it is not currently interchangeable with a standard OpenMapTiles database or stylesheet without adaptation.

## Reduced Layer Set

Standard OpenMapTiles provides a broad general-purpose basemap with many layers.

GeoMaps requires only a fraction of those layers.

For example, the geology map does not require the full standard transportation dataset. Carrying that data would increase database size, vector-tile generation work, and PMTiles size without improving the map.

GeoMaps therefore intentionally selects only relevant OMT layers:

```text
Standard OpenMapTiles
    broad general-purpose layer set
        ↓
GeoMaps
    selected map-relevant OMT layers
```

This reduced schema is an optimization, not an accidental omission.

## Mostly OMT-Compatible Layer Structure

For OMT-derived layers that GeoMaps does implement, the schema remains close to OpenMapTiles conventions.

Most are approximately 90% OMT-compatible in areas such as:

* source-layer naming,
* feature classes,
* common attributes,
* general schema organization,
* MapLibre style usage.

This allows GeoMaps to retain much of the standard OMT mental model while making deliberate changes where the geology map requires them.

## Geology-Specific Layers

GeoMaps adds domain-specific vector layers that do not normally exist in a general-purpose OMT basemap.

Examples include:

* geology,
* faults,
* paleontology.

Conceptually:

```text
OMT-compatible layers
        +
GeoMaps extensions
        ├── geology
        ├── faults
        └── paleo
```

These layers follow the same general vector-tile and MapLibre conventions as the OMT-derived layers.

## Universal Rank Field

GeoMaps also applies a `rank` value broadly across map-relevant layers.

The purpose is to provide a consistent importance mechanism across feature types such as:

* peaks,
* placenames,
* geysers,
* faults,
* viewpoints,
* other ranked entities.

Rank participates in multiple stages:

```text
ImportanceScore
        ↓
rank
        ↓
MVT access function
        ↓
broad zoom-dependent inclusion
        ↓
GL style
        ↓
final visual filtering
```

Standard OpenMapTiles does not necessarily provide one uniform rank field with identical semantics across every layer.

GeoMaps therefore treats rank as a cross-cutting schema extension.

## GeoMaps Rank Values Are Not OMT Rank Values

GeoMaps and standard OMT share the same broad convention:

> Lower rank values represent more important features.

The numeric rank values, however, are generated using different methodologies.

GeoMaps ranks are produced by ImportanceScore, including its weighted linear model and map-specific feature engineering.

Standard OMT derives rank using its own methodology.

Therefore:

```text
GeoMaps rank 30 != OMT rank 30
```

The ordering direction is compatible, but the numerical scales are not.

## Style Structure Is Portable; Rank Thresholds Are Not

Because both systems use the same lower-is-more-important convention, much of the GL style architecture can remain the same.

For example:

```json
{
  "source-layer": "place",
  "filter": ["<", "rank", 30]
}
```

has the same structural meaning in either environment.

But the value `30` may correspond to very different feature populations.

The portable parts of a style include:

* layer structure,
* zoom structure,
* symbol/layout definitions,
* paint definitions,
* source-layer organization,
* general rank-filter strategy.

The dataset-specific parts include:

* exact rank thresholds,
* some category/subcategory assumptions,
* GeoMaps-specific layers and fields.

A standard OMT profile and a GeoMaps profile may therefore share the same style structure while requiring different rank-filter values.

## Current Development and Production Environment

The current GeoMaps vector environment uses the same reduced GeoMaps schema for both development and production.

Development:

```text
GeoMaps GIS/PostGIS
        ↓
Martin MVT access functions
        ↓
Maputnik / MapLibre
```

Production:

```text
GeoMaps GIS/PostGIS
        ↓
Martin MVT access functions
        ↓
martin-cp
        ↓
MBTiles
        ↓
PMTiles
        ↓
static MapLibre environment
```

Using the same GIS data and MVT functions keeps development and production behavior consistent.

## Why the Reduced Schema Is Useful

For GeoMaps, the reduced schema is an advantage.

Avoiding unused general-purpose layers:

* reduces database size,
* reduces tile-generation work,
* reduces PMTiles size,
* simplifies styling,
* removes irrelevant data,
* keeps the vector environment focused on geology and physical geography.

There is little value in carrying a complete general-purpose basemap when the raster system already provides much of the visual geographic context.

## Limitation for a Generic MapVectorWeaver

The current GeoMaps profile should not become the permanent hard-coded schema contract of MapVectorWeaver.

A generally reusable MapVectorWeaver should eventually support a standard OpenMapTiles environment as another schema/profile.

The generic application responsibilities include:

* OSM extraction orchestration,
* enrichment,
* ImportanceScore ranking,
* configuration editing,
* ranked-result inspection,
* LiteBuild execution,
* development/static publication,
* style transformation.

GeoMaps-specific responsibilities include:

* reduced layer selection,
* geology-specific layers,
* universal rank behavior,
* GeoMaps rank distributions,
* custom Martin access functions,
* source-layer extensions,
* GeoMaps-specific rank thresholds.

## Future Standard OMT Support

A standard OpenMapTiles environment should eventually be added and tested alongside the GeoMaps profile.

This work may require refactoring places where GeoMaps assumptions currently leak into the vector pipeline, including:

* OSM extraction output,
* database loading,
* layer definitions,
* rank propagation,
* Martin publication,
* MVT access functions,
* source-layer mapping,
* style rank thresholds,
* static PMTiles generation.

The goal is not to replace the optimized GeoMaps environment.

Instead, the architecture should support explicit profiles:

```text
MapVectorWeaver
        ↓
schema / ranking profile
        ├── Standard OMT
        │      └── OMT ranking/style policy
        │
        └── GeoMaps
               ├── reduced layer set
               ├── geology layers
               ├── universal rank
               └── GeoMaps rank thresholds
```

## Long-Term Compatibility Goal

The long-term objective is not strict identity between GeoMaps and OpenMapTiles.

It is:

> Preserve common OMT structure wherever practical, isolate GeoMaps-specific extensions, and allow MapVectorWeaver to support different schema and ranking profiles without changing its core workflow.

This preserves the efficiency and specialization of the current geology map while creating a path toward a generally useful vector-map creation application.

---

## Appendix C - Implementation Strategy

## Purpose

The implementation strategy is designed to extract proven shared behavior incrementally rather than designing a speculative framework before a second application exists.

## Step 1 — Split ImportanceScore

Clone the existing ImportanceScore application.

Create:

* a generic ImportanceScore application,
* the initial MapVectorWeaver.

This preserves a working baseline while allowing the two products to evolve independently.

## Step 2 — Extract the Configuration Editor

Move the mature configuration-editor infrastructure out of LandWeaver.

Reconnect LandWeaver to the shared package and verify existing behavior.

Then introduce the same editor into MapVectorWeaver.

## Step 3 — Extract the LiteBuild Build GUI

Move the generic Build tab into LiteBuild.

Verify that:

* LandWeaver resolves a region into a LiteBuild profile,
* MapVectorWeaver resolves region + category into a profile,
* the shared Build GUI remains unaware of either convention.

## Step 4 — Develop MapVectorWeaver Shell

Build MapVectorWeaver using:

* the shared configuration editor,
* the LiteBuild Build GUI,
* existing ImportanceScore ranking functionality.

This establishes the second concrete consumer of the common application architecture.

## Step 5 — Extract PanelBase and Shared Application Framework

Compare LandWeaver and MapVectorWeaver after both are operating with the shared editor and Build GUI.

Extract only behavior that is demonstrably common.

This prevents the framework from being designed around assumptions derived from only one application.
