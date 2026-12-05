# LandWeaver Rendering Configuration

> **Status:** LandWeaver is under active development and is not ready for production use.

## Introduction

The rendering configuration defines the spatial inputs, control signals, visual surfaces, categorical treatments, and procedural texture settings used by LandWeaver.

If you already work with GIS rasters, much of the configuration should feel familiar: source rasters are referenced by name, derived values control spatial behavior, palettes convert numeric values into colors, and additional sections control specialized cartographic treatment.

The LandWeaver-specific concepts that need the most explanation are:

- **Factors** — continuous control signals derived from source rasters.
- **Surfaces** — visual layers that provide appearance, rather than spatial influence.
- **Modifiers** — procedural color variation applied to surfaces.
- **Theme composites and theme factors** — category-specific smoothing and reconstruction of categorical rasters.
- **Noise profiles** — reusable definitions describing the spatial character of procedural variation.
- **Blend editor** — configuration for inspecting and editing a four-palette relationship.

These sections are described in extra detail below because they differ most from conventional GIS workflows.

## Configuration Sections

### files

`files` defines named support files used by the render, such as color-ramp files and QML theme files.

These are different from `sources`. Entries under `files` are reusable configuration assets rather than region-specific georeferenced rasters.

For example, a color-ramp file may be registered here and then referenced by a surface.

### sources

Sources are the input georeferenced rasters used by the render. These may include DEMs, precipitation rasters, 
canopy rasters, slope rasters, hillshades,  categorical theme rasters, etc.

They are region-specific raster files and must use the same coordinate system, dimensions, and extent.

Each source only has a filename suffix. LandWeaver prefixes the selected region name.

For example:

```yaml
sources:
  dem: _DEM.tif
```

For the `Sedona` region, this resolves to:

```text
Sedona_DEM.tif
```

A source is raw spatial data. LandWeaver often does not use a source directly as a blend amount or opacity. 
Instead, a **factor** converts it into a control signal.

### Factors

Factors are spatial control signals derived from sources.

They usually range from `0.0` to `1.0` and describe **where an effect applies** and **how strongly it applies**.
A factor value near `0.0` generally means little or none of the effect. A value near `1.0` generally means the effect 
is at full strength.
This is one of the most important LandWeaver concepts.

A GIS raster normally contains values in physical, percentage, index, or categorical units:

```text
elevation:      meters
precipitation:  mm/year
canopy:         percent
```

Those values are often not directly useful as cartographic blend amounts. A factor converts source values into a 
signal suitable for rendering:

> A factor is a cartographic influence field, not necessarily a scientifically meaningful reclassification of the 
> source raster.

#### mapped_signal

`mapped_signal` is the common operation for converting source values into a continuous influence field.

```text
source raster
    ↓
→ map into 0..1
→ spatially smooth
→ add organic variation
→ reshape the response
→ scale final strength
```

For example, suppose the precipitation source contains annual precipitation in millimeters:

```yaml
precip:
  op: mapped_signal
  sources: [precip]
  params:
    start: 170
    full: 470
````

With a simple linear mapping between `start` and `full`, mapped_signal maps the source range like this:

```text
<= 170 mm/year  → 0.0
   245 mm/year  → 0.25
   320 mm/year  → 0.50
   395 mm/year  → 0.75
>= 470 mm/year  → 1.0
```

If this factor controls a blend from an arid surface to a humid surface, that might mean:

```text
factor 0.0
    → fully arid treatment

factor 0.5
    → roughly equal arid/humid influence

factor 1.0
    → fully humid treatment
```

In this example, choosing `170` means that areas receiving less than about 170 mm of precipitation per year are treated as fully arid for rendering purposes. Depending on the purpose and visual goals of the render, you might instead decide that 110 mm, 200 mm, or some other value should mark the fully arid end of the transition.

These are therefore cartographic thresholds, not scientific classification boundaries.

The exact visual meaning comes from how the factor is used later. `mapped_signal` itself converts physical source values into a normalized control signal. Additional parameters such as `contrast`, `sensitivity`, noise, or blur can further shape that signal.


####  factor parameters

`start`
: Source value where the mapped influence begins.

`full`
: Source value where the mapped influence reaches full strength.

`blur_px`
: Spatially smooths the factor after mapping. This can soften abrupt source boundaries and reduce blockiness or aliasing.

`contrast`
: Makes the transition between weak and strong signal values more or less decisive.

`sensitivity`
: Changes how strongly the factor reacts to the mapped input. This is useful when moderate source values should produce a stronger visual response.

`max_opacity`
: Caps the maximum factor strength below `1.0` when an effect should never become completely dominant.

`preserve_zero`
: Keeps source values of zero anchored at zero so later shaping does not introduce influence into areas intended to remain absent.

These parameters shape the **rendering behavior** of the factor. They do not modify the source raster itself.

#### Noise in factors

A factor can be perturbed with procedural noise:

```yaml
noise_id: broad_smooth
noise_amp: 0.2
```

The purpose is not to simulate measurement uncertainty.

It is a cartographic technique used to prevent broad environmental transitions from following source raster contours or source resolution too mechanically.

For example, a precipitation-derived humid/arid transition may look artificial if it follows a smooth numeric contour exactly. Broad, low-amplitude noise can make the transition irregular while keeping it geographically controlled by precipitation.

`noise_id`
: References a named entry under `noise_profiles`.

`noise_amp`
: Controls how strongly the noise perturbs the factor.

`noise_atten_power`
: Controls how the noise contribution changes across the factor. It is useful when noise should affect transitional values more than stable low or high values.

A useful mental model is:

```text
measured raster
    ↓
environmental tendency
    ↓
cartographic shaping
    ↓
factor
```

The source geography still drives the result, but the factor is deliberately optimized for visual compositing.

#### Raw factors

Not every factor is normalized.

Some values should remain in their original units.

For example:

```yaml
elev_m:
  op: raw_source
  sources: [dem]
```

This preserves elevation in meters so an elevation palette can use real elevation values directly.

That makes these two factors fundamentally different:

```text
elev_m
    raw physical elevation

elev
    normalized 0..1 influence derived from elevation
```

A GIS analyst should therefore check the factor operation before assuming that every factor is a normalized mask.

#### Constrained and shaped factors

Some factors combine a primary signal with another source that limits where the signal is allowed to remain strong. For example, a snow factor can use elevation as its primary signal while slope strips snow from steep terrain.

Other rasters already contain a useful signal but still need controlled shaping for display. Hillshade is a good example: it may need gamma or strength adjustment while protecting deep shadows and bright highlights.

These are still factors because their outputs are spatial fields used to control rendering.

### surfaces

Surfaces are visual layers.

They define **what a location looks like**, while factors define **where or how strongly an effect applies**.

This distinction is central:

```text
factor
    spatial influence

surface
    visual appearance
```

For example:

```text
forest factor
    determines how much vegetation should appear

humid_vegetation surface
    provides the vegetation colors
```

A surface commonly applies a color ramp to a numeric factor:

```yaml
humid_vegetation:
  source: dem
  input_factor: elev_m
  op: ramp
```

`source`
: Identifies the raster associated with the surface.

`input_factor`
: Identifies the values used to look up colors in the ramp.

In this example, `input_factor: elev_m` means that the color ramp is indexed with actual elevation values rather than a normalized `0..1` signal.

This may initially feel unfamiliar because `source` and `input_factor` can refer to the same underlying raster for different reasons:

```text
source: dem
    identifies the underlying spatial source

input_factor: elev_m
    supplies the numeric values used by the surface operation
```

The two concepts are intentionally separate because more complex surface operations may use a source for spatial context while receiving a differently derived factor as their numeric input.

Surfaces can also apply modifiers that alter their colors without changing the underlying geographic meaning.

### modifiers

Modifiers change the appearance of a surface after its base colors have been created.

They are cartographic tools. A modifier does not change the underlying GIS classification or physical raster values; it changes the rendered appearance.

A common modifier is `color_mottle`:

```yaml
arid_vegetation_mod:
  op: color_mottle
  max_rgb_shift: 80.0
  rgb_shift_vector: [1.0, 0.8, 0.2]
  shift_noise_id: fine_broad_clump
```

Conceptually:

```text
base surface color
        +
spatially varying color adjustment
        ↓
modified surface
```

`max_rgb_shift`
: Maximum magnitude of the color variation.

`rgb_shift_vector`
: Relative direction and strength of change in the red, green, and blue channels.

For example, `[1.0, 0.8, 0.2]` means red is affected most strongly, green somewhat less, and blue much less. Negative values move a channel in the opposite direction.

`shift_noise_id`
: Identifies the noise profile controlling where the color change becomes stronger or weaker.

> Modifiers alter symbology, not geography.

They are closer to procedural texture or cartographic surface treatment than to raster analysis.

### theme_composite

`theme_composite` is LandWeaver's mechanism for turning a categorical raster into a more natural-looking categorical layer.

This is significantly different from ordinary categorical interpolation or resampling.

Suppose a categorical source contains discrete classes such as:

```text
water
rock
volcanic
playa
glacier
```

If a coarse categorical raster is simply enlarged to match a higher-resolution DEM, its original cell geometry can become visible as stair-step edges.

A tempting solution would be to blur the category raster. That would be incorrect because category IDs are arbitrary numbers. An interpolated value between two category IDs has no geographic meaning.

LandWeaver therefore does **not** blur the category IDs.

Instead, each category is converted into its own binary mask:

```text
categorical raster
      ↓
water mask
rock mask
volcanic mask
playa mask
glacier mask
```

Each mask becomes an independent continuous influence field. Those fields can be smoothed and shaped differently:

```text
water influence
    modest smoothing

rock influence
    sharp boundary

playa influence
    broad soft boundary
```

After shaping, neighboring category fields may overlap.

LandWeaver resolves that overlap competitively:

```text
for each pixel:
    compare category influence strengths
    select the strongest category
```

The final result is categorical again.

The complete conceptual flow is:

```text
categorical raster
      ↓
one binary mask per category
      ↓
one continuous influence field per category
      ↓
category-specific smoothing and modulation
      ↓
overlapping category signals
      ↓
strongest signal wins
      ↓
categorical output
```

> LandWeaver is smoothing the spatial influence of each category independently, not numerically interpolating categorical IDs.

This allows a coarse categorical raster to be adapted to a finer rendering grid while retaining categorical meaning.

### theme_factors

`theme_factors` controls the influence field and visual treatment for each category used by `theme_composite`.

The major advantage is that different categories can have different boundary behavior. Real-world geographic features do not all have the same kind of edge.

For example:

```yaml
playa:
  blur_px: 40
  noise_amp: 0.8
```

A playa may plausibly transition gradually into surrounding terrain and therefore benefit from a broad, irregular edge.

By contrast:

```yaml
rock:
  blur_px: 0
```

can preserve a much sharper categorical boundary.

This is fundamentally different from applying one smoothing filter to an entire categorical raster.

#### Category influence parameters

`enabled`
: Whether the category participates in the theme composite.

`blur_px`
: Controls how broadly the category influence spreads beyond the original mask before competing with neighboring categories.

`noise_amp`
: Adds irregularity to the influence field so the reconstructed edge does not simply reproduce the source pixel grid.

`contrast`
: Controls how abruptly the category signal changes between weaker and stronger influence.

`noise_id`
: Selects the procedural noise profile used for category influence shaping.

These parameters can affect **which category wins at a location**.

#### Category appearance parameters

Theme categories can also vary their rendered colors:

`max_rgb_shift`
: Maximum amount of procedural color variation.

`rgb_shift_vector`
: Relative RGB direction of that variation.

`shift_noise_id`
: Noise profile controlling where the color variation occurs.

These parameters affect **how the selected category looks**, not which category wins.

It is useful to keep the two processes mentally separate:

```text
CATEGORY GEOMETRY
    blur_px
    noise_amp
    contrast
    noise_id

CATEGORY APPEARANCE
    max_rgb_shift
    rgb_shift_vector
    shift_noise_id
```

A GIS analyst should think of `theme_factors` as a combination of category-specific boundary reconstruction and category-specific cartographic styling, not as a statistical classification or generic raster smoothing filter.

### noise_profiles

`noise_profiles` define reusable spatial noise patterns.

Factors, modifiers, and theme categories reference these profiles using fields such as `noise_id` and `shift_noise_id`.

A profile combines random fields at one or more spatial scales.

For example:

```yaml
broad_smooth:
  sigmas: [40.0, 150.0, 400.0]
  weights: [0.5, 0.3, 0.2]
```

`sigmas`
: Spatial scales of the component fields. Smaller values create finer local variation; larger values create broader regional variation.

`weights`
: Relative contribution of each spatial scale.

A multi-scale profile behaves conceptually like:

```text
fine variation
    +
medium variation
    +
broad variation
    ↓
combined procedural field
```

This is useful because natural terrain and vegetation rarely vary at only one spatial scale.

#### `stretch`

`stretch` makes the generated pattern directional.

For example:

```yaml
stretch: [1.0, 3.0]
```

produces more elongated features than an isotropic `[1.0, 1.0]` pattern.

#### `seed_offset`

`seed_offset` produces a different deterministic noise realization while preserving the project's overall seeded repeatability.

This allows two effects to use similar spatial scales without producing exactly the same pattern.

#### How most users should approach noise profiles

Most GIS users do not need to understand or tune `sigmas`, `weights`, and `stretch` immediately.

The intended first-level interface is the profile name and description:

```yaml
noise_id: broad_smooth
```

can initially be read as:

> Use the reusable broad, smooth spatial variation preset.

The numeric parameters are advanced controls for users who want to design new procedural textures.

## Directory Structure

When LandWeaver is first run it will create the following directory structure:

```text
Project Folder
├── config
│   ├── render.yml
│   └── files referenced by the `files` section, including color ramp palettes
└── build
    └── one folder per region containing the source rasters
```
