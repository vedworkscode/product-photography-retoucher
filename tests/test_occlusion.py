import unittest

import cv2 as cv
import numpy as np

from src.segmentation.occlusion import resolve


class OcclusionTests(unittest.TestCase):
    def scene(self, gap=False):
        # A lower strip curves toward the underside of a horizontal band.
        y,x=np.indices((500,1000))
        axis=470+.002*(y-200)**2
        lower=(abs(x-axis)<=10)&(y>=212)
        upper=(y>=168)&(y<188)
        mask=(upper|lower).astype('float32')
        body=((abs(x-axis)<=10)&(y>=188)|upper).astype('float32')
        rgb=np.full((500,1000,3),[155,165,190],np.uint8)
        rgb[body>0]=105
        rgb[mask>0]=192
        if gap:
            rgb[207:212]=[155,165,190]
        shadow=np.zeros_like(body)
        face,tips=resolve(mask,body,1,rgb,shadow)
        return face,tips,shadow

    def test_width_and_occlusion(self):
        face,tips,shadow=self.scene()
        self.assertEqual(len(tips),1)
        self.assertTrue((face[207,460:481]<.5).all())
        self.assertGreaterEqual((face[209]>.5).sum(),18)
        self.assertLessEqual((face[209]>.5).sum(),24)
        self.assertGreater(shadow.max(),.2)

    def test_clear_gap_is_not_joined(self):
        face,tips,shadow=self.scene(True)
        self.assertEqual(tips,[])
        self.assertFalse(face[209].any())
        self.assertFalse(shadow.any())

    def test_width_and_curve_extrapolation_at_multiple_scales(self):
        from src.segmentation.occlusion import continuation
        for s in [1, 2, 4]:
            u = np.arange(90)
            path = np.column_stack([100 + u, 60 + .002*u**2])
            path = np.rint(path*s).astype(int)
            dist = np.full((100*s,210*s),7*s,np.float32)
            center,offset,_ = continuation(path,dist,s)
            np.testing.assert_allclose(np.linalg.norm(offset,axis=1),7*s,rtol=1e-5)
            x,y = center[100]/s
            self.assertLess(abs(y-(60+.002*(x-100)**2)),1.5)

    def test_adjacent_bands_have_no_crossings(self):
        mask = np.zeros((400,800),np.float32)
        mask[110:126,100:600] = 1
        mask[145:161,100:600] = 1
        rgb = np.full((400,800,3),180,np.uint8)
        face,tips,_ = self.check_adjacent(mask,rgb)
        self.assertFalse(tips)
        np.testing.assert_array_equal(face,mask)

    def check_adjacent(self,mask,rgb):
        shadow = np.zeros_like(mask)
        top,tips = resolve(mask,mask.copy(),.8,rgb,shadow)
        return top,tips,shadow
