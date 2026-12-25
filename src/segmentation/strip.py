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
    fitted = fair(top)
    # Recover the dim diffuser margins near the distant frame exit.
    rear = fitted[:int(.2*w),int(.68*w):]
    if rear.size and (rear.max(axis=0)>.9).all():
        rows = np.arange(len(rear))[:,None]
        mid = (rear*rows).sum(axis=0)/rear.sum(axis=0)
        u = np.linspace(0,1,rear.shape[1])
        amount = np.minimum(1,u*1.6)
        amount = amount*amount*(3-2*amount)
        radius = .00335*w
        rail = np.clip(.5+(radius-np.abs(rows-mid))/(.00074*w),0,1)
        rear += amount*(rail-rear)
    return fitted


def fair(mask):
    """Fit the two open rails in arc length, keeping frame crossings uncapped."""
    h,w = mask.shape
    contour = max(cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0],
                  key=cv.contourArea)[:,0]
    inside = (contour[:,0]>0) & (contour[:,0]<w-1)
    starts = np.flatnonzero(inside & ~np.roll(inside,1))
    if len(starts)!=2:
        raise ValueError("Expected exactly two open rails")
    rails = []
    for start in starts:
        part = np.roll(contour,-start,axis=0)
        stop = np.flatnonzero((part[:,0]==0)|(part[:,0]==w-1))[0]
        pts = part[:stop+1].astype(float)
        if pts[0,0]>w/2:
            pts = pts[::-1]
        if pts[-1,0]<w-2:
            raise ValueError("Rail does not cross frame")
        length = np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        step = max(1,w/2500)
        t = np.arange(0,length[-1],step)
        path = np.column_stack([np.interp(t,length,v) for v in pts.T])
        # Linear continuation avoids imposing a horizontal tangent at the crop.
        sigma = .009*w/step
        n = min(len(t)-1,int(3*sigma))
        ext = np.arange(1,int(7*sigma)+2)[:,None]
        padded = np.vstack([path[0]+ext[::-1]*(path[0]-path[n])/n,
                            path,path[-1]+ext*(path[-1]-path[-1-n])/n])
        def smooth(radius):
            return cv.GaussianBlur(padded,(1,0),radius)[len(ext):-len(ext)]
        # Cancel the leading curvature bias of Gaussian smoothing.
        fit = 2*smooth(sigma)-smooth(sigma*2**.5)
        fit[0,0],fit[-1,0] = -2,w+1
        rails.append(fit)
    # Subpixel coverage with 4x supersampling, then a small optical edge spread.
    poly = np.vstack([rails[0],rails[1][::-1]])
    hi = np.zeros((4*h,4*w),np.uint8)
    cv.fillPoly(hi,[np.rint(poly*4+1.5).astype(np.int32)],255)
    low = cv.resize(hi,(w,h),interpolation=cv.INTER_AREA).astype(np.float32)/255
    return cv.GaussianBlur(low,(0,0),max(.65,w*.00019),borderType=cv.BORDER_REPLICATE)


def project(top,t=1.):
    h,w = top.shape
    y,x = np.ogrid[:h,:w]
    # The rear wall is nearly vertical. Fade into the foreground perspective.
    k = np.clip((y/w-.15)/.20,0,1)
    k = k*k*(3-2*k)
    dx = (.014*w-.035*x)*k
    dy = (1-k)*(.0137+.0018*np.clip((x/w-.46)/.2,0,1))*w+k*(.0125*w+.015*y)
    return cv.remap(top,(x-t*dx).astype('float32'),
                    np.broadcast_to((y-t*dy).astype('float32'),top.shape),
                    cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
