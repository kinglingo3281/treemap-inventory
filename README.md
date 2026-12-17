# TreeMap · Street trees from a walking survey

A crew member walks a block with a backpack camera. Which trunks did they see twice? Which stretch did a parked van hide? The goal is to show the smallest useful return walk and produce a reviewable inventory without RTK, flight, markers, pre-existing maps or measuring each tree in the field.

**Current build** · CPU prototype for short clips. It checks recordings, finds dark vertical shapes in flat or panoramic previews, links conservative repeats and produces a local contact sheet. Only the simulator computes positions. No real-world tree counts, diameter, coordinates or coverage guarantees yet.

## Run the demo

From the repository root on Ubuntu with Python 3.11+ and FFmpeg including ffprobe installed, use a fresh output directory each time.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy scipy Pillow
python -m unittest discover -s tests -v
python -m ground.sandbox captures/demo01
```

Open `captures/demo01/review/review.jpg` for sampled evidence. Compare `solution.json` with `score.json` in the demo folder. A successful run recovers three visible synthetic targets and flags frames 26–29. A fourth target remains obscured. The simulator supplies a simplified camera trajectory and inertial measurements. It does not solve camera motion from images.

## Inspect an original clip

```sh
python -m ground.x5 /path/to/original.insv
python -m ground.video x5 /path/to/original.insv captures/check01 --step 30
```

Read [capture and output details](docs/FIELD.md) before interpreting any result. See [external fixture replay](docs/REPLAY.md) for the X5 metadata test, outdoor footage and indoor negative control. [Roadmap and decision criteria](docs/ROADMAP.md) describe what would justify a rental and a field pilot.

## Existing aerial pipeline

Canopy-height peak detection and the raster viewer remain separate. A ground stem and an overhead crown can have different identities. Follow [data setup](docs/DATA.md) for independently authorised rasters.

```sh
python -m pip install -r requirements.txt
bash scripts/serve_backend.sh
```

Open [the viewer](http://127.0.0.1:8001/). Run `bash scripts/check_release.sh` in another terminal for HTTP availability. Historical notes recorded 3,657 candidate peaks and 6,318 reference stems for OFO 000234. Different dates and coverage prevent interpreting those counts as accuracy. The revised detector still needs a fresh benchmark.
