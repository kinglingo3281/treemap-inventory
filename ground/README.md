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

## Pixel-only motion baseline

```sh
python -m ground.motion_demo captures/motion01
python -m ground.motion captures/motion01/profile.json captures/motion01/cam-*.png
```

The path solver receives ordered single-lens images and a profile containing cx, cy, focal length in pixels, radial coefficient k and angle limit in radians. It detects Harris corners and compares normalized 13 × 13 patches with a reciprocal nearest-neighbour and ratio check. Two-view inliers establish rotation and travel direction. Shared landmark depths across three views transfer the first baseline's arbitrary scale. Frozen frames, weak geometry, too few shared tracks and inconsistent scale can stop reconstruction.

The synthetic scene uses textured point sprites with fixed appearance and mild viewpoint changes. True camera centres enter scoring only. The output is in first-baseline units. There is no bundle adjustment, loop closure, automatic recovery from tracking loss, gravity alignment or metric calibration. The separate street simulator still uses supplied poses.

## Calibrated review panorama

```sh
python -m ground.panorama rig.json first.png second.png captures/sphere01
```

Supply an ordered JSON array of two profiles. Each contains size as [width,height], lens using the single-lens schema above and rig_to_lens as a 3 × 3 rotation matrix mapping rig rays into lens coordinates. The rig uses +Z forward, +X right and +Y down. The input frames must be synchronized and have calibration for their actual decoded size. Use the synthetic example in [the tests](../tests/test_panorama.py) for the schema only. There is no default X5 calibration.

The equirectangular preview projects output rays into each valid lens and blends at the overlap. Transparent regions lack support. The support PNG stores 0 for neither, 1 for first only, 2 for second only and 3 for both. Close objects may ghost because the optical centres differ. Use original rays for geometry. The tool does not align exposures, infer timing or correct parallax.

## Return-path experiment

```sh
python -m ground.coverage --budget 6
```

This uses the synthetic street in [coverage.py](coverage.py). The optional --geometry JSON has the same shape as scenario(). Positions are local metres along a straight +X corridor. The two margins are at ±margin_m. Paths are ordered points and obstacles are opaque rectangles [min_x,min_y,max_x,max_y]. Supply only permissible return paths. The algorithm rejects paths intersecting a rectangle.

For each one-metre interval, test sightlines from eligible positions to the midpoint. Distinguish unknown, fully blocked, insufficient angular spread and clear. The greedy planner selects return paths by additional potentially covered margin per metre and counts an interval only once. This excludes approach travel and does not optimize the whole route. It assumes supplied geometry, ignores obstacle height and does not detect hidden trees.
