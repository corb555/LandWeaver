
# GeoSuite —  Rendering Handoff

**Status: October 28, 2026**

## 1. Project objective

GeoSuite is a collection of tools for producing naturalistic geographic rasters from Digital Elevation Models (DEMs) and other geographic data sources. It 
combines terrain elevation, hillshading, vegetation, snow, water, and other environmental information to create visually rich maps that emphasize natural 
landforms and geological features. For processing efficiency we use 90m resolution for low zoom and use 10m resolution for approximately 20 AOI areas such
as Yellowstone, Yosemite, etc.

### Data processing and rendering architecture

GeoSuite separates raster production into two distinct pipelines.
GeoSuite separates geographic data preparation from image rendering because the two activities have different processing requirements.

**The data pipeline is file- and dependency-based.** Importing and transforming GIS datasets can involve large, computationally expensive operations. These 
operations are performed relatively infrequently, typically when source datasets or processing parameters change. A declarative, dependency-aware workflow 
ensures reproducibility and allows expensive intermediate results to be reused rather than recalculated unnecessarily.

**The render pipeline is tile-based and compositional.** Rendering combines many geographic rasters into a single image through a sequence of visual transformations. 
Processing one 256 × 256 pixel tile at a time keeps memory requirements bounded, enables independent processing of tiles, and allows the same rendering system to 
handle rasters of widely varying sizes.

The render pipeline uses Factors, Surfaces, and Compositing Operations (CompOps) to separate geographic signals, visual appearance, and layer blending. This allows 
complex map styles to be constructed from reusable operations and adjusted declaratively without modifying rendering code.

Unlike the data pipeline, the render pipeline executes every configured rendering operation on each render. Operations must therefore be computationally inexpensive 
and operate on the data available within a tile. Geographic calculations requiring broader spatial context, such as shoreline distance transforms, are performed 
during preprocessing.

**Together, the two pipelines provide reproducible geographic data preparation, scalable image processing, and rapid iteration on map appearance.**

**Data Pipeline (LiteBuild / GeoRasterToolkit)**

The data pipeline reads source files, performs geographic calculations, and transforms the data into render-ready rasters. Operations include reprojection, 
resampling, alignment, rasterization, and computationally expensive geographic analysis.  GIS preprocessing is typically organized around datasets and their dependencies.
A DEM, vegetation dataset, OSM extract, or precipitation raster may require substantial preparation before it can be used. Each transformation produces a reusable 
data product.

A dependency-based pipeline offers three major benefits:
- Reproducibility: The complete sequence of transformations and their settings is explicitly defined.
- Incremental processing: Only outputs affected by changed inputs or configurations need to be rebuilt.
- Reusable intermediate results: Expensive calculations can be performed once and shared across multiple rendering experiments.

The pipeline is declarative and dependency-aware. **It rebuilds only those outputs that need updating**, avoiding unnecessary repetition of expensive processing 
steps. Importing and processing GIS datasets can involve large, computationally expensive operations. However, these operations are performed infrequently, 
typically when a new dataset is introduced or an existing dataset changes. The declarative, dependency-aware pipeline rebuilds only the affected outputs, 
allowing expensive preprocessing results to be reused throughout iterative map development.

Its outputs are preprocessed rasters that all have **identical spatial dimensions, resolution, extent, and alignment**. These rasters can then be reused for multiple
render style settings without repeating expensive calculations.

For water rendering, the data pipeline is responsible for extracting OSM polygons, calculating synthetic lake depths, and preparing shoreline and river geometry.

**Render Pipeline (LandWeaver)**

The render pipeline consumes the preprocessed, spatially aligned rasters. It processes the data **one 256 × 256 pixel tile at a time**, reading the 
corresponding tile from each required input raster.

Every visual effect is designed by answering three questions: What controls the effect (Factor)? What does it look like (Surface)? How are they combined (CompOp)? 
This separation makes effects easier to design, experiment with, debug, and reuse.

LandWeaver is a tile-based, compositional raster renderer built from spatially varying array operations. Each operation combines a control signal (Factor), a 
visual signal (Surface), and the current image buffer through a mathematical transformation (CompOp). Complex visual effects emerge from ordered combinations 
of these simple operations.

The renderer excels at local, per-pixel transformations. Operations requiring broader geographic context are computed by the data pipeline and supplied as 
preprocessed rasters, allowing geographically complex effects to be rendered using fast, local array mathematics.

Each tile passes through three stages:

1. **Factors:** Generate or modify single-channel raster signals using fast mathematical operations, such as normalization, gamma adjustment, masking, or scaling.
2. **Surfaces:** Generate RGB imagery from factors, color ramps, or categorical themes.
3. **Compositing Operations (CompOps):** Combine surfaces and factors into image buffers to produce the final rendered terrain.

Unlike the dependency-aware data pipeline, **the render pipeline processes every configured layer and compositing operation on each render**. It does not 
selectively rebuild individual rendering stages. Consequently, render-time operations must be computationally inexpensive to support rapid visual iteration.

The tile-based architecture also imposes a spatial constraint: an individual tile does not have access to the complete geographic dataset. Operations requiring 
broader spatial context, such as shoreline distance calculations or river dilation, cannot reliably be performed independently within a 256 × 256 tile. 
These calculations must be completed in the data pipeline before rendering.

The final compositing operation is `output_buffer`, which produces the completed image buffer. Its existing behavior must remain unchanged.

### Mathematical Model

At each pixel `(x, y)`, LandWeaver has access to a collection of preprocessed raster values, `D(x, y)`.

**Factor — Control signal**

```text
F(x, y) = f(D(x, y))
```

**Surface — Color signal**

```text
S(x, y) = s(D(x, y), F(x, y))
```

**Compositing Operation — Image transformation**

```text
B[k+1](x, y) = C[k](B[k](x, y), F(x, y), S(x, y))
```

Here, `B[k]` is the image buffer after operation `k`.

**Complete rendering pipeline**

```text
B_final = C[n](C[n-1](...C[2](C[1](B[0]))...))
```

In other words, the renderer applies an ordered sequence of compositing operations, each transforming the image buffer produced by the preceding operation.



**Architectural principle:** The data pipeline determines geographic structure and prepares aligned raster inputs; the render pipeline applies style 
transformations and combines them into the finished map.


### Water rendering strategy

Because water features can be extremely numerous, GeoSuite uses two different approaches depending on map resolution:

- **Low zoom / regional maps:** Use the categorical water classification from LANDFIRE Existing Vegetation Type (EVT) rasters. These  provide broad water 
coverage and can be styled directly in LandWeaver without processing individual water polygons. 

- **High zoom / detailed maps:** LANDFIRE EVT is too coarse to represent shorelines, smaller lakes, and narrow rivers adequately. Instead, GeoSuite extracts 
water polygons from OpenStreetMap (OSM), processes their geometry, and rasterizes them at the target resolution. Lakes receive a synthetic bathymetric depth effect, 
producing naturalistic color gradients rather than flat, uniformly colored water. Rivers receive additional treatment to improve visibility and appearance.

The synthetic depth is used solely as an artistic approximation to enhance the map, not as a representation of true bathymetry.
Because the high-resolution AOI rasters are overlaid on the low-resolution regional raster, water should appear visually consistent across both resolutions. 
Achieving this may require experimentation and tuning of the EVT categorical water styling and OSM depth-based water rendering. The goal is a smooth visual 
transition between the two layers.


---
## 3. "There is no third section." "Don't you think I know that? There was, but not any more."
---

## 4. LandWeaver rendering architecture

LandWeaver currently separates rendering into three components.

### Factors

Single-channel raster signals, generally normalized to 0–1 when used for blending.

Examples include:

- Synthetic depth.
- Gamma-adjusted depth.
- Shoreline influence.
- River coverage.
- Water opacity.

### Surfaces

RGB imagery generated from color ramps, themes, or other surface providers.

The existing ramp file format is:

```
driver_value R G B A
0            21 250 217 255
255         213 215 217 255
```

The existing Surface Engine uses RGB surfaces; opacity is represented separately by factors.

For lakes, the depth factor drives a shallow-to-deep RGB color ramp.

### Compositing Operations

Generic operations combine surfaces and factors into an existing image buffer.

The normal rendering pipeline builds a fully opaque output buffer.

**Critical constraint: `output_buffer` is the existing final operation and MUST NOT be changed.**

Water must be blended into the same terrain buffer using preceding compositing operations.

Do not introduce a separate water output pipeline or modify `output_buffer`.

The intended sequence is:

```
Synthetic depth (meters)
        |
        v
Normalize depth + apply gamma
        |
        +----------------------+
        |                      |
        v                      v
Lake RGB ramp           Water opacity factor
        |                      |
        +----------+-----------+
                   |
                   v
          Composite over terrain
                   |
                   v
           River compositing
                   |
                   v
          Existing output_buffer
```

The existing `alpha_over` operation is a candidate for the water compositing step.

Whether additional small, generic factor or compositing operations are required should be determined from the actual implementations, not assumed.

---

## 5. Depth, color, gamma, and opacity

The working prototype uses:

```
t = clip(depth / deep_at, 0, 1) ** gamma
```

The gamma-adjusted factor `t` is shared by both color and opacity interpolation.

Color:

```
RGB = shallow_RGB * (1 - t) + deep_RGB * t
```

Opacity:

```
alpha = shallow_alpha * (1 - t) + deep_alpha * t
```

An optional shoreline factor subsequently modifies alpha.

Important architectural decision:

**Gamma is applied in the factor stage, before surface generation and compositing.**

The color ramp remains a generic RGB surface operation.

Water alpha is a blending factor, not a requirement to change the final terrain output format.

Parameters such as `deep_at`, gamma, RGB colors, and water opacity remain renderer-controlled so they can be adjusted interactively.

---

---

## 7. Backlog — Refactor `render_lake_depth` as a LandWeaver prototype

Before modifying LandWeaver itself, evolve the standalone renderer so its processing stages match the target architecture.

The standalone renderer becomes a controlled experimental implementation of:

1. Geographic input factors.
2. Normalization and gamma adjustment.
3. RGB ramp generation.
4. Water opacity factor generation.
5. Generic compositing.
6. River overlay treatment.

The objective is to reproduce the existing successful visual result using the same conceptual operations LandWeaver will eventually use.

### Preserve the original reference

Backups of the original modules have already been made.

The original `render_lake_depth` output remains the visual and numerical reference.

Regression tests should compare:

- Shallow and deep lake colors.
- Shoreline behavior.
- River appearance.
- Lake/river intersections.
- AOI and tile boundaries.
- NoData handling.
- Pixel values, where exact equivalence is practical.

Do not change rendering algorithms merely to simplify migration.

The standalone prototype may continue producing RGBA output for comparison; that does not change the LandWeaver requirement that its existing output pipeline remain untouched.

---

## 8. Next step  — Migrate into LandWeaver

Once the standalone prototype reproduces the reference output using LandWeaver-like stages:

- Register or reuse the appropriate factor operations.
- Configure the existing RGB ramp surface.
- Reuse generic compositing operations where possible.
- Add only narrowly scoped, genuinely necessary operations.
- Blend water into the existing terrain buffer.
- Finish with the **unchanged `output_buffer`**.

Avoid duplicating existing functionality or introducing water-specific architecture when generic Factors, Surfaces, and CompOps already suffice.

The eventual renderer should not perform expensive geographic operations such as distance transforms, shoreline analysis, or river dilation.

Those belong in LiteBuild.

---

## 9. Development rules and constraints

- Preserve the proven Poisson basin implementation.
- Preserve the successful Jackson, Yellowstone, and Utah Lake appearance.
- Avoid repeating expensive geographic work for styling changes.
- Maintain a declarative pipeline with explicit inputs and outputs.
- Prefer fail-fast diagnostics over silent exclusions or hidden fallbacks.
- Use default shoreline slope only when the measured slope is unavailable or unreliable, and report that substitution.
- Keep geographic preprocessing independent of artistic color and opacity choices.
- Do not change LandWeaver's `output_buffer`.
- Implement and evaluate one incremental change at a time.
- Exercise negative/error cases, not only successful renders.
- For modified existing source files, use the original basename with an incremented suffix (`_2`, `_3`, etc.). New files use their final intended names.
- Do not generate code until the implementation step is agreed.

---
## 10. Rayshader

Install "R"
launch R
install.packages("rayshader", repos = "https://cloud.r-project.org/")
Install XQuartz for macOS