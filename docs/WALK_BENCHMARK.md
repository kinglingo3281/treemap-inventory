# Walking evidence experiments

This branch adds an optional screen after the existing preview detector. It does not change the default detector, train a trunk network or count unique trees. Candidates are hypotheses for inspection. In particular the small urban sample yielded **zero automatic candidates despite a visible tree**. Do not estimate inventory completeness from these counts.

## Reproduce locally

Use a separate Python 3.12 environment with ffmpeg, ffprobe, NumPy, Pillow and SciPy. The optional inference run used torch 2.16.0+cpu and transformers 4.57.6. No model or media is distributed. Review applicable terms before use, especially before product use. The NVIDIA checkpoint is an experimental dependency with nonstandard licensing. Only use trusted authorized local inputs.

1. Stage config.json and pytorch_model.bin from [NVIDIA SegFormer B0 ADE20K](https://huggingface.co/nvidia/segformer-b0-finetuned-ade-512-512/tree/main) in a clean MODEL directory. Both SHA-256 values are pinned in ground/semantic.py. The model runs locally, with no remote code or network lookup.
2. Place pano.mp4 and sample-5s.mp4 from [the replay table](REPLAY.md) in FIXTURES. Optional [UrbanEgo](https://doi.org/10.5281/zenodo.23062929) run 8 by Abreu Rodrigo, André Clérigo, Gonçalo Lourenço Silva, Pedro Rito and Susana Sargento, CC BY 4.0, provides the walking clips. Use the original run8_20260714_174138.zip. The runner checks the archive, extracts RGB only and re-encodes four silent eight-second clips starting at playback seconds 26, 98, 106 and 204. These are video times, not GPS times.
3. Use new private output folders. Originals, faces, private details and intermediate frames are not anonymized. Keep them outside version control.

```sh
python -m unittest discover -s tests -p test_walk_screen.py
python -m ground.walk_benchmark FIXTURES MODEL captures/walkbench --urban /path/to/run8_20260714_174138.zip
# Or screen an existing flat or equirectangular ground.video folder
python -m ground.semantic captures/preview captures/screened MODEL
```

Omit --urban for the two small clips. Open the screened index.html. Inspect the Pass and baseline contact sheet for missing objects. Every decision and per-frame support value remains in report.json. The model labels tree and palm regions, including foliage. Support is a pixel fraction, not a calibrated probability. At least three samples and 60% of a track must have at least 50% tree or palm pixels in both vertical bands. Repeated overhead evidence alone can only request review. Thin, distant, light, tilted and partly covered trees can still be missed by the initial dark-band proposals.

Possible repeats require consistent motion, appearance and a unique pairing. No automatic merge. Vehicle/person regions are recorded as half-open pixel intervals in possible_blockers_px. A flagged frame is not a proven blind spot or a geographic return instruction. Panoramas are resized directly, so distortion is a known risk. Packed and native dual lens inputs still need calibration.

## Development replay

| Scene | Original tracks | Candidate | Uncertain | Suppressed | Samples with possible obstruction |
|---|---:|---:|---:|---:|---:|
| Indoor panorama | 8 | 0 | 0 | 8 | 0/19 |
| Mapillary outdoor | 6 | 2 | 4 | 0 | 2/18 |
| UrbanEgo 26 s | 8 | 0 | 0 | 8 | 18/40 |
| UrbanEgo 98 s | 8 | 0 | 1 | 7 | 8/40 |
| UrbanEgo 106 s | 14 | 0 | 2 | 12 | 21/40 |
| UrbanEgo 204 s | 22 | 0 | 0 | 22 | 29/40 |

All clips are development data. Regression checks cover the eight indoor tracks, two full-length outdoor tracks and the shaded trunk near x=310 at preview frame 8 of the 106 s excerpt. The first screen suppressed that trunk. Adding a foliage fallback restored it to review. Other rows are counts only (null regression). No repeat pairs were proposed in this set. There is no complete labeled census. Before tuning further, reserve independent locations and annotate visible stems, persistent IDs, negative objects and obstructed intervals. Measure missed trees alongside false alarms and review minutes.

## Relative geometry

```sh
python -m ground.landmarks profile.json tracks.json cam-*.png
```

Supply a calibrated single lens profile as in ground.motion and a JSON object mapping each landmark ID to ordered [image index, x, y] observations of the same fixed physical point. Indices start at zero. Three views are required. Input pixels must use the original calibrated resolution. The solver estimates poses from image content and rejects weak parallax or inconsistent rays. The test uses rendered motion imagery and separately projected point observations. Selecting a stable stem base automatically is still open. A stripe column lacks a y coordinate and is insufficient for this step. Output is measured in first-baseline units, without metric scale or GPS.
