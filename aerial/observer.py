"""Replay recorded preview frames for the proposed read-only FPV observer."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import laplace

from .strip import register


def observe(frames, cadence_s):
    """Input pairs contain the source timestamp and a PIL image. No flight commands."""
    if not np.isfinite(cadence_s) or cadence_s <= 0:
        raise ValueError("positive sample cadence required")
    previous = last = None
    for index, (t, image) in enumerate(frames):
        if not np.isfinite(t) or (last is not None and t <= last):
            raise ValueError("nonmonotone frame clock")
        gray = np.asarray(image.convert("L"),dtype=float)
        flags = []
        delta = None
        if gray.std() < 7:
            flags.append("low contrast")
        if last is not None and t-last > 1.6*cadence_s:
            flags.append("timing gap")
        if previous is not None and not flags:
            try:
                dx,dy,score = register(previous,gray)
                delta = dict(dx_px=dx,dy_px=dy,correlation=score)
            except ValueError:
                flags.append("unregistered pair")
        yield dict(sample=index,pts_s=t,flags=flags,relative_shift=delta,
                   edge_energy=float(laplace(gray).var()),
                   clipped_fraction=float(((gray<=2)|(gray>=253)).mean()))
        previous = None if "low contrast" in flags else gray
        last = t


def previews(folder):
    report = json.loads((folder/"report.json").read_text())
    if report["kind"] != "flat" or len(report["streams"]) != 1:
        raise ValueError("use a single flat preview")
    for f in report["streams"][0]["samples"]:
        file = folder/f["image"]
        if file.resolve().parent != folder.resolve():
            raise ValueError("invalid preview path")
        with Image.open(file) as image:
            yield f["pts_s"], image.convert("L")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview_folder", type=Path)
    parser.add_argument("--cadence", type=float, required=True, help="expected sample period in seconds")
    args = parser.parse_args()
    for event in observe(previews(args.preview_folder),args.cadence):
        print(json.dumps(event,allow_nan=False))
