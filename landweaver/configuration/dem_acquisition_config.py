"""Resolve shared directory paths for the DEM acquisition workflow.

The input is an already-parsed LiteBuild BUILD configuration mapping,
which may include unsaved edits. This module does not load YAML files
or require an existing profile.

Configuration format:
    A BUILD document must provide a DIR mapping containing the
    directory key to resolve. For example, an equivalent YAML
    document is::

        DIR:
          INPUT: /data/files
          USGS_CARTS: /data/download_lists

    INPUT identifies the shared input directory, used as the
    download destination in the DEM workflow. USGS_CARTS identifies
    the directory containing the text URL lists (carts).

    Directory values must be nonempty strings. Values may use
    LiteBuild namespace expressions referencing document-level
    PROJECT, DIR and VARS entries. Profile-scoped namespaces are
    not provided to the resolver.

Relative resolved paths are interpreted against the supplied
LiteBuild working directory. The output is an absolute Path.
No directory or profile is created, no files are downloaded and
the BUILD document is not changed.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from LiteBuild.namespace_resolver import NamespaceResolver


ACQUISITION_DIRECTORIES = ('INPUT', 'USGS_CARTS')


def resolve_acquisition_directory(config: Mapping, name: str, *, root: Path) -> Path:
    """Resolve one supported shared directory from a BUILD configuration.

    Resolve the selected DIR value through LiteBuild's NamespaceResolver
    using PROJECT, DIR and VARS from the document. Reject nonstring,
    blank or unresolved results and paths that exist but are not
    directories. A nonexistent directory is permitted; this function
    does not create it.

    Args:
        config: Parsed BUILD configuration mapping, including the DIR
            mapping and any PROJECT or VARS values referenced by its
            directory expressions. It may contain unsaved edits.
        name: Key within DIR, either INPUT or USGS_CARTS. Pass the
            bare key rather than a dotted name such as DIR.INPUT.
        root: LiteBuild working directory against which relative
            resolved paths are interpreted.

    Returns:
        Absolute resolved directory path, whether it already exists
            or not.

    Raises:
        ValueError: If name is unsupported, DIR is not a mapping,
            the directory value is absent, invalid or unresolved, or
            the resulting path exists but is not a directory.
        OSError: If filesystem resolution fails.
    """
    if name not in ACQUISITION_DIRECTORIES:
        raise ValueError(f'Unsupported DEM acquisition directory: {name}')
    location = f'DIR.{name}'
    directories = config.get('DIR', {})
    if not isinstance(directories, Mapping):
        raise ValueError('BUILD configuration DIR must be a mapping.')
    raw = directories.get(name)
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f'Configure {location} in the BUILD YAML.')
    resolver = NamespaceResolver({
        'PROJECT': config.get('PROJECT', {}),
        'DIR': directories,
        'VARS': config.get('VARS', {}),
    })
    value = resolver.resolve(raw, location=location)
    if (not isinstance(value, str) or not value.strip()
            or '\x00' in value or '{' in value or '}' in value):
        raise ValueError(f'{location} must resolve to a nonempty shared directory path.')
    path = Path(value)
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    if path.exists() and not path.is_dir():
        raise ValueError(f'{location} is not a directory: {path}')
    return path
