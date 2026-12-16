from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.warp import transform

from landweaverserver.render.render_config import RenderConfig
from landweaverserver.render.input_manifest import InputManifest
from landweaver.helper.manifest_refresh import get_manifest


def inspect_sources_at_latlon(
        latitude: float,
        longitude: float,
        *,
        config_path: str | Path = None,
        pipeline_path: str | Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Inspect configured source rasters at one EPSG:4326 latitude/longitude."""
    xs, ys = transform(
        "EPSG:4326",
        "EPSG:3857",
        [longitude],
        [latitude],
    )
    return inspect_sources(
        float(xs[0]),
        float(ys[0]),
        config_path=config_path,
        pipeline_path=pipeline_path,
    )


def inspect_sources(
        x_3857: float, y_3857: float, *, config_path: str | Path = None,
        pipeline_path: str | Path | None = None, ) -> dict[
    str, dict[str, Any]]:
    """Inspect configured source rasters at one EPSG:3857 point.

    The Region and inspection entries come from ``blend_editor`` in render.yml.
    Each entry identifies the source raster to sample and the factor whose
    deterministic start/full + contrast mapping should be calculated.

    Noise and other spatial shaping are intentionally not applied.
    Density factors are represented by normalized canopy density before clustering.

    Inspection samples the configured source-data region, which can differ from
    the region used to render the displayed image. Raster paths use the same
    manifest/standalone resolution contract as the rendering server.

    Configuration:
        region:
            Required source-data region or build profile to inspect, under
            the project's ``build`` directory. This can differ from the
            region of the displayed render. Manifest mode uses this profile's
            manifest and the configured consuming step.
        source:
            Required logical raster source name for this inspection entry.
            Resolve it using the render configuration's manifest or standalone
            source declarations and sample the selected geographic location.
        factor:
            Required name of a factor declared in the top-level ``factors``
            mapping. Its ``band`` parameter selects the sampled raster band
            (default 1). For ``mapped_signal``, inspection uses ``zero_at``,
            ``full_at`` and ``contrast`` to calculate an approximate factor
            value. For ``density``, inspection returns normalized density before
            spatial clustering. Other operations return no calculated factor value. Noise,
            gamma and other spatial shaping are not evaluated by inspection.
    """
    # Normalize the inspection point back to geographic coordinates so the
    # location can be verified independently of the EPSG:3857 UI/runtime form.
    longitudes, latitudes = transform(
        "EPSG:3857",
        "EPSG:4326",
        [x_3857],
        [y_3857],
    )
    longitude = float(longitudes[0])
    latitude = float(latitudes[0])

    if config_path is None:
        raise ValueError("Point inspection requires a render configuration path.")

    render_config = RenderConfig.load(config_path)

    blend_editor = render_config.data.get("blend_editor")
    if not isinstance(blend_editor, dict):
        raise ValueError("Configuration must define a valid 'blend_editor' section.")

    region = str(blend_editor.get("region", "")).strip()
    if not region:
        raise ValueError("'blend_editor.region' is required for point inspection.")

    inspect_specs = blend_editor.get("inspect")
    if not isinstance(inspect_specs, dict) or not inspect_specs:
        raise ValueError("'blend_editor.inspect' must define at least one inspection entry.")

    factors = render_config.data.get("factors")
    if not isinstance(factors, dict):
        raise ValueError("Configuration must define a valid 'factors' section.")

    # The render server asserts that its project config directory is ./config
    # and builds into ./build/<region>. Derive the same project root from the
    # authoritative config path; do not use the GUI process working directory.
    config_dir = Path(config_path).expanduser().resolve().parent
    if config_dir.name != "config":
        raise ValueError(
            "Inspection requires the render configuration in the project's "
            f"'config' directory; received: {config_dir}"
        )
    build_dir = config_dir.parent / "build" / region

    build_manifest = None
    if render_config.uses_manifest:
        if pipeline_path is None:
            raise ValueError("Manifest refresh requires the selected BUILD configuration.")
        manifest_path = get_manifest(
            manifest_path=build_dir / f"{region}_manifest.yml",
            litebuild_yaml=pipeline_path,
            profile_name=region,
            final_step_name=render_config.manifest_step,
        )
        build_manifest = InputManifest.load(
            manifest_path,
            expected_profile=region,
            step=render_config.manifest_step,
        )
        # Match the render job's manifest contract rather than accept a stale
        # or unrelated producer manifest for inspection.
        build_manifest.verify_config_inputs(
            config_path=render_config.config_path,
            files=dict(render_config.iterate_files(used_by="inspection manifest validation")),
        )

    results: dict[str, dict[str, Any]] = {}

    for inspect_name, inspect_spec in inspect_specs.items():
        if not isinstance(inspect_spec, dict):
            raise ValueError(f"'blend_editor.inspect.{inspect_name}' must be a mapping.")

        source_key = str(inspect_spec.get("source", "")).strip()
        factor_key = str(inspect_spec.get("factor", "")).strip()

        if not source_key:
            raise ValueError(f"'blend_editor.inspect.{inspect_name}.source' is required.")
        if not factor_key:
            raise ValueError(f"'blend_editor.inspect.{inspect_name}.factor' is required.")

        factor_spec = factors.get(factor_key)
        if not isinstance(factor_spec, dict):
            raise ValueError(f"Factor '{factor_key}' referenced by "
                             f"'blend_editor.inspect.{inspect_name}' is not defined.")

        params = factor_spec.get("params") or {}
        if not isinstance(params, dict):
            raise ValueError(f"'factors.{factor_key}.params' must be a mapping.")

        band = int(params.get("band", 1))

        file_path = render_config.resolve_source(
            source_key,
            build_dir=build_dir,
            region=region,
            used_by=f"blend_editor.inspect.{inspect_name}",
            require_exists=True,
            build_manifest=build_manifest,
        )

        raw_value = inspect_reference_raster(file_path, x_3857, y_3857, band=band, )

        factor_value = calculate_factor_value(raw_value, factor_spec)

        results[str(inspect_name)] = {
            "source": source_key, "factor_name": factor_key, "file": str(file_path),
            "raw": raw_value, "factor": factor_value,
        }

    return results


def inspect_reference_raster(
        file_path: Path, x_3857: float, y_3857: float, *, band: int = 1, ) -> float | str:
    """Sample one raster band at an EPSG:3857 point."""
    with rasterio.open(file_path) as src:
        if band < 1 or band > src.count:
            raise ValueError(f"Raster '{file_path}' does not contain band {band}; "
                             f"available bands are 1-{src.count}.")

        xs, ys = transform("EPSG:3857", src.crs, [x_3857], [y_3857], )

        point_x = xs[0]
        point_y = ys[0]

        outside = []

        if point_x < src.bounds.left:
            outside.append("left")
        elif point_x > src.bounds.right:
            outside.append("right")

        if point_y < src.bounds.bottom:
            outside.append("bottom")
        elif point_y > src.bounds.top:
            outside.append("top")

        if outside:
            print(f"OUT_OF_BOUNDS: point is outside raster on "
                  f"{', '.join(outside)} side(s). "
                  f"Input EPSG:3857=({x_3857:.2f}, {y_3857:.2f}); "
                  f"transformed to {src.crs}=({point_x:.6f}, {point_y:.6f}); "
                  f"raster bounds="
                  f"({src.bounds.left:.6f}, {src.bounds.bottom:.6f}) - "
                  f"({src.bounds.right:.6f}, {src.bounds.top:.6f}); "
                  f"file='{file_path}'")
            return None

        sampled = next(src.sample([(point_x, point_y)], indexes=band, ))

        return float(sampled[0])


def calculate_factor_value(
        raw_value: float | str, factor_spec: dict[str, Any], ) -> float | None:
    """Calculate a deterministic inspection approximation for a sampled source.

    Args:
        raw_value: Sampled source value.
        factor_spec: Configured factor operation and parameters.

    Returns:
        Normalized density before clustering, mapped signal after contrast,
        or None for unavailable values or unsupported operations.
    """
    if not isinstance(raw_value, (int, float)) or not np.isfinite(raw_value):
        return None

    op = factor_spec.get("op")
    if op not in ("mapped_signal", "density"):
        return None

    params = factor_spec.get("params") or {}
    if not isinstance(params, dict):
        return None

    start = float(params["zero_at"])
    full = float(params["full_at"])
    if op == "density":
        if not np.isfinite([start, full]).all() or full <= start:
            raise ValueError("Density inspection requires finite zero_at and full_at > zero_at.")
        return float(np.clip((raw_value - start) / (full - start), 0.0, 1.0))

    contrast = float(params["contrast"])
    signal = normalize_step(raw_value, start, full)
    return float(apply_contrast(signal, contrast))


def normalize_step(
        val: np.ndarray, min_v: float, max_v: float, ) -> np.ndarray:
    """Normalize values into the 0..1 range between min_v and max_v."""
    denom = max_v - min_v
    denom = denom if abs(denom) > 1e-6 else 1.0

    signal = (val - min_v) / denom
    return np.clip(signal, 0.0, 1.0)


def apply_contrast(
        signal: np.ndarray, contrast: float, ) -> np.ndarray:
    """Apply contrast around the 0.5 midpoint and clamp to 0..1."""
    return np.clip((signal - 0.5) * contrast + 0.5, 0.0, 1.0, )
