"""Prepare a new profile's extent without changing the BUILD document."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import ceil, isfinite

from LiteBuild.namespace_resolver import NamespaceResolver
from pyproj import CRS, Transformer
from pyproj.exceptions import ProjError
from geo_framework.preview_extent import Extent, GEOGRAPHIC_CRS, validate_extent

CANONICAL_STEP = 'Dem-Canonical'
EDGE_SAMPLES = 21
FLOAT32_BYTES = 4


@dataclass(frozen=True)
class PreparedExtent:
    """Temporary geographic and target-CRS bounds with optional size estimates.

    Attributes:
        geographic: WGS84 bounds in west, south, east, north order.
        projected: Bounds in canonical CRS, in GDAL coordinate order.
        crs: Canonical CRS identifier.
        dimensions: Estimated columns and rows, if resolution is configured.
        estimate_issue: Explanation when dimensions cannot be estimated.
    """

    geographic: Extent
    projected: Extent
    crs: str
    dimensions: tuple[int, int] | None = None
    estimate_issue: str = ''

    @property
    def te(self) -> str:
        """Return the space-separated GDAL extent parameter."""
        return ' '.join(str(value) for value in self.projected)

    @property
    def float32_bytes(self) -> int | None:
        """Estimate uncompressed single-band Float32 raster bytes."""
        return (self.dimensions[0] * self.dimensions[1] * FLOAT32_BYTES
                if self.dimensions else None)


def parse_geographic_extent(text: str) -> Extent:
    """Parse USGS CSV OSM decimal degrees in west, south, east, north order.

    Args:
        text: Clipboard contents.

    Returns:
        Validated geographic bounds.

    Raises:
        ValueError: If coordinates are malformed, out of range or reversed.
    """
    parts = text.strip().split(',')
    if len(parts) != 4:
        raise ValueError('Copy CSV OSM (Decimal Degrees): west,south,east,north.')
    west, south, east, north = validate_extent(parts)
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError('Extent must be within longitude ±180 and latitude ±90.')
    return west, south, east, north


def _mapping(value, location: str) -> Mapping:
    if not isinstance(value, Mapping):
        raise ValueError(f'{location} must be a mapping.')
    return value


def prepare_extent(geographic: Extent, config: Mapping, profile_name: str) -> PreparedExtent:
    """Transform bounds using the effective parameters for a prospective profile.

    Args:
        geographic: Validated WGS84 bounds.
        config: Current validated BUILD document, including unsaved edits.
        profile_name: Prospective catalog-derived profile name (not an existing
            profile whose overrides should be inherited).

    Returns:
        Prepared extent and optional estimated raster dimensions.

    Raises:
        ValueError: If the canonical CRS or projected bounds are invalid.
    """
    geographic = validate_extent(geographic)
    west, south, east, north = geographic
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError('Invalid geographic bounds.')
    workflow = _mapping(config.get('WORKFLOW', {}), 'WORKFLOW')
    step = _mapping(workflow.get(CANONICAL_STEP), f'WORKFLOW.{CANONICAL_STEP}')
    shared = _mapping(config.get('PARAMETERS', {}), 'PARAMETERS')
    workflow_parameters = _mapping(step.get('PARAMETERS', {}), 'Canonical workflow parameters')
    if 'te' in workflow_parameters:
        raise ValueError('WORKFLOW.Dem-Canonical.PARAMETERS.te overrides profile extent; move it before preparing an extent.')
    parameters = {**_mapping(shared.get(CANONICAL_STEP, {}), 'PARAMETERS.Dem-Canonical'),
                  **workflow_parameters}
    resolver = NamespaceResolver({'PROJECT': config.get('PROJECT', {}),
                                  'DIR': config.get('DIR', {}),
                                  'VARS': config.get('VARS', {}),
                                  'BUILD': {'profile_name': profile_name}})
    raw_crs = parameters.get('t_srs')
    if not isinstance(raw_crs, str) or not raw_crs.strip():
        raise ValueError('Configure Dem-Canonical.t_srs before preparing an extent.')
    resolved = resolver.resolve(raw_crs, location='Dem-Canonical.t_srs')
    try:
        crs = CRS.from_user_input(resolved)
        bounds = Transformer.from_crs(GEOGRAPHIC_CRS, crs, always_xy=True).transform_bounds(
            *geographic, densify_pts=EDGE_SAMPLES, errcheck=True)
        projected = validate_extent(bounds)
    except (ProjError, TypeError, ValueError) as exc:
        raise ValueError(f'Cannot transform extent into {resolved}: {exc}') from exc
    dimensions = None
    issue = ''
    if parameters.get('tr') is None:
        issue = 'No explicit Dem-Canonical.tr configured.'
    else:
        try:
            raw = resolver.resolve(parameters['tr'], location='Dem-Canonical.tr')
            values = raw.split() if isinstance(raw, str) else raw
            if not isinstance(values, (tuple, list)) or len(values) != 2 or any(isinstance(v, bool) for v in values):
                raise ValueError('Expected two positive pixel dimensions.')
            dx, dy = map(float, values)
            if not all(isfinite(v) and v > 0 for v in (dx, dy)):
                raise ValueError('Pixel dimensions must be finite and positive.')
            xmin, ymin, xmax, ymax = projected
            dimensions = ceil((xmax-xmin)/dx), ceil((ymax-ymin)/dy)
        except Exception as exc:
            issue = f'Cannot estimate dimensions from Dem-Canonical.tr: {exc}'
    return PreparedExtent(geographic, projected, crs.to_string(), dimensions, issue)
