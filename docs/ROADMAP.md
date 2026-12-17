# TreeMap software roadmap

[Development sequence](ARC.md) · [Task checklist](../TODO.md) · [Tested behavior](STATUS.md)

The core question is how many missed trees a reviewer can recover per extra minute of work. Measure unique accepted assets, total review time, false alarms and revisits together. Every stage below can start with generated or authorised recorded data.

## Work that precedes any equipment decision

The original drone application and the street workflow share evidence management. Work through the following software stages with generated or authorized recorded inputs. The walking path is the first new capture priority. Keep the original map and raster CLI usable at every stage.

| Aerial and shared work | Deliverable | Acceptance evidence |
|---|---|---|
| Preserve the prepared-raster path | Independent reproduction manifest, small licensed raster fixture, service and viewer regression suite | Test projection, nodata, alpha, tile edges, bounds, map clicks, run switching and reference separation. Compare v1 and v2 explicitly |
| Crown geometry and RGB | Marker-based masks, polygonization, independent image detector and disagreement layer | Pass the [v0.2 criteria](archive/ARC_V02_ACCEPTANCE.md) on actual raster inputs. Include zero detections and attribution |
| Raw photos and video | Quality filtering, feature correspondences, pose graph, reconstruction worker and original-frame references | Restore a known surface and camera path from images. Repeat without GPS. Detect deliberate gaps and disconnected strips |
| 2D and 3D inspection | Linked original views, overhead map, height surface, point cloud and selected asset history | Preserve selected IDs across views. Disable absent layers and metric tools when scale is unknown |
| FPV observation | Replay timing, coverage, provisional tracks and reconciliation to the final product | Test link loss and stale telemetry. Reproduce the desktop result without the observer |
| Unified inventory | Explicit association proposals, durable IDs and evidence-preserving review | Resolve a shared crown, forked tree, leaning trunk, missing side and replacement planting. Keep unresolved cases visible |

The [aerial guide](../aerial/README.md), [FPV design](FPV.md), [operations specification](OPERATIONS.md) and [historical design archive](archive/README.md) contain the detailed criteria. A production candidate also needs repeatable builds, offline deployment, data recovery and browser verification. The following table describes engineering dependencies. It does not imply any of these stages is complete.

## Walking and operational engineering

| Stage | Build | Evidence needed to advance |
|---|---|---|
| 1. Optical model | Extend the single synthetic lens to a rigid pair with calibrated overlap, lens distortion and clock offsets | Round-trip projection, seam duplicate checks and unknown-profile rejection across multiple generated rigs |
| 2. Visual motion | Extract and match features directly from frames. Chain two-view estimates, optimize a common trajectory and check loop closure | Hide the pose sidecar from the solver. Score path shape on unseen turns, repeated textures, moving vehicles, blur and tracking loss. Reject missing parallax |
| 3. Scale | Align exposure and inertial clocks. Estimate rotation, gravity, bias and scale in windows | Inject resets, drift and constant speed. Unobservable runs must return no metric output. Report scale error before any truth alignment |
| 4. Recognition | Compare stem masks and base observations with the current vertical-band baseline | Blind negatives with signs, poles, fences and the indoor panorama. Score forks, adjacent stems and repeats separately |
| 5. Coverage | Build per-side visibility intervals using scene depth and viewing directions. Suggest return segments | Simulate parked vehicles and permanent obstructions. Compare with a second pass of equal length. Measure missed gaps and avoidable return distance |
| 6. Inventory | Persistent IDs, duplicate adjudication, merge and split history, validated attributes and evidence links | A repeated walk must retain asset identity. Two adjacent trees must remain distinct. Removal and replanting must preserve prior records |
| 7. Field operations | Inspection forms, assignments, offline edits, return evidence, QA, permissions and progress summaries | Test two conflicting offline edits, reassignment, failed uploads, replayed events, rejection, reopening and recovery from backup |
| 8. Delivery | Local metric layers, separately verified GIS transforms, GeoPackage interchange and client field mappings | Round-trip IDs, CRS, units, nulls and evidence. Withhold unsupported dimensions and unverified geographic output |
| 9. Release engineering | Versioned jobs, resumable processing, logging without private records, deletion and retention, dependency locks, CI, installer and resource benchmarks | Reproducible clean installs, malformed input tests, interrupted jobs, disk exhaustion, large routes, accessibility and browser checks |

## Limits of the current experiments

The image motion baseline now finds matches and chains relative poses on a small textured point scene. The review panorama can blend a supplied synchronized pair. Neither component establishes an X5 calibration or a real-world trajectory. The synthetic inventory demo still consumes a supplied trajectory. The next integration test must replace that trajectory with recovered poses and validate scale on an unseen walk. The local journal and GIS package still need authenticated sync and a client round trip. Use held-out environments and fixed evaluation rules before changing thresholds. A similarity fit may score shape, never scale. A single camera position cannot see through an opaque obstruction.

The existing aerial branch of the software can supply separate canopy context. Keep it optional. The ground workflow must operate without an aerial layer, mandatory GPS, RTK, surveyed markers, internet or regional datasets.

## Later independent validation

Software readiness and field evidence are separate milestones. Equipment decisions are outside the current development cycle. Only independent observations can validate physical performance. No proposed threshold below is a customer guarantee.

## Validation and stop rules

These are proposed engineering decisions. They are neither published performance claims nor universal municipal standards. Freeze definitions before collecting held-out data.

| Gate | Test | Decision |
|---|---|---|
| G0 · input | Replay intact and interrupted native camera recordings. Compare both lens streams, calibration, motion and exposure clocks | Report missing evidence and reject unsupported layouts before measurement |
| G1 · geometry | Reconstruct an authorised 50–100 m loop, independently repeat it. Validate inter-object distances on 10 or more withheld pairs. Include slopes and close pairs later. | Target ≥95% tracked survey length, median absolute relative distance error ≤3% and p95 ≤8%. Report rejected sections. No scale-dependent output if unsuccessful. |
| G2 · inventory | First 30–50 visible stems, then at least 150 eligible trees across open, parked-car and canopy/building blocks. Include completely hidden trees, saplings, poles and forks. | Target ≥90% recall on visible trees, ≥95% precision and ≤3% duplicate records. Report all-tree recall separately. If accuracy disappoints, isolate coverage, recognition and association failures. |
| G3 · differentiation | Compare normal tablet workflow, one walking pass, and walk plus targeted recapture. If available, add the contractor's vehicle capture on the same blocks. | Target recovery of at least half the recoverable misses with ≤25% of initial route length repeated. Compare against an equal-length unguided return. Price the extra review time. |
| G4 · geographic fitness | Check mapped positions against independent known locations of substantially better accuracy. Report median, p95, maximum, number unmapped, coverage and the actual proportion inside client tolerance. | No verified location claim without independent reference. If the client specifies collecting with particular equipment, output accuracy alone cannot qualify the method. |
| G5 · diameter | Blindly measure at least 50 regular stems spanning size, distance and lighting. Compare to independent diameter tapes using the same protocol. | Initial target median absolute error ≤3 cm and p90 ≤6 cm on at least 70% of eligible ordinary stems. Publish rejection rate and size-stratified errors. Keep failed dimensions blank. |
| G6 · operations | Repeat at a different site with a different operator and a blinded reference census. Test the actual GIS round trip. | All client quality criteria must hold and end-to-end person-minutes per accepted tree should fall ≥25% including setup, inspection, revisits and editing. Benchmark compute cost and delivery time separately. |

**Validation stays independent.** The independent crew or reviewer can measure validation distances and sample diameters after capture. Keep those values out of the reconstruction. Never align a test to the same tree positions used to score it. A repeat walk measures repeatability, not absolute accuracy. Report uncertainty around small samples. Even zero misses in 100 independent trees leaves a roughly 3% one-sided upper bound on the miss rate at 95% confidence. Trees on one block can share errors. Repeat across blocks and seasons before making broad claims.

**Counting rules.** A matched candidate is a single reviewed tree assigned to one eligible reference. Additional matches are duplicates and false positives. Unmatched references are misses. Report visible recall and total recall, each with its denominator. Precision is matched unique trees divided by all proposed tree records. Log uncertain objects separately and score all candidates before correction, then the accepted layer. For coverage, compare flagged intervals with a blind review of independently labelled occlusions. Report both missed blind zones and unnecessary revisit distance.

