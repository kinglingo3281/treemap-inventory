# From survey review to field operations

The immediate product question is whether a crew can bring back evidence good enough to reduce repeat work. The longer objective is a full inventory and operations workflow capable of replacing separate collection, inspection, dispatch, quality assurance and reporting steps. No private customer data, vendor interface or partnership is assumed.

## Planned workflow from assignment to release

The [task register](../TODO.md#5-complete-the-field-and-office-workflow) tracks remaining implementation. A crew needs enough context to work without network access. A supervisor needs a record of what was actually completed and what remains inaccessible. The customer needs a release that can be reconciled with the previous one.

| Stage | Planned record and decision |
|---|---|
| Intake | Version the site or circuit boundary, applicable work codes, required attributes, units, acceptance tolerances, layer permissions and effective date |
| Planning | Divide the area into passes and assignments, choose permitted capture methods, attach a due date and crew, and retain reasons for exclusions |
| Field forms | Support conditional fields, required photos, notes, measurement protocol, access status and validation. Keep unknown, absent and unobserved distinct |
| Inspection | Link the original frame, current location solution, previous inspection, identified stems and reviewer amendments. Flag near duplicates and suspected changes |
| Work planning | Separate a recommendation from an approved work order. Record priority, quantity, responsible party and sign-off. A sighting alone cannot authorize treatment |
| Crew completion | Record partial work, quantities, time, follow-up, before and after evidence and any access refusal. Keep incomplete areas open |
| Quality control | Select an independent audit sample, document defects, send a correction back to the right crew and preserve the previous decision |
| Handoff | Reconcile counts, filters, spatial references and media. Deliver accepted assets, exceptions and a change report for the next cycle |

## A day in the proposed workflow

A coordinator defines the site boundary, eligibility rules, required attributes, tolerances and delivery format. A crew downloads an offline assignment. While recording, the collector can bookmark a blind interval without inventing a tree. Back at the workstation, the reviewer follows a suspected stem through several original views, checks nearby assets and flags an unresolved association. A second operator revisits one side of the block. Only after inspection and QA can the new asset enter a release. Later inspections append changes to the same asset, retaining the original evidence.

## Delivery sequence

| Area | Working foundation | Production requirement and failure case |
|---|---|---|
| Client and project setup | Local project journal, scoped records and mission metadata | Organizations, projects, sites, corridors, contracts, schema versions, units and required fields. Prevent one tenant from reading another tenant's imagery or exports |
| Assignment | Review items and reasons | Assign by area, route, crew and due date. Cache forms, allowed layers and prior IDs offline. Prevent conflicting ownership after reassignment |
| Collection | Local replay and frame references | Preserve original media hashes, device profile, side of route, access limits and operator bookmarks. Detect clock jumps, interruptions, insufficient storage and missing segments |
| Tree register | Persistent IDs, reviewed associations, retirement and inspections | Stable tree IDs with child stems, site status, location quality, measurements, repeat visits, planting, removal and replacement. Keep merge and split history |
| Inspections | Reviewer decisions with note and frame | Configurable forms, mandatory evidence, units, observations versus recommendations, due dates, attachments, responsible professional and sign-off |
| Work and return visits | Request, report, close and reopen | Dispatch, assignment changes, blocked access, partial completion, reasons, linked return pass, before/after evidence, quantities and time |
| Quality assurance | Second reviewer code and restore validation | Authenticated role separation, blind sampling, rejection reasons, issue correction, reinspection and immutable revisions |
| Reporting | JSON, asset CSV, geographic canopy layers and GeoPackage tables | Eligible versus reviewed totals, uncovered lengths, accepted assets per person-hour, rejection rate, age of open items, changes since prior release and export reconciliation |

### Record decisions

A confirmed observation is still a sighting. It can be linked to an existing asset, form part of a new proposed asset or remain unresolved. A gap can exist with no candidate. Keep a location solution separate from the asset so that a later survey can improve its position without changing identity. Never turn an unobserved tree into a removal, and never overwrite a measured diameter with an inferred width.

A return visit needs an assignment ID, target interval, expected side and view, source evidence and a closure reason. Require new evidence or a documented access failure. A blocked return is a valid outcome but does not count as recovered coverage. A reviewed inventory cannot by itself approve pruning, removal or utility work.

### Deployment design

The [SQLite journal](../inventory/README.md) replays local events and uses evidence digests. A managed media store remains outstanding. Package approved GIS data separately. For shared work, evaluate a hosted spatial database and object storage with tenant checks on every query, media request, background job and export. Keep roles for collector, reviewer, supervisor, administrator and read-only customer. Test revoked access, device loss, redaction, retention, erasure and restoration from backups. The prototype's typed reviewer codes do not provide these guarantees.

Use a client event ID, base revision and idempotency key for offline submissions. Resume interrupted uploads by verified chunks. Never silently discard concurrent inspection edits or allow an older device to revive a deleted asset. Resolve conflicts explicitly. Test identical retries, offline reassignment, conflicting edits, stale attachments and partial synchronization across two tenants.

### Before claiming replacement or integration

Obtain an authorized anonymous schema, field dictionary, required methods, tolerance, sample rejected record and actual workflow timings. Map stable IDs, status codes, null handling, units, dates, coordinate axes and attachment references. Round-trip a small synthetic project through CSV, GeoPackage and valid geographic GeoJSON. Keep local-only coordinates in their native frame. Compare row counts, IDs, values, attachments and exclusions on reimport. Retain a reconciliation report and an unchanged source snapshot. Add a direct connector only with a documented interface and a test environment.
