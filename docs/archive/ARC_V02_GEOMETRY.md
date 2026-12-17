> October 2026 proposal, retained for design context. See [verified status](../STATUS.md). Execution prompts omitted.

# Crown polygons: estimated true boundary, not a shape effect

## Why the present rectangles are weak
The existing detector saved bounding footprints around CHM treetop candidates. Every visible tree is drawn like a box, regardless of canopy geometry. Replacing each box with an octagonal `buffer` would improve appearance but create a false suggestion of crown measurements. Instead segment the canopy raster itself, with explicit limits and QA flags.

## Practical CHM approach
1. Read CHM as a masked array and affine transform in native meters (EPSG:32611). Valid canopy pixels: `isfinite`, not nodata, height above sensible threshold. Never interpolate arbitrary nodata into canopy.
2. Gaussian smooth with bounded sigma and propagate mask; set min height, min separation, max crown area/width, and region separation through CLI flags. Locate treetop markers from CHM local maxima. Initial markers may come from existing detector but verify raster-grid alignment.
3. Compute markers and segment with `skimage.segmentation.watershed(-smoothed_chm, markers, mask=canopy_mask)` or an equivalent proven method; control overgrowth by support footprint, local region limits, slope/depression, and min height.
4. Reject unreasonable areas, tiny fragments, nodata-adjacent clipping, merged trees. Preserve ambiguous flags and processing limitations. Crowns may touch; do not blindly buffer all polygons. No guarantee that a CHM watershed edge is botanical ground truth.
5. Polygonize labeled masks with `rasterio.features.shapes(labels.astype('int32'), mask=(labels>0), transform=chm_dataset.transform)`. Each feature is in raster CRS. If using windows, use `rasterio.windows.transform(window, dataset.transform)` and dedupe/merge overlap seams by crown seed id (or process full small CHM raster).
6. Clean polygons with Shapely `make_valid` if needed, `simplify(tolerance_m, preserve_topology=True)` in meter CRS, not geographic degrees. Simplification tolerance perhaps 0.25–0.75 m on sample (validate against native 0.1368 m pixel size). No magic hard-coded number of sides: allow irregular outlines, optionally 8–20 vertices for map simplification at lower zoom but preserve high-resolution raw polygon.
7. Compute meaningful projected measurements: `crown_area_m2 = polygon.area`, `equiv_crown_diameter_m = 2*sqrt(area/pi)`, actual boundary width from geometry bounds separately, `max_chm_height_m` from original CHM pixels for that region; mark them as estimates. Some trees will be over/undersegmented.
8. `rasterio.warp.transform_geom(crs, 'EPSG:4326', ...)` for GeoJSON display; preserve raw native geometries or reproduce projected area in meter CRS. MapLibre expects [longitude, latitude]. Test bounds against mission bbox.
9. Metadata per run `source_kind: CHM_GEOMETRIC_SEGMENTATION`, `engine: chm-watershed`, code Git revision, inputs hash/path, parameters, polygon_count, CRS, nodata policy, limitations, area errors and source license. Features include unique `tree_candidate_id`, `boundary_type: estimated_chm`, and `prediction_confidence: null` unless scientifically calibrated.

## RGB corroboration (not false fusion)
- DeepForest predicts RGB bounding boxes. Crop orthomosaic with known rasterio window transform. Run model on REAL orthomosaic RGB bands (check alpha/nodata first). Convert pixel boxes to geo geometry with window transform; use actual model confidences.
- Spatially associate an RGB box to CHM polygon by overlap/centroid distance in native metric CRS. Record match type and tolerance; do not equate box intersection alone with proven same tree. Show mismatch counts.
- Detectree2 or SAM guided segmentation can later provide independent RGB masks; make sure checkpoint weights are real and licensed and current environment supports package. This is optional and may be deferred if Python/CUDA/Detectron2 issues arise.

## QA acceptance samples
- A sample geometry type is Polygon or MultiPolygon; area positive; sample vertex counts not all exactly 5 (rectangle) or fixed 9 (fake octagon). In practice not all crown edges need >8 vertices if naturally simple.
- Polygon bounded within raster valid mask and mission geography, not giant spurious region. Any high tail of size distributions explicitly analyzed.
- Original 3657 bbox run kept intact; new polygon count NOT automatically expected to equal 3657.
- Run again deterministically for same parameters and compare counts/area within tolerance; properties and CRS consistent.
- Dataset generation uses true pixel masks; source CHM can estimate canopy structure but is not LiDAR validated just because it is a CHM.

Docs: https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_watershed.html ; https://rasterio.readthedocs.io/en/stable/api/rasterio.features.html
