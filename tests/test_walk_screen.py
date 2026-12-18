import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from ground.landmarks import Lens, locate, reconstruct
from ground.motion_demo import render
from ground.semantic import measure, screen


class ScreenTests(unittest.TestCase):
    def test_canopy_pole_and_seam(self):
        labels = np.zeros((100, 200), dtype=np.uint8)
        labels[:70] = 4
        labels[70:, 55:66] = 93
        labels[:, -5:] = 4
        labels[:, :6] = 4
        labels[40:80, 105:150] = 20
        support, spans = measure(labels, [0, 60], True)
        self.assertEqual(support, {0: 1., 60: 0.})
        self.assertEqual(spans, [[105, 150]])
        self.assertFalse(measure(np.full_like(labels, 20), [0])[1])

    def test_review_and_suppression_preserve_evidence(self):
        tracks = [[[f, x] for f in range(4)] for x in (10, 20, 30)]
        stream = dict(tracks=tracks, samples=[dict(frame=i, flags=[]) for i in range(4)])
        scores = {f: {10: 1., 20: .4, 30: 0.} for f in range(4)}
        self.assertEqual(screen(stream, scores), dict(candidate=1, review=1, suppressed=1))
        self.assertEqual(stream['tracks'], [tracks[0]])
        self.assertEqual(len(stream['semantic_tracks']), 3)
        self.assertTrue(all(f['flags'] for f in stream['samples']))

    def test_overhead_only_routes_to_review(self):
        stream = dict(tracks=[[[i, 2] for i in range(3)]], samples=[])
        result = screen(stream, {i: {2: 0.} for i in range(3)},
                        {i: {2: .75} for i in range(3)})
        self.assertEqual(result, dict(candidate=0, review=1, suppressed=0))

    def test_reject_parallel_or_repeated_rays(self):
        frames = [dict(center=[i, 0, 0], camera_to_first=np.eye(3)) for i in range(3)]
        lens = Lens(0, 0, 500, 0, 1.5)
        for ids in ([0, 1, 2], [0, 0, 2], [-1, 1, 2]):
            with self.assertRaises(ValueError):
                locate(frames, lens, [[i, 0, 0] for i in ids])

    def test_motion_to_point(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)/'test'
            centers = render(folder)
            lens = Lens(**json.loads((folder/'profile.json').read_text()))
            point = np.array([.7, .6, 6.])
            obs = []
            for i, c in enumerate(centers):
                r = Rotation.from_euler('y', 1.3*i, degrees=True).as_matrix()
                pixel = lens.project((r@(point-c))[None])[0]
                obs.append([i, *np.rint(pixel).tolist()])
            bad = [row.copy() for row in obs]
            bad[2][2] += 80
            result = reconstruct(sorted(folder.glob('cam-*.png')), lens, {'p': obs, 'bad': bad})
            self.assertEqual(result['units'], 'first_baseline')
            self.assertIn('review', result['landmarks']['bad'])
            target = point/np.linalg.norm(centers[1]-centers[0])
            self.assertLess(np.linalg.norm(result['landmarks']['p']['point']-target), .25)

    def test_repeat_requires_unambiguous_endpoint(self):
        from PIL import Image
        from ground.relink import suggestions
        with TemporaryDirectory() as d:
            folder = Path(d)
            image = np.random.default_rng(4).integers(0, 256, (100, 120), dtype=np.uint8)
            Image.fromarray(image).save(folder/'p.png')
            stream = dict(preview_px=[120, 100], semantic_tracks=[],
                          samples=[dict(image='p.png', frame=i, pts_s=i*.2) for i in range(9)])
            for j in [0, 4]:
                stream['semantic_tracks'].append(dict(decision='candidate',
                    track=[[i, 50] for i in range(j, j+3)]))
            self.assertEqual(len(suggestions(stream, folder)), 1)
            stream['semantic_tracks'].append(dict(decision='review',
                track=[[i, 50] for i in range(5, 8)]))
            self.assertEqual(suggestions(stream, folder), [])

    def test_replay_regressions(self):
        from ground.walk_benchmark import checks
        self.assertFalse(checks('pano', []))
        self.assertFalse(checks('sample-5s', []))
        self.assertFalse(checks('u106', [dict(track=[[8, 310]], decision='suppressed')]))
        self.assertTrue(checks('u106', [dict(track=[[8, 310]], decision='review')]))
