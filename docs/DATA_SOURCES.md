> Historical design notes from October 2026. For current capabilities and data restrictions see [README](../README.md) and [data handling](DATA.md).

# Real datasets and documented model sources — checked 2026-10-01

## Verified OFO catalog v2 (2026-09-13)
https://zenodo.org/records/22731179

Official small GeoPackages in the Zenodo record:
- `ofo_drone-missions_metadata.gpkg` (mission polygons and license metadata; ~0.93 MB on site)
- `ofo_ground-reference_plots.gpkg` (ground plot metadata and polygons; ~0.42 MB)
- `ofo_ground-reference_trees.gpkg` (field tree records/positions; ~10.3 MB)

Use Zenodo record REST API `https://zenodo.org/api/records/22731179` to discover current download file `links` and verify checksums, instead of making up direct URLs. Prefer downloader with `requests.Session`, timeouts, retries max 3, content length/hash checks, and atomic temp file rename. Read the metadata descriptions / field definitions before querying assumed ID column names.

Official public assets are stored under `https://js2.jetstream-cloud.org:8001/` in bucket `ofo-public`. A published orthomosaic template is `https://js2.jetstream-cloud.org:8001/ofo-public/drone/missions_03/<mission-id>/photogrammetry_03/full/<mission-id>_ortho-dsm-ptcloud.tif` but **asset filename variants exist**, and URL paths on older missions can differ. Confirm availability by HEAD / range GET or mission page before downloading. CHM generally `<id>_chm-mesh.tif` or `<id>_chm-ptcloud.tif`, DTM `<id>_dtm-ptcloud.tif`. Do not assume every product exists for every mission. Mission page example (not guaranteed best for matching): https://openforestobservatory.org/data/drone/mission-details/000152/

Catalog documentation: https://openforestobservatory.org/data/ and https://openforestobservatory.org/workflows/tree-detection/

**Critical rights and matching caveats:** per-mission and per-plot Creative Commons terms differ (some NC/SA), contributor attribution + OFO discovery acknowledgement required; check plot and mission `withheld_from_training`; some ~20% held out for evaluation; drone missions not 1:1 with ground plots; ground trees may be offset ~10m and require co-registration, plus varying protocols and tree size thresholds. For initial proof, don't train any ML model; record any embargo/withheld status and avoid commercial re-use unless compatible.

### Mission selection algorithm
- Read official metadata Geopackages and inspect real schemas before referring to any column.
- Filter true nadir/over-canopy imagery missions, avoid oblique-only missions.
- Spatially intersect mission footprint(s) with ground plots using common CRS; inspect intersection area, plot size, mission/plot dates, license, asset availability and raster size. Choose a modestly sized trial area and report mission+plot ID selection.
- Prefer datasets with ortho + CHM, actual field attributes, and permission to use; if the best matched imagery is huge, fetch raster windows / crop; do not pull hundreds of GB.
- Preserve original file path, names and license in manifest. Treat published OFO tree detections as external baseline if used.

## Models
- DeepForest current prediction docs: https://deepforest.readthedocs.io/en/latest/user_guide/16_prediction.html . Current documented code loads `model = main.deepforest(); model.load_model(model_name="weecology/deepforest-tree", revision="main")` and runs `predict_image` on small imagery / `predict_tile` on large raster. Probe actual installed version/API, and pin exact working versions and model revision. Returns approximate boxes, NOT delineated crown polygons/species.
- OFO tree-detection framework: https://github.com/open-forest-observatory/tree-detection-framework — useful examples and modular framework; supports DeepForest, Detectree2, SAM, geometric CHM tree segmentation but evolving and has heavyweight deps. Reuse inspiration or vetted functions, do not force full install into critical path.
- Detectree2: https://github.com/Tree-Delineation-Deep-Learning/detectree2 ; polygon segmentation, Detectron2 version/dependency overhead and tropical training domain; an optional later experiment.
- NEON: https://www.neonscience.org/resources/learning-hub/tutorials/refl-classification-pyxarray . Hyperspectral species methods need compatible spectral imagery and representative evaluation; do not present it as an off-the-shelf universal RGB species classifier.

## Mapping and photogrammetry
- MapLibre GL JS: https://maplibre.org/maplibre-gl-js/docs/examples/add-a-raster-tile-source/ (map raster tiles and GeoJSON vectors).
- WebODM Linux via Docker: https://docs.webodm.org/installation/ ; recommended 100 GB disk + 16 GB RAM for meaningful photo processing, requirements scale sharply with number of images. Try as optional sidecar, never block the first map proof.
- OpenDroneMap outputs: https://docs.opendronemap.org/outputs/ ; ortho and optional DTM/DSM (flags required).
- Google Maps' imagery tiles are **not** to be batch downloaded/analyzed: https://developers.google.com/maps/documentation/tile/policies ; use licensed official OFO imagery for AI and map overlay.

## Provenance manifest should capture
`catalog_version`, `mission_id`, `plot_ids`, source URLs, download timestamp, file sizes/checksums, original CRS, plot and mission acquisition dates, imagery GSD, band order, ground reference survey method/scope, withheld flag, contributors/attributions/licenses, model ID/revision, processing code git revision, computed outputs with uncertainty and whether sample is held out.
