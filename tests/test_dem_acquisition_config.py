"""Regression tests for the DEM workspace's shared directory resolution."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from landweaver.configuration.dem_acquisition_config import resolve_acquisition_directory


class AcquisitionDirectoryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def resolve(self, config, name='INPUT'):
        return resolve_acquisition_directory(config, name, root=self.root)

    def test_relative_directory_uses_build_working_directory(self):
        self.assertEqual(self.resolve({'DIR': {'INPUT': 'input'}}), self.root / 'input')

    def test_absolute_directory_is_preserved(self):
        destination = self.root / 'external'
        self.assertEqual(self.resolve({'DIR': {'INPUT': str(destination)}}), destination)

    def test_namespace_reference(self):
        config = {'DIR': {'INPUT': 'input', 'USGS_CARTS': '{DIR.INPUT}/carts'}}
        self.assertEqual(self.resolve(config, 'USGS_CARTS'), self.root / 'input/carts')

    def test_missing_key_has_no_fallback(self):
        with self.assertRaisesRegex(ValueError, r'DIR\.USGS_CARTS'):
            self.resolve({'DIR': {'INPUT': 'input'}}, 'USGS_CARTS')

    def test_blank_path_rejected(self):
        with self.assertRaisesRegex(ValueError, r'DIR\.INPUT'):
            self.resolve({'DIR': {'INPUT': ' '}})

    def test_file_rejected_as_directory(self):
        (self.root / 'input').touch()
        with self.assertRaisesRegex(ValueError, 'not a directory'):
            self.resolve({'DIR': {'INPUT': 'input'}})

    def test_resolution_does_not_create_directories(self):
        path = self.resolve({'DIR': {'INPUT': 'new_input'}})
        self.assertFalse(path.exists())

    def test_profile_overrides_do_not_affect_shared_acquisition(self):
        config = {'DIR': {'INPUT': 'input'}, 'PROFILES': {'Existing': {'DIR': {'INPUT': 'other'}}}}
        self.assertEqual(self.resolve(config), self.root / 'input')

    def test_unsupported_directory_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            self.resolve({'DIR': {'BUILD': 'build'}}, 'BUILD')
