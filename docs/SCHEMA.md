# Data boundaries

| Record | Identity and contents | Allowed interpretation |
|---|---|---|
| Video report | Source mode, lens index, frame index, presentation time, sampled image name, preview columns, flags, tracks and timing gaps | Image evidence in preview pixels and seconds |
| Review queue | SHA-256 over report bytes followed by ordered preview digests, queue item ID and selected frame | Tied to one exact generated evidence package |
| Review export v1 | Version, source digest and ordered events with id, frame, at, actor, action and note | Local editable decisions. Codes are pseudonyms |
| Simulator solution | Simulated scale, local XY metres and suspect frames | Synthetic coordinates only. Never import as geographic points |
| Relative pose | Rotation from first camera frame to second, unit translation in second frame, inlier mask | Translation direction has no length. Camera displacement in the first frame points along −Rᵀt |
| Aerial layers | Mission, detection run, height model, projected metric grid, output features and provenance | Canopy candidates and separate surveyed references |

The [aerial model definitions](../backend/app/models.py) include proposed fields that can remain empty. Missing scale, ground position, uncertainty, diameter, species, condition and risk must stay unknown unless obtained and validated independently.

## Local journal

A request key and monotonically increasing revision are scoped by tenant and project. Replaying the events rebuilds sightings, approvals, association links, inspections, retirements and tasks. Observation identity is the source digest plus queue item ID. Asset IDs outlive corrections. Typed reviewer codes are not proof of identity. See [command contracts and interchange](../inventory/README.md).

## Planned operational records

A project contains passes. Each pass contains segments and timestamped observations. An asset has an independent durable ID and can link many observations through reviewed associations. An inspection can create a work order. A work order owns assignments, completion evidence and audit decisions. A revisit can cover a segment with zero sightings. Preserve source frame references through merges, splits, corrections and rejected detections.

Track raw, local unscaled, local metric and geographic coordinates separately. Record units, CRS, transform version and independent check statistics. Suppress geographic delivery on an unresolved transform. Preserve unmapped assets and missed intervals in the review package.
