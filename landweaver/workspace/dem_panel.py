"""DEM catalog acquisition backed by the existing BUILD editor."""
from __future__ import annotations

import logging
from pathlib import Path
from threading import get_ident

from PySide6.QtCore import QFileSystemWatcher, QSignalBlocker, QThread, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton, QApplication,
                               QVBoxLayout, QWidget)

from geo_framework.collapsible_panel import CollapsiblePanel
from geo_framework.status_service import ConsoleService, MessageSeverity
from geo_framework.litebuild_tab.litebuild_settings_panel import BuildSettingsPanel
from landweaver.configuration.dem_acquisition_config import (
    ACQUISITION_DIRECTORIES, resolve_acquisition_directory,
)
from landweaver.configuration.url_catalog import URLCatalog, download_catalog, list_catalogs, read_catalog

from landweaver.configuration.dem_extent import PreparedExtent, parse_geographic_extent, prepare_extent

USGS_EXTENT_TOOL = 'https://ngmdb.usgs.gov/extent'
USGS_NATIONAL_MAP = 'https://apps.nationalmap.gov/downloader/'
CATALOG_RESCAN_MS = 2000
CONSOLE_SOURCE = 'DEM Acquisition'
LOGGER = logging.getLogger(__name__)


class DownloadWorker(QThread):
    """Execute the existing downloader against a fixed catalog snapshot.

    Args:
        catalog: Immutable cart snapshot.
        destination: Resolved input directory.
        overwrite: Whether to replace completed downloads.
        parent: Owning DEM panel.
        console_service: Existing application-wide console publisher.
    """

    file_progress = Signal(int, int)

    def __init__(self, catalog: URLCatalog, destination: Path, overwrite: bool,
                 parent: QWidget, *, console_service: ConsoleService | None) -> None:
        super().__init__(parent)
        self.catalog = catalog
        self.destination = destination
        self.overwrite = overwrite
        self.summary = None
        self.error = ''
        self.console_service = console_service

    def run(self) -> None:
        """Reuse GeoRasterTools; keep Qt widgets on the GUI thread."""
        worker_ident = get_ident()
        console = self.console_service
        expected = set(self.catalog.filenames)
        seen: set[str] = set()
        progress = self.file_progress

        class ConsoleHandler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                if record.thread != worker_ident:
                    return
                # Use the existing downloader's structured log arguments, not
                # catalog line numbers (comments and duplicate URLs are allowed).
                filename = None
                if record.msg == "Downloading (%d): %s" and len(record.args) == 2:
                    filename = record.args[1]
                elif record.msg == "Skipping existing: %s" and len(record.args) == 1:
                    filename = Path(record.args[0]).name
                if filename in expected and filename not in seen:
                    seen.add(filename)
                    progress.emit(len(seen), len(expected))
                if console is None:
                    return
                severity = (MessageSeverity.ERROR if record.levelno >= logging.ERROR else
                            MessageSeverity.WARNING if record.levelno >= logging.WARNING else
                            MessageSeverity.INFO if record.levelno >= logging.INFO else
                            MessageSeverity.DEBUG)
                # ConsoleService publishes a Qt signal to the GUI-thread model.
                console.log(CONSOLE_SOURCE, record.getMessage(), severity)

        logger = logging.getLogger('GeoRasterTools.download_urls')
        handler = ConsoleHandler(logging.INFO)
        previous_level = logger.level
        logger.addHandler(handler)
        # Progress also uses INFO records when no console is attached.
        if logger.getEffectiveLevel() > logging.INFO:
            logger.setLevel(logging.INFO)
        try:
            self.summary = download_catalog(self.catalog, self.destination, overwrite=self.overwrite)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__
        finally:
            logger.removeHandler(handler)
            logger.setLevel(previous_level)
            handler.close()


class DemPanel(QWidget):
    """Monitor carts and acquire source DEMs without modifying BUILD.

    Args:
        editor: Existing authoritative BUILD configuration editor.
        parent: Optional Qt parent.
        console_service: Existing application-wide console publisher.
    """

    busy_changed = Signal(bool)

    def __init__(self, editor: BuildSettingsPanel, parent: QWidget | None = None, *,
                 console_service: ConsoleService | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self.console_service = console_service
        self._status_context: tuple[URLCatalog | None, Path | None] = (None, None)
        self._directories: dict[str, Path] = {}
        self._configuration_issues: tuple[str, ...] = ()
        self._catalog: URLCatalog | None = None
        self._worker: DownloadWorker | None = None
        self._prepared_extent: PreparedExtent | None = None
        self._extent_catalog_path: Path | None = None
        self._build_available = True
        self._catalog_paths: tuple[Path, ...] = ()
        self.setObjectName('demPanel')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self.acquisition_panel = CollapsiblePanel(
            title='DEM Acquisition', parent=self, expanded=True, expand_vertically=False,
        )
        self.profile_panel = CollapsiblePanel(
            title='Profile Creation', parent=self, expanded=True, expand_vertically=False,
        )
        self.directory_labels = {}
        for name in ACQUISITION_DIRECTORIES:
            label = self._label()
            self.directory_labels[name] = label
            self.acquisition_panel.add_widget(label)
        self.config_status = self._label()
        self.acquisition_panel.add_widget(self.config_status)
        actions = QHBoxLayout()
        self.refresh_button = QPushButton('Refresh Configuration')
        self.refresh_button.clicked.connect(self.refresh_configuration)
        actions.addWidget(self.refresh_button)
        actions.addStretch(1)
        self.acquisition_panel.add_layout(actions)

        provider_row = QHBoxLayout()
        self.provider_combo = QComboBox()
        self.provider_combo.addItem('USGS National Map')
        self.website_button = QPushButton('Open Website')
        self.website_button.clicked.connect(self._open_website)
        provider_row.addWidget(self.provider_combo, 1)
        provider_row.addWidget(self.website_button)
        self.acquisition_panel.add_layout(provider_row)
        self.catalog_combo = QComboBox()
        self.catalog_combo.setPlaceholderText('Select a USGS shopping cart')
        self.catalog_combo.currentIndexChanged.connect(self._read_selection)
        self.acquisition_panel.add_widget(self.catalog_combo)
        self.catalog_status = self._label()
        self.acquisition_panel.add_widget(self.catalog_status)
        download_row = QHBoxLayout()
        self.overwrite_check = QCheckBox('Overwrite existing files')
        self.download_button = QPushButton('Download')
        self.download_button.setProperty('primary', True)
        self.download_button.clicked.connect(self.start_download)
        download_row.addWidget(self.overwrite_check)
        download_row.addStretch(1)
        download_row.addWidget(self.download_button)
        self.acquisition_panel.add_layout(download_row)
        self.download_status = self._label()
        self._set_download_status('Ready', 'upcoming')
        self.acquisition_panel.add_widget(self.download_status)

        self.profile_name_label = self._label()
        self.profile_panel.add_widget(self.profile_name_label)
        extent_row = QHBoxLayout()
        self.extent_website_button = QPushButton('Open Extent Tool')
        self.extent_website_button.clicked.connect(self._open_extent_tool)
        self.paste_extent_button = QPushButton('Paste Extent')
        self.paste_extent_button.clicked.connect(self._paste_extent)
        self.clear_extent_button = QPushButton('Clear Extent')
        self.clear_extent_button.clicked.connect(self._clear_extent)
        extent_row.addWidget(self.extent_website_button)
        extent_row.addWidget(self.paste_extent_button)
        extent_row.addWidget(self.clear_extent_button)
        extent_row.addStretch(1)
        self.profile_panel.add_layout(extent_row)
        self.extent_label = self._label()
        self.profile_panel.add_widget(self.extent_label)
        self.extent_estimate_label = self._label()
        self.profile_panel.add_widget(self.extent_estimate_label)
        self.extent_status = self._label()
        self.profile_panel.add_widget(self.extent_status)
        self._show_extent()
        self.profile_panel.add_widget(QLabel('Create profile from catalog — Step 4.'))
        layout.addWidget(self.acquisition_panel)
        layout.addWidget(self.profile_panel)
        layout.addStretch(1)
        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self.refresh_catalogs)
        self.watcher.fileChanged.connect(self.refresh_catalogs)
        # Periodic recovery covers a watched folder removed and later recreated,
        # as well as files replaced atomically by a browser.
        self.rescan_timer = QTimer(self)
        self.rescan_timer.setInterval(CATALOG_RESCAN_MS)
        self.rescan_timer.timeout.connect(self.refresh_catalogs)
        self.editor.configuration_changed.connect(self.refresh_configuration)
        self.editor.file_saved.connect(self.refresh_configuration)
        self._update_controls()

    @staticmethod
    def _label() -> QLabel:
        label = QLabel()
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setWordWrap(True)
        return label

    def _set_download_status(self, text: str, state: str) -> None:
        """Apply the existing shared build status style to the download label."""
        label = self.download_status
        label.setText(text)
        if label.property('buildStatus') != state:
            label.setProperty('buildStatus', state)
            style = label.style()
            style.unpolish(label)
            style.polish(label)
            label.update()

    def _download_progress(self, current: int, total: int) -> None:
        """Show the current distinct file, including skipped existing files."""
        if self.busy:
            self._set_download_status(f'Downloading {current}/{total}', 'active')

    @property
    def busy(self) -> bool:
        """Whether a download is in progress, including its finalization."""
        return self._worker is not None

    @property
    def selected_catalog(self) -> URLCatalog | None:
        """Return the current validated cart snapshot, if any."""
        return self._catalog

    def showEvent(self, event) -> None:
        """Refresh configuration and resume monitoring when visible."""
        super().showEvent(event)
        self.refresh_configuration()
        self.rescan_timer.start()

    def hideEvent(self, event) -> None:
        """Suspend fallback polling while the workspace is hidden."""
        self.rescan_timer.stop()
        super().hideEvent(event)

    def set_build_available(self, available: bool) -> None:
        """Prevent downloads during an active LiteBuild invocation."""
        self._build_available = available
        self._update_controls()

    def _open_website(self) -> None:
        if not QDesktopServices.openUrl(QUrl(USGS_NATIONAL_MAP)):
            self._log(f'Cannot open {USGS_NATIONAL_MAP}. Open it in your browser.', MessageSeverity.ERROR)

    @property
    def prepared_extent(self) -> PreparedExtent | None:
        """Return the temporary extent for the selected prospective profile."""
        return self._prepared_extent

    def _open_extent_tool(self) -> None:
        if not QDesktopServices.openUrl(QUrl(USGS_EXTENT_TOOL)):
            self._log(f'Cannot open {USGS_EXTENT_TOOL}. Open it in your browser.', MessageSeverity.ERROR)

    def _show_extent(self) -> None:
        extent = self._prepared_extent
        self.extent_label.setText(f'{extent.crs}: {extent.te}' if extent else 'No extent selected.')
        if extent and extent.dimensions:
            columns, rows = extent.dimensions
            self.extent_estimate_label.setText(
                f'Estimated dimensions: {columns:,} × {rows:,} pixels ({columns * rows:,} pixels)\n'
                f'Uncompressed single-band Float32: {extent.float32_bytes / 1_000_000:,.1f} MB')
        else:
            self.extent_estimate_label.setText(extent.estimate_issue if extent else '')
        self.clear_extent_button.setEnabled(extent is not None and not self.busy)

    def _clear_extent(self) -> None:
        self._prepared_extent = None
        self._extent_catalog_path = None
        self.extent_status.clear()
        self._show_extent()

    def _paste_extent(self) -> None:
        if self.busy or self._catalog is None:
            return
        try:
            geographic = parse_geographic_extent(QApplication.clipboard().text())
            prepared = prepare_extent(geographic, self.editor.validated_candidate(), self._catalog.name)
        except Exception as exc:
            message = f'Extent rejected: {exc}'
            self.extent_status.setText(message + (' Previous extent retained.' if self._prepared_extent else ''))
            self._log(message, MessageSeverity.ERROR)
            return
        self._prepared_extent = prepared
        self._extent_catalog_path = self._catalog.path
        self.extent_status.setText('Extent prepared (not saved).')
        self._show_extent()

    def _refresh_extent(self, config) -> None:
        """Re-evaluate pending bounds against current configuration, never saved YAML."""
        if self._prepared_extent is None or self._catalog is None:
            return
        try:
            updated = prepare_extent(self._prepared_extent.geographic, config, self._catalog.name)
        except Exception as exc:
            self._clear_extent()
            self.extent_status.setText(f'Extent cleared: {exc}. Paste again after correcting BUILD.')
            return
        self._prepared_extent = updated
        self._show_extent()

    def _log(self, message: str, severity: MessageSeverity = MessageSeverity.INFO) -> None:
        """Send operational details to the existing console service."""
        if self.console_service is not None:
            self.console_service.log(CONSOLE_SOURCE, message, severity)
        else:
            LOGGER.log(getattr(logging, severity.name, logging.INFO), message)

    def refresh_configuration(self, *_args) -> None:
        """Resolve directories from the shared editor without saving it."""
        if self.busy:
            return
        self._directories.clear()
        for name, label in self.directory_labels.items():
            label.setText(f'DIR.{name}: —')
        issues = []
        config = None
        try:
            config = self.editor.validated_candidate()
        except Exception as exc:
            issues.append(f'Correct the BUILD configuration in the editor: {exc}')
            if self._prepared_extent is not None:
                self._clear_extent()
                self.extent_status.setText('Extent cleared: BUILD configuration is invalid. Paste again after correcting it.')
        else:
            for name, label in self.directory_labels.items():
                try:
                    path = resolve_acquisition_directory(config, name, root=Path.cwd())
                    self._directories[name] = path
                    label.setText(f'DIR.{name}: {path}')
                except Exception as exc:
                    issues.append(f'DIR.{name}: {exc}')
        self._configuration_issues = tuple(issues)
        self.refresh_catalogs()
        if config is not None:
            self._refresh_extent(config)

    def _sync_watches(self, paths: set[str]) -> None:
        current = set(self.watcher.directories()) | set(self.watcher.files())
        if removed := sorted(current - paths):
            self.watcher.removePaths(removed)
        if added := sorted(paths - current):
            self.watcher.addPaths(added)

    def refresh_catalogs(self, *_args) -> None:
        """Synchronize cart choices without silently switching selection."""
        if self.busy:
            return
        issues = list(self._configuration_issues)
        issues.extend(f'DIR.{name} does not exist: {path}. Create the directory or correct the BUILD configuration.'
                      for name, path in self._directories.items() if not path.is_dir())
        self.config_status.setText('\n'.join(issues) if issues else 'Acquisition directories resolved.')
        directory = self._directories.get('USGS_CARTS')
        selected = self.catalog_combo.currentData()
        paths = ()
        issue = ''
        if directory is not None:
            try:
                paths = list_catalogs(directory)
            except OSError as exc:
                issue = f'Cannot read DIR.USGS_CARTS: {exc}'
        if paths != self._catalog_paths:
            self._catalog_paths = paths
            with QSignalBlocker(self.catalog_combo):
                self.catalog_combo.clear()
                for path in paths:
                    self.catalog_combo.addItem(path.name, str(path))
                self.catalog_combo.setCurrentIndex(self.catalog_combo.findData(selected) if selected else -1)
        self._read_selection()
        if issue:
            self.catalog_status.setText(issue)
        watches = {str(directory)} if directory is not None and directory.is_dir() else set()
        if selected and Path(selected) in paths:
            watches.add(selected)
        self._sync_watches(watches)
        self._update_controls()

    def _read_selection(self, *_args) -> None:
        self._catalog = None
        selected = self.catalog_combo.currentData()
        if not selected:
            self.catalog_status.setText('Select a cart.' if self._catalog_paths else
                                        'No .txt shopping carts found. Export a cart into DIR.USGS_CARTS.')
        else:
            try:
                self._catalog = read_catalog(Path(selected))
                self.catalog_status.setText(f'{len(self._catalog.filenames)} source files')
            except (OSError, ValueError) as exc:
                self.catalog_status.setText(f'Cannot use catalog: {exc}')
        self._update_controls()

    def _update_controls(self) -> None:
        context = (self._catalog, self._directories.get('INPUT'))
        if not self.busy and context != self._status_context:
            self._status_context = context
            self._set_download_status('Ready', 'upcoming')
        available = not self.busy
        if self._prepared_extent is not None and (self._catalog is None or
                self._catalog.path != self._extent_catalog_path):
            self._clear_extent()
            self.extent_status.setText('Extent cleared because the selected cart changed.')
        self.profile_name_label.setText(f'Profile: {self._catalog.name}' if self._catalog else 'Profile: —')
        self.paste_extent_button.setEnabled(available and self._catalog is not None)
        self.clear_extent_button.setEnabled(available and self._prepared_extent is not None)
        self.catalog_combo.setEnabled(available and bool(self._catalog_paths))
        self.refresh_button.setEnabled(available)
        self.provider_combo.setEnabled(available)
        self.overwrite_check.setEnabled(available and self._build_available)
        destination = self._directories.get('INPUT')
        self.download_button.setEnabled(available and self._build_available
                                        and self._catalog is not None
                                        and destination is not None and destination.is_dir())

    def start_download(self) -> None:
        """Revalidate the chosen cart and start an independent download."""
        if self.busy or not self._build_available:
            return
        catalog = self._catalog
        destination = self._directories.get('INPUT')
        self.refresh_configuration()
        if not self.download_button.isEnabled():
            self._set_download_status('Failed', 'failed')
            self._log('Download unavailable. Review the directory and catalog diagnostics.',
                      MessageSeverity.ERROR)
            return
        if catalog != self._catalog or destination != self._directories.get('INPUT'):
            self._set_download_status('Ready', 'upcoming')
            self._log('Catalog or destination changed. Review the selection and click Download again.',
                      MessageSeverity.WARNING)
            return
        assert catalog is not None and destination is not None
        overwrite = self.overwrite_check.isChecked()
        self._worker = DownloadWorker(catalog, destination, overwrite, self,
                                      console_service=self.console_service)
        self._worker.file_progress.connect(self._download_progress, Qt.ConnectionType.QueuedConnection)
        self._worker.finished.connect(self._download_finished)
        self._set_download_status(f'Downloading 0/{len(catalog.filenames)}', 'active')
        self._log(f'Downloading {catalog.path.name} to {destination} (overwrite={overwrite}).')
        self._update_controls()
        self.busy_changed.emit(True)
        try:
            self._worker.start()
        except Exception as exc:
            self._worker.error = str(exc) or type(exc).__name__
            self._download_finished()

    def _download_finished(self) -> None:
        worker = self._worker
        if worker is None:
            return
        prefix = f'{worker.catalog.path.name} → {worker.destination}'
        failed = True
        if worker.error:
            result = f'Download failed: {worker.error}'
        elif worker.summary is not None:
            summary = worker.summary
            failed = bool(summary.failed)
            result = (f'Download {"completed with failures" if summary.failed else "complete"}: '
                      f'{summary.downloaded} downloaded, {summary.skipped} skipped, {summary.failed} failed.')
            if summary.failed:
                result += ' Retry to resume retained partial files.'
        else:
            result = 'Download ended without a result. Retry.'
        self._worker = None
        worker.deleteLater()
        self._set_download_status('Failed' if failed else 'Complete', 'failed' if failed else 'complete')
        self._log(f'{prefix}: {result}', MessageSeverity.ERROR if failed else MessageSeverity.INFO)
        self.busy_changed.emit(False)
        self.refresh_configuration()
