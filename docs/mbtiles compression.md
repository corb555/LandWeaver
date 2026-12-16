
# **MBTiles Compression — Jemez Benchmark**

## **Source raster**

- **File:** `jemez_biome.tif`
- **Size:** 241 MB
- **Quality:** Excellent
- **Pyramids:** None

## **Compression results**

| Encoding                   | Size       | % of PNG  | Visual quality      |
| -------------------------- | ---------- | --------- | ------------------- |
| PNG                        | 447 MB     | 100.0%    | Excellent           |
| WebP lossy (`QUALITY=100`) | 99 MB      | 22.1%     | Poor                |
| WebP lossless              | 307 MB     | 68.7%     | Excellent           |
| WebP near-lossless 90      | 311 MB     | 69.6%     | Excellent           |
| RGB7 + lossless WebP       | 280 MB\*   | 62.6%     | Excellent           |
| **RGB6 + lossless WebP**   | **205 MB** | **45.9%** | **Excellent**       |
| RGB5 + lossless WebP       | 148 MB\*   | 33.1%     | Visible degradation |
| RGB4 + lossless WebP       | 101 MB\*   | 22.6%     | Unacceptable        |

*Estimated from a representative 500-tile diagnostic rather than a complete archive conversion.*

## **Findings**

- **WebP quality parameter:** Changing the `QUALITY` setting had no meaningful effect in our tested environment. It does not appear to provide a useful mechanism for controlling compression or visual quality.
- **Lossy WebP:** Unacceptable visual degradation even at `QUALITY=100`. Fine terrain details and subtle color variations are compromised.
- **PNG:** Excellent quality but relatively large archives.
- **Lossless WebP:** Exact pixel preservation with approximately 31% storage savings over PNG.
- **Near-lossless WebP:** No meaningful compression advantage over conventional lossless WebP for LandWeaver imagery.
- **RGB quantization:** Significantly improves lossless WebP compression without reducing spatial resolution or sacrificing alpha precision.
- **RGB6:** Excellent visual quality with a 54% reduction in archive size compared with PNG and a 33% reduction compared with lossless WebP. See note on banding.

## **RGB quantization characteristics**

| Precision | Available RGB colors | Maximum channel error | Mean channel error |
| --------- | -------------------- | --------------------- | ------------------ |
| RGB8      | 16,777,216           | 0                     | 0.00               |
| RGB7      | 2,097,152            | 1                     | 0.49               |
| RGB6      | 262,144              | 2                     | 0.97               |
| RGB5      | 32,768               | 4                     | 1.97               |
| RGB4      | 4,096                | 8                     | 4.02               |

Quantization preserves:

- Full spatial resolution.
- Full chromatic resolution at every pixel (no chroma subsampling).
- Exact 8-bit alpha values.
- Terrain shading and fine spatial detail.
- Existing tile coordinates and pyramid structure.

### **6-Bit Color Banding**

Smooth color gradients may exhibit visible banding when RGB color precision is reduced to 6 bits per channel.

Banding can be reduced or eliminated by adjusting the color palette to limit extended gradients and applying `color_mottle`
in the render surface profile to disrupt quantization boundaries.

This preserves the compression benefits of 6-bit color without requiring changes to the MBTiles export.

## **Tile pyramid**

| Zoom  | Tile dimensions   | Projected resolution (m/px)  |
|-------|-------------------|------------------------------|
| 14    | 256 × 256         | 9.55                         |
| 13    | 256 × 256         | 19.11                        |
| 12    | 256 × 256         | 38.22                        |
| 11    | 256 × 256         | 76.44                        |
| 10    | 256 × 256         | 152.87                       |
| 9     | 256 × 256         | 305.75                       |

- **CRS:** EPSG:3857
- **Total tiles:** 5,453
- **Zoom range:** 9–14
- **Diagnostic sample:** 500 tiles (9.2%)

## **Recommended encoding options**

| Use case                     | Recommended encoding |
| ---------------------------- | -------------------- |
| Maximum fidelity             | Lossless WebP (RGB8) |
| Conservative compression     | RGB7 + lossless WebP |
| Optimal size/quality balance | RGB6 + lossless WebP |
| Quality reference            | PNG                  |

## **Production workflow**

Generate the initial MBTiles archive using PNG, then transcode to RGB6 using GeoRasterTools.
``` 
geo-raster create_mbtiles

    co:
    - TILE_FORMAT=PNG
    minzoom: 9
    r: CUBIC
```


```
geo-raster transcode_mbtiles \
    jemez_relief.mbtiles \
    jemez_relief_RGB6.mbtiles \
    --rgb_bits 6
```

## **Conclusion**

RGB6 preprocessing followed by lossless WebP encoding currently provides the best balance of visual quality and storage efficiency for LandWeaver relief imagery.

Unlike conventional lossy compression, controlled RGB quantization preserves the spatial detail that LandWeaver deliberately introduces through terrain shading, forest effects, water mottling and other naturalistic rendering techniques.

Further validation across different terrain types and rendering resolutions is recommended before establishing RGB6 as the universal publication default.