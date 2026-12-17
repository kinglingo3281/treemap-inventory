# Development history

## Current software iteration

- Added offline review of sampled evidence, visibility gaps, return requests and decision history.
- Added a synthetic fisheye camera model and robust two-view relative pose test using supplied correspondences.
- Reduced exposure of local file paths in raster responses and removed wildcard cross-origin access from the local viewer.

## Walking inventory experiments

- Replaced an early manual offset worksheet with continuous capture experiments. The worksheet did not meet the goal of avoiding measurements at each tree.
- Added indexed camera metadata checks, local replay, short video previews, synthetic motion and held-out target scoring.

## Aerial prototype

- Built the original raster viewer, mission selection, staging and canopy candidate pipeline with AI-assisted development.
- Corrected raster edge handling, nodata treatment and metric spacing on non-square pixels. Historical candidate counts cannot establish accuracy against reference stems from different dates and areas.
