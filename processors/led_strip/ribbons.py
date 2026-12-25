"""Editable ribbons in a width-normalized image plane. Paths run back to front."""
import cv2 as cv
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from skimage.morphology import skeletonize


def propose(rgb):
    """Trace chains between endpoints and junctions, including cycles."""
    h,w = rgb.shape[:2]
    a = cv.resize(rgb,(1280,round(h*1280/w)),interpolation=cv.INTER_AREA)
    r,_,b = cv.split(a)
    seed = ((cv.subtract(b,r)<22)&(r>143)).astype('uint8')
    seed = cv.morphologyEx(seed,cv.MORPH_CLOSE,np.ones((4,4),np.uint8))
    seed = cv.morphologyEx(seed,cv.MORPH_OPEN,np.ones((4,4),np.uint8))
    dist = cv.distanceTransform(seed,cv.DIST_L2,5)
    line = skeletonize(seed).astype('uint8')
    deg = cv.filter2D(line,-1,np.ones((3,3),np.uint8))-line
    line[deg>2]=0
    paths=[]
    for y,x in zip(*np.where(line)):
        if not line[y,x]:
            continue
        pts=[(x,y)]
        line[y,x]=0
        for _ in range(2):
            pts.reverse()
            while True:
                i,j=pts[-1]
                neighbors=[(u,v) for v in range(max(0,j-1),min(j+2,len(line)))
                           for u in range(max(0,i-1),min(i+2,1280)) if line[v,u]]
                if not neighbors:
                    break
                i,j=neighbors[0]
                line[j,i]=0
                pts.append((i,j))
        if len(pts)<55:
            continue
        pts=np.array(pts)
        widths=gaussian_filter1d(dist[pts[:,1],pts[:,0]],10)
        idx=np.linspace(0,len(pts)-1,max(4,len(pts)//50)).astype(int)
        paths.append(dict(points=(pts[idx]/2).tolist(),widths=widths[idx].round(2).tolist(),
                          width=float(np.median(widths)),aspect=1,height=10))
    return sorted(paths,key=lambda p:np.mean(np.array(p['points'])[:,1]))


def curve(path,refine):
    pts=np.array(path['points'],float)
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    if len(pts)<2 or np.min(np.diff(u))<.01:
        raise ValueError('Separate coincident controls')
    t=np.linspace(0,u[-1],max(12,int(u[-1]*2)))
    closed=np.allclose(pts[0],pts[-1])
    p=CubicSpline(u,pts,bc_type='periodic' if closed else 'natural')(t)
    # Remove short undulations without flattening broad bends.
    if refine:
        smooth=gaussian_filter1d(p,12,axis=0,mode='wrap' if closed else 'nearest')
        p+=refine*(smooth-p)*np.clip(np.minimum(t,u[-1]-t)/18,0,1)[:,None]
    tangent=np.gradient(p,axis=0)
    if closed:
        tangent[0]=tangent[-1]=(tangent[0]+tangent[-1])/2
    normal=tangent[:,::-1]*[-1,1]
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-6)
    width=np.interp(t,u,path.get('widths',[path['width']]*len(u)))
    aspect=path.get('aspect',1)
    half=.5*width*np.hypot(normal[:,0],normal[:,1]*aspect)
    return p,normal*half[:,None]


def spans(project):
    for path in project['paths']:
        p,offset=curve(path,project.get('refine',.5))
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path['points'],axis=0),axis=1))]
        cuts=[round(arc[i]/arc[-1]*(len(p)-1)) for i in path.get('splits',[])]
        for start,end in zip([0]+cuts,cuts+[len(p)-1]):
            span=slice(max(0,start-3),min(len(p),end+4))
            yield path,p[span],offset[span],start>0


def render(project,shape):
    h,w=shape
    scale=w/640
    top,product,base,shade,tone=[np.zeros(shape,'float32') for _ in range(5)]
    checks=[]
    for path,p,offset,joined in spans(project):
        height=path.get('height',10)
        poly=np.vstack([p+offset,(p-offset)[::-1]])*scale
        direction=np.array([path.get('shift',0),height])*scale
        lo=np.maximum(0,np.floor(poly.min(0)-abs(direction)-scale*14).astype(int))
        hi=np.minimum([w,h],np.ceil(poly.max(0)+abs(direction)+scale*14).astype(int))
        if (hi<=lo).any():
            continue
        sl=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
        face=np.zeros(top[sl].shape,'uint8')
        cv.fillPoly(face,[np.rint((poly-lo)*16).astype('int32')],255,lineType=cv.LINE_AA,shift=4)
        # Extrude each face along the apparent depth of the wall.
        wall=face.copy()
        depth=np.zeros_like(face)
        for t in np.linspace(1,0,22):
            move=np.float32([[1,0,direction[0]*t],[0,1,direction[1]*t]])
            shifted=cv.warpAffine(face,move,face.shape[::-1],borderMode=cv.BORDER_REPLICATE)
            if t==1:
                foot=shifted
            cv.max(wall,shifted,wall)
            depth[shifted>127]=round(t*255)
        def alpha(m):
            return cv.GaussianBlur(m,(0,0),max(.55,scale*.18)).astype('float32')/255
        a,f=alpha(wall),alpha(face)
        lower=product[sl]
        contact=cv.GaussianBlur(a,(0,0),scale*3)
        if joined:
            cv.circle(contact,tuple(np.rint(p[0]*scale-lo).astype(int)),round((height+np.linalg.norm(offset[0])+15)*scale),0,-1)
        shade[sl]=np.maximum(shade[sl],lower*contact*1.75)*(1-a)
        top[sl]=f+(1-a)*top[sl]
        base[sl]=np.maximum(base[sl],alpha(foot))
        d=cv.GaussianBlur(depth,(0,0),max(.7,scale*.36)).astype('float32')/255
        value=path.get('tone',.32)*(.71+.43*(1-d)+.06*np.exp(-((d-.88)/.07)**2))
        tone[sl]=tone[sl]*(1-a)+a*value
        lower[:]=np.maximum(lower,a)
        if joined:
            cv.circle(shade[sl],tuple(np.rint(p[0]*scale-lo).astype(int)),round(16*scale),0,-1)
        checks.extend(np.rint(p[len(p)//2]*scale).astype(int).reshape(1,2).tolist())
    top=np.minimum(top,product)
    count=cv.connectedComponents((top>.5).astype('uint8'))[0]-1
    return top,product,base,shade.clip(0,1),tone,dict(mode='surfaces',engine='ribbons',
            passed=bool(count and top.mean()<.7),components=count,junctions=checks,paths=len(checks))
