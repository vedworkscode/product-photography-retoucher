from pathlib import Path
from io import BytesIO

import numpy as np
import tifffile
from PIL import Image, ImageCms

SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))


def read(path):
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        if page.photometric.name != "RGB" or page.bitspersample not in (8,16):
            raise ValueError("Expected RGB 8/16 TIFF")
        data = page.asarray()
        if page.planarconfig == 2:
            data = data.transpose(1,2,0)
        tag = page.tags.get(34675)
        profile = ImageCms.ImageCmsProfile(BytesIO(tag.value)) if tag else SRGB
        print(data.shape, data.dtype, ImageCms.getProfileName(profile).strip())
        return data[:,:,:3].astype(np.float32) / np.iinfo(data.dtype).max, profile


def save(path, pixels):
    Image.fromarray(np.clip(pixels*255+.5,0,255).astype(np.uint8)).save(
        Path(path), icc_profile=SRGB.tobytes(), compress_level=1)
