# Aerial mapping

There are two entry points. Use the array experiment to understand registration and duplicate views. Use the GeoTIFF workflow for an existing mapped mission. Neither requires an aircraft connected to the workstation.

## 1. Run two simulated flight lines

```sh
python -m aerial.demo captures/flight01
python -m aerial.strip captures/restitch01 captures/flight01/frame-*.png
```

The first command generates a textured scene, extracts ten ordered 320 × 288 chips, reverses direction on the second line, then estimates relative shifts from image content. Only the scorer reads the true positions. The second command independently stitches the exported frames.

| Output | Question it answers |
|---|---|
| frame-00.png through frame-09.png | What did each view capture? |
| registration.json | Where did each image land and how well did the shared pixels correlate? |
| mosaic.png | How do the overlapping views combine? Uncovered pixels have zero alpha |
| coverage.png | How many samples cover each output pixel? The PNG stores raw integer counts and can appear black in a photo viewer |
| synthetic_chm.npy | What simulated height surface is provided independently? |
| candidates.png and candidates.json | Which peaks survived suppression, and which frames contain each peak? Only the demo produces the height grid and candidate layer |

The first frame supplies the initial origin. Remove low-frequency illumination, form the normalized cross-power spectrum, invert it and take the wrapped correlation peak. Compare distinct peaks outside a two-pixel neighbourhood. Verify the common patch with a separate correlation check. Reject low texture, weak matches and ambiguous pairs. Relative displacements accumulate. Shift all origins to a nonnegative canvas and average overlaps. An incorrect join can shift everything downstream.

This experiment expects ordered, equally sized, consistently oriented RGB views with more than half overlap on each axis and translation only. The preview CLI accepts 2–64 small images up to two megapixels each and limits the output canvas to twelve megapixels. Repeated patterns can create false matches. It cannot correct canopy relief, yaw, oblique views, rolling shutter, moving branches or lens distortion. Outputs stay in pixels.

## 2. Analyze a prepared drone survey

The original use case starts with an orthomosaic for visual inspection, a digital terrain model (DTM) for bare ground and a canopy height model (CHM) for above-ground height. Given only a digital surface model (DSM), computing DSM minus DTM would require matched grids, units, dates and vertical references. TreeMap currently consumes a supplied CHM. An RGB-only image cannot fill in absent heights.

Follow [input rights and staging](../docs/DATA.md). With an independently cleared and screened six-digit mission ID, supply the original files before running the staging command.

```sh
python -m pip install -r requirements.txt
python scripts/fetch_ofo_catalog.py
python scripts/select_mission.py
# Inspect candidates, attribution and terms. Stage the authorised source files first.
python scripts/prepare_rasters.py --mission "$MISSION"
python scripts/detect_chm.py --project "$MISSION"
bash scripts/serve_backend.sh
```

The selector looks for small near-nadir RGB missions with eligible overlapping plots. Its 2–40 ha, pitch, image-count, plot-overlap and stem-count limits shortlist development examples. They do not constrain future customer surveys. The staging command records source digests and provenance. The basemap is rendered from local imagery. [API guide](../docs/API.md) covers layers and exports.

For a separate authorized north-up projected metre grid, run `python scripts/detect_chm.py --project Trial01 --chm /path/to/height.tif`. This produces run files under data/derived/detections. It does not register the map automatically. The viewer discovers projects through staged rasters. Use matching lowercase project keys when staging for the viewer.

### Detector v2

1. Read one masked band and check the grid orientation and projected metre units. Validate vertical units independently. Smooth valid heights with Gaussian weights, normalized for missing cells.
2. Find local height maxima. Suppress nearby lower peaks in metric space, even when horizontal and vertical pixel sizes differ. Defaults are 1.5 m minimum height, 0.5 m smoothing sigma, 0.8 m separation and 200,000 maximum peaks.
3. Assign each qualifying cell once to its nearest surviving peak. Keep support within the default 4 m radius and at least 60% of peak height. Require four supporting cells in the GeoTIFF export. Support need not form a connected crown.
4. Transform the bounding corners and peak centre to WGS84 longitude and latitude. Write GeoJSON and run metadata. The reported width is the larger box dimension. The centre fields refer to the peak. Height is smoothed. Diameter at breast height, condition and species cannot be inferred from the box.

## 3. Original raw-photo route to build

Plan a back-and-forth grid over an authorized target with a margin for turns and edge reconstruction. Use consistent near-nadir images and adequate cross-strip and along-track overlap. Simulate a high-overlap baseline first. For a flat test surface, along-track step equals footprint length times one minus forward overlap. Lateral step uses footprint width and side overlap. Trigger period equals along-track step divided by ground speed. Use the highest expected canopy elevation when testing the smallest image footprint. Treat these as planning calculations, never as flight control.

Preserve full-resolution stills, camera model, original frame IDs, capture times and optional navigation logs. When only video exists, use exposure times, motion, blur and spatial overlap to select keyframes. Keep neighbouring frames around turns and gaps. Test metadata-free inputs as well as tagged ones. Prefer mapping originals over a compressed live display feed.

Build a feature graph across neighbouring images and intersecting flight lines. Explicitly separate disconnected components. Estimate intrinsics, distortion and poses through structure from motion and robust bundle adjustment. Keep a local model where scale or alignment is unknown. Evaluate an OpenDroneMap or COLMAP adapter on a bounded authorized block. Keep a manifest of pose support, discarded frames, residuals and software versions. Empty or disconnected reconstructions should remain failures.

Produce a dense cloud, classify sufficient ground support for a terrain estimate, derive a surface and orthorectify source pixels. Inspect seams, doubled crowns, holes and warped edges. Without visible ground beneath dense canopy, flag uncertain terrain and suppress unreliable heights. Compare to held-out geometry and prepared imagery. Test known scale separately from coordinate alignment. Deliver a 2D inspection map and a linked 3D view only after that path works.

## 4. Crown and RGB extensions

Retain existing bounds for comparison. Segment real canopy cells from peak markers, polygonize in the native grid, validate topology, measure projected area and distinguish equivalent crown diameter from trunk diameter. Run an independent RGB detector on licensed image chips, apply the crop transform, deduplicate tile boundaries and retain scores only from the model that produced them. Compare conflicts against individual examples before attempting fusion. See [original polygon specification](../docs/archive/ARC_V02_GEOMETRY.md).

## 5. Bounded crown segmentation

Use a Python interpreter containing NumPy, SciPy and matching GDAL Python bindings with GEOS support. The optional command was exercised under the Linux system Python with GDAL 3.10.3. An environment with Rasterio alone may lack the osgeo module.

```sh
python -m aerial.polygons trial01 /path/to/canopy.tif --window 0 0 512 512 --attribution "Approved source and terms"
```

Supply an actual project key matching a staged raster and a valid pixel window in x, y, width, height order. The command accepts north-up projected grids in metres, up to 4,194,304 cells per run. Verify vertical units independently if the band lacks a unit label. Mask invalid cells. Scale and offset are applied before thresholding.

The marker flood begins at separated maxima. A priority queue grows connected regions across the smoothed canopy surface. Missing and low cells remain excluded. The algorithm caps the distance from the seed and discards regions below the minimum area. The default settings are a 2 m height floor, 2 m separation, 6 m maximum radius, 0.35 m Gaussian sigma and 1 m² minimum area. Sensitivity depends on tree size and pixel spacing. Flags indicate possible boundary truncation at a window, missing cell or radius limit.

GDAL traces the labeled cells in the window's native grid. The exporter checks projected area against the cell count before transforming to WGS84. The equivalent diameter describes a circle with the same crown area. It is unrelated to trunk diameter. Candidate IDs are scoped to a run. Never sum adjacent chip counts without reconciling shared edges.

The viewer offers separate run selectors for these estimated polygons and original peak boxes. Compare their footprints on the same map. Overlay the reference layer only after checking dates and registration. The generated GeoTIFF test checks irregular boundaries, holes, area and the window offset. It does not establish botanical validity or reproduce the original mission.
