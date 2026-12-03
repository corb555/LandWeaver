"""Profile-scoped geographic bookmark selection for Render Preview."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QComboBox, QInputDialog, QMessageBox, QWidget

from geo_framework.bookmark_dialog import BookmarkManagementDialog
from geo_framework.bookmark_manager import Bookmark, BookmarkError, BookmarkManager
from landweaver.helper.raster_point import geographic_to_fractional

from geo_framework.preview_extent import DEFAULT_CENTER


class PreviewBookmarks:
    """Manage a focus selector backed by geographic bookmarks.

    Args:
        selector: Focus combo box.
        profile: Callback returning the active production profile.
        parent: Parent for management and diagnostic dialogs.
        manager: Project-local geographic bookmark repository.
        fit_contents: Optional callback to update selector width.
    """

    def __init__(self, selector: QComboBox, profile: Callable[[], str],
                 parent: QWidget, *, manager: BookmarkManager,
                 fit_contents: Callable[[QComboBox], None] | None = None) -> None:
        self._selector = selector
        self._profile = profile
        self._parent = parent
        self._manager = manager
        self._fit_contents = fit_contents
        self._loaded_profile = None
        self.reload()

    def reload(self, preferred_name: str | None = None) -> None:
        """Reload committed bookmarks, retaining the same-profile selection."""
        profile = self._profile().strip()
        previous = self._selector.currentData()
        if preferred_name is None and profile == self._loaded_profile:
            preferred_name = previous
        with QSignalBlocker(self._selector):
            self._selector.clear()
            # None distinguishes the default Center from a bookmark named Center.
            self._selector.addItem("Center", None)
            if profile:
                try:
                    records = self._manager.list_bookmarks(profile)
                    for bookmark in sorted(records, key=lambda item: item.name.casefold()):
                        self._selector.addItem(bookmark.name, bookmark.name)
                except (BookmarkError, ValueError, OSError) as exc:
                    self._warn(exc)
            if preferred_name is not None:
                index = self._selector.findData(preferred_name)
                if index >= 0:
                    self._selector.setCurrentIndex(index)
        self._loaded_profile = profile
        if self._fit_contents is not None:
            self._fit_contents(self._selector)

    def selected_bookmark(self) -> Bookmark | None:
        """Read the current selection afresh, including committed QGIS edits.

        Raises:
            ValueError: If a selected bookmark was removed externally.
        """
        name = self._selector.currentData()
        if name is None:
            return None
        try:
            bookmark = self._manager.get_bookmark(self._profile().strip(), name)
        except (BookmarkError, OSError) as exc:
            raise ValueError(str(exc)) from exc
        if bookmark is None:
            raise ValueError(f'Bookmark "{name}" no longer exists. Refresh Bookmarks.')
        return bookmark

    def selected_center(self, reference: Callable[[], Path]) -> tuple[float, float]:
        """Return the server's fractional row and column for the selected focus.

        The default center does not require opening a raster or manifest.
        """
        bookmark = self.selected_bookmark()
        if bookmark is None:
            return DEFAULT_CENTER
        return geographic_to_fractional(reference(), bookmark.latitude, bookmark.longitude)

    def add_at(self, latitude: float, longitude: float) -> None:
        """Prompt to save or replace a geographic bookmark for the active profile."""
        profile = self._profile().strip()
        if not profile:
            return
        name, accepted = QInputDialog.getText(self._parent, "Add Bookmark", "Name:")
        if not accepted:
            return
        try:
            bookmark = Bookmark(profile, name, latitude, longitude)
            if self._manager.get_bookmark(*bookmark.key) is not None:
                answer = QMessageBox.question(
                    self._parent, "Replace Bookmark",
                    f'Replace the saved location of "{bookmark.name}"?',
                    QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                if answer != QMessageBox.StandardButton.Ok:
                    return
            self._manager.save_bookmark(bookmark.profile, bookmark.name,
                                        bookmark.latitude, bookmark.longitude)
        except (BookmarkError, ValueError, OSError) as exc:
            self._warn(exc)
            return
        self.reload(preferred_name=bookmark.name)

    def manage(self) -> None:
        """Open management and refresh Focus after edits or explicit selection."""
        profile = self._profile().strip()
        if not profile:
            return
        dialog = BookmarkManagementDialog(self._manager, profile, self._parent)
        dialog.exec()
        selected = dialog.selected_bookmark
        self.reload(preferred_name=selected.name if selected else None)

    def _warn(self, error: object) -> None:
        QMessageBox.warning(self._parent, "Geographic Bookmarks", str(error))
