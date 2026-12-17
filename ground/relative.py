"""Calibrated central fisheye geometry. Inputs are matched pixels on a single lens."""
from dataclasses import dataclass

import numpy as np


def unit(v):
    norm = np.linalg.norm(v, axis=-1, keepdims=True)
    if np.any(norm < 1e-12) or not np.isfinite(norm).all():
        raise ValueError("invalid direction")
    return v/norm


@dataclass(frozen=True)
class Lens:
    # Equidistant with a single radial term. No camera-specific defaults.
    cx: float
    cy: float
    focal: float
    k: float
    limit: float

    def __post_init__(self):
        if (not np.isfinite([self.cx, self.cy, self.focal, self.k, self.limit]).all()
                or self.focal <= 0 or not 0 < self.limit < np.pi
                or 1+3*self.k*self.limit**2 <= 0):
            raise ValueError("invalid lens profile")

    def radius(self, theta):
        return self.focal*theta*(1+self.k*theta**2)

    def project(self, points):
        rays = unit(np.asarray(points, dtype=float))
        theta = np.arccos(np.clip(rays[:,2], -1, 1))
        if np.any(theta > self.limit):
            raise ValueError("outside calibrated cone")
        az = np.arctan2(rays[:,1], rays[:,0])
        return [self.cx, self.cy]+self.radius(theta)[:,None]*np.c_[np.cos(az), np.sin(az)]

    def rays(self, pixels):
        xy = np.asarray(pixels, dtype=float)-[self.cx, self.cy]
        radius = np.linalg.norm(xy, axis=1)
        if not np.isfinite(radius).all() or np.any(radius > self.radius(self.limit)+1e-8):
            raise ValueError("outside calibrated circle")
        lo, hi = np.zeros_like(radius), np.full_like(radius, self.limit)
        for _ in range(48):
            mid = (lo+hi)/2
            below = self.radius(mid) < radius
            lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
        az = np.arctan2(xy[:,1], xy[:,0])
        return np.c_[np.sin(lo)*np.cos(az), np.sin(lo)*np.sin(az), np.cos(lo)]


def fit(a, b):
    design = (b[:,:,None]*a[:,None,:]).reshape(len(a),9)
    _, singular, vt = np.linalg.svd(design, full_matrices=False)
    if singular[7] < 1e-7:
        raise ValueError("degenerate correspondences")
    u, _, v = np.linalg.svd(vt[-1].reshape(3,3))
    if np.linalg.det(u) < 0:
        u[:,2] *= -1
    if np.linalg.det(v) < 0:
        v[2] *= -1
    return u, v


def consensus(a, b, u, v, tol):
    normals = a @ (u[:,:2] @ v[:2]).T
    size = np.linalg.norm(normals, axis=1)
    return (size > 1e-6) & (abs((normals*b).sum(axis=1)) < tol*size)


def recover(lens, first, second, tol=.003, seed=7):
    """Return rotation, unit translation and verified matches for X2 = R X1 + t."""
    a, b = lens.rays(first), lens.rays(second)
    if a.shape != b.shape or len(a) < 16 or not 0 < tol < .05:
        raise ValueError("need at least 16 matched pairs and an angular tolerance")
    rng = np.random.default_rng(seed)
    best = np.zeros(len(a), dtype=bool)
    for _ in range(350):
        idx = rng.choice(len(a), 10, replace=False)
        try:
            u, v = fit(a[idx], b[idx])
        except ValueError:
            continue
        mask = consensus(a,b,u,v,tol)
        if mask.sum() > best.sum():
            best = mask
    minimum = max(14, int(np.ceil(.6*len(a))))
    if best.sum() < minimum:
        raise ValueError("insufficient consensus")
    u, v = fit(a[best], b[best])
    mask = consensus(a,b,u,v,tol)
    w = np.array([[0,-1,0],[1,0,0],[0,0,1]])
    solutions = []
    for r in (u@w@v, u@w.T@v):
        rotated = a@r.T
        c = (rotated*b).sum(axis=1)
        for t in (u[:,2], -u[:,2]):
            # Positive distances along both rays and at least one degree of parallax.
            da = c*(b@t)-rotated@t
            db = b@t-c*(rotated@t)
            good = mask & (da > 0) & (db > 0) & (abs(c) < np.cos(np.deg2rad(1)))
            if good.sum() >= minimum:
                solutions.append((r, t, good))
    if len(solutions) != 1:
        raise ValueError("ambiguous pose or insufficient parallax")
    return solutions[0]
