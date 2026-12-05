# LandWeaver — Lake Rendering High-Level Design

## 1. Goal

Render natural looking lakes using LandWeaver's render/preview loop while keeping synthetic 
bathymetry in the LiteBuild preprocessing pipeline using LandWeaver's established 
**factor → surface → compositing operation** architecture.

The  arrangement must allow color, opacity, response curves, and eventually noise to be adjusted through the 
standard LandWeaver configuration and evaluated using the existing preview mechanism, without rerunning an 
external water-rendering pipeline.

The  target is a depth-based appearance, including a transparent shallow-water 
transition. 

## 2. Architectural rules

Changes are prioritized in this order:

1. **Reuse existing operations** and infrastructure.
2. **Add generic capabilities** useful beyond water, such as gamma shaping for `mapped_signal`.
3. **Introduce lake-specific operations only if** a needed behavior cannot be expressed cleanly with reusable 
factors, RGB surfaces, and compositing operations.

Preserve the contracts:

- Input raster sources provide `data_2d` and `masks_2d`.
- Factors are single-channel spatial signals; normalized blending factors are in [0, 1].
- Surfaces are RGB, not RGBA.
- Compositing operations combine surfaces and factors into RGB buffers.
- Preview and full render use the same tile-processing logic.

No explicit shoreline-distance or neighborhood processing is required for the first version.

## 3. Responsibility boundaries

### LiteBuild: preprocess geographic data

Retain OSM water extraction, shoreline-slope processing, and generation of the synthetic water-depth GeoTIFF.

The depth raster is a geographic measurement product:

- Single-band Float32, depths in meters.
- Valid pixels represent water, including **0 m depth**.
- NoData represents **no water**.
- Spatially aligned with LandWeaver's raster inputs using the existing source-alignment conventions.
- No encoded RGB, transparency, palette, or cartographic noise.

### LandWeaver: render the data

Read depth as an ordinary raster source, generate depth-related factors, synthesize an RGB water surface, and 
overlay it using an opacity factor. The water treatment executes inside normal full and preview renders.

## 4. Initial processing design

```text
                           Synthetic lake depth
                           (Float32 + validity mask)
                                      |
                       +--------------+--------------+
                       |                             |
                Depth/color factor              Opacity factor
                mapped_signal                   mapped_signal
                zero_at = 0                     zero_at < 0
                full_at = color depth           full_at = opacity depth
                gamma = color gamma             gamma = opacity gamma
                       |                             |
                Existing RGB ramp                     |
                       |                             |
                RGB water surface                     |
                       +--------------+--------------+
                                      |
                       Existing alpha_over operation
                                      |
                         Current RGB terrain buffer
                                      |
                              Final RGB tile
```

### 4.1 Color factor

Use the existing `mapped_signal` factor to normalize depth over a configured interval; generate the water surface 
with the existing `ramp` surface provider and a water-specific color-ramp *configuration*, not a new provider.

In the first implementation, `zero_at: 0` and `full_at: <depth>` give a 0–1 color coordinate.

### 4.2 Opacity factor

Use a **second, independently configured `mapped_signal`** for opacity.

Set `zero_at` below zero to give valid 0 m water a nonzero factor. Set `default_fill: 0` so NoData produces zero 
opacity. The existing `alpha_over` composites the water RGB surface over the current map.

This avoids introducing a special `lake_opacity` factor at the outset.

**Important:** This `zero_at` approach makes the minimum alpha an *emergent result* of zero/full thresholds and 
gamma. It does not independently specify arbitrary `alpha_0` and `alpha_deep` endpoints. An explicit endpoint 
mapping is only warranted if real-world tuning demonstrates that this constraint matters.

### 4.3 Separate color and opacity curves

The color and opacity signals are intentionally independent. They may use distinct zero/full thresholds and gamma 
values, allowing light-colored shallows to coexist with relatively rapid opacity buildup (or vice versa).

### 4.4 Compositing

Use the existing `alpha_over` operation, which is currently equivalent to `blend_overlay` and performs per-pixel 
RGB interpolation. No intermediate RGBA buffer or new `lake_render` composite is necessary.

## 5. Generic enhancement: gamma for `mapped_signal`

Add an optional `gamma` parameter to `mapped_signal`, defaulting to `1.0`, preserving existing configurations.

Apply it to the normalized signal **before the source validity mask is applied**:

```
t = clip((x - zero_at) / (full_at - zero_at), 0, 1)
t = t ** gamma
result = lerp(default_fill, t, validity_mask)
```

Requirements:

- `gamma` must be finite and strictly positive.
- `gamma = 1.0` retains the existing linear mapping.
- `zero_at` and `full_at` continue to determine the normalized measurement interval.
- `default_fill` remains the result for NoData pixels.
- Gamma does not alter source validity or turn NoData into shallow water.
- The enhancement is general-purpose and documented alongside the other `mapped_signal` parameters.

Existing optional `refine_signal` behavior must be reviewed so gamma does not accidentally apply twice when 
refinement is enabled.

## 6. Source validity and NoData

**Invariant: NoData depth must never introduce water, while valid 0 m depth may introduce visible water.**

- Use the existing raster validity mask, not a depth-value comparison such as `depth > 0`.
- Set opacity factor `default_fill: 0`.
- Color values for NoData pixels do not matter because final water opacity must be zero there.
- Ensure validity masks are correctly carried through the tile reader and `mapped_signal`; the `ramp` provider 
does not need NoData awareness.
- The source must have an unambiguous NoData/mask representation. In particular, valid 0 m depths cannot share an 
indistinguishable NoData sentinel.
- Output must be identical to input terrain for tiles with no valid depth pixels.

## 7. Noise and surface modifiers

The first implementation needs **no new noise mechanism**.

Later enhancements should reuse LandWeaver's deterministic noise profiles and tile-consistent sampling:

- RGB surface modulation can use the existing surface modifier mechanism, including `color_mottle`.
- Opacity modulation belongs in the **factor** path, not in RGB surface modifiers.
- The current `mapped_signal` refinement is gated by the global `refine_signal` switch; that is not yet an 
independently configured, always-on factor-modifier pipeline. Evaluate a **generic factor-shaping/noise 
capability** before adding lake-specific noise.
- Noise must be masked or gated to preserve zero opacity outside water, including near shorelines.
- No coordinate-dependent lake selection, feature-name special cases, or new random-seed mechanism.

## 8. Future classification: saline lakes

Saline styling should be driven by geographic attributes such as OSM `salt=yes`, not by named lake or location.

That likely requires preprocessing to preserve a classification signal or companion raster: the current 
single-channel depth raster does not carry salinity attributes.

Design later, after the basic depth-rendering path is working. Prefer an existing category/theme mask plus 
appropriate factors and ramps over a dedicated salt-lake renderer.

## 9. Integration boundaries

### Expected reuse without implementation changes

- `CompositingEngine.run_pipeline`
- `CompositingLibrary.alpha_over`
- `SurfaceLibrary.ramp`
- `SurfaceEngine` RGB contract
- `FactorEngine` factor generation contract
- `render_task` tile lifecycle and preview/full shared processing
- Existing noise infrastructure, when needed later

### Expected source change

- `factor_library.py`: optional generic gamma shaping in `mapped_signal`.

### Configuration/integration work requiring inspection

- Declare synthetic depth as a standard render source.
- Declare two factor specs, the water RGB ramp surface, and the `alpha_over` pipeline step.
- Verify required-resource discovery, source masks, dependency ordering, and config/schema declarations.
- Confirm the water op runs after the base terrain color and shading treatments intended to appear beneath it.
- Retire the post-render RGBA water overlay from the LiteBuild workflow **only after** the new render path passes 
comparison tests.

The uploaded modules establish the render-stage contracts, but not every upstream resource-resolution or YAML schema 
detail. Those must be inspected before implementation.

## 10. Performance and preview requirements

Do not add a separate preview renderer or tile loop. Existing preview tile selection and full rendering must 
execute the same factor, surface, and composite implementations.

Performance acceptance:

- Water operations read only data for tiles selected by the existing render path.
- Tiles without water make no visible change and avoid unnecessary work where practical.
- Any extra per-tile work remains lightweight NumPy array math.
- No new neighborhood/halo calculations, raster reprojections, or external render commands during preview.
- Aim to preserve the current approximately two-second preview experience; measure rather than assume.

## 11. Validation

1. **NoData:** No valid water pixels means output terrain is unchanged.
2. **Zero depth:** A valid depth of 0 m produces the configured nonzero shallow-water opacity.
3. **Depth progression:** Opacity and color increase or decrease monotonically as defined by their separate curves.
4. **Gamma:** `1.0` matches the previous linear factor; values above/below 1 reshape the curve predictably.
5. **Separate factors:** Changing opacity parameters does not change water RGB; changing the color ramp does 
not change opacity.
6. **Tile boundaries:** Neighboring tiles produce no seams or changes attributable to tile placement.
7. **Preview parity:** Preview and full render agree for the same cells and configuration, subject to existing 
resolution/read differences.
8. **Reference appearance:** Compare the new path against the existing Hydro-Render + alpha-overlay baseline, 
allowing for expected rounding differences and **intentional removal of fixed-pixel edge feathering**.
9. **Regression:** Existing non-water render outputs remain unchanged when water rendering is disabled.
10. **Missing inputs:** Invalid or missing required depth sources fail with actionable existing-style diagnostics; 
an explicitly empty/NoData depth raster is valid.

## 12. Delivery phases

**Phase 1 — Minimal working water**
- Add gamma to `mapped_signal`.
- Integrate depth as an input raster.
- Configure color and opacity factors, RGB ramp, and existing `alpha_over`.
- Compare preview/full output with current water treatment.

**Phase 2 — Tuning and removal of external render**
- Tune shallow/deep colors, thresholds, and gamma using LandWeaver preview.
- Validate a flat saline-basin lake and a steeper freshwater lake.
- Remove the external water RGBA render and post-render overlay from the primary workflow after validation.

**Phase 3 — Optional extensions, explicitly deferred**
- Reusable factor noise shaping for alpha texture.
- Salinity classification and palettes.
- Additional context from mud/wetland categories.
- Lake-specific behavior only if generic composition is demonstrably insufficient.

## 13. Non-goals

- No new `lake_render` operator in Phase 1.
- No new RGBA surface type or change to the final RGB writer.
- No shoreline-distance rings or edge-distance transforms.
- No lake-specific image-generation/noise subsystem.
- No geographic-coordinate-based styling exceptions.
- No refactoring of the general renderer merely to introduce water.

## Decision

**Implement lake rendering as two reusable depth-derived factors, one RGB ramp surface, and the existing
`alpha_over` compositing operation.** The initial reusable code enhancement is optional gamma in `mapped_signal`. 
Preserve the existing rendering contracts and add specialized behavior only when experiments show a real need.
