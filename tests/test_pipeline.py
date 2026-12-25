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
        cfg = dict(softness=1,intensity=1,emission=[255,240,220],contrast=.1,
                   inner_glow=.2,tight_bloom=.1,wide_bloom=.1)
        passes=list(lighting(mask,mask*0,cfg))
        self.assertEqual(len(passes),5)
        self.assertTrue(passes[0][1][107,0,0]>passes[0][1][107,0,2])
