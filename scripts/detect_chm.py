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
if __package__:
    from .canopy import crowns
else:
    from canopy import crowns

ROOT = Path(__file__).resolve().parents[1]
RASTER_DIR = ROOT / "data" / "derived" / "rasters"
OUT_DIR = ROOT / "data" / "derived" / "detections"


def detect(chm_path: Path, *, min_height: float, smooth_m: float, max_crown_m: float,
           sep_m: float, max_peaks: int) -> tuple[list[dict], dict]:
    with rasterio.open(chm_path) as src:
        chm = src.read(1, masked=True).astype(np.float64).filled(np.nan)
        nodata = src.nodata
        res_x, res_y = src.res
        transform = src.transform
        crs = src.crs

    valid = np.isfinite(chm)
    if nodata is not None and math.isfinite(nodata):
        valid &= np.abs(chm - nodata) > 1e-3
    if (not crs or not crs.is_projected or
            not math.isclose(crs.linear_units_factor[1], 1.) or
            transform.b != 0 or transform.d != 0 or transform.a <= 0 or transform.e >= 0):
        raise ValueError("Use a north-up projected grid in metres with heights in metres")
    chm[~valid] = np.nan
    H, W = chm.shape
    to_wgs = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    feats = []
    n_rejected = n_peaks = 0
    for peak_x, peak_y, h, bounds, count in crowns(
            chm, (res_x, res_y), min_height=min_height, smooth_m=smooth_m,
            max_crown_m=max_crown_m, sep_m=sep_m, max_peaks=max_peaks):
        n_peaks += 1
        if count < 4:
            continue
        x0p, y0p, x1p, y1p = bounds
        wx0, wy0 = transform * (x0p, y0p)
        wx1, wy1 = transform * (x1p, y1p)
        # local box corners in source CRS, then convert (4 corners + close)
        corners = [(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1), (wx0, wy0)]
        lonlat = to_wgs.transform([c[0] for c in corners], [c[1] for c in corners])
        ring = [list(map(float, t)) for t in zip(*lonlat)]
        px_cx, px_cy = peak_x, peak_y
        cx, cy = transform * (px_cx + 0.5, px_cy + 0.5)
        lon_c, lat_c = to_wgs.transform(cx, cy)
        flat = [v for pt in ring for v in pt] + [lon_c, lat_c]
        if not all(math.isfinite(v) for v in flat):
            n_rejected += 1
            continue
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
        "raster": chm_path.name, "crs": str(crs), "resolution_m": [res_x, res_y],
        "n_peaks": int(n_peaks), "n_rejected_nonfinite": int(n_rejected),
        "n_pixels": int(H * W), "n_valid": int(valid.sum()),
        "chm_min_m": float(chm[valid].min()) if valid.any() else None,
        "chm_max_m": float(chm[valid].max()) if valid.any() else None,
    }
    return feats, stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--chm", default=None)
    ap.add_argument("--min-height", type=float, default=1.5)
    ap.add_argument("--smooth", type=float, default=0.5, help="gauss sigma m")
    ap.add_argument("--max-crown", type=float, default=4.0)
    ap.add_argument("--sep", type=float, default=0.8, help="min crown separation m")
    ap.add_argument("--max-peaks", type=int, default=200000)
    args = ap.parse_args()

    if not args.project.isalnum():
        raise SystemExit("Use an alphanumeric project identifier")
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
            "model_id": "chm-localmax-v2 (metric peak suppression and nearest-peak bounds)",
            "is_reference_baseline": False,
            "params": {"min_height_m": args.min_height, "smooth_sigma_m": args.smooth,
                       "max_crown_m": args.max_crown, "min_separation_m": args.sep},
            "limitations": [
                "Approximate bounding boxes, not delineated crown perimeters.",
                "Canopy-top detections; NOT stem positions.",
                "Species/health not computed.",
                "Smoothed canopy heights depend on the source grid and registration.",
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
                   "device": "cpu"},
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "geojson": str(gj_path.relative_to(ROOT)),
        "limitations": gj["metadata"]["limitations"],
    }
    (OUT_DIR / f"{run_id}.meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2)[:1500])


if __name__ == "__main__":
    main()
