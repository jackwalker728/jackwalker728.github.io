"""soft shadows where pieces meet: rays from every point of the figure"""
import numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def dirs(n):
    i = np.arange(n) + .5; z = i / n; a = i * 2.399963; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
def bake(parts, only=None, n=20, far=.16, floor=None, power=.85, low=.30):
    V, F, b = [], [], 0
    for p in parts:
        if p.kind in ("glow", "eye") or getattr(p, "noshade", False): continue
        V.append(p.V); F += [tuple(i + b for i in f) for f in p.F]; b += len(p.V)
    V = np.concatenate(V); T = BVHTree.FromPolygons([tuple(v) for v in V], F); D = dirs(n)
    for p in parts:
        if (only and not only(p)): continue
        if p.kind == "flat": p.AO = np.full(len(p.V), .92); continue
        N = p.N; t = np.cross(N, [.31, .52, .79]); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; q = np.cross(N, t); out = np.ones(len(p.V)); 
        for i in range(len(p.V)):
            o = Vector(p.V[i] + N[i] * .0016); s = 0.
            for d in D:
                w = Vector(t[i] * d[0] + q[i] * d[1] + N[i] * d[2]); h = T.ray_cast(o, w, far)
                if h[0] is not None: s += 1 - (h[3] / far) ** 1.2
            out[i] = 1 - s / n
        p.AO = np.clip(low + (1 - low) * np.clip(out, 0, 1) ** power, 0, 1) * (getattr(p, "AO", 1.) if getattr(p, "AO", None) is not None else 1.)
