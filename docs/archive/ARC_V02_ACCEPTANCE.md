> October 2026 proposal, retained for design context. See [verified status](../STATUS.md). Execution prompts omitted.

# v0.2 acceptance gates, independent proof required

Gate A — CHM polygon reality:
- New `scripts/segment_chm_crowns.py` (or equivalent) runs on real 000234 CHM with bounded mode, logs params and runtime.
- Saved GeoJSON has >= 1 actual valid irregular polygon geometry and positive metric area; polygon generator uses raster segmentation, not cosmetic buffer/preset vertices; tests reject box/octagon substitution as method; preserve original bbox layer.
- API returns new output with coherent CRS/properties; original `/api/projects/000234/runs` and existing exports still function. Count need not match v0.1.

Gate B — independent RGB model:
- DeepForest or documented equivalent real pretrained RGB detector initialized with verifiable model ID, and at least one bounded ortho chip *actually inferred*. Save nonempty outputs only if model produces hits; if no detections, preserve raw zero results and confidence/settings (a genuine zero is not a failure to run).
- Detector runs separate from CHM geometry pipeline; pixel-geo transform test and real-chip provenance. No claim boxes are RGB instance masks. Model installation failure must be explicit B = BLOCKED, not PASS.

Gate C — UI inspected:
- Current local application remains reachable at `http://127.0.0.1:8001/`. Has usable source/layer toggles, new irregular CHM polygon layer, click inspector with relevant measurements/provenance, separate RGB detections when available, historical reference caveat, export and loading/error states.
- If React+Vite+Motion implemented, `npm run build` passes, built files actually served via port 8001, and screenshot or browser-interaction test performed if browser available. If no browser automation, state UI visual QA unverified even if DOM/HTTP tests pass.

Gate D — regression and handoff:
- GeoJSON test counts/types/validity/CRS; no stale hardcoded runs and no fabricated metrics. Existing orthomosaic/CHM/DTM tile HTTP 200, older runs and ground stem routes HTTP 200.
- Document output locations and actual tests in docs/ARC_V02_STATUS.md, `scripts/serve_backend.sh` still starts app, guide local user to URL. Verify no huge redo downloads or cleanup of existing assets.
