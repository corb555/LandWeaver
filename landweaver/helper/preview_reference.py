"""Resolve the full reference raster using the established render contract."""
from pathlib import Path

from landweaverserver.render.render_config import RenderConfig
from landweaverserver.render.input_manifest import InputManifest
from landweaver.helper.manifest_refresh import get_manifest


def resolve_preview_reference(
    config_path: str | Path, profile: str, *, pipeline_path: str | Path | None = None,
) -> Path:
    """Resolve the current profile's DEM without requiring a completed render.

    Args:
        config_path: Saved authoritative render configuration.
        profile: Selected production profile.
        pipeline_path: Explicit selected BUILD configuration for manifest refresh.

    Returns:
        Path of the full anchor raster used by rendering.
    """
    config = RenderConfig.load(config_path)
    build_dir = Path("build") / profile
    manifest = None
    if config.uses_manifest:
        if pipeline_path is None:
            raise ValueError("Manifest refresh requires the selected BUILD configuration.")
        manifest_path = get_manifest(
            manifest_path=build_dir / f"{profile}_manifest.yml",
            litebuild_yaml=pipeline_path,
            profile_name=profile,
            final_step_name=config.manifest_step,
        )
        manifest = InputManifest.load(
            manifest_path, expected_profile=profile, step=config.manifest_step,
        )
    return Path(config.resolve_source(
        config.data["anchor"], build_dir=build_dir, region=profile,
        used_by="preview bookmark", require_exists=True, build_manifest=manifest,
    ))
