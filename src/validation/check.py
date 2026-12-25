from pathlib import Path
import json
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

root = Path('outputs/verified')
job = json.loads((root/'manifest.json').read_text())
size = (job['width'],job['height'])


def load(name):
    im = Image.open(root/(name+'.png'))
    assert im.size == size, name
    return im


def sheet(names, dest):
    points = [(430,142),(600,248),(731,389),(650,493),(12,580),(940,104)]
    out = Image.new('RGB',(460*len(names),6*306),'#141414')
    draw = ImageDraw.Draw(out)
    for col,name in enumerate(names):
        im = load(name)
        for row,(x,y) in enumerate(points):
            x = max(180,int(size[0]*x/1000))
            y = int(size[0]*y/1000)
            tile = im.crop((x-180,y-110,x+180,y+110))
            out.paste(tile.resize((456,279),Image.Resampling.LANCZOS),(460*col,306*row+22))
            draw.text((460*col,306*row+3),f'{name}   {x}, {y}',fill='white')
    out.save(root/dest)


if __name__ == '__main__':
    for name in ['product','diffuser']:
        mask = (np.asarray(load(name))>127).astype('uint8')
        count = cv.connectedComponents(mask)[0]-1
        print(name,count,'components, exit heights',mask[:,0].sum(),mask[:,-1].sum())
        assert count==1 and mask[:,0].any() and mask[:,-1].any()
    for name in ['Black-test','Grey-test','White-test','isolated']:
        im=load(name)
        print(name,im.mode)
        if name=='isolated':
            assert im.getchannel('A').getextrema()==(0,255)
        im.thumbnail((630,440))
        im.save(root/(name+'-small.png'))
    proof = np.asarray(load('premium-preview').convert('RGB'))
    for name in ['before','expected']:
        diff = cv.absdiff(proof,np.asarray(load(name).convert('RGB')))
        print(name,'mean/max difference',diff.mean(),diff.max())
        if name=='before':
            assert diff.max()<=1
    Image.fromarray(proof).resize((1100,round(1100*size[1]/size[0]))).save(root/'proof.png')
    sheet(['premium-preview','White-test','segmentation'],'qa.png')
    sheet(['product','diffuser','housing','channel','contact','background'],'masks.png')
