# Walking inventory engineering plan

Success means a reviewer can open the evidence for each proposed stem, distinguish repeated views from neighbouring trees and request a short second pass where coverage is weak. Aerial data can supplement a project when available. The Pi and accelerator belong to a possible live aerial viewer. Neither is required for street capture.

## Before rental

1. Keep replay and the negative controls green. Extend the simulator to a rotating rig with distortion, realistic pitch, clock offsets, two adjacent stems, poles and a moving obstruction. Remove the pose sidecar from the visual solver and retain it as independent scoring truth.
2. Implement intrinsic and relative lens calibration loading with explicit unsupported profiles. Project native pixels to unit rays and perspective tiles with a validity mask. Test round trips, overlap and seam duplicates. Keep each set of simultaneous views at a single rig pose with fixed lens extrinsics.
3. Estimate a trajectory locally using feature correspondences, outlier rejection and rig bundle adjustment. Test a CPU reconstruction baseline first. Mask the wearer and moving objects. Report lost segments, reprojection residuals and return-loop drift. Reject poor parallax. Compare the recovered path against held-out synthetic poses after a single similarity alignment. Do not use that alignment to estimate operating scale.
4. Solve device clock offset, rotation into the inertial frame, gravity, bias and scale over windows with varied motion. Reject weak excitation, inconsistent windows or clock jumps. Use the original exposure times. Missing information must leave the reconstruction in arbitrary units.
5. Seek an authorised untrimmed X5 outdoor clip with accessible calibration and sensor data. Run the same checks on both lenses. If no sample can be obtained, a short loan or rental for data acquisition alone is the remaining hardware experiment. Defer a multi-day mapping rental.

## After real pose recovery

Replace preview bands with stem masks and base observations. Associate across frames using bearing, appearance and projected geometry. Keep ambiguous neighbours separate. Build a per-side visibility record from multiple viewpoints, distinguishing blocked, uncertain and unseen. Compare predicted gaps to reviewer labels and recommend only the shortest useful permitted return segments.

Store session, segment, lens, exposure time, source frame, track, reviewed tree ID, reason, confidence and coordinate frame separately. Keep unscaled, local metric and verified geographic layers distinct. No required base map or RTK. A phone trace can suggest a rough route. Withhold absolute output if independent validation is unavailable. Test GeoPackage and client GIS round trips with synthetic IDs before handling client records. Leave diameter, species, condition and risk blank until individually justified.

## Validation and stop rules

These are proposed engineering decisions. They are neither published performance claims nor universal municipal standards. Freeze definitions before collecting held-out data.

| Gate | Test | Decision |
|---|---|---|
| G0 · camera | One original 60-second recording plus a longer recording with a file boundary. Test both modes, a stationary opening, sideways motion, turn and return. | Decode both lenses, calibrations, time-aligned motion and exposures. Verify time-varying GPS separately. If unavailable, fix ingestion before a long rental or field day. |
| G1 · geometry | Reconstruct an authorised 50–100 m loop, independently repeat it. Validate inter-object distances on 10 or more withheld pairs. Include slopes and close pairs later. | Target ≥95% tracked survey length, median absolute relative distance error ≤3% and p95 ≤8%. Report rejected sections. No scale-dependent output if unsuccessful. |
| G2 · inventory | First 30–50 visible stems, then at least 150 eligible trees across open, parked-car and canopy/building blocks. Include completely hidden trees, saplings, poles and forks. | Target ≥90% recall on visible trees, ≥95% precision and ≤3% duplicate records. Report all-tree recall separately. If accuracy disappoints, isolate coverage, recognition and association failures. |
| G3 · differentiation | Compare normal tablet workflow, one walking pass, and walk plus targeted recapture. If available, add the contractor's vehicle capture on the same blocks. | Target recovery of at least half the recoverable misses with ≤25% of initial route length repeated. Compare against an equal-length unguided return. Price the extra review time. |
| G4 · geographic fitness | Check mapped positions against independent known locations of substantially better accuracy. Report median, p95, maximum, number unmapped, coverage and the actual proportion inside client tolerance. | No verified location claim without independent reference. If the client specifies collecting with particular equipment, output accuracy alone cannot qualify the method. |
| G5 · diameter | Blindly measure at least 50 regular stems spanning size, distance and lighting. Compare to independent diameter tapes using the same protocol. | Initial target median absolute error ≤3 cm and p90 ≤6 cm on at least 70% of eligible ordinary stems. Publish rejection rate and size-stratified errors. Keep failed dimensions blank. |
| G6 · operations | Repeat at a different site with a different operator and a blinded reference census. Test the actual GIS round trip. | All client quality criteria must hold and end-to-end person-minutes per accepted tree should fall ≥25% including setup, inspection, revisits and editing. Benchmark compute cost and delivery time separately. |

**No markers in production.** The independent crew or reviewer can measure validation distances and sample diameters after capture. Keep those values out of the reconstruction. Never align a test to the same tree positions used to score it. A repeat walk measures repeatability, not absolute accuracy. Report uncertainty around small samples. Even zero misses in 100 independent trees leaves a roughly 3% one-sided upper bound on the miss rate at 95% confidence. Trees on one block can share errors. Repeat across blocks and seasons before making broad claims.

**Counting rules.** A matched candidate is a single reviewed tree assigned to one eligible reference. Additional matches are duplicates and false positives. Unmatched references are misses. Report visible recall and total recall, each with its denominator. Precision is matched unique trees divided by all proposed tree records. Log uncertain objects separately and score all candidates before correction, then the accepted layer. For coverage, compare flagged intervals with a blind review of independently labelled occlusions. Report both missed blind zones and unnecessary revisit distance.

