> October 2026 proposal, retained for design context. See [verified status](../STATUS.md). Execution prompts omitted.

# v0.2 scope and order: reuse existing proof, grow actual capability

## Existing facts (verify independently)
- Mission OFO 000234: 2023 Phantom 4 RTK orthomosaic `data/derived/rasters/000234_ortho.tif` (~646 MB), CHM + DTM georeferenced native EPSG:32611. Original mission 18.33 ha near lat 38.178, lon -119.9986.
- CHM local-max prior output approx. 3657 canopy-top region bounding boxes, **not crown polygons or stem position**. File resembles `data/derived/detections/000234_chm-localmax_*.geojson`. Original generator `scripts/detect_chm.py`.
- Existing FastAPI `http://127.0.0.1:8001/` serves single-file MapLibre UI and raster/metadata/detection/ground reference routes. No separate Vite endpoint. Keep it working.
- Ground reference 6318 stems from 2007–08, imagery 2023: no credible current precision/recall claim without registration+age adjustment.

## Required (A) real CHM crown geometry
- Create a new separate `scripts/segment_chm_crowns.py` or clearly named equivalent with CLI flags and bounded crop mode.
- Derive markers from detected peaks on CHM; segment canopy-height surface using marker-controlled watershed or another REAL boundary segmentation, with masking, constraints, and noise rejection. See ARC_V02_GEOMETRY.md.
- Produce unique georeferenced WGS84 Polygon/MultiPolygon GeoJSON, not `box(...).buffer()` masks. Include measured `crown_area_m2`, `equiv_crown_diameter_m`, `max_chm_height_m`, method, provenance, and QA fields.
- Support original box layer and new polygon layer side by side. JSON endpoint + a UI toggle. Test shape validity, output count, sample feature, geometry + projected areas on a bounded chip and whole mission if feasible.

## Required (B) independent RGB detection
- Prefer isolated model env / controlled packages. DeepForest pretrained (official docs https://deepforest.readthedocs.io/en/stable/getting_started/intro_tutorials/03_use_pretrained_model.html; exact version verify on host): pretrained RGB model returns boxes, not polygon masks. Download weights only after size/resource check, run CPU bounded chip first, with cache and real model metadata.
- Georeference pixel coords from correctly cropped raster window using rasterio window transform, export separate run with engine/model/revision/device/tile transform/score. Tiled inference optional once one chip passes; de-duplicate overlapping chip hits via spatial NMS. Never infer a species from an object detector.
- Optional polygon refinements: Detectree2 Mask R-CNN pretrained model garden (https://github.com/PatBall1/detectree2); possible Detectron2/PyTorch dependency pain, give ~10 min focused attempts then fallback to geometric segmenter. Never claim segmentation success from detection boxes alone.
- Cross-match RGB boxes and CHM polygons with explicit spatial overlap and `matched/unmatched`; don't automatically add box-count to polygon-count. Keep source-specific engine outputs and provenance; no made-up detection confidence for CHM peaks.

## Required (C) materially improved UI
- Current backend at 8001 must remain fully usable. Prefer a React+TS+Vite frontend and npm `motion` for app chrome/panels and MapLibre GL JS for rendering spatial features. Keep geographic layers in the map renderer rather than one React DOM node per crown. Motion docs: https://motion.dev/docs/react-installation, import `motion` from `motion/react`.
- Visual quality: premium field-research dashboard; dark graphite/evergreen surfaces, clean typography, restrained amber/lime map accents, coherent spacings, tree selection inspector, overview stats, provenance badges and real states. See ARC_V02_UI.md.
- Create production build served at backend root `http://127.0.0.1:8001/` (or preserve static UI as fallback if migration breaks); if dev mode uses port 5173, configure API/tile proxy or direct origin correctly. No CORS regressions, no blocking startup with an empty Vite shell.
- Add one-click switching boxes / CHM polygons / RGB detections / field reference / CHM heatmap / DTM; ensure legend matches exactly the visible layer. Selection inspector shows source and measured vs derived values and absent species/health as "not analyzed".
- Motion applies to view/inspector transitions and controls, **NOT to thousands of polygons**. Reduced-motion media preferences, contrast, keyboard and responsive layout essential.

## Required (D) live validation/handoff
- Scripts tests for polygon validity/nonempty sample + geotransforms, representative API GeoJSON, map layer route, npm build, backend serving built assets, interactive click layer (browser-driven if browser runtime installed; otherwise honest manual-visual limitation). Preserve old v0.1 endpoints and data.
- Check new features produce nonzero, data-derived geometries and do not hide behind demo fixtures. State "polygon estimate", not ground-truth crown mask. Provide side-by-side screenshots ONLY if actually captured.

## Optional if all required gates ready
- Small image ingest / raw drone photo validation and OpenDroneMap NodeODM job scaffold (not a fake stitched orthomosaic). No expensive reconstruction run that endangers completed gates.
- Initial user polygons corrections and data export; threshold/filter sliders with independent rerun semantics.

## Explicit anti-patterns
- No octagons drawn around an old bounding box and labeled "crown segmentation".
- No pretending DeepForest outputs polygons (it returns rectangles).
- No arbitrary species or tree-health labels, no retroactive confidence calibration of CHM.
- No comparing tree-top coordinates to 15-year-old stem inventory as exact 2023 truth.
- No re-downloading source imagery, re-initializing Git, deleting v0.1 run or dragging in huge optional models on CPU before the core works.
- No claim that `curl /api/health` proves frontend map physically renders.
