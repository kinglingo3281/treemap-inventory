import io
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from ground.sandbox import demo, locate, scale
from ground.video import run, stripes, tracks
from ground.x5 import MAGIC, records, scan


class Camera(unittest.TestCase):
    def test_overlap(self):
        tail = bytearray(388)
        tail[-32:] = MAGIC
        struct.pack_into("<II", tail, 348, 488, 3)
        struct.pack_into("<I", tail, 312, 310)
        struct.pack_into("<BBII", tail, 0, 3, 0, 60, 0)
        struct.pack_into("<BBII", tail, 10, 4, 0, 32, 50)
        with self.assertRaisesRegex(ValueError, "overlap"):
            records(io.BytesIO(bytes(100)+tail))

    def test_after_prefix(self):
        row = struct.Struct("<Q6H")
        blob = b"".join(row.pack(i*1000, *([0]*6)) for i in range(3100))
        for end in (blob[-20:], b"x"):
            with self.assertRaises(ValueError):
                scan(io.BytesIO(blob+end), (0,len(blob+end)), row)

    def test_nan_exposure(self):
        data = struct.pack("<QdQd", 0, .01, 40000, np.nan)
        with self.assertRaises(ValueError):
            scan(io.BytesIO(data), (0,len(data)), struct.Struct("<Qd"), True)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            records(io.BytesIO(bytes(500)))

    def test_two_tracks_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            movie = root/"two.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "testsrc2=s=64x64:r=10:d=1", "-map", "0:v", "-map", "0:v",
                            "-c:v", "mpeg4", str(movie)], check=True)
            tail = bytearray(388)
            tail[-32:] = MAGIC
            motion = b"".join(struct.pack("<Q6H", i*1000, *([32768]*6)) for i in range(1000))
            exposure = b"".join(struct.pack("<Qd", i*100000, .01) for i in range(10))
            payload = b""
            for j, (rid, data) in enumerate([(1,b"stub"), (3,motion), (4,exposure)]):
                struct.pack_into("<BBII", tail, j*10, rid, 0, len(data), len(payload))
                payload += data
            struct.pack_into("<II", tail, 348, 388+len(payload), 3)
            struct.pack_into("<I", tail, 312, 310)
            with movie.open("ab") as out:
                out.write(payload+tail)
            folder = root/"result"
            report = run(movie, folder, "x5", 3)
            self.assertEqual([s["decoded"] for s in report["streams"]], [10,10])
            self.assertAlmostEqual(report["camera"]["relative_timing_max_error_s"], 0)
            self.assertTrue(report["review"])
            self.assertEqual(len((folder/"motion.csv").read_text().splitlines()), 1001)
            self.assertEqual(len((folder/"exposure.csv").read_text().splitlines()), 11)
            self.assertNotIn("local_xy_m", report)


class Vision(unittest.TestCase):
    def test_no_texture(self):
        self.assertEqual(stripes(Image.new("L", (512,256), 160)), [])

    def test_ambiguity(self):
        frames = [dict(frame=i, columns=c) for i,c in enumerate([[20],[19],[18,22],[21]])]
        self.assertFalse(tracks(frames, 1024))

    def test_seam(self):
        frames = [dict(frame=i, columns=[c]) for i,c in enumerate([1018,1,6])]
        self.assertFalse(tracks(frames, 1024))
        self.assertEqual(len(tracks(frames, 1024, True)), 1)

    def test_bad_geometry(self):
        x = np.arange(10.)
        self.assertIsNone(locate(x, np.ones_like(x)))
        self.assertIsNone(locate(x, np.arctan2(4, 5-x)+np.pi))
        self.assertIsNone(locate(x/100, np.arctan2(4, 5-x)))

    def test_unobservable(self):
        t = np.arange(61)/10
        imu = np.c_[np.arange(6001)/1000, np.zeros(6001)]
        with self.assertRaisesRegex(ValueError, "insufficient"):
            scale(np.c_[t,t], imu)
        imu[1200,0] += .01
        with self.assertRaisesRegex(ValueError, "timebase"):
            scale(np.c_[t,t], imu)

    def test_simulation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"demo"
            result, score = demo(root)
            self.assertAlmostEqual(result["scale"], 1.73, places=2)
            self.assertEqual(score["predictions"], 3)
            self.assertEqual(score["matched_visible"], 3)
            self.assertEqual(result["inspect_frames"], [26,27,28,29])
            review = root/"review"
            self.assertEqual(json.loads((review/"report.json").read_text())["status"],
                             "evidence_only")
            self.assertTrue((review/"review.jpg").is_file())
            with self.assertRaises(FileExistsError):
                demo(root)
