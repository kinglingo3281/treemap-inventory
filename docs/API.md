# Local aerial API and file contracts

Start with [aerial setup](../aerial/README.md). The service binds to 127.0.0.1:8001. It reads files. Processing is launched by CLI. The separate walking review is generated as local HTML. There is no hosted service, identity layer or synchronization endpoint.

| GET route | Content |
|---|---|
| / | MapLibre application, with external library assets |
| /api/health | Status, version, clock and raster count |
| /api/missions?limit=25 | Ranked candidates after the catalog selector has run |
| /api/projects | Project summaries discovered from staged raster names |
| /api/projects/{pid} | Project details, provenance and raster inventory |
| /api/projects/{pid}/raster/{role}/meta | Bounds, grid, bands and raster details for a single layer |
| /tiles/{pid}/{role}/{z}/{x}/{y}.png | XYZ tiles. Orthophoto RGB or elevation styling. Optional hillshade query |
| /api/projects/{pid}/runs | Detection run metadata with a matching output file |
| /api/projects/{pid}/detections/{run_id}.geojson | Project-prefixed candidate collection |
| /api/projects/{pid}/plots.geojson | Plot boundaries from the separately staged catalog |
| /api/projects/{pid}/ground.geojson | Ground references, optionally narrowed with plot_id |

Only locally staged resources are available. Invalid tile indexes return 400. Missing resources and valid tiles beyond the raster can return 404. Empty projects and runs are legitimate states. The service reads derived files and can expose local metadata. Keep it local and inspect all records before sharing.

### Trace a run

```sh
base=http://127.0.0.1:8001
curl -fsS "$base/api/health"
curl -fsS "$base/api/projects"
curl -fsS "$base/api/projects/$MISSION/runs"
# Set RUN to an actual returned run_id.
mkdir -p exports
curl -fsS "$base/api/projects/$MISSION/detections/$RUN.geojson" -o "exports/$RUN.geojson"
```

Look up the matching metadata under data/derived/detections and the mission provenance under data/derived/rasters. Verify dates, source rights, CRS and layer identity before comparison. A successful endpoint probe alone says nothing about map alignment or detection quality.

### Implementation map

[Routes](../backend/app/main.py) · [Raster windowing, reprojection, masks, rendering and caching](../backend/app/rasters.py) · [Models](../backend/app/models.py) · [Catalog schema](OFO_SCHEMA_NOTES.json) · [Staging](../scripts/prepare_rasters.py) · [Detector](../scripts/detect_chm.py) · [Map](../frontend/index.html)

The historical job service, editable inventory, CSV download, 3D endpoints and client synchronization APIs in design notes are proposals.
