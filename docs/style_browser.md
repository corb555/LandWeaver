# LandWeaver StyleBrowser Requirements

## 1. Purpose

**LandWeaver StyleBrowser** is a utility for discovering, previewing, downloading, and installing LandWeaver style
packs.

It is intended to make complex multi-file style configurations easy to browse and reuse. Instead of manually assembling
multiple
YAML files, a user should be able to view available style packs, inspect screenshots and metadata, download a selected
pack as a
ZIP, and install it locally as a starting point for further customization.

## 2. Goals

The StyleBrowser must:

* browse a catalog of available LandWeaver style packs from a single GitHub Style repository
* present each pack as a self-contained style package
* display preview images and descriptive metadata
* allow the user to download and install a pack as a ZIP
* provide a clean starting point such as `USWestNatural` that the user can then tweak locally
* keep the distribution model simple and Git-friendly

## 3. Catalog Model

The system will use:

* **one style-pack catalog repository**
* **a top-level `index.yml`**
* **each style pack in its own folder**
* **per-pack ZIP assets published by release automation**

This structure is the required packaging and distribution model.

## 4. Repository Requirements

The style catalog repository must serve as the single source of truth for published style packs.

### 4.1 Repository contents

The repository must contain:

* a top-level `index.yml`
* one folder per style pack
* documentation and preview assets inside each style-pack folder
* release automation that publishes downloadable ZIP assets for each pack

### 4.2 Repository purpose

The repository is not just source storage. It must support:

* machine-readable discovery
* human-readable browsing
* stable downloadable package assets
* versioned pack publishing

## 5. Top-Level `index.yml` Requirements

A top-level `index.yml` is required so the StyleBrowser can discover packs without guessing folder structure.

### 5.1 Purpose

`index.yml` must act as the catalog entry point for the app.

### 5.2 Required functions

It must allow the app to:

* enumerate all published packs
* display pack names and summaries
* locate each pack folder
* locate preview image
* locate README and manifest files
* locate the downloadable ZIP asset for each pack
* determine compatibility/version metadata

### 5.3 Required metadata per pack

Each pack entry in `index.yml` should include at minimum:

* pack id
* display name
* short description
* version
* pack folder path
* manifest path
* README path
* primary preview image path
* ZIP download URL
* compatible LandWeaver version or version range

### 5.4 Optional metadata

Optional but recommended fields include:

* author
* tags
* region
* category
* date published
* date updated
* secondary preview images
* status such as stable, beta, deprecated

## 6. Style-Pack Folder Requirements

Each style pack must exist in its own folder.

Example:

```text
USWestNatural/
  manifest.yml
  README.md
  preview/
    z6_sample.png
    z10_sample.png
  config/
    land_weaver_settings.yml
    biome.yml
    theme_render.yml
    noise_profiles.yml
    tiering.yml
    colors.yml
```

### 6.1 Folder-level requirements

Each pack folder must be self-contained and must include:

* `manifest.yml`
* `README.md`
* `preview/`
* `config/`

### 6.2 `manifest.yml` requirements

Each pack must include a machine-readable manifest describing:

* pack id
* display name
* version
* description
* compatible LandWeaver version or version range
* included config files
* primary entry config
* target region or intended use
* dependencies or assumptions, if any

### 6.3 `README.md` requirements

Each pack must include a README for human users. It should describe:

* what the style is intended to do
* what region or terrain it was designed for
* aesthetic goals
* major configuration components
* required input assumptions
* how to tweak the style after installation

### 6.4 Preview requirements

Each pack must include at least one preview image.

Recommended:

* one overview image
* one medium zoom sample
* one close-in detail sample

### 6.5 Config requirements

The `config/` directory must contain the YAML files required for the style pack to function as a usable starting point.

## 7. ZIP Packaging Requirements

Each style pack must be downloadable as its own ZIP asset.

### 7.1 Why ZIP assets are required

The app must not need to download the entire catalog repository just to install one pack.

### 7.2 ZIP contents

Each ZIP asset must contain exactly one self-contained style-pack folder with its required files.

### 7.3 ZIP naming

ZIP filenames should be stable and predictable, for example:

* `USWestNatural-1.0.0.zip`
* `SedonaNatural-1.2.0.zip`

### 7.4 ZIP integrity

The catalog should provide enough metadata for the app to verify that:

* the asset exists
* the version matches the catalog entry
* the contents correspond to the declared pack

## 8. Release Automation Requirements

Release automation is required to publish per-pack ZIP assets.

### 8.1 Required automation behavior

Release automation must:

* package each style-pack folder into its own ZIP
* publish those ZIPs as release assets
* update or validate `index.yml`
* ensure pack metadata and downloadable assets stay in sync

### 8.2 Validation during release

The release process should validate:

* required files exist in each pack
* `manifest.yml` is present and valid
* preview files referenced by the catalog exist
* config files referenced by the manifest exist
* ZIP output structure is correct

### 8.3 Failure behavior

Release automation must fail if:

* a pack is missing required files
* `index.yml` references invalid paths
* a pack cannot be packaged cleanly
* required metadata is missing

## 9. StyleBrowser Application Requirements

## 9.1 Discovery

The app must:

* fetch the top-level `index.yml`
* parse the list of published packs
* display packs without scanning arbitrary repository folders

## 9.2 Browsing

The app must allow the user to:

* browse all available packs
* view pack name, description, and version
* view preview images
* open or display pack README content
* filter or sort packs in the future

## 9.3 Download and install

The app must allow the user to:

* select a style pack
* download its ZIP asset
* extract it into a local styles directory
* make the installed pack available for use and local editing

## 9.4 Local workflow

After installation, the user must be able to:

* inspect the installed YAML files
* modify them locally
* use the pack as a starting point for custom work

The StyleBrowser is not required to enforce immutability of installed packs.

## 10. Non-Goals

The first version does not need to:

* support publishing from the app
* support editing GitHub-hosted packs directly
* support partial pack downloads from repository folders
* infer packs by crawling arbitrary repository structure
* manage complex dependency graphs between packs

## 11. Design Principles

The system should follow these principles:

* **simple catalog model**
* **self-contained style packs**
* **stable machine-readable metadata**
* **human-readable documentation**
* **download only what the user selects**
* **GitHub as the source of truth**
* **local tweakability after install**

## 12. Summary

LandWeaver StyleBrowser should be built around a simple, explicit package distribution model:

* one GitHub catalog repo
* one top-level `index.yml`
* one folder per style pack
* one ZIP asset per pack published through release automation

This gives LandWeaver users an easy way to browse and install high-quality starter styles such as `USWestNatural`, while
keeping
the packaging system maintainable, versioned, and easy to automate.
