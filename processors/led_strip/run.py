import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
import yaml
from PIL import Image, ImageCms

from src.core.io import read, save, SRGB
from src.segmentation.strip import detect, footprint
from src.shadows.surface import surface
from src.lighting.effects import blur, lighting

OUT = Path('outputs')
GROUPS = ['SOURCE','BACKGROUND','SHADOWS','PRODUCT','ILLUMINATION','OPTICAL EFFECTS','ENVIRONMENT','CONTROLS']


def run(source, config):
    OUT.mkdir(exist_ok=True)
    cfg = yaml.safe_load(Path(config).read_text())
    rgb, profile = read(source)
    h,w = rgb.shape[:2]
    encoded = (rgb*255+.5).astype('uint8')
    top = detect(encoded)
    if not all(top[:,i].max()>.9 for i in [0,-1]):
        raise ValueError('Check segmentation at frame exits')
    base = footprint(top)
    product = np.maximum(top,base)
    for t in np.linspace(.1,.9,9):
        shift = np.float32([[1-.035*t,0,.014*w*t],[0,1+.015*t,.0125*w*t]])
        product = np.maximum(product,cv.warpAffine(top,shift,(w,h),borderMode=cv.BORDER_REPLICATE))
    side = product-top
    channel = np.abs(top-blur(top,1))
    detail = ((.78-rgb[:,:,0])*6).clip(0,1)
    original = np.asarray(ImageCms.profileToProfile(Image.fromarray(encoded),profile,SRGB)).astype('float32')/255
    del rgb, encoded
    masks = dict(product=product,diffuser=top,housing=side,channel=channel,
                 contact=base,background=1-product)
    for name,mask in masks.items():
        cv.imwrite(str(OUT/(name+'.png')),(mask*255).astype('uint8'))
    save(OUT/'segmentation.png',np.stack([top,side+channel,base*.45],axis=2))
    layers = []
    canvas = np.zeros_like(original)

    def add(group,name,color,alpha,mode='NORMAL'):
        if isinstance(color,list):
            color = np.array(color,np.float32)/255
        a = np.broadcast_to(np.clip(alpha,0,1),(h,w))
        pixels = np.empty((h,w,4),np.float32)
        pixels[:,:,:3] = color
        pixels[:,:,3] = a
        save(OUT/(name+'.png'),pixels)
        layers.append([group,name,mode])
        if name in ('Black','Grey','White'):
            return
        if mode == 'MULTIPLY':
            color = canvas*color
        if mode == 'SCREEN':
            color = 1-(1-canvas)*(1-color)
        canvas[:] += (color-canvas)*a[:,:,None]

    for name,v in [('Black',6),('Grey',128),('White',255)]:
        add(1,name,[v]*3,1)
    y,x = np.ogrid[:h,:w]
    grad = np.exp(-((x/w-.32)**2+(y/h-.52)**2)*4).astype('float32')
    grain = np.random.default_rng(21).standard_normal((h,w,1),dtype=np.float32)*.005
    add(1,'Premium',grad[:,:,None]*(np.array(cfg['background'],np.float32)/255)+.013+grain,1)
    del grain
    shadows = surface(base,product,cfg)
    add(2,*next(shadows))
    add(2,*next(shadows))
    add(3,'Original Housing',original,product)
    shade = original[:,:,0:1]*np.array([.61,.46,.37],np.float32)
    # Suppress isolated dark fibres inside the wall, leaving the hidden original intact.
    repaired = cv.morphologyEx(shade,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11)))
    interior = cv.erode(side,np.ones((15,15),np.uint8))
    shade += (repaired-shade)*interior[:,:,None]*.84
    del repaired
    shade *= (.60+.40*blur(product,1.2))[:,:,None]
    add(3,'Sidewall Correction',shade,(side*1.6).clip(0,1))
    add(3,'Edge Highlights',[255,183,111],side*blur(top,4)*.47,'SCREEN')
    for i,layer in enumerate(lighting(top,detail,cfg)):
        add(4 if i<3 else 5,*layer)
    add(6,*next(shadows))
    save(OUT/'expected.png',canvas)
    save(OUT/'quick.png',cv.resize(canvas,(1100,round(h*1100/w)),interpolation=cv.INTER_AREA))
    (OUT/'manifest.json').write_text(json.dumps(dict(source=str(source.resolve()),groups=GROUPS,
        layers=layers,width=w,height=h,settings=cfg)))


if __name__ == '__main__':
    run(Path(sys.argv[1] if len(sys.argv)>1 else 'inputs/original_led_strip.tif'),
        sys.argv[2] if len(sys.argv)>2 else 'config/led_strip.yaml')
