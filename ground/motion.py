"""Sparse visual motion from calibrated single-lens images. All distances are relative."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial.distance import cdist

from .relative import Lens, recover


def features(image, lens, limit=700):
    """Harris corners with mean/contrast-normalized patches for small changes of viewpoint."""
    gray = np.asarray(image.convert("L"),dtype=float)
    if gray.size>5000000:
        raise ValueError("use calibrated previews of at most five megapixels")
    gx, gy = (ndimage.sobel(gray,axis=i)/8 for i in (1,0))
    a,b,c = [ndimage.gaussian_filter(v,1.5) for v in (gx*gx,gy*gy,gx*gy)]
    score = a*b-c*c-.05*(a+b)**2
    y,x = np.where((score==ndimage.maximum_filter(score,13)) & (score>max(10,score.max()*.005)))
    h,w = gray.shape
    keep = ((x>=6)&(y>=6)&(x<w-6)&(y<h-6)&
            (np.hypot(x-lens.cx,y-lens.cy)<lens.radius(lens.limit)))
    x,y=x[keep],y[keep]
    order=np.argsort(-score[y,x],kind="stable")[:limit]
    x,y=x[order],y[order]
    if len(x)<16:
        raise ValueError("too few corners")
    patches = np.lib.stride_tricks.sliding_window_view(gray,(13,13))[y-6,x-6].reshape(len(x),-1)
    patches -= patches.mean(axis=1,keepdims=True)
    desc = patches / np.maximum(np.linalg.norm(patches,axis=1,keepdims=True),1e-9)
    return np.c_[x,y],desc


def pair(lens, first, second):
    a, desc = first
    b, other = second
    dist = cdist(desc,other)
    j = dist.argmin(axis=1)
    i = np.arange(len(a))
    runner = np.partition(dist,1,axis=1)[:,1]
    keep = (dist.argmin(axis=0)[j]==i) & (dist[i,j]<.72*runner) & (dist[i,j]<.8)
    i,j = i[keep],j[keep]
    r,t,good = recover(lens,a[i],b[j],tol=.005)
    i,j = i[good],j[good]
    left,right = lens.rays(a[i])@r.T,lens.rays(b[j])
    cos = (left*right).sum(axis=1)
    da = (cos*(right@t)-left@t)/(1-cos*cos)
    db = (right@t-cos*(left@t))/(1-cos*cos)
    return r,t,dict(zip(i,da)),dict(zip(j,db))


def estimate(images,lens):
    """First accepted step defines one unit. Refuse to bridge lost tracks."""
    previous = depths = None
    position, orientation = np.zeros(3),np.eye(3)
    path = []
    for image in images:
        current = features(image,lens)
        matches = shared = 0
        if previous is not None:
            r,t,left,right = pair(lens,previous,current)
            step = 1.
            matches = len(left)
            if depths is not None:
                ids = depths.keys() & left.keys()
                ratios = np.array([depths[i]/left[i] for i in ids])
                shared = len(ids)
                if shared < 10:
                    raise ValueError("too few shared three-view tracks")
                step = np.median(ratios)
                if not np.isfinite(step) or step<=0 or np.median(abs(ratios/step-1))>.15:
                    raise ValueError("inconsistent scale across tracks")
            orientation = orientation@r.T
            position -= step*(orientation@t)
            depths = {i:step*d for i,d in right.items()}
        path.append(dict(center=position.tolist(),camera_to_first=orientation.tolist(),
                         inliers=matches,shared=shared))
        previous = current
    if len(path)<2:
        raise ValueError("at least two frames required")
    return dict(units="first_baseline",frames=path)


def read(paths):
    shape = None
    for path in paths:
        with Image.open(path) as image:
            if shape and shape!=image.size:
                raise ValueError("changing image dimensions")
            shape=image.size
            yield image


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",type=Path)
    parser.add_argument("frames",type=Path,nargs="+")
    args=parser.parse_args()
    lens=Lens(**json.loads(args.profile.read_text()))
    print(json.dumps(estimate(read(args.frames),lens),allow_nan=False,indent=2))
