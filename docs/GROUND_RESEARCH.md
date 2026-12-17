# TreeMap | Ground inventory feasibility and decision plan

> Research record from December 16, 2026. Product and engineering excerpts. Purchasing, scheduling and application material omitted. This predates the current implementation. Use the [software roadmap](ROADMAP.md) and [status](STATUS.md) for current decisions.

**Decision.** Proceed with one capture route and a bounded feasibility trial. Build a draft inventory from an uninterrupted pedestrian pass. Present photographed stem candidates, approximate locations where justified, and short segments that need another look. The most valuable first customer is a contractor inventorying streets with poor vehicle visibility. Obtain an example client schema and agree on acceptance criteria before expanding into operations software.

**What remains unknown.** No complete original X5 street walk with known tree locations and diameters was available for processing. No absolute accuracy, street-level recall, production throughput, customer demand or labour savings have been demonstrated. The lab work below narrows the uncertainty. Do not buy equipment, quote an accuracy guarantee or represent the street system as deployed on this evidence.

## 1 · The one route

| Decision | Specification |
|---|---|
| Capture | Insta360 X5, native 360 video with both lens streams, embedded motion and exposure records. Ordinary phone location log. No RTK, base, aerial imagery, prior inventory, surveyed markers or connected data service needed for local reconstruction. |
| Mount | Light backpack with hip belt, centred rigid mast fixed at two points, safety tether. Test lens centres 15 and 25 cm above the head using the same route. Choose the lowest unobstructed position. Heavy accessories stay low. |
| Walk | One accessible sidewalk pass at normal, steady walking pace. Point one lens toward the primary tree line and the other away from it so the main seam runs nearer the direction of travel. Include a turn and short overlapping section. Repeat only poor segments from a different accessible viewpoint. |
| Compute | Original files copied by card. Process locally on the Ubuntu Ryzen AI Max+ 395 workstation with 128 GB memory. Keep a CPU reference path. No Pi or paid inference service in this loop. |
| Product | Offline review workspace with tree candidates, image evidence, observed coverage, exceptions, reviewer changes, geographic confidence and exports. |
| Future aerial branch | Automated overlapping grid photographs where authorized. Existing canopy analysis stays independent. The Pi AI HAT is an optional live observer for the aerial feed. Neither the aircraft nor HAT determines the walking system. |

An 8K panorama has about 21 horizontal pixels per degree at the equator. A 30 cm trunk at 5 m spans about 73 ideal pixels. A 10 cm sapling at 10 m spans about 12. Lens blur, obliquity, seam position, wind and shadows reduce that margin. Prefer a closer offset view over attempting to infer detail that was never captured.

The path is the primary response to parked cars. The camera covers every direction from each position, including views after passing a tree. It cannot see through an obstruction. A 360 lens pair is not automatically a calibrated stereo rangefinder. Most depth comes from movement between viewpoints.

## 2 · Evidence and tests

| Question | Evidence | Limit |
|---|---|---|
| Can we access the sensor records? | Decoded 2,000 real motion rows and 16 exposure rows from [GyroView X5 byte slices](https://github.com/bubo-squared/GyroView/tree/main/test/fixtures/x5). Median motion spacing 1,000 μs. Median exposure spacing 16,682 μs, about 59.95 Hz. | These were from a 5.7K60 office recording. The separate 8K30 sailing fixture supplies headers, not a complete survey. |
| Can we detect a bad test input? | FFmpeg decoded both 64 × 64 synthetic streams, 30 frames each. The included checker flagged partial exposure timing and resolution. It rejected a truncated recording and isolated index. | A valid index alone cannot prove real frame synchronisation. |
| Can metric scale be recovered? | [Cuttini et al., October 2026 preprint](https://arxiv.org/abs/2610.35554) report 0.81% mean absolute scale discrepancy across nine LiDAR comparisons. All externally referenced runs used X5. | The LiDAR was itself a mobile system. The result concerns scale, not absolute map error or accuracy on a backpack walk. |
| Is 360 diameter estimation plausible? | [He et al.](https://arxiv.org/abs/2505.03093) report 5–9% median absolute relative DBH error in 61 acquisitions of 43 trees. Their [methods](https://arxiv.org/html/2505.03093v1) describe circling trees and a reference marker. | An ordinary sidewalk pass has weaker geometry. Treat diameter as an experiment. |
| Is automatic citywide generalisation solved? | A [2026 study across 23 North American cities](https://doi.org/10.1016/j.ophoto.2026.100122) identified 67.1% of recorded street trees with a different imagery pipeline. [PlanIT Geo](https://planitgeo.com/library/from-clipboards-to-point-clouds-how-hybrid-lidar-tree-inventory-is-transforming-urban-forestry/) acknowledges vehicle occlusion. | Separate performance by location, size, density, visibility and season. Competitor results do not predict ours. |

### A geometry experiment worth acting on

The included simulation performs 20,000 trials per setting with two known camera centres and independent 2-pixel standard deviation in angular centre picking on a 7,680-pixel panorama. It assumes a static trunk and a symmetric view. These are idealised sensitivity results. They omit camera drift, calibration and scale errors, ground slopes and mismatched trees.

| Trunk distance | Separation of camera positions | Angle | 95th percentile point error |
|---|---:|---:|---:|
| 5 m | 0.5 m | 5.7° | 22.8 cm |
| 5 m | 2 m | 22.6° | 6.0 cm |
| 5 m | 4 m | 43.6° | 3.4 cm |
| 10 m | 0.5 m | 2.9° | 91.6 cm |
| 10 m | 2 m | 11.4° | 22.8 cm |
| 10 m | 4 m | 22.6° | 11.9 cm |

**Design consequence.** Use adjacent frames to follow the trunk. Use more widely separated, sharp observations for triangulation. A starting rule is three distinct, consistent views spanning at least 15–20 degrees. Adjust it using actual field errors. Even hundreds of frames from one position cannot provide that geometry.

A second test used a simplified van between a trunk and 101 positions along a 10 m line. All 101 sightlines were blocked. Moving the path to the tree side of the van exposed the trunk at all 101 sample positions. This is a constructed example, not a detection rate. The one-dimensional motion experiment also recovered the known scale under varying acceleration and explicitly rejected the unobservable constant-velocity case.

## 3 · What must happen before spending money

1. Use the accompanying file checker on the included test workflow. Validate the full import path against one authorised, original X5 file before scheduling a large walk. A friend, a dealer demonstration or a rental can supply it. A rendered social video cannot exercise the sensor path.
2. Build the camera-specific import and calibration checks before a timed rental if practical. The [X5 test dataset](https://huggingface.co/datasets/OverTheReality/insta360-imu-metric-scale-surveys) is the best matched published research lead. Its card lists synchronised camera, motion and LiDAR data and also contains inconsistent wording about available imagery. It is gated and explicitly prohibits commercial use. [OverMaps360_50](https://huggingface.co/datasets/OverTheReality/OverMaps360_50) has similar restrictions. Neither was downloaded. Avoid using either in the commercial application or paid coding sessions without separate permission.
3. Budget for a compatible UHS-I V30 microSD card, short rigid support, pack, tether and spare power only if absent. At the stated maximum of 180 Mbps, 10 minutes costs 13.5 GB and an hour 81 GB before intermediate files. A 256 GB card fits roughly three hours at that upper bitrate before overhead. Test heat, battery, file splits and a second pass. Keep two checksummed copies before clearing the card.
4. Use a permitted controlled test site with no uninvolved people or private conversations. Do not assume muting camera alerts disables recording. Verify audio behavior and site rules before any public deployment. Exclude sensitive footage, home details, route histories, faces and licence plates from development sessions. Restrict originals to authorized reviewers and remove imagery when retention expires.

## 4 · Implementation sequence

### A. Capture and ingestion

Use standard 360 mode at 8K30 in good light as the candidate. Compare 5.7K60 on the same short route for blur, exposure timing and processing cost. Use no creative filters, reframing or post-stabilisation on the measurement input. Record firmware, lens replacement, lens guards, orientation, battery and settings. Verify the [camera calibration](https://onlinemanual.insta360.com/x5/en-us/operating_tutorials/step/stitching-correction) after any optical change.

Use the [Insta360 GPS shooting option](https://onlinemanual.insta360.com/x5/en-us/operating_tutorials/clips/gps) before starting. Direct camera capture alone has no embedded GPS. Activity Stats overlays can leave the original without GPS. Log a second timestamped phone track locally with horizontal accuracy and elapsed time where the OS permits. Keep the phone in a fixed position near the camera. Check for gaps or a constant fix. Never substitute the operator's phone coordinate for every nearby trunk.

Assign each recording a hash and preserve all original segments. Use FFprobe/FFmpeg to inventory streams. Read lens-specific calibration, raw accelerometer and gyroscope samples, capture timestamps, exposure, GPS and clock mappings. Check monotonicity, ranges and full duration. Compare rotation inferred from images with integrated gyro motion to estimate timing and axes. Do not assume the first sensor sample marks the first video frame. Preserve source timestamps through dropped frames and variable selection.

### B. Two representations from one recording

**Evidence view.** Stitch two fisheye images into a viewable panorama using the calibrated projection and lens overlap. Keep frame identifiers. Show a close crop from the original lens if a seam crosses a stem. A finished panorama serves review and visual detection.

**Geometry view.** Use the original calibrated lenses as a rigid rig with a single shared pose per exposure. Estimate intrinsics, distortion and relative lens orientation once per kit. Check reprojection on withheld features across the field of view. When a lens model is a poor fit, generate overlapping rectilinear virtual views with known orientations and maintain the shared exposure constraint. Never count those virtual views as independent baselines. Correct rolling shutter using validated timing or reject high-motion intervals.

### C. Reconstruct a street locally

Start with 3 retained exposure times per second, restoring denser frames around turns or lost tracks. At 1.2 m/s the initial spacing is about 40 cm. Split into 40–60 m working sections with 10–15 m overlap. These are trial settings. Match static visual features, reject moving people, traffic and unstable foliage, estimate a sparse camera path and refine poses and landmarks jointly. Require shared landmarks at section joins, geometric validation of repeated places and explicit gaps if a join fails. Never infer trajectory across an untracked segment.

Recover metric scale by aligning visual motion with calibrated inertial measurements across multiple independently solved motion intervals. Estimate time offset, gravity, sensor bias and camera-to-sensor rotation. Compare segment scales, halves of the walk, motion richness, gravity and timing stability. Keep scale unknown on poor excitation, severe timing drift or inconsistent answers. Known camera height can provide a weak check when local ground is visible. Avoid forcing a nominal height on sloping streets. Ordinary GPS provides a rough geographic alignment only.

### D. Generate records and measure uncertainty

1. Propose trunk masks in perspective crops. Start with existing open-vocabulary detection and video segmentation as a baseline. Distinguish trunks from poles and signs. Split multi-stem cases from ordinary duplicated sightings.
2. Track those masks across views and convert image coordinates to calibrated 3D rays. Associate observations using projection consistency, depth, continuity and visual evidence. Never merge adjacent trees based only on distance.
3. Triangulate the stem centre near ground from distinct views, robustly fit the trunk axis and local ground. Retain candidate ID, input frames, time, viewing span, fit residuals and quality flags. Where the base is hidden, preserve the sighting with an uncertain location.
4. Reconstruct denser geometry only around selected trunks. Fit robust cross-sections at the client's specified breast height. The [USDA reference](https://www.fs.usda.gov/psw/publications/documents/psw_gtr266/psw_gtr266.pdf#page=86) uses 1.37 m in the US with exceptions. Reject implausible or poorly constrained fits, forks, buttresses and invisible ground for automatic sizing. Provide diameter only after independent testing.
5. Add height only when base and apex are reliably tied to the same tree. Record crown approximation separately. Keep species as unknown until regional validation and arborist review. Defer health, risk, maintenance and ownership decisions to qualified reviewers.
6. Distinguish a confirmed stem, a possible stem, a blind corridor and an area seen clearly. Model ground-level sightlines against reconstructed obstacles with an explicit unknown state. A canopy alone never establishes a stem count. Recommend another accessible angle only if it should expose the missed area.

### E. Location output that works without local infrastructure

Maintain independent fields for local geometry, metric scale and geographic confidence. With gravity and scale established, robustly fit yaw and translation between the camera trajectory and time-matched phone positions in a local east/north frame. Account for phone offset and reject weak segments. Compare forward and reverse passes and withheld GPS intervals for consistency. Repeated measurements can share the same bias. Only independent reference points can validate absolute error.

| State | Valid output |
|---|---|
| Poses or scale unreliable | Evidence timeline and unscaled observations. No metric dimensions |
| Metric local scene, GPS poor or absent | Local metre coordinates, local plan and ordered observations. No invented longitude/latitude |
| Ordinary GPS aligned | Approximate WGS84 candidate layer with source and uncertainty. No survey guarantee |
| Independent testing passes the specified contract | Export according to the client's actual acceptance rule, including method requirements |

No regional layer is required. Optional customer-supplied base data can improve alignment when authorized and independently checked. Never display relative coordinates as geographic GeoJSON. A repeat visit can use image matching and sequence context to relocate a tree even when absolute GPS is weak.

## 5 · Engineering and deployment choices

| Function | First implementation | Constraint |
|---|---|---|
| Media | FFmpeg and a small indexed-record reader. Compare [InstaToBag](https://github.com/michalpelka/InstaToBag) and [insv-stitch](https://github.com/BenjaminHenriksson/insv-stitch) with the [manufacturer SDK](https://onlinemanual.insta360.com/developer/en-us/resource/sdk) | Both GitHub repositories had MIT licence files when inspected. Keep notices, check dependencies and terms. Verify on the actual device and firmware. |
| Photogrammetry | [OpenCV fisheye](https://docs.opencv.org/4.x/db/d58/group__calib3d__fisheye.html) plus [COLMAP rigs](https://colmap.github.io/rigs.html), PyCOLMAP and SciPy. CPU sparse reconstruction first | Avoid making CUDA dense stereo a requirement. Synthetic camera and trajectory tests must precede reliance on physical dimensions. |
| Scale | Independently implement the published visual-inertial method or secure commercial permission. Maintain a fallback that suppresses dimensions | The [reference README](https://github.com/OVR-Platform/imu-metric-scale/blob/main/README.md) left licensing undecided when inspected. The repository contained no licence file. Public access alone does not authorise shipping the source. |
| Recognition | Evaluate Grounding DINO for trunk prompts and SAM 2 for masks. Start with reviewed masks for a tiny subset to isolate reconstruction errors | Verify each weight, dependency and intended use before distribution. A segmentation mask does not identify a persistent tree. Benchmark AMD speed and memory locally. |
| Workstation | Python workers and local job manifests. CPU reference and optional PyTorch ROCm acceleration after checking [AMD's matrix](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityryz/native_linux/native_linux_compatibility.html) | The Max+ 395 appears in AMD's matrices. Confirm exact kernel, Ubuntu point release and PyTorch build. No workstation benchmark has been run. |
| Review | Extend the existing FastAPI and MapLibre application with a local Cartesian view, SQLite/GeoPackage, thumbnail evidence and revision history | Bundle assets locally. No vendor map, web account or API is required. An optional licensed PMTiles background must preserve attribution. |
| Delivery | Stable IDs, reviewed CSV, GeoPackage, WGS84 GeoJSON where appropriate, linked JPEG evidence and exception report | Test import into the client's real GIS using an approved dummy schema. Add PostGIS, role-based sync and multi-team operations only after the single-user workflow works. |

### Data model

Keep survey, device profile, route, segment, observation, stem, tree, measurement, location solution, evidence, coverage gap, review action and export revision distinct. One tree can have several stems and many sightings across different dates. Preserve a stable tree ID through re-surveys and retain links when records split or merge. Keep machine estimates and reviewer corrections separately. Never use a missing observation as automatic proof of removal.

The first review screen should show the local route, current record, two or three sharp views, measurement status and remaining gaps side by side. Actions are confirm, reject, merge, split, correct, defer and revisit. Recalculate the review queue and export after each change. An obstruction card must show the uncovered interval and suggested alternate viewpoint. A second pass can close a gap only with new evidence.

## 6 · Validation and stop rules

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

## 7 · Business fit and product scope

A typical inventory contract may cover location capture, configurable forms, work assignments, GIS layers, inspections, audits and reporting. Compare the time per accepted inventory record with a GPS tablet and diameter tape. Check which parts of the process the client will accept as a reviewed data import. No buyer commitment or private interface has been established.

**Job screen.** Ask for one anonymous export, attribute dictionary, spatial tolerance and required measurement method, field protocol, typical minutes per accepted tree, proportion of inaccessible sites and a sample QA rejection. Determine which records may be prefilled and which require inspection of every tree. If site condition and risk review require a full second walk, place capture on the inspecting arborist to avoid double labour.

| Evidence | Implication |
|---|---|
| [North Carolina Forest Service specification template](https://www.ncagr.gov/divisions/nc-forest-service/NCFS-UCF_TreeInventory_Request_Proposals_Specification.pdf/download) describes GPS options and aerial plotting. | Look for contracts allowing suitable approximate locations, customer reconciliation or preliminary layers. Confirm the actual solicitation. |
| [Edwardsville proposal](https://cityofedwardsville.com/AgendaCenter/ViewFile/Agenda/_04132026-4047#page=12) lists $11 per tree for inventory and assessment with submeter coordinates. | Treat it as an example of a potentially unsuitable position requirement. No claim that TreeMap qualifies. |
| [Palos Verdes Estates council memorandum](https://pvestates.granicus.com/MetaViewer.php?event_id=1295&meta_id=107429&view_id=1) reports a $4.50 inventory unit cost. | These are different scopes and dates, not software prices. At that rate even a small review burden can absorb the margin. |

**Illustrative economics.** The kit models a $40 loaded hourly labour cost, six-minute baseline, 100 accepted trees, 35 minutes setup/export, 0.8 capture minutes and 1.4 review minutes per tree, four extra minutes per flagged tree, $640 hardware spread over 5,000 accepted trees, and eight cents compute/storage per tree. The baseline is $4 of labour. At 25% revisits the model gives $2.57 per accepted tree, a $1.43 difference before additional overhead and licensing. At 75% revisits the difference falls to $0.09. Replace every assumption with measured crew data. Do not price the software from total municipal contract value.

**Release order.** First prove G0–G3, including automated first-pass records. Then add the measurement and location tiers that pass independent checks, complete reconciliation, export history and saved inspections. Only after a second-site result should the product expand into custom forms, offline work lists, crew sync, permissions, maintenance orders, re-inventory and customer reports. Defer timekeeping, rover hardware, live Pi inference and dedicated drone integration.

## 8 · Remaining evidence required for a launch decision

- A complete authorized X5 capture with time-varying metadata, plus independent tree references.
- Measured throughput on the target 395, including peak memory, hours of processing per capture hour and storage per accepted stem.
- Blinded comparison to an ordinary crew, including blind zones, review workload, false merges, location tails and appropriate diameter coverage.
- Written or published clearance for any externally sourced data, code or hosted service used commercially. No reliance on restricted reference code.
- A buyer willing to accept the output schema and accuracy tier at a price below the demonstrated savings.

These are future validation requirements. The active development phase is software only.
