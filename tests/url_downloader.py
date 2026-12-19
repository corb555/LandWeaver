"""Download DEM source files listed in plain-text URL catalogs.

A *catalog* is a UTF-8 text file with one HTTP(S) URL per line. Blank lines
and lines starting with ``#`` are ignored. The destination filename of each
entry is the percent-decoded last segment of the URL path; query strings and
fragments are not part of the filename.

The module has two layers:

* Catalog handling (``DemCatalog``, ``list_catalogs``, ``read_catalog`` and
  ``download_catalog``) discovers catalogs, validates them up front, captures
  their exact bytes and checks destination paths before any transfer starts.
* Transfer (``DownloadSummary`` and ``download_urls``) downloads each URL with
  the external ``curl`` program, resumes partial files and reports per-run
  counts.

Individual download failures are logged and counted rather than raised, so
callers must inspect ``DownloadSummary.failed`` to detect incomplete runs.
"""
from __future__ import annotations

from io import StringIO
from tempfile import TemporaryDirectory

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit



@dataclass(frozen=True)
class DemCatalog:
    """A validated DEM URL catalog captured at read time.

    Instances are created by ``read_catalog``. Holding the raw bytes lets
    ``download_catalog`` download exactly what was validated, even if the file
    on disk changes between validation and download.

    Attributes:
        path: Location of the catalog file.
        contents: Raw bytes of the catalog as read, including any comments
            and byte-order mark.
        filenames: Destination filenames of all entries, in order of first
            appearance. Duplicate entries (compared case-insensitively) appear
            once, so this is safe to use for destination checks.
    """

    path: Path
    contents: bytes
    filenames: tuple[str, ...]

    @property
    def profile_name(self) -> str:
        """str: Name of the catalog's profile, taken from the file name without
        its extension (``alps.txt`` gives ``alps``).
        """

        return self.path.stem


def list_catalogs(directory: Path) -> tuple[Path, ...]:
    """List the catalog files in a directory.

    Only the directory's immediate entries are examined. An entry qualifies
    if it has a ``.txt`` suffix (case-insensitive) and is a regular file;
    symbolic links are excluded. File contents are not inspected, so a
    returned path may still be rejected by ``read_catalog``.

    Args:
        directory: Directory to scan. Subdirectories are not searched.

    Returns:
        Catalog paths sorted case-insensitively by file name, with the exact
        (case-sensitive) name as a tie-breaker so the order is deterministic.

    Raises:
        OSError: If the directory cannot be listed, for example
            ``FileNotFoundError``, ``NotADirectoryError`` or
            ``PermissionError``.
    """

    return tuple(sorted((p for p in directory.iterdir()
                         if p.suffix.lower() == '.txt' and p.is_file() and not p.is_symlink()),
                        key=lambda p: (p.name.casefold(), p.name)))


def read_catalog(path: Path) -> DemCatalog:
    """Read and validate a catalog file.

    The file is decoded as UTF-8 (a leading byte-order mark is accepted) and
    parsed line by line. After stripping whitespace, blank lines and lines
    starting with ``#`` are skipped. Every other line must be an HTTP(S) URL
    with a host and a safe filename in the last path segment. The segment is
    percent-decoded first, so an encoded separator such as ``%2F`` is
    rejected.

    Filenames are compared case-insensitively, as on case-insensitive file
    systems. Repeating an identical URL is allowed and collapsed to a single
    entry. Two entries that share a filename but differ in URL or in letter
    case are a conflict, even if only their query strings differ, because
    the query is not part of the filename.

    Args:
        path: Catalog file. Must be a regular file (not a symbolic link) with
            a ``.txt`` suffix, in any letter case.

    Returns:
        A ``DemCatalog`` holding the path, the raw file bytes and the
        destination filenames in order of first appearance.

    Raises:
        ValueError: If ``path`` is a symbolic link, not a regular file or
            lacks a ``.txt`` suffix. Also raised, with a message prefixed by
            the file name and 1-based line number, for a line that is not a
            valid HTTP(S) URL with a safe filename or whose filename
            conflicts with an earlier line. Also raised if the catalog
            contains no URLs, or if one destination filename equals another
            with ``.part`` appended, since that would collide with a
            partial download.
        UnicodeDecodeError: If the contents are not valid UTF-8. This is a
            ``ValueError`` subclass and does not carry the file name.
        OSError: If the file cannot be read.
    """

    if path.is_symlink() or not path.is_file() or path.suffix.lower() != '.txt':
        raise ValueError(f'Not a regular text cart: {path}')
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
    return DemCatalog(path, contents, tuple(name for name, _ in names.values()))


def download_catalog(catalog: DemCatalog, destination: Path, *, overwrite: bool):
    """Download every file listed in a catalog into a directory.

    Before any transfer starts, each destination file and its ``.part``
    partial file is checked. A symbolic link, or an existing path that is not
    a regular file, aborts the whole operation so that nothing is written
    through an unexpected path. The catalog's captured bytes are then written
    to a temporary snapshot and passed to ``download_urls``, so the download
    uses exactly what ``read_catalog`` validated even if the original file
    has since changed. The snapshot is deleted afterwards.

    Args:
        catalog: Catalog returned by ``read_catalog``.
        destination: Existing directory to download into. It is not created
            here.
        overwrite: If True, files that already exist in ``destination`` are
            downloaded again. If False, they are skipped.

    Returns:
        The ``DownloadSummary`` from ``download_urls`` with the number of
        files downloaded, skipped and failed. Per-file failures are reported
        in this summary and do not raise.

    Raises:
        ValueError: If ``destination`` is not an existing directory (the
            message refers to it as ``DIR.INPUT``), or if a destination file
            or partial file is a symbolic link or not a regular file.
        ImportError: If ``GeoRasterTools.download_urls`` cannot be imported.
            The import is deferred until this function is called.
        OSError: If the temporary snapshot cannot be written or the transfer
            layer hits an unrecoverable file-system error.
    """

    from GeoRasterTools.download_urls import download_urls

    if not destination.is_dir():
        raise ValueError(f'DIR.INPUT is not an existing directory: {destination}')
    for filename in catalog.filenames:
        for path in (destination / filename, destination / f'{filename}.part'):
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f'Unsafe download destination: {path}. Correct it and retry.')
    with TemporaryDirectory(prefix='landweaver-dem-') as temporary:
        snapshot = Path(temporary) / catalog.path.name
        snapshot.write_bytes(catalog.contents)
        return download_urls(snapshot, destination, overwrite=overwrite)




LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class DownloadSummary:
    """Outcome counts for one ``download_urls`` run.

    Each non-blank, non-comment line of the input is counted in exactly one
    field, so the three values add up to the number of URL lines processed.

    Attributes:
        downloaded: Files fetched and moved into place.
        skipped: Lines not downloaded because the target file already
            existed (with ``overwrite`` off) or because the line repeated an
            identical URL seen earlier in the same input.
        failed: Lines that could not be completed: an invalid URL or
            filename, a filename shared by different URLs, a ``curl`` error,
            a download that produced no data, or a file-system error.
    """

    downloaded: int = 0
    skipped: int = 0
    failed: int = 0


def _filename_from_url(url: str) -> str:
    """Derive the destination filename from a download URL.

    The name is the last segment of the URL path, percent-decoded. Because
    decoding happens before validation, an encoded path separator such as
    ``%2F`` or ``%5C`` is rejected. Query strings and fragments are ignored.

    Args:
        url: Download URL, already stripped of surrounding whitespace.

    Returns:
        The decoded filename, safe to join onto a directory path.

    Raises:
        ValueError: If the scheme is not ``http`` or ``https``, the host is
            missing, or the filename is empty, ``.`` or ``..``, or contains
            ``/``, ``\\`` or a NUL character.
    """

    parsed = urlsplit(url)
    name = unquote(parsed.path.rsplit("/", 1)[-1])
    if (parsed.scheme not in {"http", "https"} or not parsed.netloc
            or not name or name in {".", ".."}
            or "/" in name or "\\" in name or "\x00" in name):
        raise ValueError(f"Invalid download URL or filename: {url}")
    return name


def download_urls(input_file: Path, output_dir: Path, *,
                  retries: int = DEFAULT_RETRIES, overwrite: bool = False) -> DownloadSummary:
    """Download every URL listed in a text file into a directory.

    The input is read as UTF-8 (a leading byte-order mark is accepted), one
    URL per line. Blank lines and lines starting with ``#`` are skipped. Each
    URL is saved under the filename given by ``_filename_from_url``.

    Behavior per URL:

    * A repeat of an identical URL seen earlier in the file is skipped.
    * A different URL that maps to a filename already used in this run is
      counted as failed. This comparison is case-sensitive.
    * An existing target file is skipped unless ``overwrite`` is True. The
      existing file is not verified.
    * Otherwise the file is fetched with ``curl`` into ``<filename>.part``,
      following redirects and failing on HTTP error statuses so error pages
      are never saved as data. Transient errors are retried by ``curl`` up
      to ``retries`` times with a 2-second delay. An existing ``.part`` file
      is resumed rather than restarted, including when ``overwrite`` is True.
    * On success a non-empty ``.part`` file is renamed over the target,
      replacing any existing file. If ``curl`` exits with an error or the
      ``.part`` file is missing or empty, the URL is counted as failed. A
      partial file is left in place so a later run can resume it.

    A problem with one line never stops the run. It is logged and counted in
    ``failed``, and processing continues with the next line. This includes
    ``curl`` not being installed, which fails every line individually.

    Args:
        input_file: Text file listing the URLs.
        output_dir: Directory to save files into. It is created, with parent
            directories, if it does not exist.
        retries: Number of times ``curl`` retries a transient failure for each
            file. Zero disables retries. Must not be negative. The default,
            ``DEFAULT_RETRIES``, is not defined in this file and must come
            from elsewhere.
        overwrite: If True, re-download and replace files that already exist
            in ``output_dir``. If False, skip them.

    Returns:
        A ``DownloadSummary`` with counts of downloaded, skipped and failed
        URLs.

    Raises:
        FileNotFoundError: If ``input_file`` is not an existing file.
        ValueError: If ``retries`` is negative.
        OSError: If ``output_dir`` cannot be created or the input file cannot
            be opened or read.
    """

    input_file = Path(input_file)
    output_dir = Path(output_dir)
    if not input_file.is_file():
        raise FileNotFoundError(f"URL list not found: {input_file}")
    if retries < 0:
        raise ValueError("retries cannot be negative")

    output_dir.mkdir(parents=True, exist_ok=True)
    downloaded = skipped = failed = 0
    used_names: dict[str, str] = {}

    with input_file.open("r", encoding="utf-8-sig", newline=None) as stream:
        for line_number, line in enumerate(stream, start=1):
            url = line.strip()
            if not url or url.startswith("#"):
                continue
            try:
                filename = _filename_from_url(url)
                previous_url = used_names.get(filename)
                if previous_url is not None:
                    if previous_url != url:
                        raise ValueError(f"Filename collision: {filename} appears in different URLs")
                    LOGGER.info("Skipping duplicate URL on line %d: %s", line_number, filename)
                    skipped += 1
                    continue
                used_names[filename] = url
                target = output_dir / filename
                part = output_dir / f"{filename}.part"
                if target.exists() and not overwrite:
                    LOGGER.info("Skipping existing: %s", target)
                    skipped += 1
                    continue

                LOGGER.info("Downloading (%d): %s", line_number, filename)
                # Resume partial transfers; --fail prevents HTTP error pages
                # from being accepted as successful file downloads.
                command = ["curl", "--fail", "--location", "--continue-at", "-",
                           "--retry", str(retries), "--retry-delay", "2",
                           "--output", str(part), url]
                result = subprocess.run(command, check=False)
                if result.returncode != 0:
                    LOGGER.error("Download failed (curl exit %d): %s", result.returncode, url)
                    failed += 1
                    continue
                if not part.is_file() or part.stat().st_size == 0:
                    LOGGER.error("Download produced no data: %s", url)
                    failed += 1
                    continue
                part.replace(target)
                downloaded += 1
            except (ValueError, OSError) as exc:
                LOGGER.error("Line %d: %s", line_number, exc)
                failed += 1

    LOGGER.info("Downloads complete: %d downloaded, %d skipped, %d failed",
                downloaded, skipped, failed)
    return DownloadSummary(downloaded=downloaded, skipped=skipped, failed=failed)