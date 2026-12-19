"""LandWeaver-specific preview actions on the shared LiteBuild workspace."""
from __future__ import annotations

from pathlib import Path
import json
from tempfile import NamedTemporaryFile

from PySide6.QtCore import QUrl, QSignalBlocker, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton

from LiteBuild.build_engine import BuildEngine
from LiteBuild.build_planner import BuildPlanner
from geo_framework.litebuild_client.build_status_model import COMPLETE
from geo_framework.litebuild_tab.litebuild_tab import BuildTab
from landweaver.helper.image_area import ImageArea, ImageState
from landweaver.workspace.dem_panel import DemPanel
from landweaver.configuration.build_preview_controller import (
    BuildPreviewController, BuildPreviewPlan,
)

FOCUS_STATE = Path('config') / '.build_preview_focus.json'


class BuildPreviewTab(BuildTab):
    """Add geographic preview execution without changing the build engine."""

    def init_ui(self) -> None:
        """Add fixed-size preview controls and target output presentation."""
        self.preview_controller = BuildPreviewController()
        self._preview_plan: BuildPreviewPlan | None = None
        self._preview_output: Path | None = None
        self._focus_by_profile: dict[str, str | None] = {}
        self._focus_profile = ''
        self._focus_valid = True
        self._focus_state_error = False
        self.preview_button = None
        super().init_ui()
        self.dem_panel = DemPanel(self.settings_panel, self, console_service=self._console)
        self.dem_panel.busy_changed.connect(self._dem_download_busy_changed)
        right_panel = self.settings_panel.errors_side
        tabs = right_panel.tabs
        tabs.insertTab(tabs.indexOf(right_panel.help_page), self.dem_panel, 'DEM')
        row = QHBoxLayout()
        self.preview_button = QPushButton('Preview')
        self.preview_button.setToolTip('Build the configured target at Medium preview extent.')
        self.focus_combo = QComboBox()
        self.focus_combo.setMinimumWidth(180)
        self.focus_combo.setToolTip('Select a geographic focus. Preview remembers the last requested focus for this profile.')
        self.refresh_focus_button = QPushButton('Refresh Focus')
        row.addWidget(self.preview_button)
        row.addWidget(QLabel('Focus:'))
        row.addWidget(self.focus_combo)
        row.addWidget(self.refresh_focus_button)
        row.addStretch(1)
        self.action_panel.add_layout(row)
        self.preview_output_label = QLabel()
        self.preview_output_label.setWordWrap(True)
        self.preview_output_label.setTextFormat(Qt.TextFormat.PlainText)
        self.preview_output_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.preview_output_label.hide()
        self.open_preview_output = QPushButton('Open Preview Output')
        self.open_preview_output.hide()
        self.results_layout.insertWidget(0, self.preview_output_label)
        self.results_layout.insertWidget(1, self.open_preview_output)
        self.preview_image = ImageArea(self)
        self.preview_image.hide()
        self.results_layout.insertWidget(self.results_layout.count() - 1, self.preview_image, stretch=1)
        self.results_layout.setStretch(self.results_layout.count() - 1, 0)
        self.preview_button.clicked.connect(self.run_preview)
        self.refresh_focus_button.clicked.connect(self.refresh_preview_focus)
        self.profile_combo.currentTextChanged.connect(self.refresh_preview_focus)
        self.focus_combo.activated.connect(lambda _index: self._update_profile_build_availability())
        self.open_preview_output.clicked.connect(self._open_output)
        self._load_focus_state()

    def showEvent(self, event) -> None:
        """Refresh external bookmark edits when returning to Build."""
        super().showEvent(event)
        if not self.litebuild_process.is_running:
            self.refresh_preview_focus()

    def _load_focus_state(self) -> None:
        """Read last requested preview focuses; report invalid state explicitly."""
        if not FOCUS_STATE.exists():
            return
        try:
            value = json.loads(FOCUS_STATE.read_text(encoding='utf-8'))
            if not isinstance(value, dict) or any(
                not isinstance(k, str) or (v is not None and not isinstance(v, str))
                for k, v in value.items()
            ):
                raise ValueError('Expected profile-to-bookmark mapping.')
            self._focus_by_profile = value
        except (OSError, ValueError) as exc:
            self._focus_state_error = True
            self.error_message(f'Cannot read preview focus settings: {exc}; select a focus explicitly.')

    def _save_focus(self) -> None:
        """Persist the focus requested by Preview, regardless of build outcome."""
        if not self._focus_profile or self.focus_combo.currentIndex() < 0:
            return
        self._focus_by_profile[self._focus_profile] = self.focus_combo.currentData()
        pending = None
        try:
            with NamedTemporaryFile(mode='w', encoding='utf-8', dir=FOCUS_STATE.parent,
                                    prefix='.focus-', delete=False) as stream:
                pending = Path(stream.name)
                json.dump(self._focus_by_profile, stream, indent=2, ensure_ascii=False)
            pending.replace(FOCUS_STATE)
            self._focus_state_error = False
        except OSError as exc:
            self.error_message(f'Cannot save preview focus settings: {exc}')
        finally:
            if pending is not None:
                pending.unlink(missing_ok=True)
        self._update_profile_build_availability()

    def refresh_preview_focus(self, *_args) -> None:
        """Refresh committed project bookmarks without silently changing focus."""
        if self.preview_button is None:
            return
        profile = self.profile_combo.currentText().strip()
        self._focus_profile = profile
        self._focus_valid = True
        with QSignalBlocker(self.focus_combo):
            self.focus_combo.clear()
            if profile:
                self.focus_combo.addItem('Center', None)
                try:
                    for bookmark in self.preview_controller.bookmarks.list_bookmarks(profile):
                        self.focus_combo.addItem(bookmark.name, bookmark.name)
                except Exception as exc:
                    self._focus_valid = False
                    self.error_message(f'Cannot load preview bookmarks: {exc}')
                selected = self._focus_by_profile.get(profile)
                if selected is not None:
                    index = self.focus_combo.findData(selected)
                    if index < 0:
                        self.focus_combo.addItem(f'{selected} (missing)', selected)
                        index = self.focus_combo.count() - 1
                    self.focus_combo.setCurrentIndex(index)
                elif self._focus_state_error:
                    self.focus_combo.setCurrentIndex(-1)
        self._update_profile_build_availability()

    def _update_profile_build_availability(self) -> None:
        super()._update_profile_build_availability()
        if self.preview_button is None:
            return
        allowed = (self._actions_enabled and self._profile_build_allowed
                   and self.profile_combo.count() > 0)
        self.preview_button.setEnabled(allowed and self._focus_valid
                                       and self.focus_combo.currentIndex() >= 0)
        self.focus_combo.setEnabled(allowed)
        self.refresh_focus_button.setEnabled(allowed)

    def _dem_download_busy_changed(self, busy: bool) -> None:
        """Prevent simultaneous source downloads and LiteBuild execution."""
        self.set_buttons_enabled(not busy)
        self.settings_panel.set_read_only_mode(
            busy, 'DEM download in progress — configuration is read-only.' if busy else None)

    def set_buttons_enabled(self, enabled: bool) -> None:
        """Keep the acquisition action synchronized with LiteBuild controls."""
        super().set_buttons_enabled(enabled)
        if hasattr(self, 'dem_panel'):
            self.dem_panel.set_build_available(enabled)

    def set_target_profiles(self, profiles, groups) -> None:
        super().set_target_profiles(profiles, groups)
        self.refresh_preview_focus()

    def run_preview(self) -> None:
        """Prepare and launch the explicit saved PROJECT.TARGET_STEP."""
        if (self.litebuild_process.is_running or not self._actions_enabled
                or not self._profile_build_allowed):
            return
        profile = self.profile_combo.currentText().strip()
        if not profile or not self._focus_valid or self.focus_combo.currentIndex() < 0:
            self.error_message('Select a valid preview profile and focus.')
            return
        # Remember the request before save protection or refresh can reset the
        # selector, and independently of preparation or execution success.
        self._save_focus()
        if not self.save_if_dirty():
            return
        if self.profile_combo.currentText().strip() != profile:
            self.error_message('The selected profile changed; request Preview again.')
            return
        self.refresh_preview_focus()
        if not profile or not self._focus_valid or self.focus_combo.currentIndex() < 0:
            self.error_message('Select a valid preview profile and focus.')
            return
        try:
            engine = BuildEngine.from_file(str(self.pipeline_config_path))
            target = engine.config['PROJECT']['TARGET_STEP']
            plan = self.preview_controller.prepare(
                self.pipeline_config_path, profile, target,
                bookmark_name=self.focus_combo.currentData(),
            )
            generated_engine = BuildEngine.from_file(str(plan.config_path))
            resolved = BuildPlanner(generated_engine.config, {}).resolve_workflow(
                plan.profile_name, plan.target_step)
            output = Path(resolved.command_map[plan.target_step]['output'])
        except Exception as exc:
            self.error_message(f'Cannot prepare Build Preview: {exc}')
            return
        self.preview_image.clear_image()
        self.preview_image.hide()
        self._preview_plan = plan
        self._preview_output = output
        self.preview_output_label.setText(f'Preview — {plan.profile_name} / {target}\n{output}')
        self.preview_output_label.show()
        self.open_preview_output.hide()
        self._region_layout()
        if not self._run_command('--profile', plan.profile_name,
                                 extra_args=['--step', plan.target_step],
                                 config_path=plan.config_path):
            self._preview_plan = None
            self._preview_output = None
            self.preview_output_label.setText('Preview could not start.')

    def _reload_manifest(self) -> None:
        """While a preview is active, show its own manifest, not production's."""
        plan = self._preview_plan
        if plan is None:
            super()._reload_manifest()
        else:
            super()._reload_manifest(config_path=plan.config_path,
                                     profile_name=plan.profile_name,
                                     target_step=plan.target_step)

    def _process_finished(self, exit_code: int) -> None:
        plan, output = self._preview_plan, self._preview_output
        super()._process_finished(exit_code)
        self._preview_plan = None
        if plan is not None:
            successful = exit_code == 0 and self.build_status_model.build_state == COMPLETE
            available = successful and output is not None and output.exists()
            self.open_preview_output.setVisible(available)
            outcome = 'Complete' if successful else 'Not completed'
            if available and output.suffix.lower() in {'.tif', '.tiff'}:
                try:
                    self.preview_image.set_raster(output, ImageState.PREVIEW)
                    self.preview_image.show()
                except (OSError, ValueError) as exc:
                    self.warning_message(f'Cannot display preview raster: {exc}')
            self.preview_output_label.setText(f'Preview — {outcome}: {plan.profile_name} / {plan.target_step}\n{output}')

    def _open_output(self) -> None:
        if self._preview_output is not None and self._preview_output.exists():
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._preview_output.resolve()))):
                self.error_message(f'Cannot open {self._preview_output}')

    def _run_command(self, target_option, target_name, extra_args=None, *, config_path=None):
        # Production runs never display a stale preview result.
        if (self.litebuild_process.is_running or not self._actions_enabled
                or self.dem_panel.busy):
            return False
        if config_path is None:
            self.preview_image.clear_image()
            self.preview_image.hide()
            self._preview_plan = None
            self._preview_output = None
            self.preview_output_label.hide()
            self.open_preview_output.hide()
        return super()._run_command(target_option, target_name, extra_args, config_path=config_path)
