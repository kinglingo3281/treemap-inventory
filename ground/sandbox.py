"""Synthetic-only test of a level walk along +X. No real camera pose estimator here."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from .video import run

FPS = 10
COUNT = 61


def simulate(folder):
    folder.mkdir(parents=True)
    t = np.arange(COUNT)/FPS
    omega = 2*np.pi*1.35
    x = .85*t + .03*np.sin(omega*t)
    imu_t = np.arange(6001)/1000
    accel = -.03*omega**2*np.sin(omega*imu_t) + .07
    accel += np.random.default_rng(47).normal(0, .03, len(imu_t))
    # The pose stream represents a future visual reconstruction in arbitrary units.
    np.savetxt(folder/"poses.csv", np.c_[t, x/1.73], delimiter=",", header="t_s,x_units")
    np.savetxt(folder/"imu.csv", np.c_[imu_t, accel], delimiter=",", header="t_s,ax_m_s2")
    visible = np.array([[1., 5.], [5., 6.], [2., -5.]])
    hidden = np.array([[3., -9.]])
    (folder/"truth.json").write_text(json.dumps(dict(visible=visible.tolist(),
                                                    hidden=hidden.tolist())))
    cmd = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray",
           "-s", "1024x512", "-r", str(FPS), "-i", "-", "-c:v", "ffv1", str(folder/"walk.mkv")]
    # A broad opaque screen hides the far stem. Draw the near stems in front.
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        u = np.arange(1024)
        for j, pos in enumerate(x):
            image = np.full((512, 1024), 182, dtype=np.uint8)
            for k, (a,b) in enumerate(np.vstack([hidden,visible])):
                bearing = np.arctan2(b, a-pos)
                center = (bearing/(2*np.pi)+.5)*1024
                radius = np.arcsin(.17/np.hypot(a-pos,b))*1024/(2*np.pi)
                image[95:452, abs(u-center) <= radius] = 35
                if k == 0:
                    image[:, 130:390] = 161
            if 26 <= j < 30:
                image[:] = 120
            proc.stdin.write(image.tobytes())
    if proc.returncode:
        raise ValueError("encoding failed")


def scale(poses, imu):
    """Fit s * second_difference(x) to a triangular integral with constant bias."""
    if (poses.shape != (COUNT,2) or imu.shape != (6001,2) or
            not np.isfinite(poses).all() or not np.isfinite(imu).all() or
            not np.allclose(poses[:,0], np.arange(COUNT)/FPS, atol=1e-7, rtol=0) or
            not np.allclose(imu[:,0], np.arange(6001)/1000, atol=1e-7, rtol=0)):
        raise ValueError("simulator timebase mismatch")
    d = np.diff(poses[:,1], n=2)
    if d.std() < .0001:
        raise ValueError("insufficient acceleration variation")
    weight = (100-abs(np.arange(-100,101)))*1e-6
    a = np.convolve(imu[:,1], weight, mode="same")[100:-100:100]
    s, bias = np.linalg.lstsq(np.c_[d, np.ones_like(d)], a, rcond=None)[0]
    if s <= 0 or np.std(s*d+bias-a) > .05*a.std():
        raise ValueError("scale fit rejected")
    return float(s)


def locate(x, theta):
    """Intersect rays in the horizontal plane. Reject poorly constrained geometry."""
    if len(x) < 6 or np.ptp(x) < 1:
        return None
    normals = np.c_[-np.sin(theta), np.cos(theta)]
    if np.linalg.cond(normals) > 15:
        return None
    target = normals[:,0]*x
    point = np.linalg.lstsq(normals, target, rcond=None)[0]
    along = (point[0]-x)*np.cos(theta)+point[1]*np.sin(theta)
    if min(along) <= 0 or max(abs(normals@point-target)) > .08:
        return None
    return point


def reconstruct(folder, stream):
    poses, imu = [np.loadtxt(folder/name, delimiter=",") for name in ("poses.csv","imu.csv")]
    if stream["gaps_s"] or not np.array_equal(
            [f["pts_s"] for f in stream["samples"]], poses[:,0]):
        raise ValueError("video and poses differ")
    s = scale(poses, imu)
    points = []
    for track in stream["tracks"]:
        idx, cols = np.array(track).T
        point = locate(poses[idx,1]*s, (cols/stream["preview_px"][0]-.5)*2*np.pi)
        if point is not None:
            points.append(point)
    # Only consolidate isolated repeat pairs. Ambiguous groups stay separate.
    merged = []
    for i, p in enumerate(points):
        neighbors = [j for j,q in enumerate(points) if np.linalg.norm(p-q) < .18]
        if len(neighbors) == 2:
            other = points[sum(neighbors)-i]
            if sum(np.linalg.norm(other-q) < .18 for q in points) == 2:
                if i == neighbors[0]:
                    merged.append(((p+other)/2).tolist())
                continue
        merged.append(p.tolist())
    return dict(source="simulated", scale=s, local_xy_m=merged,
                inspect_frames=[f["frame"] for f in stream["samples"] if f["flags"]])


def demo(folder):
    simulate(folder)
    report = run(folder/"walk.mkv", folder/"review", "erp", 1)
    solution = reconstruct(folder, report["streams"][0])
    (folder/"solution.json").write_text(json.dumps(solution, indent=2))
    truth = json.loads((folder/"truth.json").read_text())
    points = np.asarray(solution["local_xy_m"]).reshape(-1,2)
    distances = np.linalg.norm(points[:,None,:]-np.array(truth["visible"]), axis=2)
    rows, cols = linear_sum_assignment(distances)
    errors = distances[rows, cols]
    score = dict(matched_visible=int(sum(errors <= .15)), visible=len(truth["visible"]),
                 hidden=len(truth["hidden"]), predictions=len(points),
                 assigned_errors_m=errors.tolist())
    (folder/"score.json").write_text(json.dumps(score, indent=2))
    return solution, score


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_folder", type=Path)
    print(json.dumps(demo(parser.parse_args().new_folder), indent=2))
