"""Optional integration check using exact local fixtures. Never downloads media."""
import argparse
import hashlib
import json
from pathlib import Path

from .video import run
from .x5 import inspect

FILES = {
    "x5.mp4": ("6216ee7a25fb508d235cbf1bd063692ea0e4f951", "x5", [30, 30]),
    "pano.mp4": ("7cfe6ed58dd9b9814b12dbf0f4adfabaeeaf4229", "erp", [188]),
    "sample-5s.mp4": ("7936dc09092f5a02a4e228f4c6cd9a7d7240696d", "flat", [171]),
    "max-360mode.mp4": ("be9e23cc902252358dae99a8ce0cfe7d8f91f9c1", "packed", [291]),
    "trunc.insv": ("8ca249ac8872227653d825f991685768c959a561", "reject", []),
}


def replay(src, dest):
    for name, (digest, _, _) in FILES.items():
        file = src/name
        blob = hashlib.sha1(f"blob {file.stat().st_size}\0".encode())
        with file.open("rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                blob.update(block)
        if digest != blob.hexdigest():
            raise ValueError(f"fixture changed: {name}")
    dest.mkdir(parents=True)
    results = {}
    for name, (_, kind, counts) in FILES.items():
        if kind == "reject":
            try:
                inspect(src/name)
            except ValueError:
                results[name] = "rejected"
                continue
            raise ValueError("incomplete input accepted")
        data = run(src/name, dest/kind, kind)
        streams = data["streams"]
        if [s["decoded"] for s in streams] != counts:
            raise ValueError(f"decoder counts changed for {name}, inspect version and timestamps")
        if kind == "x5":
            camera = data["camera"]
            if (camera["imu"]["total_rows"] != 2000 or camera["exposure"]["total_rows"] != 16
                    or "decoded count differs from exposure record" not in data["review"]):
                raise ValueError("missing X5 timing warning")
        results[name] = dict(decoded=counts, review=data["review"],
                             track_lengths=[sorted(map(len,s["tracks"]), reverse=True)
                                            for s in streams])
    (dest/"receipt.json").write_text(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("new_folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.fixtures, args.new_folder), indent=2))
