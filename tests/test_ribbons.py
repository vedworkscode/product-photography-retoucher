import unittest

import numpy as np

from processors.led_strip.ribbons import curve, propose, render


class RibbonTests(unittest.TestCase):
    def test_proposal(self):
        rgb = np.zeros((240, 640, 3), np.uint8)
        rgb[100:120, 45:590] = 210
        paths = propose(rgb)
        self.assertEqual(len(paths), 1)
        self.assertAlmostEqual(paths[0]['width'], 20, delta=2)

    def test_periodic(self):
        path = dict(points=[[100,100],[160,40],[220,100],[160,160],[100,100]], width=16)
        points, offsets = curve(path, .8)
        np.testing.assert_allclose(points[0], points[-1])
        np.testing.assert_allclose(offsets[0], offsets[-1])
        top, product, *_ = render(dict(paths=[path]), (240,640))
        self.assertGreater(top[100,100], .95)
        self.assertEqual(product[100,160], 0)

    def test_front_housing_occludes_rear_emitter(self):
        rear = dict(points=[[200,30],[200,220]], width=18)
        front = dict(points=[[60,100],[350,100]], width=20, height=20)
        top, body, *_ = render(dict(paths=[rear, front]), (240,640))
        self.assertGreater(body[120,200], .99)
        self.assertLess(top[120,200], .01)
        self.assertGreater(top[140,200], .99)
        reverse = render(dict(paths=[front, rear]), (240,640))[0]
        self.assertGreater(reverse[120,200], .99)
        self.assertTrue(np.all(top <= body))

    def test_depth_split_continuity(self):
        path = dict(points=[[20,80],[200,80],[500,80]], width=16, splits=[1])
        top = render(dict(paths=[path]), (160,640))[0]
        self.assertGreater(top[80,30:490].min(), .99)
