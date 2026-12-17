> Historical design notes from October 2026. For current capabilities and data restrictions see [README](../README.md) and [data handling](DATA.md).

# Data interfaces and provenance contract

Use Pydantic/TypeScript-generated types where possible, and GeoJSON FeatureCollections for map geometry.

`Project`: id, label, actual mission_id/plot_ids, source_url(s), catalog_version, attribution, license, withheld, capture_date, surveyed_date, CRS, bounds_wgs84, local_asset_paths, run_history, quality_flags. Never store fabricated mission IDs for a demo.

`Detection`: tree_id (stable within a run), geometry_wgs84 (point/box polygon with accurate geometry label), geometry_projected if useful, projected_crs, source='model'|'geometric'|'ofo_baseline', model_id, model_revision, model_score (nullable), height_m (nullable), height_method (nullable), height_source_id, crown_bbox_width_m (nullable), crown_polygon_area_m2 (nullable only when actual polygon mask), species=null unless proven, health=null unless proven, quality_flags, run_id. Return explicit nulls not invented numbers.

`GroundTree`: ground_tree_id, position_wgs84, species if field-measured, stem measurements if present, plot_id, survey scope, survey date, source='field_reference', registration_status; no model confidence.

`Run`: run_id, mode, started_at, finished_at, status, input_files & SHA where available, exact commands/options, versions, output_files, exit_codes, warnings, logs. No run marked succeeded if its output is missing.

`Validation`: plot IDs, eligible stem/canopy criteria, imagery/field date and method, alignment method/offset/uncertainty, distance threshold, matched_count, unmatched_prediction_count, unmatched_reference_count, recall/precision only if scientifically defensible, and caveats. With no confirmed registration, show pending/uncalibrated rather than accuracy percentages.

Required filename organization:
```
data/raw/ofo/<mission-id>/...         # originals immutable; gitignored
 data/raw/ofo/catalog/...              # GPKGs immutable; gitignored
 data/derived/<project-id>/<run-id>/...  # crop, GeoJSON, logs, metadata
 data/cache/...                         # model weights/raster overviews; gitignored
```

Validation tests: known CRS fixture roundtrip with pyproj, raster bbox/transform fixture, data license metadata preserved, CHM nodata does not become height 0, predicted features retain method/model/source, ground and model layers never merged silently, API returns real output under project ID, exports and UI match backing files.
