import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from aerial.demo import demo, scene
from aerial.observer import observe
from aerial.strip import assemble, register


class Flight(unittest.TestCase):
    def test_mosaic(self):
        reference, _, frames, truth = scene()
        image, count, report = assemble(frames)
        self.assertEqual(report["origin_px"], [list(p) for p in truth])
        np.testing.assert_array_equal(np.asarray(image.convert("RGB")),np.asarray(reference))
        self.assertEqual(int(count.sum()),len(frames)*320*288)
        self.assertEqual(report["uncovered_pixels"],0)

    def test_preview_resampling(self):
        _,_,frames,_ = scene()
        pair = [np.asarray(f.resize((768,432)).convert("L")) for f in frames[:2]]
        self.assertEqual(register(*pair)[:2],(269,0))

    def test_no_texture(self):
        frame = np.zeros((64,64))
        with self.assertRaises(ValueError):
            register(frame,frame)

    def test_unrelated(self):
        a,b = np.random.default_rng(9).normal(110,15,(2,128,128))
        with self.assertRaises(ValueError):
            register(a,b)

    def test_gap_and_low_contrast(self):
        _,_,frames,_ = scene()
        events = list(observe(zip([0,.1,.6,.7,.8],frames[:3]+[Image.new("L",(320,288)),frames[4]]),.1))
        self.assertEqual(events[1]["relative_shift"]["dx_px"],112)
        self.assertIn("timing gap",events[2]["flags"])
        self.assertIn("low contrast",events[3]["flags"])
        for e in events[2:]:
            self.assertIsNone(e["relative_shift"])

    def test_repeated_clock(self):
        image = Image.new("L",(64,64))
        with self.assertRaises(ValueError):
            list(observe([(1,image),(1,image)],.1))

    def test_overlapping_views_do_not_multiply_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            hits = demo(Path(tmp)/"run")
            self.assertEqual(len(hits),8)
            self.assertTrue(all(h["frames"] for h in hits))
            self.assertTrue(any(len(h["frames"])>1 for h in hits))
