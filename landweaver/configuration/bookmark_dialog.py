"""Project-local bookmark repository for LandWeaver."""
from pathlib import Path

from geo_framework.bookmark_manager import BOOKMARK_FILENAME, BookmarkManager

PROJECT_BOOKMARK_PATH = Path("config") / BOOKMARK_FILENAME


def project_bookmark_manager() -> BookmarkManager:
    """Return the current project's geographic bookmark repository."""
    return BookmarkManager(PROJECT_BOOKMARK_PATH)
