import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
import yaml
from PIL import Image, ImageCms

from src.core.io import read, save, SRGB
from src.segmentation.surfaces import geometry
from src.shadows.surface import surface
from src.lighting.effects import blur, lighting

OUT = Path('outputs/final')
GROUPS = ['SOURCE','BACKGROUND','SHADOWS','PRODUCT','ILLUMINATION','OPTICAL EFFECTS','ENVIRONMENT','CONTROLS']


def run(source, config, OUT=OUT, project=None):
    OUT.mkdir(parents=True,exist_ok=True)
    cfg = yaml.safe_load(Path(config).read_text())
    rgb, profile = read(source)
    h,w = rgb.shape[:2]
    encoded = (rgb*255+.5).astype('uint8')
    shadow = np.zeros((h,w),np.float32)
    guided = project and project.get('paths')
    if guided:
        from processors.led_strip.ribbons import render
        top, product, base, shadow, tone_map, report = render(project,(h,w))
    else:
        top, product, base, report = geometry(encoded,shadow)
    print(report)
    (OUT/'edges.json').write_text(json.dumps(report,indent=2))
    if not report['passed']:
        raise ValueError('Uncertain diffuser edges. Review edges.json before rendering.')
    side = product-top
    channel = np.abs(top-blur(top,1))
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
    add(3,'Original Housing',original,cv.erode(product,np.ones((7,7),np.uint8)))
    shade = original[:,:,0:1]*np.array([.61,.46,.37],np.float32)
    # Suppress isolated dark fibres inside the wall, leaving the hidden original intact.
    repaired = cv.morphologyEx(shade,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11)))
    interior = cv.erode(side,np.ones((15,15),np.uint8))
    shade += (repaired-shade)*interior[:,:,None]*.84
    del repaired
    # Extend uncontaminated interior tone across reconstructed edges.
    weight = cv.erode(side,np.ones((23,23),np.uint8))
    tone = shade[:,:,0].copy()
    source_tone = tone*weight
    tone.fill(.30)
    for radius in (28,10,3):
        support = blur(weight,radius)
        mean = blur(source_tone,radius)/np.maximum(support,.01)
        mix = np.clip((support-.02)*8,0,1)
        tone += mix*(mean-tone)
    texture = blur(weight,2)
    tone += texture*weight*(shade[:,:,0]-tone)*.65
    if guided:
        tone = tone_map
    shade = tone[:,:,None]*np.array([1,.755,.607],np.float32)
    add(3,'Sidewall Correction',shade,product)
    if guided and project.get('terminal'):
        cap = np.zeros((h,w),'uint8')
        cv.fillPoly(cap,[np.rint(np.array(project['terminal'])*w/640).astype('int32')],255)
        cover = blur(cap.astype('float32')/255,.55)
        add(3,'Terminal',original,cover)
        top = top*(1-cover)
    add(3,'Edge Highlights',[255,183,111],side*blur(top,4)*.47,'SCREEN')
    for i,layer in enumerate(lighting(top,cfg)):
        add(4 if i<2 else 5,*layer)
    if report.get('underpasses') or guided:
        add(6,'Overlap Contact',[46,24,12],shadow*.64,'MULTIPLY')
    add(6,*next(shadows))
    save(OUT/'expected.png',canvas)
    save(OUT/'quick.png',cv.resize(canvas,(1100,round(h*1100/w)),interpolation=cv.INTER_AREA))
    (OUT/'manifest.json').write_text(json.dumps(dict(source=str(source.resolve()),groups=(['ORIGINAL','BACKGROUND','SHADOWS','PRODUCT','DIFFUSER','OPTICAL EFFECTS','ENVIRONMENT','COLOUR CORRECTION','FINAL ADJUSTMENTS'] if project else GROUPS),
        layers=layers,width=w,height=h,settings=cfg)))


if __name__ == '__main__':
    run(Path(sys.argv[1] if len(sys.argv)>1 else 'inputs/original_led_strip.tif'),
        sys.argv[2] if len(sys.argv)>2 else 'config/led_strip.yaml', Path(sys.argv[3]) if len(sys.argv)>3 else OUT)
