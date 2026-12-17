#!/usr/bin/env python3
"""Download + verify the official OFO catalog metadata GeoPackages from Zenodo.

Bounded operation rules (AGENTS.md #9):
* every HTTP request has a timeout;
* at most 3 attempts per file with exponential backoff;
* partial files are kept as ``*.partial`` and only atomically renamed once the
  MD5 recorded by Zenodo matches.

Usage: .venv/bin/python scripts/fetch_ofo_catalog.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "ofo" / "catalog"
RECORD = "https://zenodo.org/api/records/22731179"
WANTED = (
    "ofo_drone-missions_metadata.gpkg",
    "ofo_ground-reference_plots.gpkg",
    "ofo_ground-reference_trees.gpkg",
)
TIMEOUT = 60
RETRIES = 3


def log(msg: str) -> None:
    print(msg, flush=True)


def md5_of(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_record() -> dict:
    last: Exception | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            r = requests.get(RECORD, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except Exception as exc:  # pragma: no cover - network
            last = exc
            log(f"record attempt {attempt} failed: {exc}")
            time.sleep(2 * attempt)
    raise SystemExit(f"could not read Zenodo record: {last}")


def fetch(url: str, dest: Path, expect_md5: str | None, expect_size: int | None) -> bool:
    if dest.exists():
        got = md5_of(dest)
        if not expect_md5 or got == expect_md5:
            log(f"already present and verified: {dest.name} ({dest.stat().st_size} bytes, md5 {got})")
            return True
        log(f"existing {dest.name} md5 {got} != {expect_md5}; re-downloading")
    tmp = dest.with_suffix(dest.suffix + ".partial")
    for attempt in range(1, RETRIES + 1):
        try:
            with requests.get(url, timeout=TIMEOUT, stream=True) as r:
                r.raise_for_status()
                with tmp.open("wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
            size = tmp.stat().st_size
            if expect_size and size != expect_size:
                log(f"size mismatch {size} != {expect_size} (attempt {attempt})")
                continue
            got = md5_of(tmp)
            if expect_md5 and got != expect_md5:
                log(f"md5 mismatch {got} != {expect_md5} (attempt {attempt})")
                continue
            tmp.replace(dest)
            log(f"downloaded+verified {dest.name} size={size} md5={got}")
            return True
        except Exception as exc:
            log(f"{dest.name} attempt {attempt} failed: {exc}")
            time.sleep(2 * attempt)
    return False


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rec = get_record()
    meta = rec.get("metadata", {})
    (OUT / "record_metadata.json").write_text(
        json.dumps(
            {
                "record_id": rec.get("id"),
                "record_url": rec.get("links", {}).get("self"),
                "title": meta.get("title"),
                "modified": rec.get("modified"),
                "published": rec.get("published"),
                "license": meta.get("license"),
                "rights": meta.get("rights"),
                "creators": meta.get("creators"),
                "descriptions": meta.get("descriptions"),
                "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
            indent=2,
        )
    )
    files = {f["key"]: f for f in rec.get("files", [])}
    ok = True
    for name in WANTED:
        f = files.get(name)
        if not f:
            log(f"MISSING from record: {name}")
            ok = False
            continue
        url = f["links"]["self"]
        ok = fetch(url, OUT / name, (f.get("checksum") or "").replace("md5:", ""), f.get("size")) and ok
    man = {
        "catalog_version": "OFO Data Catalog v2 (Zenodo record 22731179)",
        "modified": rec.get("modified"),
        "files": [
            {
                "name": n,
                "bytes": (OUT / n).stat().st_size if (OUT / n).exists() else None,
                "md5": md5_of(OUT / n) if (OUT / n).exists() else None,
                "source_url": files.get(n, {}).get("links", {}).get("self"),
            }
            for n in WANTED
        ],
    }
    (OUT / "manifest.json").write_text(json.dumps(man, indent=2))
    log(json.dumps(man, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
