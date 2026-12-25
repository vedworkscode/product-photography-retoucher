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
    return fair(top,rgb)


def evidence(path, mask, rgb):
    """Search across both sides of each rail, including the frame ends."""
    w = mask.shape[1]
    radius = max(4,round(.005*w))
    tangent = np.gradient(path,axis=0)
    normal = tangent[:,::-1]*[-1,1]
    normal /= np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-6)
    def sample(data, distances):
        coords = path[:,None,:]+normal[:,None,:]*distances[None,:,None]
        return cv.remap(data,coords.astype('float32'),None,cv.INTER_LINEAR,
                        borderMode=cv.BORDER_REPLICATE).astype('float32')
    inside = sample(mask,np.array([-3,3]))
    if inside[:,1].sum()>inside[:,0].sum():
        normal *= -1
    d = np.arange(-radius,radius+1)
    pixels = sample(rgb,d)
    red,_,blue = cv.split(pixels)
    # Bright wall transition or a shift from neutral diffuser to cool backdrop.
    step = max(1,round(.0008*w))
    drop = red[:,:-2*step]-red[:,2*step:]
    chroma = blue-red
    rise = chroma[:,2*step:]-chroma[:,:-2*step]
    score = np.maximum(drop,2.5*rise)
    score = cv.GaussianBlur(score,(0,0),max(.6,step*.5),sigmaY=4)
    offsets = d[step:-step]
    peak = (score-.28*np.abs(offsets)).argmax(axis=1)
    strength = score[np.arange(len(path)),peak]
    return normal,offsets[peak],strength


def rails_for(mask):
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
    return rails


def fair(mask,rgb=None):
    h,w = mask.shape
    rails = rails_for(mask)
    if rgb is not None:
        for path in rails:
            normal,delta,strength = evidence(path,mask,rgb)
            confidence = np.clip((strength-9)/10,0,1)
            correction = cv.GaussianBlur((delta*confidence)[:,None],(1,0),24,
                                         borderType=cv.BORDER_REFLECT)
            path += normal*correction
            # Fit each exit from the corrected interior so a bad endpoint
            # cannot anchor a false taper. Only extrapolate near-horizontal runs.
            for end in (path,path[::-1]):
                span = min(140,len(end)//6)
                x,y = end[:span].T
                if span>=20 and np.all(np.abs(np.diff(y))<4*w/2500) and abs(x[-1]-x[0])>.035*w:
                    u = np.linspace(0,1,span)
                    fit = np.polyval(np.polyfit(x[span//4:],y[span//4:],2),x)
                    blend = (1-u)**2*(1+2*u)
                    y += blend*np.clip(fit-y,-.002*w,.002*w)
            path[0,0],path[-1,0] = -2,w+1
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
