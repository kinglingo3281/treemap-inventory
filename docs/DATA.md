# Data handling and reproducibility

## Code review

Use an extracted snapshot of the review branch in a fresh directory. Git history on the original private repository still contains historical build logs. A branch is not an access boundary. Do not grant access to unrelated repositories, prior session transcripts, credentials, customer exports or residential imagery. Confirm ownership and the current coding programme terms before sharing. Keep the code review limited to the included synthetic examples and tests. These require no catalogue, API key, camera, GPS or external service. Use anonymous block codes and keep recordings and review outputs outside Git.

## Existing imagery workflow

For independent local research only, review the [Open Forest Observatory catalogue](https://openforestobservatory.org/data/drone/) and [mission 000234](https://openforestobservatory.org/data/drone/single-mission/mission-details/000234/). Website footers do not grant blanket rights to imagery, plots or training. Review each asset's licence, attribution, purpose and withholding flag before downloading, processing or sharing. A catalogue shortlist is never permission for transcript reuse.

1. Install the dependencies from the README. Inspect the pinned metadata record in `scripts/fetch_ofo_catalog.py` before using it. Run that script for the metadata and then `python scripts/select_mission.py`. Only explicit negative withholding flags and narrowly recognised licence labels qualify on both sides. Empty results require manual review. Never substitute the first nearby survey.
2. For a screened six-digit mission ID, put independently obtained, verified files under `data/raw/ofo/missions/ID/`. The staging script expects the exact suffixes `_chm-ptcloud.tif`, `_dtm-ptcloud.tif` or `_ortho-dsm-ptcloud.tif` after the ID. Product variants differ, including mesh products. Do not relabel a mesh as a point-cloud product. Use a clean data directory for each evaluation.
3. Run `python scripts/prepare_rasters.py --mission ID` with the actual ID. Inspect the generated provenance, plot matches, file hashes, attribution, CRS and dates against the original records. Retain the original download URLs separately. Treat source rasters as immutable because staging may hard-link them.
4. For a north-up, projected metre grid with heights in metres, run `python scripts/detect_chm.py --project ID`. Use `--chm PATH` for a separately authorised canopy height model. Review outputs under `data/derived/detections/` before launching the viewer. Keep real data outside review sessions.

## Detector

The detector smooths the grid with a Gaussian specified in metres and normalises by valid pixel weight. Peaks survive a local neighbourhood check and greedy separation in metric space. Every valid pixel is considered once for the closest qualifying peak. Assigned pixels must lie within the radius and reach 60 percent of that peak’s smoothed height. Boxes need at least four assigned pixels. The detector retains the entire raster in memory.

The legacy centroid fields identify peak locations. Boxes are approximate bounds. Tall structures, short vegetation, joined crowns and lower-storey stems require inspection. Historical survey overlays have independent registration and dates. No individual tree match follows from a nearby point.

The web map loads MapLibre assets from a CDN. The ground review images are local. Do not put personal records or secrets in development inputs or commit generated assets. No actual field observations are bundled.
