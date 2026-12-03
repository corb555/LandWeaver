"""Client-owned metadata refresh for explicitly selected LiteBuild workflows."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def _file_identity(path: Path) -> tuple[int, int]:
    """Return a file's modification time and size for freshness comparisons."""
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_size


def _freshness_marker(manifest_path: Path) -> Path:
    """Return the metadata-only freshness marker, never a render dependency."""
    return manifest_path.with_name(f".{manifest_path.name}.freshness.json")


def _marker_matches(marker: Path, yaml_identity: tuple[int, int],
                    manifest_identity: tuple[int, int]) -> bool:
    """Check whether the unchanged manifest was verified against this workflow."""
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return False
    return data == {
        "litebuild_yaml": list(yaml_identity),
        "manifest": list(manifest_identity),
    }


def _write_marker(marker: Path, yaml_identity: tuple[int, int],
                  manifest_identity: tuple[int, int]) -> None:
    """Atomically persist a refresh check without modifying the manifest."""
    marker.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=marker.parent,
            prefix=f".{marker.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump({
                "litebuild_yaml": list(yaml_identity),
                "manifest": list(manifest_identity),
            }, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, marker)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def get_manifest(
    *, manifest_path: str | Path, litebuild_yaml: str | Path,
    profile_name: str, final_step_name: str,
) -> Path:
    """Return a current LiteBuild manifest, regenerating metadata only when stale.

    The common path only checks filesystem metadata. An unchanged regenerated
    manifest retains its original mtime, preserving normal render reuse.
    A separate freshness marker prevents repeated parsing of an unchanged YAML.

    Args:
        manifest_path: Expected profile manifest location.
        litebuild_yaml: LiteBuild workflow configuration file.
        profile_name: Profile used to resolve the workflow.
        final_step_name: Final workflow consumer step.

    Returns:
        Absolute path to the up-to-date manifest.

    Raises:
        FileNotFoundError: If the LiteBuild configuration is missing.
        ValueError: If metadata generation produces an unexpected path.
        OSError: If reading or writing the manifest fails.
    """
    manifest = Path(manifest_path).expanduser().resolve(strict=False)
    workflow = Path(litebuild_yaml).expanduser().resolve(strict=True)
    yaml_identity = _file_identity(workflow)
    manifest_identity = _file_identity(manifest) if manifest.is_file() else None

    if manifest_identity is not None:
        if manifest_identity[0] >= yaml_identity[0]:
            return manifest
        if _marker_matches(_freshness_marker(manifest), yaml_identity, manifest_identity):
            return manifest

    # Import LiteBuild only on the slow path; most preview requests never need it.
    from LiteBuild.build_engine import BuildEngine

    # Project-local paths resolve from the process working directory.
    project_root = Path.cwd().resolve()
    engine = BuildEngine.from_file(str(workflow))
    generated = engine.refresh_manifest(
        profile_name=profile_name,
        final_step_name=final_step_name,
        project_root=project_root,
    ).resolve(strict=False)
    if generated != manifest:
        raise ValueError(
            f"LiteBuild generated manifest '{generated}', expected '{manifest}'."
        )

    # Do not mark a changed workflow as checked while it is being regenerated.
    if _file_identity(workflow) != yaml_identity:
        raise OSError(f"LiteBuild configuration changed during manifest refresh: '{workflow}'")
    _write_marker(_freshness_marker(manifest), yaml_identity, _file_identity(manifest))
    return manifest
