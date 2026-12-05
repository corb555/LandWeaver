# LandWeaver Water Processing

**Status:** Current implementation, November 2026  
**Scope:** Water data preparation and rendering in LiteBuild and LandWeaver. This documents the existing system, including its known incomplete and legacy paths; it is not a proposed redesign.

## 1. Goals

### Cartographic quality

Produce natural-looking water that integrates with terrain, vegetation, and illumination rather than looking like opaque, uniformly colored polygons.

- **Low-resolution regions:** Provide continuous, legible coverage of lakes and major/medium rivers without expensive fine-scale water modeling.
- **High-resolution regions:** Use more detailed water geometry, exclude tagged seasonal/intermittent features, and convey lake shape through synthetic depth-driven color and opacity.
- **Consistency:** Keep water aligned to each profile's canonical DEM grid and render it through LandWeaver's normal compositing pipeline.
- **Iteration speed:** Separate expensive source-data/depth preprocessing from palette and opacity styling. Once the depth raster exists, water appearance can be adjusted in LandWeaver without regenerating it.
- **Representative:** Synthetic lake depth is a stylistic approximation, **not measured bathymetry**.

### Rendering Resolution Overview

| Aspect                   | Low resolution                          | High resolution   (AOI)                                                       |
|--------------------------|-----------------------------------------|-------------------------------------------------------------------------------|
| Goal                     | Regional hydrography                    | Naturalistic lakes and polygon rivers at close zoom                           |
| Main  source             | LANDFIRE EVT water classes              | OSM water polygons per AOI                                                    |
| River augmentation       | HydroSHEDS centerlines, burned into EVT | OSM riverbank/water polygons; high-resolution line-river treatment*           |
| Water rendering          | LandWeaver categorical EVT water theme  | LandWeaver factors and surfaces - Synthetic-depth raster                      |
| Depth/ shoreline effects | None                                    | Depth-dependent color and alpha; shore transition arises from the depth field |

* high-resolution line-river treatment is not yet implemented

## 2. High-level workflow

### 2.1 Low-resolution water

1. **Prepare LANDFIRE EVT.** Warp, reclassify, and apply manual EVT corrections.
2. **Prepare HydroSHEDS centerlines.** Extract, weight, clip to the DEM, and rasterize rivers, using a profile-specific Strahler-order threshold and width settings. A separate seasonal-area mask excludes designated regions.
3. **Merge rivers into EVT.** `Evt-BurnRivers` assigns the water category to the river mask; `Evt-Smooth` smooths the categorical result.
4. **Keep categorical water.** `Evt-WaterReplace` maps `water` to `water` in the low-resolution profile.
5. **Render the category.** LandWeaver's EVT theme paints water together with other categorical themes. The `water` theme may apply noise/surface adjustments but has no synthetic depth treatment.
6. **Maintain the pipeline contract.** The low-resolution profile requests an empty OSM water GeoPackage; downstream shoreline/depth jobs can therefore produce empty or NoData outputs without requiring an alternative DAG.

**Flow:** `LANDFIRE EVT + HydroSHEDS lines → water-category EVT → LandWeaver theme → final image`

### 2.2 High-resolution water

1. **Clip the OSM input.** `Hydro-OsmAlign` clips the regional PBF to the profile DEM extent.
2. **Extract OSM water polygons.** `Hydro-WaterOsmExtract` uses Osmium/OGR filters to select water polygons and reject configured
intermittent/seasonal features; a minimum-area filter removes small non-exempt polygons.
3. **Estimate shoreline slope.** `Hydro-ShoreSlopeCsv` samples landward slope-raster values around each polygon and writes 
records keyed by GeoPackage `fid`.
4. **Generate synthetic depth.** `Hydro-DepthRaster` computes lake basin depths; polygons classified as rivers receive a 
constant depth (currently 5 m). Land is NoData.
5. **Render directly in LandWeaver.** Two factors normalize the **same depth raster** differently: one for water color, 
one for opacity. A water color-ramp surface is blended over the map using the opacity factor.
6. **Remove categorical water.** The high-resolution `Evt-WaterReplace` maps EVT `water` to `default`, preventing the 
LANDFIRE/HydroSHEDS water category from competing with the OSM depth layer.
7. **Apply final hillshading and tone.** In the current LandWeaver pipeline, water is composited **before** the final 
`Hillshade` and `Tone` operations.

**Flow:** `OSM polygons → slope CSV + synthetic depth → LandWeaver color/alpha factors → water composite → final hillshade/tone`

## 3. Detailed implementation

### 3.1 Low-resolution processing

#### Source: LANDFIRE EVT

The shared EVT preparation chain is:

`Evt-Warp → Evt-Reclassify → Evt-PatchApply → Evt-Align`

`Evt-PatchRaster` supplies manually curated polygon overrides to `Evt-PatchApply`. The result is a profile-aligned categorical raster.

#### Source: HydroSHEDS rivers

The river chain is:

`Hydro-RiversExtract → Hydro-RiversWeight → Hydro-RiversClip → Hydro-RiversRasterize`

- **Extract:** HydroSHEDS centerlines are first selected at Strahler order **≥ 3** for the shared regional cache.
- **Weight:** `gpkg-calc --calc catchment_strahler` assigns weights derived from catchment area and Strahler order.
- **Clip:** Apply a profile-specific order filter and the DEM extent. For `USWest2`, the configured filter is `ORD_STRAH >= 7`.
- **Rasterize:** Buffered centerlines are converted to the canonical raster grid. `USWest2` specifies `min_width_m: 1`, `max_width_m: 80`, and `all_touched: true`. The rasterizer also receives `seasonal_mask.gpkg` to suppress designated seasonal regions.

These centerlines supplement **medium and major rivers** that may be insufficiently represented by the original EVT water classification.

#### Merge and final rendering

- `Evt-BurnRivers`: overlays rasterized river pixels onto EVT using the `water` category.
- `Evt-Smooth`: smooths the categorical EVT classes.
- `Evt-WaterReplace`: in `USWest2`, `old-category: water` and `new-category: water`; water is retained.
- `Render-LandWeaver`: reads `Evt-WaterReplace` as its `theme` source, applies `theme_overlay` and the configured `theme_factors`, and composites the result through the `Theme items` operation.

The theme's water treatment is categorical: it can vary appearance through noise, but it does **not** calculate bathymetry or shore-dependent water alpha.

#### Empty OSM water path

`USWest2` currently sets `Hydro-WaterOsmExtract.no-water: true` to create an empty water GeoPackage. This is a **temporary deprecated CLI interface**. The intended canonical command is `--empty-layer MultiPolygon` with `--name water` and a target CRS. The subsequent shoreline-slope CSV can be header-only, and the synthetic depth output can be an all-NoData raster. The water visible in a low-resolution map comes from EVT, not that empty depth raster.

### 3.2 High-resolution processing

#### A. OSM water extraction

`Hydro-OsmAlign` generates a profile-specific `.osm.pbf` using the DEM extent. `Hydro-WaterOsmExtract` extracts multipolygons into a GeoPackage layer named `water`.

Current configured selectors:

```yaml
include:
  - a/natural=water
  - a/waterway=riverbank
  - a/landuse=reservoir
exclude:
  - a/intermittent=yes
  - a/seasonal!=no
layer: multipolygons
min-area-m2: 20000
name: water
t-srs: '{SRS}'
```

The currently deployed Phase 1 `osm-to-gpkg` retains **implicit exemptions** for `waterway=riverbank` and `water=river` from the 20,000 m² minimum-area threshold. Its new generic `--area-exempt-tag` option can express those exemptions explicitly. A subsequent migration is intended to remove that implicit water-specific behavior and the deprecated `--no-water` flag. The filters are configured to exclude tagged seasonal/intermittent features; untagged intermittent water is not guaranteed to be detected.

#### B. Shoreline slope sampling

`Hydro-ShoreSlopeCsv` consumes the filtered water GeoPackage and `Dem-Slope` (a slope raster in **degrees**, not a DEM). It:

- Classifies each water polygon by OSM attributes, including tags in `other_tags`.
- Marks `lake`, `pond`, and `reservoir` as eligible lake-like features.
- Marks `water=river` or `waterway=riverbank` as `EXCLUDED_RIVER` for lake-basin slope analysis.
- Samples discrete landward positions distributed around polygon **exterior shorelines**; holes/islands are not used as shoreline sampling boundaries.
- Writes slope statistics and status per original GeoPackage `fid`, preserving the identifier that the depth generator subsequently uses.

The default sampling budget in the reviewed implementation is 48 positions per polygon. Slope estimates are inexpensive relative to Rayshader; the recent timing report showed approximately **5.9 seconds** for `Hydro-ShoreSlopeCsv`.

#### C. Synthetic depth generation

`Hydro-DepthRaster` invokes `lake-synthetic-depth` with the OSM water GeoPackage, slope CSV, and canonical DEM.

**Current configured settings:**

| Parameter | Value | Meaning |
|---|---:|---|
| `basin-profile` | `roundness` | Curved basin profile; the plateau profile is supported but not selected |
| `basin-roundness` | `2` | Curvature parameter for the selected profile |
| `depth-cap` | `50 m` | Upper bound on estimated lake depth |
| `grid-m` | `8 m` | Desired basin-solver grid spacing; large lakes may use coarser cells due to `max-cells` |
| `plateau-ratio` | `0.75` | Configured but **not used** when `basin-profile: roundness` |
| `river-depth` | `5 m` | Generator default; not explicitly overridden in the displayed LiteBuild parameters |

For **lake-like polygons**:

1. Transform the full polygon into the output CRS.
2. Derive a solver grid, respecting the requested grid spacing and maximum solver-cell budget.
3. Rasterize the complete lake polygon, including its boundary shape.
4. Solve a Poisson equation with zero boundary potential to obtain a smooth interior depth field.
5. Normalize and reshape the field using `roundness` (or `plateau` when configured).
6. Estimate a maximum depth from shoreline slope and characteristic radius, applying `depth_scale` and `depth_cap`.
7. Resample the depth field onto the canonical DEM grid, restricting output to the actual polygon footprint.

The approximate maximum-depth relation is:

`max_depth = min(depth_cap, shoreline_slope × sqrt(polygon_area / π) × ground_m_per_map_unit × depth_scale)`

Missing or insufficiently sampled slopes fall back to a configurable default. Very small lake polygons may use a constant-depth fallback when too small for the solver grid.

For **river polygons**:

- The depth generator does **not** infer rivers from narrow polygon geometry. It reads `EXCLUDED_RIVER` from the matching `fid` record in the shoreline-slope CSV.
- Such polygons bypass the lake-basin solver and receive **constant 5 m depth** (by current default).
- Overlaps use `max-depth` by default: where polygons overlap, the deeper value wins.

**Output:** A profile-aligned, single-band **float32 synthetic-depth GeoTIFF**, with valid zero-depth water cells and NoData on land. The numeric depth is a rendering input, not surveyed bathymetry.

#### D. LandWeaver's actual depth rendering

`render.yml` directly maps the source:

```yaml
manifest:
  sources:
    water_depth: Hydro-DepthRaster
```

Two independent `mapped_signal` factors consume this same raster:

| Factor | `zero_at` | `full_at` | Other current settings | Role |
|---|---:|---:|---|---|
| `water_depth` | 0 m | 50 m | `noise_id: broad_smooth`, `noise_strength: 0.2` | Water color-ramp position |
| `water_alpha` | −30 m | 8 m | `gamma: 1`, `noise_strength: 0.05`, `default_fill: 0` | Water opacity/blend factor |

The color surface is defined as:

```yaml
surfaces:
  water_base:
    source: water_depth
    input_factor: water_depth
    op: ramp
    color_ramp: water_base
    modifiers: [water_mod]
```

The ramp is stored in `water_color_ramp.txt`. The `water_mod` modifier uses `color_mottle` with noise `fine_med_clump`, but its **current `max_rgb_shift: 0` disables its RGB variation**.

The relevant composition operation is:

```yaml
- name: Lakes
  enabled: true
  op: blend_overlay
  factor: water_alpha
  input_surfaces: [water_base]
```

The `Lakes` operation occurs after the theme and snow operations, and before final hillshade multiplication and tonal adjustment.

**How 5 m polygon rivers appear:** Under the factor thresholds alone, 5 m corresponds to **10%** of the 0–50 m color range and approximately **92.1%** of the −30–8 m opacity-factor range. Noise and subsequent compositing can modify the final appearance. There is **no special polygon-river color or widening in this active LandWeaver pipeline**.

#### E. Categorical EVT water removal at high resolution

The high-resolution example (`Salt_Lake`) runs the shared HydroSHEDS-to-EVT pipeline, then sets:

```bash
geo-raster category_fill ... --old-category water --new-category default
```

Thus categorical EVT water is replaced with `default` before LandWeaver renders the final theme. The high-resolution map's visible lakes and polygon rivers come from the **OSM synthetic-depth source**, not from the HydroSHEDS water burned into EVT. This also explains why high-resolution **line rivers** are currently missing from that water path.

### 3.3 Legacy water renderer still in LiteBuild

`Hydro-Render` still invokes the older `render-lake-depth` command and writes `{profile_name}_water_rgba.tif`. Its displayed configuration is:

```yaml
alpha-0m: 100
alpha-deep: 255
deep-at: 48
edge-ramp-px: 2
gamma: 2.0
rgb-0m: '#49595e'
rgb-deep: '#2e3940'
river-alpha: 190
river-depth: 5
river-rgb: '#38444d'
river-width-px: 1.2
```

That standalone RGBA renderer can identify pixels **exactly equal to 5 m** and apply a separate river color, alpha, and 1.2-pixel outward widening. This depth-equality test could also match an actual lake pixel at exactly 5 m.

**Important:** The documented DAG has `Hydro-DepthRaster → Hydro-Render`, but no outgoing dependency from `Hydro-Render`. The **active** LandWeaver config instead references `Hydro-DepthRaster` directly. Therefore these `Hydro-Render` styling settings do **not** control the final LandWeaver water appearance in the supplied configuration. The step appears to be an unused legacy output, subject to checking for external consumers before deletion.

### 3.4 High-resolution line rivers: unfinished

There is currently **no high-resolution line-river source or rendering operation** in the direct synthetic-depth water pipeline.

- HydroSHEDS provides useful river size/order information, but its data does not provide the intermittent-flow filtering needed to avoid visibly dry drainage networks, especially in deserts. A hand-drawn seasonal mask helps in designated areas but is not a general solution.
- OSM offers explicit `intermittent` and `seasonal` tagging for some waterways, but its coarse `river` versus `stream` tags are not a reliable continuous width measure. Absence of an intermittent tag does not prove year-round flow.

**Current direction, not yet implemented:** Prefer OSM for high-resolution river centerlines because the ability to exclude known intermittent features matters more than HydroSHEDS' richer width/order heuristics. Line styling and width estimation remain open decisions.

## 4. Current status and cleanup decisions

| Topic | Status |
|---|---|
| Low-res categorical water | Implemented |
| Low-res HydroSHEDS river augmentation | Implemented |
| High-res OSM water polygon extraction | Implemented |
| High-res shoreline slope sampling | Implemented |
| High-res synthetic lake bathymetry | Implemented |
| High-res polygon rivers at constant synthetic depth | Implemented |
| High-res depth-driven color and alpha in LandWeaver | Implemented |
| High-res line rivers | **Not implemented** |
| `Hydro-Render` standalone RGBA output | **Legacy/unused in documented final pipeline** |
| `osm-to-gpkg --no-water` | **Temporarily supported; slated for removal** |
| Generic `--area-exempt-tag` migration | Added in Phase 1; LiteBuild command migration/removal of implicit rules still pending in supplied configuration |

### Notes on evidence and limits

This document is based on the supplied LiteBuild workflow, `Salt_Lake_run.md`, `lake_synthetic_depth.py`, `lakeshore_slope.py`, `render_lake_depth.py`, and `render.yml`. The Salt Lake pipeline document is a **generated workflow specification**, not a runtime execution log. Its DAG establishes declared dependencies, but not whether an independently invoked tool or external consumer uses a legacy output. The exact low-resolution theme RGB values and high-resolution water ramp color stops are stored in separate QML/ramp files not included in the reviewed water-source material.
