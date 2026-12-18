"""Assemble an offline review queue beside the local previews."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def build(folder):
    raw = (folder / "report.json").read_bytes()
    report = json.loads(raw)
    digest = hashlib.sha256(raw)
    items = []
    if report.get("status") != "evidence_only":
        raise ValueError("unsupported review report")
    for stream in report["streams"]:
        lens = stream["lens"]
        width = stream["preview_px"][0]
        frames = {}
        for sample in stream["samples"]:
            name = sample["image"]
            if not re.fullmatch(r"v[0-9]+-[0-9]+\.png", name):
                raise ValueError("invalid preview name")
            file = folder / name
            if file.is_symlink() or sample["frame"] in frames:
                raise ValueError("invalid or duplicate preview")
            digest.update(hashlib.sha256(file.read_bytes()).digest())
            frames[sample["frame"]] = sample

        def add(kind, pairs, reason, columns="columns"):
            views = []
            for frame, col in pairs:
                sample = frames[frame]
                if col is not None and (col not in sample[columns] or not 0 <= col < width):
                    raise ValueError("invalid sighting")
                views.append(dict(file=sample["image"], frame=frame, t=sample["pts_s"],
                                  x=None if col is None else 100*col/width))
            if views:
                items.append(dict(id=f"L{lens}-{len(items)+1:03}", kind=kind,
                                  reason=reason, views=views))

        for track in stream["tracks"]:
            add("Sighting", track, "Check identity across views. Watch for poles and repeated stems.")
        for track in stream.get("prior_reviews", []):
            add("First pass", track, "Earlier screen. Check for overlap with other views.",
                "baseline_columns")
        for track in stream.get("stem_reviews", []):
            add("Uncertain", track, "Check the marked stem against the surrounding scene.")
        for pair in stream.get("possible_repeats", []):
            add("Possible repeat", pair["views"],
                "Check whether these two track fragments show the same tree. No automatic merge.",
                "baseline_columns")
        for record in stream.get("semantic_tracks", []):
            if record["decision"] == "review":
                add("Uncertain", record["track"],
                    "Weak trunk evidence. Inspect the marked position before requesting a return.",
                    "baseline_columns")
        group = []
        for i, f in frames.items():
            if any(flag != "uncertain trunk" for flag in f["flags"]):
                group.append((i, None))
            elif group:
                add("Visibility", group, "Flagged preview interval")
                group = []
        add("Visibility", group, "Flagged preview interval")
        for start, end in stream["gaps_s"]:
            edges = [i for i, f in frames.items() if f["pts_s"] <= start][-1:]
            edges += [i for i, f in frames.items() if f["pts_s"] >= end][:1]
            add("Timing gap", [(i, None) for i in edges], f"Missing coverage from {start} to {end} s")
        add("Pass", [(i, None) for i in frames], "Inspect all samples for missed objects and blocked views.")
    if not items:
        raise ValueError("no previews")
    return dict(source=digest.hexdigest(), warnings=report["review"], items=items)


def render(folder):
    payload = json.dumps(build(folder), allow_nan=False).replace("<", "\\u003c")
    template = Path(__file__).resolve().parents[1] / "frontend" / "review.html"
    (folder / "index.html").write_text(template.read_text().replace("/*REPORT*/null", payload))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    render(parser.parse_args().folder)
