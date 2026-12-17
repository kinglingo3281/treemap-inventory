# Why TreeMap exists

A forester looking down on a block sees canopy. A crew walking it sees stems, access and obstructions. A city needs an inventory it can maintain next year. Those views answer different questions. TreeMap aims to connect each managed tree to the observations, measurements, uncertainty and decisions behind its record.

## Two ways into the same project

**Forests, parks and larger properties.** Start with suitable drone mapping products or, eventually, overlapping photos. Explore a detailed overhead map, switch to a three-dimensional view, select a crown, inspect original images and compare previous surveys. A live receiver could identify a missed strip or poor footage while the survey is active. The desktop pipeline must also work when the aircraft has no live output.

**Residential streets and constrained sites.** The first ground route is one person walking with a raised 360 camera. It should work where flights are unavailable, overhead crowns merge or a vehicle cannot see past parked cars. The desired interaction is to record a continuous pass, review the exceptions and return only where another viewpoint is likely to help. The operator should not need to place markers, set up RTK, measure offsets or stop to enter each tree.

Both paths must support a local coordinate system. Optional phone fixes, customer basemaps and previous inventories can help when available. None should be required for an image-space review. Geographic delivery still requires defensible alignment. A project that requires a specified surveying method may be outside this workflow.

## What would make it worth using?

| Hypothesis | Comparison | Decision measure |
|---|---|---|
| A walking pass recovers stems missed from the road | Vehicle, walking and combined views on the same blocks | Additional unique eligible stems per total person-hour |
| The system can say where evidence is missing | Predicted gaps against an independent blind review of both street sides | Missed blind segments and unnecessary return distance |
| Targeted revisits save time | Equal-distance unguided second pass and normal tablet workflow | Recoverable misses resolved, substitutions, total minutes per accepted tree |
| A provisional drone feed saves rework | Replay with and without observer warnings | Usable gaps noticed early, false warnings and operator workload |
| A linked record makes corrections easier | Reviewer with source views versus an isolated point layer | Correction time, mistaken merges, revisions accepted by a second reviewer |

Existing tools already address photogrammetry, detection and field administration. Technical novelty or superiority is unproven. Compare prepared-product methods with Open Forest Observatory baselines under compatible terms. Compare aerial workflow and inspection effort with products such as TreeDetect, LP360 Drone, Picterra and FlyPix where access permits. Compare operational outcomes with a contractor's existing tablet process. Record versions, inputs, settings, costs and exclusions. Never infer a competitor's failure rate from unrelated studies.

## Practical scope

A first customer might be a forestry contractor that needs a defensible draft street inventory, a municipality updating an existing register or a utility team documenting inaccessible sections. A useful first deliverable would include reviewed observations, flagged uncertainties, supporting images, an exception queue and an agreed import format. The buyer decides acceptable accuracy, mandatory attributes and permitted collection methods. There is no customer commitment or private API agreement.

Keep the following as separate future studies.

- **Vehicle, cart, ATV or rover.** Test only after identifying a measurable advantage over a walk. A new platform changes sightlines, mounting, vibration and access. It does not resolve occlusion by itself.
- **Community capture.** A phone contributor could claim an area task, record multiple angles and propose an unknown tree. Local completeness feedback can be immediate. Acceptance should follow server-side evidence checks, duplicate search and independent review. GPS alone cannot prove a visit. Check consistency across time, viewpoints and prior evidence, minimize retained location history and support disputes. Consider rewards for verified coverage or resolved exceptions only after evaluating privacy, abuse, review cost and funding. Never reward raw detection counts.
- **Specialized assessment.** Species suggestions need adequate views and region-specific evaluation. Health, hazard, ownership, clearance and treatment decisions need appropriate human expertise. A map candidate cannot authorize work.

[Engineering sequence](ROADMAP.md) · [Operations](OPERATIONS.md) · [Detailed research and source links](GROUND_RESEARCH.md)
