import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from ground import stems
from ground.desk import build
from ground.route_check import measure


def scene():
    im = Image.new('RGB', (768, 432), '#e5e5ed')
    d = ImageDraw.Draw(im)
    d.rectangle((210, 40, 221, 390), '#252525')
    d.rectangle((501, 80, 513, 370), '#493637')
    d.ellipse((376, -110, 624, 175), '#193722')
    return im


class Stems(unittest.TestCase):
    def test_scene(self):
        xs = stems.propose(scene())
        self.assertTrue(any(abs(x-507) < 10 for x in xs))
        self.assertFalse(any(abs(x-215) < 15 for x in xs))
        with self.assertRaises(ValueError):
            stems.propose(scene().resize((200, 100)))

    def test_gap_and_ambiguity(self):
        def tracks(cols, flag=False):
            return stems.link([dict(frame=i, columns=x, flags=['drop'] if i==2 and flag else [])
                               for i, x in enumerate(cols)])
        cols = [[80], [84], [], [98]]
        self.assertEqual(tracks(cols), [[[0, 80], [1, 84], [3, 98]]])
        self.assertFalse(tracks(cols, True))
        self.assertFalse(tracks([[80], [84], [82, 86]]))
        self.assertFalse(tracks([[80], [84], [], [], [94]]))

    def test_review_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/'src', Path(tmp)/'dst'
            src.mkdir()
            samples = []
            for i in range(4):
                name = f'v0-{i}.png'
                scene().save(src/name)
                samples.append(dict(frame=i, pts_s=i*.2, image=name, columns=[], flags=[]))
            stream = dict(lens=0, preview_px=[768,432], samples=samples, tracks=[], gaps_s=[])
            report = dict(kind='flat', status='evidence_only', streams=[stream], review=[])
            (src/'report.json').write_text(json.dumps(report))
            before = build(src)
            stems.run(src, dst)
            self.assertEqual(build(src), before)
            kinds = [s['kind'] for s in build(dst)['items']]
            self.assertIn('Uncertain', kinds)
            self.assertNotIn('Sighting', kinds)
            with self.assertRaises(ValueError):
                stems.run(dst, Path(tmp)/'again')
            with self.assertRaises(ValueError):
                stems.run(src, Path(tmp)/'bad', src)

    def test_combined_keeps_prior_and_obstruction(self):
        from ground.semantic import run as screen
        import numpy as np
        with tempfile.TemporaryDirectory() as name:
            src, sem, combined = [Path(name)/d for d in ('src', 'sem', 'combined')]
            src.mkdir()
            samples = []
            for i in range(4):
                image = f'v0-{i}.png'
                scene().save(src/image)
                samples.append(dict(frame=i, pts_s=i*.2, image=image, columns=[215], flags=[]))
            stream = dict(lens=0, preview_px=[768,432], samples=samples,
                          tracks=[[[i, 215] for i in range(4)]], gaps_s=[])
            report = dict(kind='flat', status='evidence_only', streams=[stream], review=[])
            (src/'report.json').write_text(json.dumps(report))
            mask = np.full((432, 768), 4, dtype='uint8')
            mask[:, :80] = 20
            screen(src, sem, lambda _: mask)
            stems.run(src, combined, sem)
            kinds = {s['kind'] for s in build(combined)['items']}
            self.assertTrue({'First pass', 'Visibility', 'Uncertain'} <= kinds)

    def test_wrong_stride(self):
        with self.assertRaises(ValueError):
            measure(dict(samples=[]), 120)
