import numpy as np
from src.lighting.effects import blur


def surface(base, product, cfg):
    ambient = blur(base,cfg['ambient_softness'])
    contact = blur(base,2.6)
    yield 'Ambient Shadow', [2,3,6], np.minimum(1,ambient*1.6), 'MULTIPLY'
    yield 'Contact Shadow', [0,0,0], np.minimum(1,contact*2)*cfg['contact'], 'MULTIPLY'
    # Broader penumbra and warm grazing light beyond the occluded region.
    r = cfg['spill_radius']
    field = (blur(base,r)*2.8 + blur(base,2.6*r)*1.3).clip(0,1)
    blocked = (1-blur(base,6)*2).clip(0,1)**2
    yield 'Surface Light Spill', [246,151,84], field*blocked*(1-product)*cfg['spill'], 'SCREEN'
