"""Recover relative landmark positions from tracked pixels and image-derived motion."""
import argparse
import json
from pathlib import Path

import numpy as np

from .motion import estimate, read
from .relative import Lens, unit


def locate(frames, lens, track):
    """Observations are [zero-based image index, x, y] of one fixed landmark."""
    if len(track) < 3:
        raise ValueError("need three observations")
    ids = [row[0] for row in track]
    if (any(type(i) is not int or not 0 <= i < len(frames) for i in ids)
            or sorted(set(ids)) != ids):
        raise ValueError("invalid or repeated image index")
    pixels = np.array([row[1:] for row in track], dtype=float)
    if pixels.shape != (len(ids), 2):
        raise ValueError("need matched x and y pixels")
    centers = np.array([frames[i]['center'] for i in ids])
    rotations = np.array([frames[i]['camera_to_first'] for i in ids])
    rays = np.einsum('ijk,ik->ij', rotations, lens.rays(pixels))
    # Reject poorly constrained depth even if the residual is small.
    angle = np.rad2deg(np.arccos(np.clip(np.min(abs(rays @ rays.T)), 0, 1)))
    if angle < 5:
        raise ValueError("insufficient angular spread")
    perp = np.eye(3) - rays[:, :, None] * rays[:, None, :]
    point = np.linalg.solve(perp.sum(0), np.einsum('ijk,ik->j', perp, centers))
    alignment = (unit(point-centers)*rays).sum(1)
    error = np.rad2deg(np.arccos(np.clip(alignment, -1, 1)))
    if not np.isfinite(error).all() or error.max() > 1:
        raise ValueError("inconsistent views or behind camera")
    return dict(point=point.tolist(), spread_deg=float(angle), max_error_deg=float(error.max()))


def reconstruct(paths, lens, tracks):
    path = estimate(read(paths), lens)
    results = {}
    for key, track in tracks.items():
        try:
            results[key] = locate(path['frames'], lens, track)
        except (ValueError, np.linalg.LinAlgError) as exc:
            results[key] = dict(review=str(exc))
    return dict(units=path['units'], landmarks=results, frames=path['frames'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', type=Path)
    parser.add_argument('tracks', type=Path)
    parser.add_argument('images', nargs='+', type=Path)
    args = parser.parse_args()
    output = reconstruct(args.images, Lens(**json.loads(args.profile.read_text())),
                         json.loads(args.tracks.read_text()))
    print(json.dumps(output, indent=2, allow_nan=False))
