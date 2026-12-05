# US Pipeline Documentation

**Profile:** `GC`  
**Date:**     2026-08-07 06:31  
**Target Output:** `build/GC/GC_pmtiles_publish.marker`

---

## Overview

Generates naturalistic shaded relief maps from raw Digital Elevation Model (DEM) GeoTIFFs and other sources.

---

## Workflow

```mermaid
graph TD;
    SetupDirs[SetupDirs]:::source;
    DEMVRT[DEMVRT]:::process;
    WarpDEM[WarpDEM]:::process;
    ValidateDEM[ValidateDEM]:::process;
    WarpLithMask[WarpLithMask]:::source;
    HazeLithMask[HazeLithMask]:::process;
    VignetteLithMask[VignetteLithMask]:::process;
    AlignLithMask[AlignLithMask]:::process;
    WarpForestMask[WarpForestMask]:::source;
    AlignForestMask[AlignForestMask]:::process;
    AlignPrecipMask[AlignPrecipMask]:::process;
    SlopeMask[SlopeMask]:::process;
    PlainsSlopeMask[PlainsSlopeMask]:::process;
    WarpEVTClasses[WarpEVTClasses]:::source;
    ReclassifyEVTClasses[ReclassifyEVTClasses]:::process;
    AlignEVTClasses[AlignEVTClasses]:::process;
    SmoothEVTClasses[SmoothEVTClasses]:::process;
    MountainHillshade[MountainHillshade]:::process;
    PlainsHillshade[PlainsHillshade]:::process;
    DualGainHillshade[DualGainHillshade]:::process;
    ValidateDrivers[ValidateDrivers]:::process;
    LandWeaver[LandWeaver]:::process;
    VignetteLayer[VignetteLayer]:::process;
    CreateMBTiles[CreateMBTiles]:::process;
    CreatePMTiles[CreatePMTiles]:::process;
    PublishTif[PublishTif]:::process;
    PublishPMTiles[PublishPMTiles]:::process;
    SetupDirs --> DEMVRT;
    DEMVRT --> WarpDEM;
    WarpDEM --> ValidateDEM;
    WarpDEM --> AlignLithMask;
    WarpDEM --> AlignForestMask;
    WarpDEM --> AlignPrecipMask;
    WarpDEM --> SlopeMask;
    WarpDEM --> AlignEVTClasses;
    WarpDEM --> MountainHillshade;
    WarpDEM --> PlainsHillshade;
    WarpDEM --> ValidateDrivers;
    WarpDEM --> LandWeaver;
    ValidateDEM --> MountainHillshade;
    WarpLithMask --> HazeLithMask;
    HazeLithMask --> VignetteLithMask;
    VignetteLithMask --> AlignLithMask;
    AlignLithMask --> ValidateDrivers;
    AlignLithMask --> LandWeaver;
    WarpForestMask --> AlignForestMask;
    AlignForestMask --> ValidateDrivers;
    AlignForestMask --> LandWeaver;
    AlignPrecipMask --> ValidateDrivers;
    AlignPrecipMask --> LandWeaver;
    SlopeMask --> PlainsSlopeMask;
    PlainsSlopeMask --> DualGainHillshade;
    WarpEVTClasses --> ReclassifyEVTClasses;
    ReclassifyEVTClasses --> AlignEVTClasses;
    AlignEVTClasses --> SmoothEVTClasses;
    AlignEVTClasses --> ValidateDrivers;
    SmoothEVTClasses --> LandWeaver;
    MountainHillshade --> DualGainHillshade;
    PlainsHillshade --> DualGainHillshade;
    DualGainHillshade --> ValidateDrivers;
    DualGainHillshade --> LandWeaver;
    LandWeaver --> VignetteLayer;
    VignetteLayer --> CreateMBTiles;
    VignetteLayer --> PublishTif;
    CreateMBTiles --> CreatePMTiles;
    CreatePMTiles --> PublishPMTiles;
    classDef source fill:#d4edda,stroke:#155724,color:#155724;
    classDef process fill:#e2e3e5,stroke:#383d41,color:#383d41;
```

## Detailed Steps

### SetupDirs

> **Initialization.**
> Ensures that the shared DEM directory and the transient Build directory exist.


**Output:** `build/GC/.dirs_setup`

**Command:**

```bash
mkdir -p build/GC build/GC cache && touch build/GC/.dirs_setup
```

---

### WarpLithMask

> Warp (clip + reproject)

**Inputs:**

* `sources/scl_clastics.tif`

**Output:** `cache/warp_lith_tmp1.tif`

**Command:**

```bash
gdalwarp -r near "sources/scl_clastics.tif" "cache/warp_lith_tmp1.tif" -te -12722890 3996989 -11886491 4834925 -t_srs epsg:3857 \
 -srcnodata 0 -dstnodata 0 -overwrite -multi --config GDAL_CACHEMAX 30%
```

---

### WarpForestMask

> Warp (clip + reproject) Landfire EVH to US West extent in byte format.

**Inputs:**

* `sources/LF2024_CC_CONUS.tif`

**Output:** `cache/forest_warp.tif`

**Command:**

```bash
gdalwarp "sources/LF2024_CC_CONUS.tif" "cache/forest_warp.tif" -te -14077656 2879275 -11472571 6439082 -t_srs epsg:3857 -co COMPRESS=DEFLATE -co PREDICTOR=2 \
 -dstnodata 255 -ot Byte -r near -overwrite -multi --config GDAL_CACHEMAX 30%
```

---

### WarpEVTClasses

> Warp (clip + reproject) Landfire EVT to US West extent.

**Inputs:**

* `sources/LF2024_EVT_CONUS.tif`

**Output:** `cache/EVT_warp.tif`

**Command:**

```bash
gdalwarp -r near "sources/LF2024_EVT_CONUS.tif" "cache/EVT_warp.tif" -te -14077656 2879275 -11472571 6439082 -t_srs epsg:3857 -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER \
 -srcnodata -9999 -dstnodata -9999 -overwrite -multi --config GDAL_CACHEMAX 30%
```

---

### DEMVRT

> **Data Aggregation.**
> Combines multiple source DEMS (tiles) into a Virtual Raster (VRT).
> This acts as the unified entry point for DEM processing.


**Inputs:**

* `sources/USGS_13_n36w112_20240614.tif`
* `sources/USGS_13_n36w113_20240614.tif`
* `sources/USGS_13_n37w112_20240614.tif`
* `sources/USGS_13_n37w113_20240614.tif`

**Output:** `build/GC/GC.vrt`

**Command:**

```bash
gdalbuildvrt -strict -overwrite -resolution highest -vrtnodata -9999 build/GC/GC.vrt sources/USGS_13_n36w112_20240614.tif sources/USGS_13_n36w113_20240614.tif sources/USGS_13_n37w112_20240614.tif sources/USGS_13_n37w113_20240614.tif
```

---

### HazeLithMask

> **Mask Alignment.**
> Smooth lith layer. Global CACHE extent


**Inputs:**

* `cache/warp_lith_tmp1.tif`

**Output:** `cache/haze_lith.tif`

**Command:**

```bash
gdal-helper haze --sigma 8.0 cache/warp_lith_tmp1.tif cache/haze_lith.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER
```

---

### ReclassifyEVTClasses

> Reclassify USWest Landfire EVT to key classes.

**Inputs:**

* `cache/EVT_warp.tif`
* `config/reclassify.yml`

**Output:** `cache/EVT_themed.tif`

**Command:**

```bash
gdal-helper reclassify "cache/EVT_warp.tif" "cache/EVT_themed.tif" --config "config/reclassify.yml"
```

---

### WarpDEM

> **Reprojection & Resampling.**
> Converts the VRT into a physical GeoTIFF in the target projection (Web Mercator),
> cropped to the target extent, and resampled to the target resolution.


**Inputs:**

* `build/GC/GC.vrt`

**Output:** `build/GC/GC_DEM.tif`

**Command:**

```bash
gdalwarp build/GC/GC.vrt build/GC/GC_DEM.tif -r cubicspline -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -t_srs epsg:3857 -te -12502454 4284608 -12407504 4406686 -wo INIT_DEST=NO_DATA -overwrite -multi -dstnodata -9999 -dstalpha --config GDAL_CACHEMAX 30%
```

---

### VignetteLithMask

> Applies Edge Vignetting.
> Fades the transparency at the edges of the map to allow it to blend
> seamlessly into other map layers or backgrounds. Global CACHE extent.


**Inputs:**

* `cache/haze_lith.tif`

**Output:** `cache/lith_vignette.tif`

**Command:**

```bash
gdal-helper vignette cache/haze_lith.tif cache/lith_vignette.tif --border 5 --noise 20 --warp 50
```

---

### ValidateDEM

> **Quality Assurance.**
> Verifies that the generated DEM is valid and meets minimum size requirements
> before computationally expensive steps begin.


**Inputs:**

* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_DEM.valid`

**Command:**

```bash
gdal-helper validate_raster build/GC/GC_DEM.tif --min-bytes 50000 --min-pixels 100000 && touch build/GC/GC_DEM.valid
```

---

### AlignForestMask

> **Mask Alignment.**
> Snap-to-grid (match DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**

* `cache/forest_warp.tif`
* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_forest.tif`

**Command:**

```bash
gdal-helper align_raster cache/forest_warp.tif build/GC/GC_DEM.tif build/GC/GC_forest.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER
```

---

### AlignPrecipMask

> **Raster Alignment.**
> Snap-to-grid (match DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**

* `sources/US_raw_precip.tif`
* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_precip.tif`

**Command:**

```bash
gdal-helper align_raster sources/US_raw_precip.tif build/GC/GC_DEM.tif build/GC/GC_precip.tif
```

---

### SlopeMask

> **Slope Calculation.**
> Creates a slope in degrees in byte format aligned to DEM layer


**Inputs:**

* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_slope.tif`

**Command:**

```bash
gdaldem slope -alg Horn "build/GC/GC_DEM.tif" "build/GC/GC_temp_float.tif" && \
gdal_translate "build/GC/GC_temp_float.tif" "build/GC/GC_slope.tif" -ot Byte -scale 0 90 0 90 \
 -co COMPRESS=DEFLATE -co TILED=YES
```

---

### AlignEVTClasses

> **Raster Alignment.**
> Snap-to-grid (match to local DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**

* `cache/EVT_themed.tif`
* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_EVT_align_tmp.tif`

**Command:**

```bash
gdal-helper align_raster cache/EVT_themed.tif build/GC/GC_DEM.tif build/GC/GC_EVT_align_tmp.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER -r near
```

---

### PlainsHillshade

> **Micro-Relief Generation.**
> Generates a high-gain hillshade using extreme Z-factors and multidirectional lighting,
> optimized to reveal subtle textures (creeks, erosion) in otherwise flat terrain.


**Inputs:**

* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_plains_hillshade.tif`

**Command:**

```bash
gdaldem hillshade build/GC/GC_DEM.tif build/GC/GC_plains_hillshade.tif -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -compute_edges -z 5 -igor
```

---

### AlignLithMask

> **Mask Alignment.**
> Resamples layer to match the pixel grid of this item's DEM so it can be used for blending layers


**Inputs:**

* `cache/lith_vignette.tif`
* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_lith.tif`

**Command:**

```bash
gdal-helper align_raster cache/lith_vignette.tif build/GC/GC_DEM.tif build/GC/GC_lith.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER
```

---

### MountainHillshade

> **Macro-Relief Generation.**
> Generates a hillshade optimized to show the form and structure of mountains.


**Inputs:**

* `build/GC/GC_DEM.tif`

**Output:** `build/GC/GC_mountain_hillshade.tif`

**Command:**

```bash
gdaldem hillshade build/GC/GC_DEM.tif build/GC/GC_mountain_hillshade.tif -co COMPRESS=DEFLATE -co TILED=YES -compute_edges -z 2 -igor
```

---

### PlainsSlopeMask

> **Slope Mask Generation.**
> Converts slope degrees into a 0-255 mask using a scaled cutoff.
> Used to mask flat areas (Plains).


**Inputs:**

* `build/GC/GC_slope.tif`

**Output:** `build/GC/GC_plains_slope_mask.tif`

**Command:**

```bash
gdal_translate -ot Byte -exponent 1 -scale 2 7 build/GC/GC_slope.tif build/GC/GC_plains_slope_mask.tif
```

---

### SmoothEVTClasses

> Smooth EVT classes.

**Inputs:**

* `build/GC/GC_EVT_align_tmp.tif`
* `config/reclassify.yml`

**Output:** `build/GC/GC_EVT_themed.tif`

**Command:**

```bash
gdal-helper smooth_categories "build/GC/GC_EVT_align_tmp.tif" "build/GC/GC_EVT_themed.tif" --config "config/reclassify.yml"
```

---

### DualGainHillshade

> **Composite: Hillshade.**
> Combines 'Mountain' and 'Plains' hillshades using the Slope Mask.
> This ensures details are visible in the flats without over-sharpening the mountains.


**Inputs:**

* `build/GC/GC_mountain_hillshade.tif`
* `build/GC/GC_plains_hillshade.tif`
* `build/GC/GC_plains_slope_mask.tif`

**Output:** `build/GC/GC_hillshade.tif`

**Command:**

```bash
gdal-helper masked_blend build/GC/GC_mountain_hillshade.tif build/GC/GC_plains_hillshade.tif build/GC/GC_plains_slope_mask.tif build/GC/GC_hillshade.tif
```

---

### ValidateDrivers

> **Quality Assurance.**
> Verifies that the drivers valid and meets minimum size requirements
> for final raster steps.


**Inputs:**

* `build/GC/GC_forest.tif`

**Output:** `build/GC/GC_DRIVER.valid`

**Command:**

```bash
gdal-helper validate_raster build/GC/GC_forest.tif --min-bytes 50000 --min-pixels 100000 && touch build/GC/GC_DRIVER.valid
```

---

### LandWeaver

> **Render: Run LandWeaver**
> Builds a natural-looking terrain color raster by computing a
> color from elevation and environmental rasters


**Inputs:**

* `config/render.yml`
* `config/EVT_theme.qml`
* `config/humid_base_color_ramp.txt`
* `config/arid_base_color_ramp.txt`
* `config/humid_vegetation_color_ramp.txt`
* `config/arid_vegetation_color_ramp.txt`

**Output:** `build/GC/GC_biome.tif`

**Command:**

```bash
land-weaver-cli --prefix GC --output-suffix "_biome" --progress --output build/GC/GC_biome.tif
```

---

### VignetteLayer

> Applies Edge Vignetting.
> Fades the transparency at the edges of the map to allow it to blend
> seamlessly into other map layers or backgrounds.


**Inputs:**

* `build/GC/GC_biome.tif`

**Output:** `build/GC/GC_relief.tif`

**Command:**

```bash
gdal-helper vignette build/GC/GC_biome.tif build/GC/GC_relief.tif --border 2 --noise 20 --warp 50
```

---

### CreateMBTiles

> Converts to Web Format.
> Translates the final GeoTIFF into an optimized MBTiles database
> with internal pyramids and WebP compression for distribution.


**Inputs:**

* `build/GC/GC_relief.tif`

**Output:** `build/GC/GC_relief.mbtiles`

**Command:**

```bash
gdal-helper create_mbtiles build/GC/GC_relief.tif build/GC/GC_relief.mbtiles --co TILE_FORMAT=WEBP --co QUALITY=100 --r CUBIC --minzoom 9 --maxzoom 16
```

---

### PublishTif

> Publishes the source GeoTIFF to the tile server or final directory.


**Inputs:**

* `build/GC/GC_relief.tif`

**Output:** `build/GC/GC_tif_publish.marker`

**Command:**

```bash
gdal-helper publish build/GC/GC_relief.tif '/Volumes/Mike EXT/Tile_Data/Mapnik/img' --marker-file build/GC/GC_tif_publish.marker
```

---

### CreatePMTiles

> Archive Conversion.
> Converts the MBTiles database into a cloud-native PMTiles archive.


**Inputs:**

* `build/GC/GC_relief.mbtiles`

**Output:** `build/GC/GC_relief.pmtiles`

**Command:**

```bash
gdal-helper create_pmtiles build/GC/GC_relief.mbtiles build/GC/GC_relief.pmtiles
```

---

### PublishPMTiles

> Publishes the final PMTiles archive to the tile server or final directory.


**Inputs:**

* `build/GC/GC_relief.pmtiles`

**Output:** `build/GC/GC_pmtiles_publish.marker`

**Command:**

```bash
gdal-helper publish build/GC/GC_relief.pmtiles '/Volumes/Mike EXT/Tile_Data/Mapnik/img' --marker-file build/GC/GC_pmtiles_publish.marker
```

---