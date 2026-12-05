````
# GeoSuite — Hillshade Workflow Specification

Draft 1 · Design specification · October 29, 2026

## 1. Introduction

GeoSuite produces detailed, naturalistic shading for maps by combining two complementary lighting systems:

- Detailed hillshade: fine-scale terrain definition, ridges, gullies, and local relief. 
- Broad hillshade: large-scale terrain illumination, mountain structure, cast shadows, and ambient occlusion.

The two systems are calculated independently and combined during final rendering.

The design prioritizes visual quality, reproducibility, and rapid cartographic iteration. Where possible, expensive terrain calculations should be performed 
only when their inputs or calculation parameters change and artistic adjustments should be inexpensive and should not require repeating ray tracing.
Detailed hillshade is created by GDAL igor while broad hillshade is provided by Rayshader directional, cast, and ambient shading.
Lighting is an iterative artistic endeavor. The system will allow the user to adjust all key parameters for GDAL and Rayshader as well as providing
settings to adjust how the output hillshades are combined.  Where possible intermediate rasters should be viewable, e.g. white should represent no
shadow and dark indicates shadow.

The workflow must preserve GeoSuite's principles of metadata-driven processing, resolution-independent parameters, explicit dependencies, and 
one primary output per LiteBuild step.

## 2. Processing Workflow

```text
          Source DEMs / SetupDirs
                 /       \
                v         v
          CreateDEM   CreateShaderDEM
          (canonical) (same AOI, coarser grid)
                |          /   |   \
                v         v    v    v
          GDAL Detail  Directional Cast Ambient
          Igor z2/z9        \   |   /
                |            \  |  /
                v             v v v
          Detail Hillshade  BroadHillshade
                            (mix, tone)
                                  |
                                  v
                          AlignBroadHillshade <--- CreateDEM
                          (align to canonical grid)
                |                 |
                +--------+--------+
                         v
                 LandWeaver Rendering
                   (`terrain_shading`)
                 Mix with protection
                         |
                         v
                 Final Terrain Shading
```

| Stage                   | Responsibility                                                                                                                  |
|-------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| **Canonical DEM**       | Provides the authoritative CRS, extent, resolution, dimensions, and pixel grid for the AOI.                                     |
| **GDAL Detail Shading** | Combines Igor z2 and z9 hillshades to preserve fine terrain structure and relief.                                               |
| **Reduced DEM**         | Provides lower-resolution elevation data over the same AOI for computationally expensive lighting calculations.                 |
| **Rayshader Outputs**   | Independently calculates directional illumination, cast shadows, and ambient occlusion.                                         |
| **BroadHillshade**      | Combines the Rayshader outputs and applies tonal adjustments on the reduced-resolution grid.                                    |
| **AlignBroadHillshade** | Resamples the combined broad hillshade onto the canonical grid using `align_raster`.                                            |
| **LandWeaver**          | Combines detail and broad hillshades using the existing `terrain_shading` operation, including shadow and highlight protection. |

### 2.1 Spatial Alignment Contract

The final detail and broad hillshade rasters must have **identical spatial properties** to the canonical DEM, including CRS, extent, resolution, 
dimensions, transform, and pixel alignment.

Intermediate Rayshader calculations may use a reduced-resolution grid, and `AlignBroadHillshade` must resample the combined raster to the canonical 
grid before it is consumed by LandWeaver.


## 3. Detailed Hillshade

The detailed hillshade uses GDAL hillshade to produce:

- Mountain-detail Igor hillshade, using vertical exaggeration `-z 2`.
- Enhanced flat-terrain Igor hillshade, currently using `-z 9`.

These are combined into a detail hillshade suitable for LandWeaver.

## 4. Broad Hillshade

Rayshader is used to generate broad-scale terrain illumination, including directional shading, cast shadows, and ambient occlusion.

### 4.1 Downsampling

Rayshader is computationally intensive, even with multiprocessing support, particularly when processing large, high-resolution DEMs.

The input DEM is generally downsampled before processing for two reasons:

1. **Performance:** Reducing raster resolution significantly decreases the computational cost of terrain illumination.
2. **Cartographic quality:** Lower-resolution elevation data emphasizes larger landforms while suppressing fine-scale terrain detail, 
producing broader, smoother shadows that complement the detailed GDAL hillshade.

`geo-raster create_dem` command  supports an optional parameter:

```
--reduce 50
```

The parameter specifies the percentage of the original spatial resolution retained (not a percentage of the geographic extent). For positive reduction percentages up to 100:

```text
new_pixel_size = original_pixel_size * 100 / reduce
new_pixel_dimensions = original_pixel_dimensions * reduce / 100
```

For example, `--reduce 50` doubles pixel spacing and halves the approximate number of pixels along each axis. The command must reject zero, negative, or greater-than-100 values. Dimensions and geotransforms must be calculated consistently when the requested percentage does not divide the original grid exactly.

For example:

| Property          | Canonical DEM  | Reduced DEM    |
|-------------------|----------------|----------------|
| Geographic extent | Full AOI       | Identical      |
| CRS               | Canonical      | Identical      |
| Pixel size        | 10 m           | 20 m           |
| Raster dimensions | 10,000 × 8,000 | 5,000 × 4,000  |
| Pixel count       | 80 million     | 20 million     |

The reduction does not crop or shrink the geographic coverage.

`create_dem` constructs the reduced-resolution destination grid directly rather than generate a full-resolution intermediate and downsample it afterward.

### 4.2 Spatial conventions

The reduced DEM inherits the same geographic extent and CRS as the canonical DEM.

The reduced DEM becomes the spatial template for all three Rayshader outputs.

The Rayshader wrapper reads raster dimensions, resolution, transform, and CRS directly from its input file. 

### 4.3 Reduction quality

Elevation resampling should use a method appropriate for continuous elevation data.

The initial implementation should evaluate averaging versus other suitable interpolation methods, particularly whether reduced resolution materially 
changes  summit heights or valley geometry.

The reduction factor is an artistic/performance decision, not a fixed global setting.

### 4.4 NoData and boundary behavior

The reduced DEM must preserve meaningful coverage of the AOI. Missing elevation cells and NoData boundaries must be handled explicitly because they can affect shadow calculations in neighboring cells, not merely the corresponding output cell. The specific repair or exclusion policy remains to be determined and validated against representative AOIs.

### 4.5 Available terrain and AOI boundaries

The canonical reference DEM defines the maximum available terrain extent, frequently constrained by USGS source-tile coverage. `CreateShaderDEM` retains this full extent at reduced resolution. The workflow cannot assume that additional elevation data is available outside the reference DEM, and must not silently expand the calculation area or shrink the user's specified output extent.

Cast shadows and ambient occlusion may be incomplete near the DEM boundary because terrain beyond it is unknown. There are three possible responses: accept the limitation, explicitly reduce the output extent, or mitigate visible artifacts. **The initial workflow preserves the requested extent and accepts potential edge effects**; neither automatic cropping nor synthetic terrain extension is required.

For the current map workflow, high-resolution AOIs overlay the medium-resolution USWest terrain raster. AOI boundaries are placed in valleys or gentle terrain where practical, but some necessarily cross mountains. The AOI's vignette blends its outer edge into the regional raster, which can soften seams but cannot restore missing terrain illumination.

The principal cartographic risk is an AOI that appears conspicuously darker or lighter than the surrounding USWest terrain. BroadHillshade's inexpensive tonal controls support calibrating this difference without repeating Rayshader calculations. The final composite must be assessed at AOI edges as well as within the AOI. If visible artifacts remain, optional boundary-aware attenuation toward neutral illumination can be evaluated later; it must not be applied automatically or assumed to fix missing terrain geometry.


## 5. Rayshader Implementation

Each Rayshader calculation is an independent build step with one GeoTIFF output.

Initial operations and measured baseline on a 10m resolution Yellowstone/Tetons DEM

| Operation         | Rayshader function  | Runtime  |
|-------------------|---------------------|----------|
| Directional       | `lamb_shade()`      | 5:00     |
| Cast shadows      | `ray_shade()`       | 15:37    |
| Ambient occlusion | `ambient_shade()`   | 1:19:21  |

These timings were measured using the original 10m resolution DEM with multiprocessing enabled for cast shadows and ambient occlusion. Reduced-resolution 
runtimes have not yet been measured.

### 5.1 Directional illumination

Calculates broad slope illumination as a function of the sun position and effective terrain exaggeration.

Inputs include:

- Sun azimuth.
- Sun altitude.
- Vertical exaggeration factor.

The output is a single-band normalized Float32 GeoTIFF.

### 5.2 Cast shadows

Calculates which terrain cells are shaded by surrounding terrain blocking direct sunlight.

Initial parameters:

```
sun_angle: 315
sun_altitude: 20
z_factor: 1.0
lambert: false
multicore: true
```

The `lambert: false` behavior is deliberate. Directional slope illumination is calculated separately, avoiding duplicate Lambert shading within 
the cast-shadow signal.

### 5.3 Ambient occlusion

Calculates terrain enclosure: the extent to which surrounding mountains obstruct illumination from the sky.

This is particularly important for the narrow valleys between Teton peaks and the mountain front above Jackson Hole.

The initial settings used during the successful experiment were:

```
sunbreaks: 16
maxsearch_m: 1000
multicore: true
```

The experimental implementation used `maxsearch = 100` pixels on a 10 m DEM, corresponding approximately to 1 km.

Future experiments will evaluate larger geographic search distances and reduced angular sampling.

`maxsearch_m` is invariant across DEM resolutions. The wrapper converts the requested distance into Rayshader's native pixel count using the input 
raster metadata.

## 6. GeoRasterToolkit Rayshader Wrapper

### 6.1 Command design

Provide one GeoRasterToolkit command with three operation modes which wraps Rayshader:

```
geo-raster rayshader directional input_dem.tif directional.tif ...
geo-raster rayshader cast input_dem.tif cast.tif ...
geo-raster rayshader ambient input_dem.tif ambient.tif ...
```

One wrapper centralizes:

- CLI parsing and operation selection.
- Reading input raster metadata.
- Physical-unit to pixel-unit conversions.
- Invoking the standalone R implementation.
- Logging and timing.
- Writing the georeferenced GeoTIFF.
- Process-level execution locking.

The Rayshader R implementation retains responsibility for the actual Rayshader calculations.

### 6.2 Matrix orientation and GeoTIFF export

The elevation matrix produced by `raster_to_matrix()` and the matrices returned by Rayshader shading functions may use different dimension and cell-order conventions. In the tested experiment, a 761 × 479 DEM produced a 479 × 761 elevation matrix and 761 × 479 shading matrices. Exporting the shading matrix in the wrong order produced scrambled horizontal bands. Transposing the shading result before writing its values using the DEM raster template gave the correct geographic alignment.

The wrapper must convert each shading result to the input DEM's raster-cell order, retain the DEM's CRS, extent, and transform, and validate dimensions and expected value range. A non-square, asymmetric test DEM must verify correct geographic feature positions and detect rotation, mirroring, or row/column scrambling. Dimension equality alone is insufficient. The observed transpose is the initial tested conversion, not a substitute for orientation testing.

### 6.3 Resolution-independent parameters

The wrapper derives Rayshader's native `zscale` from the input raster's pixel spacing and elevation units.

Expose a dimensionless vertical exaggeration parameter:

```
--z-factor 2.0
```

For a projected raster with square 20 m pixels and meter elevations:

\\[ zscale\_{\text{Rayshader}}=\frac{20}{2.0}=10 \\]

At `z_factor = 1`, no vertical exaggeration is applied.

Likewise:

```
--maxsearch-m 3000
```

expresses a 3 km search distance regardless of the input raster resolution.

The wrapper must not silently assume incompatible spatial units. Unsupported geographic CRS or unit configurations must produce actionable errors.

### 6.4 Multiprocessing and execution locking

The three calculations are independent data-processing steps. All depend on the reduced DEM, not on each other's output.

Because each Rayshader operation may use multiple CPU cores, running all three simultaneously could cause substantial resource contention.

The wrapper will enforce mutual exclusion using an OS-managed process lock.

Required behavior:

- One machine-wide lock shared by all Rayshader modes and AOIs.
- Only one Rayshader calculation runs at a time.
- If a lock is already held, the command reports which Rayshader mode is waiting and periodically reports elapsed wait time.
- Lock acquisition has a configurable timeout. Expiration produces a nonzero exit status and actionable error without starting R or creating a successful output artifact.
- The lock timeout covers **only acquisition**, not the Rayshader calculation itself; a long-running ambient operation must not time out simply because it is computationally expensive.
- The lock is held through the R subprocess and all of its workers. The wrapper must supervise/clean up child processes before releasing the lock after abnormal termination, so workers do not continue unprotected.
- OS-managed locks release on process termination; no stale manually created lockfile should require deletion.
- No multiprocessing scheduler or resource-management feature is added to LiteBuild.

On macOS and other supported POSIX platforms, a standard-library file lock such as `fcntl.flock()` is a suitable implementation approach. The default acquisition timeout remains a configurable implementation choice; it should account for multi-hour runs.

### 6.5 Environment validation

GeoSuite's environment-validation command checks the availability and compatibility of R, Rayshader, and required dependencies.

Individual processing steps do not repeat environment-wide installation checks.

Operations still validate their specific inputs and expected outputs.

## 7. BroadHillshade Composition and Alignment

The three cached Rayshader rasters are combined by a separate, inexpensive GeoRasterToolkit operation.

`BroadHillshade` performs lighting composition and tonal adjustments on the reduced-resolution grid, not ray tracing or spatial alignment. A subsequent `AlignBroadHillshade` step uses the existing `geo-raster align_raster` operation to resample the combined result to the canonical DEM grid.

### 7.1 Initial combination recipe

The successful experiment used:

```
ambient_fill <- 0.65
ao_strength <- 0.20
gamma <- 0.85

lighting <- directional * cast
lighting <- ambient_fill + (1 - ambient_fill) * lighting
lighting <- lighting * (1 - ao_strength * (1 - ambient))
lighting <- lighting ^ gamma
```

These values provide the initial reference configuration, not permanently fixed artistic settings.

### 7.2 Tonal controls

The composition command will support adjusting:

- Ambient fill.
- Ambient occlusion contribution.
- Lighting gamma.
- Brightness.
- Contrast.

The final two controls are motivated by the successful LandWeaver comparison, where the Rayshader raster was manually displayed in QGIS using 
brightness `+84` and contrast `+23`.

Those QGIS values are experimental visual references, not the final GeoRasterToolkit parameter definitions.

The composition command should define clear, documented mathematical behavior for its brightness and contrast controls.

### 7.3 Output convention

The broad hillshade represents illumination:

- Dark values indicate stronger shadows.
- Bright values indicate weaker or absent shadows.
- White represents neutral illumination.

The original Rayshader components remain stored as normalized Float32 signals, preserving information for future combinations.

The three Rayshader sources retain 0–1 Float32 values. The composed broad hillshade uses a **0–255-compatible illumination scale** for LandWeaver's existing `terrain_shading` configuration (`input_scale: 255.0`); the same numeric convention is preserved by alignment. Whether that raster is stored as Byte or Float32 remains an open decision. Output scaling and clipping must be explicit so that 255 means neutral illumination.

### 7.4 Independent spatial alignment

`AlignBroadHillshade` uses the canonical DEM as a spatial template and resamples the composed broad hillshade onto its exact grid, preserving:

- CRS.
- Geographic extent.
- Raster dimensions.
- Pixel resolution.
- Affine transform and pixel alignment.

Only the combined broad hillshade needs to be upsampled. The three Rayshader source rasters and the unaligned composition retain their lower-resolution grids. The initial alignment method is bilinear interpolation; alternatives may be evaluated if necessary. Resampling must not introduce invalid borders, unintended out-of-range illumination values, or inconsistent NoData handling.

## 8. Build Workflow

The canonical and reduced DEMs are separately created from the same declared source DEMs and AOI configuration. The reduced DEM is **not** produced by resampling the canonical DEM. This preserves Option B: two calls to `create_dem`, with `--reduce` on the shader branch.

The dependency graph is:

```text
             Source DEMs / SetupDirs
                  /          \
                 v            v
             CreateDEM    CreateShaderDEM
                 |           /   |   \
                 v          v    v    v
         DetailHillshade  Directional Cast Ambient
                 |          \    |    /
                 |           \   |   /
                 |            BroadHillshade
                 |                  |
                 |                  v
                 |           AlignBroadHillshade <--- CreateDEM
                 |                  |
                 +---------+--------+
                           v
                       LandWeaver
```

The three Rayshader steps remain independent for rebuild purposes. Execution of the expensive calculations is serialized by the wrapper's shared process lock, not by artificial LiteBuild dependencies.

### 8.1 Parameter ownership

| Stage | Configurable parameters | Spatial data source |
|---|---|---|
| `CreateShaderDEM` | Reduction percentage, elevation resampling | Original DEM sources and AOI settings |
| `RayshaderDirectional` | Sun angle, altitude, vertical exaggeration | Reduced DEM |
| `RayshaderCast` | Sun angle, altitude, vertical exaggeration, ray sampling | Reduced DEM |
| `RayshaderAmbient` | Vertical exaggeration, search distance in meters, angular sampling | Reduced DEM |
| `BroadHillshade` | Ambient fill, AO strength, gamma, brightness, contrast | Three Rayshader rasters |
| `AlignBroadHillshade` | Alignment resampling method | Canonical DEM template and composed broad hillshade |

Parameters for physical effects are resolution-independent; operations derive pixel-based values from their input rasters. Parameter ownership must allow LiteBuild to invalidate only the calculations affected by a change.

### 8.2 Example step definitions

Illustrative LiteBuild YAML. Exact parameter names and command registration remain design work.

```
CreateShaderDEM:
  DESCRIPTION: >
    Creates a reduced-resolution DEM covering the full AOI.
  REQUIRES:
    - SetupDirs
  OUTPUT: "{BUILD_DIR}/{profile_name}_shader_dem.tif"
  RULE:
    COMMAND: geo-raster create_dem {INPUTS} {OUTPUT} {PARAMETERS} -overwrite
    UNQUOTED_PARAMS:
      - te
      - tr
  INPUTS:
    - "{INPUT_FILES}"

RayshaderDirectional:
  DESCRIPTION: >
    Calculates directional terrain illumination.
  REQUIRES:
    - CreateShaderDEM
  OUTPUT: "{BUILD_DIR}/{profile_name}_shade_directional.tif"
  RULE:
    COMMAND: geo-raster rayshader directional {INPUTS[0]} {OUTPUT} {PARAMETERS}
  INPUTS:
    - "{REQUIRES[0]}"

RayshaderCast:
  DESCRIPTION: >
    Calculates terrain cast shadows.
  REQUIRES:
    - CreateShaderDEM
  OUTPUT: "{BUILD_DIR}/{profile_name}_shade_cast.tif"
  RULE:
    COMMAND: geo-raster rayshader cast {INPUTS[0]} {OUTPUT} {PARAMETERS}
  INPUTS:
    - "{REQUIRES[0]}"

RayshaderAmbient:
  DESCRIPTION: >
    Calculates ambient terrain occlusion.
  REQUIRES:
    - CreateShaderDEM
  OUTPUT: "{BUILD_DIR}/{profile_name}_shade_ambient.tif"
  RULE:
    COMMAND: geo-raster rayshader ambient {INPUTS[0]} {OUTPUT} {PARAMETERS}
  INPUTS:
    - "{REQUIRES[0]}"

BroadHillshade:
  DESCRIPTION: >
    Combines and tones cached Rayshader illumination on the shader grid.
  REQUIRES:
    - RayshaderDirectional
    - RayshaderCast
    - RayshaderAmbient
  OUTPUT: "{BUILD_DIR}/{profile_name}_hillshade_broad_native.tif"
  RULE:
    COMMAND: geo-raster combine_rayshader {INPUTS[0]} {INPUTS[1]} {INPUTS[2]} {OUTPUT} {PARAMETERS}
  INPUTS:
    - "{REQUIRES[0]}"
    - "{REQUIRES[1]}"
    - "{REQUIRES[2]}"

AlignBroadHillshade:
  DESCRIPTION: >
    Aligns the combined broad hillshade to the canonical DEM grid.
  REQUIRES:
    - BroadHillshade
    - CreateDEM
  OUTPUT: "{BUILD_DIR}/{profile_name}_hillshade_broad.tif"
  RULE:
    COMMAND: geo-raster align_raster {INPUTS[0]} {INPUTS[1]} {OUTPUT} {PARAMETERS}
  INPUTS:
    - "{REQUIRES[0]}"
    - "{REQUIRES[1]}"
```

`CreateShaderDEM` intentionally reuses `create_dem` with reduced resolution rather than introducing a new DEM-generation implementation.

The reduction configuration, original source selection, CRS, and requested extent must remain consistent with the canonical `CreateDEM` step.

### 8.3 Rebuild behavior

| Change                                      | Expensive calculation rebuilt |
| ------------------------------------------- | ----------------------------- |
| Broad brightness, contrast, or gamma        | None                          |
| Ambient fill or AO strength                 | None                          |
| Sun azimuth or altitude                     | Directional + Cast            |
| Ambient search distance or angular sampling | Ambient                       |
| Vertical exaggeration                       | Directional + Cast + Ambient  |
| Shader DEM reduction percentage             | All three Rayshader outputs   |
| Canonical DEM source data                   | Dependent shader calculations |

Changes to composition controls rebuild `BroadHillshade` and `AlignBroadHillshade` only. Changes to alignment resampling rebuild `AlignBroadHillshade` only. LiteBuild's existing DAG determines invalidation; the mutex controls simultaneous execution but does not change the dependency graph.

## 9. LandWeaver Integration

LandWeaver retains its existing two-source interface:

```
hillshade:
  op: terrain_shading
  sources: [hillshade_detail, hillshade_broad]

  params:
    alt_strength: 0.45

    input_scale: 255.0
    gamma: 1.2
    strength: 0.85

    low_start: 0.0
    low_end: 0.2
    protect_lows: 0.001

    high_start: 0.85
    high_end: 1.0
    protect_highs: 0.001
```

The final broad raster replaces the previous BroadHillshade output.

No additional Rayshader rasters are loaded into LandWeaver, preserving tile-cache capacity.

The existing shadow and highlight protection logic remains unchanged.

The final output-buffer compositing operation is out of scope.

## 10. Validation and Acceptance Criteria

The workflow is successful when:

- The canonical DEM and reduced shader DEM cover the same AOI.
- Each Rayshader operation generates a correctly georeferenced raster.
- Rayshader output matrices are converted to raster-cell order correctly, verified using an asymmetric test DEM and geographic feature positions rather than dimensions alone.
- The three expensive calculations are independently cached.
- Concurrent LiteBuild launches do not result in overlapping Rayshader calculations; lock waits, timeouts, and abnormal subprocess termination behave predictably.
- Changing only composition parameters never reruns Rayshader.
- `BroadHillshade` produces a correctly scaled raster on the reduced grid; `AlignBroadHillshade` produces the final raster exactly aligned to the canonical DEM.
- LandWeaver uses the resulting broad raster without changes to its existing rendering contract.
- The final full-color map shows stronger large-scale mountain depth while retaining Igor's fine terrain detail.
- AOI boundaries remain visually compatible with the underlying medium-resolution USWest raster: no conspicuous dark or light region is introduced by the broad shade, including where edges cross mountains. The existing vignette is evaluated as part of this comparison.
- Flat, unobstructed terrain does not receive excessive unintended darkening.
- Failure conditions produce clear diagnostics rather than partial or misleading success artifacts.
- NoData and edge handling prevent invalid gaps or spurious shadows from silently propagating.
- Source signals use 0–1 values and the LandWeaver-facing broad raster uses a documented 0–255-compatible numeric convention.

### Negative-path tests

The implementation should deliberately test missing input rasters, incompatible CRS or units, mismatched source grids, missing elevation cells near boundaries, missing calculation outputs, lock contention and timeout, forced termination with child workers, asymmetric matrix orientation, and failure during final alignment. Visual tests should include AOI edges crossing mountain relief and comparison against the underlying USWest raster.

A failed step must not leave an incomplete GeoTIFF that LiteBuild subsequently treats as a valid cached result.

## 11. Open Decisions

| Question                      | Current direction                                                        |
|-------------------------------|--------------------------------------------------------------------------|
| Shader DEM resolution         | Begin with 50% reduction; evaluate lower resolution                      |
| Elevation downsampling        | Evaluate average against suitable alternatives                           |
| Ambient search distance       | Test 2–5 km to emphasize Teton valley enclosure                          |
| AO angular sampling           | Test reduced sampling against the 16-direction baseline                  |
| Broad brightness and contrast | Define reproducible numeric controls, informed by QGIS experiment        |
| Final broad output type       | Preserve compatibility with LandWeaver's 0–255 input convention          |
| Performance reporting         | Per-step start/end timestamps and elapsed wall-clock times               |
| NoData and boundary handling  | Validate elevation gaps; preserve AOI extent and initially accept unknown off-DEM terrain |
| Optional boundary mitigation | Consider only if the rendered AOI shows artifacts after tonal calibration and vignette blending |
| Lock acquisition timeout      | Choose configurable default and diagnostic cadence; distinguish wait timeout from job runtime |
| Alignment interpolation       | Start with bilinear; compare alternatives if necessary                   |

## 12. Implementation Sequence

1. Reduced DEM: Add `--reduce` to `create_dem` and verify preserved AOI coverage.
2. Rayshader wrapper: Implement one command with directional, cast, and ambient modes, using input-derived spatial parameters and process-safe locking.
3. Source outputs: Validate each Float32 GeoTIFF independently in QGIS.
4. Broad composition: Implement the three-layer mixture, tonal controls, and explicit 0–255-compatible output convention.
5. Independent alignment: Use `align_raster` to produce the final broad hillshade on the canonical grid.
6. LiteBuild integration: Add the independent cached steps and verify rebuild behavior.
7. LandWeaver evaluation: Compare the new output against the original broad hillshade with the existing Igor and `terrain_shading` configuration, including AOI/USWest tonal continuity and vignetted mountain boundaries.
8. Refinement: Tune reduced DEM resolution, ambient search distance, and sampling quality using actual rendered maps and measured processing times.

The three Rayshader outputs are durable, independently cached lighting intermediates. The composed and aligned broad hillshades are reproducible derived artifacts that can be regenerated without repeating the expensive calculations.

````

```python
geo-raster combine_rayshader \
    directional.tif \
    cast.tif \
    ambient.tif \
    broad_native.tif \
    --ambient-fill 0.65 \
    --ao-strength 0.20 \
    --gamma 0.85 \
    --brightness 0 \
    --contrast 0 \
    --overwrite```

Tonal controls
Parameter	Default	Behavior
--ambient-fill	0.65	Sets baseline illumination
--ao-strength	0.20	Controls ambient occlusion darkness
--gamma	0.85	Adjusts illumination response
--brightness	0	Adds brightness in 0–255 units
--contrast	0	Adjusts contrast around midpoint 127.5


geo-raster rayshader directional Salt_Lake_DEM.tif directional.tif \
    --sun-angle 315 \   
    --sun-altitude 20 \
    --z-factor 1.0 --overwrite

geo-raster rayshader cast Salt_Lake_DEM.tif cast.tif \
    --sun-angle 315 \
    --sun-altitude 20 \
    --z-factor 1.3 \
    --angle-width 5 \
    --overwrite


geo-raster rayshader ambient Salt_Lake_DEM.tif ambient.tif \
    --maxsearch-m 1000 \
    --sunbreaks 6 \
    --z-factor 1.0 --overwrite
