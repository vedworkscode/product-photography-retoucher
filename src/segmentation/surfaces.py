import cv2 as cv
import numpy as np


def components(mask, minimum):
    n, labels, stats, _ = cv.connectedComponentsWithStats(mask.astype('uint8'))
    keep = stats[:, cv.CC_STAT_AREA] >= minimum
    keep[0] = False
    return keep[labels].astype('uint8')


def kernel(radius):
    k = 2*max(1,round(radius))+1
    return cv.getStructuringElement(cv.MORPH_ELLIPSE,(k,k))


def polish(mask,s,ends=None):
    pad = int(58*s)
    extended = cv.copyMakeBorder(mask,pad,pad,pad,pad,cv.BORDER_REPLICATE)
    contours,_ = cv.findContours(extended,cv.RETR_LIST,cv.CHAIN_APPROX_NONE)
    curves = []
    for curve in contours:
        if cv.contourArea(curve)<12*s*s:
            continue
        sigma = min(8*s,len(curve)/22)
        pts = np.pad(curve[:,0].astype('float32'),((pad,pad),(0,0)),mode='wrap')
        def smooth(r):
            return cv.GaussianBlur(pts,(1,0),r)[pad:-pad]
        fit = 1.45*smooth(sigma)-.45*smooth(sigma*1.6)
        close = smooth(sigma*.32)
        mix = np.clip((np.linalg.norm(fit-close,axis=1)-2*s)/(1.8*s),0,1)
        fit += mix[:,None]*(close-fit)*.68
        if ends is not None:
            # Preserve a clipped end at an occluder instead of rounding it to a point.
            endpoint = np.zeros(len(fit),np.float32)
            for pos in ends:
                endpoint = np.maximum(endpoint, np.clip(2-np.linalg.norm(fit-pad-pos,axis=1)/(11*s),0,1))
            fit += endpoint[:,None]*(smooth(sigma*.19)-fit)
        curves.append(np.rint(fit-pad).astype('int32'))
    mask = cv.fillPoly(np.zeros_like(mask),curves,1)
    field = cv.GaussianBlur(mask.astype('float32'),(0,0),s*.65,
                            borderType=cv.BORDER_REPLICATE)
    return np.clip((field-.5)*3.5+.5,0,1)


def extend(face, body, s, ends):
    from skimage.morphology import skeletonize
    h,w = face.shape
    step = max(1,round(s*.5))
    small = face[::step,::step].copy()
    bones = skeletonize(small).astype('uint8')
    neighbors = cv.filter2D(bones,-1,np.ones((3,3),np.uint8))
    distance = cv.distanceTransform(face,cv.DIST_L2,5)
    extra = np.zeros_like(face)
    for y,x in zip(*np.where((bones==1)&(neighbors==2))):
        points = [(x,y)]
        while len(points)<round(45*s/step):
            i,j = points[-1]
            if min(i,j,bones.shape[0]-1-j,bones.shape[1]-1-i)<1:
                break
            nexts = [(i+u-1,j+v-1) for v,u in zip(*np.where(bones[j-1:j+2,i-1:i+2]))
                     if (i+u-1,j+v-1) not in points[-2:]]
            if len(nexts)!=1:
                break
            points += nexts
        if len(points)*step<20*s:
            continue
        pts = np.array(points)*step
        arc = np.r_[0,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
        fit = pts[(arc>8*s)&(arc<38*s)]
        if len(fit)<2:
            continue
        if min(x,y,small.shape[0]-1-y,small.shape[1]-1-x)*step<3*s:
            continue
        ends.append(pts[0])
        direction = fit[0]-fit[-1]
        direction = direction/np.linalg.norm(direction)
        normal = direction[::-1]*[-1,1]
        origin = fit.mean(axis=0)
        width = np.median(distance[fit[:,1],fit[:,0]])
        if width<s*1.5:
            continue
        # Continue a short distance into shadow only up to the next housing.
        start = origin + direction*10*s
        end = origin + direction*65*s
        poly = np.array([start+normal*width,start-normal*width,end-normal*width,end+normal*width])

        cv.fillConvexPoly(extra,np.rint(poly).astype('int32'),1)
    return extra & body


def crossings(top,s,points):
    """Infer the continuous pair of arms at visible three-way junctions."""
    from skimage.morphology import skeletonize
    step = max(1,round(s*.5))
    small = (top[::step,::step]>.5).astype('uint8')
    bones = skeletonize(small).astype('uint8')
    degree = cv.filter2D(bones,-1,np.ones((3,3),np.uint8))-bones
    _,_,_,centers = cv.connectedComponentsWithStats(((bones>0)&(degree>=3)).astype('uint8'))
    dist = cv.distanceTransform(small,cv.DIST_L2,5)
    yy,xx = np.where(bones)
    for x,y in centers[1:]:
        radius = np.hypot(xx-x,yy-y)*step/s
        arm = (radius>6)&(radius<40)
        local = np.zeros_like(bones)
        local[yy[arm],xx[arm]] = 1
        _,labels = cv.connectedComponents(local)
        ids = labels[yy,xx]
        arms = []
        for i in np.unique(ids[arm]):
            sel = (ids==i)&(radius>21)
            if sel.sum()<7 or radius[ids==i].min()>9:
                continue
            mid = np.array([xx[sel].mean(),yy[sel].mean()])
            vector = mid-[x,y]
            arms.append((vector/np.linalg.norm(vector),mid*step,
                         np.median(dist[yy[sel],xx[sel]])*step))
        if len(arms)!=3:
            continue
        _,i,j,k = min((arms[i][0]@arms[j][0] + .84*abs(np.log(arms[i][2]/arms[j][2])) + .32*arms[k][0][1],i,j,k) for i,j,k in [(0,1,2),(1,2,0),(2,0,1)])
        a,b = arms[i][1],arms[j][1]
        u = (b-a)/np.linalg.norm(b-a)
        v = u[::-1]*[-1,1]
        if v@arms[k][0]<0:
            v *= -1
        # Bias the upper path away from the branch, then feather the overlap.
        center = np.array([x,y])*step
        width = (arms[i][2]+arms[j][2])/2
        X,Y = np.rint(center).astype(int)
        points.append([int(X),int(Y)])
        reach = int(45*s)
        ys = slice(max(0,Y-reach),Y+reach)
        xs = slice(max(0,X-reach),X+reach)
        tile = top[ys,xs]
        dy,dx = np.ogrid[:tile.shape[0],:tile.shape[1]]
        dx = dx+xs.start-a[0]
        dy = dy+ys.start-a[1]
        along = (dx*u[0]+dy*u[1])/np.linalg.norm(b-a)
        across = dx*v[0]+dy*v[1]
        falloff = np.clip(4*along*(1-along),0,1)
        bend = np.clip((center-a)@v-width*.55,-width,width)
        gap = across-bend*falloff-width
        depth = np.clip(1-gap/(s*4),0,1)*np.clip(1+gap/s,0,1)
        tile *= 1-depth*falloff*.85
    return top


def surfaces(rgb,points,contacts,shadow):
    h,w = rgb.shape[:2]
    s = max(h,w)/1000
    r,_,b = cv.split(cv.GaussianBlur(rgb,(0,0),s*.3))
    neutral = cv.subtract(b,r)<23
    face = (neutral & (r.astype(float)-.75*cv.subtract(b,r)>133)).astype('uint8')
    face = cv.morphologyEx(face,cv.MORPH_CLOSE,kernel(2.25*s))
    face = cv.morphologyEx(face,cv.MORPH_OPEN,kernel(1.85*s))
    face = components(face,350*s*s)
    body = cv.morphologyEx(neutral.astype('uint8'),cv.MORPH_OPEN,kernel(s))
    body = cv.morphologyEx(body,cv.MORPH_CLOSE,kernel(s*1.4))
    body = components(body,100*s*s)
    n,lab,stats,_ = cv.connectedComponentsWithStats(body)
    keep = np.bincount(lab.ravel(),weights=face.ravel(),minlength=n)>120*s*s
    keep[0]=False
    body=keep[lab].astype('uint8')
    seed = face.copy()
    fade = (neutral & (r>=136)).astype('uint8')
    fade = cv.morphologyEx(fade,cv.MORPH_CLOSE,kernel(2*s))
    face |= components(fade,350*s*s) & cv.dilate(face,kernel(6*s))
    support = np.zeros_like(face)
    for t in np.linspace(0,1,15):
        matrix = np.float32([[1-.024*t,0,.012*w*t],[0,1,.019*max(h,w)*t]])
        support |= cv.warpAffine(face,matrix,(w,h),borderMode=cv.BORDER_REPLICATE)
    ends = []
    extra = extend(seed,body,s,ends)
    extra |= extend(face,body,s,ends)
    face |= extra & (1-support) & (r>79)
    face = cv.morphologyEx(face,cv.MORPH_CLOSE,kernel(2*s))
    support.fill(0)
    for t in np.linspace(0,1,15):
        matrix = np.float32([[1-.019*t,0,.0095*w*t],[0,1,.018*max(h,w)*t]])
        support |= cv.warpAffine(face,matrix,(w,h),borderMode=cv.BORDER_REPLICATE)
    body &= support
    body |= cv.erode(support,kernel(1*s))
    body = cv.morphologyEx(body,cv.MORPH_OPEN,kernel(2*s))
    body = cv.morphologyEx(body,cv.MORPH_CLOSE,kernel(3*s))
    from src.segmentation.occlusion import resolve
    top = polish(face,s*1.7,ends)
    housing = polish(body|face,s*1.7)
    adjusted, tips = resolve(top,housing,s,rgb,shadow)
    contacts.extend(tips)
    return crossings(adjusted,s,points),housing

def simple(mask):
    """Only a single unbranched left-to-right path can use the open rail fitter."""
    binary = (mask>.5).astype('uint8')
    contours,_ = cv.findContours(binary,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)
    return (len(contours)==1 and not binary[[0,-1]].any()
            and all(np.count_nonzero(np.diff(binary[:,i]))==2 for i in [0,-1]))


def geometry(rgb,shadow=None):
    from src.segmentation.strip import detect, project, fair
    from src.validation.edges import audit
    points = []
    if shadow is None:
        shadow = np.zeros(rgb.shape[:2],np.float32)
    contacts = []
    top,product = surfaces(rgb,points,contacts,shadow)
    if not top.any():
        raise ValueError("No visible luminous face candidates")
    if not contacts and not points and simple(top):
        try:
            fitted = detect(rgb)
            report = audit(rgb,fitted)
        except ValueError:
            # A seam may split the stricter open-rail threshold into fragments.
            report = None
        if report is not None:
            if not report['passed']:
                return fitted, product, fitted, dict(report,mode='rails')
            base = project(fitted)
            product = np.maximum(fitted,base)
            for t in np.linspace(.1,.9,9):
                product = np.maximum(product,project(fitted,t))
            product = np.maximum(fitted,fair((product>.5).astype('uint8')))
            return fitted, product, base, dict(report,mode='rails')
    product = np.maximum(top,product)
    base = cv.warpAffine(top,np.float32([[.981,0,.0095*rgb.shape[1]],
                         [0,1,.018*max(top.shape)]]),top.shape[::-1],borderMode=cv.BORDER_REPLICATE)
    return top,product,base,dict(inspect_regions(rgb,top,product),junctions=points,underpasses=contacts)


def inspect_regions(rgb,top,product):
    mask = (top>.5).astype('uint8')
    n,labels,stats,_ = cv.connectedComponentsWithStats(mask)
    r,_,b = cv.split(rgb)
    evidence = ((r>110)&(cv.subtract(b,r)<26))
    counts = np.bincount(labels[evidence],minlength=n)
    agreement = counts[1:]/stats[1:,cv.CC_STAT_AREA]
    contours,hierarchy = cv.findContours(mask,cv.RETR_CCOMP,cv.CHAIN_APPROX_SIMPLE)
    holes = int((hierarchy[0,:,3]>=0).sum()) if contours else 0
    passed = bool(n>1 and mask.mean()<.65 and np.all(agreement>.72)
                  and np.all(product>=top))
    return dict(mode='surfaces',components=n-1,holes=holes,
                face_support=agreement.tolist(),passed=passed)
