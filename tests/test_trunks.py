import tempfile
import unittest
from pathlib import Path

from PIL import Image
import numpy as np

from ground.trunk_data import read_pair, select

try:
    import torch
except ImportError:
    torch = None


class Data(unittest.TestCase):
    def test_groups_are_disjoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for i in range(29):
                for j in range(12):
                    (root/f'{i:02}_trunk_{j}.jpg').touch()
            rows = list(select(root))
            self.assertEqual(rows, list(select(root)))
            self.assertEqual(len(rows), 290)
            self.assertEqual(len(set((s, name) for s, name, _ in rows)), 29)
            self.assertEqual(sum(s == 'test' for s, _, _ in rows), 50)

    def test_alignment_and_indices(self):
        with tempfile.TemporaryDirectory() as temp:
            img, mask = Path(temp)/'x.jpg', Path(temp)/'m.png'
            Image.new('RGB', (64, 80)).save(img)
            Image.new('L', (64, 80), 11).save(mask)
            self.assertEqual(int(read_pair(img, mask)[..., 3].sum()), 128*128)
            for size, value in [((64, 80), 255), ((64, 80), 0), ((80, 64), 4)]:
                Image.new('L', size, value).save(mask)
                with self.assertRaises(ValueError):
                    read_pair(img, mask)


@unittest.skipUnless(torch, 'optional PyTorch')
class Training(unittest.TestCase):
    def test_counts(self):
        from ground.trunk_net import scores
        pred = torch.tensor([True, False, True, False])
        truth = torch.tensor([True, True, False, False])
        score = scores(pred, truth)
        self.assertAlmostEqual(score['iou'], 1/3)
        self.assertEqual(score['precision'], .5)
        self.assertIsNone(scores(pred & False, truth)['precision'])

    def test_odd_resolution(self):
        from ground.trunk_net import Trunks, predict
        torch.set_num_threads(2)
        y = predict(Trunks(), torch.zeros(2, 3, 97, 95))
        self.assertEqual(tuple(y.shape), (2, 97, 95))
        self.assertTrue(torch.isfinite(y).all())
