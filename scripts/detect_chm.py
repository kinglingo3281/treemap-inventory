#!/usr/bin/env python3
"""Our own tree detections from a real OFO canopy height model (CHM).

Method (geometric, CPU, deterministic — NOT a pretrained RGB model):
  Gaussian-smoothed CHM -> local maxima (scipy.ndimage.maximum_filter)
  -> min-height / min-separation filtering -> bounded region growth per peak
  -> axis-aligned bounding box + peak height.

Outputs (never fabricated; every number is measured from the CHM):
  data/derived/detections/<pid>_<run>.geojson      polygons in EPSG:4326
  data/derived/detections/<pid>_<run>.meta.json    run metadata for /api

Limitations recorded in output metadata: bbox is approximate crown extent,
not a delineated perimeter; detections are canopy tops, not stem positions;
species is not computed; height comes from CHM (DSM-DTM) registration.
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
RASTER_DIR = ROOT / "data" / "derived" / "rasters"
OUT_DIR = ROOT / "data" / "derived" / "detections"


def detect(chm_path: Path, *, min_height: float, smooth_m: float, max_crown_m: float,
           sep_m: float, max_peaks: int) -> tuple[list[dict], dict]:
    with rasterio.open(chm_path) as src:
        chm = src.read(1).astype(np.float64)
        nodata = src.nodata
        res_x, res_y = src.res
        transform = src.transform
        crs = src.crs

    valid = np.isfinite(chm)
    if nodata is not None:
        valid &= np.abs(chm - nodata) > 1e-3
    chm = np.where(valid, chm, 0.0)
    chm[chm < 0] = 0.0

    # smoothing radius in pixels (x/y resolution assumed equal)
    sig = max(smooth_m / res_x, 0.5)
    sm = ndimage.gaussian_filter(chm, sigma=sig)

    # local maxima window ~ min separation between crowns
    sep_px = max(int(round(sep_m / res_x)) | 1, 3)
    mx = ndimage.maximum_filter(sm, size=sep_px, mode="nearest")
    cand = (sm == mx) & (sm >= min_height) & valid
    ys, xs = np.nonzero(cand)
    heights = sm[ys, xs]
    order = np.argsort(-heights)
    ys, xs, heights = ys[order], xs[order], heights[order]

    # deduplicate plateaus: greedy min-distance filter (vectorized by grid cells)
    cell = sep_px
    key = (ys // cell) * 100003 + (xs // cell)
    keep_idx: list[int] = []
    taken: dict[int, list[tuple[int, int]]] = {}
    sep_px_f = sep_px  # minimum separation in pixels
    for i in range(len(ys)):
        gy, gx = ys[i] // cell, xs[i] // cell
        ok = True
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for (py, px) in taken.get((gy + dy) * 100003 + (gx + dx), ()):
                    if (py - ys[i]) ** 2 + (px - xs[i]) ** 2 < sep_px_f * sep_px_f:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            keep_idx.append(i)
            taken.setdefault(key[i], []).append((ys[i], xs[i]))
            if len(keep_idx) >= max_peaks:
                break
    ys, xs, heights = ys[keep_idx], xs[keep_idx], heights[keep_idx]

    # bounded region growth: within max_crown radius, pixel belongs to the
    # nearest peak if its smoothed height is >= 60 % of peak height.
    r_px = int(np.ceil(max_crown_m / res_x))
    yy, xx = np.mgrid[-r_px:r_px + 1, -r_px:r_px + 1]
    disk = yy ** 2 + xx ** 2 <= r_px * r_px

    # assign each candidate pixel to nearest peak within radius
    from scipy.spatial import cKDTree
    tree = cKDTree(np.column_stack([xs, ys]))
    H, W = sm.shape
    region_min_y = np.full(len(ys), H, dtype=np.int64)
    region_min_x = np.full(len(ys), W, dtype=np.int64)
    region_max_y = np.full(len(ys), -1, dtype=np.int64)
    region_max_x = np.full(len(ys), -1, dtype=np.int64)
    count = np.zeros(len(ys), dtype=np.int64)

    # only pixels that could belong to any crown: high enough somewhere
    pad = r_px + 1
    blocks = 8
    edges = np.linspace(0, H, blocks + 1).astype(int)
    for b0, b1 in zip(edges[:-1], edges[1:]):
        b0p, b1p = max(b0 - pad, 0), min(b1 + pad, H)
        block = sm[b0p:b1p]
        py, px = np.nonzero(block >= min_height * 0.5)
        if len(py) == 0:
            continue
        gy = py + b0p
        d, nn = tree.query(np.column_stack([px, gy]))
        sel = (d <= r_px) & (block[py, px] >= 0.6 * heights[nn])
        gy, px, nn = gy[sel], px[sel], nn[sel]
        for j, n in enumerate(nn):
            y, x = gy[j], px[j]
            if y < region_min_y[n]:
                region_min_y[n] = y
            if y > region_max_y[n]:
                region_max_y[n] = y
            if x < region_min_x[n]:
                region_min_x[n] = x
            if x > region_max_x[n]:
                region_max_x[n] = x
            count[n] += 1

    to_wgs = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    feats = []
    n_rejected = 0
    for n in range(len(ys)):
        if count[n] < 4:  # degenerate crown, skip
            continue
        x0p, y0p = region_min_x[n], region_min_y[n]
        x1p, y1p = region_max_x[n] + 1, region_max_y[n] + 1
        # pixel corners -> world via the Affine transform itself. The previous
        # hand-rolled formula reused transform.c (== xoff) as the row scale,
        # producing ~4e8 eastings and Infinity lon/lat after projection.
        wx0, wy0 = transform * (x0p, y0p)
        wx1, wy1 = transform * (x1p, y1p)
        # local box corners in source CRS, then convert (4 corners + close)
        corners = [(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1), (wx0, wy0)]
        lonlat = to_wgs.transform([c[0] for c in corners], [c[1] for c in corners])
        ring = [list(map(float, t)) for t in zip(*lonlat)]
        px_cx, px_cy = xs[n], ys[n]
        cx, cy = transform * (px_cx + 0.5, px_cy + 0.5)
        lon_c, lat_c = to_wgs.transform(cx, cy)
        flat = [v for pt in ring for v in pt] + [lon_c, lat_c]
        if not all(math.isfinite(v) for v in flat):
            n_rejected += 1
            continue
        h = float(np.min([heights[n], chm[max(ys[n]-1,0):ys[n]+2, max(xs[n]-1,0):xs[n]+2][np.isfinite(chm[max(ys[n]-1,0):ys[n]+2, max(xs[n]-1,0):xs[n]+2])].max() if np.isfinite(chm[max(ys[n]-1,0):ys[n]+2, max(xs[n]-1,0):xs[n]+2]).any() else heights[n]]))
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": {
                "height_m": round(h, 2),
                "approx_width_m": round(max((x1p - x0p) * res_x, (y1p - y0p) * res_y), 2),
                "centroid_lon": round(float(lon_c), 7),
                "centroid_lat": round(float(lat_c), 7),
                "species": None,
                "health": None,
            },
        })

    stats = {
        "raster": str(chm_path), "crs": str(crs), "resolution_m": [res_x, res_y],
        "n_peaks": int(len(ys)), "n_rejected_nonfinite": int(n_rejected),
        "n_pixels": int(H * W), "n_valid": int(valid.sum()),
        "chm_min_m": float(chm[valid].min()) if valid.any() else None,
        "chm_max_m": float(chm[valid].max()) if valid.any() else None,
    }
    return feats, stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default="000234")
    ap.add_argument("--chm", default=None)
    ap.add_argument("--min-height", type=float, default=1.5)
    ap.add_argument("--smooth", type=float, default=0.5, help="gauss sigma m")
    ap.add_argument("--max-crown", type=float, default=4.0)
    ap.add_argument("--sep", type=float, default=0.8, help="min crown separation m")
    ap.add_argument("--max-peaks", type=int, default=200000)
    args = ap.parse_args()

    chm = Path(args.chm) if args.chm else RASTER_DIR / f"{args.project}_chm.tif"
    if not chm.exists():
        raise SystemExit(f"CHM not found: {chm}")

    t0 = time.time()
    feats, stats = detect(chm, min_height=args.min_height, smooth_m=args.smooth,
                          max_crown_m=args.max_crown, sep_m=args.sep,
                          max_peaks=args.max_peaks)
    dt = time.time() - t0

    run_id = f"{args.project}_chm-localmax_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    gj = {
        "type": "FeatureCollection",
        "features": feats,
        "metadata": {
            "run_id": run_id,
            "kind": "own_prediction_chm_geometry",
            "model_id": "chm-localmax-v1 (Gaussian + local maxima + bounded region growth)",
            "is_reference_baseline": False,
            "params": {"min_height_m": args.min_height, "smooth_sigma_m": args.smooth,
                       "max_crown_m": args.max_crown, "min_separation_m": args.sep},
            "limitations": [
                "Approximate bounding boxes, not delineated crown perimeters.",
                "Canopy-top detections; NOT stem positions.",
                "Species/health not computed.",
                "Heights from OFO CHM (DSM-DTM) registration; not LiDAR-verified here.",
            ],
        },
    }
    gj_path = OUT_DIR / f"{run_id}.geojson"
    # allow_nan=False: refuse to write Infinity/NaN geometry silently. A
    # previous run wrote 3644/3657 invalid features with an Affine mix-up.
    gj_path.write_text(json.dumps(gj, allow_nan=False))
    meta = {
        "run_id": run_id,
        "status": "succeeded",
        "model_id": gj["metadata"]["model_id"],
        "method": "chm_local_max_region_growth",
        "n_features": len(feats),
        "n_rejected_nonfinite": stats["n_rejected_nonfinite"],
        "runtime_s": round(dt, 1),
        "input": stats,
        "params": gj["metadata"]["params"],
        "engine": {"numpy": np.__version__, "python": platform.python_version(),
                   "device": "cpu", "hostname": platform.node()},
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "geojson": str(gj_path.relative_to(ROOT)),
        "limitations": gj["metadata"]["limitations"],
    }
    (OUT_DIR / f"{run_id}.meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2)[:1500])


if __name__ == "__main__":
    main()
