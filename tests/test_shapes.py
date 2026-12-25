import unittest

import cv2 as cv
import numpy as np

from src.segmentation.surfaces import geometry


class ShapeTests(unittest.TestCase):
    def verify(self, face):
        photo = np.full((*face.shape,3), [153,163,190],np.uint8)
        photo[face>0] = [195,194,201]
        top, product, _, report = geometry(photo)
        self.assertTrue(report['passed'])
        detected = top>.5
        self.assertGreater((detected & face).sum()/(detected | face).sum(),.91)
        return top,product,report

    def test_rings(self):
        mask = np.zeros((600,800),np.uint8)
        for radius in [85,155,225]:
            cv.circle(mask,(400,300),radius,1,16)
        top,body,report = self.verify(mask)
        self.assertEqual(report['holes'],3)
        self.assertEqual(report['components'],3)
        self.assertFalse(body[300,400])

    def test_coil(self):
        t = np.linspace(0,9*np.pi,2400)
        radius = 48+7*t
        path = np.column_stack((350+radius*np.cos(t),300+radius*np.sin(t)))
        mask = np.zeros((600,700),np.uint8)
        cv.polylines(mask,[path.astype('int32')],False,1,15)
        self.verify(mask)

    def test_occlusion(self):
        mask = np.zeros((700,850),np.uint8)
        mask[:,390:420] = 1
        mask[300:330] = 1
        mask[330:355] = 0
        for angle in range(4):
            t,_,_ = self.verify(np.rot90(mask,angle).copy())
            self.assertLess(np.rot90(t,-angle)[343,405],.1)

    def test_three_way_junction(self):
        mask = np.zeros((600,800),np.uint8)
        mask[310:330] = 1
        mask[80:315,380:400] = 1
        _,_,report = self.verify(mask)
        self.assertEqual(len(report['junctions']),1)
        x,y = report['junctions'][0]
        self.assertLess(abs(x-390)+abs(y-320),15)
