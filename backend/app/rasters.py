"""Windowed raster access: honest metadata, Web Mercator tiles, point sampling.

Design rules (AGENTS.md #5, #10):
* Metadata is read from the file itself, never assumed.
* Tiles are read as windows through a Web Mercator WarpedVRT; we never load a
  whole orthomosaic into memory or into the browser.
* Nodata stays nodata: it becomes transparent tiles / ``None`` samples, never
  a zero height.
"""
from __future__ import annotations

import math
import threading
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Iterable, Optional, Sequence

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window, from_bounds

from .config import TILE_SIZE
from .models import RasterInfo

_WGS84 = "EPSG:4326"
_transformer_to_wgs84: dict[str, Transformer] = {}


def _to_wgs84(crs: str) -> Transformer:
    key = str(crs)
    if key not in _transformer_to_wgs84:
        _transformer_to_wgs84[key] = Transformer.from_crs(crs, _WGS84, always_xy=True)
    return _transformer_to_wgs84[key]


def bounds_wgs84(src) -> list[float]:
    """Dataset bounds reprojected to lon/lat [w, s, e, n]."""
    b = src.bounds
    t = _to_wgs84(src.crs.to_string())
    # Densify edges so curved-projected edges stay inside the reported box.
    pts = np.linspace(0, 1, 25)
    xs = np.concatenate(
        [
            np.full(pts.shape, b.left),
            np.full(pts.shape, b.right),
            b.left + (b.right - b.left) * pts,
            b.left + (b.right - b.left) * pts,
        ]
    )
    ys = np.concatenate(
        [
            b.top + (b.bottom - b.top) * pts,
            b.top + (b.bottom - b.top) * pts,
            np.full(pts.shape, b.top),
            np.full(pts.shape, b.bottom),
        ]
    )
    lon, lat = t.transform(xs, ys)
    return [float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max())]


def describe(path: str | Path, role: str = "other", sha256: Optional[str] = None) -> RasterInfo:
    """Read actual raster metadata off disk."""
    p = Path(path)
    with rasterio.open(p) as src:
        res = list(src.res) if src.res else None
        res_m: Optional[list[float]] = None
        if res and src.crs and src.crs.is_projected:
            res_m = [float(res[0]), float(res[1])]
        elif res and src.crs and src.crs.is_geographic:
            # Convert degrees to approximate metres at the centre latitude.
            c = src.bounds.top - (src.bounds.top - src.bounds.bottom) / 2.0
            factor = 111_320.0 * math.cos(math.radians(c))
            res_m = [float(res[0] * factor), float(res[1] * factor)]
        return RasterInfo(
            path=str(p),
            role=role,  # type: ignore[arg-type]
            crs=src.crs.to_string() if src.crs else None,
            width=int(src.width),
            height=int(src.height),
            bounds_wgs84=bounds_wgs84(src),
            bounds_projected=[src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top],
            band_count=int(src.count),
            dtypes=list(src.dtypes),
            nodata=[None if v is None else float(v) for v in src.nodatavals],
            res_m=res_m,
            sha256=sha256,
        )


class TileRenderer:
    """Serve RGBA PNG tiles from one raster (ortho RGB or single-band CHM)."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        self._lock = threading.Lock()
        self._vrt: Optional[WarpedVRT] = None
        self._src = None
        self.info = describe(path)
        b = self.info.bounds_wgs84
        # Tiles the dataset can possibly answer (slightly padded).
        try:
            self._tiles = list(mercantile_tiles(b)) if b else []
        except Exception:  # pragma: no cover - degenerate bounds
            self._tiles = []

    # -- low level ---------------------------------------------------------
    def _open(self) -> WarpedVRT:
        if self._vrt is None:
            self._src = rasterio.open(self.path)
            # Source nodata is honoured from the dataset itself; passing it
            # again via warp_extras only produces GDAL "unsupported option"
            # warnings on rasterio 1.5.
            self._vrt = WarpedVRT(
                self._src,
                crs="EPSG:3857",
                resampling=Resampling.bilinear,
            )
        return self._vrt

    def close(self) -> None:
        with self._lock:
            if self._vrt is not None:
                self._vrt.close()
            if self._src is not None:
                self._src.close()
            self._vrt = None
            self._src = None

    def _read_window(self, z: int, x: int, y: int) -> Optional[np.ndarray]:
        """Read one Web Mercator tile as a masked array, clamped to the dataset.

        ``WarpedVRT`` refuses boundless reads, so we intersect the tile window
        with the VRT extent, read that sub-window, and paste it into a
        nodata-filled canvas at the correct pixel offset. Areas outside the
        dataset therefore stay *masked* (transparent) instead of inventing data
        or raising a 500.
        """
        import mercantile

        vrt = self._open()
        try:
            tb = mercantile.xy_bounds(x, y, z)
        except Exception:
            return None
        tile_win = from_bounds(tb.left, tb.bottom, tb.right, tb.top, transform=vrt.transform)
        if tile_win.width <= 0 or tile_win.height <= 0:
            return None
        if tile_win.width > 40000 or tile_win.height > 40000:
            return None  # absurd zoom mismatch; let the client zoom in

        # Tile extent in VRT pixel space, then clamped to real raster extent.
        c0, r0 = tile_win.col_off, tile_win.row_off
        c1, r1 = c0 + tile_win.width, r0 + tile_win.height
        cc0, rr0 = max(c0, 0.0), max(r0, 0.0)
        cc1, rr1 = min(c1, float(vrt.width)), min(r1, float(vrt.height))
        if cc1 <= cc0 or rr1 <= rr0:
            return None

        # Keep roughly one screenful of pixels per tile at any zoom.
        out_w = max(8, min(int(math.ceil(tile_win.width)), TILE_SIZE * 2))
        out_h = max(8, min(int(math.ceil(tile_win.height)), TILE_SIZE * 2))

        full = np.ma.masked_all((vrt.count, out_h, out_w), dtype=np.float64)
        sx = out_w / float(tile_win.width)
        sy = out_h / float(tile_win.height)
        ox = int(round((cc0 - c0) * sx))
        oy = int(round((rr0 - r0) * sy))
        sw = int(round((cc1 - cc0) * sx))
        sh = int(round((rr1 - rr0) * sy))
        ox = max(0, min(ox, out_w - 1))
        oy = max(0, min(oy, out_h - 1))
        sw = max(1, min(sw, out_w - ox))
        sh = max(1, min(sh, out_h - oy))

        sub = vrt.read(
            window=Window(cc0, rr0, cc1 - cc0, rr1 - rr0),
            masked=True,
            out_shape=(vrt.count, sh, sw),
        ).astype("float64")
        full[:, oy : oy + sh, ox : ox + sw] = sub
        return full

    # -- public ------------------------------------------------------------
    def render_png(self, z: int, x: int, y: int, mode: str = "rgb", hillshade: bool = False) -> Optional[bytes]:
        """Return a PNG for the tile, or ``None`` when fully outside extent."""
        with self._lock:
            data = self._read_window(z, x, y)
        if data is None:
            return None
        if data.shape[0] >= 4:
            # OFO orthomosaics ship RGBA: band 4 is a real alpha channel
            # (0 = outside the flight polygon). Fold it into the nodata mask
            # so those areas stay transparent instead of black.
            a4 = np.ma.getdata(data)[3]
            data.mask = np.logical_or(
                np.ma.getmaskarray(data), np.broadcast_to(a4 <= 0, data.shape)
            )
        mask = data.mask
        if mask.all():
            return None
        if mode == "rgb":
            rgb = np.transpose(data[:3].astype("float64"), (1, 2, 0))
            # Masked/NaN pixels are transparent via alpha; sanitise first so the
            # uint8 cast below cannot raise "invalid value encountered in cast".
            rgb = np.nan_to_num(rgb, nan=0.0, posinf=255.0, neginf=0.0)
            # 8-bit data is used directly; 16-bit is stretched by its actual max.
            if rgb.max() > 255:
                hi = np.nanpercentile(rgb[~mask[:3].any(axis=0)], 99.5) if (~mask[:3].any(axis=0)).any() else 65535.0
                rgb = np.clip(rgb / max(float(hi), 1.0) * 255.0, 0, 255)
            alpha = np.where(np.any(mask[:3], axis=0), 0, 255).astype("uint8")
            out = np.dstack([rgb.astype("uint8"), alpha])
        else:
            band = data[0].astype("float64")
            valid = ~mask[0] & np.isfinite(band) & (band > -900)
            lo, hi = 0.0, max(float(np.nanmax(np.where(valid, band, np.nan)) or 0.0), 1.0)
            t = np.clip((band - lo) / (hi - lo), 0, 1)
            if hillshade and valid.any() and band.shape[0] > 2:
                gy, gx = np.gradient(band)
                shade = np.clip(1.0 - (gx * 0.6 + gy * 0.35), 0.35, 1.35)
            else:
                shade = np.ones_like(t)
            r = np.clip((0.15 + 0.75 * t) * shade, 0, 1)
            g = np.clip((0.45 + 0.45 * (1 - abs(t - 0.5) * 2)) * shade, 0, 1)
            b = np.clip((0.15 + 0.6 * (1 - t)) * shade, 0, 1)
            alpha = np.where(valid, 226, 0).astype("uint8")
            out = np.dstack([(r * 255).astype("uint8"), (g * 255).astype("uint8"), (b * 255).astype("uint8"), alpha])
        img = Image.fromarray(out, mode="RGBA")
        buf = BytesIO()
        img.save(buf, format="PNG", optimize=False, compress_level=3)
        return buf.getvalue()


def mercantile_tiles(bounds_wgs84: Sequence[float], zoom: int = 14) -> list[tuple[int, int, int]]:
    import mercantile

    w, s, e, n = bounds_wgs84
    return [(t.z, t.x, t.y) for t in mercantile.tiles(w, s, e, n, zooms=[zoom])]


@lru_cache(maxsize=8)
def get_renderer(path: str) -> TileRenderer:
    return TileRenderer(path)


def sample_points(
    path: str | Path,
    points_wgs84: Iterable[tuple[float, float]],
    band: int = 1,
    nodata_is_zero: bool = False,
) -> list[Optional[float]]:
    """Sample a raster at lon/lat points using the *actual* geotransform.

    Returns ``None`` for nodata / outside-extinct samples. If ``nodata_is_zero``
    is set, a 0.0 value is still reported as 0.0; the caller decides meaning.
    """
    pts = list(points_wgs84)
    if not pts:
        return []
    with rasterio.open(path) as src:
        t = Transformer.from_crs(_WGS84, src.crs, always_xy=True)
        lons = np.array([p[0] for p in pts])
        lats = np.array([p[1] for p in pts])
        xs, ys = t.transform(lons, lats)
        b = src.bounds
        inside = (xs >= b.left) & (xs <= b.right) & (ys >= b.bottom) & (ys <= b.top)
        tr = src.transform
        # Inverse affine, applied to arrays: col/row = A^-1 . (x - x0, y - y0)
        det = tr.a * tr.e - tr.b * tr.d
        dx = xs - tr.c
        dy = ys - tr.f
        cols = np.asarray((tr.e * dx - tr.b * dy) / det, dtype="int64")
        rows = np.asarray((-tr.d * dx + tr.a * dy) / det, dtype="int64")
        data = src.read(band)
        nodata = src.nodata
        h, w = data.shape
        out: list[Optional[float]] = []
        for i in range(len(pts)):
            if not inside[i]:
                out.append(None)
                continue
            c, r = int(cols[i]), int(rows[i])
            if c < 0 or r < 0 or c >= w or r >= h:
                out.append(None)
                continue
            v = float(data[r, c])
            if not np.isfinite(v):
                out.append(None)
            elif nodata is not None and np.isclose(v, nodata):
                out.append(None)
            elif v <= -900:
                out.append(None)
            else:
                out.append(v)
        return out
