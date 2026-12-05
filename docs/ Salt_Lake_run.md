# LiteBuild Project Pipeline Documentation

**Profile:** `Salt_Lake`  
**Date:**     2026-11-18 18:02  
**Target Output:** `build/Salt_Lake/Salt_Lake_pmtiles_publish.marker`

---

## Description
Generates a naturalistic shaded relief georaster from raw Digital Elevation Model (DEM) GeoTIFFs  and factors such as precipition, tree canopy, LandFire EVT.

---

## Workflow  
```mermaid
graph TD;
    Setup-Dirs[Setup-Dirs]:::root;
    Dem-Canonical[Dem-Canonical]:::process;
    Hydro-OsmAlign[Hydro-OsmAlign]:::process;
    Hydro-WaterOsmExtract[Hydro-WaterOsmExtract]:::process;
    Hydro-ShoreSlopeCsv[Hydro-ShoreSlopeCsv]:::process;
    Hydro-DepthRaster[Hydro-DepthRaster]:::process;
    Hydro-Render[Hydro-Render]:::process;
    Hydro-RiversExtract[Hydro-RiversExtract]:::process;
    Hydro-RiversWeight[Hydro-RiversWeight]:::process;
    Hydro-RiversClip[Hydro-RiversClip]:::process;
    Hydro-RiversRasterize[Hydro-RiversRasterize]:::process;
    Dem-TransportExtract[Dem-TransportExtract]:::root;
    Dem-TransportMask[Dem-TransportMask]:::process;
    Dem-Clean[Dem-Clean]:::process;
    Dem-SnowElevation[Dem-SnowElevation]:::process;
    Dem-Slope[Dem-Slope]:::process;
    Dem-FlatsMask[Dem-FlatsMask]:::process;
    Export-VignetteAlpha[Export-VignetteAlpha]:::process;
    Env-LithWarp[Env-LithWarp]:::root;
    Env-LithLookup[Env-LithLookup]:::process;
    Env-LithReclassify[Env-LithReclassify]:::process;
    Env-LithHaze[Env-LithHaze]:::process;
    Env-LithVignette[Env-LithVignette]:::process;
    Env-LithAlign[Env-LithAlign]:::process;
    Veg-CanopyWarp[Veg-CanopyWarp]:::root;
    Veg-CanopyAlign[Veg-CanopyAlign]:::process;
    Env-PrecipAlign[Env-PrecipAlign]:::process;
    Evt-Warp[Evt-Warp]:::root;
    Evt-Reclassify[Evt-Reclassify]:::process;
    Evt-PatchRaster[Evt-PatchRaster]:::process;
    Evt-PatchApply[Evt-PatchApply]:::process;
    Evt-Align[Evt-Align]:::process;
    Evt-BurnRivers[Evt-BurnRivers]:::process;
    Evt-Smooth[Evt-Smooth]:::process;
    Evt-WaterReplace[Evt-WaterReplace]:::process;
    Relief-HillshadeMountain[Relief-HillshadeMountain]:::process;
    Relief-HillshadeFlats[Relief-HillshadeFlats]:::process;
    Relief-HillshadeDynamic[Relief-HillshadeDynamic]:::process;
    Rayshade-ReduceDEM[Rayshade-ReduceDEM]:::process;
    Rayshade-Cast[Rayshade-Cast]:::process;
    Rayshade-Ambient[Rayshade-Ambient]:::process;
    Rayshade-BlendShadows[Rayshade-BlendShadows]:::process;
    Rayshade-Align[Rayshade-Align]:::process;
    Render-ValidateDrivers[Render-ValidateDrivers]:::process;
    Render-LandWeaver[Render-LandWeaver]:::process;
    Export-StackRelief[Export-StackRelief]:::process;
    Export-MBtiles[Export-MBtiles]:::process;
    Export-PMTiles[Export-PMTiles]:::process;
    Export-PublishTif[Export-PublishTif]:::process;
    Export-PublishPMTiles[Export-PublishPMTiles]:::process;
    Setup-Dirs --> Dem-Canonical;
    Dem-Canonical --> Hydro-OsmAlign;
    Dem-Canonical --> Hydro-DepthRaster;
    Dem-Canonical --> Hydro-RiversClip;
    Dem-Canonical --> Hydro-RiversRasterize;
    Dem-Canonical --> Dem-TransportMask;
    Dem-Canonical --> Dem-Clean;
    Dem-Canonical --> Dem-SnowElevation;
    Dem-Canonical --> Export-VignetteAlpha;
    Dem-Canonical --> Env-LithAlign;
    Dem-Canonical --> Veg-CanopyAlign;
    Dem-Canonical --> Env-PrecipAlign;
    Dem-Canonical --> Evt-Align;
    Dem-Canonical --> Render-ValidateDrivers;
    Dem-Canonical --> Render-LandWeaver;
    Hydro-OsmAlign --> Hydro-WaterOsmExtract;
    Hydro-WaterOsmExtract --> Hydro-ShoreSlopeCsv;
    Hydro-WaterOsmExtract --> Hydro-DepthRaster;
    Hydro-ShoreSlopeCsv --> Hydro-DepthRaster;
    Hydro-DepthRaster --> Hydro-Render;
    Hydro-DepthRaster --> Render-LandWeaver;
    Hydro-RiversExtract --> Hydro-RiversWeight;
    Hydro-RiversWeight --> Hydro-RiversClip;
    Hydro-RiversClip --> Hydro-RiversRasterize;
    Hydro-RiversRasterize --> Evt-BurnRivers;
    Dem-TransportExtract --> Dem-TransportMask;
    Dem-TransportMask --> Dem-Clean;
    Dem-Clean --> Dem-Slope;
    Dem-Clean --> Relief-HillshadeMountain;
    Dem-Clean --> Relief-HillshadeFlats;
    Dem-Clean --> Rayshade-ReduceDEM;
    Dem-Clean --> Rayshade-Align;
    Dem-SnowElevation --> Render-LandWeaver;
    Dem-Slope --> Hydro-ShoreSlopeCsv;
    Dem-Slope --> Dem-FlatsMask;
    Dem-Slope --> Render-LandWeaver;
    Dem-FlatsMask --> Relief-HillshadeDynamic;
    Export-VignetteAlpha --> Export-StackRelief;
    Env-LithWarp --> Env-LithLookup;
    Env-LithLookup --> Env-LithReclassify;
    Env-LithReclassify --> Env-LithHaze;
    Env-LithHaze --> Env-LithVignette;
    Env-LithVignette --> Env-LithAlign;
    Env-LithAlign --> Render-ValidateDrivers;
    Env-LithAlign --> Render-LandWeaver;
    Veg-CanopyWarp --> Veg-CanopyAlign;
    Veg-CanopyAlign --> Render-ValidateDrivers;
    Veg-CanopyAlign --> Render-LandWeaver;
    Env-PrecipAlign --> Render-ValidateDrivers;
    Env-PrecipAlign --> Render-LandWeaver;
    Evt-Warp --> Hydro-RiversExtract;
    Evt-Warp --> Evt-Reclassify;
    Evt-Warp --> Evt-PatchRaster;
    Evt-Reclassify --> Evt-PatchApply;
    Evt-PatchRaster --> Evt-PatchApply;
    Evt-PatchApply --> Evt-Align;
    Evt-Align --> Evt-BurnRivers;
    Evt-BurnRivers --> Evt-Smooth;
    Evt-Smooth --> Evt-WaterReplace;
    Evt-WaterReplace --> Render-LandWeaver;
    Relief-HillshadeMountain --> Relief-HillshadeDynamic;
    Relief-HillshadeFlats --> Relief-HillshadeDynamic;
    Relief-HillshadeDynamic --> Render-ValidateDrivers;
    Relief-HillshadeDynamic --> Render-LandWeaver;
    Rayshade-ReduceDEM --> Rayshade-Cast;
    Rayshade-ReduceDEM --> Rayshade-Ambient;
    Rayshade-Cast --> Rayshade-BlendShadows;
    Rayshade-Ambient --> Rayshade-BlendShadows;
    Rayshade-BlendShadows --> Rayshade-Align;
    Rayshade-Align --> Render-ValidateDrivers;
    Rayshade-Align --> Render-LandWeaver;
    Render-LandWeaver --> Export-StackRelief;
    Export-StackRelief --> Export-MBtiles;
    Export-StackRelief --> Export-PublishTif;
    Export-MBtiles --> Export-PMTiles;
    Export-PMTiles --> Export-PublishPMTiles;
    classDef root fill:#d4edda,stroke:#155724,color:#155724;
    classDef process fill:#e2e3e5,stroke:#383d41,color:#383d41;
```

## Workflow
### Setup-Dirs
> Ensures that the shared DEM directory and the transient Build directory exist.


**Output:** `build/Salt_Lake/.dirs_setup`

**Command:**
```bash
mkdir -p build/Salt_Lake build/Salt_Lake/_tmp cache build/Salt_Lake/out && touch build/Salt_Lake/.dirs_setup
```
---
### Dem-TransportExtract
> Extracts major OSM highway and rail features used to make the transportation mask.


**Inputs:**
* `input/sources/uswest.osm.pbf`

**Output:** `cache/uswest_transport.gpkg`

**Command:**
```bash
"scripts/extract_transportation.sh" "input/sources/uswest.osm.pbf" "cache/uswest_transport.gpkg"
```
---
### Env-LithWarp
> Warp Lith

**Inputs:**
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif`

**Output:** `cache/world_eco_sw.tif`

**Command:**
```bash
gdalwarp -r near "input/sources/World_Ecological_2015/World_Ecological_2015.tif" "cache/world_eco_sw.tif" -t_srs epsg:3857 -te -12722890 3996989 -11886491 4834925 -srcnodata 0 -dstnodata 0 -overwrite -multi --config GDAL_CACHEMAX 30%
```
---
### Veg-CanopyWarp
> Warp (clip + reproject) Landfire EVH to US West extent in byte format.

**Inputs:**
* `input/sources/LF2024_CC_CONUS.tif`

**Output:** `cache/forest_warp.tif`

**Command:**
```bash
gdalwarp "input/sources/LF2024_CC_CONUS.tif" "cache/forest_warp.tif" -co COMPRESS=DEFLATE -co PREDICTOR=2 -t_srs epsg:3857 -te -14137600 2879275 -11472571 6439082 \
 -dstnodata 255 -ot Byte -r near -overwrite -multi --config GDAL_CACHEMAX 30%
```
---
### Evt-Warp
> Warp (clip + reproject) Landfire EVT to US West extent.

**Inputs:**
* `input/sources/LF2024_EVT_CONUS.tif`

**Output:** `cache/EVT_warp.tif`

**Command:**
```bash
gdalwarp -r near "input/sources/LF2024_EVT_CONUS.tif" "cache/EVT_warp.tif" -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -t_srs epsg:3857 -te -14137600 2879275 -11472571 6439082 \
 -srcnodata -9999 -dstnodata -9999 -overwrite -multi --config GDAL_CACHEMAX 30%
```
---
### Dem-Canonical
> Creates the main elevation DEM for this workflow from the specified input DEMS. This raster provides elevation data and defines the canonical profile CRS, extent, resolution, and pixel grid used as the alignment template for downstream raster layers.


**Inputs:**
* `input/USGS_13_n41w112_20241031.tif`

**Output:** `build/Salt_Lake/Salt_Lake_DEM.tif`

**Command:**
```bash
geo-raster create_dem input/USGS_13_n41w112_20241031.tif build/Salt_Lake/Salt_Lake_DEM.tif -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -r cubicspline -t_srs epsg:3857 -to ONLY_BEST=YES -to ALLOW_BALLPARK=NO -te -12462773 4912540 -12401488 5006978 -overwrite
```
---
### Env-LithLookup
> Extract Lith from World ECO

**Inputs:**
* `cache/world_eco_sw.tif`
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif.vat.dbf`

**Output:** `cache/world_eco_lith_sw.tif`

**Command:**
```bash
geo-raster lookup_raster --key-field Value --value-field Lit_Val --table input/sources/World_Ecological_2015/World_Ecological_2015.tif.vat.dbf cache/world_eco_sw.tif cache/world_eco_lith_sw.tif
```
---
### Hydro-RiversExtract
> Extracts HydroSHEDS river centerlines of Strahler order 3 or higher over the regional EVT extent.


**Inputs:**
* `input/sources/hydroshed/hydrosheds_v2_na_rivers.gpkg`
* `cache/EVT_warp.tif`

**Output:** `cache/US_rivers.gpkg`

**Command:**
```bash
extract-gpkg 'input/sources/hydroshed/hydrosheds_v2_na_rivers.gpkg' 'cache/US_rivers.gpkg' 'cache/EVT_warp.tif' --layer north_america_RIV_STREAMS_1s_v2r0:rivers --where 'ORD_STRAH >= 3'
```
---
### Evt-Reclassify
> Reclassify USWest Landfire EVT to key classes.

**Inputs:**
* `cache/EVT_warp.tif`
* `config/landfire_evt_reclassify.yml`

**Output:** `cache/EVT_themed.tif`

**Command:**
```bash
geo-raster reclassify "cache/EVT_warp.tif" "cache/EVT_themed.tif" --config "config/landfire_evt_reclassify.yml"
```
---
### Evt-PatchRaster
> Create and align an EVT manual patch raster to EVTClasses

**Inputs:**
* `input/sources/EVT_manual_patch.gpkg`
* `cache/EVT_warp.tif`

**Output:** `cache/EVT_patch.tif`

**Command:**
```bash
geo-raster aligned_rasterize "input/sources/EVT_manual_patch.gpkg" "cache/EVT_warp.tif" "cache/EVT_patch.tif" --attribute evt_value --init 0 --nodata 0 --type Byte
```
---
### Hydro-OsmAlign
> Cuts the OSM data PBF to the profile DEM extent.


**Inputs:**
* `input/sources/uswest.osm.pbf`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake.osm.pbf`

**Command:**
```bash
align-osm "input/sources/uswest.osm.pbf" "build/Salt_Lake/Salt_Lake_DEM.tif" "build/Salt_Lake/Salt_Lake.osm.pbf" --overwrite
```
---
### Dem-TransportMask
> Creates a binary transportation mask aligned to the profile DEM. Major highways and railroads are buffered according to feature class.


**Inputs:**
* `cache/uswest_transport.gpkg`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/_tmp/Salt_Lake_transport_mask.tif`

**Command:**
```bash
geo-raster buffered_vector_mask "cache/uswest_transport.gpkg" "build/Salt_Lake/Salt_Lake_DEM.tif" "build/Salt_Lake/_tmp/Salt_Lake_transport_mask.tif" --layer transportation --buffer-rule highway motorway 70 --buffer-rule highway motorway_link 50 --buffer-rule highway trunk 50 --buffer-rule highway trunk_link 40 --buffer-rule railway rail 30
```
---
### Dem-SnowElevation
> Create a terrain-adjusted elevation raster that raises the effective elevation of gullies and valleys. This raster is used downstream to let effects such as snow extend into gullies instead of following a simple elevation contour.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_snow_elevation.tif`

**Command:**
```bash
geo-raster gully_elevation "build/Salt_Lake/Salt_Lake_DEM.tif" "build/Salt_Lake/Salt_Lake_snow_elevation.tif" --broad-weight 0.5 --depth-max-m 80 --depth-min-m 5 --gully-bonus-max-m 350 --max-pixel-size-m 30 --method additive --overwrite
```
---
### Export-VignetteAlpha
> Create the alpha raster which is used to stack the final output and vignette edges.
The alpha fades toward the raster edges using the configured
vignette parameters.
A border value of 0 produces a fully opaque alpha raster.
The input DEM is only used to match spatial settings.
We create first and stack as a second step because the alpha mask wont change
based on other rendering steps.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/_tmp/Salt_Lake_alpha_vignette.tif`

**Command:**
```bash
geo-raster create_output_alpha build/Salt_Lake/Salt_Lake_DEM.tif build/Salt_Lake/_tmp/Salt_Lake_alpha_vignette.tif --border 2 --noise 20 --warp 50
```
---
### Veg-CanopyAlign
> Snap-to-grid (match DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**
* `cache/forest_warp.tif`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_forest.tif`

**Command:**
```bash
geo-raster align_raster cache/forest_warp.tif build/Salt_Lake/Salt_Lake_DEM.tif build/Salt_Lake/Salt_Lake_forest.tif
```
---
### Env-PrecipAlign
> Snap-to-grid (match DEM grid: CRS, resolution, alignment) so it can be used for blending


**Inputs:**
* `input/sources/US_raw_precip.tif`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_precip.tif`

**Command:**
```bash
geo-raster align_raster input/sources/US_raw_precip.tif build/Salt_Lake/Salt_Lake_DEM.tif build/Salt_Lake/Salt_Lake_precip.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=3 --co BIGTIFF=IF_SAFER
```
---
### Env-LithReclassify
> Reclassify ECO lith to key classes.

**Inputs:**
* `cache/world_eco_lith_sw.tif`
* `config/world_eco_lith_reclassify.yml`

**Output:** `cache/world_eco_siliciclastic_sw.tif`

**Command:**
```bash
geo-raster reclassify "cache/world_eco_lith_sw.tif" "cache/world_eco_siliciclastic_sw.tif" --config "config/world_eco_lith_reclassify.yml"
```
---
### Hydro-RiversWeight
> Assigns river weights from upstream catchment area and Strahler order for width-based rasterization.


**Inputs:**
* `cache/US_rivers.gpkg`

**Output:** `cache/US_rivers_weighted.gpkg`

**Command:**
```bash
gpkg-calc 'cache/US_rivers.gpkg' 'cache/US_rivers_weighted.gpkg' --layer rivers --column weight --calc catchment_strahler
```
---
### Evt-PatchApply
> Apply manually curated overrides to the EVT raster.

**Inputs:**
* `cache/EVT_themed.tif`
* `cache/EVT_patch.tif`

**Output:** `cache/EVT_patched.tif`

**Command:**
```bash
geo-raster overlay_layers "cache/EVT_themed.tif" "cache/EVT_patch.tif" "cache/EVT_patched.tif"
```
---
### Hydro-WaterOsmExtract
> Extracts OSM water polygons to a GeoPackage, filtering out intermittent and small water. This is only run for high res regions. no-water is true for low res. NOTE: no-water is deprecated and should be replaced by -empty-layer 


**Inputs:**
* `build/Salt_Lake/Salt_Lake.osm.pbf`

**Output:** `build/Salt_Lake/Salt_Lake_water.gpkg`

**Command:**
```bash
osm-to-gpkg "build/Salt_Lake/Salt_Lake.osm.pbf" "build/Salt_Lake/Salt_Lake_water.gpkg" --exclude a/intermittent=yes --exclude 'a/seasonal!=no' --include a/natural=water --include a/waterway=riverbank --include a/landuse=reservoir --layer multipolygons --min-area-m2 20000 --name water --t-srs epsg:3857
```
---
### Dem-Clean
> In-paints transportation-affected DEM pixels using surrounding terrain values. 


**Inputs:**
* `build/Salt_Lake/Salt_Lake_DEM.tif`
* `build/Salt_Lake/_tmp/Salt_Lake_transport_mask.tif`

**Output:** `build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif`

**Command:**
```bash
geo-raster inpaint_raster "build/Salt_Lake/Salt_Lake_DEM.tif" "build/Salt_Lake/_tmp/Salt_Lake_transport_mask.tif" "build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif" --method idw --radius 5
```
---
### Env-LithHaze
> Smooth lith layer.

**Inputs:**
* `cache/world_eco_siliciclastic_sw.tif`

**Output:** `cache/haze_lith.tif`

**Command:**
```bash
geo-raster haze --sigma 8.0 cache/world_eco_siliciclastic_sw.tif cache/haze_lith.tif
```
---
### Hydro-RiversClip
> Clips weighted HydroSHEDS river centerlines to the profile DEM extent and applies the configured order filter.


**Inputs:**
* `cache/US_rivers_weighted.gpkg`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_rivers.gpkg`

**Command:**
```bash
extract-gpkg 'cache/US_rivers_weighted.gpkg' 'build/Salt_Lake/Salt_Lake_rivers.gpkg' 'build/Salt_Lake/Salt_Lake_DEM.tif' --where 'ORD_STRAH >= 3' --layer rivers
```
---
### Evt-Align
> Align EVT to local DEM grid


**Inputs:**
* `cache/EVT_patched.tif`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/_tmp/Salt_Lake_EVT_align.tif`

**Command:**
```bash
geo-raster align_raster cache/EVT_patched.tif build/Salt_Lake/Salt_Lake_DEM.tif build/Salt_Lake/_tmp/Salt_Lake_EVT_align.tif --co TILED=YES --co BLOCKXSIZE=256 --co BLOCKYSIZE=256 --co COMPRESS=DEFLATE --co PREDICTOR=2 --co BIGTIFF=IF_SAFER -r near
```
---
### Dem-Slope
> Creates a slope in degrees in byte format aligned to DEM layer


**Inputs:**
* `build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif`

**Output:** `build/Salt_Lake/Salt_Lake_slope.tif`

**Command:**
```bash
gdaldem slope -alg Horn "build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif" "build/Salt_Lake/_tmp/slope.tif" && \
gdal_translate "build/Salt_Lake/_tmp/slope.tif" "build/Salt_Lake/Salt_Lake_slope.tif" -ot Byte -scale 0 90 0 90 \
 -co COMPRESS=DEFLATE -co TILED=YES
```
---
### Relief-HillshadeMountain
> **Macro-Relief Generation.**
Generates a hillshade optimized to show the form and structure of mountains.


**Inputs:**
* `build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif`

**Output:** `build/Salt_Lake/Salt_Lake_mountain_hillshade.tif`

**Command:**
```bash
gdaldem hillshade build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif build/Salt_Lake/Salt_Lake_mountain_hillshade.tif -co COMPRESS=DEFLATE -co TILED=YES -compute_edges -igor -z 0.9
```
---
### Relief-HillshadeFlats
> **Micro-Relief Generation.**
Generates a high-gain hillshade using extreme Z-factors and multidirectional lighting,
optimized to reveal subtle textures (creeks, erosion) in otherwise flat terrain.


**Inputs:**
* `build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif`

**Output:** `build/Salt_Lake/Salt_Lake_flats_hillshade.tif`

**Command:**
```bash
gdaldem hillshade build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif build/Salt_Lake/Salt_Lake_flats_hillshade.tif -co TILED=YES -co BLOCKXSIZE=256 -co BLOCKYSIZE=256 -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER -compute_edges -igor -z 6
```
---
### Rayshade-ReduceDEM
> Creates a reduced-resolution DEM for Rayshader from CleanDEM for faster ray tracing.


**Inputs:**
* `build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif`

**Output:** `build/Salt_Lake/Salt_Lake_small_DEM.tif`

**Command:**
```bash
geo-raster reduce_dem build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif build/Salt_Lake/Salt_Lake_small_DEM.tif --overwrite --reduce 50
```
---
### Env-LithVignette
> Applies Edge Vignetting to Lith.
Fades the transparency at the edges to allow it to blend
seamlessly into other map layers or backgrounds. 


**Inputs:**
* `cache/haze_lith.tif`

**Output:** `cache/lith_vignette.tif`

**Command:**
```bash
geo-raster vignette cache/haze_lith.tif cache/lith_vignette.tif --border 5 --noise 20 --warp 50
```
---
### Hydro-RiversRasterize
> Buffers river centerlines using weight-derived widths and rasterizes them to the DEM grid, excluding designated seasonal basins.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_rivers.gpkg`
* `build/Salt_Lake/Salt_Lake_DEM.tif`
* `input/sources/seasonal_mask/seasonal_mask.gpkg`

**Output:** `build/Salt_Lake/Salt_Lake_river_mask.tif`

**Command:**
```bash
river-rasterize 'build/Salt_Lake/Salt_Lake_rivers.gpkg' 'build/Salt_Lake/Salt_Lake_DEM.tif' 'build/Salt_Lake/Salt_Lake_river_mask.tif' --all_touched --burn_value 4 --max_width_m 120 --min_width_m 3 --exclude_mask 'input/sources/seasonal_mask/seasonal_mask.gpkg'
```
---
### Hydro-ShoreSlopeCsv
> Samples landward slopes outside lake shorelines and writes feature-ID keyed slope estimates to a CSV.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_water.gpkg`
* `build/Salt_Lake/Salt_Lake_slope.tif`

**Output:** `build/Salt_Lake/Salt_Lake_lake_slopes.csv`

**Command:**
```bash
lakeshore-slope "build/Salt_Lake/Salt_Lake_water.gpkg" "build/Salt_Lake/Salt_Lake_slope.tif" "build/Salt_Lake/Salt_Lake_lake_slopes.csv"
```
---
### Dem-FlatsMask
> Converts slope degrees into a 0-255 mask using a scaled cutoff.
Used to mask flat areas .


**Inputs:**
* `build/Salt_Lake/Salt_Lake_slope.tif`

**Output:** `build/Salt_Lake/_tmp/Salt_Lake_flats_mask.tif`

**Command:**
```bash
gdal_translate -ot Byte -exponent 1 -scale 2 7 build/Salt_Lake/Salt_Lake_slope.tif build/Salt_Lake/_tmp/Salt_Lake_flats_mask.tif
```
---
### Rayshade-Cast
> Generates Rayshader cast shadows.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_small_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_cast_small.tif`

**Command:**
```bash
geo-raster rayshader_cast build/Salt_Lake/Salt_Lake_small_DEM.tif build/Salt_Lake/Salt_Lake_cast_small.tif --angle-width 4 --overwrite --sun-altitude 20 --sun-angle 315 --z-factor 1.3
```
---
### Rayshade-Ambient
> Generates Rayshader ambient illumination.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_small_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_ambient_small.tif`

**Command:**
```bash
geo-raster rayshader_ambient build/Salt_Lake/Salt_Lake_small_DEM.tif build/Salt_Lake/Salt_Lake_ambient_small.tif --maxsearch-m 2000 --overwrite --sunbreaks 16 --z-factor 1.3
```
---
### Env-LithAlign
> Resamples layer to match the grid of this profiles DEM so it can be used for blending layers


**Inputs:**
* `cache/lith_vignette.tif`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_lith.tif`

**Command:**
```bash
geo-raster align_raster cache/lith_vignette.tif build/Salt_Lake/Salt_Lake_DEM.tif build/Salt_Lake/Salt_Lake_lith.tif
```
---
### Evt-BurnRivers
> Overlays rasterized HydroSHEDS river centerlines onto the categorical EVT raster as water pixels.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_river_mask.tif`
* `build/Salt_Lake/_tmp/Salt_Lake_EVT_align.tif`
* `config/landfire_evt_reclassify.yml`

**Output:** `build/Salt_Lake/Salt_Lake_EVT_with_rivers.tif`

**Command:**
```bash
geo-raster overlay_layers "build/Salt_Lake/Salt_Lake_river_mask.tif" "build/Salt_Lake/_tmp/Salt_Lake_EVT_align.tif" build/Salt_Lake/Salt_Lake_EVT_with_rivers.tif --category water --category-config "config/landfire_evt_reclassify.yml"
```
---
### Hydro-DepthRaster
> Creates a DEM-aligned synthetic depth raster: shoreline-slope and size-based lake basins, with constant depths for river polygons.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_water.gpkg`
* `build/Salt_Lake/Salt_Lake_lake_slopes.csv`
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_synthetic_depth.tif`

**Command:**
```bash
lake-synthetic-depth "build/Salt_Lake/Salt_Lake_water.gpkg" "build/Salt_Lake/Salt_Lake_lake_slopes.csv" "build/Salt_Lake/Salt_Lake_DEM.tif" "build/Salt_Lake/Salt_Lake_synthetic_depth.tif" --basin-profile roundness --basin-roundness 2 --depth-cap 50 --grid-m 8 --plateau-ratio 0.75 --overwrite
```
---
### Relief-HillshadeDynamic
> Combines 'Mountain'  and 'Flats' hillshades using the Flats Mask.
This ensures details are visible in the flats without over-sharpening the mountains.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_mountain_hillshade.tif`
* `build/Salt_Lake/Salt_Lake_flats_hillshade.tif`
* `build/Salt_Lake/_tmp/Salt_Lake_flats_mask.tif`

**Output:** `build/Salt_Lake/Salt_Lake_hillshade.tif`

**Command:**
```bash
geo-raster masked_blend build/Salt_Lake/Salt_Lake_mountain_hillshade.tif build/Salt_Lake/Salt_Lake_flats_hillshade.tif build/Salt_Lake/_tmp/Salt_Lake_flats_mask.tif build/Salt_Lake/Salt_Lake_hillshade.tif
```
---
### Rayshade-BlendShadows
> Combines Rayshader cast shadows with ambient illumination. Produces a standalone Rayshader illumination raster.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_cast_small.tif`
* `build/Salt_Lake/Salt_Lake_ambient_small.tif`

**Output:** `build/Salt_Lake/Salt_Lake_rayshade_small.tif`

**Command:**
```bash
geo-raster blend_cast_shadows "build/Salt_Lake/Salt_Lake_cast_small.tif" "build/Salt_Lake/Salt_Lake_ambient_small.tif" "build/Salt_Lake/Salt_Lake_rayshade_small.tif" --ambient-floor 0.0 --ambient-gamma 2.5 --blend-mode darken --overwrite --shadow-strength 1.0
```
---
### Evt-Smooth
> Smooth EVT classes.

**Inputs:**
* `build/Salt_Lake/Salt_Lake_EVT_with_rivers.tif`
* `config/landfire_evt_reclassify.yml`

**Output:** `build/Salt_Lake/Salt_Lake_EVT_smoothed.tif`

**Command:**
```bash
geo-raster smooth_categories "build/Salt_Lake/Salt_Lake_EVT_with_rivers.tif" "build/Salt_Lake/Salt_Lake_EVT_smoothed.tif" --config "config/landfire_evt_reclassify.yml"
```
---
### Hydro-Render
> Converts synthetic depths to an RGBA water raster using depth-based color and opacity, with optional river styling and shoreline feathering.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_synthetic_depth.tif`

**Output:** `build/Salt_Lake/Salt_Lake_water_rgba.tif`

**Command:**
```bash
render-lake-depth "build/Salt_Lake/Salt_Lake_synthetic_depth.tif" "build/Salt_Lake/Salt_Lake_water_rgba.tif" --alpha-0m 100 --alpha-deep 255 --deep-at 48 --edge-ramp-px 2 --gamma 2.0 --rgb-0m '#49595e' --rgb-deep '#2e3940' --river-alpha 190 --river-depth 5 --river-rgb '#38444d' --river-width-px 1.2
```
---
### Rayshade-Align
> Aligns the Rayshader blend raster to the DEM grid


**Inputs:**
* `build/Salt_Lake/Salt_Lake_rayshade_small.tif`
* `build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif`

**Output:** `build/Salt_Lake/Salt_Lake_rayshade.tif`

**Command:**
```bash
geo-raster align_raster "build/Salt_Lake/Salt_Lake_rayshade_small.tif" "build/Salt_Lake/_tmp/Salt_Lake_DEM_clean.tif" "build/Salt_Lake/Salt_Lake_rayshade.tif"
```
---
### Evt-WaterReplace
> Replaces EVT water category pixels with the configured category after smoothing. Low-resolution profiles retain EVT water; high-resolution profiles remove it for separate OSM water rendering.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_EVT_smoothed.tif`

**Output:** `build/Salt_Lake/Salt_Lake_EVT_water_adjusted.tif`

**Command:**
```bash
geo-raster category_fill "build/Salt_Lake/Salt_Lake_EVT_smoothed.tif" "build/Salt_Lake/Salt_Lake_EVT_water_adjusted.tif" --old-category water --new-category default --category-config "config/landfire_evt_reclassify.yml"
```
---
### Render-ValidateDrivers
> **Quality Assurance.**

Verifies that the raster drivers meet minimum size
requirements before final rendering.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_DEM.tif`

**Output:** `build/Salt_Lake/Salt_Lake_DRIVER.valid`

**Command:**
```bash
geo-raster validate_raster build/Salt_Lake/Salt_Lake_DEM.tif --min-bytes 50000 --min-pixels 100000 && touch build/Salt_Lake/Salt_Lake_DRIVER.valid
```
---
### Render-LandWeaver
> **Render: Run LandWeaver**
Builds a natural-looking terrain color raster from elevation
and environmental rasters.

Raster sources are declared in render.yml under manifest.sources,
which maps logical source names to LiteBuild producer steps.

REQUIRES must directly declare every producer referenced by
manifest.sources. The generated profile manifest supplies the
resolved output path for each producer.


**Inputs:**
* `config/render.yml`
* `config/EVT_theme.qml`
* `config/humid_base_color_ramp.txt`
* `config/arid_base_color_ramp.txt`
* `config/humid_vegetation_color_ramp.txt`
* `config/arid_vegetation_color_ramp.txt`
* `config/arid_red_base_color_ramp.txt`
* `config/snow_color_ramp.txt`
* `build/Salt_Lake/Salt_Lake_manifest.yml`
* `config/landfire_evt_reclassify.yml`
* `config/water_color_ramp.txt`

**Output:** `build/Salt_Lake/Salt_Lake_biome.tif`

**Command:**
```bash
land-weaver-cli --render config/render.yml --region Salt_Lake --manifest build/Salt_Lake/Salt_Lake_manifest.yml --output-suffix "_biome" --progress --output build/Salt_Lake/Salt_Lake_biome.tif
```
---
### Export-StackRelief
> Adds Edge Vignetting alpha band. This
Fades the transparency at the edges of the map to allow it to blend
seamlessly into other map layers or backgrounds.


**Inputs:**
* `build/Salt_Lake/Salt_Lake_biome.tif`
* `build/Salt_Lake/_tmp/Salt_Lake_alpha_vignette.tif`

**Output:** `build/Salt_Lake/out/Salt_Lake_relief.tif`

**Command:**
```bash
gdal raster stack build/Salt_Lake/Salt_Lake_biome.tif build/Salt_Lake/_tmp/Salt_Lake_alpha_vignette.tif build/Salt_Lake/out/Salt_Lake_relief.tif --co COMPRESS=DEFLATE --co TILED=YES --overwrite
```
---
### Export-MBtiles
> Converts to Web Format.
Translates the final GeoTIFF into an optimized MBTiles database
with internal pyramids and WebP compression for distribution.


**Inputs:**
* `build/Salt_Lake/out/Salt_Lake_relief.tif`

**Output:** `build/Salt_Lake/out/Salt_Lake_relief.mbtiles`

**Command:**
```bash
geo-raster create_mbtiles build/Salt_Lake/out/Salt_Lake_relief.tif build/Salt_Lake/out/Salt_Lake_relief.mbtiles --co TILE_FORMAT=WEBP --co QUALITY=100 --maxzoom 16 --minzoom 9 --r CUBIC
```
---
### Export-PublishTif
> Publishes the source GeoTIFF to the tile server or final directory.


**Inputs:**
* `build/Salt_Lake/out/Salt_Lake_relief.tif`

**Output:** `build/Salt_Lake/.Salt_Lake_tif_publish.marker`

**Command:**
```bash
geo-raster publish build/Salt_Lake/out/Salt_Lake_relief.tif '/Volumes/Mike EXT/Tile_Data/Mapnik/img' --marker-file build/Salt_Lake/.Salt_Lake_tif_publish.marker
```
---
### Export-PMTiles
> Archive Conversion.
Converts the MBTiles database into a cloud-native PMTiles archive.


**Inputs:**
* `build/Salt_Lake/out/Salt_Lake_relief.mbtiles`

**Output:** `build/Salt_Lake/out/Salt_Lake_relief.pmtiles`

**Command:**
```bash
geo-raster create_pmtiles build/Salt_Lake/out/Salt_Lake_relief.mbtiles build/Salt_Lake/out/Salt_Lake_relief.pmtiles
```
---
### Export-PublishPMTiles
> Publishes the final PMTiles archive to the tile server or final directory.


**Inputs:**
* `build/Salt_Lake/out/Salt_Lake_relief.pmtiles`

**Output:** `build/Salt_Lake/Salt_Lake_pmtiles_publish.marker`

**Command:**
```bash
geo-raster publish build/Salt_Lake/out/Salt_Lake_relief.pmtiles '/Volumes/Mike EXT/Tile_Data/Mapnik/img' --marker-file build/Salt_Lake/Salt_Lake_pmtiles_publish.marker
```
---
## Provenance

### Data Sources

#### evt_road_patch

Manual QGIS polygon layer to fill road cuts and transportation  corridors that appear as missing gaps in LANDFIRE EVT.

**Files:**
* `input/sources/EVT_manual_patch.gpkg` — 96.0 KB; modified 2026-11-16 22:38:09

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

#### seasonal_mask

Hand drawn seasonal area polygons. This is used to suppress seasonal/intermittent rivers

**Files:**
* `input/sources/seasonal_mask/seasonal_mask.gpkg` — 104.0 KB; modified 2026-10-06 11:04:49

#### usgs_13

USGS 3DEP 1/3 arc-second (~10m) elevation GeoTIFFs for focused AOIs. URL: https://apps.nationalmap.gov/downloader/ Selection - Elevation Products (3DEP) -> 1/3 arc-second DEM -> GeoTIFF

**Citation:** U.S. Geological Survey, 2024, 3D Elevation Program (3DEP) 1/3 arc-second  National Elevation Dataset. U.S. Geological Survey. https://apps.nationalmap.gov/

**Files:**
* `input/USGS_13_n41w112_20241031.tif` — 385.0 MB; modified 2026-01-08 09:31:06

#### world_ecological_regions

USGS World Ecological Land Units (ELUs) 2015 250m global raster. Used for regional lithology classifications (siliciclastic, carbonate, etc.). URL: https://www.sciencebase.gov/catalog/item/63c9d475d34e06fef14f3b22 Download Archive: WorldEcologicalLandUnits2015Data.zip

**Citation:** Sayre, R., 2014, World Ecological Land Units (ELUs) 2015: U.S. Geological Survey data release. DOI: 10.5066/P9WRNPTN.

**Files:**
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif` — 1.8 GB; modified 2016-02-12 12:45:00
* `input/sources/World_Ecological_2015/World_Ecological_2015.tif.vat.dbf` — 188.9 MB; modified 2016-02-12 13:25:00

### Config Sources

#### config_color_ramp

Color-ramp definition files defining hypsometric elevation palettes. Configured via LandWeaver Blend Tab.

**Files:**
* `config/arid_base_color_ramp.txt` — 247 B; modified 2026-11-11 15:03:59
* `config/arid_red_base_color_ramp.txt` — 272 B; modified 2026-11-13 11:43:08
* `config/arid_vegetation_color_ramp.txt` — 243 B; modified 2026-11-14 04:45:37
* `config/humid_base_color_ramp.txt` — 237 B; modified 2026-11-17 23:24:23
* `config/humid_vegetation_color_ramp.txt` — 236 B; modified 2026-11-18 13:35:18
* `config/snow_color_ramp.txt` — 93 B; modified 2026-11-15 23:22:07
* `config/water_color_ramp.txt` — 52 B; modified 2026-11-17 20:18:45

#### config_reclassify

Category lookup tables reclassifying source categorical rasters  into LandWeaver thematic classes.

**Files:**
* `config/landfire_evt_reclassify.yml` — 1.2 KB; modified 2026-11-13 19:14:24
* `config/world_eco_lith_reclassify.yml` — 490 B; modified 2026-11-15 12:43:56

#### config_theme

QGIS category theme definitions mapping land cover classes (volcanic,  glacier, playa) to thematic colors. Configured via LandWeaver Palette Tab.

**Files:**
* `config/EVT_theme.qml` — 2.4 KB; modified 2026-11-14 05:05:06

#### render_config

Master LandWeaver hillshade, vignette, and blending parameters. Configured via LandWeaver Render Tab.

**Files:**
* `config/render.yml` — 13.5 KB; modified 2026-11-18 13:51:12

### Missing Provenance

* `build/Salt_Lake/Salt_Lake_manifest.yml` — 8.6 KB; modified 2026-11-17 22:37:26

* `input/sources/hydroshed/hydrosheds_v2_na_rivers.gpkg` — 16.8 GB; modified 2026-10-04 01:05:52

---
