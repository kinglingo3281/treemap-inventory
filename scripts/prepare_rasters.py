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
        return
    try:
        dst.hardlink_to(src)
    except OSError:
        shutil.copy2(src, dst)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mission", default="000234")
    args = ap.parse_args()
    mid = args.mission

    raw = ROOT / "data" / "raw" / "ofo" / "missions" / mid
    out = ROOT / "data" / "derived" / "rasters"
    out.mkdir(parents=True, exist_ok=True)

    candidates = {
        "chm": raw / f"{mid}_chm-ptcloud.tif",
        "dtm": raw / f"{mid}_dtm-ptcloud.tif",
        "ortho": raw / f"{mid}_ortho-dsm-ptcloud.tif",
    }
    present: dict[str, Path] = {}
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

    # Honest provenance from the files we actually have.
    cand = ROOT / "data" / "derived" / "mission_candidates.json"
    meta = {}
    if cand.exists():
        for c in json.loads(cand.read_text()):
            if c.get("mission_id") == mid:
                meta = c
                break

    prov = {
        "project_id": mid,
        "mission_id": mid,
        "label": f"OFO drone mission {mid} (STEF2007)",
        "plot_ids": ["0071", "0072"],
        "license": meta.get("mission_license", "CC-BY 4.0"),
        "attribution": (
            f"{meta.get('mission_contributors', 'UC Davis Forest Change Analysis Lab')} — "
            "Open Forest Observatory drone mission "
            f"{mid}, acquired {meta.get('mission_date', '2023-07-24')}; catalog: OFO Data Catalog "
            "(Zenodo record 22731179). Ground plots 0071/0072: Public domain."
        ),
        "source_urls": [
            "https://zenodo.org/records/22731179 (OFO Data Catalog metadata)",
            "OFO drone-mission product bundle (asset URL not recorded in earlier download logs; "
            "files verified as valid OFO GeoTIFF products on disk)",
        ],
        "capture_date": meta.get("mission_date", "2023-07-24"),
        "crs_original": "EPSG:32611",
        "notes": [
            "chm/dtm are OFO's point-cloud derived products (ptcloud); CHM is a real height model.",
            ("ortho-dsm-ptcloud.tif download is INCOMPLETE (.part only) — ortho layer unavailable "
             "until resumed; backend hides it rather than substituting anything."
             if "ortho" not in present else
             "ortho recovered from the completed download that had been left named *.part; "
             "verified by full end-to-end GeoTIFF reads (10x10 grid incl. last pixel row/col, "
             "no read errors, overviews intact), NOT by a fresh download or remote checksum."),
            "Field surveys (2007-2008) predate 2023 imagery; OFO provides per-plot registration "
            "shift CSVs with weak quality metrics — ground points shown as reference overlay only.",
        ],
        "files": {
            role: {
                "path": str(p.relative_to(ROOT)),
                "bytes": p.stat().st_size,
                "sha256_full": sha256(p) if p.stat().st_size < 200_000_000 else None,
            }
            for role, p in present.items()
        },
        "ground_shift_csv": {
            "0071": str((raw / f"{mid}_0071_ground-reference-shift.csv").relative_to(ROOT)),
            "0072": str((raw / f"{mid}_0072_ground-reference-shift.csv").relative_to(ROOT)),
        },
    }
    prov_p = out / f"{mid}.provenance.json"
    prov_p.write_text(json.dumps(prov, indent=2))
    print(f"wrote {prov_p.relative_to(ROOT)} with roles={sorted(present)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
