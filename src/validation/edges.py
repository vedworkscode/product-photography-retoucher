"""Check every sampled section of both diffuser rails against source contrast."""
import numpy as np
from src.segmentation.strip import evidence, rails_for


def audit(rgb, alpha):
    mask = (alpha>.5).astype('uint8')
    tolerance = max(2,round(rgb.shape[1]*.0008))
    result = []
    for path in rails_for(mask):
        normal,delta,strength = evidence(path,mask,rgb)
        # Locate the delivered half-coverage boundary relative to the smooth guide.
        r = tolerance*2
        samples = np.arange(-r,r+1)
        coords = np.rint(path[:,None,:]+normal[:,None,:]*samples[None,:,None]).astype(int)
        x = coords[:,:,0].clip(0,mask.shape[1]-1)
        y = coords[:,:,1].clip(0,mask.shape[0]-1)
        boundary = mask[y,x].sum(axis=1,dtype=float)-r-.5
        error = abs(delta-boundary)
        suspect = (error>tolerance)|(strength<9)
        # Require sustained evidence. Include the first and last samples.
        n = min(9,len(path))
        hits = np.flatnonzero(np.convolve(suspect.astype(int),np.ones(n),'valid')>=.67*n)
        result.append(dict(samples=len(path),max_error=float(error.max()),
                           weak=int((strength<9).sum()),flagged_windows=len(hits),
                           locations=[path[i].round().astype(int).tolist() for i in hits[::n]]))
    return dict(tolerance=tolerance,rails=result,passed=all(not r['flagged_windows'] for r in result))
