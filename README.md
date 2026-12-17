# TreeMap

**Can a crew find the trees it missed without walking the entire route twice?**

TreeMap is a local software prototype for street tree inventory. It links possible sightings across video frames, flags gaps in the evidence and lets a reviewer request a return visit. The long-term goal is a walking workflow that works without flights, RTK, surveyed markers, a regional map or measurements at every tree.

A parked van can hide several trees. A pole can look like a trunk. A single tree can generate six tracks. TreeMap keeps video evidence, review decisions and inventory records separate.

## Try a complete offline example

Use Python 3.11 or newer and FFmpeg with ffprobe on Linux. After installing dependencies this demo needs no network, accounts, camera or downloads.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy scipy Pillow
python -m ground.sandbox captures/demo01
xdg-open captures/demo01/review/index.html
```

Choose a new folder for each run. The synthetic walk contains three visible targets, one hidden target and four blank frames. Six sighting tracks appear because the gap splits all three tracks. Open **Visibility** to request a revisit. Submit one sighting with a reviewer code and inspect how a second reviewer returns or approves it. Export decisions before closing the page. Resume against the same evidence.

## What runs today

| Component | Implemented | Remaining limit |
|---|---|---|
| [Evidence review](docs/REVIEW.md) | Local frame inspection, decisions, revisits, second review, JSON export and restore | Single-user file workflow. No identity verification, shared asset database or crew dispatch |
| [Video ingestion](docs/FIELD.md) | Preview extraction, two lens streams, timing checks, vertical band proposals | Short inputs only. A dark band can be a pole |
| [Camera geometry](ground/relative.py) | Calibrated fisheye projection and two-view relative pose from matched pixels | Synthetic profile and supplied matches. Unknown distance and no continuous visual trajectory |
| [Simulation](docs/REPLAY.md) | Scale recovery, ray intersection and scoring under controlled conditions | Known orientation and supplied motion path. No field accuracy claim |
| [Aerial analysis](docs/DATA.md) | Canopy-height peak detection, raster tiles and reference layers | Separate inputs. A crown is not a confirmed stem |

## Verify the software

```sh
python -m unittest discover -s tests -v
node tests/review_logic.cjs
```

Node 20+ runs the optional decision-logic test. For a browser test install Playwright and its Chromium build, then run `python tests/review_browser.py`. External media checks are [optional and separate](docs/REPLAY.md).

For the aerial viewer, install `requirements.txt` in the environment, follow [data setup](docs/DATA.md) and run `bash scripts/serve_backend.sh`. Open [the local viewer](http://127.0.0.1:8001/). An empty map is expected without staged data. The map uses a CDN. The offline review page does not.

## Development

Start with [the software roadmap](docs/ROADMAP.md), [record definitions](docs/SCHEMA.md) and [development history](CHANGELOG.md). The current work is software validation. Production use, equipment selection and deployment depend on independent evidence.
