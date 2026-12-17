# What has actually run

This ledger separates the original October 1, 2026 application, the current source and controlled experiments. The [archive](archive/README.md) contains design targets. A passing experiment proves only the case it exercised.

## The original drone survey

TreeMap processed existing mapping products from [Open Forest Observatory mission 000234](https://openforestobservatory.org/data/drone/single-mission/mission-details/000234/), STEF2007, credited in the original record to the UC Davis Forest Change Analysis Lab. The acquisition was near-nadir on July 24, 2023, from a Phantom 4 RTK at a nominal 120 m over 18.33 ha. That describes a third-party dataset. TreeMap has no requirement to own that aircraft or use RTK.

| October verification record | Observed result |
|---|---|
| Local API | Version 0.1.0, three rasters, root HTML served, mission metadata returned |
| Orthomosaic | 16,701 × 14,309, four 8-bit bands, projected EPSG:32611, approximately 646 MB |
| Elevation products | Float32 canopy height model about 30 MB and terrain model about 27 MB |
| Tile rendering | Ortho, canopy and terrain at 16/10922/25237 returned PNGs. Ortho at 15/5461/12618 also rendered. Outside coverage returned 404 and malformed coordinates returned 400 |
| TreeMap run | `000234_chm-localmax_20261001T172612Z`, geometric detector v1, 4.1 seconds CPU for the detector only |
| Output | 3,657 canopy candidate rectangles in a GeoJSON feature collection. One example carried 52.59 m height, 8.21 m approximate width and null species and health |
| Independent reference | 6,318 surveyed stem records and two plot geometries, 0071 and 0072, with separate dates and provenance |
| Viewer | MapLibre layer and selection code served. HTTP and payload checks passed. The archived checks did not exercise a browser click |

**Why there is no accuracy percentage.** The reference survey dates were 2007–08. Fifteen to sixteen years later there could be removals, growth or recruitment. A canopy peak and a stem measure different objects, overlapping plot boundaries need clipping and the reference requires independent registration. Dividing these counts would have no useful interpretation.

The run was recorded in the original STATUS and final handoff at source checkpoint `a81cefd`. The figures above are a transcription of that evidence. Raw GeoTIFFs, historical field records and machine logs are excluded from this checkout. The original orthomosaic download URL was not retained. Record a fresh URL, rights, digest and provenance before reproducing the mission. Current v2 uses revised metric suppression and nearest-peak bounds. It has no revalidated mission count. The current API version label does not establish completion of the v0.2 design.

## Current software evidence

| Path | Test and outcome | Boundary |
|---|---|---|
| [Aerial image strips](../aerial/demo.py) | Ten overlapping chips in two opposed rows, nine consecutive registrations, exact recovery of the generated 768 × 384 RGB scene | Fixed scale and orientation, a flat scene, synthetic texture |
| [Canopy detector](../scripts/canopy.py) | Eight candidates on a separate simulated height grid. Frames containing each peak are linked | Ground elevation and canopy height are not recovered from the RGB mosaic |
| [Observation replay](../aerial/observer.py) | Ten samples from an encoded synthetic flyover, nine accepted adjacent translations after preview resampling. Gap and flat-image checks run independently | Recorded pixels only. No aircraft, network stream, telemetry or Pi inference |
| [Ground replay](REPLAY.md) | Two lens streams, metadata mismatch warnings, outdoor and indoor footage, synthetic targets and missed visibility | No complete real X5 walking inventory. Indoor false positives remain |
| [Relative pose](../ground/relative.py) | Tests recover rotation and unit translation from supplied noisy pixel matches and reject pure rotation | No end-to-end trajectory, distance recovery or production camera calibration |
| [Field review](REVIEW.md) | Evidence grouping, frame links, decisions, different reviewer codes, export, restore and revisit logic | Local browser state. No authenticated roles or durable asset store |

The CPU tests exercise pure array geometry, generated images, FFmpeg and decision logic. They do not rerun the original geospatial service or establish real-time throughput, UI visual quality, accuracy, commercial readiness or hardware compatibility.

## Expanded software checks

- Generated a projected GeoTIFF with two irregular crowns and a masked hole. Polygonized a cropped window, verified topology, reprojected the results back to the native grid and compared areas and positions. The viewer now selects independent box and polygon runs. No browser or original-mission rerun is implied.
- Rendered paired synthetic lens views to check spherical seam blending, invalid rotations and explicit missing pixels. The panorama expects supplied calibration and synchronization.
- Recovered a four-frame path using detected patches without supplying true poses. The default toy scene ended about 0.026 first-baseline lengths from the expected position. This controlled result has no metric or field interpretation. The independent street inventory simulation still consumes its own trajectory.
- Tested the return planner on two 30 m street margins with known obstruction geometry. The offset route covers six metres and could improve four metres of uncertain or blocked frontage. No blind-zone detector inferred the van from pixels.
- Imported offline decisions into a scoped SQLite journal. Verified idempotent retries, rejected conflicts, retained inspections, reassignment for correction, separate evidence and second review. Round-tripped a generated GeoPackage through GDAL with nullable measurements, nonspatial assets and a separate canopy layer.
- Exercised generated explorer controls with Node and a stubbed canvas. The oblique view projects simulated heights and does not reconstruct a point cloud. Inspect actual rendering in a supported browser before treating the layout as verified.

## Open capability checks

The original proposal for a second version is intact. [Geometry](archive/ARC_V02_GEOMETRY.md) needs measured non-rectangular crowns on real raster data. [RGB](archive/ARC_V02_SCOPE.md) needs an independent licensed model run. [Interface](archive/ARC_V02_UI.md) needs a real layer and inspector test. [Acceptance](archive/ARC_V02_ACCEPTANCE.md) needs a fresh end-to-end exercise. Full drone reconstruction, live FPV, production 3D inspection and geographic walking output remain open.
