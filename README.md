# TreeMap · Urban tree inventory

A parked van can hide three trunks. An overhead view can show a single joined crown. TreeMap keeps those observations distinct so a field crew can see what needs a second look before handing a city its inventory.

## Try the field workflow first

Open [frontend/walk.html](frontend/walk.html) in a browser after downloading the checkout. This single file works locally without a server, account, GPS or image upload. It keeps entries in memory. Download the JSON before closing the tab.

1. Pick a straight 40 m baseline for this exercise. Enter a sighting at 5 m, 1.1 m to the left.
2. Mark the view blocked at 14 m. Record another sighting at 5.2 m, 1.05 m left.
3. Check that the pair is flagged and the obstruction remains on the revisit list. A repeat observation could be a separate nearby trunk. Only a reviewer should combine them.

From the repository root, replay the included **synthetic** example using Python 3.11 or newer. No packages are needed for local-only mode.

```sh
python3 scripts/walk.py examples/block.json
```

Expected output includes four observations, two related sightings, one revisit and no geographic coordinates. Substitute a downloaded JSON file for the example to process a field sheet. See [field protocol](docs/FIELD.md) for optional control points, GIS export and the pilot design.

## What works today

| Component | Output | Boundary |
| --- | --- | --- |
| Walking survey | Manually measured stem offsets, missed views, review flags | One straight baseline per sheet. No automatic phone tracking |
| Control check | Optional WGS84 GeoJSON candidates after independent checks | Accuracy is unknown until measured against field truth |
| Canopy analysis | CPU peak detector, height estimates and approximate boxes | A canopy peak is distinct from a ground stem |
| Raster viewer | Local FastAPI service, MapLibre layers, detections and reference plots | Requires separately staged data and web access for MapLibre assets |

TreeMap does not yet reconstruct a walk from video, navigate a rover, classify species, assess tree risk, or sync with a commercial inventory system. The next experiment is a second independent walk with blocked views and measured reference trees.

## Development and verification

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
bash scripts/serve_backend.sh
```

Open [the map](http://127.0.0.1:8001/) or [field sheet](http://127.0.0.1:8001/walk). Empty maps are expected until data is staged. In another terminal run `bash scripts/check_release.sh` to check HTTP availability only. See [data handling and setup](docs/DATA.md) before bringing in imagery.

The original October 2026 prototype recorded 3,657 canopy candidates on OFO mission 000234 and displayed 6,318 historical reference stems. These are separate populations with different dates and coverage. Neither count measures accuracy. Version 2 changes the detector and has not been benchmarked on that mission.

## Research and development

[Field design and acceptance measures](docs/FIELD.md) · [Data and reproducibility](docs/DATA.md) · [Engineering roadmap](docs/ROADMAP.md)
