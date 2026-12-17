"""Polygonize a bounded canopy height chip with GDAL. Invoke via python -m aerial.polygons."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import uuid

import numpy as np
from osgeo import gdal, ogr, osr

from .segment import segment


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024*1024),b""):
            h.update(block)
        return h.hexdigest()


def extract(path, window=None, **params):
    gdal.UseExceptions()
    ds = gdal.Open(str(path))
    crs = ds.GetSpatialRef()
    gt = ds.GetGeoTransform()
    if (not crs or not crs.IsProjected() or not math.isclose(crs.GetLinearUnits(),1.)
            or gt[1] <= 0 or gt[5] >= 0 or gt[2] or gt[4]):
        raise ValueError("north-up projected metre grid required")
    x,y,w,h = window or (0,0,ds.RasterXSize,ds.RasterYSize)
    if (min(x,y)<0 or min(w,h)<1 or w*h>4194304 or x+w>ds.RasterXSize or y+h>ds.RasterYSize):
        raise ValueError("choose an in-bounds window of up to 4194304 cells")
    band = ds.GetRasterBand(1)
    if band.GetUnitType().lower() not in ("","m","metre","meter","meters","metres"):
        raise ValueError("expected heights in metres")
    grid = band.ReadAsArray(x,y,w,h).astype(float)
    grid[band.GetMaskBand().ReadAsArray(x,y,w,h)==0] = np.nan
    scale = band.GetScale()
    grid = grid*(1 if scale is None else scale)+(band.GetOffset() or 0)
    labels, records = segment(grid,(gt[1],-gt[5]),**params)
    mem = gdal.GetDriverByName("MEM").Create("",w,h,1,gdal.GDT_Int32)
    mem.SetGeoTransform((gt[0]+x*gt[1],gt[1],0,gt[3]+y*gt[5],0,gt[5]))
    mem.SetSpatialRef(crs)
    src = mem.GetRasterBand(1)
    src.WriteArray(labels)
    src.SetNoDataValue(0)
    vectors = ogr.GetDriverByName("Memory").CreateDataSource("")
    layer = vectors.CreateLayer("crowns",crs,ogr.wkbPolygon)
    layer.CreateField(ogr.FieldDefn("label",ogr.OFTInteger))
    if gdal.Polygonize(src,src.GetMaskBand(),layer,0,[]) != 0:
        raise ValueError("polygonization failed")
    target = osr.SpatialReference()
    target.ImportFromEPSG(4326)
    for srs in (target,crs):
        srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    transform = osr.CoordinateTransformation(crs,target)
    features = []
    for feature in layer:
        i = feature.GetField("label")
        props = records.pop(i)
        polygon = feature.GetGeometryRef().Clone()
        if not polygon.IsValid():
            polygon = polygon.MakeValid()
        if (polygon.GetGeometryName() not in ("POLYGON","MULTIPOLYGON") or not polygon.IsValid()
                or not math.isclose(polygon.GetArea(),props["crown_area_m2"],rel_tol=1e-5)):
            raise ValueError("invalid crown geometry or area")
        if polygon.Transform(transform) != 0 or not polygon.IsValid():
            raise ValueError("invalid transformed polygon")
        props["candidate_id"] = i
        features.append(dict(type="Feature",geometry=json.loads(polygon.ExportToJson()),
                             properties=props))
    if records:
        raise ValueError("missing geometry")
    return features, dict(window=[x,y,w,h],crs=crs.ExportToWkt(),sha256=digest(path),
                          height_units=band.GetUnitType() or "metres assumed")


def publish(project, path, out, window=None, attribution="", **params):
    if not re.fullmatch("[a-z0-9]+",project):
        raise ValueError("use a lowercase project key")
    features, provenance = extract(path,window,**params)
    now = datetime.now(timezone.utc)
    run = f"{project}_crowns_{uuid.uuid4().hex}"
    meta = dict(run_id=run,created_utc=now.isoformat(),status="succeeded",
                method="chm_marker_flood_v1",model_id="chm_marker_flood_v1",
                n_features=len(features),input=provenance,params=params,attribution=attribution,
                limitations=["Window and radius can truncate boundaries","No individual stem confirmation"])
    out.mkdir(exist_ok=True,parents=True)
    data = dict(type="FeatureCollection",metadata=meta,features=features)
    (out/(run+".geojson")).write_text(json.dumps(data,allow_nan=False))
    tmp = out/(run+".tmp")
    tmp.write_text(json.dumps(meta,allow_nan=False))
    tmp.rename(out/(run+".meta.json"))
    return run


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project")
    p.add_argument("chm",type=Path)
    p.add_argument("--window",nargs=4,type=int,metavar=("X","Y","WIDTH","HEIGHT"))
    p.add_argument("--attribution",required=True)
    for k,v in dict(floor=2.,separation=2.,radius=6.,sigma=.35,min_area=1.).items():
        p.add_argument("--"+k.replace("_","-"),type=float,default=v)
    a = vars(p.parse_args())
    out = Path(__file__).resolve().parents[1]/"data/derived/detections"
    print(publish(a.pop("project"),a.pop("chm"),out,**a))
