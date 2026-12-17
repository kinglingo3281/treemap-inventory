#!/usr/bin/env python3
"""Choose the first vertical slice: one small nadir OFO drone mission that has
overlapping ground-reference plots with real field tree records.

Filters are applied to the *official catalog metadata* that was downloaded and
MD5-verified by ``fetch_ofo_catalog.py``; nothing here invents IDs.

Ranking favours (in order):
  1. true nadir imagery (derived camera pitch near 0, not smart-oblique),
  2. permissive license (CC-BY / public domain),
  3. ``withhold_from_training`` false for mission *and* plot,
  4. small footprint (cheap first download / CPU-friendly),
  5. plot with many field-measured stems (real validation material).

Writes ``data/derived/mission_candidates.json``.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "data" / "raw" / "ofo" / "catalog"
OUT = ROOT / "data" / "derived"

if __package__:
    from .rights import eligible
else:
    from rights import eligible
EQUAL_AREA = (
    "+proj=sinu +lon_0=0 +x_0=0 +y_0=0 +a=6378137 +b=6352802.0 "
    "+units=m +no_defs"
)


def to_num(s):
    return pd.to_numeric(s, errors="coerce")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mission_candidates.json").write_text("[]")
    miss = gpd.read_file(CAT / "ofo_drone-missions_metadata.gpkg")
    plots = gpd.read_file(CAT / "ofo_ground-reference_plots.gpkg")
    trees = gpd.read_file(CAT / "ofo_ground-reference_trees.gpkg")

    print(f"missions={len(miss)} plots={len(plots)} ground_trees={len(trees)}")

    # numeric casts of the stringly-typed mission columns
    miss["pitch"] = to_num(miss["camera_pitch_derived"]).abs()
    miss["area_ha"] = to_num(miss["area_derived"])
    miss["n_img"] = to_num(miss["image_count_derived"])
    for frame, key in ((miss, "license"), (plots, "license_short")):
        flags = frame["withhold_from_training"]
        frame["is_permissive"] = [eligible(label, flag) for label, flag in zip(frame[key], flags)]
        frame["withheld"] = ~flags.astype(str).str.lower().isin(["false", "f", "0"])

    stem_counts = (
        trees.groupby("plot_id")
        .agg(
            n_trees=("plot_id", "size"),
            n_measured_height=("height", "count"),
            mean_dbh_cm=("dbh", "mean"),
            mean_height_m=("height", "mean"),
        )
        .reset_index()
    )
    plots = plots.merge(stem_counts, on="plot_id", how="left")

    cand = miss[
        (miss["modality"] == "rgb")
        & (miss["smart_oblique_derived"].astype(str).str.upper() == "FALSE")
        & (miss["pitch"].notna())
        & (miss["pitch"] <= 12.0)
        & (~miss["withheld"])
        & (miss["area_ha"].notna())
        & (miss["area_ha"] <= 40.0)
        & (miss["area_ha"] >= 2.0)
        & (miss["n_img"] <= 1200)
        & (miss["is_permissive"])
    ].copy()
    print(f"nadir/small/licensed mission candidates: {len(cand)}")
    if cand.empty:
        print("No eligible pairs. Review source permissions before proceeding.")
        return 2

    inter = gpd.overlay(cand[["mission_id", "license", "area_ha", "pitch", "geometry"]].to_crs(4326),
                        plots[["plot_id", "project_name", "license_short", "survey_date", "min_dbh",
                               "plot_area_ha", "n_trees", "n_measured_height", "mean_dbh_cm",
                               "mean_height_m", "withheld", "is_permissive", "geometry"]].to_crs(4326),
                        how="intersection")
    # Overlap area must be measured in an equal-area CRS, never in degrees.
    # Sinusoidal (authalic, global) built from parameters because this pyproj
    # build has no ESRI:/World-Mollweide authority codes.
    inter["overlap_ha"] = inter.to_crs(EQUAL_AREA).geometry.area / 1e4
    print(f"mission x plot intersections: {len(inter)}")

    good = inter[(inter["overlap_ha"] > 0.05) & (~inter["withheld"]) & inter["is_permissive"] & (inter["n_trees"] > 20)]
    print(f"usable (overlap>0.05ha, plot not withheld, >20 stems): {len(good)}")

    good = good.merge(
        miss[["mission_id", "contributor_names", "earliest_date_derived", "project_name", "sensor_name",
              "aircraft_model_name", "altitude_agl_nominal", "resolution_x_derived", "resolution_y_derived"]],
        on="mission_id", how="left", suffixes=("", "_m"))

    recs: list[dict] = []
    for _, r in good.iterrows():
        recs.append(
            {
                "mission_id": r["mission_id"],
                "plot_id": r["plot_id"],
                "mission_license": r["license"],
                "catalog_screen": "explicit-not-withheld-v1",
                "plot_license_short": r["license_short"],
                "mission_area_ha": None if pd.isna(r["area_ha"]) else float(r["area_ha"]),
                "overlap_ha": round(float(r["overlap_ha"]), 4),
                "camera_pitch_deg": None if pd.isna(r["pitch"]) else float(r["pitch"]),
                "plot_survey_date": None if pd.isna(r["survey_date"]) else float(r["survey_date"]),
                "plot_min_dbh_cm": None if pd.isna(r["min_dbh"]) else float(r["min_dbh"]),
                "plot_area_ha": None if pd.isna(r["plot_area_ha"]) else float(r["plot_area_ha"]),
                "n_ground_trees": None if pd.isna(r["n_trees"]) else int(r["n_trees"]),
                "n_ground_trees_with_height": None if pd.isna(r["n_measured_height"]) else int(r["n_measured_height"]),
                "mean_dbh_cm": None if pd.isna(r["mean_dbh_cm"]) else round(float(r["mean_dbh_cm"]), 1),
                "mean_height_m": None if pd.isna(r["mean_height_m"]) else round(float(r["mean_height_m"]), 1),
                "mission_contributors": r["contributor_names"],
                "mission_date": r["earliest_date_derived"],
                "mission_project": r["project_name"],
                "sensor": r["sensor_name"],
                "aircraft": r["aircraft_model_name"],
                "altitude_agl_m": r["altitude_agl_nominal"],
                "centroid_lon": float(r["geometry"].centroid.x),
                "centroid_lat": float(r["geometry"].centroid.y),
            }
        )

    df = pd.DataFrame(recs)
    if df.empty:
        print("NO INTERSECTIONS — see diagnostics above")
        return 2
    # score: permissive plot license, lots of measured stems, small mission
    df["score"] = (
        df["n_ground_trees"].fillna(0) * (df["plot_license_short"].fillna("").str.contains("Public domain").astype(int) + 1)
        - df["mission_area_ha"].fillna(999)
    )
    df = df.sort_values("score", ascending=False)
    top = df.head(40)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mission_candidates.json").write_text(json.dumps(top.to_dict("records"), indent=2, default=str))
    print(f"wrote {OUT/'mission_candidates.json'} with {len(top)} ranked pairs")
    cols = ["mission_id", "plot_id", "mission_license", "plot_license_short", "mission_area_ha",
            "overlap_ha", "n_ground_trees", "mean_dbh_cm", "mean_height_m", "mission_date", "camera_pitch_deg"]
    print(top[cols].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
