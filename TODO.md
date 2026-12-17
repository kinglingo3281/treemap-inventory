# TreeMap work ledger

Checked items have a reproducible example or documented historical evidence at the stated scope. Unchecked items are planned. The [development arc](docs/ARC.md) sets the order. The [status record](docs/STATUS.md) explains the evidence. The [roadmap](docs/ROADMAP.md) defines the decision criteria.

## 1. Preserve the aerial baseline

- [x] Record the original 18.33 ha aerial mission, prepared orthomosaic, canopy and terrain layers, candidate run, reference plots and date mismatch.
- [x] Preserve catalog screening, staging, projected metre checks, local map service and separate GeoJSON routes.
- [x] Test bounded estimated crowns on generated terrain-height grids, including holes, window offsets and area round trips.
- [ ] Reproduce the original mission with authorized source files, current attribution, checksums and registered plot boundaries. Compare detector versions on identical inputs and report rejected features.
- [ ] Exercise each imagery, terrain, canopy, box, polygon and reference layer in a real browser. Verify project switching, run selection, legend, attribution, units and click evidence.
- [ ] Complete the [v0.2 aerial acceptance checks](docs/archive/ARC_V02_ACCEPTANCE.md). Evaluate independent RGB boxes and masks, tiling, seam reconciliation and disagreement examples. Inspect edge truncation before reporting area.

## 2. Reconstruct a flight and retain the FPV option

- [x] Recover a controlled two-row image mosaic, identify source frames for peaks and replay recorded preview quality events.
- [ ] Model an overlapping back-and-forth grid, turns, blur, exposure changes, camera angles, missing frames and terrain relief. Separate planned footprint, recorded path and valid reconstructed area.
- [ ] Ingest original photos or selected video keyframes with calibration and optional metadata. Run a bounded reconstruction with and without GPS. Preserve broken components and test held-out geometry.
- [ ] Produce an orthorectified map, surface, ground estimate, canopy heights and linked point cloud only where supported. Flag missing ground and unknown vertical references.
- [ ] Maintain selection between 2D, actual 3D, original image crops and earlier inspections. Support filters, measurement provenance, individual exports and change review.
- [ ] Replay clock offsets, feed loss, dropped frames, duplicate tracks, stale telemetry, footprints and bookmarks. Reconcile provisional observations against full-resolution originals.
- [ ] Later, evaluate a read-only Pi 5 and AI HAT ground receiver against desktop replay. Verify video interface, latency, power, field of view and failover. No aircraft control or hardware dependency.

## 3. Make the walking route independent

- [x] Inspect a known indexed sensor layout, reject incomplete inputs and distinguish camera metadata from synthetic pixels.
- [x] Exercise calibrated lens blending, relative pose, short pixel-only motion and a separate simplified scale and triangulation test.
- [ ] Keep the primary route to one person, one raised 360 camera and optional rough phone location. Simulate pole clearance, balance, head masking, seams, sway, lighting and obstruction. No manual offsets, RTK, fixed control network, flight or local GIS requirement.
- [ ] Test complete authorized native footage and file splits against recorded modes. Check exposure, timing drift, gyro axes, acceleration ranges, lens profiles, synchronization and motion distortion. Reject unsupported inputs.
- [ ] Combine image-derived pose and real sensor clocks. Withhold simulator positions, known scale, object locations and scoring data. Check loop closure, segment joins, low parallax, gravity and scale disagreement.
- [ ] Recover trunk masks, base and ground contact across viewpoints. Test poles, signs, young trees, adjacent stems and forks. Validate association after track breaks and across the two lenses.
- [ ] Report per-tree support, residuals, uncertainty and unknown fields. Validate height, diameter protocol, equivalent crown diameter and species evidence separately. Reserve risk, condition and treatment for appropriate professional review.

## 4. Prove the coverage advantage

- [x] Compare two paths around a simulated parked vehicle using known geometry and a return-distance budget.
- [ ] Infer side-specific blind zones from real views and reconstructed geometry. Keep unseen, uncertain, blocked and clear separate. Do not infer an empty block from zero detections.
- [ ] Constrain returns to permitted paths. Include access time and travel to reach the alternate viewpoint. Show the reason, anticipated gain, source frame and remaining unknowns.
- [ ] Compare a normal tablet survey, vehicle where available, one walk, targeted returns and an equal-distance unguided return. Score unique accepted records, hidden misses, false merges, duplicates, unnecessary travel and whole-workflow labour.
- [ ] Test a second site and operator with blinded references. Report visible and total recall separately, coverage, precision, tails of location error, rejection rates and failure examples.

## 5. Complete the field and office workflow

- [x] Preserve source-linked review, local assignment, a separate return package, second review, retry checks, inspection history and local exports.
- [ ] Configure customer, project, circuit or site, boundaries, layers, forms, eligible assets, required measurements, tolerances, roles and release criteria.
- [ ] Support offline crew packs, job priority and deadlines, reassignment, blocked access, photos, annotations, partial completion and evidence-based sign-off.
- [ ] Manage durable tree and stem IDs across merge, split, corrections, planting, removal, replacement and repeat inspections. Keep historical locations and asset changes reversible.
- [ ] Support work recommendations, approval, dispatch, quantity and time records, before/after evidence, rejected work, reopening and closure. Keep management decisions distinct from automated sightings.
- [ ] Audit samples independently. Report open coverage, backlog, revisions, acceptance and rejection reasons, productivity and exceptions by area and crew. Never reward duplicate detections.
- [ ] Test reviewed GIS import and export against a documented client schema including coordinates, CRS, units, nulls, attachment links, revisions, unsupported records and reconciliation reports.
- [ ] Verify real tenant isolation, authentication, offline conflicts, access revocation, resumable media transfer, redaction, retention, deletion, backups and restore. A tenant key in SQLite provides no security boundary.

## 6. Release and later options

- [ ] Pin repeatable environments, automate regression checks, test the installer, bundle offline map assets and verify keyboard, narrow-screen and reduced-motion behavior. Test interrupted jobs, damaged files, disk exhaustion and rollback.
- [ ] Benchmark CPU time, optional AMD acceleration, memory, storage, delivery time and cost per accepted asset. Keep a CPU path. Record all revisit and editing time.
- [ ] Confirm a buyer's required methods, anonymous example schema, field dictionary, QA rejection, baseline times and acceptance targets before claiming savings or direct compatibility.
- [ ] Consider cart, vehicle, ATV or rover capture only if a measured constraint justifies it. Evaluate community phone submissions, multi-angle proof, fraud and duplicate review, unknown trees, task incentives and disputes independently.
- [ ] Revisit equipment and controlled field validation only after the software gates and data permissions are documented. No hardware purchase is scheduled.

The [original studies](docs/archive/README.md) retain alternative approaches. They are context for decisions, not a second backlog.
