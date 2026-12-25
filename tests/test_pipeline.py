from pathlib import Path
import tempfile
import unittest

import numpy as np
import tifffile
from PIL import ImageCms

from src.core.io import read, SRGB
from src.segmentation.strip import detect
from src.lighting.effects import lighting


class PipelineTests(unittest.TestCase):
    def test_precision_and_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.tiff'
            for dtype in [np.uint8,np.uint16]:
                rgb = np.full((20,30,3),121,dtype=dtype)
                tifffile.imwrite(path,rgb,photometric='rgb',iccprofile=SRGB.tobytes())
                data,prof = read(path)
                self.assertIn('sRGB',ImageCms.getProfileName(prof))
                np.testing.assert_allclose(data*np.iinfo(dtype).max,rgb)

    def test_rail(self):
        frame = np.full((300,600,3),[154,160,191],np.uint8)
        with self.assertRaises(ValueError):
            detect(frame)
        frame[100:115]=200
        frame[107]=130
        mask=detect(frame)
        self.assertTrue((mask[107]>.95).all())
        self.assertFalse(mask[50].any())
        cfg = dict(softness=1,intensity=1,emission=[255,240,220],
                   inner_glow=.2,tight_bloom=.1,wide_bloom=.1)
        passes=list(lighting(mask,cfg))
        self.assertEqual([p[0] for p in passes],
                         ['Diffuser Emission','Inner Glow','Tight Bloom','Wide Bloom'])
        self.assertTrue(passes[0][1][107,0,0]>passes[0][1][107,0,2])

    def test_open_curve_rejects_jitter(self):
        from src.segmentation.strip import fair
        y,x = np.indices((480,1200))
        center = 210+80*np.sin(x/190)
        mask = (abs(y-center)<24+2*np.sin(x*.7)).astype('uint8')
        fit = fair(mask)
        widths = fit.sum(axis=0)
        self.assertLess(np.std(widths[50:-50]),.5)
        self.assertTrue(np.all(np.abs(widths[[0,-1]]-48)<5))
        self.assertTrue(np.all((fit>.5).sum(axis=0)>40))

    def test_edge_audit_rejects_displaced_sections(self):
        from src.validation.edges import audit
        frame = np.full((300,1600,3),[154,160,191],np.uint8)
        frame[100:145]=200
        frame[145:180]=110
        mask = detect(frame)
        self.assertTrue(audit(frame,mask)['passed'])
        for x in (0,750,1500):
            for edge in (100,139):
                with self.subTest(x=x,edge=edge):
                    damaged = mask.copy()
                    damaged[edge:edge+6,x:x+100] = 0
                    self.assertFalse(audit(frame,damaged)['passed'])

    def test_recover_dim_margins_at_either_exit(self):
        frame = np.full((300,1600,3),[154,160,191],np.uint8)
        frame[150:195]=200
        frame[189:195,:150]=171
        frame[195:220]=110
        for view in (frame,frame[:,::-1]):
            widths = detect(view).sum(axis=0)
            self.assertLess(abs(widths[0]-widths[-1]),2)
