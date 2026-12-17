# Flight observation and FPV

**Purpose.** Find missed strips, poor frames and observations worth revisiting while a survey is still in progress. The camera records high-resolution originals independently. A first-person video (FPV) link can provide a second, faster path for inspection. Losing the link must leave the mapping workflow usable.

## Reproduce the read-only observer

Run the [aerial demo](../aerial/README.md) first. These commands encode its ten images into a local test clip, extract time-indexed previews, then emit one JSON event per preview. Use fresh directories.

```sh
ffmpeg -v error -framerate 5 -i captures/flight01/frame-%02d.png -c:v ffv1 captures/preview.mkv
python -m ground.video flat captures/preview.mkv captures/monitor01 --step 1
python -m aerial.observer captures/monitor01 --cadence 0.2 > captures/events.jsonl
```

Each event includes sample index, presentation time, frame flags, edge energy, clipped pixel fraction and, where supported, an adjacent pixel translation with its correlation. The first frame has no predecessor. A timing gap resets the pair comparison. A low-contrast sample cannot anchor the next pair. Edge energy depends on resolution and texture. It has no universal sharpness threshold.

The synthetic replay produced four rightward shifts of 269 preview pixels, a 144-pixel downward pass change and four leftward shifts. The source image chips moved 112 and 96 pixels respectively. The flat preview rescales to 768 × 432. Both scale factors must be retained before mapping an annotation back to an original. Pixel shifts describe the image sequence only.

## Proposed receiver and services

| Component | Responsibility | Failure behaviour |
|---|---|---|
| Camera and recorder | Preserve originals, capture sequence and source timestamps | Mark missing segments. A preview cannot replace a lost original |
| Controller or receiver | Supply an authorized video output and separately available telemetry | Detect feed type, frozen images, burned-in display graphics and unavailable metadata |
| Optional ground station | A Raspberry Pi 5 with an AI HAT was proposed for lightweight observation. A workstation replay is the development baseline | Keep only bounded preview queues, log dropped frames and continue recording separately |
| Observer | Decode, timestamp, check image quality, eventually outline and track provisional crowns | Display source age. Suppress counts on frozen or disconnected feeds |
| Desktop processing | Reconcile timestamps and camera calibration with original assets, reconstruct the survey, compare observations | Preserve unmatched notes and original evidence when links cannot be established |

No aircraft, radio, goggles, video output, accelerator model or vendor SDK has been selected or proven compatible. The observer must work without modifying the aircraft. It sends no commands and does not replace a piloting display. Live capture and on-device inference are unimplemented.

## What belongs on the live screen

- **Image.** Show a current frame and a short history. Associate provisional outlines with a track ID and permit time-stamped bookmarks. Distinguish proposals in frame, tracks seen in this pass and approved inventory totals.
- **Map.** When synchronized poses and camera geometry exist, intersect rays with a suitable surface to estimate footprints. Track planned, captured, quality-accepted and successfully reconstructed areas independently. Without a pose, show a timeline and image-space overlap only.
- **Telemetry.** Store separate source and arrival clocks, clock drift, gimbal attitude, camera pose, calibration revision, fix quality, link age and uncertainty. Keep missing fields unknown. Never use airframe position as tree position.
- **Review.** A bookmark should seek to its source after landing. Match the original timestamp, identify any crop or stabilization, project into the final map and flag an ambiguous match. An unmatched bookmark remains a note.

## Regression sequence

Replay a clean grid, turns, repeated frames, scene cuts, missing telemetry, clock jumps, compression damage, overexposure and vegetation with repeating textures. Check that time gaps break tracks, estimates expire, a degraded stream never fabricates coverage and a missing receiver cannot block desktop processing. Benchmark end-to-end latency, queue depth, memory, dropped frames and map agreement independently. A successful offline replay does not establish live frame rate or accelerator support.

[Dashboard concepts](DESIGN.md) · [Registration rules](PIPELINE.md)
