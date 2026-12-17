#!/usr/bin/env python3
"""Inspect the *actual* OFO catalog GeoPackage schemas and report real columns.

This is deliberately read-only and prints what exists instead of assuming
column names. Used to choose a mission/plot vertically for the first slice.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pyogrio

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "data" / "raw" / "ofo" / "catalog"


def main() -> int:
    out: dict[str, dict] = {}
    for gp in sorted(CAT.glob("*.gpkg")):
        layers = pyogrio.list_layers(str(gp))
        print(f"\n===== {gp.name} =====")
        for name, geom in layers:
            gdf = gpd.read_file(gp, layer=name)
            print(f"-- layer {name!r} geometry={geom} rows={len(gdf)} crs={gdf.crs}")
            for c in gdf.columns:
                sample = gdf[c].dropna()
                ex = sample.iloc[0] if len(sample) else None
                if isinstance(ex, float):
                    ex = round(ex, 4)
                print(f"   {c:<42} {str(gdf[c].dtype):<10} nonnull={gdf[c].notna().sum():>7} ex={ex!r}")
            out.setdefault(gp.name, {})[str(name)] = {
                "rows": int(len(gdf)),
                "crs": str(gdf.crs),
                "columns": list(gdf.columns),
            }
    (ROOT / "docs" / "OFO_SCHEMA_NOTES.json").write_text(json.dumps(out, indent=2))
    print("\nwrote docs/OFO_SCHEMA_NOTES.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
