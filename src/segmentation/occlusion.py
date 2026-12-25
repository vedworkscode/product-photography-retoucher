"""Continue a visible ribbon into an occlusion before clipping it to the front wall."""
import cv2 as cv
import numpy as np
from skimage.morphology import skeletonize


def trails(mask, scale):
    step = max(1,round(scale*.5))
    small = (mask[::step,::step]>.5).astype('uint8')
    bones = skeletonize(small).astype('uint8')
    degree = cv.filter2D(bones,-1,np.ones((3,3),np.uint8))-bones
    for y,x in zip(*np.where((bones==1)&(degree==1))):
        if min(x,y,small.shape[0]-1-y,small.shape[1]-1-x)*step<4*scale:
            continue
        path = [(x,y)]
        while len(path)*step<96*scale:
            i,j = path[-1]
            if min(i,j,bones.shape[0]-1-j,bones.shape[1]-1-i)<1:
                break
            choices = [(i+u-1,j+v-1) for v,u in zip(*np.where(bones[j-1:j+2,i-1:i+2]))
                       if (i+u-1,j+v-1) not in path[-2:]]
            if len(choices)!=1:
                break
            path += choices
        if len(path)*step>22*scale:
            yield np.array(path)*step


def continuation(path, distance, s):
    arc = np.r_[0,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]/s
    clean = (arc>min(25,arc[-1]*.29))&(arc<86)
    pts = path[clean]
    if len(pts)<6:
        return
    axis = pts[0]-pts[-1]
    axis = axis/np.linalg.norm(axis)
    normal = axis[::-1]*[-1,1]
    local = (pts-path[0])/s
    u,v = local@axis,local@normal
    if np.ptp(u)<12:
        return
    # Regularize curvature for short fragments. Estimate width away from the cap.
    a,b,c = np.polyfit(u,v,2) if np.ptp(u)>32 else (0,*np.polyfit(u,v,1))
    a = np.clip(a,-.004,.004)
    b,c = np.polyfit(u,v-a*u*u,1)
    width = np.median(distance[pts[:,1],pts[:,0]])/s
    t = np.arange(-25,76,.5)
    centers = path[0]+s*(t[:,None]*axis+(a*t*t+b*t+c)[:,None]*normal)
    tangent = axis+(2*a*t+b)[:,None]*normal
    perp = tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1,keepdims=True)
    return centers,perp*width*s, width


def resolve(top,body,s,rgb,shadow):
    h,w = top.shape
    distance = cv.distanceTransform((top>.5).astype('uint8'),cv.DIST_L2,5)
    result = top.copy()
    traces = []
    for path in trails(top,s):
        curve = continuation(path,distance,s)
        if curve is None:
            continue
        center,offset,width = curve
        x,y = path[0]
        rad = round(95*s)
        left,right = max(0,x-rad),min(w,x+rad)
        upper,lower = max(0,y-rad),min(h,y+rad)
        tile = np.s_[upper:lower,left:right]
        origin = [left,upper]
        center -= origin
        # Disconnect this arm locally to isolate the crossing surface.
        src = top[tile]
        yy,xx = np.ogrid[upper:lower,left:right]
        adjacent = ((xx-x)**2+(yy-y)**2)<(52*s)**2
        _,labels = cv.connectedComponents(((src>.5)&adjacent).astype('uint8'))
        self_id = labels[y-upper,x-left]
        other = ((labels!=0)&(labels!=self_id)).astype('uint8')
        if not self_id or not other.any():
            continue
        wall = other.copy()
        for t in np.linspace(0,1,20):
            shift = np.float32([[1,0,(w*.5-x)*.019*t],[0,1,20*s*t]])
            wall |= cv.warpAffine(other,shift,src.shape[::-1])
        def hits(mask, p):
            ix,iy = np.rint(p).astype(int).T
            return mask[iy.clip(0,len(mask)-1),ix.clip(0,mask.shape[1]-1)]
        found = np.flatnonzero(hits(wall,center))
        if not len(found) or found[0]>130:
            continue
        stop = found[0]
        if stop<40 or hits(body[tile],center[35:stop]).mean()<.85:
            continue
        # Require material in the photograph between the tip and wall.
        r,_,b = cv.split(rgb[tile])
        neutral = (cv.subtract(b,r)<24).astype('float32')
        if hits(neutral,center[40:max(stop,45)]).mean()<.8:
            continue
        cut = min(len(center),stop+round(4*width))
        center,offset = center[:cut],offset[:cut]
        poly = np.vstack([center+offset,(center-offset)[::-1]])
        band = cv.fillPoly(np.zeros_like(wall),[np.rint(poly).astype('int32')],1)
        # Keep only the approach side of the occluder.
        _,ids = cv.connectedComponents(band & (1-wall))
        index = hits(ids,center[15:16])[0]
        if not index:
            continue
        under = (ids==index).astype('float32')
        under = cv.GaussianBlur(under,(0,0),s*.32)
        # Replace the rounded cap. Blend back along the fitted rails, never
        # past the projected foreground edge. Preserve genuine gaps and free ends.
        axis = center[min(45,len(center)-1)]-center[15]
        axis /= np.linalg.norm(axis)
        ahead = ((xx-x)*axis[0]+(yy-y)*axis[1])/s
        blend = np.clip((ahead+22)/15,0,1)
        blend *= np.clip((48-np.hypot(xx-x,yy-y)/s)/10,0,1)
        blend *= cv.GaussianBlur(((labels==self_id) | ((labels==0)&(under>0))).astype("float32"),(0,0),s*.45)

        # Interpolate signed distances so the join does not leave a second outline.
        def signed(mask):
            m = (mask>.5).astype('uint8')
            return cv.distanceTransform(m,cv.DIST_L2,5)-cv.distanceTransform(1-m,cv.DIST_L2,5)
        edge = signed(src)*(1-blend)+signed(under)*blend
        patch = np.clip(edge/(s*.95)+.5,0,1)
        result[tile] += np.clip(blend*6,0,1)*(patch-result[tile])
        # Blend the projected wall into the supported silhouette at contact.
        small = cv.resize(body[tile],None,fx=1/s,fy=1/s)
        bound = cv.morphologyEx(small,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(51,51)))
        bound = cv.GaussianBlur(cv.resize(bound,src.shape[::-1]),(0,0),s*2)
        reach = np.clip((42-np.hypot(xx-x,yy-y)/s)/18,0,1)
        neutral = cv.GaussianBlur(neutral,(0,0),2*s)
        fill = np.minimum(bound,neutral)*reach
        # Smooth the new silhouette together with the surrounding material.
        filled = cv.GaussianBlur(np.maximum(body[tile],fill).astype('float32'),(0,0),s*2.5)
        body[tile] += reach*(np.clip((filled-.5)*3+.5,0,1)-body[tile])
        # Contact shading at the underside of the foreground housing.
        depth = cv.distanceTransform(1-wall,cv.DIST_L2,5)
        result[tile] *= 1-.16*np.exp(-depth/(2*s))*under*blend
        # Cast onto the lower wall as well as the illuminated face.
        edge = cv.GaussianBlur(wall.astype('float32'),(0,0),.55*s)
        # A narrow continuous contact line identifies the occluding wall
        # through the entire width of the lower ribbon, including its side.
        inside = cv.distanceTransform(wall,cv.DIST_L2,5)
        contact = np.exp(-(inside+depth)/(1.6*s))
        penumbra = (1-edge)*np.exp(-depth/(6*s))
        lower = cv.GaussianBlur(band.astype("float32"),(0,0),s*5)
        shade = np.minimum(1,contact+.70*penumbra)*reach
        shade *= np.minimum(1,.68+lower)*(1-other)
        shadow[tile] = np.maximum(shadow[tile],shade*body[tile])
        traces.append([int(x),int(y)])
    return result,traces
