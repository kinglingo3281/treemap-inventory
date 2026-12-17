# Project arc and checkpoint plan

TreeMap began with the question of whether an ordinary workstation could turn drone survey products into an inspectable forest inventory. The next question was how to recover useful observations when a road vehicle, an overhead view or a single walking pass leaves gaps. Both lead to the same handoff: which asset was observed, what evidence supports it, which parts are still uncertain and who needs to act?

## How the project got here

| Stage | What changed | Evidence and limits |
|---|---|---|
| Aerial baseline | Acquire existing survey products, render tiled imagery, estimate canopy peaks, inspect the independent field layer | [October run record](STATUS.md). The source supplied the orthomosaic and elevation products |
| Aerial upgrade proposal | Replace approximate rectangles with estimated boundaries, compare an independent RGB model, improve the inspector and test a bounded chip first | [Original four-part scope](archive/ARC_V02_SCOPE.md). The later polygon experiment covers only a portion |
| Live observation | Preserve an optional ground receiver with a camera preview, time-indexed observations, coverage and quality feedback | [Receiver plan](FPV.md). Recorded replay exists. The deck of [screen studies](DESIGN.md) shows a design goal |
| Street access | Apply multi-view geometry on foot where flying is unavailable. Replace the early station-and-offset experiment with a continuous walk | [Walking study](GROUND_RESEARCH.md). No per-tree tape offsets, RTK setup or regional basemap dependency |
| Evidence and operations | Separate tracks, sightings, stems and managed assets. Carry unresolved intervals into return tasks and QA | [Local journal](../inventory/README.md) and [operational scope](OPERATIONS.md). Cross-device roles and customer acceptance remain open |
| Current checkpoint | Consolidate the aerial and pedestrian work, preserve reproducible history and state the evidence required for each claim | [Open work](../TODO.md) and [engineering acceptance criteria](ROADMAP.md) |

## Next development sequence

1. **Reproduce before changing algorithms.** Run the existing small fixtures, then isolate the missing evidence for native video, GIS layers and real browser behavior. Preserve exact inputs, versions, resource costs, failures and rejected sections. No equipment acquisition is part of this phase.
2. **Replace supplied answers.** Test image-derived poses on the street experiment without feeding reference camera positions into it. Solve relative motion before scale, then independent alignment. Stop at the most defensible coordinate level.
3. **Measure the missed work.** Distinguish a blank frame from a genuinely obstructed sightline. Link repeated views, challenge poles and forks, keep hidden trees in the reference census and evaluate whether a second path helps.
4. **Reconcile both views.** Ground-only and aerial-only workflows must remain useful. An optional joint project links compatible evidence with an explicit transform and a reviewer. A peak, a trunk and an asset can have different counts.
5. **Exercise the whole office workflow.** Require an offline assignment, correction, return pass, independent review and reproducible export. Test recovery and conflicts before adding multi-user deployments.
6. **Decide whether a field trial is justified.** Use the [gate table](ROADMAP.md#validation-and-stop-rules) with a prospective operator. An algorithm passing a synthetic example does not certify the instrument, working time, legal access or client acceptance.

Aerial improvements proceed against the existing prepared-product path. Live receivers, vehicle mounts, a robot, community collection and specialized assessment are separate experiments. None should delay the first reproducible walking evaluation.

## ARC working method

The original Autonomous Resilient Coding plan divided work into bounded, restartable stages. Retain the method without shipping workstation launchers or session transcripts.

- At the start of a stage, identify the last tested revision, inputs, outstanding defect and one observable exit condition. Confirm the previous checkpoint still runs.
- Set a compute or time limit for expensive reconstruction, training dependencies and downloads. Use a crop or a short sequence first. Record elapsed time and peak resources where available.
- After two attempts with no new evidence, isolate the dependency, choose a smaller reproducible case or mark the item blocked. Keep the last working output separate from partial results.
- End each stage with the exact command, parameters, input identity, measured output, error case, status and next dependency. Documentation records a result. It does not by itself satisfy a feature gate.
- Review changes before publishing. Exclude imagery, credentials, personal data, customer records, raw logs and machine configuration. Retain anonymous schema examples and reproducible tests.
- Reopen a completed item if an independent replay fails. A healthy endpoint does not prove that the map rendered, that a model ran or that a survey was accurate.

Historical time boxes in the [first milestone plan](archive/PLAN_AND_GATES.md) belong to the initial build. They are not project deadlines.
