# TreeMap · Aerial and street tree inventory

**What did the survey see, what did it miss, and which trees can a crew verify?**

TreeMap began with a drone survey and a clickable forest map. Aerial imagery is excellent for studying the canopy. At street level, a crew may find several stems under one crown, a trunk hidden behind a parked van or a tree that cannot be seen from above. TreeMap aims to bring both views into one inventory, with a way back to the original evidence for every decision.

[Mission](docs/MISSION.md) · [Verified results](docs/STATUS.md) · [Architecture](docs/PIPELINE.md) · [Roadmap](docs/ROADMAP.md) · [Design archive](docs/archive/README.md)

![Original design concept for TreeMap with a coverage map, flight lines, live preview and selected tree](docs/concepts/live.png)

*Original design concept for the live observer. The flight feed, telemetry and controls shown here are proposed. [See all three interface studies](docs/DESIGN.md).*

## The first working survey

The October prototype opened a **real 18.33 ha drone survey** from Open Forest Observatory. The local application served a high-resolution orthomosaic, terrain and canopy-height tiles, selectable detections and independent field-reference layers. TreeMap's own CPU detector produced **3,657 canopy candidates** from the supplied height grid in 4.1 seconds.

The aircraft imagery was captured in 2023. The 6,318 reference stems came from two plots surveyed in 2007–08. They are different populations. The old run demonstrates a working raster-to-map pipeline. It does not measure accuracy or show that TreeMap built the source orthomosaic. [Read the original run evidence and limitations](docs/STATUS.md).

## Three ways to use the software

| Start with | What runs today | Where it leads |
|---|---|---|
| [Prepared aerial imagery](aerial/README.md) | Screen a mission, stage GeoTIFFs, extract height peaks, serve map tiles and inspect GeoJSON layers | Crown boundaries, independent RGB detection and linked 3D inspection |
| [Overlapping images and recorded preview](docs/FPV.md) | Stitch a controlled image strip, inspect overlap, replay frame quality and track relative image displacement | Full photogrammetry and optional live FPV observation using a ground receiver |
| [Walking footage](ground/README.md) | Inspect lens streams and timing, review sighting tracks, request return visits and restore a decision history | A portable inventory for locations without flights, RTK, control markers or existing maps |

These are complementary prototypes. The [association design](docs/PIPELINE.md) describes how a surveyed stem, an aerial peak and a video track can eventually support one asset. Today those records remain separate.

## Run both demos locally

Use Python 3.11+, FFmpeg and ffprobe on Linux. Install the small dependency set once. Each command writes to a new folder. The demos use generated scenes and require no drone, camera, API key, GPU or network connection after installation.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy scipy Pillow
python -m aerial.demo captures/flight01
python -m ground.sandbox captures/walk01
```

### Aerial · two flight lines

Open `captures/flight01/mosaic.png` and `candidates.png` side by side. Ten views register into one scene. Eight candidate peaks come from a separate synthetic canopy height model. In `candidates.json`, check how many original frames see each peak. The registration test recovers translations on a flat surface. Real terrain, moving foliage and oblique imagery require [additional reconstruction](aerial/README.md).

### Street · one interrupted walk

Open `captures/walk01/review/index.html` locally. Three visible synthetic targets become six tracks when four frames go blank. One hidden target remains unseen. Scrub the previews, request a revisit on the visibility interval and review a sighting with a second reviewer code. Export the session before closing it. The demo supplies a simplified trajectory. [Inspect the assumptions and negative controls](docs/REPLAY.md).

### Real aerial layers

Install `requirements.txt`, follow [data setup](docs/DATA.md) and start `bash scripts/serve_backend.sh`. Open [the local map](http://127.0.0.1:8001/). Without staged data the project list will be empty. The aerial client currently loads MapLibre from a CDN. The offline review desk has no external assets. No customer records or third-party survey rasters are bundled.

## Engineering and product guides

| Question | Read |
|---|---|
| How do overlapping photographs become a map? | [Aerial algorithms and workflow](aerial/README.md) · [Pipeline and coordinate frames](docs/PIPELINE.md) |
| Where do the Pi 5, AI HAT and FPV receiver fit? | [Read-only observation, live QA and recorded replay](docs/FPV.md) |
| How do we handle distortion, scale, occlusion and revisits? | [Walking workflow](ground/README.md) · [Video commands](docs/FIELD.md) · [Detailed research](docs/GROUND_RESEARCH.md) |
| What would a forestry crew do with the results? | [Review desk](docs/REVIEW.md) · [Assets, inspections, assignments, audits and GIS delivery](docs/OPERATIONS.md) |
| How are outputs stored and served? | [Schema](docs/SCHEMA.md) · [API and exports](docs/API.md) · [Data rights](docs/DATA.md) |
| How will we test whether this saves work? | [Benchmarks and blank evaluation forms](research/README.md) · [Validation gates](docs/ROADMAP.md) |
| What happened to the original plans? | [Recovered specifications](docs/archive/README.md) · [Project history](CHANGELOG.md) |

## Verification

```sh
python -m unittest discover -s tests -v
node tests/review_logic.cjs
```

The Python suite covers generated media, camera records, relative geometry, canopy detection, aerial registration and review packaging. The optional Node 20+ check exercises the decision state machine. Browser smoke testing requires Playwright and its Chromium build with `python tests/review_browser.py`. For the separately staged service, `bash scripts/check_release.sh` checks reachability only.

**Current phase** · Software development and regression testing. A full reconstructed flight, live Pi feed, real walking trajectory, production 3D viewer and multi-user operations system still require implementation or validation.
