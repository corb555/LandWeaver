# LandWeaver

> **Status:** LandWeaver is under active development and is not ready for production use.

**LandWeaver** is a configuration driven raster renderer for creating refined, naturalistic map backgrounds from
Digital Elevation Models (DEMs) and other georeferenced raster data.

It is designed for GIS analysts, cartographers, and map designers who need more control than a conventional color-relief,
hillshade, or static layer style provides. LandWeaver combines terrain, environmental data, categorical themes, color
ramps, and controlled spatial texture through a reproducible compositing pipeline.

The central idea is simple:

> **Source rasters do more than determine what appears on the map — they can control how the map is rendered.**

For example, precipitation can control the transition between arid and humid terrain palettes, canopy density can control
the transition between exposed and vegetated surfaces, elevation can drive snow treatment, and categorical land-cover or
geology data can introduce water, rock, glacier, volcanic, playa, or other regional treatments.

LandWeaver is especially useful for terrain-rich maps, geology and environmental visualization, naturalistic basemaps,
and other raster-heavy workflows where visual quality, repeatability, regional consistency, and control over preprocessing
matter.

![Build Tab](images/build_tab.png)

## What Makes LandWeaver Different?

### Data-driven cartographic compositing

LandWeaver treats raster data as cartographic control information.
This is great for features like cross-blended hypsometric tints.
It is a node-based raster compositing engine.

Instead of assigning one fixed appearance to an entire layer, you can derive continuous control rasters and use them to
blend between multiple visual treatments. This makes it possible to create transitions such as:

- arid to humid terrain based on precipitation;
- exposed ground to dense vegetation based on canopy cover;
- lowland to alpine treatment based on elevation;
- terrain-dependent rock, snow, water, glacier, or volcanic overlays;
- other map-specific transitions driven by continuous or categorical GIS data.

This allows the rendered appearance to follow the geography rather than relying on manually drawn style boundaries.

### Natural treatment of categorical and coarse raster data

Categorical datasets are often much coarser than the DEM or final rendered output. Simply resampling them to a higher
resolution can produce obvious stair-stepped boundaries and mechanically sharp transitions.

LandWeaver can convert individual categories into continuous influence fields, apply category-specific smoothing,
variation, and texture, then resolve overlapping influences back into coherent thematic regions.

Different categories can be treated differently. A rock boundary may remain relatively crisp while playa, vegetation,
water, or other naturally diffuse features can receive a softer edge.

This makes coarse thematic data much easier to integrate into high-resolution cartographic imagery without simply
displaying the source raster's block structure.

### Reproducible raster preprocessing

Raster preprocessing is often one of the most difficult and error-prone parts of a multi-source mapping project.

Inputs from different agencies and datasets may use different coordinate reference systems, extents, resolutions, data
types, nodata conventions, block sizes, or file layouts. Manually repeating alignment, reprojection, resampling, terrain
derivation, compression, and intermediate-file creation for every region quickly becomes difficult to reproduce.

LandWeaver includes a declarative preprocessing pipeline that can prepare raw source data before rendering. Typical steps
include:

- aligning rasters to a reference DEM;
- warping sources to a common CRS;
- resampling to a common grid and resolution;
- converting expected data types;
- generating slope and hillshade rasters;
- preparing masks and derived rasters;
- producing tiled and compressed GeoTIFFs;
- running the same preprocessing recipe for additional regions.

The goal is to make the renderer's inputs predictable and repeatable. Once a region has been prepared, the rendering
pipeline can assume that its raster sources align correctly.

### Fast visual iteration without losing reproducibility

LandWeaver is intended to support an iterative cartographic workflow.

You can change palette colors, factor behavior, smoothing, texture, compositing parameters, or pipeline settings and use
small previews to evaluate the result quickly before committing to a full render.

The visual result is still defined by text-based configuration and palette files rather than a collection of unrecorded
manual edits. A successful style can therefore be reproduced later, version controlled, and applied consistently to
other regions.

### Consistent styling across regions

A LandWeaver configuration describes a rendering method rather than a one-off image.

Once source rasters for another region have been prepared to the same contract, the same factors, palettes, surfaces,
textures, and compositing pipeline can be reused. This is useful when building a family of regional maps that should share
the same cartographic language while still responding to their local terrain and environmental data.

## Is LandWeaver Right for You?

LandWeaver is likely a good fit if you:

- work primarily with DEMs and other georeferenced raster datasets;
- want a rendered cartographic raster rather than an interactive vector style;
- need several environmental datasets to influence appearance continuously;
- want more natural transitions than ordinary categorical raster styling provides;
- need to combine terrain, vegetation, climate, geology, land cover, or similar data into one coherent visual product;
- spend significant effort aligning and preparing heterogeneous raster inputs;
- want the same preprocessing and rendering method to be reproducible across multiple regions;
- are comfortable using configuration files to describe a rendering workflow while using a GUI for previewing and tuning.

LandWeaver is probably not the right tool if you:

- primarily need vector cartography or feature-level label placement;
- only need a conventional hillshade or simple `gdaldem color-relief` result;
- need a general-purpose GIS analysis environment;
- want every styling decision to be made through a fully WYSIWYG editor;
- do not need a repeatable raster preprocessing or compositing workflow.

LandWeaver complements a GIS rather than replacing one. A GIS remains the appropriate environment for analysis, editing,
data inspection, and many forms of cartographic production. LandWeaver focuses specifically on preparing raster inputs
and turning them into repeatable, highly controlled rendered imagery.

## Core Concepts

LandWeaver uses a small set of concepts that are useful to understand before reading the detailed usage guide.

### Sources

**Sources** are the georeferenced raster inputs used by a render.

Typical sources include:

- elevation;
- precipitation;
- canopy density;
- slope;
- hillshade;
- lithology;
- land cover;
- categorical theme rasters such as water, glacier, rock, playa, or volcanic classes.

Sources provide the raw spatial information from which the render is constructed.

### Factors

**Factors** are derived control rasters used as masks, blend weights, or effect strengths.

They commonly range from `0.0` to `1.0`.

Examples:

- a canopy factor can be weak in open terrain and strong in dense forest;
- a snow factor can increase above a selected elevation;
- a moisture factor can transition from arid to humid conditions;
- a categorical factor can describe the influence of a land-cover class near its boundary.

Factors generally do not define color themselves. They control **where** and **how strongly** a visual treatment is
applied.

### Surfaces

**Surfaces** are cartographic raster treatments that can be combined by the rendering pipeline.

Examples include:

- an arid elevation surface;
- a humid elevation surface;
- a vegetation surface;
- a snow surface;
- a shaded-relief surface;
- a categorical theme surface;
- a textured rock or volcanic surface.

A surface may use an elevation color ramp, categorical palette, raster source, modifier, texture, or other rendering
process.

An elevation color ramp is conceptually similar to `gdaldem color-relief`, but LandWeaver can create several related
surfaces and blend them spatially.

### Pipeline

The **Pipeline** is the ordered set of compositing operations that produces the final image.

A pipeline can:

- create the initial canvas;
- blend two surfaces using a factor;
- combine arid and humid terrain;
- blend exposed and vegetated surfaces using canopy density;
- composite categorical themes such as rock, glacier, or water;
- multiply hillshade into the image;
- add controlled texture, highlights, or finishing passes.

The pipeline describes how the prepared visual components become the final rendered raster.

## Rendering Model

```mermaid
flowchart LR
    Sources[(Sources)]

    subgraph Generation [Raster and Style Generation]
        direction TB
        Fact[Factors]
        Surf[Surfaces]
    end

    Pipe{Pipeline}
    Out([Final Output])

    Sources --> Fact
    Sources --> Surf
    Fact --> Pipe
    Surf --> Pipe
    Pipe --> Out

    style Sources fill: #334155, color: #fff
    style Fact fill: #64748b, color: #fff
    style Surf fill: #64748b, color: #fff
    style Pipe fill: #0ea5e9, color: #fff
    style Out fill: #10b981, color: #fff
```

A Western US render, for example, might use:

1. a DEM as the common reference grid and elevation source;
2. precipitation to blend between arid and humid terrain palettes;
3. canopy density to blend between exposed and vegetated surfaces;
4. a categorical land-cover dataset to introduce water, glacier, volcanic, rock, and playa treatments;
5. hillshade and controlled spatial texture as finishing components.

The same rendering method can then be applied to another prepared region without recreating the style manually.

## Typical Workflow

A typical LandWeaver project has two related workflows: **prepare the raster data** and **design the render**.

### 1. Prepare a region

Use the Build workflow to turn raw source datasets into aligned render inputs.

A region normally begins with a reference DEM. Other raster sources are warped, aligned, resampled, or derived so that
they share a predictable grid and format.

This preprocessing usually needs to be done only when establishing or changing the source data for a region.

### 2. Define sources and cartographic logic

The render configuration identifies the source rasters and defines factors that convert those inputs into useful
cartographic controls.

For example, annual precipitation values might be mapped into an arid-to-humid factor, while canopy density becomes a
base-to-vegetation factor.

### 3. Design palettes and surfaces

Use elevation ramps, categorical palettes, texture settings, and surface definitions to establish the visual treatments
that the factors will control.

Related palettes can be edited together when several surfaces need to remain visually coordinated.

### 4. Compose the rendering pipeline

Define the ordered operations that blend and composite the surfaces.

The pipeline might build a terrain base, blend vegetation, add thematic classes, apply hillshade, and then perform final
texture or contrast adjustments.

### 5. Preview and tune

Render a small region around a selected location to evaluate changes quickly.

Adjust factors, palettes, smoothing, modifiers, or pipeline parameters and repeat until the result is satisfactory.

### 6. Render the full region

Generate the complete raster when the style is ready.

The same configuration can then be reused with other prepared regions to maintain consistent cartographic treatment.

## The Editor

The LandWeaver editor provides four main workspaces.

### Render

The **Render** tab is the primary workspace for editing the render configuration and generating previews or full renders.

It exposes the main rendering components, including sources, factors, surfaces, noise profiles, modifiers, and pipeline
steps.

### Palette

The **Palette** tab edits a single elevation color ramp or categorical palette.

Elevation stops and colors can be adjusted with a color picker and inspected as a continuous gradient.

### Blend

The **Blend** tab edits a coordinated family of palettes and previews how they combine.

For example, a render may contain Humid and Arid groups, with Base and Vegetation palettes inside each group. The editor
lets the map designer tune all four together and preview both dimensions of the blend before rendering.

This is useful when several related surfaces need to remain visually coherent across elevation and environmental
transitions.

### Build

The **Build** tab provides a general-purpose, incremental workflow system for preparing raster inputs. A workflow may 
invoke LandWeaver rendering, GDAL operations, or arbitrary external commands.

It can coordinate GDAL and helper-tool operations for alignment, reprojection, resampling, terrain derivation, format
normalization, rendering, and downstream raster or tile generation.

Because the workflow is configuration-driven, the exact preprocessing used for one region can be repeated for another
rather than reconstructed manually.

## Configuration and Reproducibility

LandWeaver keeps rendering and preprocessing decisions in text-based configuration and palette files.

This makes the workflow:

- inspectable;
- version controllable;
- repeatable;
- portable between regions;
- easier to review than a long sequence of manual GIS operations.

A rendered image is therefore not just an exported artifact. It is the result of a recorded source-preparation and
cartographic pipeline that can be run again.

## Usage Guide

The README is intended to explain what LandWeaver does and provide the mental model needed to evaluate it.

See the detailed usage guide for installation, project setup, configuration reference, preprocessing examples, factor and
surface configuration, palette editing, preview workflows, and full rendering.
