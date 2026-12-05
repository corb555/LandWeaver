

### Backlog

Sorted by Priority (P0 → P5 → DONE), then Area, then Topic. Removed the empty P1 row.

| Priority | Area         | Topic             | Description                                                                                                                                    |
|----------|--------------|-------------------|------------------------------------------------------------------------------------------------------------------------------------------------|
| P0       | Render       | shade             | Use Ambient layer for shade                                                                                                                    |
| P0       | Render       | shade             | Use canonical DEM resolution                                                                                                                   |
| P1       | UX           | Null              | Remove set null icon (in Profile section, etc.)                                                                                                |
| P1       | UX           | YAM               | Support all sections in LiteBuild YAML for form editing                                                                                        |
| P2       | Reporting    | Render Report     | Create a report out of render.yml like the LiteBuild report. Switch from Markdown to HTML, with good navigation.                               |
| P2       | Reporting    | Render Summary    | Summary HTML report for render config                                                                                                          |
| P2       | Reporting    | Report Viewer     | View Render and LiteBuild reports, possibly using QWebEngineView                                                                               |
| P2       | Reporting    | Summary           | Summary tab with HTML report                                                                                                                   |
| P2       | UX           | Button Audit      | Review whether every button and combobox has an obvious purpose and appropriate tooltip.                                                       |
| P2       | UX           | Pixel Perfection  | Review spacing, label widths, typography, borders, and information density across Render and Build.                                            |
| P2       | UX           | Info Hierarchy    | Verify info hierarchy. Important items prominent                                                                                               |
| P3       | Code Quality | Code Health       | Review and resolve all pending `TODO` comments across the codebase.                                                                            |
| DONE     | Help         | Help Ecosystem    | Build the DRY help content system: field tooltips, parameter docstrings/schemas, and the right-side context-sensitive Help tab. (Consolidated) |
| P3       | UX           | DEM Files         | DEM panel with drag and drop                                                                                                                   |
| P4       | Code Quality | Architecture      | Review large modules for refactoring (splitting UI from serialization/state to keep modules under 500 lines).                                  |
| P4       | Code Quality | Dependency Graph  | Enhance the "Uses" system to also support bidirectional "Used-by" tracking.                                                                    |
| P4       | Render       | Noise             | Evaluate moving noise sample previews directly into the Render tab.                                                                            |
| P3       | UX           | Onboarding / UX   | New project wizard — a relatively simple UI to bootstrap a new terrain project.                                                                |
| P4       | UX           | UI Controls       | Comboboxes for selection should support a meta parameter to enforce alphabetical sorting.                                                      |
| P5       | UX           | UI Customization  | Use meta flags to conditionally hide sections (e.g., `blend_editor`).                                                                          |
| DONE     | UX           | Palette System    | Add palette editor.                                                                                                                            |
| DONE     | UX           | UI Polish         | Fix layout spacing on the Blend tab.                                                                                                           |
| P2       | UX           | Intelligent Combo | Replace blank fields with corresponding item combobox                                                                                          |

Cleanup WaterOsmExtract pipeline to be generic:

rename step from Hydro-WaterOsmExtract to Hydro-OsmWaterToGpkg
    High-resolution water extraction::

        osm-to-gpkg input.osm.pbf water.gpkg \
            --layer multipolygons --name water --t-srs EPSG:3857 \
            --include a/natural=water --include a/waterway=riverbank \
            --include a/landuse=reservoir \
            --exclude a/intermittent=yes --exclude 'a/seasonal!=no' \
            --min-area-m2 20000 \
            --area-exempt-tag waterway=riverbank \
            --area-exempt-tag water=river

    Low-resolution profile: bypass OSM extraction while producing the same
    downstream layer contract (a valid empty GeoPackage)::

        osm-to-gpkg input.osm.pbf water.gpkg \
            --name water --t-srs EPSG:3857 --empty-layer MultiPolygon