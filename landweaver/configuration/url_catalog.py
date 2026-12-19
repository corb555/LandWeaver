"""Discover, validate and download files from URL catalogs.

A catalog is a regular .txt file containing one HTTP or HTTPS URL per
line, encoded as UTF-8 with an optional byte-order mark (BOM). The file
extension is case-insensitive. LF and CRLF line endings are supported.
Surrounding whitespace is stripped; blank lines and lines beginning
with '#' are ignored. A catalog must contain at least one URL.

Example catalog::

    https://example.com/data/file1.zip
    https://example.com/data/file2.csv

Destination filenames are derived from the percent-decoded final
segment of each URL path. Query strings and fragments are excluded
from filenames. Catalog validation checks URL scheme, authority and
basename, and rejects filename conflicts, including case-insensitive
collisions and conflicts with partial-download paths.

A validated catalog retains its exact original bytes and distinct
expected destination filenames. Before downloading, the expected
final and partial-file paths are checked for symbolic links and
existing nonregular files.

File transfers are delegated to GeoRasterTools.download_urls, which
handles retries, partial transfers and batch result counts. Callers
must inspect the returned DownloadSummary.failed count to detect
individual failures.

There are no provider, file-format or application-specific
requirements. Neither catalog validation nor successful transfer
establishes the validity or integrity of downloaded content.
"""
from __future__ import annotations

from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlsplit

if TYPE_CHECKING:
    from GeoRasterTools.download_urls import DownloadSummary


@dataclass(frozen=True)
class URLCatalog:
    """Represent a fixed snapshot of a selected URL-list catalog.

    Instances returned by read_catalog retain the validated input bytes
    and the distinct expected local filenames. Passing these bytes to
    the downloader ensures that later edits to the original catalog do not
    change the URL list being downloaded.

    Construct snapshots using read_catalog; the dataclass constructor
    itself does not validate the consistency of the bytes and filenames.

    Attributes:
        path: Source catalog path. The file is not reread during downloading.
        contents: Exact original file bytes, including encoding markers,
            comments, whitespace and duplicate URLs.
        filenames: Tuple of distinct percent-decoded destination basenames
            in first-occurrence order. These identify expected downloads,
            not files confirmed to exist locally.
    """

    path: Path
    contents: bytes
    filenames: tuple[str, ...]

    @property
    def name(self) -> str:
        """Return the source catalog filename stem.

        No normalization, sanitization or validation is applied.
        """
        return self.path.stem


def list_catalogs(directory: Path) -> tuple[Path, ...]:
    """Discover candidate URL-list catalogs in one directory.

    This lists regular files with a .txt extension (case-insensitive),
    excluding symbolic links. It does not read or validate their contents.

    Args:
        directory: Existing directory to scan for candidate catalog files.

    Returns:
        tuple[Path, ...]: Matching paths, sorted by case-insensitive filename
            with the original filename as a tie-breaker. An empty
            directory yields an empty tuple; subdirectories are not scanned.

    Raises:
        OSError: If the directory cannot be listed.
    """
    return tuple(sorted((p for p in directory.iterdir()
                         if p.suffix.lower() == '.txt' and p.is_file() and not p.is_symlink()),
                        key=lambda p: (p.name.casefold(), p.name)))


def read_catalog(path: Path) -> URLCatalog:
    """Read a URL-list file and validate its expected destination names.

    Apply the module's catalog format and the generic downloader's
    basename rules. Additionally, reject case-insensitive collisions
    between different URLs and conflicts with reserved '.part' paths.
    Identical duplicates are accepted but contribute only one filename
    to the snapshot; the original bytes are preserved unchanged.

    Args:
        path: Existing regular .txt file, not a symbolic link. The
            extension is matched without regard to case.

    Returns:
        URLCatalog: Immutable snapshot of the original bytes, source path
            and distinct expected destination filenames.

    Raises:
        ValueError: If the file is not an eligible catalog, contains no URLs,
            or contains an unsupported URL, invalid destination basename
            or conflicting filename.
        UnicodeDecodeError: If the contents are not valid UTF-8.
        OSError: If the file cannot be read.
    """
    if path.is_symlink() or not path.is_file() or path.suffix.lower() != '.txt':
        raise ValueError(f'Not a regular text catalog: {path}')
    contents = path.read_bytes()
    names: dict[str, tuple[str, str]] = {}
    for number, line in enumerate(StringIO(contents.decode('utf-8-sig'), newline=None), 1):
        url = line.strip()
        if not url or url.startswith('#'):
            continue
        try:
            parsed = urlsplit(url)
            name = unquote(parsed.path.rsplit('/', 1)[-1])
            if (parsed.scheme not in {'http', 'https'} or not parsed.netloc
                    or not name or name in {'.', '..'}
                    or any(c in name for c in ('/', '\\', '\x00'))):
                raise ValueError('Expected an HTTP(S) URL with a safe filename.')
            key = name.casefold()
            if key in names and names[key] != (name, url):
                raise ValueError(f'Conflicting download filename: {name}')
            names[key] = (name, url)
        except ValueError as exc:
            raise ValueError(f'{path.name}, line {number}: {exc}') from exc
    if not names:
        raise ValueError(f'{path.name}: no download URLs found.')
    if any(f'{key}.part' in names for key in names):
        raise ValueError(f'{path.name}: a destination filename conflicts with a partial download.')
    return URLCatalog(path, contents, tuple(name for name, _ in names.values()))


def download_catalog(catalog: URLCatalog, destination: Path, *,
                     overwrite: bool) -> DownloadSummary:
    """Download a previously validated URL-list catalog.

    Check the expected final and partial-file paths for symbolic links
    or existing nonregular files. Write the snapshot's original bytes
    to a temporary text file and delegate transfers to the
    GeoRasterTools downloader. The original catalog is not reread or edited.

    Args:
        catalog: Snapshot returned by read_catalog. Its contents and
            filenames must describe the same validated URL list.
        destination: Existing local directory where files will be
            downloaded. This wrapper does not create missing directories.
        overwrite: If true, attempt downloads even when final files
            exist. Otherwise leave existing final files unchanged.

    Returns:
        DownloadSummary: GeoRasterTools batch counts for downloaded,
            skipped and failed entries. Individual failures are reported
            in the summary rather than raised; callers must inspect
            the result. Neither skipped entries nor successful transfers
            establish file-format validity or integrity.

    Raises:
        ValueError: If the destination is not a directory or an expected
            final or partial-file path is unsafe, or if the downloader
            rejects the batch input.
        OSError: If the temporary snapshot cannot be written or the
            downloader cannot access the input or output directory.
    """
    from GeoRasterTools.download_urls import download_urls

    if not destination.is_dir():
        raise ValueError(f'Missing directory: {destination}')
    for filename in catalog.filenames:
        for path in (destination / filename, destination / f'{filename}.part'):
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f'Unsafe download destination: {path}. Correct it and retry.')
    with TemporaryDirectory(prefix='snapshot-') as temporary:
        snapshot = Path(temporary) / catalog.path.name
        snapshot.write_bytes(catalog.contents)
        return download_urls(snapshot, destination, overwrite=overwrite)

