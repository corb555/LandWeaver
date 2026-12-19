# GeoSuite project roadmap

**December 19, 2026 · USWest baseline**

The current system can load OSM data from a cold start and produce a high-quality USWest render. Preserve that working state first. Then verify that someone starting with a clean machine can install GeoSuite, create a map and publish it.

| Phase | Milestone | Evidence |
| --- | --- | --- |
| 1 | Archive current state | A retrievable snapshot and a live USWest map |
| 2 | Engineering quality and distribution | Automated checks, build provenance and PyPI releases |
| 3 | Installation and portability | A documented cold bootstrap on macOS and Linux |
| 4 | New Map | Three working starter pipelines with editable profiles |
| 5 | Iceland | A second geographic pipeline built with New Map |
| 6 | Standard geology layers | A repeatable workflow for about six USGS surface types |
| 7 | Documentation and usability | Tested instructions from installation to first render |
| 8 | Public introduction | Published maps, examples and a request for feedback |

## Notes:

finish yaml forms
review toDO
update all docstrings
fix salt lake
move to standard OMT install

## Phase 1 — Archive current state

Keep this snapshot quick. Defer dependency repairs, automated provenance, static analysis and PyPI publication to Phase 2.

### Preserve the working files

- [ ] Capture the current source and configuration files before changing versions, generating documentation or moving directories.
- [ ] Archive `dist/index.html`, the original `simple.json`, referenced custom assets and `good render.webp`.
- [ ] Copy both configuration directories to the main drive and verify the copies before replacing the originals on EXT with symbolic links.

| Existing location on EXT | Main-drive destination |
| --- | --- |
| `map_data/config` | `Documents2/maps/US/map_data/config` |
| `map_raster/config` | `Documents2/maps/US/map_rasters/config` |

Confirm the singular and plural raster directory names on disk before creating the link.

- [ ] Initialize separate Git repositories for the two USWest configuration directories. Create GitHub remotes, commit and push.
- [ ] Run an existing build through the EXT paths to verify the links.

### Snapshot the software

For each package, set the major version, generate the documentation and `README.md`, then commit and push to GitHub. Use a common dated snapshot tag across software and configuration repositories so the matching revisions are easy to find.

- [ ] GeoVectorTools
- [ ] GeoRasterTools
- [ ] GeoFramework
- [ ] LandWeaverServer
- [ ] LandWeaver
- [ ] TileWorks
- [ ] LiteBuild
- [ ] GeoTier
- [ ] ImportanceScore
- [ ] DevTools

### Publish USWest

- [ ] Generate raster PMTiles.
- [ ] Translate a copy of `simple.json` for the production static server.
- [ ] Deploy the map and check terrain, labels and overlays at integer and fractional zooms.

**Done when** the matching software and configuration revisions are retrievable, the original presentation is archived and the production map matches the reference visually.

## Phase 2 — Engineering quality and distribution

### Dependencies and static analysis

- [ ] Use the DevTools Dependency Analyzer to find and fix missing or inconsistent `pyproject.toml` dependencies.
- [ ] Remove imports from applications into library code by moving shared functionality into the appropriate library. Check for remaining cycles.
- [ ] Run Ruff in report-only mode across all packages. Agree on shared rules and fix significant findings. Keep bulk formatting in separate commits.
- [ ] Evaluate Import Linter for dependency boundaries and Pyright for type checking. Record a baseline in DevTools so future runs can identify regressions.

### Automated provenance and environment validation

- [ ] Compare the existing render provenance report with the inputs needed to repeat a build. Check source data revisions, configuration revisions, software versions and output identifiers.
- [ ] Build a validator that checks required packages, external executables and services, logs detected versions and reports missing or incompatible requirements.
- [ ] Reuse the validator’s results in the provenance report. Generate the build record automatically.

### PyPI

- [ ] Derive publication order from the corrected dependency graph.
- [ ] Build wheels and source distributions. Test the built packages in a clean environment without editable installs.
- [ ] Publish to PyPI and verify installation from the published versions.

**Done when** a clean install resolves the published dependencies, the validator identifies missing prerequisites and each render records its build inputs automatically.

## Phase 3 — Installation and portability

- [ ] Write `installation.md` for the key packages as each installation is tested.
- [ ] Bootstrap a clean macOS environment using the published packages and documented prerequisites.
- [ ] Repeat on Linux. Identify and fix assumptions about paths, executables and services.
- [ ] Start with an empty database, load OSM data and render the same small USWest area on both platforms. Jemez is a good candidate.

**Done when** both systems produce a comparable reference render using the written instructions without relying on the development checkout.

## Phase 4 — New Map

Give a newly installed user a working pipeline and matching profiles. Start with complete configuration directories copied from package resources.

| Starter | Cartographic scope | First use |
| --- | --- | --- |
| Small | Basic hypsometric rendering with one palette | Produce a first terrain render |
| Medium | Cross-blend two palettes | Learn how palette interactions affect the map |
| Large | Current USWest configuration | Explore the full production workflow |

- [ ] Preserve Large as the reference and derive Medium and Small by removing unnecessary steps and profiles.
- [ ] Include the matching data pipeline, raster pipeline and profiles with each starter.
- [ ] Let the user choose the starter and destination. Check for conflicts before copying files.
- [ ] Identify the settings that vary by project, including extent, CRS, data sources, resolution and working directories. Make required choices explicit.
- [ ] Validate each copied configuration and run a first build from the installed package.

**Done when** all three starters render successfully and their copied configurations can be edited independently of the packaged resources.

## Phase 5 — Iceland pipeline

Use Iceland as the first geographic test of New Map. Start with Small to isolate data and projection issues before adding palette complexity.

- [ ] Create a fresh project through New Map and configure Iceland’s extent, CRS, European DEM and OSM inputs.
- [ ] Check raster and vector alignment along the coast. Inspect high-latitude scale and shading in steep terrain.
- [ ] Evaluate snow, glaciers and volcanic terrain. Check Icelandic place names and glyph coverage.
- [ ] Record every step that required editing the starter or changing shared code.

**Done when** Iceland builds from its own configuration and any remaining USWest assumptions are identified.

## Phase 6 — Standard geology layers

- [ ] Select a USGS source and approximately six surface types. Document how source attributes map to each class.
- [ ] Build a repeatable workflow for ingestion, classification, styling and display over shaded terrain.
- [ ] Check representative areas for class legibility, unmapped features and loss of relief detail.
- [ ] Test adding one more class through configuration.

**Done when** another surface class can be added without writing a new processing step.

## Phase 7 — Documentation and usability

- [ ] Review each package’s `docs/` directory. Remove obsolete or duplicate material and separate user, integration and developer guidance.
- [ ] Write `usage.md` for key packages. Use Small for the first render, Medium for cross-blending and Large for the complete workflow.
- [ ] Recheck `installation.md` against the cold bootstrap and incorporate lessons from Iceland and geology.
- [ ] Follow the published instructions from a clean install through New Map to a finished render. Correct any undocumented steps.

**Done when** a new user can install GeoSuite, select a starter and render a map using the documentation alone.

## Phase 8 — Public introduction

- [ ] Select representative USWest and Iceland views and prepare example configurations.
- [ ] Verify public map links, installation instructions, usage examples and source attribution.
- [ ] Share the project on Reddit or GIS and cartography forums. Ask for feedback on terrain readability and the first-map experience.
- [ ] Record reproducible issues and prioritize follow-up work.

**Done when** readers can explore the maps, try a starter project and report where they got stuck.
