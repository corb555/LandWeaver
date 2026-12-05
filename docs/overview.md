# Overview

**LandWeaver** is a configurable georaster build and rendering system for creating highly refined, naturalistic map backgrounds from Digital Elevation Models (DEMs) and other raster data.

Its core is an extensive set of powerful, configurable raster-processing and rendering operations. Users assemble these operations into a **Render Pipeline**, defining how data becomes visual Surfaces, how those Surfaces are modified, and how they are blended into the final raster. This provides a flexible, repeatable system for creating and refining complex raster maps.

A dependency-based **Build workflow** prepares the required raster Drivers, while fast previews and a settings UI support visual tuning.

LandWeaver’s goals are to:

1. **Prepare heterogeneous GIS rasters repeatably.**
2. **Provide a rich set of configurable operations for creating rich visual surfaces.**
3. **Let users assemble and customize complex rendering pipelines.**
4. **Reproduce rendering results reliably from configuration.**
5. **Support fast visual tuning through previews and a simple settings UI.**

A sophisticated raster map often depends on many coordinated steps: reprojection, cropping, resampling, alignment, classification, derivation,
smoothing, validation, color mapping, masking, texture, noise, and compositing.

When performed manually or through ad hoc scripts, these steps can be difficult to reproduce. Settings get forgotten, processing steps
get omitted, and the details behind a previous result can be lost.

LandWeaver captures those steps in its Build workflow and Render Pipeline:

**Raw GIS data → Prepare Drivers → Render Surfaces → Composite the final raster → Package Output**

Configuration defines both the operations and how they work together. A complex map can be refined through many iterations, 
then rebuilt from the same inputs and configuration without reconstructing the process by hand.

LandWeaver is designed for fast iteration. Preview renders of selected areas can complete in under two seconds, allowing users 
to adjust noise strength, smoothing, blending, or edge treatment and see the result almost immediately.

Naturalistic cartography is one of LandWeaver’s strengths, but its rendering engine is not limited to that style. The engine combines 
Surfaces, Factors, Noise, and mathematical compositing operations through a configurable Pipeline. Those same components can produce 
a wide variety of raster outputs; the configuration determines the visual style and rendering behavior.

## Naturalistic Rendering

Raw GIS data often contains visual characteristics that are acceptable analytically but look unnatural when rendered directly:

* hard categorical boundaries;
* stair-stepped binary masks;
* overly smooth elevation bands;
* uniform land-cover classes;
* abrupt snow or vegetation edges; and
* flat color-relief surfaces.

The Render Pipeline provides a broad set of configurable tools for transforming these inputs into natural-looking terrain:

* procedural noise;
* smoothing;
* edge treatment;
* Factors and masks;
* Surface Modifiers;
* layered compositing; and
* multiple blend and overlay operations.

Users control how these operations are combined, ordered, and parameterized. They can tune individual effects, reuse rendering components, or build different rendering structures to suit particular datasets and visual styles.

For example, a lithology Driver may begin as a harsh binary raster with a stair-stepped edge. A configured pipeline can smooth it, soften its boundary, and introduce controlled noise so it blends naturally into the surrounding terrain.

Elevation color relief can incorporate noise into the elevation signal before color mapping, reducing the artificial “bathtub” appearance caused by perfectly smooth elevation bands.

Multiple Palettes can also be blended using Drivers such as precipitation, lithology, and tree canopy, producing hypsometric color relief that reflects regional differences in terrain and vegetation.

Together, these operations allow users to turn GIS data into **visually coherent, natural-looking terrain**, with the rendering process captured in reusable configuration.

## Sample Pipeline

LandWeaver is intentionally open-ended. It provides raster-processing tools, rendering components, a dependency-based Build workflow, and an ordered Render Pipeline. Configuration determines how those pieces are assembled.

A complete production workflow can be complex, so users are **not normally expected to build one from scratch**.

LandWeaver provides a complete **sample pipeline** as a working foundation for Driver preparation, rendering, packaging, and publishing. Users adapt it for different Regions, datasets, and visual styles.

Typical work consists of:

* changing a Region and its Raw Sources;
* replacing or editing Palettes and Themes;
* substituting Render Sources used to build Surfaces or Factors;
* adjusting Surfaces, Factors, Modifiers, and rendering parameters;
* adding, removing, or reordering rendering operations; or
* selectively modifying the Build workflow.

Users can preserve the working structure for routine changes or modify it more extensively to create different rendering workflows.

For example, the sample render creates humid and arid terrain Surfaces and blends them using precipitation as a Factor. A user might:

* replace both terrain Palettes;
* change the appearance of either Surface;
* use elevation, vegetation density, or another raster to build the blending Factor; and
* retain the surrounding rendering structure.

The precipitation-driven terrain model is an example configuration, not a rule built into LandWeaver.

The intended workflow is to start with the complete sample pipeline, change the Region and style, substitute Sources or Factors where useful, and selectively modify processing while retaining useful parts of the working structure.

**The sample pipeline provides a complete starting point, while LandWeaver’s configurable operations let users adapt individual effects or construct substantially different rendering workflows.**

---

## Regions

A **Region** adapts the reusable workflow to a particular geographic area.

Most of the pipeline is shared across Regions, while each Region supplies its own:

* raw inputs;
* geographic extent;
* output settings; and
* selected overrides.

For example, Utah and the Pacific Northwest might use the same overall preparation and rendering workflow while
providing different:

* DEM files;
* geographic bounds;
* output resolution or zoom levels; and
* selected processing or rendering parameters.

Conceptually:

```text
sample pipeline
+ regional inputs
+ regional overrides
= regional build
```

Users normally add or modify Regional Profiles rather than reproduce the complete workflow for every Region.

---

# 1. Prepare Drivers

The Render Engine operates on prepared raster **Drivers**.

LandWeaver includes tools for common raster-preparation operations such as:

* raster alignment;
* reprojection;
* cropping;
* resampling;
* classification;
* smoothing;
* raster derivation; and
* validation.

These tools are available to the Build system and sample pipeline but are not automatically imposed on every project.

**Source Settings defines the dependency-based workflow that determines which commands run and how raw GIS data
becomes usable Drivers.**

For example, the sample workflow:

* combines DEM tiles into a virtual raster;
* reprojects and crop the DEM;
* resamples it to the target resolution;
* generates and blends multiple hillshades;
* warps environmental rasters;
* reclassify thematic data;
* aligns other rasters to the DEM grid; and
* validates prepared outputs.

The sample workflow looks like:

```mermaid
flowchart LR
    Profile[Regional Profile]
    RawDEM[(Raw DEM Tiles)]
    RawEnv[(Raw Environmental Data)]
    RawTheme[(Raw Thematic Data)]

    subgraph DEM[DEM Preparation]
        VRT[Aggregate DEM Tiles]
        WarpDEM[Reproject / Crop / Resample]
        Slope[Derive Slope]
        Hillshade[Generate Hillshade]
    end

    subgraph Environmental[Environmental Drivers]
        PrepareEnv[Warp / Shape / Smooth]
        AlignEnv[Align to Reference Grid]
    end

    subgraph Theme[Thematic Drivers]
        PrepareTheme[Warp / Reclassify / Shape]
        AlignTheme[Align to Reference Grid]
    end

    Drivers[(Prepared Drivers)]
    Profile --> VRT
    RawDEM --> VRT
    VRT --> WarpDEM
    WarpDEM --> Slope
    WarpDEM --> Hillshade
    RawEnv --> PrepareEnv --> AlignEnv
    RawTheme --> PrepareTheme --> AlignTheme
    WarpDEM --> AlignEnv
    WarpDEM --> AlignTheme
    WarpDEM --> Drivers
    Slope --> Drivers
    Hillshade --> Drivers
    AlignEnv --> Drivers
    AlignTheme --> Drivers
```

This is the **sample configuration**, but is not a required LandWeaver sequence.

A different project may use different preparation steps or entirely different source datasets.

## Driver Compatibility

The Render Engine assumes that Drivers used together are already spatially compatible.

It does not automatically reproject, resample, or align them during rendering.

The configured source-preparation workflow is responsible for producing Drivers with compatible coordinates and pixel
grids.

The sample pipeline uses LandWeaver tools such as `align_raster` where needed, but those tools run because the
workflow
explicitly includes them.

Typical Drivers include:

```text
Regional DEM
Precipitation
Vegetation or canopy cover
Lithology
Land-cover classes
Slope
Hillshade
```

A **Driver** is therefore a raster prepared for a particular rendering configuration, not simply a raw GIS file.

---

# 2. Render Surfaces

The rendering system is based on two primary concepts:

* **Surfaces (Color)** — visible RGB or RGBA layers. Surfaces are the paint used to construct the map.
* **Factors (Control)** — grayscale control layers, usually ranging from 0 to 1. These determine where or how strongly
  Surfaces and effects are applied.

The basic rendering flow is:

```text
Prepared Drivers
→ Render Sources
→ Surface and Factor Builders
→ Surfaces + Factors
→ Composite Operations
→ Buffers
→ Final georeferenced raster
```

```mermaid
flowchart LR
    Drivers[(Prepared Drivers)]
    Sources[Render Sources]
    SurfaceBuilders[Surface Builders]
    FactorBuilders[Factor Builders]
    Palettes[Palettes / Themes]
    Noise[Noise Profiles]
    Modifiers[Modifiers]
    Factors(Factors)
    BaseSurfaces[Base Surfaces]
    Surfaces(Surfaces)
    Ops[Composite Operations]
    Buffers[[Buffers]]
    Render([Final Raster])
    Drivers --> Sources
    Sources --> SurfaceBuilders
    Sources --> FactorBuilders
    Palettes --> SurfaceBuilders
    FactorBuilders --> Factors
    Factors --> SurfaceBuilders
    SurfaceBuilders --> BaseSurfaces
    Noise --> Modifiers
    BaseSurfaces --> Modifiers
    Modifiers --> Surfaces
    Surfaces --> Ops
    Factors --> Ops
    Ops <--> Buffers
    Buffers --> Render
```

## Surfaces

A **Surface** is a visible color layer derived from one or more Render Sources.

Examples include:

* humid terrain;
* arid terrain;
* vegetation;
* snow;
* water;
* rock;
* lithology; and
* thematic overlays.

A Surface may use:

* a Render Source;
* a Palette or Theme;
* an input Factor;
* one or more Modifiers; and
* procedural Noise Profiles used by those Modifiers.

## Factors

A **Factor** is a spatial control signal.

Factors may represent:

* elevation ranges;
* precipitation or moisture;
* vegetation density;
* slope;
* categorical masks;
* snow coverage; or
* any other configured spatial logic.

Factors are one of the main ways the sample rendering structure can be reused with different data.

For example:

```text
Humid Surface
       \
        → blend controlled by precipitation → Terrain
       /
Arid Surface
```

The same structure could instead use another configured Factor without rebuilding the surrounding Pipeline.

---

## Rendering Terms

**Pipeline** — The ordered sequence of rendering operations that ultimately produces the final raster.

**Buffer** — A named working canvas that holds intermediate compositing results. A Pipeline can use multiple Buffers, 
with one selected as the final raster output.

**Raw Source** — An original GIS dataset such as downloaded elevation tiles, climate rasters, lithology, or land-cover
data.

**Driver** — A raster prepared by the configured Build workflow for use by the renderer.

**Render Source** — A Driver registered in Render Settings so Surface and Factor Builders can use it.

**Builder** — A configured component that transforms Render Sources into a Surface or Factor.

**Surface** — A raster of colors and opacity that can be composited into a Buffer.

**Factor** — A raster of numeric values used to control the strength or spatial distribution of a rendering effect.

**Palette** — A continuous mapping from numeric values to colors, used by a Builder to produce a Surface.

**Modifier** — An adjustment applied to a **Surface** before compositing. Modifiers can introduce texture, organic
variation, smoothing, or other visual changes.

**Noise Profile** — A reusable procedural-noise definition used by Modifiers and other rendering components.

**Composite Operation** — A Pipeline command that combines or alters Surfaces, Factors, or Buffers.

**Theme** — A mapping from categorical values to colors, used by a Builder to produce a Surface.

---

## Composite Operations

Composite Operations form the rendering Pipeline.

### Buffer Creation

**Create Buffer** initializes a Buffer from a Surface.

### Blending

LandWeaver provides separate operations for different combinations of inputs:

* **Blend Surfaces** — `Surface + Surface → Surface`
* **Blend Buffers** — `Buffer + Buffer → Buffer`
* **Blend Overlay** — `Surface + Buffer → Buffer`

A Factor controls how strongly the two inputs contribute at each location.

### Other Operations

**Alpha Over** places a Surface over a Buffer using a Factor as its opacity control.

**Zonal Gradient** creates a color gradient controlled by a Factor.

**Specular Highlights** adds light to the current Buffer, such as reflected highlights on water or emphasized bright
terrain.

**Multiply** modifies Buffer brightness using a Factor.

**Output Buffer** writes the selected Buffer to disk and terminates the render.

The operation can also be placed earlier in the Pipeline when inspecting an intermediate rendering result.

---

# 3. Package Output

Rendering produces a georeferenced raster. The Build workflow may then continue with additional configured processing.

```mermaid
flowchart LR
    Render([Georeferenced Render])
    Package[Edge Treatment / Packaging]
    Output([GeoTIFF / MBTiles / PMTiles])
    Publish[Optional Publishing]
    Render --> Package
    Package --> Output
    Output --> Publish
```

Depending on the configured Build target, subsequent steps may:

* apply edge treatment such as vignetting;
* create MBTiles or PMTiles;
* produce other distribution formats; or
* publish the completed result.

These operations are part of the configured Build workflow rather than requirements of the Render Engine.

---

# Build Workflow

LandWeaver provides a dependency-based Build framework to coordinate Driver preparation, rendering, packaging, and
publishing.

Each configured Build step declares:

* its dependencies;
* its inputs;
* its output;
* the command  it executes; and
* its parameters.

A complete sample Build might follow:

```text
Raw GIS files
→ DEM preparation
→ environmental and thematic Drivers
→ derived Drivers such as slope and hillshade
→ LandWeaver render
→ create MBTiles or PMTiles
→ optional publishing
```

Because the Build workflow captures both processing order and parameters, it also serves as the reproducible record of
how an output was produced.

A complex render does not depend on remembering the sequence of manual commands used previously or which steps are
up to date. The same configured
Build can be run again later to reproduce the result.

---

# LandWeaver App

The app provides these tabs:

* **Palette** — edits individual color ramps and categorical Themes used by Surfaces.

* **Blend** — provides a workspace for editing four related Palettes simultaneously and displays a preview showing how
  those four
  Palettes blend together.

  The Blend tab does **not** define rendering Pipeline blend operations. Actual Surface and Buffer blending is
  configured
  in Render Settings.

* **Render** — configures Render Sources, Factors, Surfaces, Modifiers, Noise Profiles, and the compositing Pipeline, and 
runs full or preview renders. It typically uses Drivers prepared by the Build tab and is the primary workspace for tuning and 
reviewing rendering settings.
* **Build** — runs the configured Build workflow for a selected Region to prepare Drivers, render the output, and optionally 
package it as MBTiles or PMTiles and publish it. Rebuilding is generally needed at project setup or when Raw Sources, regional 
settings, or Driver-preparation settings change. Visual tuning usually happens in the Render tab using existing Drivers.

* **Regions** — manages Regional Profiles, including raw inputs, target extents, output settings, and selected
  overrides to the
  reusable workflow. A region is a named configuration containing Raw Sources, target extents, output settings, and workflow 
overrides. The  underlying build system uses the term "profile" for regions and that is
the name of the configuration section. 

---

# Typical Workflows

## Routine Style Tuning

This is the most common workflow:

```text
Palette / Blend
→ Render Settings
→ Preview
→ repeat
```

Prepared Drivers generally remain unchanged while the user adjusts:

* Palettes and Themes;
* Surfaces;
* Factors;
* Modifiers;
* Noise Profiles; and
* compositing behavior.

## Substitute a Rendering Input

The sample pipeline can remain intact while changing the data that drives part of the render.

```text
Existing terrain Surfaces
→ replace precipitation Factor with another Source
→ adjust Factor mapping
→ Preview
```

This allows experimentation with different spatial controls without reconstructing the surrounding Surface and Pipeline
structure.

## Add a Region

```text
Copy or add a Profile
→ select regional raw inputs
→ set the target extent
→ add necessary overrides
→ Build
```

The existing sample workflow prepares the Drivers and runs the renderer for the new Region.

## Change Driver Preparation

```text
sample Source Settings
→ modify the necessary steps or parameters
→ Build
```

This is a more advanced workflow used when:

* introducing a new raw dataset;
* adding a new Driver;
* replacing a source;
* changing alignment or reprojection behavior;
* changing derived raster processing; or
* otherwise altering the reusable preparation workflow.

Even here, the normal approach is to modify the relevant portion of the sample pipeline rather than recreate the
complete dependency graph.

---

# Design Goals

LandWeaver is built around these  goals.

### Repeatable Raster Preparation

The many steps required to normalize and prepare source rasters should be captured in configuration rather than
remembered and
repeated manually.

LandWeaver provides reusable tools for those operations, while the Build workflow preserves their order and parameters.

### Reproducible Rendering

The visual result should be reproducible.

A user should be able to return to a project later, select the same Region and configuration, run Build, and reproduce
the same
output without reconstructing earlier experiments.

### Flexible, but Not From Scratch

LandWeaver does not impose a fixed cartographic model.

Regions, datasets, Palettes, Factors, Surfaces, Modifiers, and major parts of the Build workflow can all be changed.

At the same time, sophisticated raster workflows contain many interacting steps. The sample pipeline provides a
proven starting
point so users can concentrate on adapting the map rather than rebuilding the entire system.

The core LandWeaver workflow is therefore:

```text
Prepare once
→ configure visually
→ experiment freely
→ reproduce reliably
```

LandWeaver combines **repeatable GIS preparation** with **flexible naturalistic compositing** so sophisticated raster
maps can be
both visually rich and reproducible.

### Rich Results

Raster layers should look like parts of a landscape rather than independent GIS overlays.

Noise, smoothing, Factors, Modifiers, edge treatment, and compositing operations can be used to provide controlled ways to handle
boundaries
or introduce natural variation.