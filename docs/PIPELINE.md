> Historical design notes from October 2026. For current capabilities and data restrictions see [README](../README.md) and [data handling](DATA.md).

# Proposed pipeline and interfaces

## Modes
**Mode 1 (priority, validated asset):** OFO georeferenced orthomosaic + CHM + plot inventory -> raster visualization -> DeepForest RGB detection -> predicted boxes/centers -> CHM samples -> individual-tree inventory -> UI; optionally comparison to ground trees. The OFO-published detected trees, if downloaded, remain a *separate baseline* layer.

**Mode 2 (later, raw images):** overlapping JPGs (+ EXIF/GPS when available) -> verify overlap/metadata -> WebODM/ODM task -> ortho/DSM/DTM, inspect ground reliability -> Mode 1. Do not blindly stitch images with ordinary panorama software; use proper SfM/MVS camera geometry. Geolocation metadata alone does not guarantee survey-grade georeferencing.

**Mode 3 (later, video):** ingest MP4 -> ffprobe -> periodic quality-filtered, deblurred, overlapped frames -> Mode 2, with original capture time/pose kept as optional metadata. No geographic coordinates if location solution unavailable.

**Mode 4 (future, optional geodetic precision):** camera GNSS/GCP/RTK, time synchronization, LiDAR or external DTM, alignment and registration, export uncertainty.

## Technical stages
1. Discovery and provenance: inspect OFO metadata and data license; locate usable nadir mission, survey plot(s), geospatial asset URLs; record exact IDs, geometry, timestamps, licenses, withheld flags. If withheld, use only as test/eval, never train.
2. Download: use request timeout and resumable/verified transfer; avoid whole raw missions. Prefer windowed reading/cropped COG subsets in the first pass. Keep raw data immutable and use a per-run manifest.
3. Geospatial: detect CRS, pixel size, nodata, and bounds. Work in projected CRS with meters for widths and areas. UI uses WGS84 geometry. Reject unknown or mismatched CRSs unless genuinely reprojected.
4. Detection: baseline model takes georeferenced RGB chips, outputs pixel boxes and score; perform patch-overlap handling/NMS; transform to projected boxes/centroids; clip to valid imagery/footprint. Output confidence as detector score, not probability of species or validation quality. Label boundaries **approximate**.
5. Heights: given a co-registered true CHM, sample local treetop max/robust percentile and representative percentiles in detected region, filter nodata/negative/outlier values. Never use hardcoded guessed heights. Store elevation source and uncertainty caveat.
6. Validation: separate ground stems, visually verify shift, pairing tolerance configurable in meters, one-to-one assignment if implemented, plot protocol / small-stem exclusions, field inventory timing. Metrics only for eligible correctly aligned plots; log unmatched predicted and ground trees separately.
7. UI/exports: raster basemap with attribution, GeoJSON predictions and ground points, layer toggle, proper legends, click IDs/details, zoom, filter by detection score and height, download CSV/GeoJSON, show dataset/license and computation logs.
8. Scientific QA: compare on a representative crop and record blind spots: understory invisible, merged crowns, leaf-off conditions, shadows, terrain occlusion, species unavailable, vertical uncertainty.

## API contracts (suggestion; implement or document deviations)
- `GET /api/health` returns environment and availability status.
- `GET /api/projects` and `GET /api/projects/{id}` include provenance and image bounds.
- `GET /api/projects/{id}/trees?bbox=...&limit=...` -> GeoJSON or documented pagination, with actual prediction features only.
- `GET /api/projects/{id}/ground-trees?...` -> GeoJSON of actual official ground trees; separate type/source.
- `GET /api/projects/{id}/rasters/ortho/{z}/{x}/{y}.png` -> local raster tiles served via rasterio or a documented direct compatible provider.
- `GET /api/projects/{id}/rasters/chm/{z}/{x}/{y}.png` -> optional CHM colorized tiles; range/units on legend.
- `GET /api/projects/{id}/metrics` -> only empirically calculated metrics; explicitly note unaligned/unvalidated.
- `POST /api/jobs` -> launch finite task and persist job state; may be deferred if CLI one-shot workflow is reliable and UI displays status via read-only endpoint.
- `GET /api/jobs/{id}` -> durable states pending/running/succeeded/failed/cancelled and logs; never fake progress.
- `GET /api/projects/{id}/export.geojson` / `.csv` -> actual current inventory.

Avoid baking in domain-specific assumptions, site-specific hardcoded coordinates, pretend cloud connections or brittle generated forms. Separate ingestion adapters from pipeline logic.
