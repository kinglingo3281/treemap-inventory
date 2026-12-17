"""Create a spherical review image from synchronized lens views with supplied calibration."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from .relative import Lens


def stitch(frames,profiles,width=1024):
    if len(frames)!=2 or len(profiles)!=2 or not 32<=width<=4096 or width%2:
        raise ValueError("two calibrated lenses and even width required")
    height=width//2
    inputs=[]
    for frame,profile in zip(frames,profiles):
        lens=Lens(**profile["lens"])
        rot=np.asarray(profile["rig_to_lens"],float)
        if (rot.shape!=(3,3) or not np.allclose(rot@rot.T,np.eye(3),atol=1e-6)
                or not np.isclose(np.linalg.det(rot),1)):
            raise ValueError("invalid orientation")
        if list(frame.size)!=profile["size"]:
            raise ValueError("wrong calibration size")
        inputs.append((np.asarray(frame.convert("RGB")),lens,rot))
    result=np.zeros((height,width,4),np.uint8)
    support=np.zeros((height,width),np.uint8)
    for start in range(0,height,64):
        count=min(64,height-start)
        yy,xx=np.mgrid[start:start+count,0:width]
        yaw=(xx.ravel()+.5)*2*np.pi/width-np.pi
        pitch=(yy.ravel()+.5)*np.pi/height-np.pi/2
        rays=np.c_[np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)]
        rgb=np.zeros((len(rays),3))
        weights=np.zeros(len(rays))
        bits=np.zeros(len(rays),np.uint8)
        for i,(pixels,lens,rot) in enumerate(inputs):
            camera=rays@rot.T
            angle=np.arccos(np.clip(camera[:,2],-1,1))
            idx=np.flatnonzero(angle<lens.limit-1e-8)
            x,y=lens.project(camera[idx]).T
            inside=(x>=0)&(y>=0)&(x<=pixels.shape[1]-1)&(y<=pixels.shape[0]-1)
            idx=idx[inside]
            coords=[y[inside],x[inside]]
            weight=np.minimum(1.,(lens.limit-angle[idx])/.15)
            for channel in range(3):
                rgb[idx,channel]+=weight*map_coordinates(pixels[:,:,channel],coords,order=1,output=float)
            weights[idx]+=weight
            bits[idx]|=1<<i
        block=result[start:start+count].reshape(-1,4)
        block[:,:3]=np.rint(rgb/np.maximum(weights[:,None],1e-12)).clip(0,255).astype(np.uint8)
        block[:,3]=(weights>0)*255
        support[start:start+count]=bits.reshape(count,width)
    return Image.fromarray(result),support


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",type=Path)
    p.add_argument("first",type=Path)
    p.add_argument("second",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    with Image.open(args.first) as first, Image.open(args.second) as second:
        image,mask=stitch([first,second],json.loads(args.profile.read_text()))
    args.output.mkdir(parents=True)
    image.save(args.output/"panorama.png")
    Image.fromarray(mask).save(args.output/"support.png")
