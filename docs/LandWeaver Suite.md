# LandWeaver Suite

LandWeaver Suite is a suite of open-source tools designed to create maps in the MapLibre ecosystem.

MapLibre provides a powerful rendering platform, but producing the data and raster assets behind a sophisticated map often 
requires a collection of GIS tools, databases, scripts, and manual processing steps. LandWeaver Suite provides an integrated workflow 
for preparing those assets. _GeoDataWeaver_ prepares, ranks, and publishes vector data for MapLibre, while _LandWeaver_ creates the 
raster surfaces and backgrounds that sit beneath it. These GUIs let a MapLibre user spend more time designing the map and less 
time building and maintaining the data-processing infrastructure required to support it. Once configured all steps are run automatically
with repeatable results. Users can choose to use either tool by itself or use both.

## GeoDataWeaver

GeoDataWeaver is a tool for collecting geographic data from OpenStreetMap files, CSV files, and Shapefiles and preparing it for rendering
in the MapLibre ecosystem. This tool also calculates the feature-importance
rankings used to control map visibility and labeling.

GeoDataWeaver is a GUI which:

* Loads OpenStreetMap and external geographic datasets into PostGIS.
* Converts loaded data into the project’s OpenMapTiles-compatible database design.
* Supports custom OMT-compatible geology and fault sources.
* Builds model-feature datasets for ranking.
* Collects external enrichment data.
* Calculates category-specific importance ranks.
* Publishes the resulting ranks back to PostGIS.
* Creates pmtiles for a Static Web Server

```mermaid
flowchart LR
    A["Load map data sources"] --> B["PostGIS"]
    B --> R["Rank"]
    R --> B
    B --> C["Martin"]
    C --> D["Maputnik - edit style"]
    D --> E["Create PMTiles"]
    E --> F["Publish to Static Server"]

    classDef suite fill:#e8f1fb,stroke:#4a6f94,stroke-width:1.5px;
    classDef external fill:#f4f4f4,stroke:#888,stroke-width:1.5px,stroke-dasharray:5 4;

    class A,R,E,F suite;
    class B,C,D external;
```

## LandWeaver

_LandWeaver_ is a configurable georaster build and rendering system for creating highly refined, naturalistic map backgrounds
from Digital Elevation Models (DEMs) and other raster data.

Its core is an extensive set of powerful, configurable raster-processing and rendering operations. Users assemble these operations
into a **Render Pipeline**, defining how data becomes visual Surfaces, how those Surfaces are modified, and how they are blended
into the final raster. This provides a flexible, repeatable system for creating and refining complex raster maps.

A dependency-based **Build workflow** prepares the required raster Drivers, while fast previews and a settings UI support visual tuning.

LandWeaver’s goals are to:

1. **Prepare heterogeneous GIS rasters repeatably.**
2. **Provide a powerful set of configurable operations for creating complex visual surfaces.**
3. **Let users assemble and customize sophisticated rendering pipelines.**
4. **Reproduce rendering results reliably from configuration.**
5. **Support fast visual tuning through previews and a simple settings UI.**

A sophisticated raster map often depends on many coordinated steps: reprojection, cropping, resampling, alignment, classification, derivation,
smoothing, validation, color mapping, masking, texture, noise, and compositing.

When performed manually or through ad hoc scripts, these steps can be difficult to reproduce. Settings get forgotten, processing steps
get omitted, and the details behind a previous result can be lost.

_LandWeaver_ captures those steps in  a build workflow and Render Pipeline.


## Required Sub-systems
rasterio
gdal

## Recommended Tools
Martin - Tile Server
Nginx - Static Web Server
Maputnik - GL JS style editor

## Suite Sub-systems
* ImportanceScore
* RasterToolbox (previoulsy named gdal-helper) - various raster preparation tools
* 

## Tool Entry Points:

### Raster Generation:

LandWeaver = "landweaver.application.main_window:main"
land-weaver-cli = "landweaver.application.land_weaver_cli:main"

### Vector Data Generation:

