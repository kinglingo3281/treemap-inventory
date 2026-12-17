#!/usr/bin/env python3
"""Stage downloaded OFO mission rasters into data/derived/rasters with provenance.

Hardlinks (or copies) the raw official assets to the stable names the backend
expects (``<mission>_chm.tif`` / ``<mission>_dtm.tif`` / ``<mission>_ortho.tif``)
and writes ``<mission>.provenance.json`` built from the catalog metadata that is
actually on disk. Raw files are never modified or moved.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import rasterio  # noqa: E402


def sha256(p: Path, limit: int | None = None) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        if limit:
            h.update(f.read(limit))
        else:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def stage(src: Path, dst: Path) -> None:
    if dst.exists():
        if not src.samefile(dst) and sha256(src) != sha256(dst):
            raise ValueError("Different staged raster already exists")
        return
    try:
        dst.hardlink_to(src)
    except OSError:
        shutil.copy2(src, dst)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mission", required=True)
    args = ap.parse_args()
    mid = args.mission

    if len(mid) != 6 or not mid.isdigit():
        raise ValueError("Use a six-digit mission ID")
    cand = ROOT / "data" / "derived" / "mission_candidates.json"
    matches = [c for c in json.loads(cand.read_text()) if c.get("mission_id") == mid
               and c.get("catalog_screen") == "explicit-not-withheld-v1"] if cand.exists() else []
    if not matches:
        raise SystemExit("Run select_mission.py and choose a screened catalog pair first")
    meta = matches[0]
    raw = ROOT / "data" / "raw" / "ofo" / "missions" / mid
    out = ROOT / "data" / "derived" / "rasters"
    out.mkdir(parents=True, exist_ok=True)

    candidates = {
        "chm": raw / f"{mid}_chm-ptcloud.tif",
        "dtm": raw / f"{mid}_dtm-ptcloud.tif",
        "ortho": raw / f"{mid}_ortho-dsm-ptcloud.tif",
    }
    present: dict[str, Path] = {}
    if not any(p.exists() for p in candidates.values()):
        raise SystemExit("No matching source rasters")
    for role, p in candidates.items():
        if p.exists():
            dst = out / f"{mid}_{role}.tif"
            stage(p, dst)
            present[role] = dst
            with rasterio.open(dst) as s:
                print(f"{role}: {dst.name} {s.width}x{s.height} crs={s.crs} "
                      f"res={s.res[0]:.3f}m nodata={s.nodata}")
        else:
            print(f"{role}: NOT on disk ({p.name})")

    prov = {
        "project_id": mid, "mission_id": mid, "label": f"OFO drone mission {mid}",
        "plot_ids": sorted({c["plot_id"] for c in matches}),
        "plot_licenses": {c["plot_id"]: c["plot_license_short"] for c in matches},
        "license": meta["mission_license"], "attribution": meta.get("mission_contributors"),
        "source_urls": [f"https://openforestobservatory.org/data/drone/single-mission/mission-details/{mid}/"],
        "capture_date": meta.get("mission_date"), "crs_original": str(s.crs),
        "notes": ["Review original mission and plot terms separately before reuse.",
                  "Ground observations may differ in date and registration."],
        "files": {role: {"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size,
                         "sha256_full": sha256(path)} for role, path in present.items()},
    }
    prov_p = out / f"{mid}.provenance.json"
    prov_p.write_text(json.dumps(prov, indent=2))
    print(f"wrote {prov_p.relative_to(ROOT)} with roles={sorted(present)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
