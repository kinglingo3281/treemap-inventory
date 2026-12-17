#!/usr/bin/env bash
# Offline regression and end-to-end replay. Optional GDAL tests use the selected interpreter.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python_bin="${PYTHON:-python3}"
"$python_bin" -m unittest discover -s tests -v
node tests/review_logic.cjs
"$python_bin" -m inventory.demo "$work/session"
node tests/survey_logic.cjs "$work/session/survey.html"
"$python_bin" -m aerial.strip "$work/stitch" "$work/session/flight"/frame-*.png
cmp "$work/stitch/mosaic.png" "$work/session/flight/mosaic.png"
ffmpeg -v error -framerate 5 -i "$work/session/flight/frame-%02d.png" -c:v ffv1 "$work/preview.mkv"
"$python_bin" -m ground.video flat "$work/preview.mkv" "$work/monitor" --step 1
"$python_bin" -m aerial.observer "$work/monitor" --cadence 0.2 > "$work/events.jsonl"
"$python_bin" - "$work" <<'PY'
import json
from pathlib import Path
import sys
root=Path(sys.argv[1])
events=[json.loads(line) for line in (root/"events.jsonl").read_text().splitlines()]
if len(events)!=10 or any(not e["relative_shift"] for e in events[1:]):
    raise SystemExit("preview registration failed")
records=json.loads((root/"session/release/records.json").read_text())
if records["revision"]!=4 or records["tasks"]["W001"]["status"]!="assigned":
    raise SystemExit("inventory replay failed")
print("Offline survey, journal and ten-frame preview passed.")
PY
