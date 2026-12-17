"""Pydantic contracts mirroring docs/SCHEMA.md.

Hard rule: nullable measurement fields default to ``None`` and are never
silently filled with a plausible-looking number. Species/health stay null
unless a real, specific model produced them.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

DetectionSource = Literal["model", "geometric", "ofo_baseline"]
WGS84_LABEL = "EPSG:4326"


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Provenance(BaseModel):
    """What a raster/run actually came from."""

    catalog_version: Optional[str] = None
    mission_id: Optional[str] = None
    plot_ids: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)
    downloaded_at: Optional[str] = None
    license: Optional[str] = None
    attribution: Optional[str] = None
    withheld_from_training: Optional[bool] = None
    capture_date: Optional[str] = None
    crs_original: Optional[str] = None
    gsd_m: Optional[float] = None
    notes: Optional[str] = None


class RasterInfo(BaseModel):
    path: str
    role: Literal["ortho", "chm", "dtm", "dsm", "other"]
    crs: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    bounds_wgs84: Optional[list[float]] = None  # [w, s, e, n]
    bounds_projected: Optional[list[float]] = None
    band_count: Optional[int] = None
    dtypes: list[str] = Field(default_factory=list)
    nodata: list[Optional[float]] = Field(default_factory=list)
    res_m: Optional[list[float]] = None
    sha256: Optional[str] = None


class Detection(BaseModel):
    tree_id: str
    geometry_label: Literal["bbox_rectangle", "point", "polygon"]
    source: DetectionSource
    model_id: Optional[str] = None
    model_revision: Optional[str] = None
    model_score: Optional[float] = None
    score_meaning: Optional[str] = None
    height_m: Optional[float] = None
    height_method: Optional[str] = None
    height_source_id: Optional[str] = None
    crown_bbox_width_m: Optional[float] = None
    crown_bbox_length_m: Optional[float] = None
    crown_polygon_area_m2: Optional[float] = None
    species: Optional[str] = None
    health: Optional[str] = None
    quality_flags: list[str] = Field(default_factory=list)
    run_id: Optional[str] = None
    crs: str = WGS84_LABEL


class Run(BaseModel):
    run_id: str
    mode: str
    status: Literal["running", "succeeded", "failed", "cancelled"] = "running"
    started_at: str = Field(default_factory=utcnow)
    finished_at: Optional[str] = None
    input_files: list[str] = Field(default_factory=list)
    command: Optional[str] = None
    options: dict[str, Any] = Field(default_factory=dict)
    versions: dict[str, Any] = Field(default_factory=dict)
    output_files: list[str] = Field(default_factory=list)
    exit_code: Optional[int] = None
    warnings: list[str] = Field(default_factory=list)
    counts: dict[str, int] = Field(default_factory=dict)


class Validation(BaseModel):
    project_id: str
    status: Literal["pending_registration", "pending_criteria", "computed"]
    plot_ids: list[str] = Field(default_factory=list)
    eligible_reference_count: Optional[int] = None
    prediction_count: Optional[int] = None
    matched_count: Optional[int] = None
    distance_threshold_m: Optional[float] = None
    recall: Optional[float] = None
    precision: Optional[float] = None
    registration_offset_m: Optional[float] = None
    caveats: list[str] = Field(default_factory=list)


class Project(BaseModel):
    id: str
    label: str
    mission_id: Optional[str] = None
    plot_ids: list[str] = Field(default_factory=list)
    attribution: Optional[str] = None
    license: Optional[str] = None
    withheld: Optional[bool] = None
    catalog_version: Optional[str] = None
    capture_date: Optional[str] = None
    surveyed_date: Optional[str] = None
    crs_original: Optional[str] = None
    crs_analysis: Optional[str] = None
    bounds_wgs84: Optional[list[float]] = None
    rasters: list[RasterInfo] = Field(default_factory=list)
    runs: list[Run] = Field(default_factory=list)
    quality_flags: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utcnow)
