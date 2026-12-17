"""Render a textured point scene. The pose solver receives only pixels and calibration."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

from .motion import estimate,read
from .relative import Lens


def render(folder,seed=13):
    folder.mkdir(parents=True)
    rng=np.random.default_rng(seed)
    lens=Lens(480,320,575,.015,1.50)
    points=rng.uniform([-6,-4,4],[7,4,16],size=(330,3))
    textures=rng.integers(30,240,size=(len(points),13,13),dtype=np.uint8)
    centers=np.array([[0,0,0],[.65,.02,.02],[1.41,.04,.10],[1.98,.06,.22]])
    for index,center in enumerate(centers):
        rot=Rotation.from_euler("y",1.3*index,degrees=True).as_matrix()
        pixels=np.rint(lens.project((points-center)@rot.T)).astype(int)
        frame=rng.integers(12,21,size=(640,960),dtype=np.uint8)
        for (x,y),texture in zip(pixels,textures):
            if 7<=x<953 and 7<=y<633:
                frame[y-6:y+7,x-6:x+7]=texture
        Image.fromarray(frame).save(folder/f"cam-{index}.png")
    (folder/"profile.json").write_text(json.dumps(asdict(lens)))
    return centers


def demo(folder,seed=13):
    truth=render(folder,seed)
    lens=Lens(**json.loads((folder/"profile.json").read_text()))
    result=estimate(read(sorted(folder.glob("cam-*.png"))),lens)
    (folder/"path.json").write_text(json.dumps(result,indent=2))
    normalized=truth/np.linalg.norm(truth[1]-truth[0])
    errors=np.linalg.norm(normalized-np.array([r["center"] for r in result["frames"]]),axis=1)
    score=dict(error_in_first_baselines=errors.tolist(),true_centers_relative=normalized.tolist())
    (folder/"score.json").write_text(json.dumps(score,indent=2))
    return score


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_folder",type=Path)
    print(demo(parser.parse_args().new_folder))
