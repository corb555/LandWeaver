# LandWeaver Change Log

## 2026-12-17

<!-- deployment:df6990b07556c38c8ef8e40cb53405ed1306e8cad8d9c1e69d71002ce61977d8 -->
### 17:02 — Finish generic URL catalog documentation

Remove DEM, cart and profile assumptions from URL catalog documentation and diagnostics; describe the plain-text input format, snapshot contract, destination checks and delegation to the generic downloader. Preserve the renamed name property and add a static DownloadSummary return annotation without changing transfer behavior.

1 modified file

- ` landweaver/configuration/url_catalog.py ` — Modified


<!-- deployment:3e042e388f692bda0fb033bc2ca7f3b65d85236ca506f09f758bcef1ff4bb771 -->
### 14:45 — Clarify URL-list acquisition documentation

Define cart and catalog terminology, the text input contract, snapshot and filename validation, generic downloader integration, and shared BUILD directory configuration. Describe actual behavior without restricting supported inputs to a particular provider or file format.

2 modified files

- ` landweaver/configuration/dem_catalog.py ` — Modified
- ` landweaver/configuration/dem_acquisition_config.py ` — Modified


<!-- deployment:53eb74bf13b8139658735b15080dcbbb32908a5739bea448f41b43e4e652a480 -->
### 00:26 — DEM extent selection — Step 3

Prepare a temporary catalog-associated geographic extent using USGS clipboard coordinates, canonical CRS resolution, basic validation and optional raster estimates. Keep profile creation and coverage validation deferred.

1 modified file · 2 added files

- ` landweaver/workspace/dem_panel.py ` — Modified
- ` landweaver/configuration/dem_extent.py ` — Added
- ` tests/test_dem_extent.py ` — Added


<!-- deployment:8f048e5e2ca7bb6133247279e9c450f1720c7639d723ea4530c6c61ba1b63b46 -->
### 00:14 — DEM download progress and status colors

Display distinct source file progress during acquisition and reuse shared buildStatus styling for Ready, Downloading, Complete and Failed. Preserve console logging and download behavior.

1 modified file

- ` landweaver/workspace/dem_panel.py ` — Modified


<!-- deployment:ebfaa58ad88d32757d3025b90c78bbdaae150b4ceb331999a0317cd1e56d5b1b -->
### 00:07 — Simplify DEM download status and route details to Console

Display Ready, Downloading, Complete or Failed in the acquisition panel. Route downloader messages and final results to the existing application Console while preserving download behavior and configuration diagnostics.

2 modified files

- ` landweaver/workspace/dem_panel.py ` — Modified
- ` landweaver/workspace/build_preview_tab.py ` — Modified


## 2026-12-16

<!-- deployment:aad2482368bf962d7efceb15fb167e9f74ebe402dbeeabd31591c995e81a5a07 -->
### 23:58 — DEM catalog acquisition (Step 2)

Monitor configured USGS cart directory, select and parse text carts, open USGS National Map, and download source files asynchronously through GeoRasterTools into configured DIR.INPUT. Preserve cart contents and selection, expose explicit overwrite, report results and prevent simultaneous LiteBuild execution. Protect window shutdown during a download. Add catalog and downloader-adapter regression tests. Extent processing and profile insertion remain deferred.

3 modified files · 2 added files

- ` landweaver/workspace/dem_panel.py ` — Modified
- ` landweaver/workspace/build_preview_tab.py ` — Modified
- ` landweaver/application/app_main_weaver.py ` — Modified
- ` landweaver/configuration/dem_catalog.py ` — Added
- ` tests/test_dem_catalog.py ` — Added


<!-- deployment:bb2629d718d92306215a3c0f472e42ff6964dc90e0b769f7b3a7066872b326ce -->
### 23:44 — Integrate DEM workspace shell (Step 1)

Add a DEM subtab before Help in the existing Build workspace. Display DEM Acquisition and Profile Creation sections and resolve shared DIR.INPUT and DIR.USGS_CARTS from the validated current configuration using LiteBuild namespace resolution. Report missing or invalid paths locally without saving or modifying configuration. Preserve existing splitter preferences and all build behavior. Include directory-resolution regression tests. Catalog monitoring, downloads, extent parsing and profile creation are deferred.

1 modified file · 3 added files

- ` landweaver/workspace/build_preview_tab.py ` — Modified
- ` landweaver/workspace/dem_panel.py ` — Added
- ` landweaver/configuration/dem_acquisition_config.py ` — Added
- ` tests/test_dem_acquisition_config.py ` — Added


## 2026-12-11

<!-- deployment:f7b076a3d910e97b71ab147ac3c884b2101115b27f919d68b6eae5ae7cfd3b2e -->
### Add Pixel Trace step descriptions

Append the current render configuration step description to the pipeline table; retain compact buffer widths and wrap descriptions.


<!-- deployment:5f3968869fa09ca962efcb31db3f105074a5d35875fba7a67acb88b8b965e45e -->
### Compact Pixel Trace layout

Display six surface swatches per row without RGB labels, remove the redundant Surface pipeline column, and use equal compact buffer column widths. Preserve surface step rows, factors and RGB tooltips.


<!-- deployment:39384998997f3a16e88be8d5a185521d0590f6b4b760d53b7105e58733283a9c -->
### Refresh palette inspection after Trace

Reuse Inspect source sampling and displayed RGB sampling after successful Trace preview loading, without navigating away from Render.


<!-- deployment:019f2edeb92e871d20212deb076846b6710302fff4c79a846ea6a89ab8245b63 -->
### Pixel Trace Phase 3

Trace workspace and effective-factor diagnostics.


<!-- deployment:e436699e94ca2bd04804a872ad805816c4ee91f92b6a10a1153e555b47e6f3f4 -->
### Pixel Trace Phase 2 — server trace processing

Load diagnostic JSON for successful correlated Trace requests; retain results across ordinary renders and clear them for a new Trace or profile change.


<!-- deployment:9ce7b9a73b94134b9a2736ebf01706a94343271b22ef5f4ef3bad641429f95de -->
### Pixel Trace phase 1

Add geographic trace target selection, preview request protocol and crosshair lifecycle. Trace renders remain ordinary previews; no diagnostic collection or JSON output.


<!-- deployment:faf1bad9fefe9bce767173ef6a9de1f9ed583f30b79de1a77f3a068b65c5aca6 -->
### Show sampled and blended inspection colors

Capture the displayed RGB at the selected render point, including applied Photo Finish, and show it beside the live palette blend. Preserve the existing inspection signal and single-palette behavior.


<!-- deployment:ca7617a5f8dfd64daa1e40053ac57722bc0463763f1e6dec47def5607013ef8c -->
### Restore vegetation slider inspection

Normalize density factors for palette inspection before spatial clustering. Preserve mapped-signal contrast behavior.


## 2026-12-09

<!-- deployment:39ee779098661afdae777e884bf6c0f489d80797fdbaaae7ff743475169fdf8c -->
### Enlarge HSV shift dialog controls

Increase HSV spin box size, up/down button hit targets, numeric font size and grid spacing. Preserve ranges, increments and palette behavior.


## 2026-12-08

<!-- deployment:d424944519df9b78baa4a29a489f50dba870f21cea2ff49b849b15b78f0631e5 -->
### Restore pipeline parameter forms

Bind published compositing parameter contracts from the LandWeaverServer catalog to an independent Render editor schema before constructing the settings panel. Preserve operation-specific parameter controls, server validation and YAML fallback when a contract is missing.


## 2026-12-05

<!-- deployment:dda0c89b893377429448680a683e7956e9ab2cfaf92b1c16d134f6eaa81c52f2 -->
### Map LiteBuild shared and command-specific help (Step 6B)

Register the LiteBuild catalog, map structural Build sections to their shared source topics, isolate option-field help and resolve the explicit mkdir prelude before registered GeoSuite commands. Preserve Render mappings.


<!-- deployment:7a04790b51c9165e6ad89a829eda526eef04fd91120dcececb762043a48cca31 -->
### Document application metadata (Step 5B)

Document the blend editor, point inspection and theme registry configuration at their existing source owners, and map theme_registry to ThemeTab.


<!-- deployment:5ea390181922fd9140a171e0cae4da68d764a2dd04998e1d3e0f760cac46ec84 -->
### Map shared configuration documentation (Step 5A.3)

Use renamed render operations and shared specification topics in help resolution, retaining operation-specific tooltip precedence and existing Build mappings.


<!-- deployment:fb017e8a4cc3d04d45819ae64af0a315345f302f07b2b8c48faf8ba7497c578e -->
### Repair LandWeaver help resolution (Step 1A)

Register the four application documentation catalogs for both editors, correct external command and source resolver keys, restore density and cliff-mask help, connect blend palette and inspection topics, expose unmapped operations, use exact configuration keys, and resolve workflow command metadata for shared parameters and profile overrides. GeoFramework tooltip integration follows in Step 1B.


## 2026-12-04

<!-- deployment:0679d969a161cd9a327b3e1a4c79698f539d240b5a4435282d94536ef724609a -->
### Register LandWeaver configuration history directories

Register the project configuration directory and explicit render, pipeline and theme configuration locations with GeoFramework shutdown cleanup.

