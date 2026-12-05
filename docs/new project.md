
# Create New Project

Create a new project from an application-owned project template.

## Purpose

The project creator creates the directories and configuration files required for
new projects that use LiteBuild and our YMLEditor. It creates the
template-defined directory structure and copies the supplied starter
configuration files.

This provides a known-good starting structure rather than requiring the user to
build a project from scratch.

This is useful because:

- Our YMLEditor can modify, duplicate, and delete existing sections, but it
  cannot create new sections from scratch.
- LiteBuild-based project configuration is sufficiently complex that starting
  from a small, valid project is easier and safer than constructing one manually.
- A standard scaffold establishes conventions that can later be checked by the
  project-validation system.

## Setup

The user supplies:

- Project name
- Parent directory

Each application owns and packages its own project template resources, including:

- `new_project.yml`
- Starter configuration files
- Any sample files required by the starter project

These resources are installed with the application package through PyPI.

## `new_project.yml`

Each application provides a `new_project.yml` resource describing the project
structure to create.

The definition includes:

- Directories to create
- Resource files to copy
- Destination filenames
- Project-name substitutions where required

For example, `<project>` in a destination filename is replaced with the supplied
project name.

# Example new_project.yml
```yaml
directories:
  - cache
  - config
  - build/<project>/interim
  - scripts
  - input/sources

files:
  - source: templates/render.yml
    target: config/<project>_render.yml
  - source: templates/build.yml
    target: config/BUILD_<project>.yml
  - source: templates/settings.yml
    target: config/land_weaver_settings.yml
```

## Creation Rules

Given:

```text
project_name = geology
parent_dir = /Projects
```

the creator builds:

```text
/Projects/geology/
```

Before creating anything, it verifies that none of the project-owned destination
paths already exist.

If the target project directory or any destination file/directory already exists,
project creation fails without modifying the filesystem.

The operation must not partially overwrite or merge into an existing project.

# Examples

# LandWeaver Project

## Directories

```text
cache/
config/
build/
scripts/
input/
input/sources/
```

## Config and Sample Files

```text
config/<project>_render.yml
config/BUILD_<project>.yml
config/land_weaver_settings.yml
config/sample_color_ramp.txt
```

The starter render and build configurations should be small but valid.

They should contain representative sections that the YAML editor can duplicate
and modify rather than requiring the user to create section structures manually.

# Data Pipeline Project

## Directories

```text
cache/
config/
build/<project>/markers/
build/<project>/training/
build/<project>/interim/
scripts/
input/
input/sources/
```

## Config Files

```text
config/BUILD_ranking.yml
config/db_config.yml
config/tier_separation.yml
```

## Sample Configuration Set

Provide one complete example category, such as `placenames`, containing:

```text
placenames_features.yml
placenames_sub_category_weights.yml
placenames_item_name_weights.yml
placenames_text_frequency.yml
placenames_model.yml
placenames_tiers.yml
```

The sample provides valid structures that can be duplicated and modified for new
categories.

# Safety

Project creation must be non-destructive.

Before performing any filesystem changes:

1. Validate the project name and parent directory.
2. Resolve every destination path.
3. Verify that no destination path already exists.
4. Verify that all required packaged resources are available.
5. Only after all checks succeed, create directories and copy files.

If any validation or copy operation fails, report the specific path or resource
that caused the failure.

The project creator must never overwrite an existing file or merge into an
existing project directory.

