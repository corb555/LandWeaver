"""High-level help content for external tools. These functions are never actually called."""


def gdal_translate() -> None:
    """Convert or modify a raster dataset.

    Supports format conversion, cropping, resampling, band selection,
    and changes to pixel values or data types.

    See the GDAL documentation for details and configuration options.
    """


def gdalwarp() -> None:
    """Reproject, resample, or align raster datasets.

    Transforms rasters between coordinate systems and can set the
    output extent, resolution, and pixel grid.

    See the GDAL documentation for details and configuration options.
    """


def gdaldem_hillshade() -> None:
    """Generate a terrain hillshade from an elevation raster.

    Simulates illumination of the terrain using configured lighting
    parameters and a shading algorithm.

    See the GDAL documentation for details and configuration options.
    """


def gdaldem_slope() -> None:
    """Calculate terrain steepness from an elevation raster.

    Produces a raster of slope values in degrees or percent grade.

    See the GDAL documentation for details and configuration options.
    """


def gdal_raster_stack() -> None:
    """Combine raster bands into a single multiband dataset.

    Creates a virtual raster (VRT) or a physical raster dataset
    containing bands from the input datasets.

    See the GDAL documentation for details and configuration options.
    """


def mkdir() -> None:
    """Create directories.
    """
