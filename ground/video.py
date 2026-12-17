"""Decode trusted short clips to local evidence. Never infer camera type from aspect ratio."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from .x5 import inspect, export_raw
from .desk import render

LIMIT = 90


def timeline(path, lens):
    cmd = ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams",
           f"v:{lens}", "-read_intervals", f"%+{LIMIT+1}", "-show_frames",
           "-show_entries", "frame=best_effort_timestamp_time:stream=nb_frames", "-of", "json", str(path)]
    result = subprocess.run(cmd, capture_output=True, check=True, timeout=300)
    if result.stderr:
        raise ValueError("frame decode errors")
    probe = json.loads(result.stdout)
    pts = np.array([float(f.get("best_effort_timestamp_time", "nan"))
                    for f in probe.get("frames", [])])
    if len(pts) < 2 or not np.isfinite(pts).all() or np.any(np.diff(pts) <= 0):
        raise ValueError("missing stream or invalid frame times")
    if pts[-1]-pts[0] > LIMIT:
        raise ValueError("use a short original preflight clip")
    return pts, probe["streams"][0].get("nb_frames")


def stripes(img, wrap=False):
    """Look for dark vertical bands with brighter flanks. Poles can also fire."""
    gray = np.asarray(img.convert("L"), dtype=float)
    h, w = gray.shape
    band = gray[int(h*.52):int(h*.84)]
    mode = "wrap" if wrap else "nearest"
    score = np.zeros(w)
    for d in (5, 10, 18, 32):
        center = uniform_filter1d(band, max(2, d//2), axis=1, mode=mode)
        contrast = np.minimum(np.roll(center, d, 1), np.roll(center, -d, 1)) - center
        votes = (contrast > 13).mean(axis=0)
        if not wrap:
            votes[:d] = votes[-d:] = 0
        score = np.maximum(score, votes)
    peaks = np.flatnonzero((score >= .39) & (score == maximum_filter1d(score, 25, mode=mode)))
    groups = np.split(peaks, np.flatnonzero(np.diff(peaks) > 8)+1)
    return [int(round(g.mean())) for g in groups if len(g)]


def tracks(frames, width, wrap=False):
    """Conservative nearest-neighbour preview links. Break on misses or ambiguity."""
    result, active = [], {}
    for frame in frames:
        cols = frame["columns"]
        edges = []
        for a in active:
            for b in cols:
                d = abs(a-b)
                if (min(d, width-d) if wrap else d) <= 16:
                    edges.append((a,b))
        updated = {}
        for b in cols:
            options = [a for a,c in edges if c == b]
            if len(options) == 1 and sum(a == options[0] for a,c in edges) == 1:
                track = active[options[0]]
            else:
                track = []
                result.append(track)
            track.append([frame["frame"], b])
            updated[b] = track
        active = updated
    return [t for t in result if len(t) >= 3]


def sample(path, lens, pts, folder, kind, step):
    width, height = (1024, 512) if kind == "erp" else (768, 432)
    size = f"scale={width}:{height}"
    if kind == "x5":
        width = height = 512
        size = "scale=512:512"
    if kind == "packed":
        width, height = 1024, 512
        size = "scale=1024:512"
    pattern = folder / f"v{lens}-%04d.png"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
           "-noautorotate", "-i", str(path), "-map", f"0:v:{lens}", "-an",
           "-vf", f"select=not(mod(n\\,{step})),{size}", "-vsync", "0", "-threads", "1",
           "-frames:v", str(len(pts[::step])+1), str(pattern)]
    subprocess.run(cmd, check=True, timeout=300)
    files = sorted(folder.glob(f"v{lens}-*.png"))
    if len(files) != len(pts[::step]):
        raise ValueError("frame count mismatch")
    frames = []
    for i, file in enumerate(files):
        with Image.open(file) as src:
            img = src.convert("RGB")
        flags = []
        if np.asarray(img.convert("L")).std() < 7:
            flags.append("low contrast")
        columns = stripes(img, kind == "erp") if kind in ("erp", "flat") else []
        frames.append(dict(frame=i*step, pts_s=float(pts[i*step]), image=file.name,
                           columns=columns, flags=flags))
    return dict(lens=lens, decoded=len(pts), preview_px=[width, height], samples=frames,
                tracks=tracks(frames, width, kind == "erp"))


def contact(folder, streams):
    rows = []
    for stream in streams:
        frames = stream["samples"]
        for j in np.linspace(0, len(frames)-1, min(len(frames), 8), dtype=int):
            f = frames[j]
            with Image.open(folder / f["image"]) as src:
                img = src.convert("RGB")
            draw = ImageDraw.Draw(img)
            for col in f["columns"]:
                draw.line((col, img.height*.52, col, img.height*.84), "#ff5540", 3)
            img.thumbnail((480, 250))
            rows.append((img, "V%d   %.3f s   %s" %
                         (stream["lens"], f["pts_s"], ", ".join(f["flags"]))))
    sheet = Image.new("RGB", (960, 274*((len(rows)+1)//2)), "#182532")
    for i, (img, label) in enumerate(rows):
        x, y = i%2*480, i//2*274
        sheet.paste(img, (x, y))
        ImageDraw.Draw(sheet).text((x+8, y+252), label, fill="white")
    sheet.save(folder / "review.jpg", quality=92)


def run(path, folder, kind, step=10):
    if step < 1 or kind not in ("flat", "erp", "packed", "x5"):
        raise ValueError("invalid mode or stride")
    path = path.resolve(strict=True)
    camera = inspect(path) if kind == "x5" else None
    flags = list(camera["review"]) if camera else []
    timelines = [timeline(path, i) for i in range(2 if camera else 1)]
    times = [pts for pts, _ in timelines]
    if any(n is not None and int(n) != len(pts) for pts, n in timelines):
        flags.append("container count differs from decoded frames")
    if camera and (len(times[0]) != len(times[1]) or
                   not np.allclose(*times, rtol=0, atol=.001)):
        flags.append("lens timestamp mismatch")
    folder.mkdir(parents=True, exist_ok=False)
    if camera:
        export_raw(path, folder)
        if len(times[0]) != camera["exposure"]["total_rows"]:
            flags.append("decoded count differs from exposure record")
        else:
            exposure = np.loadtxt(folder/"exposure.csv", delimiter=",", skiprows=1)[:,0]
            drift = (exposure-exposure[0])/1e6 - (times[0]-times[0][0])
            camera["relative_timing_max_error_s"] = float(max(abs(drift)))
            if max(abs(drift)) > .5*np.median(np.diff(times[0])):
                flags.append("exposure cadence differs from frame times")
    streams = []
    for i, pts in enumerate(times):
        dt = np.diff(pts)
        gaps = np.flatnonzero(dt > 1.6*np.median(dt))
        s = sample(path, i, pts, folder, kind, step)
        s["gaps_s"] = [[float(pts[j]), float(pts[j+1])] for j in gaps]
        if len(gaps):
            s["tracks"] = []
            flags.append("video timing gap")
        if any(f["flags"] for f in s["samples"]):
            flags.append("inspect low contrast frames")
        streams.append(s)
        np.savetxt(folder / f"v{i}-pts.csv", pts, fmt="%.6f", header="pts_s", comments="")
    contact(folder, streams)
    report = dict(kind=kind, camera=camera, streams=streams, review=sorted(set(flags)),
                  status="evidence_only", stride=step)
    (folder / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    render(folder)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["x5", "packed", "flat", "erp"])
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--step", type=int, default=10)
    args = parser.parse_args()
    result = run(args.video, args.output, args.kind, args.step)
    print(result["status"], [s["decoded"] for s in result["streams"]], result["review"])
    raise SystemExit(2 if result["review"] else 0)
