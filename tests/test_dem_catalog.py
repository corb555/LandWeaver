"""Regression tests for catalog parsing and the downloader integration."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import sys

from landweaver.configuration.url_catalog import download_catalog, list_catalogs, read_catalog


class CatalogTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.cart = self.root / 'Yosemite_1M.txt'
        self.destination = self.root / 'input'
        self.destination.mkdir()

    def read(self, contents):
        self.cart.write_bytes(contents)
        return read_catalog(self.cart)

    def test_bom_crlf_comments_and_duplicates(self):
        value = b'\xef\xbb\xbf# cart\r\nhttps://example.org/a%20b.tif?x=1\r\n\r\nhttps://example.org/a%20b.tif?x=1\r\nhttp://example.org/c.tif\r\n'
        catalog = self.read(value)
        self.assertEqual(catalog.filenames, ('a b.tif', 'c.tif'))
        self.assertEqual(catalog.contents, value)
        self.assertEqual(catalog.name, 'Yosemite_1M')

    def test_empty_cart_rejected(self):
        with self.assertRaisesRegex(ValueError, 'no download URLs'):
            self.read(b'# comment\n')

    def test_invalid_url_reports_line(self):
        for url in (b'ftp://example.org/a.tif', b'https://example.org/',
                    b'https://example.org/a%2Fb.tif', b'https://example.org/%2e%2e'):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, 'line 2'):
                self.read(b'\n' + url)

    def test_case_insensitive_filename_collision(self):
        with self.assertRaisesRegex(ValueError, 'Conflicting download filename'):
            self.read(b'https://a.org/DEM.tif\nhttps://b.org/dem.tif')

    def test_partial_filename_collision(self):
        with self.assertRaisesRegex(ValueError, 'partial download'):
            self.read(b'https://a.org/dem.tif\nhttps://a.org/dem.tif.part')

    def test_catalog_discovery_excludes_other_files_and_directories(self):
        for name in ('b.txt', 'A.TXT', 'other.csv'):
            (self.root / name).touch()
        (self.root / 'folder.txt').mkdir()
        (self.root / 'link.txt').symlink_to(self.root / 'b.txt')
        self.assertEqual([p.name for p in list_catalogs(self.root)], ['A.TXT', 'b.txt'])

    def test_download_uses_snapshot_and_explicit_overwrite(self):
        original = b'https://example.org/a.tif\r\n'
        catalog = self.read(original)
        self.cart.write_bytes(b'https://example.org/b.tif\n')
        module = ModuleType('GeoRasterTools.download_urls')
        summary = SimpleNamespace(downloaded=1, skipped=0, failed=0)
        paths = []
        def downloader(path, destination, *, overwrite):
            paths.append(path)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(destination, self.destination)
            self.assertEqual(path.name, self.cart.name)
            self.assertTrue(overwrite)
            return summary
        module.download_urls = downloader
        with patch.dict(sys.modules, {module.__name__: module}):
            self.assertIs(download_catalog(catalog, self.destination, overwrite=True), summary)
        self.assertFalse(paths[0].exists())
        self.assertEqual(self.cart.read_bytes(), b'https://example.org/b.tif\n')

    def test_unsafe_destination_rejected(self):
        catalog = self.read(b'https://example.org/a.tif')
        (self.destination / 'a.tif.part').symlink_to(self.cart)
        module = ModuleType('GeoRasterTools.download_urls')
        module.download_urls = lambda *a, **k: self.fail('Unexpected transfer')
        with patch.dict(sys.modules, {module.__name__: module}):
            with self.assertRaisesRegex(ValueError, 'Unsafe download destination'):
                download_catalog(catalog, self.destination, overwrite=False)

    def test_missing_destination_not_created(self):
        catalog = self.read(b'https://example.org/a.tif')
        missing = self.root / 'missing'
        module = ModuleType('GeoRasterTools.download_urls')
        module.download_urls = lambda *a, **k: self.fail('Unexpected transfer')
        with patch.dict(sys.modules, {module.__name__: module}):
            with self.assertRaisesRegex(ValueError, 'DIR.INPUT'):
                download_catalog(catalog, missing, overwrite=False)
        self.assertFalse(missing.exists())
