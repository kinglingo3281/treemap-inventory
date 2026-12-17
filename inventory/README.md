# Local field records

The browser desk records decisions against the exact report and image bytes. The journal imports those decisions, supports a separate asset register and holds return assignments. It uses Python's SQLite library. No server or equipment is required.

## Try the example first

```sh
python -m inventory.demo captures/example
python -m inventory captures/example/example.sqlite TEST BLOCK01 show
```

Open `captures/example/survey.html` for the standalone explorer. It contains generated previews, a simulated height surface, an independent street experiment, a visibility model and a visual path experiment. The explorer reads a snapshot. Changes made elsewhere do not update the snapshot. The example links one approved sighting to T001, records one inspection with diameter unknown, and assigns W001. These decisions are explicitly scripted. Look in `release/` for the example export.

## Use your own local review

Open `captures/example/street/review/index.html`, submit a sighting with R1 and approve it with R2. Request a revisit on the visibility item. Export the JSON and save it as `captures/my-review.json`. Use a fresh journal for this exercise. The first import needs the directory containing report.json and the sampled PNG files.

```sh
python -m inventory captures/local.sqlite CLIENT1 SITE1 import upload1 0 captures/example/street/review captures/my-review.json
python -m inventory captures/local.sqlite CLIENT1 SITE1 show
```

The first command recalculates the digest, replays each decision, verifies allowed transitions and checks the selected frame belongs to the item. A later import of the same source must include the original events as an exact prefix. Divergent edits require reconciliation. Keep the media folder unchanged. The database stores references, not image copies.

Copy an approved observation key from the output. Its format is the full SHA-256 source digest, a slash and the queue identifier. Use it in a command file under captures. For example, replace SOURCE with the digest, and use the actual approved item.

```json
{"type":"link","observation":"SOURCE/L0-001","asset":"T001","actor":"R2","reason":"Reviewed the original views"}
```

```sh
python -m inventory captures/local.sqlite CLIENT1 SITE1 record link1 1 captures/link.json
python -m inventory captures/local.sqlite CLIENT1 SITE1 export exports/site1-r2
```

Each operation has a client request ID and expected project revision. Repeating exactly the same payload with the same ID returns the original revision. Reusing the ID with changed contents fails. Two different edits against one revision cannot both win. Read current state after a conflict and explicitly reconcile before sending a new operation. A failed edit leaves no partial event.

## Commands

All commands below require type, actor and reason. Use anonymous identifiers containing letters, numbers, underscores or hyphens. Keep private details out of notes.

| Type | Additional fields | Rule |
|---|---|---|
| link | observation, asset | Only one active asset link per approved sighting. Link more than one observation to the same tree when justified |
| unlink | observation, asset | Must match the existing link. Correct associations without discarding previous history |
| inspect | asset, stem_count, optional dbh_cm and protocol | Requires a linked active tree. A single diameter is allowed only for a single stem and documented protocol |
| retire | asset | Retain prior inspections and links. Replacement trees need their own identifier |
| assign | task, observation, crew | Requires a revisit request. Only one open work item per observation |
| return | task, evidence | The assigned crew must identify a separate imported evidence package |
| send_back | task | A different reviewer returns pending work to the assigned crew |
| accept | task | A different reviewer and reviewed return evidence are required |

The report hash distinguishes files. It cannot prove a separate visit, place, time or identity. The operator still has to check the return evidence. A browser revisit decision and a journal task are separate records. Closing a task does not rewrite the original browser decisions.

## Output and limitations

The CSV contains asset IDs, active status, link and inspection counts, latest stem count, diameter if present and project revision. JSON retains the current links, review histories, inspections and tasks. Use the SQLite journal for event replay and retain a backup separately. Import and export are local operator actions. There is no remote sync or automatically trusted user role.

Tenant and project names partition records within a file. Anyone with direct access to that file can read or change it. Use isolated files for separate customers. This is not a multi-user authorization boundary. Project replay cost grows with the number of records. Add authenticated roles, tested restore procedures, snapshots and conflict-resolution UI before deployment.

## GIS handoff

With GDAL 3.8+ Python bindings and the GeoPackage driver, run the following against an export.

```sh
python -m inventory.geopackage captures/example/release/records.json captures/example.gpkg
```

Optionally add `--crowns /path/to/run.geojson` with the output from [aerial.polygons](../aerial/README.md). The new package holds nonspatial assets, inspections, associations and return tasks. A separate WGS84 multipolygon layer contains estimated crowns and their source run. The tool reopens the file to check counts. Use a local filesystem supporting hard links. It refuses an existing destination.

Keep records.json, original attribution, source terms, report and event history. The package is a subset for interchange. Free text, original photos and the full journal are excluded. The tool cannot verify that a supplied coordinate system is truthful or that a crown corresponds to an asset. No coordinates are invented for the register. Test import and field mappings in the intended client GIS before delivery.
