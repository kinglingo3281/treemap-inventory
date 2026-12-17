# Interface studies

These are the original design concepts. The sample counts, classifications, maps, aircraft indicators and buttons are illustrative. None are screenshots of the running product. The existing clients are the [aerial map](../frontend/index.html) and [offline evidence desk](../frontend/review.html).

## Forest inventory and inspection

![Concept of a map with crown overlays, tree inspector and layers](concepts/inventory.png)

Keep the map as the workspace. The layer list separates the orthophoto, elevation, canopy height, canopy estimates, independent RGB results, stems and prior inspections. A selection should open source views, dates, units, measurement method, uncertainty, edits and missing attributes. A 2D to 3D switch should keep the same asset selected. A height surface is distinct from a reconstructed point cloud. The selected tree needs a local cross-section, ground reference and original views before a measurement can be accepted.

## Live mapping and camera view

![Concept of the survey footprint and an adjacent live drone view](concepts/live.png)

Preserve the side-by-side layout. Selecting a provisional outline should seek to the relevant original frame after recording. Operator controls should hide stale telemetry, show feed age and mark missing samples. Keep live suggestions visually distinct from accepted inventory. Never imply a position fix or a current frame when the link is lost.

## Coverage and pass review

![Concept of flight lines over coverage shading with a survey inspector](concepts/coverage.png)

The planned flight line, recorded path, predicted camera footprint and usable reconstructed coverage are four different layers. Provide separate legends and filters for missed strips, weak texture, motion blur, excessive overlap, occlusion and registration failure. A progress bar should name its denominator. Show an unknown state when the target boundary or pose is missing.

## Ground review and handoff

Reuse the inspector for street work. Pair the route and selected stem with two or three separated viewpoints, an optional lens crop and the reason for uncertainty. Mark side of street, gaps and proposed returns. Let the reviewer move from a return task back to the original evidence. The first mobile layout should show the selected record and action above secondary metrics.

Verify keyboard navigation, contrast, reduced motion, narrow screens, stable map position, error and empty states, offline asset availability and source attribution. Use a map layer for thousands of candidates. Keep small UI transitions independent of geographic rendering. See the [original interaction checks](archive/ARC_V02_UI.md).
