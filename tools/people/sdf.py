"""Small sculpting kit: shapes as distance fields, blended softly, then turned into a mesh."""
import numpy as np
from skimage import measure
f4 = np.float32
def P3(X, Y, Z): return np.stack([X, Y, Z], -1).astype(f4)
def sph(p, c, r): return np.sqrt(((p - np.array(c, f4)) ** 2).sum(-1)) - r
def ell(p, c, r, R=None):
    q = p - np.array(c, f4)
    if R is not None: q = q @ np.asarray(R, f4)
    r = np.array(r, f4); k0 = np.sqrt(((q / r) ** 2).sum(-1)); k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1)) + 1e-9; return k0 * (k0 - 1) / k1
def cone(p, a, b, ra, rb):
    a, b = np.array(a, f4), np.array(b, f4); pa, ba = p - a, b - a; h = np.clip((pa @ ba) / (ba @ ba), 0, 1); return np.sqrt(((pa - h[..., None] * ba) ** 2).sum(-1)) - (ra + (rb - ra) * h)
def U(a, b, k=0.):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def I(a, b, k=0.): return -U(-a, -b, k)
def sub(a, b, k=0.): return -U(-a, b, k)      # a without b
def rotm(rx=0, ry=0, rz=0):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]).T @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]).T @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]).T
def grid(lo, hi, h):
    ax = [np.arange(a, b + h, h, dtype=f4) for a, b in zip(lo, hi)]; X, Y, Z = np.meshgrid(*ax, indexing="ij"); return P3(X, Y, Z), ax
def polygonise(fn, lo, hi, h, polish=2):
    p, ax = grid(lo, hi, h); d = fn(p); V, F, _, _ = measure.marching_cubes(d, 0., spacing=(h, h, h)); V = V + np.array([a[0] for a in ax]); F = F[:, ::1]
    for _ in range(polish): n, dv = grad(fn, V); V = V - n * np.clip(dv, -h, h)[:, None] * .9
    n, _ = grad(fn, V); return V, F, n
def grad(fn, V, e=6e-4):
    V = np.asarray(V, f4); g = np.stack([fn(V + np.array(o, f4) * e) - fn(V - np.array(o, f4) * e) for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1); return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-9), fn(V)
def drop(fn, xy, z0=.2, z1=0., steps=70):
    """where a line going back along -Z from the front first meets the surface"""
    xy = np.asarray(xy, f4); z = np.full(len(xy), z0, f4)
    for _ in range(steps): d = fn(P3(xy[:, 0], xy[:, 1], z)); z = np.maximum(z - np.maximum(d, -.004) * .8, z1)
    return P3(xy[:, 0], xy[:, 1], z)
