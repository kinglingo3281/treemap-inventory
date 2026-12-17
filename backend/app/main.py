"""FastAPI app: health, mission selection, real raster tiles, GeoJSON layers.

Everything served here is read from disk at request time. Endpoints return
empty lists / 404 when an asset does not exist yet — they never fabricate.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional, Sequence

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response

from . import rasters as raster_mod
from .config import APP_VERSION, DERIVED, ROOT, ensure_dirs
from .models import RasterInfo

FRONTEND = ROOT / "frontend"
RASTER_DIR = DERIVED / "rasters"
DETECT_DIR = DERIVED / "detections"
CATALOG = ROOT / "data" / "raw" / "ofo" / "catalog"

app = FastAPI(title="TreeMap AI", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


@app.on_event("startup")
def _startup() -> None:
    ensure_dirs()


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": APP_VERSION,
        "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "rasters_present": len(list(RASTER_DIR.glob("*.tif"))) if RASTER_DIR.exists() else 0,
    }


@app.get("/api/missions")
def missions(limit: int = 25) -> list[dict]:
    """Ranked real OFO mission/plot candidates from official catalog metadata."""
    p = DERIVED / "mission_candidates.json"
    if not p.exists():
        raise HTTPException(404, "mission candidates not computed yet")
    data = json.loads(p.read_text())
    out = []
    for c in data[:limit]:
        out.append({k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in c.items()})
    return out


def _raster_roles() -> dict[str, dict[str, Path]]:
    """Group rasters by project id parsed from '<project>_(ortho|chm|dtm).tif'."""
    groups: dict[str, dict[str, Path]] = {}
    if not RASTER_DIR.exists():
        return groups
    for p in sorted(RASTER_DIR.glob("*.tif")):
        parts = p.stem.lower().split("_")
        role = parts[-1] if parts[-1] in ("ortho", "chm", "dtm", "dsm") else "other"
        pid = parts[0]
        groups.setdefault(pid, {})[role] = p
    return groups


def _sql_in(col: str, values: Sequence[str]) -> str:
    """Safe SQL IN() clause for catalog filtering (identifier-quoted, literal-escaped)."""
    vals = ", ".join("'" + str(v).replace("'", "''") + "'" for v in values)
    return f'"{col}" IN ({vals})'


def _project_payload(pid: str, verbose: bool = True) -> dict:
    groups = _raster_roles()
    if pid not in groups:
        raise HTTPException(404, f"project {pid} has no rasters on disk")
    prov_p = RASTER_DIR / f"{pid}.provenance.json"
    prov = json.loads(prov_p.read_text()) if prov_p.exists() else {}
    rasters = []
    for role, path in groups[pid].items():
        try:
            info: RasterInfo = raster_mod.describe(path, role=role)
            rasters.append(info.model_dump())
        except Exception as e:  # unreadable raster must not kill the route
            rasters.append({"path": str(path), "role": role, "error": str(e)})
    payload = {
        "id": pid,
        "label": prov.get("label", pid),
        "mission_id": prov.get("mission_id"),
        "plot_ids": prov.get("plot_ids", []),
        "license": prov.get("license"),
        "attribution": prov.get("attribution"),
        "source_urls": prov.get("source_urls", []),
        "capture_date": prov.get("capture_date"),
        "crs_original": prov.get("crs_original"),
        "notes": prov.get("notes"),
        "rasters": rasters,
    }
    if not verbose:
        payload.pop("rasters")
    return payload


@app.get("/api/projects")
def projects() -> list[dict]:
    groups = _raster_roles()
    return [_project_payload(pid, verbose=False) for pid in groups]


@app.get("/api/projects/{pid}")
def project(pid: str) -> dict:
    return _project_payload(pid)


@app.get("/api/projects/{pid}/raster/{role}/meta")
def raster_meta(pid: str, role: str) -> dict:
    groups = _raster_roles()
    if pid not in groups or role not in groups[pid]:
        raise HTTPException(404, f"no {role} raster for {pid}")
    return raster_mod.describe(groups[pid][role], role=role).model_dump()


@app.get("/tiles/{pid}/{role}/{z}/{x}/{y}.png")
def tile(pid: str, role: str, z: int, x: int, y: int, hillshade: bool = False) -> Response:
    groups = _raster_roles()
    if pid not in groups or role not in groups[pid]:
        raise HTTPException(404, "raster not found")
    if not (0 <= z <= 24 and 0 <= x < 2**z and 0 <= y < 2**z):
        raise HTTPException(400, "bad tile coords")
    path = groups[pid][role]
    renderer = raster_mod.get_renderer(str(path))
    mode = "rgb" if role == "ortho" else "cmap"
    png = renderer.render_png(z, x, y, mode=mode, hillshade=hillshade)
    if png is None:
        raise HTTPException(404, "tile outside extent")
    return Response(content=png, media_type="image/png",
                    headers={"Cache-Control": "public, max-age=3600"})


@app.get("/api/projects/{pid}/ground.geojson")
def ground_geojson(pid: str, plot_id: Optional[str] = None) -> JSONResponse:
    """Real ground-reference stems (OFO field survey) for a project's plot."""
    trees_p = CATALOG / "ofo_ground-reference_trees.gpkg"
    plots_p = CATALOG / "ofo_ground-reference_plots.gpkg"
    if not trees_p.exists():
        raise HTTPException(404, "ground reference catalog missing")
    import geopandas as gpd

    prov_p = RASTER_DIR / f"{pid}.provenance.json"
    prov = json.loads(prov_p.read_text()) if prov_p.exists() else {}
    if plot_id and plot_id not in prov.get("plot_ids", []):
        raise HTTPException(404, "plot outside project")
    plot_ids = [plot_id] if plot_id else prov.get("plot_ids", [])
    if not plot_ids:
        raise HTTPException(404, f"no plot ids known for {pid}")
    # ``filters={...}`` is silently ignored by the GPKG driver, which used to
    # return every stem in the catalog; use an SQL WHERE clause instead.
    gdf = gpd.read_file(trees_p, where=_sql_in("plot_id", plot_ids))
    gdf = gdf.to_crs("EPSG:4326")
    keep = [c for c in ("plot_id", "subplot_id", "height", "dbh", "species_code",
                        "live_dead", "crown_width_1", "crown_width_2") if c in gdf.columns]
    gdf = gdf[keep + ["geometry"]]
    gj = json.loads(gdf.to_json())
    gj["metadata"] = {
        "kind": "ofo_ground_reference_survey",
        "source": str(trees_p.name),
        "n_stems": len(gj["features"]),
        "caveats": [
            "Ground survey predates or postdates imagery; stem points are NOT co-registered sub-metre.",
            "Heights blank where the field survey did not measure them.",
            "Detected crowns from above do not equal surveyed stems on the ground.",
        ],
    }
    return JSONResponse(gj)


@app.get("/api/projects/{pid}/plots.geojson")
def plots_geojson(pid: str) -> JSONResponse:
    plots_p = CATALOG / "ofo_ground-reference_plots.gpkg"
    if not plots_p.exists():
        raise HTTPException(404, "plots catalog missing")
    import geopandas as gpd

    prov_p = RASTER_DIR / f"{pid}.provenance.json"
    prov = json.loads(prov_p.read_text()) if prov_p.exists() else {}
    plot_ids = prov.get("plot_ids", [])
    if not plot_ids:
        raise HTTPException(404, "no plot ids known")
    gdf = gpd.read_file(plots_p, where=_sql_in("plot_id", plot_ids)).to_crs("EPSG:4326")
    keep = [c for c in ("plot_id", "project_name", "investigator_names", "license_short",
                        "survey_date", "survey_date_approx", "plot_area_ha", "min_dbh",
                        "top_species", "withhold_from_training") if c in gdf.columns]
    gdf = gdf[keep + ["geometry"]]
    return JSONResponse(json.loads(gdf.to_json()))


@app.get("/api/projects/{pid}/runs")
def runs(pid: str) -> list[dict]:
    """Our own detection runs that have actually completed on disk."""
    out = []
    if DETECT_DIR.exists():
        for p in sorted(DETECT_DIR.glob(f"{pid}*.geojson")):
            meta_p = p.with_suffix(".meta.json")
            if meta_p.exists():
                try:
                    out.append(json.loads(meta_p.read_text()))
                except json.JSONDecodeError:
                    pass
    return out


@app.get("/api/projects/{pid}/detections/{run_id}.geojson")
def detections(pid: str, run_id: str) -> JSONResponse:
    p = DETECT_DIR / f"{run_id}.geojson"
    if not p.exists() or not p.name.startswith(pid):
        raise HTTPException(404, "run output not found")
    return JSONResponse(json.loads(p.read_text()))


@app.get("/")
def index() -> FileResponse:
    idx = FRONTEND / "index.html"
    if not idx.exists():
        return JSONResponse({"app": "TreeMap AI backend", "ui": "frontend/index.html missing"}, status_code=200)
    return FileResponse(idx)


@app.get("/walk")
def walk_sheet() -> FileResponse:
    return FileResponse(FRONTEND / "walk.html")
