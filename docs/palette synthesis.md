
## Synthesized Hypsometric Palettes

Our cartographic goal is to create a terrain raster in which elevation and landform structure remain the dominant
visual signals, while environmental variation keeps the map from looking like a conventional artificial elevation tint.

A simple hypsometric map applies one color progression to elevation everywhere. This is useful when elevation is the 
key goal, but it is also significantly different from the natural world.

### Environmental Drivers

Elevation is the required structural driver of a hypsometric map. This synthesis adds  two continuous environmental
dimensions:

```text
moisture:     humid ↔ arid
vegetation:   base  ↔ vegetated
````

These drivers describe two different kinds of variation that elevation alone cannot represent. Moisture changes the
broad regional character of the terrain, while vegetation changes its local surface expression.

Together they form a compact three-dimensional model:

```text
elevation × moisture × vegetation
```

This is intentionally simpler than attempting to model every environmental variable independently. Many landscape
differences can be expressed through these three continuous dimensions, while surfaces that do not fit the model well
— such as water, glaciers, volcanic terrain, exposed rock, and playa — can be handled separately as categorical themes.

### Why Four Palettes?

The two environmental dimensions define four endpoint conditions:

```text
Humid Base
Humid Vegetation
Arid Base
Arid Vegetation
```

All four palettes share the same elevation structure. A precipitation raster controls the humid-to-arid blend, while
a vegetation raster controls the base-to-vegetation blend.

Because both drivers are continuous, pixels are not assigned to discrete biome classes. Instead, color is interpolated
within a continuous environmental color space. This preserves the common hypsometric structure while allowing humid
mountains, dry plateaus, forested slopes, and exposed terrain to differ naturally.

Elevation therefore remains the primary organizing signal; moisture supplies broad regional variation; vegetation adds
a smaller local modulation. The user can independently control the strength of the moisture and vegetation effects,
allowing the result to range from strongly hypsometric to more naturalistic.

The intended result sits between a conventional elevation tint and aerial imagery: elevation remains consistent and
legible across the map, but coloration varies enough with environmental conditions to reflect geographic character.

### Why Not Just Use Aerial Imagery?

Aerial imagery records everything visible at the surface, including roads, buildings, agricultural patterns, seasonal
conditions, shadows, and other artifacts that may be undesirable in a terrain map.

A synthesized raster instead uses selected geographic signals. It preserves a consistent hypsometric backbone, excludes
unwanted man-made detail, and gives the renderer direct control over color, environmental variation, and shading.

### Why Synthesize the Palettes Mathematically?

The four palettes are intended to be different expressions of one terrain color model, not four independently designed
ramps.

Hand-authoring them separately can introduce inconsistencies in hue progression, saturation, brightness, elevation
turning points, or the relative difference between base and vegetated terrain. A mathematical model makes those
relationships explicit and repeatable.

Elevation defines the common hypsometric progression. Moisture distinguishes the humid and arid families, while
vegetation applies a controlled transformation within each family. The same elevation therefore retains a consistent
perceptual role across all four palettes even when its final RGB value changes.

The goal is not merely to automate palette creation. It is to define a **single cartographic color model** from which
the entire coordinated palette family is derived.

### Why Only Two Hand-Selected Colors?

The model requires only two artistic inputs:

```text
Humid vegetation root color
Arid vegetation root color
```

Each represents one climatic endpoint at the palette's root elevation.

From those two colors, elevation-dependent HSV curves generate the complete humid and arid vegetation palettes. The
corresponding base palettes are then derived through controlled HSV transformations.

Two root colors are sufficient because humid and arid terrain are the two independently styled climatic endpoints.
Both are needed because there is no inherent mathematical relationship between them.

The resulting system is therefore:

```text
2 handcrafted root colors
        ↓
2 elevation-derived vegetation palettes
        ↓
2 mathematically derived base palettes
        ↓
4 coordinated palettes
        ↓
continuous moisture × vegetation blending
```

The two root colors remain the only intentionally handcrafted color choices. Everything else is derived from the same
terrain logic.

## Root Elevation

**Root elevation** is the elevation at which the hypsometric palette reaches its maximum visual weight: its darkest and 
most saturated color. It serves as the pivot between the lower-elevation and high-elevation portions of the palette.

Below the root elevation, colors become progressively lighter, warmer, and less saturated toward the lowlands. Above 
the root elevation, the progression reverses: colors again become brighter and less saturated, producing a lighter 
alpine character rather than allowing high terrain to become increasingly dark and chromatically heavy.

This reversal has an important cartographic purpose. Broad lowlands, basins, and plateaus should remain visually 
subordinate to the mountain systems rising above them, while very high terrain should read as elevated and exposed 
rather than simply darker. The root therefore belongs near the upper shoulder of the region's broad background elevation.

The lower-elevation progression should also be nonlinear. There is relatively little cartographic value in spending 
large amounts of HSV range distinguishing very low elevations from one another. More of the available color contrast 
should instead be concentrated toward the transition between broad elevated surfaces and mountain terrain. This helps 
regions such as the Snake River Plain or Colorado Plateau remain visually distinct from the ranges rising around them.

### Estimating Root Elevation

For the US West, the existing hand-tuned palette uses a root elevation of approximately **1900 m**.

To test whether this value has a reproducible basis, a broad interior-US-West DEM was aggressively reduced using `gdalwarp` with `average` resampling to approximately 100×100 cells:

```bash
gdalwarp \
  -r average \
  -ts 100 100 \
  input.vrt \
  coarse_west.tif
```

The coarse raster was then summarized with:

```bash
gdalinfo -stats coarse_west.tif
```

This produced approximately:

```text
Mean elevation:      1448 m
Standard deviation:   699 m
```

As an initial, unverified model, root elevation can therefore be expressed as:

```text
root_elevation = mean_elevation + k × elevation_stddev
```

The existing hand-tuned value corresponds closely to:

```text
1448 + 0.65 × 699 ≈ 1902 m
```

This suggests an initial value of:

```text
k ≈ 0.65
```

The result is encouraging, but `0.65` should be treated as an empirical hypothesis rather than a universal constant. 
The same procedure should be tested on regions with very different elevation distributions, particularly Western Europe 
and Australia.

## Elevation Color Model

The two vegetation palettes are generated first, each from its own root color.

For elevations below the root:

```text
Hue        → shifts progressively warmer toward low elevations
Saturation → decreases away from the root
Value      → increases away from the root
```

For elevations above the root:

```text
Hue        → changes only modestly
Saturation → decreases substantially
Value      → increases
```

The elevation response should not be linear. Normalized distance from the root should instead be passed through separate easing functions for the lower and upper portions of the palette:

```python
below = clamp((root - elevation) / root, 0, 1)
above = clamp((elevation - root) / root, 0, 1)

low_effect = easing_low(below)
high_effect = easing_high(above)
```

The lower-elevation easing should suppress color change through the broad lowlands and concentrate more of the available 
HSV variation as elevation approaches the root.

The high-elevation easing serves a different purpose: it should smoothly fade the palette toward brighter, less 
saturated alpine colors.

Conceptually, the humid vegetation palette becomes:

```text
H_hv(e) = H_humid_root + elevation-dependent hue shift
S_hv(e) = S_humid_root - elevation-dependent desaturation
V_hv(e) = V_humid_root + elevation-dependent brightening
```

The arid vegetation palette follows the same overall elevation logic but begins from the independently selected arid 
root color.

## Vegetation Modulation

Vegetation is intentionally subordinate to hypsometry.

The map should first communicate:

```text
lowland
plateau
mountain
alpine terrain
```

and only secondarily:

```text
open terrain
vegetated terrain
```

If the base and vegetation palettes diverge too strongly, canopy cover becomes the dominant visual signal and 
interferes with the perception of elevation and landform structure.

### Humid Terrain

In humid regions, the difference between vegetation and base should remain small but clearly perceptible.

The humid base palette is therefore derived as a restrained HSV transform of the humid vegetation palette:

```text
Humid Base = small HSV transform of Humid Vegetation
```

Hue, saturation, and value differences should remain smaller than the elevation-driven variation.

### Arid Terrain

Arid regions require somewhat greater separation between base and vegetation.

Closely spaced ochre, tan, and olive colors can otherwise collapse into muddy mid-range tones, especially across 
plateaus and lower mountain slopes.

The arid base palette therefore uses a stronger transform:

```text
Arid Base = stronger HSV transform of Arid Vegetation
```

The transform can include:

```text
stronger brightening
moderate warming
mild desaturation
```

with the effect concentrated primarily through low and middle elevations.

## Palette Synthesis Hierarchy

The complete synthesis model is:

```text
                 Humid root color
                        │
                elevation HSV model
                        │
               Humid Vegetation
                        │
              subtle base transform
                        │
                   Humid Base


                  Arid root color
                        │
                elevation HSV model
                        │
                Arid Vegetation
                        │
              stronger base transform
                        │
                    Arid Base
```

The four resulting palettes are then cross-blended using the precipitation and vegetation driver rasters.

## Fitting the Model

The existing hand-tuned palette should be treated as the reference dataset for determining the actual easing curves and transform magnitudes.

The goal is not to replace the successful hand tuning with mathematically elegant but visually inferior curves. Instead, the current palette should be converted to HSV and used to fit smooth functions subject to cartographic constraints:

```text
root elevation is the saturation/value turning point
saturation and value behave monotonically on each side of the root
low-elevation response is nonlinear
high elevations brighten and desaturate
humid base/vegetation separation remains subtle
arid base/vegetation separation is stronger
```

Small irregularities in the handcrafted palettes can be smoothed where they appear accidental, but the rendered result should remain extremely close to the existing map.

The objective is:

> Generate four smooth, internally consistent hypsometric palettes from two root colors while remaining visually almost indistinguishable from the existing hand-tuned palettes.

That preserves the cartographic decisions that already work while turning the palette system into a fully procedural component of the raster pipeline.
