"""No downloads, imagery or field records needed."""
import json
from pathlib import Path
import unittest

import numpy as np

from scripts.canopy import crowns
from scripts.rights import eligible
from scripts.walk import process


def peaks(grid, resolution=(1, 2), **changes):
    params = dict(min_height=2, smooth_m=0.5, sep_m=5, max_crown_m=4, max_peaks=10)
    return list(crowns(grid, resolution, **{**params, **changes}))


class Canopy(unittest.TestCase):
    def test_rectangular_cells(self):
        for y, x in [(10, 16), (13, 10)]:
            grid = np.zeros((30, 30))
            grid[10, 10] = grid[y, x] = 30
            self.assertEqual(len(peaks(grid)), 2)
            self.assertEqual(len(peaks(grid.T, (2, 1))), 2)

    def test_nearby_peaks(self):
        grid = np.zeros((30, 30))
        grid[10, 10] = grid[12, 10] = 30
        self.assertEqual(len(peaks(grid)), 1)

    def test_no_canopy(self):
        self.assertEqual(peaks(np.full((9, 9), np.nan)), [])
        self.assertEqual(peaks(np.zeros((9, 9))), [])

    def test_metric_radius_and_strip_boundary(self):
        grid = np.zeros((512, 21))
        grid[250:261, 5:16] = 12
        grid[255, 10] = 16
        item, = peaks(grid, smooth_m=0, max_peaks=1)
        self.assertEqual(item[3], (6, 253, 15, 258))
        self.assertEqual(item[4], 25)

    def test_nodata_is_excluded(self):
        a = np.full((13, 13), np.nan)
        a[5:8, 5:8] = 20
        item, = peaks(a, max_crown_m=5)  # Entire 2 x 4 m patch, including diagonal
        self.assertAlmostEqual(item[2], 20)
        self.assertEqual(item[4], 9)

    def test_bad_resolution(self):
        with self.assertRaises(ValueError):
            peaks(np.zeros((3, 3)), (1, 0))


class Street(unittest.TestCase):
    def setUp(self):
        self.b = json.loads((Path(__file__).parents[1] / "examples/block.json").read_text())
        self.control = dict(epsg=32618, start_en=[500000, 4200000], end_en=[500000, 4200040],
                            tolerance_m=0.25, checks=[dict(local=[20, 2], en=[499998, 4200020])])

    def test_local(self):
        r = process(self.b)
        self.assertNotIn("candidates", r)
        self.assertEqual(r["observations"][1]["review"], ["revisit"])
        self.assertEqual(r["observations"][0]["nearby"], ["pass2-A"])
        self.assertEqual(r["observations"][3]["nearby"], ["pass1-A"])

    def test_held_out_check(self):
        r = process(dict(self.b, control=self.control))
        features = r["candidates"]["features"]
        self.assertEqual(len(features), 3)
        self.assertLess(features[0]["geometry"]["coordinates"][0], -75)
        self.assertGreater(features[1]["geometry"]["coordinates"][0], -75)
        self.assertIsNone(features[0]["properties"]["accuracy_m"])

    def test_failed_or_absent_check(self):
        for change in (dict(checks=[]), dict(end_en=[500000,4200410]),
                       dict(checks=[dict(local=[20,2], en=[499997,4200020])])):
            r = process(dict(self.b, control={**self.control, **change}))
            self.assertNotIn("candidates", r)
            self.assertEqual(r["status"], "control_review")

    def test_geographic_and_foot_units_rejected(self):
        for epsg in (4326, 2263):
            with self.assertRaises(ValueError):
                process(dict(self.b, control=dict(self.control, epsg=epsg)))

    def test_invalid_records(self):
        for bad in (dict(station_m=41), dict(left_m=float("nan")), dict(id="pass1-C"),
                    dict(kind="blocked"), dict(kind="crown")):
            with self.assertRaises(ValueError):
                process(dict(self.b, observations=[dict(self.b["observations"][0], **bad),
                                                   self.b["observations"][2]]))


class Catalog(unittest.TestCase):
    def test_exclusions(self):
        for label in ("CC-BY-NC 4.0", "CC BY-SA 4.0", None, "unspecified"):
            self.assertFalse(eligible(label, False))
        for flag in (True, None, "unknown", ""):
            self.assertFalse(eligible("CC-BY 4.0", flag))
        self.assertTrue(eligible("CC BY 4.0", "False"))
        self.assertTrue(eligible("Public domain", 0))
