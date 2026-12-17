# Video input reference

The default development path uses synthetic clips. These commands describe existing trusted, authorised files. Keep native inputs and generated previews outside Git. No automatic audio or identity redaction is provided.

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

Open the generated index.html locally for [review](REVIEW.md). Rebuild the page beside an existing report with `python -m ground.desk PATH_TO_REPORT_FOLDER`.
