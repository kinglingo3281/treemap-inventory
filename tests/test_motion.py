import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from ground.motion import estimate,read
from ground.motion_demo import demo, render
from ground.relative import Lens


class Motion(unittest.TestCase):
    def test_from_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            for seed in (13,15):
                folder = Path(tmp)/str(seed)
                errors = demo(folder,seed)["error_in_first_baselines"]
                self.assertLess(max(errors),.09)
                solution = json.loads((folder/"path.json").read_text())
                self.assertEqual(solution["units"],"first_baseline")
                self.assertGreaterEqual(solution["frames"][-1]["shared"],10)

    def test_frozen_and_missing_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"sim"
            render(folder)
            lens = Lens(**json.loads((folder/"profile.json").read_text()))
            with self.assertRaises(ValueError):
                estimate(read([folder/"cam-0.png"]*2),lens)
            with self.assertRaises(ValueError):
                estimate([Image.new("L",(100,100))]*2,lens)
