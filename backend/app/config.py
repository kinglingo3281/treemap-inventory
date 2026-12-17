"""Filesystem layout and runtime settings for the TreeMap AI backend.

No network calls or heavy imports happen at import time.
"""
from __future__ import annotations

import os
from pathlib import Path

APP_VERSION = "0.1.0"


def _root() -> Path:
    env = os.environ.get("TREEMAP_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    # backend/app/config.py -> project root
    return Path(__file__).resolve().parents[2]


ROOT = _root()
DATA = ROOT / "data"
RAW_OFO = DATA / "raw" / "ofo"
CATALOG_DIR = RAW_OFO / "catalog"
DERIVED = DATA / "derived"
CACHE = DATA / "cache"
PROVENANCE = ROOT / "provenance"

REGISTRY_PATH = DERIVED / "projects.json"

WEB_MERCATOR = "EPSG:3857"
WGS84 = "EPSG:4326"

TILE_SIZE = 256
# A single tile render reads at most this many source pixels across; large
# rasters are served through overviews/VRT rather than being loaded whole.
MAX_TILE_OVERREAD = 4.0


def ensure_dirs() -> None:
    for d in (RAW_OFO, CATALOG_DIR, DERIVED, CACHE, PROVENANCE):
        d.mkdir(parents=True, exist_ok=True)
