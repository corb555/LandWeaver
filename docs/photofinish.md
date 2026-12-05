# **LandWeaver — Photo Finish**

High-Level Feature Specification · Revision 2 · November 14, 2026

## **1. Purpose**

Photo Finish provides Lightroom-style photographic adjustments to completed LandWeaver raster images without requiring changes to the underlying geographic rendering configuration.

The feature supports five adjustments:

1. **Shadows** — Brighten or darken shadow regions.
2. **Highlights** — Darken or brighten bright regions.
3. **Gamma** — Adjust overall midtone brightness.
4. **Contrast** — Increase or decrease tonal separation.
5. **Sharpen** — Apply conservative, edge-aware sharpening.

The primary use case is correcting the final visual balance of an otherwise satisfactory render without adjusting dozens of upstream parameters.

**Design principles:**

- Keep the interface simple; no curves or advanced photographic controls.
- Provide immediate visual feedback.
- Preserve fine terrain detail and natural color relationships.
- Maintain identical processing algorithms in the GUI and external pipeline.
- Integrate with the existing Render tab and GeoFramework editor.
- Preserve LiteBuild's existing timestamp-based dependency behavior.

Photo Finish is optional. Neutral settings must leave the image unchanged.

## **2. Architecture**

Photo Finish consists of three components.

| Component          | Responsibility                                            |
| ------------------ | --------------------------------------------------------- |
| **GeoRasterTools** | Shared photographic processing library and standalone CLI |
| **LandWeaver GUI** | Interactive adjustments and raster preview                |
| **LiteBuild**      | Invokes the Photo Finish CLI as a separate pipeline step  |

LandWeaverServer continues to perform geographic rendering. It does not implement photographic adjustment algorithms.

### **Processing architecture**

**LandWeaverServer**

Existing geographic rendering pipeline

**Pre-finish GeoTIFF**

Unmodified geographic RGB image

**LandWeaver GUI**

Apply adjustments to visible source pixels

Immediate feedback

**GeoRasterTools CLI**

Process complete GeoTIFF in windows

Produce finished image

**Shared processing library**

The exact same five algorithms in both paths

## **3. Configuration files**

Photo Finish uses a separate YAML file to preserve incremental build behavior.

| File               | Content                                              | Used by                           |
| ------------------ | ---------------------------------------------------- | --------------------------------- |
| `render.yml`       | Geographic rendering, surfaces, factors, compositing | LandWeaverServer                  |
| `photo_finish.yml` | Photographic finishing parameters                    | LandWeaver GUI and GeoRasterTools |

### **Proposed&#x20;**`photo_finish.yml`

```
photo_finish:
  enabled: true
  shadows: 0
  highlights: 0
  gamma: 1.0
  contrast: 0
  sharpen: 0
```

Each field is validated using a dedicated Cerberus schema.

All settings have neutral defaults. Existing geographic rendering configurations require no modifications.

### **Timestamp dependency behavior**

LiteBuild uses file modification timestamps to determine whether an operation is out of date.

The separate configuration ensures that changing `photo_finish.yml` does not invalidate the geographic render.

| Changed input           | Geographic render | Photo Finish | Exports |
| ----------------------- | ----------------- | ------------ | ------- |
| `photo_finish.yml`      | Reuse             | Run          | Rebuild |
| `render.yml`            | Run               | Run          | Rebuild |
| Geographic input raster | Run               | Run          | Rebuild |
| No input changes        | Reuse             | Reuse        | Reuse   |

No changes to LiteBuild's dependency engine are required.

## **4. Render tab integration**

**Photo Finish is part of the existing Render tab. There is no separate Photo Finish tab.**

A small selector above the left-hand configuration editor chooses which configuration is displayed.

### **Render tab — conceptual layout**

RenderPhoto Finish

render.yml

Existing GeoFramework YAML editor

Surfaces

Factors

Compositing

Theme

Raster preview

[Death Valley Landscapes - NASA Science](https://images.openai.com/static-rsc-4/SGbDJXh8zX_aFiuajiFEE3EseV-baKqKJo2s_-wyRcuwbSHJ8n9h5FmYCPjb4-lJqnZJYYdBTx-E81uVlL1oVPzpgcd-cLI63kCuHrgFUUUjr8ohCbCWL0HzRwtQikgi2G7K3AY8u-WQ0bggqneoYHANXSwDaQXfou4BoIc4LJE?purpose=inline)

Existing full-resolution ImageArea

Conceptual UI only. The real implementation reuses the existing editors and viewer; this illustration is not connected to the application.

### **4.1 Configuration selection**

The Render tab owns a selector with two options:

- **Render** — Displays the existing editor for `render.yml`.
- **Photo Finish** — Displays an editor instance for `photo_finish.yml`.

Render is selected by default.

Each editor instance retains its own configuration state, validation, and history.

### **4.2 Existing YAML editor**

**No changes to the YAML editor's editing logic are required.**

The Render tab creates or hosts two instances of the existing GeoFramework editor and switches their visibility.

Each instance retains the existing behavior for:

- YAML and form editing.
- Cerberus validation.
- Save, Back, and Forward.
- Configuration history.
- Recovery from invalid YAML.
- Protection against unsaved changes.

Switching between configurations must respect the established save-or-abandon behavior.

### **4.3 Shared viewer**

Both editor instances use the existing right-hand `ImageArea`.

There is no second image viewer.

When Photo Finish is selected, the displayed raster is adjusted interactively using the current Photo Finish settings.

## **5. Generic slider enhancement — GeoFramework**

The only required generic editor enhancement is support for numeric sliders in form mode.

Sliders are selected through optional schema metadata.

Conceptual schema:

```
shadows:
  type: integer
  min: -100
  max: 100
  meta:
    widget: slider
    step: 1
```

### **Requirements**

- Support integer and floating-point values.
- Respect schema minimum and maximum values.
- Support a configurable step size.
- Display the current numeric value.
- Allow precise numeric entry alongside dragging.
- Synchronize slider and numeric field values.
- Participate in normal dirty-state tracking and validation.
- Leave existing numeric widgets unchanged unless slider metadata is present.

The enhancement is generic to GeoFramework and available to other GeoSuite applications.

No Photo Finish-specific behavior belongs in the YAML editor.

## **6. Interactive Photo Finish**

### **Workflow**

1. User renders an image using Preview or Full Render.
2. User selects Photo Finish in the Render tab's configuration selector.
3. The generic editor displays the current parameters.
4. User changes a slider.
5. The Render tab receives a parameter-change notification.
6. After a short debounce, the client invokes the shared GeoRasterTools processing library.
7. The viewer refreshes with the adjusted raster.
8. Leaving the configuration invokes existing unsaved-change handling.

### **Preview behavior**

- Apply the complete current parameter set after each debounced change.
- Always read from the original pre-finish raster.
- Never compound adjustments on an already-adjusted image.
- Do not write an output GeoTIFF for every slider movement.
- Do not invoke LandWeaverServer for slider changes.
- Preserve zoom, pan, bookmarks, and source inspection.

The new windowed Rasterio viewer should apply the finishing operation to source pixels before final display resampling.

### **Debounce**

Start with approximately 150 milliseconds, adjustable after performance testing.

Rapid slider movements should coalesce into one processing request.

## **7. Shared processing library — GeoRasterTools**

Implement the photographic algorithms in GeoRasterTools, independent of Qt and server orchestration.

Conceptual API:

```
@dataclass(frozen=True, slots=True)class PhotoFinishSettings:    enabled: bool = True    shadows: float = 0.0    highlights: float = 0.0    gamma: float = 1.0    contrast: float = 0.0    sharpen: float = 0.0def apply_photo_finish(    rgb: np.ndarray,    settings: PhotoFinishSettings,) -> np.ndarray:    """Apply photographic finishing adjustments to an RGB raster."""
```

The same function must be used by GUI preview processing and the CLI.

### **7.1 Tonal adjustments**

Operate on luminance while preserving color relationships wherever practical.

Processing order:

1. Shadows
2. Highlights
3. Gamma
4. Contrast
5. Sharpen

Gamma follows the PhotoRestore convention: values greater than 1 brighten midtones; values less than 1 darken.

All transformations must use stable, deterministic calculations with neutral defaults.

### **7.2 Sharpening**

Adapt the conservative edge-masked sharpening approach from PhotoRestore.

Requirements:

- Operate on luminance to avoid colored sharpening halos.
- Apply detail thresholds to suppress low-level noise.
- Use fixed edge-detection thresholds rather than per-tile normalization.
- Support processing halos around raster windows.
- Avoid visible tile boundaries.
- Default to zero sharpening.

Advanced sharpening settings remain internal for Version 1.

## **8. GeoRasterTools CLI**

Add a new CLI command:

```
geo-raster photo_finish \
  input.tif output.tif \
  --config photo_finish.yml
```

### **Requirements**

- Load and validate the Photo Finish configuration.
- Read large GeoTIFFs in bounded windows.
- Apply the shared processing library.
- Write the finished GeoTIFF.
- Preserve georeferencing, raster dimensions, and appropriate metadata.
- Support RGB imagery and handle alpha appropriately if present.
- Preserve exact source pixels when all controls are neutral.
- Process sharpening with overlapping windows.
- Fail clearly on unsupported inputs or invalid settings.

The command must be independently executable outside LandWeaver and LiteBuild.

## **9. LiteBuild integration**

Add one new workflow step immediately after `Render-LandWeaver`.

### **New step**

```
Render-PhotoFinish:
  DESCRIPTION: |
    **Render: Photo Finish**

    Applies final photographic adjustments to the
    completed geographic render.

  REQUIRES:
    - Render-LandWeaver

  OUTPUT: "{BUILD_DIR}/{profile_name}_biome_finished.tif"

  INPUTS:
    - "{REQUIRES[0]}"
    - "{CONFIG_DIR}/photo_finish.yml"

  RULE:
    COMMAND: >
      geo-raster photo_finish
      "{INPUTS[0]}" "{OUTPUT}"
      --config "{INPUTS[1]}"
    NO_INPUTS: true
```

Update the existing export dependency:

```
Export-StackRelief:
  REQUIRES:
    - Render-PhotoFinish
    - Export-VignetteAlpha
```

All downstream steps continue unchanged.

### **Important behavior**

- `Render-LandWeaver` remains dependent on `render.yml`.
- `Render-PhotoFinish` depends on `photo_finish.yml` and the geographic render.
- Changes to Photo Finish do not invalidate geographic rendering.
- The existing LiteBuild timestamp model remains unchanged.

## **10. GUI Preview and Full Render**

The existing GUI rendering path calls LandWeaverServer directly, independently of LiteBuild.

This behavior must be preserved.

### **Preview**

The server continues returning a geographic preview TIFF. The GUI applies Photo Finish locally when displaying it.

### **Full Render**

The server continues producing the geographic TIFF.

The GUI must ensure the finished output is generated using the same GeoRasterTools implementation as the CLI pipeline.

The simplest approach is for the client to invoke the Photo Finish CLI after the server has completed its geographic render.

Alternatively, a higher-level GUI orchestration component can invoke the same CLI.

In either case:

- LandWeaverServer does not implement Photo Finish.
- The client does not duplicate photographic algorithms.
- The final persisted TIFF must match an external build using the same inputs and settings.
- Completion and error reporting must distinguish geographic rendering from photographic finishing.

## **11. Image quality and consistency**

The implementation must guarantee that GUI and CLI use the same photographic transformations.

Particular attention is required for:

- RGB color interpretation.
- Luminance calculation.
- Numeric precision and clipping.
- Sharpening radius and kernel behavior.
- Raster window boundaries.
- Display downsampling.
- Alpha and NoData handling.

The intended result is pixel-identical processing at native raster resolution for the same inputs and configuration.

The GUI's fit-to-window display may differ slightly from viewing native pixels because of display resampling, but must not use different photographic mathematics.

## **12. Testing and acceptance criteria**

| Area             | Acceptance criterion                                                          |
| ---------------- | ----------------------------------------------------------------------------- |
| UI               | Render / Photo Finish selector switches between existing editor instances     |
| Editor           | Save, Back, Forward, validation, and recovery continue working                |
| Sliders          | Numeric controls support precise entry and dragging                           |
| Live preview     | Slider changes update the visible image without geographic rerender           |
| Image integrity  | Preview always starts from pre-finish pixels                                  |
| Rendering        | CLI produces a finished, georeferenced TIFF                                   |
| Reproducibility  | GUI and CLI algorithms produce identical native-resolution pixels             |
| Tiling           | No sharpening seams across processing windows                                 |
| Neutral settings | Output pixels are unchanged                                                   |
| LiteBuild        | Photo Finish-only changes do not rerun geographic rendering                   |
| Compatibility    | Existing `render.yml` and rendering behavior remain valid                     |
| Reliability      | Missing or invalid Photo Finish configuration produces actionable diagnostics |

## **13. Scope**

**Version 1 includes:** Five adjustments, separate YAML configuration, existing Render tab integration, generic slider support, debounced preview, shared GeoRasterTools processing, CLI execution, and LiteBuild integration.

**Deferred:** Curves, histograms, masks, automatic tone correction, presets, advanced sharpening controls, and any new standalone Photo Finish workspace.

## **14. Implementation phases**

1. **Shared processing engine**

   Implement the five photographic operations, validated settings, and tile-safe sharpening in GeoRasterTools.
2. **CLI and LiteBuild**

   Add the standalone CLI, integrate the new workflow step, and verify timestamp-based incremental builds.
3. **Generic GeoFramework slider**

   Add metadata-driven numeric sliders without changing existing YAML editor semantics.
4. **Render tab integration**

   Add the Render / Photo Finish configuration selector, create the second editor instance, and preserve existing editing lifecycles.
5. **Interactive preview**

   Connect editor parameter changes to debounced Photo Finish processing in the shared raster viewer.
6. **End-to-end verification**

   Validate GUI/CLI pixel consistency, output persistence, sharpening seams, and external pipeline behavior.

**Final architectural decision:** Photo Finish is an independent GeoRasterTools processing stage, configured through `photo_finish.yml`, edited inside the existing LandWeaver Render tab, and invoked by LiteBuild as an ordinary timestamp-based workflow step. No separate tab, custom YAML editor, new server API, or LiteBuild dependency enhancements are required.
