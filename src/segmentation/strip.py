import cv2 as cv
import numpy as np


def largest(binary):
    n, labels, stats, _ = cv.connectedComponentsWithStats(binary)
    if n < 2:
        raise ValueError("No ribbon found")
    return (labels == (1 + stats[1:, 4].argmax())).astype('uint8')


def detect(rgb):
    h, w = rgb.shape[:2]
    scale = w / 1000
    r, _, b = cv.split(cv.GaussianBlur(rgb, (0, 0), scale * .38))
    raw = ((cv.subtract(b, r) < 22) & (r > np.where(np.arange(h)[:,None] < h*.4,159,176))).astype('uint8')
    k = round(scale * 3.6) | 1
    top = largest(cv.morphologyEx(raw, cv.MORPH_CLOSE, cv.getStructuringElement(cv.MORPH_ELLIPSE, (k,k))))
    contours, _ = cv.findContours(top, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cv.drawContours(top, contours, -1, 1, -1)
    # The foreground has a single crossing per column. Close the open seam at the frame.
    front = top[:, :w//3]
    front[:] = np.minimum(np.maximum.accumulate(front,axis=0),
                          np.maximum.accumulate(front[::-1],axis=0)[::-1])
    top = cv.GaussianBlur(top.astype('float32'), (0,0), scale*1.05)
    top = np.clip((top-.5)*4+.5,0,1)
    # Smooth dust-sized notches along the foreground rail.
    region = top[int(h*.75):,:w//2]
    if not (region.max(axis=0)>.5).all():
        return top
    for edge in (region,region[::-1]):
        curve = (edge>.5).argmax(axis=0).astype('float32')
        pad = round(35*scale)
        padded = np.pad(curve,pad,mode='reflect')
        fitted = cv.GaussianBlur(padded[:,None],(1,0),14*scale).ravel()[pad:-pad]
        blend = np.clip(3 - 10*np.arange(len(curve))/w,0,1)
        fitted = curve + blend*(fitted-curve)
        rows = np.arange(len(edge))[:,None]
        fit = np.clip((rows-fitted)/2+.75,0,1)
        edge[:] = np.where(rows < curve+4*scale, blend*fit+(1-blend)*edge,edge)
    return top



def footprint(top):
    h,w = top.shape
    # Perspective displacement of the lower edge relative to the top.
    return cv.warpAffine(top, np.float32([[.965,0,.014*w],[0,1.015,.0125*w]]),
                         (w,h), borderMode=cv.BORDER_REPLICATE)
