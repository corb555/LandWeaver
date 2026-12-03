from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Final

from PySide6.QtCore import QSortFilterProxyModel
from PySide6.QtWidgets import (QApplication, QFileDialog, QMessageBox, )
from landweaver.configuration.build_preview_controller import is_preview_config

from landweaver.application.app_main_weaver import MainWindow

# Application Identity & Window Constraints
APP_NAME: Final[str] = "Land Weaver"
WINDOW_TITLE: Final[str] = "Land Weaver"
DEFAULT_WIDTH: Final[int] = 1600
DEFAULT_HEIGHT: Final[int] = 1200
MIN_WIDTH: Final[int] = 900
MIN_HEIGHT: Final[int] = 500

ORGANIZATION_NAME: Final[str] = "LandWeaver"

WORKSPACE_NAMES: Final[tuple[str, ...]] = ("config", "render", "noise", "palette", "blend", "build")
RENDER_CONFIG_WORKSPACES: Final[frozenset[str]] = frozenset(
    {"config", "render", "noise", "palette", "blend"})
PIPELINE_WORKSPACES: Final[frozenset[str]] = frozenset({"render", "build", "blend"})


class _AuthoritativeConfigFilter(QSortFilterProxyModel):
    """Exclude reserved generated BUILD configurations from the picker."""

    def filterAcceptsRow(self, row, parent):
        model = self.sourceModel()
        index = model.index(row, 0, parent)
        return not is_preview_config(model.fileName(index)) or model.isDir(index)


def _select_yaml_file(title: str, filters: str, *, pipeline: bool = False) -> str | None:
    """Select an authoritative project configuration."""
    dialog = QFileDialog(None, title, str(Path('config')), filters)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    if pipeline:
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
        proxy = _AuthoritativeConfigFilter(dialog)
        dialog.setProxyModel(proxy)
    if not dialog.exec():
        return None
    filename = dialog.selectedFiles()[0]
    if pipeline and is_preview_config(filename):
        QMessageBox.warning(None, title, 'Generated preview configurations cannot be edited.')
        return None
    return filename


def _parse_workspace_names(value: str) -> set[str]:
    """Parse and validate a comma-separated workspace list for --tabs."""
    names = {item.strip().lower() for item in value.split(",") if item.strip()}
    unknown = names - set(WORKSPACE_NAMES)

    if unknown:
        valid = ", ".join(WORKSPACE_NAMES)
        invalid = ", ".join(sorted(unknown))
        raise argparse.ArgumentTypeError(
            f"Unknown workspace(s): {invalid}. Valid workspaces: {valid}.")

    if not names:
        raise argparse.ArgumentTypeError("At least one workspace must be enabled.")

    if "config" in names and "render" in names:
        raise argparse.ArgumentTypeError(
            "'config' and 'render' are mutually exclusive because both use the same workspace.")

    return names


def _parse_args() -> argparse.Namespace:
    """Parse startup configuration and workspace-selection arguments."""
    parser = argparse.ArgumentParser(description="LandWeaver Map Generator")
    parser.add_argument("--render", help="Path to LandWeaver render configuration YAML file.")
    parser.add_argument("--pipeline", help="Path to LandWeaver pipeline configuration YAML file.")
    parser.add_argument("--tabs", type=_parse_workspace_names,
        default={"render",  "palette", "blend","theme", "noise","build"},
        help=("Comma-separated workspaces to enable: "
              "config,render,noise,palette,blend,build. "
              "'config' opens the Render workspace in Edit Only mode."), )
    return parser.parse_args()


def main() -> int:
    """Create the application shell, resolve required paths, and start the Qt event loop."""
    args = _parse_args()
    enabled_workspaces = args.tabs
    app = QApplication(sys.argv)

    render_config_required = bool(enabled_workspaces & RENDER_CONFIG_WORKSPACES)
    pipeline_required = bool(enabled_workspaces & PIPELINE_WORKSPACES)

    render_config_filename = args.render
    if render_config_required and render_config_filename is None:
        render_config_filename = _select_yaml_file("Select Render Configuration",
            "YAML Files (render*.yml render*.yaml)", )
        if render_config_filename is None:
            return 0

    pipeline_filename = args.pipeline
    if pipeline_required and pipeline_filename is None:
        pipeline_filename = _select_yaml_file("Select Pipeline Configuration",
            "YAML Files (BUILD_*.yml BUILD_*.yaml)", pipeline=True)
        if pipeline_filename is None:
            return 0

    if pipeline_filename is not None and is_preview_config(pipeline_filename):
        QMessageBox.warning(None, "Pipeline Configuration", "Generated preview configurations cannot be edited.")
        return 1

    enabled_workspaces = enabled_workspaces.union(RENDER_CONFIG_WORKSPACES)
    window = MainWindow(render_config_filename=render_config_filename,
        pipeline_filename=pipeline_filename, enabled_workspaces=enabled_workspaces, )

    # Runtime services are scheduled by their owning workspaces and cannot start
    # until the Qt event loop begins, after the window has been shown.
    window.show()
    return app.exec()


if __name__ == "__main__":
    main()
