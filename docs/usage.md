
## LandWeaver Usage

LandWeaver  is a visual configuration environment for building, previewing, and refining render settings.

It provides four main tabs:

- **Render:** configure rendering parameters and generate full or preview renders
- **Palette:** view and edit a category palette or an color-relief palette
- **Blend:** view and edit multiple related palettes.  For some renders you might blend palettes, for example,
blending an arid and humid palette using a precipitation factor.  This tab is similar
to the Palette editor except you edit 4 palettes simultaneously and can visualize different blends.
- **Build:** This will run a full data pre-processing pipeline such as aligning multiple datasets, rendering them and 
generating standard rasters, mbtiles or pmtiles.  The full build is generally only needed for the initial setup of
input rasters for a region.

Together, these tabs support the full workflow: prepare the data, design the visual palette, define the rendering logic,
and build the final image.

## Render  Tab

The **Render** tab is the main workspace for defining how a render is constructed and then previewing the results or
generating a full raster.

The editor can configure:

- **Files and Sources:** define input GeoTIFFs, DEMs, precipitation rasters, canopy rasters, theme rasters, QML theme
  files,
  and related supporting assets
- **Noise Profiles:** define procedural texture patterns such as fine grain, broad organic variation, mineral staining,
  or subtle surface breakup
- **Modifier Profiles:** apply controlled visual changes to surfaces, often driven by noise; modifiers can shift color,
  add texture,
  vary brightness, or introduce natural irregularity
- **Factors:** configure how raw source data is converted into spatial masks or control signals; for example, a factor
  may map annual
  precipitation values into a moisture gradient by setting 40mm as arid (`0.0`) and 400mm as humid (`1.0`)
- **Surfaces:** define visual materials used by the render; a surface may be based on a color ramp, a categorical theme,
  a hillshade, or another raster-derived visual layer

A detailed usage guide for configuring a render can be found in the [Render Configuration](./render_configuration.md) .

### Render
Once the sources, styles, and pipeline are configured, you can do a quick preview or full render.  Use a full build when
the current settings are ready for complete output. The full build process is intended for final
review, export, or downstream publishing.

## Palette Tab
The palette displays a table of all the elevations for a color-ramp and their associated colors. The
colors can be edited using a standard color picker.  A gradient display of the palette is shown.
The palette tab can also be used to edit colors for a categorical theme raster.

## Blend Tab

The **Blend** tab edits a coordinated set of four palettes and previews how they combine.

The four editable palettes are organized into:

* two **groups**, such as Humid and Arid;
* two matching **palette types** within each group, such as Base and Vegetation.

In the example shown:

| Group | Base palette | Vegetation palette |
|-------|--------------|--------------------|
| Humid | humid base   | humid vegetation   |
| Arid  | arid base    | arid vegetation    |

Each palette contains elevation stops with associated colors. The four palette columns on the right show the source
colors at each elevation.

The two sliders preview blending:

* between the two groups, such as Arid and Humid; and
* between the two palette types, such as Base and Vegetation.

The preview table on the left shows:

* the blended Humid result;
* the blended Arid result; and
* the final result after blending between those two groups.

The vertical color strip provides a continuous preview of the final blended elevation ramp.

The Blend tab supports:

* editing elevation stops;
* changing colors in any of the four palettes;
* comparing corresponding colors across all four palettes;
* previewing the blend within each group;
* previewing the final blend between groups; and
* tuning related palettes together so the resulting transitions remain visually consistent.

The preview represents the configured palette relationships. The final rendered map may differ because the render
pipeline can also apply factors, modifiers, textures, hillshade, scale, contrast, bias, and other effects.

The palettes edited here are defined in the ramps configuration and are referenced indirectly by ramp surfaces.

## Build Tab

The **Build** tab provides utilities for preparing raw spatial data before rendering, running the rendering pipeline,
and post-processing the final image.  This is typically only needed when setting up a new region
for rendering.
Most raster compositing problems become much easier when all sources share the same coordinate reference system, extent,
resolution, block size,
and nodata behavior. The Sources tab normalizes input data so the rendering pipeline can assume that layers align
correctly.
Source normalization can be tedious and error prone in a manual system. LandWeaver has tools to make this much easier
and persist all details for reproducibility.

Typical source-preparation tasks include:

- aligning rasters to a reference DEM
- warping sources to a common CRS
- resampling rasters to a common resolution
- converting source data to expected data types
- creating slope rasters
- creating hillshade rasters
- preparing masks such as forest, precipitation, lithology, or theme masks
- writing tiled and compressed GeoTIFFs for efficient rendering

This tab automatically runs GDAL and helper-tool operations such as:

```bash
▶️  Running step 'AlignForestMask':
gdal-helper align_raster cache/forest_warp.tif build/Sedona/Sedona_DEM.tif build/Sedona/Sedona_forest.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER

▶️  Running step 'SlopeMask':
gdaldem slope -alg Horn "build/Sedona/Sedona_DEM.tif" "build/Sedona/Sedona_temp_float.tif" && \
gdal_translate "build/Sedona/Sedona_temp_float.tif" "build/Sedona/Sedona_slope.tif" -ot Byte -scale 0 90 0 90 \
-co COMPRESS=DEFLATE -co TILED=YES

▶️  Running step 'Hillshade':
gdaldem hillshade build/Sedona/Sedona_DEM.tif build/Sedona/Sedona_plains_hillshade.tif \
  -co TILED=YES \
  -co BLOCKXSIZE=256 \
  -co BLOCKYSIZE=256 \
  -co COMPRESS=DEFLATE \
  -co PREDICTOR=2 \
  -co BIGTIFF=IF_SAFER \
  -compute_edges \
  -z 5 \
  -igor
```

The goal of this tab is to make render inputs predictable, aligned, and ready for compositing.
