# Walking survey

The ground path extends the aerial project to streets where an overhead view is unavailable or incomplete. The goal is an uninterrupted walk and exception review. There is no baseline sheet or per-tree station input.

## Software workflow

1. Use `python -m ground.sandbox captures/walk01` for a generated clip. The solver receives simplified motion. It reads the target coordinates only for scoring after the solution is written.
2. Inspect `captures/walk01/review/index.html`. Compare first and last views of a track, find the four blank frames and follow the [decision protocol](../docs/REVIEW.md). The hidden target is invisible and the two halves of each visible track must not be counted twice.
3. Use [input modes](../docs/FIELD.md) for authorized existing imagery and [fixture replay](../docs/REPLAY.md) for controlled checks. Flat, equirectangular, packed dual-fisheye and indexed two-track recordings are different inputs. Packed and native dual-lens previews currently have no calibrated trunk positions.
4. Inspect [relative pose](relative.py) separately. It solves a two-view problem with supplied matches. No current command converts a real walking video into an absolute tree map.

## Design decisions to test in software

The intended rig is a lightweight centred pack with two-point mast support, weight low on the body and the lens just above the head. Simulate clearance, head occlusion, sway, seam crossings, pitch, variable speed and motion blur before choosing a mount. Use an X5-like native file as an input profile. The paired lenses, timestamps, exposures and inertial stream matter more than the brand. A synchronized phone trace can suggest the route. It cannot locate a trunk.

Keep a review panorama and original lens rays. Match static landmarks across exposures, remove moving people and vehicles, test repeated features and split failed segments. Estimate motion, scale, gravity and clock offset independently. Score against withheld camera positions. Reject poorly conditioned scale. Use nearby frames for identity and spaced, sharp views for triangulation. Preserve ambiguous stems and ground intersections as unresolved.

A pedestrian can move around a parked vehicle. A fixed panoramic camera cannot see through it. For each side of a route retain visible, obstructed, uncertain and unobserved intervals. Score proposed returns by expected additional usable views per minute, restricted to permitted access. Compare against walking back the same distance without guidance. A low-contrast flag is only a quality signal.

See the [research record](../docs/GROUND_RESEARCH.md) for geometry, sensor assumptions, candidate tools and published comparisons. See [roadmap](../docs/ROADMAP.md) for the software sequence and independent validation protocol.
