import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from aerial.segment import segment

try:
    from osgeo import gdal, osr, ogr
    from aerial.polygons import extract, publish
except ImportError:
    gdal = None


def patch():
    y,x = np.indices((70,90))
    surface = np.maximum(20-.13*(x-26)**2-.25*(y-30)**2,18-.2*(x-48)**2-.12*(y-30)**2)
    surface[29:31,23] = np.nan
    return surface


class Segments(unittest.TestCase):
    def test_support(self):
        z = patch()
        labels, records = segment(z,(.5,.25),sigma=0,radius=20)
        self.assertEqual(len(records),2)
        self.assertTrue(np.array_equal(labels>0,z>=2))
        self.assertAlmostEqual(sum(p["crown_area_m2"] for p in records.values()),(z>=2).sum()*.125)
        self.assertIn("nodata_edge",records[labels[30,26]]["qa"])

    def test_bounds(self):
        labels,records = segment(patch()[:,26:],(.5,.25),sigma=0,radius=2)
        self.assertIn("window_edge",records[labels[30,0]]["qa"])
        self.assertIn("radius_limit",records[labels[30,0]]["qa"])

    def test_missing(self):
        self.assertFalse(segment(np.full((5,5),np.nan),(1,1))[1])
        with self.assertRaises(ValueError):
            segment(patch(),(1,1),max_peaks=1)


@unittest.skipUnless(gdal, "optional GDAL Python bindings")
class PolygonIO(unittest.TestCase):
    def setUp(self):
        gdal.UseExceptions()
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"chip.tif"
        ds = gdal.GetDriverByName("GTiff").Create(str(self.path),90,70,1,gdal.GDT_Float32)
        srs = osr.SpatialReference()
        srs.ImportFromEPSG(32618)
        ds.SetSpatialRef(srs)
        ds.SetGeoTransform((500000,.5,0,4300000,0,-.25))
        band = ds.GetRasterBand(1)
        band.SetNoDataValue(-9999)
        band.WriteArray(np.nan_to_num(patch(),nan=-9999))
        ds = None

    def test_validity_area_and_window_offset(self):
        features,_ = extract(self.path,[10,10,60,50],sigma=0,radius=20)
        self.assertEqual(len(features),2)
        srs = osr.SpatialReference()
        srs.ImportFromEPSG(32618)
        source = osr.SpatialReference()
        source.ImportFromEPSG(4326)
        source.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        for f in features:
            poly = ogr.CreateGeometryFromJson(json.dumps(f["geometry"]))
            self.assertTrue(poly.IsValid())
            self.assertGreater(poly.GetGeometryRef(0).GetPointCount(),10)
            poly.Transform(osr.CoordinateTransformation(source,srs))
            self.assertAlmostEqual(poly.GetArea(),f["properties"]["crown_area_m2"],places=4)
            self.assertAlmostEqual(poly.Centroid().GetY(),4300000-30.5*.25,delta=.05)

    def test_output(self):
        run = publish("abc",self.path,self.path.parent)
        meta = json.loads((self.path.parent/(run+".meta.json")).read_text())
        self.assertEqual(meta["n_features"],2)
        with self.assertRaises(ValueError):
            extract(self.path,[20,0,90,1])

    def test_separate_register(self):
        from inventory.geopackage import package
        run = publish("test",self.path,self.path.parent,attribution="generated")
        crowns = json.loads((self.path.parent/(run+".geojson")).read_text())
        records = dict(revision=2,assets={"T1":dict(active=True,inspections=[
            dict(revision=2,stem_count=1,dbh_cm=None,protocol=None)])},links={"A":"T1"},tasks={})
        dest = self.path.parent/"survey.gpkg"
        self.assertEqual(package(records,dest,crowns)["canopy_estimates"],2)
        ds = ogr.Open(str(dest))
        self.assertEqual(ds.GetLayerByName("assets").GetGeomType(),ogr.wkbNone)
        self.assertEqual(ds.GetLayerByName("assets").GetNextFeature()["asset_id"],"T1")
        self.assertIsNone(ds.GetLayerByName("inspections").GetNextFeature()["dbh_cm"])
        layer = ds.GetLayerByName("canopy_estimates")
        self.assertEqual(layer.GetSpatialRef().GetAuthorityCode(None),"4326")
        first = layer.GetNextFeature()
        self.assertTrue(-76 < first.GetGeometryRef().Centroid().GetX() < -74)
        with self.assertRaises(ValueError):
            package(records,dest,crowns)
        for ring in crowns["features"][0]["geometry"]["coordinates"]:
            for pt in ring:
                pt[0]+=300
        invalid = self.path.parent/"invalid.gpkg"
        with self.assertRaises(ValueError):
            package(records,invalid,crowns)
        self.assertFalse(invalid.exists())
