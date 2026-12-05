
# LiteBuild Project Pipeline Documentation

**Profile:** `USWest`  
**Date:**     2026-10-01 18:06  
**Target Output:** `build/USWest/USWest_pmtiles_publish.marker`

---

## Overview
Generates naturalistic shaded relief maps from raw Digital Elevation Model (DEM) GeoTIFFs and other sources.

---

## Provenance

### Data Sources

#### evt_road_patch

Manual QGIS polygon layer to fill road cuts and transportation  corridors that appear as missing gaps in LANDFIRE EVT.

**Files:**
* `input/sources/EVT_manual_patch.gpkg` — 96.0 KB; modified 2026-09-30 16:18:13

#### landfire_evt

LANDFIRE 2024 existing vegetation type raster.  Used for theme layers: volcanic, rock, playa, etc. URL: https://landfire.gov/data/FullExtentDownloads Selection - Theme: Vegetation, Region: CONUS, Layer: Existing Vegetation Type (EVT)

**Citation:** LANDFIRE, 2024, Existing Vegetation Type Layer, LANDFIRE 2.4.0,  U.S. Department of the Interior, Geological Survey, and U.S. Department  of Agriculture. https://landfire.gov/

**Files:**
* `input/sources/LF2024_EVT_CONUS.tif` — 2.7 GB; modified 2026-01-15 12:48:46

#### landfire_tree_canopy

LANDFIRE 2024 tree canopy cover (0–100%) raster. Used as a continuous blend factor between base terrain and forest palettes. URL: https://landfire.gov/data/FullExtentDownloads Selection - Theme: Fuel, Region: CONUS, Layer: Forest Canopy Cover (CC)

**Citation:** LANDFIRE, 2024, Forest Canopy Cover Layer, LANDFIRE 2.4.0,  U.S. Department of the Interior, Geological Survey, and U.S. Department  of Agriculture. https://landfire.gov/

**Files:**
* `input/sources/LF2024_CC_CONUS.tif` — 1.5 GB; modified 2026-01-14 15:53:40

#### osm_source

OpenStreetMap regional extract in PBF format. Used to extract major  highway corridors, railways, and named volcanic/physiographic features. URL: https://download.geofabrik.de/north-america/

**Attribution:** © OpenStreetMap contributors

**Citation:** OpenStreetMap contributors (2026). OpenStreetMap data retrieved under the  Open Database License (ODbL). https://www.openstreetmap.org/copyright

**Files:**
* `input/sources/uswest.osm.pbf` — 6.0 GB; modified 2026-09-27 12:38:33

#### precipitation

Annual precipitation raster used as an aridity/humidity environmental  blend input to LandWeaver. URL: https://prism.oregonstate.edu/normals/ Selection: PRISM 800m 30-year normal Annual precipitation.

**Citation:** PRISM Climate Group, Oregon State University, 30-Year Normals  (1991–2020), published 2024. https://prism.oregonstate.edu/

**Files:**
* `input/sources/US_raw_precip.tif` — 655.8 MB; modified 2026-01-13 08:56:47

#### usgs_gmted

USGS/NGA GMTED2010 7.5 arc-second (~225m) mean elevation grid  used for broad regional base relief. URL: https://earthexplorer.usgs.gov/ Selection - Digital Elevation -> GMTED2010 -> 7.5 ARC SEC (Mean)

**Citation:** Danielson, J.J., and Gesch, D.B., 2011, Global multi-resolution terrain  elevation data 2010 (GMTED2010): U.S. Geological Survey Open-File Report  2011–1073, 26 p. DOI: 10.3133/ofr20111073.

**Files:**
* `input/10n090w_20101117_gmted_mea075.tif` — 263.8 MB; modified 2011-02-11 10:54:34
* `input/10n120w_20101117_gmted_mea075.tif` — 263.8 MB; modified 2011-02-11 10:55:31
* `input/30n090w_20101117_gmted_mea075.tif` — 263.8 MB; modified 2011-02-11 10:54:49
* `input/30n120w_20101117_gmted_mea075.tif` — 263.8 MB; modified 2011-02-11 10:55:47
* `input/30n150w_20101117_gmted_mea075.tif` — 263.8 MB; modified 2025-07-15 19:26:32

#### world_ecological_regions

USGS World Ecological Land Units (ELUs) 2015 250m global raster. Used for regional lithology classifications (siliciclastic, carbonate, etc.). URL: https://www.sciencebase.gov/catalog/item/63c9d475d34e06fef14f3b22 Download Archive: WorldEcologicalLandUnits2015Data.zip

**Citation:** Sayre, R., 2014, World Ecological Land Units (ELUs) 2015: U.S. Geological Survey data release. DOI: 10.5066/P9WRNPTN.

**Files:**
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif` — 1.8 GB; modified 2016-02-12 12:45:00

### Config Sources

#### config_color_ramp

Color-ramp definition files defining hypsometric elevation palettes. Configured via LandWeaver Blend Tab.

**Files:**
* `config/arid_base_color_ramp.txt` — 247 B; modified 2026-09-12 16:13:58
* `config/arid_vegetation_color_ramp.txt` — 242 B; modified 2026-09-12 16:13:58
* `config/humid_base_color_ramp.txt` — 241 B; modified 2026-09-12 16:19:33
* `config/humid_vegetation_color_ramp.txt` — 241 B; modified 2026-09-12 16:19:33

#### config_reclassify

Category lookup tables reclassifying source categorical rasters  into LandWeaver thematic classes.

**Files:**
* `config/landfire_evt_reclassify.yml` — 712 B; modified 2026-09-30 14:58:30
* `config/world_eco_lith_reclassify.yml` — 375 B; modified 2026-08-07 17:03:31

#### config_theme

QGIS category theme definitions mapping land cover classes (volcanic,  glacier, playa) to thematic colors. Configured via LandWeaver Palette Tab.

**Files:**
* `config/EVT_theme.qml` — 20.4 KB; modified 2026-09-24 17:44:17

#### render_config

Master LandWeaver hillshade, vignette, and blending parameters. Configured via LandWeaver Render Tab.

**Files:**
* `config/render.yml` — 10.6 KB; modified 2026-10-01 10:50:40

### Missing Provenance

* `input/sources/World_Ecological_2015/World_Ecological_2015.tif.vat.dbf` — 188.9 MB; modified 2016-02-12 13:25:00

---

## Workflow  
```mermaid
graph TD;
    SetupDirs[SetupDirs]:::root;
    CreateDEM[CreateDEM]:::process;
    ExtractOSMTransport[ExtractOSMTransport]:::root;
    CreateTransportMask[CreateTransportMask]:::process;
    CleanDEM[CleanDEM]:::process;
    CreateVignetteAlpha[CreateVignetteAlpha]:::process;
    WarpLith[WarpLith]:::root;
    LookupLithologyValues[LookupLithologyValues]:::process;
    ReclassifyLith[ReclassifyLith]:::process;
    HazeLith[HazeLith]:::process;
    VignetteLith[VignetteLith]:::process;
    AlignLith[AlignLith]:::process;
    WarpForestMask[WarpForestMask]:::root;
    AlignForestMask[AlignForestMask]:::process;
    AlignPrecipMask[AlignPrecipMask]:::process;
    SlopeMask[SlopeMask]:::process;
    FlatsMask[FlatsMask]:::process;
    WarpEVTClasses[WarpEVTClasses]:::root;
    ReclassifyEVTClasses[ReclassifyEVTClasses]:::process;
    RasterizeManualEVTPatch[RasterizeManualEVTPatch]:::process;
    PatchEVTClasses[PatchEVTClasses]:::process;
    AlignEVTClasses[AlignEVTClasses]:::process;
    SmoothEVTClasses[SmoothEVTClasses]:::process;
    MountainHillshade[MountainHillshade]:::process;
    FlatsHillshade[FlatsHillshade]:::process;
    DynamicHillshade[DynamicHillshade]:::process;
    BroadHillshade[BroadHillshade]:::process;
    ValidateDrivers[ValidateDrivers]:::process;
    LandWeaver[LandWeaver]:::process;
    StackVignette[StackVignette]:::process;
    CreateMBTiles[CreateMBTiles]:::process;
    CreatePMTiles[CreatePMTiles]:::process;
    PublishTif[PublishTif]:::process;
    PublishPMTiles[PublishPMTiles]:::process;
    SetupDirs --> CreateDEM;
    CreateDEM --> CreateTransportMask;
    CreateDEM --> CleanDEM;
    CreateDEM --> CreateVignetteAlpha;
    CreateDEM --> AlignLith;
    CreateDEM --> AlignForestMask;
    CreateDEM --> AlignPrecipMask;
    CreateDEM --> AlignEVTClasses;
    CreateDEM --> ValidateDrivers;
    CreateDEM --> LandWeaver;
    ExtractOSMTransport --> CreateTransportMask;
    CreateTransportMask --> CleanDEM;
    CleanDEM --> SlopeMask;
    CleanDEM --> MountainHillshade;
    CleanDEM --> FlatsHillshade;
    CleanDEM --> BroadHillshade;
    CreateVignetteAlpha --> StackVignette;
    WarpLith --> LookupLithologyValues;
    LookupLithologyValues --> ReclassifyLith;
    ReclassifyLith --> HazeLith;
    HazeLith --> VignetteLith;
    VignetteLith --> AlignLith;
    AlignLith --> ValidateDrivers;
    AlignLith --> LandWeaver;
    WarpForestMask --> AlignForestMask;
    AlignForestMask --> ValidateDrivers;
    AlignForestMask --> LandWeaver;
    AlignPrecipMask --> ValidateDrivers;
    AlignPrecipMask --> LandWeaver;
    SlopeMask --> FlatsMask;
    FlatsMask --> DynamicHillshade;
    WarpEVTClasses --> ReclassifyEVTClasses;
    WarpEVTClasses --> RasterizeManualEVTPatch;
    ReclassifyEVTClasses --> PatchEVTClasses;
    RasterizeManualEVTPatch --> PatchEVTClasses;
    PatchEVTClasses --> AlignEVTClasses;
    AlignEVTClasses --> SmoothEVTClasses;
    AlignEVTClasses --> ValidateDrivers;
    SmoothEVTClasses --> LandWeaver;
    MountainHillshade --> DynamicHillshade;
    FlatsHillshade --> DynamicHillshade;
    DynamicHillshade --> ValidateDrivers;
    DynamicHillshade --> LandWeaver;
    BroadHillshade --> LandWeaver;
    LandWeaver --> StackVignette;
    StackVignette --> CreateMBTiles;
    StackVignette --> PublishTif;
    CreateMBTiles --> CreatePMTiles;
    CreatePMTiles --> PublishPMTiles;
    classDef root fill:#d4edda,stroke:#155724,color:#155724;
    classDef process fill:#e2e3e5,stroke:#383d41,color:#383d41;
```

## Detailed Steps
### SetupDirs
> Ensures that the shared DEM directory and the transient Build directory exist.


**Output:** `build/USWest/.dirs_setup`

**Command:**
```bash
mkdir -p build/USWest build/USWest/_tmp cache build/USWest/out && touch build/USWest/.dirs_setup
```
---
### ExtractOSMTransport
> Extracts major OSM highway and rail features used to construct the transportation mask.


**Inputs:**
* `input/sources/uswest.osm.pbf`

**Output:** `cache/uswest_transport.gpkg`

**Command:**
```bash
"scripts/extract_transportation.sh" "input/sources/uswest.osm.pbf" "cache/uswest_transport.gpkg"
```
---
### WarpLith
> Warp (clip + reproject)

**Inputs:**
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif`

**Output:** `cache/world_eco_sw.tif`

**Command:**
```bash
gdalwarp -r near "input/sources/World_Ecological_2015/World_Ecological_2015.tif" "cache/world_eco_sw.tif" -te -12722890 3996989 -11886491 4834925 -t_srs epsg:3857 -srcnodata 0 -dstnodata 0 -overwrite -multi --config GDAL_CACHEMAX 30%
```
---
### WarpForestMask
> Warp (clip + reproject) Landfire EVH to US West extent in byte format.

**Inputs:**
* `input/sources/LF2024_CC_CONUS.tif`

**Output:** `cache/forest_warp.tif`

**Command:**
```bash
gdalwarp "input/sources/LF2024_CC_CONUS.tif" "cache/forest_warp.tif" -te -14137600 2879275 -11472571 6439082 -t_srs epsg:3857 -co COMPRESS=DEFLATE -co PREDICTOR=2 \
 -dstnodata 255 -ot Byte -r near -overwrite -multi --config GDAL_CACHEMAX 30%
```
---
### WarpEVTClasses
> Warp (clip + reproject) Landfire EVT to US West extent.

**Inputs:**
* `input/sources/LF2024_EVT_CONUS.tif`

**Output:** `cache/EVT_warp.tif`

**Command:**
```bash
gdalwarp -r near "input/sources/LF2024_EVT_CONUS.tif" "cache/EVT_warp.tif" -te -14137600 2879275 -11472571 6439082 -t_srs epsg:3857 -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER \
 -srcnodata -9999 -dstnodata -9999 -overwrite -multi --config GDAL_CACHEMAX 30%
```
---
### CreateDEM
> Creates the canonical AOI DEM. This raster defines the profile CRS, extent, resolution, and pixel grid and is used as the alignment template for downstream raster layers.


**Inputs:**
* `input/10n090w_20101117_gmted_mea075.tif`
* `input/10n120w_20101117_gmted_mea075.tif`
* `input/30n090w_20101117_gmted_mea075.tif`
* `input/30n120w_20101117_gmted_mea075.tif`
* `input/30n150w_20101117_gmted_mea075.tif`

**Output:** `build/USWest/USWest_DEM.tif`

**Command:**
```bash
gdal-helper create_dem input/10n090w_20101117_gmted_mea075.tif input/10n120w_20101117_gmted_mea075.tif input/30n090w_20101117_gmted_mea075.tif input/30n120w_20101117_gmted_mea075.tif input/30n150w_20101117_gmted_mea075.tif build/USWest/USWest_DEM.tif -r cubicspline -to ONLY_BEST=YES -to ALLOW_BALLPARK=NO -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -t_srs epsg:3857 -te -13881541 2949623 -9710700 6279401 -ignore_warnings -overwrite
```
---
### LookupLithologyValues
> Extract Lith from World ECO


**Inputs:**
* `cache/world_eco_sw.tif`
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif.vat.dbf`

**Output:** `cache/world_eco_lith_sw.tif`

**Command:**
```bash
gdal-helper lookup_raster --key-field Value --value-field Lit_Val --table input/sources/World_Ecological_2015/World_Ecological_2015.tif.vat.dbf cache/world_eco_sw.tif cache/world_eco_lith_sw.tif
```
---
### ReclassifyEVTClasses
> Reclassify USWest Landfire EVT to key classes.

**Inputs:**
* `cache/EVT_warp.tif`
* `config/landfire_evt_reclassify.yml`

**Output:** `cache/EVT_themed.tif`

**Command:**
```bash
gdal-helper reclassify "cache/EVT_warp.tif" "cache/EVT_themed.tif" --config "config/landfire_evt_reclassify.yml"
```
---
### RasterizeManualEVTPatch
> Create and align EVT patch raster to EVTClasses

**Inputs:**
* `input/sources/EVT_manual_patch.gpkg`
* `cache/EVT_warp.tif`

**Output:** `cache/EVT_patch.tif`

**Command:**
```bash
gdal-helper aligned_rasterize "input/sources/EVT_manual_patch.gpkg" "cache/EVT_warp.tif" "cache/EVT_patch.tif" --attribute evt_value --init 0 --type Byte --nodata 0
```
---
### CreateTransportMask
> Creates a binary transportation mask aligned to the profile DEM. Major highways and railroads are buffered according to feature class.


**Inputs:**
* `cache/uswest_transport.gpkg`
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/_tmp/USWest_transport_mask.tif`

**Command:**
```bash
gdal-helper buffered_vector_mask "cache/uswest_transport.gpkg" "build/USWest/USWest_DEM.tif" "build/USWest/_tmp/USWest_transport_mask.tif" --layer transportation --buffer-rule highway motorway 70 --buffer-rule highway motorway_link 50 --buffer-rule highway trunk 50 --buffer-rule highway trunk_link 40 --buffer-rule railway rail 30
```
---
### CreateVignetteAlpha
> Create the alpha raster which is used to stack the final output and vignette edges.
The alpha fades toward the raster edges using the configured
vignette parameters.
A border value of 0 produces a fully opaque alpha raster.
The input DEM is only used to match spatial settings.
We create first and stack as a second step because the alpha mask won't change
based on other rendering steps.


**Inputs:**
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/_tmp/USWest_alpha_vignette.tif`

**Command:**
```bash
gdal-helper create_output_alpha build/USWest/USWest_DEM.tif build/USWest/_tmp/USWest_alpha_vignette.tif --border 0 --noise 0 --warp 0
```
---
### AlignForestMask
> Snap-to-grid (match DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**
* `cache/forest_warp.tif`
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/USWest_forest.tif`

**Command:**
```bash
gdal-helper align_raster cache/forest_warp.tif build/USWest/USWest_DEM.tif build/USWest/USWest_forest.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER
```
---
### AlignPrecipMask
> Snap-to-grid (match DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**
* `input/sources/US_raw_precip.tif`
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/USWest_precip.tif`

**Command:**
```bash
gdal-helper align_raster input/sources/US_raw_precip.tif build/USWest/USWest_DEM.tif build/USWest/USWest_precip.tif
```
---
### ReclassifyLith
> Reclassify ECO lith to key classes.

**Inputs:**
* `cache/world_eco_lith_sw.tif`
* `config/world_eco_lith_reclassify.yml`

**Output:** `cache/world_eco_siliciclastic_sw.tif`

**Command:**
```bash
gdal-helper reclassify "cache/world_eco_lith_sw.tif" "cache/world_eco_siliciclastic_sw.tif" --config "config/world_eco_lith_reclassify.yml"
```
---
### PatchEVTClasses
> Apply manually curated overrides to the themed USWest EVT raster.

**Inputs:**
* `cache/EVT_themed.tif`
* `cache/EVT_patch.tif`

**Output:** `cache/EVT_patched.tif`

**Command:**
```bash
gdal-helper overlay_layers "cache/EVT_themed.tif" "cache/EVT_patch.tif" "cache/EVT_patched.tif"
```
---
### CleanDEM
> Reconstructs transportation-affected DEM pixels using surrounding terrain values. The cleaned DEM is used for slope, hillshade, and other terrain-derivative calculations, while DEM_FILE remains the canonical alignment grid.


**Inputs:**
* `build/USWest/USWest_DEM.tif`
* `build/USWest/_tmp/USWest_transport_mask.tif`

**Output:** `build/USWest/_tmp/USWest_DEM_clean.tif`

**Command:**
```bash
gdal-helper inpaint_raster "build/USWest/USWest_DEM.tif" "build/USWest/_tmp/USWest_transport_mask.tif" "build/USWest/_tmp/USWest_DEM_clean.tif" --method idw --radius 5
```
---
### HazeLith
> Smooth lith layer.  


**Inputs:**
* `cache/world_eco_siliciclastic_sw.tif`

**Output:** `cache/haze_lith.tif`

**Command:**
```bash
gdal-helper haze --sigma 8.0 cache/world_eco_siliciclastic_sw.tif cache/haze_lith.tif
```
---
### AlignEVTClasses
> Snap-to-grid (match to local DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**
* `cache/EVT_patched.tif`
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/_tmp/USWest_EVT_align.tif`

**Command:**
```bash
gdal-helper align_raster cache/EVT_patched.tif build/USWest/USWest_DEM.tif build/USWest/_tmp/USWest_EVT_align.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER -r near
```
---
### SlopeMask
> Creates a slope in degrees in byte format aligned to DEM layer


**Inputs:**
* `build/USWest/_tmp/USWest_DEM_clean.tif`

**Output:** `build/USWest/USWest_slope.tif`

**Command:**
```bash
gdaldem slope -alg Horn "build/USWest/_tmp/USWest_DEM_clean.tif" "build/USWest/_tmp/slope.tif" && \
gdal_translate "build/USWest/_tmp/slope.tif" "build/USWest/USWest_slope.tif" -ot Byte -scale 0 90 0 90 \
 -co COMPRESS=DEFLATE -co TILED=YES
```
---
### MountainHillshade
> **Macro-Relief Generation.**
Generates a hillshade optimized to show the form and structure of mountains.


**Inputs:**
* `build/USWest/_tmp/USWest_DEM_clean.tif`

**Output:** `build/USWest/USWest_mountain_hillshade.tif`

**Command:**
```bash
gdaldem hillshade build/USWest/_tmp/USWest_DEM_clean.tif build/USWest/USWest_mountain_hillshade.tif -co COMPRESS=DEFLATE -co TILED=YES -compute_edges -z 3 -igor
```
---
### FlatsHillshade
> **Micro-Relief Generation.**
Generates a high-gain hillshade using extreme Z-factors and multidirectional lighting,
optimized to reveal subtle textures (creeks, erosion) in otherwise flat terrain.


**Inputs:**
* `build/USWest/_tmp/USWest_DEM_clean.tif`

**Output:** `build/USWest/USWest_flats_hillshade.tif`

**Command:**
```bash
gdaldem hillshade build/USWest/_tmp/USWest_DEM_clean.tif build/USWest/USWest_flats_hillshade.tif -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -compute_edges -z 6 -igor
```
---
### BroadHillshade
> 
Generates a broad hillshade 


**Inputs:**
* `build/USWest/_tmp/USWest_DEM_clean.tif`

**Output:** `build/USWest/USWest_hillshade_broad.tif`

**Command:**
```bash
gdal-helper broad_hillshade build/USWest/_tmp/USWest_DEM_clean.tif build/USWest/USWest_hillshade_broad.tif
```
---
### VignetteLith
> Applies Edge Vignetting.
Fades the transparency at the edges  to allow it to blend
seamlessly into other map layers or backgrounds. 


**Inputs:**
* `cache/haze_lith.tif`

**Output:** `cache/lith_vignette.tif`

**Command:**
```bash
gdal-helper vignette cache/haze_lith.tif cache/lith_vignette.tif --border 5 --noise 20 --warp 50
```
---
### SmoothEVTClasses
> Smooth EVT classes.

**Inputs:**
* `build/USWest/_tmp/USWest_EVT_align.tif`
* `config/landfire_evt_reclassify.yml`

**Output:** `build/USWest/USWest_EVT_themed.tif`

**Command:**
```bash
gdal-helper smooth_categories "build/USWest/_tmp/USWest_EVT_align.tif" "build/USWest/USWest_EVT_themed.tif" --config "config/landfire_evt_reclassify.yml"
```
---
### FlatsMask
> Converts slope degrees into a 0-255 mask using a scaled cutoff.
Used to mask flat areas .


**Inputs:**
* `build/USWest/USWest_slope.tif`

**Output:** `build/USWest/_tmp/USWest_flats_mask.tif`

**Command:**
```bash
gdal_translate -ot Byte -exponent 1 -scale 2 7 build/USWest/USWest_slope.tif build/USWest/_tmp/USWest_flats_mask.tif
```
---
### AlignLith
> Resamples layer to match the grid of this profiles DEM so it can be used for blending layers


**Inputs:**
* `cache/lith_vignette.tif`
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/USWest_lith.tif`

**Command:**
```bash
gdal-helper align_raster cache/lith_vignette.tif build/USWest/USWest_DEM.tif build/USWest/USWest_lith.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER
```
---
### DynamicHillshade
> Combines 'Mountain'  and 'Flats' hillshades using the Flats Mask.
This ensures details are visible in the flats without over-sharpening the mountains.


**Inputs:**
* `build/USWest/USWest_mountain_hillshade.tif`
* `build/USWest/USWest_flats_hillshade.tif`
* `build/USWest/_tmp/USWest_flats_mask.tif`

**Output:** `build/USWest/USWest_hillshade.tif`

**Command:**
```bash
gdal-helper masked_blend build/USWest/USWest_mountain_hillshade.tif build/USWest/USWest_flats_hillshade.tif build/USWest/_tmp/USWest_flats_mask.tif build/USWest/USWest_hillshade.tif
```
---
### ValidateDrivers
> **Quality Assurance.**
Verifies that the drivers valid and meets minimum size requirements
for final raster steps.


**Inputs:**
* `build/USWest/USWest_DEM.tif`

**Output:** `build/USWest/USWest_DRIVER.valid`

**Command:**
```bash
gdal-helper validate_raster build/USWest/USWest_DEM.tif --min-bytes 50000 --min-pixels 100000 && touch build/USWest/USWest_DRIVER.valid
```
---
### LandWeaver
> **Render: Run LandWeaver**
Builds a natural-looking terrain color raster by computing a
color from elevation and environmental rasters


**Inputs:**
* `config/render.yml`
* `config/EVT_theme.qml`
* `config/humid_base_color_ramp.txt`
* `config/arid_base_color_ramp.txt`
* `config/humid_vegetation_color_ramp.txt`
* `config/arid_vegetation_color_ramp.txt`

**Output:** `build/USWest/USWest_biome.tif`

**Command:**
```bash
land-weaver-cli --render config/render.yml --region USWest --output-suffix "_biome" --progress --output build/USWest/USWest_biome.tif
```
---
### StackVignette
> Adds Edge Vignetting alpha band. This
Fades the transparency at the edges of the map to allow it to blend
seamlessly into other map layers or backgrounds.


**Inputs:**
* `build/USWest/USWest_biome.tif`
* `build/USWest/_tmp/USWest_alpha_vignette.tif`

**Output:** `build/USWest/out/USWest_relief.tif`

**Command:**
```bash
gdal raster stack build/USWest/USWest_biome.tif build/USWest/_tmp/USWest_alpha_vignette.tif build/USWest/out/USWest_relief.tif --co COMPRESS=DEFLATE --co TILED=YES --overwrite
```
---
### CreateMBTiles
> Converts to Web Format.
Translates the final GeoTIFF into an optimized MBTiles database
with internal pyramids and WebP compression for distribution.


**Inputs:**
* `build/USWest/out/USWest_relief.tif`

**Output:** `build/USWest/out/USWest_relief.mbtiles`

**Command:**
```bash
gdal-helper create_mbtiles build/USWest/out/USWest_relief.tif build/USWest/out/USWest_relief.mbtiles --co TILE_FORMAT=WEBP --co QUALITY=100 --r CUBIC --minzoom 4 --maxzoom 9
```
---
### PublishTif
> Publishes the source GeoTIFF to the tile server or final directory.


**Inputs:**
* `build/USWest/out/USWest_relief.tif`

**Output:** `build/USWest/.USWest_tif_publish.marker`

**Command:**
```bash
gdal-helper publish build/USWest/out/USWest_relief.tif '/Volumes/Mike EXT/Tile_Data/Mapnik/img' --marker-file build/USWest/.USWest_tif_publish.marker
```
---
### CreatePMTiles
> Archive Conversion.
Converts the MBTiles database into a cloud-native PMTiles archive.


**Inputs:**
* `build/USWest/out/USWest_relief.mbtiles`

**Output:** `build/USWest/out/USWest_relief.pmtiles`

**Command:**
```bash
gdal-helper create_pmtiles build/USWest/out/USWest_relief.mbtiles build/USWest/out/USWest_relief.pmtiles
```
---
### PublishPMTiles
> Publishes the final PMTiles archive to the tile server or final directory.


**Inputs:**
* `build/USWest/out/USWest_relief.pmtiles`

**Output:** `build/USWest/USWest_pmtiles_publish.marker`

**Command:**
```bash
gdal-helper publish build/USWest/out/USWest_relief.pmtiles '/Volumes/Mike EXT/Tile_Data/Mapnik/img' --marker-file build/USWest/USWest_pmtiles_publish.marker
```