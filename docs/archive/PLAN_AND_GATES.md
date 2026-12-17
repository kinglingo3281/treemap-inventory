> October 2026 design record. Historical proposals and dependency notes only. See [the current status](../STATUS.md) before using any commands.

# Three-hour execution budget and evidence gates

Treat times as relative budgets, not a promise to continuously run. Complete earlier gates before novelty. Update `docs/STATUS.md` at each gate and at least every 20-30 minutes of continued work.

## 0–20 min: environment and skeleton
Run `scripts/preflight.sh`; note actual Python, Node, ports, free disk, RAM, GPU, Docker; initialize git/venv and frontend; create FastAPI, typed React+MapLibre app shell, tests, `.gitignore`, README with startup commands. Verify app and API really start and health endpoint gives HTTP 200. Do not try WebODM first.

**Gate 1**: real UI loads and backend health returns success. If Node setup breaks, minimal HTML+MapLibre is acceptable temporarily but document it. No blank canvas.

## 20–65 min: evidence-backed map and datasets
Download OFO metadata via Zenodo API; inspect schema/license/held-out; choose small nadir ortho+CHM+matching field plot; download or window-serve verified geospatial assets. Make local raster/tiles and correct bounds. UI displays imagery, attribution, layers/status and field point records if alignment is understood. Non-NVIDIA CPU fallback.

**Gate 2**: actual OFO pixels render at their georeferenced location and source metadata visible. Test one map tile HTTP response and local raster CRS. If no OFO mission can be downloaded: retry at most 3 times, use another confirmed catalog mission, avoid whole-day source hunting; leave exact blocker with evidence.

## 65–115 min: own predictions
Install DeepForest in isolated environment with model-weight caching (and finite timeout). Run on representative RGB crop; collect predicted boxes; geotransform pixel boxes into GeoJSON and rough dimensions. Join valid CHM samples to each feature for estimated height and provenance. Preserve actual output and model identifier. If DeepForest incompatible after ~8 minutes of targeted attempts, use bounded CHM local-max tree candidates as explicitly **geometric detection**; never relabel OFO reference detections as own.

**Gate 3**: saved, real model/geometric outputs, an actual nonempty GeoJSON (if dataset supports trees), clickable selectable features displayed over true orthomosaic, measurement provenance and export. No fake dataset.

## 115–145 min: UI and validation
Add selected-tree panel, source/height/confidence filters, ground stem overlay, layer legend, zoom-to, exports, error/loading/empty states. If ground trees are mismatched or unregistered show 'reference comparison pending co-registration', not a flattering fabricated match rate. Optionally implement measured one-to-one matching tolerance after checking alignment and survey rules.

**Gate 4**: reload browser and verify navigation, selection, exporting, and a ground truth layer with correct caveats. Capture browser screenshot only if actual browser tool is available; otherwise report that visual inspection is pending.

## 145–165 min: optional raw-image photo path
If all prior gates green: prototype image-import job and a WebODM sidecar / CLI adapter. Check Docker/resources and source overlap/EXIF. Process only a VERY small photogrammetry job if proven suitable and finite timeout. If unavailable, accurately document as scaffold and stop.

**Gate 5 optional**: actual small ODM output only if verified. No claim that importing photos equals photogrammetry completed.

## 165–180 min: runnable handoff
Run CLI smoke tests + API and build tests, stop/inspect any hung tasks, commit, write `docs/STATUS.md` with **pass/fail/deferred** gates, real mission/plot/data provenance, tested commands, exact launch ports, known defects and next tasks. If interrupted early, do the same immediately.

## Bounded-operation rules
- HTTP operations: 30-second connection/read where appropriate, capped retries 3, exponential backoff; download resume if partial and server supports it; do not wipe completed partials.
- Model install: allow reasonable download but ensure heartbeat logs and free-disk checks. No blind CUDA installation.
- CPU model prediction: process a bounded crop first, save progress per patch/chip and an explicit max time.
- WebODM: optional task with a concrete max time budget; do not launch an unlimited reconstruction during the first run.
- Each blockage: 8 minutes focused diagnosis -> document alternative -> continue; no infinite self-review loop.
- Respect target checkpoint order. A half-working advanced 3D species demo is worse than an inspectable functional 2D map.
