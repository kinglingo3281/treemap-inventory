# From a measured walk to camera-assisted inventory

The October prototype established a canopy workflow. The present branch adds a field measurement baseline. The following work remains open.

| Priority | Engineering question | Evidence needed |
| --- | --- | --- |
| 1 | Can two passes be reconciled without collapsing adjacent stems? | Persist pass IDs, record reviewed pairs and unresolved routes, test against independently inventoried blocks |
| 2 | Can a person walking with an ordinary camera reduce tape measurements? | Calibrate time, camera and motion sensors. Track a trunk across multiple frames. Compare local positions with measured offsets. Keep footage local and redact incidental identifiers before any approved export |
| 3 | Can a short walk stay aligned without continuous RTK? | Compare visual-inertial tracking with sparse control and independent check points. Break runs on tracking loss, drift or missing scale. Fall back to local-only output |
| 4 | Can a second viewpoint recover missing trunks? | Compare a vehicle pass, a sidewalk pass and their union. Test a pushcart before investigating a ground robot. Measure accepted records per crew-hour |
| 5 | Can the results be handed off cleanly? | Obtain an approved dummy schema. Validate required fields, stable identifiers, coordinate transformations, null values and round-trip imports with a GIS reviewer |

The capture device is interchangeable. Raw overlapping photos, video reconstruction, independent species suggestions and crown-to-stem reconciliation remain research tasks. Keep diameter at breast height, condition, risk and work recommendations under professional review. Avoid attaching a crown to a stem solely because it is the nearest point.
