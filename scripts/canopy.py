"""Metric peak selection on an orthogonal, projected canopy-height grid."""
import math
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree


def crowns(grid, resolution, *, min_height, smooth_m, max_crown_m, sep_m, max_peaks):
    """Yield peak column, row, smoothed height, half-open bounds and valid pixel count."""
    dx, dy = resolution
    if not all(math.isfinite(v) and v > 0 for v in (dx, dy, min_height, max_crown_m, sep_m)):
        raise ValueError("Positive finite metre inputs required")
    if smooth_m < 0 or not math.isfinite(smooth_m) or max_peaks < 1:
        raise ValueError("Invalid smoothing or peak limit")
    valid = np.isfinite(grid)
    sigma = (smooth_m / dy, smooth_m / dx)
    # Normalize at missing pixels instead of treating missing canopy as bare ground.
    sm = ndimage.gaussian_filter(np.where(valid, np.maximum(grid, 0), 0.).astype(float), sigma)
    weights = ndimage.gaussian_filter(valid.astype(float), sigma)
    np.divide(sm, weights, out=sm, where=weights > 0)
    sm[~valid] = -np.inf
    local = ndimage.maximum_filter(sm, size=3, mode="nearest")
    rows, cols = np.nonzero((sm == local) & (sm >= min_height))
    cells, peaks = {}, []
    for i in np.argsort(-sm[rows, cols], kind="stable"):
        y, x = int(rows[i]), int(cols[i])
        east, south = x * dx, y * dy
        a, b = math.floor(east / sep_m), math.floor(south / sep_m)
        if any(math.hypot(east - u, south - v) < sep_m
               for j in range(a-1, a+2) for k in range(b-1, b+2)
               for u, v in cells.get((j, k), ())):
            continue
        cells.setdefault((a, b), []).append((east, south))
        peaks.append((x, y, float(sm[y, x])))
        if len(peaks) >= max_peaks:
            break
    if not peaks:
        return
    tree = cKDTree([(x * dx, y * dy) for x, y, _ in peaks])
    heights = np.array([z for _, _, z in peaks])
    h, w = sm.shape
    lo_x, lo_y = np.full(len(peaks), w), np.full(len(peaks), h)
    hi_x, hi_y, count = np.zeros((3, len(peaks)), dtype=int)
    # The tree is global. Each pixel must be assigned only once across strips.
    for first in range(0, h, 256):
        y, x = np.nonzero(sm[first:first+256] >= 0.6 * min_height)
        y += first
        if not len(y):
            continue
        d, idx = tree.query(np.column_stack((x * dx, y * dy)))
        take = (d <= max_crown_m) & (sm[y, x] >= 0.6 * heights[idx])
        idx, x, y = idx[take], x[take], y[take]
        np.minimum.at(lo_x, idx, x)
        np.minimum.at(lo_y, idx, y)
        np.maximum.at(hi_x, idx, x + 1)
        np.maximum.at(hi_y, idx, y + 1)
        np.add.at(count, idx, 1)
    for i, (x, y, z) in enumerate(peaks):
        yield x, y, z, tuple(int(a[i]) for a in (lo_x, lo_y, hi_x, hi_y)), int(count[i])
