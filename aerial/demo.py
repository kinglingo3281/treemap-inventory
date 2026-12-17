"""Two synthetic flight lines, a strip mosaic and an independent simulated height surface."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from scripts.canopy import crowns
from .strip import write


def scene():
    rng = np.random.default_rng(314)
    y,x = np.indices((384,768))
    ground = np.zeros(x.shape)
    for col,row,top,sigma in [(80,110,15,29),(235,140,22,38),(305,146,17,31),
                              (434,70,11,21),(560,250,24,44),(180,300,18,32),
                              (690,132,21,34),(405,289,14,24)]:
        z = top*np.exp(-((x-col)**2+(y-row)**2)/(2*sigma**2))
        ground = np.maximum(ground,z)
    rgb = np.stack([91-1.8*ground,75+3.5*ground,52+.5*ground],axis=-1)
    rgb += rng.normal(0,10,size=ground.shape)[:,:,None]
    image = Image.fromarray(np.clip(rgb,0,255).astype("uint8"))
    positions = [(x,y) for y,xs in [(0,range(0,449,112)),(96,range(448,-1,-112))] for x in xs]
    frames = [image.crop((x,y,x+320,y+288)) for x,y in positions]
    return image, ground, frames, positions


def demo(folder):
    reference, heights, frames, positions = scene()
    image, report = write(folder,frames)
    if report["origin_px"] != [list(p) for p in positions] or not np.array_equal(
            np.asarray(reference),np.asarray(image)[:,:,:3]):
        raise ValueError("registration disagrees with held-out scene")
    for i,frame in enumerate(frames):
        frame.save(folder/f"frame-{i:02}.png")
    # Simulated CHM is independently supplied. It cannot be inferred from this flat panorama.
    np.save(folder/"synthetic_chm.npy",heights)
    draw = ImageDraw.Draw(image)
    findings = []
    for x,y,z,box,n in crowns(heights,(.1,.1),min_height=3,smooth_m=.25,
                                sep_m=2,max_crown_m=6,max_peaks=100):
        sources = [i for i,(a,b) in enumerate(report["origin_px"])
                   if a<=x<a+320 and b<=y<b+288]
        findings.append(dict(peak_px=[x,y],smoothed_height_m=z,bounds_px=box,
                             supporting_cells=int(n),frames=sources))
        draw.rectangle(box,outline="#e6fb90",width=2)
        draw.text((x+5,y),str(len(findings)),fill="white")
    image.save(folder/"candidates.png")
    (folder/"candidates.json").write_text(json.dumps(dict(source="synthetic",candidates=findings),
                                                     indent=2,allow_nan=False))
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_folder",type=Path)
    print(len(demo(parser.parse_args().new_folder)), "synthetic canopy candidates")
