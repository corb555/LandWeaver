# LandWeaver Terrain Lighting System — High-Level Specification

## 1. Purpose

LandWeaver shall provide a native terrain-lighting system for generating high-quality continuous shading factors 
directly from a DEM by producing physically inspired lighting with configurable cartographic relief enhancement.

The system is intended to replace conventional single-pass hillshade as the primary terrain-lighting source 
used by the LandWeaver render pipeline.

Its goals are:

* improve geographic readability;
* preserve subtle relief in relatively flat terrain;
* avoid overdriving steep mountainous terrain;
* provide more natural large-scale terrain illumination;
* support cast shadows and ambient terrain shading;
* remain configurable rather than hard-code a single visual style;
* process very large DEMs using bounded-memory windowed reads;
* produce a continuous factor that can participate in the existing LandWeaver factor/compositing pipeline.

The lighting system is not intended to produce a finished RGB image. It produces one or more continuous shading 
factors that LandWeaver applies during rendering.

---

## 2. Design Philosophy

Terrain lighting and terrain coloring are separate concerns.

LandWeaver palettes and theme composites determine the visual character and surface color of the landscape. 
The terrain-lighting system determines how terrain form modifies those colors.

The lighting system shall favor **cartographic geographic readability** over strict physical simulation.

Physically plausible lighting may be used where useful, but the system must also support deliberate terrain 
exaggeration so that:

* mountain masses remain clearly defined;
* valleys and ridges retain depth;
* low-relief terrain does not become visually flat;
* small hills, benches, and undulations remain visible;
* steep terrain does not become excessively harsh or contrasty.

The system shall therefore support both realistic illumination and configurable relief emphasis.

---

## 3. Pipeline Role

Terrain lighting shall run within the LandWeaver factor pipeline.

Conceptually:

```text
DEM
 ↓
terrain analysis
 ↓
terrain lighting
 ↓
relief emphasis
 ↓
continuous lighting factor
 ↓
LandWeaver shaping/compositing
```

The final result shall be a normalized floating-point factor suitable for use by existing LandWeaver shaping operations.

The lighting system shall not require an intermediate rendered hillshade TIFF during normal LandWeaver rendering.

---

## 4. Major Components

The system shall be composed of independent lighting components that may be enabled, disabled, and tuned separately.

### 4.1 Direct Surface Lighting

Direct lighting shall calculate terrain illumination from local surface orientation and a configured light direction.

Inputs include:

* DEM;
* raster cell size;
* light azimuth;
* light altitude.

The implementation shall derive terrain surface normals and calculate directional illumination from those normals.

Direct lighting provides the basic slope-facing-light / slope-facing-away-from-light signal traditionally supplied 
by hillshade.

This component should remain relatively restrained because additional terrain structure will be supplied by the 
other lighting components.

---

### 4.2 Multi-Scale Relief Lighting

The system shall support terrain lighting at multiple spatial scales.

A single DEM gradient cannot simultaneously represent large mountain masses and small local landforms well. 
LandWeaver shall therefore support lighting derived from multiple DEM scales.

Typical conceptual scales include:

* **fine** — small ridges, gullies, and surface detail;
* **medium** — hills, canyon walls, and local terrain structure;
* **broad** — mountain masses, basins, and major geographic form.

The individual scales shall be blended into a composite terrain-lighting signal.

The number of scales, scale sizes, and relative influence should be configurable.

The system shall not assume that fine-scale lighting should always receive the strongest weighting.

---

### 4.3 Cast Shadows

The system may calculate terrain cast shadows based on the configured light direction.

Unlike conventional local hillshade, cast-shadow calculation shall account for terrain located some distance 
from the current pixel.

For each location, the implementation shall determine whether intervening terrain blocks the configured light source.

The implementation should use a horizon or directional terrain-occlusion calculation rather than a simple wrapped 
array shift.

Configuration should include:

* enabled/disabled;
* maximum search distance;
* shadow strength;
* shadow-edge softness.

Cast shadows shall be treated as a modulation of direct illumination rather than as an independent black overlay.

Shadowed terrain shall retain ambient illumination.

---

### 4.4 Ambient / Sky-View Shading

The system may calculate an ambient terrain-lighting component representing how exposed a location is to the 
surrounding sky.

Deep valleys, narrow canyons, cliff bases, and enclosed terrain should receive less ambient illumination than 
exposed slopes and ridges.

This may be approximated using terrain horizon measurements in several directions.

The implementation need not perform physically exact ambient occlusion.

Its purpose is to add low-frequency depth and geographic structure without creating excessively dark terrain.

Configuration should include:

* enabled/disabled;
* number of sampled directions or quality level;
* search distance or scale;
* strength;
* minimum ambient illumination.

---

## 5. Adaptive Relief Emphasis

Adaptive relief emphasis is a core feature of the LandWeaver lighting system.

It generalizes the existing LandWeaver technique of blending two hillshades using slope:

* high relief gain in relatively flat terrain;
* lower relief gain in steep terrain.

The purpose is to preserve subtle geography without excessively exaggerating already dramatic terrain.

### 5.1 Control Signal

Slope shall be the default terrain metric used to control adaptive relief emphasis.

The system may eventually support other terrain metrics, but they are not required for the initial implementation.

### 5.2 Flat and Steep Gain

The system shall support at least two configurable terrain gains:

* **flat gain** — stronger relief exaggeration for low-slope terrain;
* **steep gain** — more restrained exaggeration for steep terrain.

The transition between them shall be continuous.

Conceptually:

```text
low slope   → flat gain
high slope  → steep gain
```

### 5.3 Transition

The user shall be able to configure the slope range over which the gain transition occurs.

For example:

```text
0–5°      → predominantly flat gain
5–25°     → blended gain
25°+      → predominantly steep gain
```

The system should use a smooth transition curve rather than a hard cutoff.

The exact slope thresholds shall be configuration values rather than constants embedded in the implementation.

---

## 6. Low-Relief Geographic Enhancement

The system shall explicitly support enhancing subtle landforms in relatively flat terrain.

This is distinct from merely increasing overall image contrast.

Examples include:

* isolated hills;
* low ridges;
* mesas and benches;
* shallow drainage networks;
* rolling plains;
* subtle volcanic or erosional forms.

The implementation may achieve this through the adaptive gain system, multi-scale relief lighting, or a 
dedicated low-relief detail component.

The user should be able to strengthen this behavior without proportionally increasing shading in steep mountain terrain.

---

## 7. Separation of Lighting and Emphasis

The system shall conceptually distinguish:

### Terrain Lighting

Describes illumination:

* direct light;
* cast shadows;
* ambient illumination;
* sky exposure.

### Relief Emphasis

Describes how strongly terrain geometry is represented:

* vertical or gradient gain;
* slope-adaptive exaggeration;
* fine/medium/broad scale weighting;
* low-relief enhancement.

This separation allows LandWeaver to create lighting that is geographically expressive without requiring physically 
unrealistic light sources.

---

## 8. Large Raster Processing

Input DEMs may be very large, including multi-gigabyte rasters. The lighting implementation shall therefore use 
bounded-memory windowed processing rather than loading an entire DEM into memory.

Rasterio shall be used to read logical processing windows from the source DEM.

### 8.1 Processing Windows

Lighting shall operate on logical output tiles rather than relying directly on the source GeoTIFF block size.

A processing tile may be substantially larger than the dataset's physical storage block size so that the cost 
of padding is small relative to useful output.

Typical processing windows may be on the order of:

```text
2048 × 2048
4096 × 4096
```

The final tile size may be selected based on:

* available memory;
* enabled lighting components;
* required context radius;
* DEM resolution;
* observed performance.

Rasterio may internally read multiple source blocks to satisfy each processing-window request.

### 8.2 Padded Tile Reads

Lighting calculations that depend on neighboring terrain shall read a padded window around each output tile.

Conceptually:

```text
        padded read window
┌─────────────────────────────┐
│            halo             │
│    ┌───────────────────┐    │
│    │   output window   │    │
│    │                   │    │
│    └───────────────────┘    │
│                             │
└─────────────────────────────┘
```

The lighting operation shall:

1. determine the context required by the enabled lighting components;
2. expand the output window by that amount;
3. read the expanded window through Rasterio;
4. perform lighting calculations over the padded array;
5. discard the padding;
6. write only the requested output window.

This ensures that tile boundaries do not produce lighting seams.

### 8.3 Component Context Requirements

Each lighting component shall define the terrain context it requires.

Examples include:

* local normals — approximately one or a few cells;
* Gaussian or multi-scale filtering — several filter radii;
* medium-scale relief — tens of cells;
* broad-scale relief — potentially hundreds of cells;
* sky-view calculations — based on configured terrain-search distance;
* cast shadows — based on configured maximum shadow distance.

The lighting system shall calculate the overall required padding from the maximum context required by all enabled components.

Conceptually:

```text
required_padding =
    max(
        normal_context,
        relief_context,
        sky_view_context,
        cast_shadow_context
    )
```

Context should preferably be represented in real-world units where appropriate and converted to pixels from 
the DEM resolution.

### 8.4 Filter Padding

For convolution and Gaussian-based operations, padding shall be large enough that the center output region is 
not materially affected by the tile boundary.

For example, Gaussian filtering may require several standard deviations of surrounding data.

The exact padding rule shall be owned by the component rather than duplicated by the caller.

---

## 9. Multi-Resolution Processing

Large-distance lighting effects need not necessarily operate at native DEM resolution.

The lighting system may derive lower-resolution terrain representations for components whose relevant spatial 
scale is much larger than one source pixel.

For example:

```text
native resolution    → fine normals and local relief
1/2 or 1/4 scale     → medium relief and sky view
1/4 or 1/8 scale     → broad relief and long-distance horizons
```

Lower-resolution processing may substantially improve performance for:

* broad-scale terrain lighting;
* long-distance cast shadows;
* sky-view calculations;
* directional horizon calculations.

Derived low-resolution factors may be resampled back to the native working tile before final compositing.

Downsampling shall be used only where it preserves the geographic structure relevant to the lighting component.

---

## 10. Raster Boundary Behavior

Internal processing-tile boundaries and source-raster boundaries shall be treated as separate cases.

### 10.1 Internal Tile Boundaries

Internal tile-boundary effects are considered solvable.

The padded-window mechanism shall provide sufficient neighboring terrain so that lighting written for the center 
output window is equivalent, within the configured algorithmic limits, to processing the same area as part 
of a larger raster.

Internal processing seams are not acceptable output behavior.

### 10.2 Source Raster Boundaries

Source-raster boundaries are fundamentally different.

Lighting operations such as:

* cast shadows;
* horizon calculations;
* sky-view estimation;
* broad filtering;

may require terrain beyond the supplied DEM extent.

Where that terrain is unavailable, LandWeaver shall not invent or synthesize additional terrain.

Directional traversal shall terminate at the available DEM boundary.

As a result, terrain near the outer edge of the DEM may have incomplete lighting context.

This is an expected limitation rather than an algorithmic error.

### 10.3 Valid Interior Margin

Lighting components that depend on distant terrain shall expose a finite context radius.

LandWeaver shall identify the maximum context distance required by the current lighting configuration.

For example:

```text
maximum terrain context distance: 12 km
```

The lighting result is fully supported only within the DEM extent inset by that distance.

Conceptually:

```text
┌──────────────────────────────────────┐
│      incomplete context margin       │
│   ┌──────────────────────────────┐   │
│   │                              │   │
│   │   fully supported lighting   │   │
│   │                              │   │
│   └──────────────────────────────┘   │
│      incomplete context margin       │
└──────────────────────────────────────┘
```

LandWeaver shall document or report this margin rather than conceal it.

Because the source DEM extent is user controllable, workflows that require complete shading over a target 
region should provide sufficient DEM coverage beyond that region.

### 10.4 User-Controlled DEM Extent

The expected workflow is:

```text
desired final render extent
        +
required lighting context margin
        =
minimum recommended DEM extent
```

The user may therefore:

* provide a larger DEM;
* accept incomplete lighting near the source boundary;
* crop the output;
* suppress the boundary using an existing vignette or similar edge treatment.

LandWeaver does not need to solve missing terrain beyond a deliberately selected source extent.

### 10.5 Reporting

Where practical, the lighting system should report the configured context requirement in both pixels 
and real-world distance.

For example:

```text
Terrain lighting context:
    cast shadow: 20.0 km
    sky view:     5.0 km
    broad relief: 1.5 km

Required DEM margin: 20.0 km
```

This makes the boundary limitation explicit and allows the user to choose an appropriate source extent.

---

## 11. Configuration

The system shall be fully configuration driven.

No particular sun angle, relief gain, slope threshold, spatial scale, context distance, or shadow 
distance shall be hard-coded as the LandWeaver visual style.

A configuration may conceptually resemble:

```yaml
terrain_lighting:
  enabled: true

  light:
    azimuth: 225
    altitude: 35

  direct:
    enabled: true
    intensity: 1.0

  relief:
    scales:
      fine:
        enabled: true
        radius: 2
        weight: 0.20

      medium:
        enabled: true
        radius: 15
        weight: 0.50

      broad:
        enabled: true
        radius: 75
        weight: 0.30

  emphasis:
    enabled: true
    metric: slope
    flat_gain: 6.0
    steep_gain: 2.0
    transition_start: 5.0
    transition_end: 25.0

  shadows:
    enabled: true
    max_distance_m: 20000
    strength: 0.8
    softness: 1.5

  ambient:
    enabled: true
    max_distance_m: 5000
    strength: 0.35
    minimum: 0.35
```

The exact schema and parameter names may evolve during implementation.

The important requirement is that each major behavior remain independently configurable.

---

## 12. Output

The primary output shall be a floating-point terrain-lighting factor.

The factor shall:

* preserve sufficient precision for subsequent LandWeaver shaping;
* have deterministic output for identical DEM and configuration inputs;
* be suitable for caching using the existing factor caching system;
* avoid baking in palette or RGB assumptions;
* use a documented neutral/reference value appropriate for LandWeaver shaping.

The output should preferably be normalized around a neutral value such as `1.0`, where:

* values below `1.0` darken the rendered surface;
* values above `1.0` brighten the rendered surface.

Normalization shall avoid allowing extreme terrain values to dominate the overall image.

---

## 13. Performance and Memory

The system shall be designed to operate on multi-gigabyte DEMs without requiring memory proportional 
to full raster size.

Memory consumption should be bounded primarily by:

```text
processing tile
+
required padding
+
temporary lighting arrays
```

The implementation should avoid retaining unnecessary full-resolution intermediate arrays simultaneously.

Expected implementation tools include:

* NumPy for array operations and compositing;
* SciPy for filtering and multi-scale DEM generation;
* Rasterio for bounded windowed raster access;
* optionally Numba for directional horizon or terrain traversal where vectorized NumPy becomes inefficient.

Expensive intermediate results should be cacheable where useful.

Candidate reusable intermediates include:

* slope;
* filtered DEM scales;
* terrain normals;
* reduced-resolution DEMs;
* directional horizon data;
* sky-view factors.

---

## 14. Preview and Full Rendering

The lighting algorithm shall behave consistently between preview and full renders.

Preview rendering must not use a fundamentally different illumination model.

Where terrain outside the preview bounds is required for:

* filtering;
* broad-scale relief;
* horizon calculation;
* cast shadows;
* sky-view calculations;

the lighting operation shall read sufficient context from the source DEM rather than treating the preview bounds 
as terrain boundaries.

Only the actual source DEM boundary shall limit available terrain context.

This prevents preview tiles from acquiring artificial lighting edges.

---

## 15. Initial Implementation Scope

The first implementation should prioritize the components most likely to improve LandWeaver output while 
keeping the subsystem understandable.

Recommended initial scope:

1. Rasterio windowed processing with component-driven padding;
2. direct normal-based illumination;
3. multi-scale relief lighting;
4. slope-adaptive flat/steep gain;
5. smooth slope-based gain transition;
6. normalized floating-point factor output;
7. reporting of required DEM context margin.

This first version should reproduce or improve upon the current dual-gain `z=2` / `z=6` slope-blended hillshade behavior.

Once that baseline is working and visually validated, add:

8. terrain cast shadows;
9. sky-view / ambient terrain shading;
10. lower-resolution processing for long-distance terrain effects where beneficial.

This allows each visual improvement to be evaluated independently instead of introducing all lighting 
behaviors simultaneously.

---

## 16. Success Criteria

The new terrain-lighting system is successful if it can produce LandWeaver renders where:

* steep mountain terrain remains dimensional without becoming excessively harsh;
* broad mountain masses are more apparent than with conventional single-scale hillshade;
* subtle hills and landforms remain visible in low-relief terrain;
* valleys and canyons retain depth;
* lighting integrates naturally with existing palette blends and theme composites;
* the system can reproduce the intent of the current slope-blended dual-gain hillshade;
* multi-gigabyte DEMs can be processed using bounded memory;
* internal processing tiles do not create visible seams;
* terrain-context requirements are measurable and reported;
* the user can supply sufficient DEM margin for complete lighting over the desired output extent;
* the visual style can be substantially changed through configuration without code changes;
* the resulting factor remains compatible with the existing LandWeaver rendering architecture.

The system should ultimately make terrain structure feel like an integral part of LandWeaver's compositing model 
rather than a conventional hillshade placed beneath it.
