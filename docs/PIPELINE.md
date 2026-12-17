# From recorded images to an inventory

## One survey, several kinds of evidence

A survey organizes source recordings, observations and revisions. A flight can expose the crowns above a block. A sidewalk pass may show the stems below them. A return visit can settle an ambiguous fork. Each source should still be usable alone. A record must remain traceable to the frame, raster window or inspection that supports it.

```mermaid
flowchart TD
  P["Original photos or selected video frames"] --> R["Planned reconstruction and terrain checks"]
  R --> M["Orthomosaic and height products"]
  O["Existing survey rasters"] --> M
  M --> C["Canopy candidates and map layers"]
  F["Recorded preview or future FPV feed"] --> Q["Quality events and provisional sightings"]
  W["Walking 360 video"] --> V["Lens previews, motion records and tracks"]
  V --> S["Review queue and return visits"]
  Q -.-> S
  C -.-> A["Planned evidence associations"]
  S -.-> A
  A --> I["Reviewed assets, inspections and exports"]
```

This diagram describes the intended system. Dashed links are outstanding integrations. [Status](STATUS.md) identifies the tested portion of each path.

## The three meanings of stitching

| Operation | Input and mathematical problem | Product |
|---|---|---|
| Aerial image preview | Find a translation between adjacent, similarly oriented chips and blend common pixels | Local contact mosaic and coverage counts. Implemented for a limited test |
| Aerial mapping | Recover camera poses and a 3D surface, correct perspective and relief, then sample a common map grid | Orthophoto, point cloud, surface and terrain products. Import of prepared products works. Reconstruction is planned |
| Walking panorama | Calibrate two lens models and a fixed relative orientation, then blend the overlap at one exposure | A calibrated image pair can produce a blended offline sphere for inspection. Two images taken at the same time cannot stand in for a walk around the tree |

A separate fourth operation, registering successive walking positions, recovers a trajectory from different exposures. The [pixel-only test](../ground/README.md) now does this on synthetic single-lens images in arbitrary units. A stitched video alone does not supply scale, camera positions or ground coordinates. A projected raster should never inherit the device GPS fix as its tree position.

## Planned registration and association

1. Keep the original image, video segment, camera profile and device timestamps immutable. Store each derived image with its transform and source reference. Record a missing time or lens as a discontinuity.
2. Estimate visual motion in its own coordinate system. Distinguish pixel coordinates, arbitrary-unit 3D, local metres and independently checked geographic coordinates. Store the transform chain and uncertainty separately.
3. Propagate every candidate into common views. Score compatible positions, projected trunk and crown boundaries, occlusion, timestamps and observation quality. Check for a second plausible assignment before associating records. A leaning trunk can have a crown centre metres away.
4. Retain many-to-many evidence links. A merged canopy may cover two stems. A multi-stem tree may require a single managed asset with multiple measured stems. Never sum two detector counts. Leave unmatched observations searchable.
5. Present competing hypotheses in the inspector, including source dates. A reviewer may link, split, defer, reject or request a new angle. Preserve current and superseded IDs, who changed them and why.
6. Export only fields supported by the chosen delivery profile. Keep unknown values null and report unresolved items. Repeat visits measure change only after checking alignment and seasonality.

### Example of an exception

Two adjacent crowns appear on the overhead layer. A sidewalk camera records one stem before a van and two after it. A first pass produces three tracks. The inspector should show all six pieces of evidence including the blocked interval. If the first and last track agree geometrically they may be linked. The second crown stays unresolved until another view supports an association. The map must not silently report five trees or assume there are only two.

## Processing boundaries

Keep acquisition replay independent of compute-heavy reconstruction. A future local job runner should persist per-stage input hashes, software version, parameters, calibration, source terms, start/end times, output hashes and review warnings. Resume only a completed stage with identical inputs. Commit the manifest after validating outputs. Never promote an interrupted tile set or corrupt partial file. Back pressure may drop preview work with explicit gaps but cannot silently discard archival imagery.

Use the CPU path as the reference implementation. Benchmark optional acceleration on Ubuntu with the target AMD workstation against CPU results, including memory, disk, wall time, discrepancies and failures. The Pi observer has a separate latency budget. Storage, inference services, geographic context and a cloud account must remain optional for a local review.
