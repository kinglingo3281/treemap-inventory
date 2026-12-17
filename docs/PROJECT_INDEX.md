# Project guide and migration record

## Read by task

| Goal | Start here | Supporting material |
|---|---|---|
| Understand the problem and target users | [Mission](MISSION.md) | [Project arc](ARC.md), [work ledger](../TODO.md), [technical roadmap](ROADMAP.md) |
| Review the original work | [Verified survey record](STATUS.md) | [Original specifications](archive/README.md), [change history](../CHANGELOG.md), [screen studies](DESIGN.md) |
| Inspect drone data | [Aerial guide](../aerial/README.md) | [Data and rights](DATA.md), [API](API.md), [catalog fields](OFO_SCHEMA_NOTES.json), [FPV](FPV.md) |
| Inspect a walking pass | [Ground guide](../ground/README.md) | [Input modes](FIELD.md), [research](GROUND_RESEARCH.md), [fixture results](REPLAY.md) |
| Review or hand off records | [Review desk](REVIEW.md) | [Inventory journal](../inventory/README.md), [schema](SCHEMA.md), [planned operations](OPERATIONS.md) |
| Evaluate the method | [Processing architecture](PIPELINE.md) | [Evaluation templates and exercises](../research/README.md), [test runner](../scripts/verify_local.sh) |

## What moved

The migration retained all 41 file paths from the earlier project's default branch. Later revisions extended the detector, viewer, walking experiments and field records. Historical snapshots explain the abandoned offset worksheet. The current route uses continuous imagery. Earlier optional sensor proposals do not impose an RTK requirement.

The launch kit and upgrade overlay were separate artifacts. The original technical pipeline, input research, schemas, gates, UI, geometry and acceptance requirements are preserved in the [archive](archive/README.md). The [ARC handoff procedure](ARC.md#arc-working-method) carries forward the bounded execution and independent verification method. Three dashboard concepts are retained as design references. The walking study includes software choices, occlusion geometry, validation design, commercial assumptions and blank evaluation tables.

The public project excludes private launch prompts, session transcripts, workstation logs, process IDs, unrelated account details, credentials, customer files, raw imagery and restricted model weights. Historical performance is attributed to its recorded run. The public history is a filtered import with revised author contact metadata. Earlier automated checkpoints retain their source attribution in the commit messages. No artificial development milestones were added to represent proposed work.

## Review in ten minutes

1. Read the original survey record and its date and alignment caveats.
2. Run the [offline example](../README.md#open-the-offline-survey-explorer). Inspect a crown and its source views. Compare the two return paths. A control passing in the simulator is evidence for that input only.
3. Follow the evidence desk into the journal. Inspect the asset CSV and see why a canopy polygon has no automatic link to a street asset.
4. Compare the [open checklist](../TODO.md) against the [tests](../tests). In particular, distinguish supplied camera paths, estimated relative motion, and verified metric positions.
