"""Tests for temporary DEM extent preparation and raster estimates."""
from copy import deepcopy
import unittest

from pyproj import Transformer

from landweaver.configuration.dem_extent import parse_geographic_extent, prepare_extent


class DemExtentTests(unittest.TestCase):
    def setUp(self):
        self.geographic = parse_geographic_extent('-119.6954,37.6683,-119.3667,37.8266')
        self.config = {
            'VARS': {'SRS': 'EPSG:3857'},
            'WORKFLOW': {'Dem-Canonical': {}},
            'PARAMETERS': {'Dem-Canonical': {'t_srs': '{VARS.SRS}'}},
        }

    def prepare(self):
        return prepare_extent(self.geographic, self.config, 'Yosemite_1M')

    def test_whitespace(self):
        self.assertEqual(parse_geographic_extent(' -1, 2, 3, 4\r\n'), (-1, 2, 3, 4))

    def test_invalid_clipboard(self):
        for text in ('', '1,2,3', '1,2,3,4,5', 'a,2,3,4', 'nan,2,3,4',
                     '1,2,inf,4', '3,2,1,4', '1,4,3,2', '1,2,1,4',
                     '-181,2,3,4', '1,2,3,91', '1,2,3,2'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_geographic_extent(text)

    def test_mercator_and_no_mutation(self):
        original = deepcopy(self.config)
        result = self.prepare()
        transform = Transformer.from_crs('EPSG:4326', 'EPSG:3857', always_xy=True)
        west, south, east, north = self.geographic
        expected = (*transform.transform(west, south), *transform.transform(east, north))
        for actual, wanted in zip(result.projected, expected):
            self.assertAlmostEqual(actual, wanted, places=5)
        self.assertEqual(tuple(map(float, result.te.split())), result.projected)
        self.assertEqual(self.config, original)
        self.assertIsNone(result.dimensions)

    def test_estimate(self):
        self.config['PARAMETERS']['Dem-Canonical']['tr'] = '2 3'
        result = self.prepare()
        from math import ceil
        x0, y0, x1, y1 = result.projected
        self.assertEqual(result.dimensions, (ceil((x1-x0)/2), ceil((y1-y0)/3)))
        self.assertEqual(result.float32_bytes, 4 * result.dimensions[0] * result.dimensions[1])

    def test_workflow_parameters_take_precedence(self):
        self.config['WORKFLOW']['Dem-Canonical']['PARAMETERS'] = {'t_srs': 'EPSG:32611', 'tr': '1 1'}
        self.assertEqual(self.prepare().crs, 'EPSG:32611')
        self.assertIsNotNone(self.prepare().dimensions)

    def test_existing_profile_not_inherited(self):
        self.config['PROFILES'] = {'Yosemite_1M': {'PARAMETERS': {'Dem-Canonical': {'tr': '1 1', 't_srs': 'EPSG:32611'}}}}
        self.assertEqual(self.prepare().crs, 'EPSG:3857')
        self.assertIsNone(self.prepare().dimensions)

    def test_workflow_extent_conflict(self):
        self.config['WORKFLOW']['Dem-Canonical']['PARAMETERS'] = {'te': '1 2 3 4'}
        with self.assertRaisesRegex(ValueError, 'overrides profile extent'):
            self.prepare()

    def test_missing_crs(self):
        self.config['PARAMETERS']['Dem-Canonical'].clear()
        with self.assertRaisesRegex(ValueError, 't_srs'):
            self.prepare()

    def test_invalid_crs(self):
        self.config['VARS']['SRS'] = 'invalid'
        with self.assertRaises(ValueError):
            self.prepare()

    def test_invalid_resolution_does_not_invalidate_extent(self):
        for value in ('0 1', '-1 1', 'nan 1', '1', '1 2 3', [True, 1]):
            with self.subTest(value=value):
                self.config['PARAMETERS']['Dem-Canonical']['tr'] = value
                result = self.prepare()
                self.assertIsNone(result.dimensions)
                self.assertIn('Cannot estimate', result.estimate_issue)

    def test_geographic_target(self):
        self.config['VARS']['SRS'] = 'EPSG:4326'
        self.assertEqual(self.prepare().projected, self.geographic)
