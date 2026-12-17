"""Bounded marker flood on a canopy height grid. Input units are metres."""
import heapq
import math

import numpy as np
from scipy import ndimage

from scripts.canopy import crowns


def segment(grid, resolution, *, floor=2., separation=2., radius=6., sigma=.35,
            min_area=1., max_peaks=10000):
    dx, dy = resolution
    if (grid.ndim != 2 or not grid.size or grid.size > 4194304 or
            not all(math.isfinite(v) and v > 0 for v in (dx,dy,floor,separation,radius,min_area))
            or not math.isfinite(sigma) or sigma < 0 or not 1 <= max_peaks <= 10000):
        raise ValueError("invalid grid or segmentation limits")
    valid = np.isfinite(grid)
    blur = (sigma/dy, sigma/dx)
    surface = ndimage.gaussian_filter(np.where(valid, grid, 0.).astype(float), blur)
    surface /= np.maximum(ndimage.gaussian_filter(valid.astype(float), blur), 1e-12)
    mask = valid & (grid >= floor) & (surface >= floor)
    seeds = list(crowns(grid, resolution, min_height=floor, smooth_m=sigma,
                        sep_m=separation, max_crown_m=radius, max_peaks=max_peaks+1))
    if len(seeds) > max_peaks:
        raise ValueError("too many seeds, reduce window")
    labels = np.zeros(grid.shape, np.int32)
    h,w = grid.shape
    queue = []
    for i,(x,y,z,_,_) in enumerate(seeds,1):
        if mask[y,x]:
            labels[y,x] = i
            heapq.heappush(queue,(-z,0.,i,y,x))
    clipped = set()
    while queue:
        neg_level, _, i, y, x = heapq.heappop(queue)
        sx,sy = seeds[i-1][:2]
        for r,c in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if not (0 <= r < h and 0 <= c < w) or not mask[r,c] or labels[r,c]:
                continue
            distance = math.hypot((c-sx)*dx,(r-sy)*dy)
            if distance > radius:
                clipped.add(i)
                continue
            labels[r,c] = i
            heapq.heappush(queue,(max(neg_level,-surface[r,c]),distance,i,r,c))
    near_missing = ndimage.binary_dilation(~valid)
    records = {}
    for i,window in enumerate(ndimage.find_objects(labels),1):
        if window is None:
            continue
        rows,cols = window
        region = labels[window] == i
        area = float(region.sum())*dx*dy
        if area < min_area:
            labels[window][region] = 0
            continue
        flags = []
        if rows.start == 0 or cols.start == 0 or rows.stop == h or cols.stop == w:
            flags.append("window_edge")
        if near_missing[window][region].any():
            flags.append("nodata_edge")
        if i in clipped:
            flags.append("radius_limit")
        records[i] = dict(boundary_type="estimated_chm", crown_area_m2=area,
                          equiv_crown_diameter_m=2*math.sqrt(area/math.pi),
                          max_chm_height_m=float(grid[window][region].max()),
                          prediction_confidence=None, qa=flags)
    return labels, records
