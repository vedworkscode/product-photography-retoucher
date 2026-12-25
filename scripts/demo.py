"""Generate a synthetic calibration arc without reading any photographs."""
from pathlib import Path
import os

import numpy as np
import tifffile
from PIL import Image

from processors.led_strip.run import run
from src.core.io import SRGB

root = Path.cwd()
folder = root/'outputs'/'demo'
folder.mkdir(parents=True,exist_ok=True)
os.chdir(folder)
y,x = np.indices((540,1080))
distance = y - 160 - 210*((x-540)/540)**2
pixels = np.full((540,1080,3),[152,164,192],dtype=np.uint8)
pixels[abs(distance-16)<17] = [108,106,115]
pixels[abs(distance)<17] = [206,205,211]
tifffile.imwrite('arc.tif',pixels,photometric='rgb',iccprofile=SRGB.tobytes())
run(Path('arc.tif'),root/'config/led_strip.yaml')
pair = Image.new('RGB',(1080,1080))
pair.paste(Image.fromarray(pixels))
pair.paste(Image.open('outputs/verified/expected.png'),(0,540))
pair.resize((720,720)).save('comparison.png')
