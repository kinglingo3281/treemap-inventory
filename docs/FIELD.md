# Short camera check

Use a short, trusted original recorded with permission on a quiet route. Avoid bystanders and identifying details. Disable audio where available and verify the file. Keep the original segments and sidecars intact on encrypted storage outside Git. Protect derived frames, timing files and logs the same way. There is no automatic redaction. Work offline. Use only synthetic files in shared coding sessions.

## Acquisition experiment

1. Try a rigid centred backpack pole just high enough to clear the head. Check stability, clearance and visible blind zones in a short preview. Record mount geometry, guards, lens changes, firmware, mode and light.
2. Start with a stationary few seconds, then walk normally, move slightly sideways, turn, return and stop. Try 60 seconds in X5 standard 360 8K30 daylight and repeat at 5.7K60. Inspect blur, clipping, pole movement and occlusions. An optional timestamped phone track supplies approximate context only.
3. Keep the native file. Reframing, trimming, stabilisation or re-encoding can remove timing data. A stitched preview can help inspection. Geometry will require calibrated rays from original lenses.
4. Review from another permitted viewpoint if there is a blind zone. Looking around from one position cannot reveal a trunk behind an opaque obstacle.

## Command contract

Run `python -m ground.video MODE INPUT NEW_DIRECTORY --step 10` from the root. Step is the interval in decoded frames. Every frame is decoded for timing. The second pass saves sampled previews. Leave space for PNGs. Intended for short clips up to 90 seconds. A timeout, unsupported stream, bad timestamps or partial directory calls for inspection and a new output directory. Treat only a finished report as a completed run.

| Mode | Input | What to inspect |
|---|---|---|
| x5 | Indexed v3 camera trailer with records 1, 3 and 4 and two video tracks | Both lens previews, raw words in motion.csv, exposure.csv, per-stream presentation clocks and review flags |
| packed | Two fisheyes side by side on one track | Packing and decode only |
| erp | Full equirectangular sphere | 1024 × 512 preview, column proposals and seam-aware tracks |
| flat | Regular video | 768 × 432 preview and column proposals. No calibrated angle |

The X5 reader scans all timestamps and estimates median cadence on the first 3,000 intervals. It assumes microseconds, 20-byte motion records and 16-byte exposure records. The illustrative ±32 g norm needs independent unit verification. Comparing elapsed exposure and frame times removes a constant offset and cannot establish absolute synchronization. Record 1 is checked for presence only. Other firmware may use different layouts.

Exit 2 indicates warnings. Exit 0 only means the enabled checks were clear. A command failure is a separate error. Never treat a structurally plausible file as a calibrated rig.

In report.json each track consists of zero-based frame and preview column pairs. Red marks in review.jpg show sampled proposals, including short-lived ones. Only unambiguous links within 16 pixels survive, with at least three consecutive observations. Gaps in video timing suppress tracks. Frame numbers and decoded timestamps remain available in the report and per-stream CSVs. Review still images for low contrast and shadows. A quiet interval cannot prove an empty street. Shapes include poles, signs and building edges.
