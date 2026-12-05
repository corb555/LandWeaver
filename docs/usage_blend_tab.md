
# Blend Tab

## Purpose

The **Blend** tab is used to edit and visualize four related color palettes that are combined using two 
independent blend factors.

Blended palettes are very useful when a single elevation derived color ramp is not enough to describe terrain naturally. 
For example, you might want to vary terrain 
color based on moisture and vegetation in addition to elevation:

```text
                    Vegetation
              Base              Vegetation

Humid      humid_base         humid_vegetation
Arid       arid_base          arid_vegetation
```

LandWeaver can continuously blend between these four palettes using two normalized factors.
> Note: the  palettes and  blend factors do not have to be the humid/arid, base/vegetation palettes.  Those
> are used  simply to illustrate the concept, but in your own render.yml you can use any palettes
> and factors you like.

The Blend tab provides an interactive view of those relationships so you can:

* edit the four source palettes;
* see intermediate and final blended colors;
* explore different factor combinations;
* inspect a location on a rendered map and reproduce its blend values. Because blending combines four 
palettes using two factors it's extremely useful to click on a location and have the blend tab sliders set to those values.

---

## Display

### Blend Sliders

Two sliders at the top represent the two configured blend factors.

For example:

```text
ARID ───────o─────── HUMID

BASE ──o──────────── VEGETATION
```

Moving a slider recalculates the gradient and blend-result columns immediately.

The sliders do **not** change configuration or save any values. They are solely for visualizing the blend.

### Blended Gradient

The vertical gradient on the left shows the final palette produced by the current palettes and positions of both sliders.

It provides a quick visual summary of the complete blended palette across elevation.

For example, moving the sliders toward **Humid** and **Vegetation** shows the palette that would result for a 
location with those factor values.

### Blend Results Table

The first table shows the calculated blend results at each elevation.

It includes:

* **Elev** — elevation stop
* **Final** — final color after both blend operations
* the two intermediate blend results

These columns are derived from blending the four source palettes using the current slider positions.

They are not editable.

### Source Palette Table

The second table shows the four editable source palettes.

Each column represents one corner of the  blend:

```text
             Arid                     Humid
        Base    Vegetation       Base    Vegetation
3800     ■          ■             ■          ■
2600     ■          ■             ■          ■
1900     ■          ■             ■          ■
...
```

Each row represents an elevation shared by all four palettes.

These source palette colors are what is saved and what the render pipeline ultimately uses.

---

# Features

### Explore Blends

Move either slider to explore different combinations of the two factors.

The gradient and calculated blend columns update immediately.

Because slider changes are temporary, you can freely explore the entire blend without altering any saved data.

### Edit Individual Colors

Click a color cell in one of the four source palette columns to open the system color picker.

Changing the color modifies that palette stop and immediately recalculates the intermediate and final blends.

### Shift HSV

Click a palette column _heading_ to shift that entire palette using HSV adjustments.

You can independently change:

* Hue
* Saturation
* Brightness

The shift is applied to every elevation stop for that one palette.

This is useful when the shape of a palette is  correct but its overall color character needs adjustment.

### Insert Elevation Row

**Insert Elevation Row** adds a new elevation row below the current row. Initial values are interpolated.

All four palettes always maintain the same elevation structure.

### Delete Elevation Row

Select a row and choose **Delete Selected Row** to remove that elevation from all four palettes.

---

# Usage

## Exploring with the Sliders

Move the two sliders to select a position within the four-way blend.

As you move the sliders:

* the intermediate blend columns change;
* the final color column changes;
* the gradient changes.

No files or configuration values are modified.

---

## Editing a Color

Click a source palette color cell.

The system color picker opens with the current color.

Choose a new color and confirm.

The new value is stored in the in-memory palette buffer, and the Blend tab immediately recalculates the resulting blends.

Use **Save** when you want to write modified palettes back to their palette files.

---

## Shifting a Palette with HSV

Click the heading of one of the four source palette columns.

Enter the desired changes for:

```text
Hue
Saturation
Brightness
```

Select **Shift**.

Every color stop in that source palette is adjusted by the specified amount.

This can be much faster than editing individual stops when an entire palette is:

* too warm or too cool;
* too saturated;
* too muted;
* too bright or dark.

The resulting blends update immediately.

---

## Inserting and Deleting Elevation Stops

Use **Insert Elevation Stop** when additional control is needed at a particular portion of the elevation ramp.

The new row is added across all four source palettes.

Use **Delete Selected Stop** to remove an unnecessary elevation row.

Because the palettes are designed to blend together, their elevation stops are coordinated.

---

## Inspecting a Render Location

If you see an area in the Render tab and want to know how the color was blended, you can right-click
on it and select **Inspect Here**.  This will get the factor values at that spot and directly update
the blend palette sliders to that value.

1. Render a preview or full image.
2. Right-click the location of interest.
3. Choose **Inspect Here**.
4. LandWeaver samples the configured sources and calculates their factors.
5. The Blend tab opens with its sliders positioned to match the inspected location and the elevation
at that location displayed.

For example, an inspected location might produce:

```text
precip factor: 0.24
forest factor: 0.71
elevation: 2100m
```

The sliders are adjusted to those values.
The inspection values are shown at the bottom of the Blend tab for reference.

This makes the normal tuning workflow:

```text
Render
  ↓
find an area that needs adjustment
  ↓
Inspect Here
  ↓
Blend opens with that location's factor values
  ↓
edit palette colors
  ↓
Render again
```
---

# Configuration

The Blend tab is enabled and described by the `blend_editor` section of `render.yml`.
The configuration lets the Blend tab know which palettes to display and
what factors to use for the two sliders.

Configuration determines:

* the two blend factors;
* the endpoints of each factor;
* the four palette ramps;
* the geographic region used for inspection. This should be a wide extent region, ideally a superset of all your regions;
* values available during inspection;
* which inspection values control each Blend slider.

## `blend_editor`

Example:

```yaml
blend_editor:
  type: four_way_blend

  factors:
    moisture:
      low: humid
      high: arid

    canopy:
      low: base
      high: vegetation

  palettes:
    humid:
      base: humid_base
      vegetation: humid_vegetation

    arid:
      base: arid_base
      vegetation: arid_vegetation

  region: USWest

  inspect:
    elev:
      source: dem
      factor: elev

    precip:
      source: precip
      factor: precip
      controls: moisture

    forest:
      source: forest
      factor: forest
      controls: canopy

    lith:
      source: lith
      factor: lith
```

### factors

A four-way blend contains exactly two factors.

```yaml
factors:
  moisture:
    low: humid
    high: arid

  canopy:
    low: base
    high: vegetation
```

The names are arbitrary. They describe the two dimensions along which the palettes vary.

The endpoint names also determine the labels displayed by the Blend tab.

### Palettes

The palette matrix contains all four combinations of the two factors:

```yaml
palettes:
  humid:
    base: humid_base
    vegetation: humid_vegetation

  arid:
    base: arid_base
    vegetation: arid_vegetation
```

These values reference ramps defined elsewhere in `render.yml`:

```yaml
ramps:
  humid_base: humid_base_color_ramp.txt
  humid_vegetation: humid_vegetation_color_ramp.txt
  arid_base: arid_base_color_ramp.txt
  arid_vegetation: arid_vegetation_color_ramp.txt
```

### Inspection

The optional `inspect` section identifies values that can be sampled for a geographic point.

```yaml
inspect:
  elev:
    source: dem
    factor: elev

  precip:
    source: precip
    factor: precip
    controls: moisture

  forest:
    source: forest
    factor: forest
    controls: canopy
```

`source` identifies the raster source.
`factor` identifies the factor calculation applied to that source.
`controls` optionally associates the resulting normalized factor with one of the two Blend factors.

For example:

```yaml
precip:
  source: precip
  factor: precip
  controls: moisture
```

means:

```text
precip inspection
      ↓
precip factor
      ↓
moisture slider
```

Inspection entries without `controls` are displayed as useful diagnostic information but do not position a slider.

---

## Using Different Palettes and Factors

The Blend tab does not depend on moisture, precipitation, canopy, vegetation, or any other particular interpretation.

Any two normalized factors can be used.

For example:

```yaml
blend_editor:
  type: four_way_blend

  factors:
    temperature:
      low: cold
      high: warm

    ruggedness:
      low: smooth
      high: rugged

  palettes:
    cold:
      smooth: cold_smooth
      rugged: cold_rugged

    warm:
      smooth: warm_smooth
      rugged: warm_rugged

  inspect:
    temperature:
      source: temperature
      factor: temperature
      controls: temperature

    ruggedness:
      source: ruggedness
      factor: ruggedness
      controls: ruggedness
```

The Blend tab would automatically present:

```text
COLD ──o─────────── WARM

SMOOTH ─────o──── RUGGED
```

---

## Sample Blending Pipeline

`blend_editor` configures the **editing and inspection interface**. It does not itself cause the raster pipeline 
to perform these blends.

The blend operations must exist in the normal render pipeline.

For the humid/arid and vegetation example:

```yaml
pipeline:
  - desc: Create Canvas with the ARID_COMPOSITE surface
    name: Arid Composite Buffer
    enabled: true
    op: create_buffer
    input_surfaces: [arid_composite]

  - desc: Add ARID_VEGETATION to the arid region using the forest mask
    name: Arid Vegetation
    enabled: true
    op: blend_overlay
    factor: forest
    input_surfaces: [arid_vegetation]

  - desc: Create the humid buffer with HUMID_COMPOSITE surface
    name: Humid Composite Buffer
    enabled: true
    op: create_buffer
    input_surfaces: [humid_composite]
    buffer: humid

  - desc: Add humid vegetation to the humid buffer using the forest mask
    name: Humid Vegetation
    enabled: true
    op: blend_overlay
    factor: forest
    input_surfaces: [humid_vegetation]
    buffer: humid

  - desc: Merge the Canvas (Arid) buffer and Humid buffer using precip mask
    name: Merge Arid and Humid
    enabled: true
    op: blend_buffers
    factor: precip
    merge_buffer: humid
```

Conceptually:

```text
Arid Base ── forest ──> Arid Vegetation
    │
    │ precip
    │
    ↓
Humid Base ─ forest ──> Humid Vegetation
```

The Blend tab provides an interactive representation of this same two-factor relationship, while the pipeline 
performs the actual raster compositing.
