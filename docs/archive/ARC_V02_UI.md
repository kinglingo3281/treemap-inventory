> October 2026 proposal, retained for design context. See [verified status](../STATUS.md). Execution prompts omitted.

# Interface specification: forest geospatial workstation, not generic dashboard

## Visual target
A modern field-analysis tool on one fullscreen map canvas. Calm graphite/evergreen chrome with readable off-white text, muted labels, controlled chart green/amber/sky overlays. Styled like professional GIS + product design, NOT video-game neon, no giant generic cards covering the map. Cohesive typography and responsive spacing, accessible contrast. Minimal high-signal stats.

## Hierarchy
- Fixed or flexible slim top app bar: project selector mission 000234, processing status, export, data attribution, dataset year.
- Desktop left side: map Layers tab, Analyze tab, Data/Run history tab. Keep map visible (~70%+ width on 1440 desktop). All layers have toggles, counts, legends, visibility state, processing state. Selected run reveals exact engine, params and timestamps.
- Right inspector drawer appears upon selection and updates without losing map camera. Big tree candidate ID, source badge CHM polygon or DeepForest box, min/max/estimated height, crown area, equivalent diameter, model confidence only if available; lat/lon copy; "not analyzed" for species & health; evidence summary and export single selected geometry.
- Bottom: collapsible / unobtrusive legend, scale bar, imagery credit, map zoom scale and coordinates. Run history with success/errors when in Analyze.
- Sidebar quick filter: source CHM crown polygons / CHM boxes / RGB DeepForest / historical reference trees, height threshold, display confidence when available, show/hide unpaired candidates, no silent mixing of source counts.
- Add tree count comparison CHM polygon candidates vs RGB boxes vs registered historical stems (historical caveat). Avoid "precision 95%" claims.

## Motion and performance
- Prefer React 18.2+, TypeScript Vite. npm install motion (NOT generic `framer`), import `{ motion, AnimatePresence } from 'motion/react'`. Use small spring entry/exit for inspector, sidebar tab transitions, subtle hover on controls and toasts. Respect prefers-reduced-motion. Use CSS transitions for basic non-layout effects.
- **Do not** animate thousands of tree polygons as React components. MapLibre GeoJSON sources and fill/line/circle layers must render trees on GPU. Update layer paint expression for selected/hovered, avoid re-loading giant GeoJSON on every hover. Progressive loading if needed.
- Prioritize map load speed, tile caching and debounced events. Do not constantly reset map camera when React state changes. Show skeleton while raster loading and clear error on missing tile/image without app crash.
- Deliberate animation (120–240 ms) with ease, not endless background motion; disabled where reduce-motion set. Sidebar and inspector animation should not cause map-size misalignment; call `map.resize()` after layout transition completes.

## Integration requirement
- Keep FastAPI port 8001 serving `/api/*`, `/tiles/*` unchanged.
- Preferred: `frontend/app` Vite project, `npm run build`, backend serves `frontend/app/dist/index.html` and hashed assets on `http://127.0.0.1:8001/`. Test each route and asset. Development Vite port 5173 optional with correct proxy; README must say which one is live.
- If new React migration cannot land within bounded attempts, continue improving current single-file MapLibre UI using Motion's vanilla JS package when appropriate, but **clearly document React migration as incomplete**. Avoid leaving a broken app in pursuit of design polish.
- The previous app as a Git commit or backup must remain reproducible.

## Visual QA
1. At mission center: imagery visible, actual CHM polygons fill/outline visible and irregular, visible tree count accurate for source.
2. Hide/reveal CHM polygons vs old boxes, map camera stays stable.
3. Click polygon; inspector displays distinct id + projected measured area and height. Click away closes or unselects clearly.
4. Toggle RGB detections and field points without freezing / misleading visual overlap.
5. Resize narrow viewport; sidebar accessible, mobile tap targets, no cut-off controls.
6. Check keyboard navigation, reduced motion and minimum text contrast.
7. Capture actual browser screenshots ONLY if rendered in Chrome/Chromium/Playwright; don't fabricate UI screenshot. Fallback manually requested screenshot if no browser tools.

References: https://motion.dev/docs/react-installation and https://motion.dev/docs/react .
