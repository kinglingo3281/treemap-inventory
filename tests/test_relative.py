import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from ground.relative import Lens, recover, unit


class RelativePose(unittest.TestCase):
    def setUp(self):
        self.lens = Lens(960, 960, 520, .012, 1.7)
        self.rng = np.random.default_rng(39)
        self.xyz = self.rng.uniform([-4,-2,3], [4,2,12], (120,3))
        self.r = Rotation.from_euler("xyz", [3,-6,4], degrees=True).as_matrix()

    def test_round_trip(self):
        xyz = np.vstack([self.xyz, [0,0,1], [1,0,-.04]])
        np.testing.assert_allclose(self.lens.rays(self.lens.project(xyz)), unit(xyz), atol=1e-10)

    def test_profile(self):
        with self.assertRaises(ValueError):
            Lens(0,0,1,-1,1.7)
        with self.assertRaises(ValueError):
            self.lens.rays([[0,0]])

    def test_rotation_only(self):
        with self.assertRaises(ValueError):
            recover(self.lens, self.lens.project(self.xyz), self.lens.project(self.xyz@self.r.T))

    def test_blind_pose(self):
        t = np.array([-.8,.1,.2])
        a = self.lens.project(self.xyz)
        b = self.lens.project(self.xyz@self.r.T+t)
        a += self.rng.normal(0,.12,a.shape)
        b += self.rng.normal(0,.12,b.shape)
        b[:20] = np.roll(b[:20], 1, axis=0)
        r_est, t_est, good = recover(self.lens, a, b)
        self.assertLess(Rotation.from_matrix(r_est@self.r.T).magnitude(), .01)
        self.assertGreater(t_est@unit(t), .999)
        self.assertGreaterEqual(good.sum(), 90)
        self.assertLessEqual(good[:20].sum(), 1)
