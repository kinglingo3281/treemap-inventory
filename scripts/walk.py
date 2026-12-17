"""Convert measured station/offset observations on one straight baseline into a review queue."""
import argparse
import json
import math
import re
from pathlib import Path


def number(x):
    if type(x) not in (float, int) or not math.isfinite(x):
        raise ValueError("Expected a finite measurement")
    return float(x)


def pair(p):
    a, b = p
    return number(a), number(b)


def process(block):
    length = number(block["length_m"])
    radius = number(block["review_radius_m"])
    if min(length, radius) <= 0:
        raise ValueError("Positive baseline length and review radius required")
    report = {"block": block["block"], "status": "local_only", "observations": [],
              "method": "station_and_perpendicular_offset", "accuracy_m": None}
    rows = report["observations"]
    seen = set()
    for obs in block["observations"]:
        oid = obs["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", oid) or oid in seen:
            raise ValueError("Use distinct short observation IDs")
        seen.add(oid)
        x = number(obs["station_m"])
        if not 0 <= x <= length:
            raise ValueError("Station outside baseline")
        visible = obs["kind"] == "stem"
        if not visible and obs["kind"] != "blocked":
            raise ValueError("Use stem or blocked")
        if not visible and obs.get("left_m") is not None:
            raise ValueError("A blocked sightline cannot have an inferred stem location")
        row = dict(id=oid, station_m=x, left_m=number(obs["left_m"]) if visible else None,
                   kind=obs["kind"], review=["verify_stem" if visible else "revisit"],
                   nearby=[])
        for old in rows:
            if visible and old["kind"] == "stem" and math.hypot(
                    x-old["station_m"], row["left_m"]-old["left_m"]) <= radius:
                for a, b in ((row, old), (old, row)):
                    a["nearby"].append(b["id"])
                    if "check_duplicate" not in a["review"]:
                        a["review"].append("check_duplicate")
        rows.append(row)

    control = block.get("control")
    if not control:
        return report
    from pyproj import CRS, Transformer
    crs = CRS.from_epsg(control["epsg"])
    if not crs.is_projected or len(crs.axis_info) != 2 or any(
            axis.unit_conversion_factor != 1 for axis in crs.axis_info):
        raise ValueError("Projected metre CRS required")
    tol = number(control["tolerance_m"])
    ax, ay = pair(control["start_en"])
    bx, by = pair(control["end_en"])
    span = math.hypot(bx-ax, by-ay)
    if span <= 0 or tol <= 0:
        raise ValueError("Separate controls and a positive review tolerance required")
    ux, uy = (bx-ax)/span, (by-ay)/span

    def project(x, y):
        return ax + ux*x - uy*y, ay + uy*x + ux*y

    # Do not scale a bad tape measurement to make the endpoint fit.
    errors = []
    for check in control.get("checks", []):
        x, y = pair(check["local"])
        ref = pair(check["en"])
        if not 0 < x < length or ref in ((ax, ay), (bx, by)):
            raise ValueError("Use separate interior checkpoints")
        errors.append(math.dist(project(x, y), ref))
    report.update(epsg=crs.to_epsg(), span_error_m=abs(span-length),
                  check_errors_m=errors, tolerance_m=tol)
    if not errors or max(errors + [abs(span-length)]) > tol:
        report["status"] = "control_review"
        return report
    transform = Transformer.from_crs(crs, 4326, always_xy=True)
    features = []
    for row in rows:
        if row["kind"] != "stem":
            continue
        en = project(row["station_m"], row["left_m"])
        lon, lat = transform.transform(*en, errcheck=True)
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError("Invalid geographic coordinates")
        features.append(dict(type="Feature", geometry=dict(type="Point", coordinates=[lon, lat]),
                             properties=dict(observation_id=row["id"], block=block["block"],
                                             status="needs_review", flags=",".join(row["review"]),
                                             method=report["method"], accuracy_m=None)))
    report.update(status="candidate_review", candidates=dict(type="FeatureCollection", features=features))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print(json.dumps(process(json.loads(args.input.read_text())), indent=2, allow_nan=False))
