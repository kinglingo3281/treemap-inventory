"""Package local register tables with an optional separate WGS84 crown layer."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from osgeo import gdal, ogr, osr


def table(ds,name,columns,rows):
    layer=ds.CreateLayer(name,geom_type=ogr.wkbNone)
    for field,kind in columns:
        if layer.CreateField(ogr.FieldDefn(field,kind)):
            raise ValueError("cannot create field")
    for row in rows:
        feature=ogr.Feature(layer.GetLayerDefn())
        for i,value in enumerate(row):
            if value is not None:
                feature.SetField(i,value)
        if layer.CreateFeature(feature):
            raise ValueError("attribute write failed")


def write(file,records,crowns):
    gdal.UseExceptions()
    ds=gdal.GetDriverByName("GPKG").Create(str(file),0,0,0,gdal.GDT_Unknown)
    try:
        populate(ds,records,crowns)
    finally:
        ds.Close()


def populate(ds,records,crowns):
    string,integer,real=ogr.OFTString,ogr.OFTInteger,ogr.OFTReal
    table(ds,"assets",[("asset_id",string),("active",integer),("revision",integer)],
          ((name,int(a["active"]),records["revision"]) for name,a in records["assets"].items()))
    table(ds,"associations",[("asset_id",string),("observation",string)],
          ((name,obs) for obs,name in records["links"].items()))
    table(ds,"inspections",[("asset_id",string),("revision",integer),("stems",integer),
                            ("dbh_cm",real),("protocol",string)],
          ((name,i["revision"],i["stem_count"],i["dbh_cm"],i["protocol"])
           for name,a in records["assets"].items() for i in a["inspections"]))
    table(ds,"returns",[("task_id",string),("observation",string),("status",string),
                        ("return_evidence",string)],
          ((name,t["observation"],t["status"],t.get("evidence")) for name,t in records["tasks"].items()))
    if crowns is not None:
        meta=crowns["metadata"]
        if (meta.get("method")!="chm_marker_flood_v1" or "crs" in crowns or
                meta["n_features"]!=len(crowns["features"])):
            raise ValueError("expected TreeMap WGS84 crown run")
        srs=osr.SpatialReference()
        srs.ImportFromEPSG(4326)
        srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        layer=ds.CreateLayer("canopy_estimates",srs,ogr.wkbMultiPolygon)
        for field,kind in [("run_id",string),("candidate_id",integer),("area_m2",real),
                           ("height_m",real),("qa",string),("credit",string)]:
            layer.CreateField(ogr.FieldDefn(field,kind))
        seen=set()
        for item in crowns["features"]:
            props=item["properties"]
            geom=ogr.CreateGeometryFromJson(json.dumps(item["geometry"],allow_nan=False))
            if (not geom or geom.IsEmpty() or not geom.IsValid() or
                    geom.GetGeometryName() not in ("POLYGON","MULTIPOLYGON")):
                raise ValueError("invalid canopy geometry")
            west,east,south,north=geom.GetEnvelope()
            if not (-180<=west<=east<=180 and -90<=south<=north<=90):
                raise ValueError("outside geographic range")
            if props["candidate_id"] in seen:
                raise ValueError("duplicate candidate")
            seen.add(props["candidate_id"])
            feature=ogr.Feature(layer.GetLayerDefn())
            feature.SetGeometry(ogr.ForceToMultiPolygon(geom))
            for i,value in enumerate([meta["run_id"],props["candidate_id"],props["crown_area_m2"],
                                      props["max_chm_height_m"],json.dumps(props["qa"]),meta["attribution"]]):
                feature.SetField(i,value)
            if layer.CreateFeature(feature):
                raise ValueError("cannot insert polygon")


def package(records,file,crowns=None):
    ogr.UseExceptions()
    if file.suffix!=".gpkg" or file.exists():
        raise ValueError("choose a new .gpkg file")
    with TemporaryDirectory(dir=file.parent) as tmp:
        staged=Path(tmp)/"export.gpkg"
        write(staged,records,crowns)
        ds=gdal.OpenEx(str(staged),gdal.OF_VECTOR)
        expected={"assets":len(records["assets"]),"associations":len(records["links"]),
                  "inspections":sum(len(a["inspections"]) for a in records["assets"].values()),
                  "returns":len(records["tasks"])}
        if crowns is not None:
            expected["canopy_estimates"]=len(crowns["features"])
        if any(ds.GetLayerByName(k).GetFeatureCount()!=n for k,n in expected.items()):
            raise ValueError("incomplete export")
        ds.Close()
        file.hardlink_to(staged)
    return expected


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("records",type=Path)
    p.add_argument("destination",type=Path)
    p.add_argument("--crowns",type=Path)
    args=p.parse_args()
    print(package(json.loads(args.records.read_text()),args.destination,
                  json.loads(args.crowns.read_text()) if args.crowns else None))
