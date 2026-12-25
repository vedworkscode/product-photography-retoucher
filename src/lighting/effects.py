import cv2 as cv
import numpy as np


def blur(mask, radius):
    h,w = mask.shape
    sigma = radius*w/1000
    step = max(1,int(sigma/5))
    small = cv.resize(mask,(w//step,h//step),interpolation=cv.INTER_AREA)
    field = cv.GaussianBlur(small,(0,0),sigma/step,borderType=cv.BORDER_REPLICATE)
    return cv.resize(field,(w,h),interpolation=cv.INTER_CUBIC).clip(0,1)


def lighting(top, detail, cfg):
    edge = blur(top,cfg['softness'])
    # Relative linear irradiance, rolled off near the rail.
    energy = cfg['intensity'] * (.63+.37*edge)
    color = np.array(cfg['emission'],np.float32)/255
    core = np.power(energy[:,:,None],1/2.2)*color
    yield 'Diffuser Emission', core.clip(0,1), edge, 'NORMAL'
    yield 'Diffuser Detail', [147,76,32], detail*top*cfg['contrast'], 'MULTIPLY'
    yield 'Inner Glow', [255,166,76], blur(top,1.1)*cfg['inner_glow'], 'SCREEN'
    for name,key,r in [('Tight Bloom','tight_bloom',3),('Wide Bloom','wide_bloom',17)]:
        yield name, [255,157,78], blur(top,r)*cfg[key], 'SCREEN'
