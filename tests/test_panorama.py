import unittest

from PIL import Image
import numpy as np

from ground.panorama import stitch


class Spherical(unittest.TestCase):
    def setUp(self):
        self.frames=[Image.new("RGB",(200,200),color) for color in ("red","blue")]
        self.profiles=[dict(lens=dict(cx=100,cy=100,focal=52,k=0,limit=1.72),
                            size=[200,200],rig_to_lens=np.diag([z,1,z]).tolist()) for z in [1,-1]]

    def test_seam(self):
        image,support=stitch(self.frames,self.profiles,160)
        self.assertEqual(set(np.unique(support)),{1,2,3})
        self.assertEqual(image.getpixel((80,40)),(255,0,0,255))
        self.assertEqual(image.getpixel((0,40)),(0,0,255,255))
        self.assertEqual(image.getpixel((0,40)),image.getpixel((159,40)))
        self.assertGreater(image.getpixel((40,40))[0],0)
        self.assertGreater(image.getpixel((40,40))[2],0)

    def test_holes(self):
        for p in self.profiles:
            p["lens"]["limit"]=1.1
        image,support=stitch(self.frames,self.profiles,160)
        self.assertTrue((support==0).any())
        np.testing.assert_array_equal(np.asarray(image)[:,:,3]==0,support==0)

    def test_reflection(self):
        self.profiles[0]["rig_to_lens"][0][0]=-1
        with self.assertRaises(ValueError):
            stitch(self.frames,self.profiles)
