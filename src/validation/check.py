import sys
from pathlib import Path
import json
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

root = Path(sys.argv[1] if len(sys.argv)>1 else 'outputs/final')
job = json.loads((root/'manifest.json').read_text())
size = (job['width'],job['height'])


def load(name):
    im = Image.open(root/(name+'.png'))
    assert im.size == size, name
    return im


def sheet(names, dest):
    points = [(430,142),(600,248),(731,389),(650,493),(12,580),(940,104)]
    report = json.loads((root/'edges.json').read_text())
    points = [(int(size[0]*x/1000),int(size[0]*y/1000)) for x,y in points]
    if report.get('mode')=='surfaces':
        points = (report.get('underpasses',[])+report['junctions'])[:18]
        contour = np.vstack(cv.findContours((np.asarray(load('diffuser'))>127).astype('uint8'),
                            cv.RETR_LIST,cv.CHAIN_APPROX_NONE)[0])[:,0]
        points += contour[np.linspace(0,len(contour)-1,6,dtype=int)].tolist()
    out = Image.new('RGB',(460*len(names),len(points)*306),'#141414')
    draw = ImageDraw.Draw(out)
    for col,name in enumerate(names):
        im = load(name)
        for row,(x,y) in enumerate(points):
            x = max(180,min(size[0]-180,x))
            y = max(110,min(size[1]-110,y))
            tile = im.crop((x-180,y-110,x+180,y+110))
            out.paste(tile.resize((456,279),Image.Resampling.LANCZOS),(460*col,306*row+22))
            draw.text((460*col,306*row+3),f'{name}   {x}, {y}',fill='white')
    out.save(root/dest)


if __name__ == '__main__':
    for name in ['product','diffuser']:
        mask = (np.asarray(load(name))>127).astype('uint8')
        count = cv.connectedComponents(mask)[0]-1
        print(name,count,'components, exit heights',mask[:,0].sum(),mask[:,-1].sum())
        report = json.loads((root/'edges.json').read_text())
        assert report['passed'] and count>0
        if report.get('mode')!='surfaces':
            assert count==1 and mask[:,0].any() and mask[:,-1].any()
        elif name=='diffuser':
            assert count==report['components']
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
