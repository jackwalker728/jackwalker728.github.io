"""Blender modelling kit for Jagadeesan's World (Blender 5.x Python).
All helper coordinates are game coordinates: x right, y up, z towards the viewer. They are converted to Blender's z-up when meshes are made,
so the .blend file looks right in Blender and the exported pack looks right in the game."""
import bpy, bmesh, json, math, os, random, struct, zlib
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "world")
TAU = math.tau
LAYERS = json.load(open(os.path.join(OUT, "tex.json")))["layers"]
ATLAS = json.load(open(os.path.join(OUT, "foliage.json")))
LAYER = {n: i for i, n in enumerate(LAYERS)}
# "virtual" layers: plain colour with a special finish, no texture
LAYER.update(gloss=30, chrome=31, gold=32, crystal=33, rubber=34, lantern=35, window=36, skin=37, water=38, glow=39)
TILE = dict(planks=2.2, grain=1.7, bark=1.9, barkc=1.6, palm=1.5, masonry=3.0, rock=4.5, sandstone=5.0, shingle=2.6, thatch=2.6, plaster=4.0,
            moss=2.4, cobble=4.2, fabric=1.4, metal=1.3, ice=4.0, grass=3.2, forest=3.2, autumn=3.2, snow=5.0, sand=4.0, glowsoil=3.2, dirt=3.5, flat=4.0)


def hexc(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def lerp(a, b, t): return a + (b - a) * t
def clamp(v, a=0., b=1.): return max(a, min(b, v))
def sstep(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Mt:
    """surface: texture layer, tint, glow strength, how much moss / snow / sand may gather on top, texture scale"""
    def __init__(s, layer, tint="#ffffff", emit=0., moss=0., tile=None, jitter=0.):
        s.layer, s.tint, s.emit, s.moss, s.jitter = LAYER[layer], hexc(tint) if isinstance(tint, str) else tuple(tint), emit, moss, jitter
        s.tile = tile or TILE.get(layer, 2.)


# ------------------------------------------------------------------ 3D noise (numpy)
def _h3(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647 + seed * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return (h ^ (h >> 16)) & 0xffffffff


def perlin3(p, f=1., seed=0):
    q = np.asarray(p, float) * f + seed * 13.37
    i = np.floor(q).astype(np.int64); d = q - i
    w = d * d * d * (d * (d * 6 - 15) + 10)
    out = 0
    for cx in (0, 1):
        for cy in (0, 1):
            for cz in (0, 1):
                h = _h3(i[:, 0] + cx, i[:, 1] + cy, i[:, 2] + cz, seed)
                a, b = (h & 1023) / 1023 * TAU, ((h >> 10) & 1023) / 1023 * 2 - 1
                s = np.sqrt(1 - b * b)
                g = np.cos(a) * s * (d[:, 0] - cx) + np.sin(a) * s * (d[:, 1] - cy) + b * (d[:, 2] - cz)
                out = out + g * (w[:, 0] if cx else 1 - w[:, 0]) * (w[:, 1] if cy else 1 - w[:, 1]) * (w[:, 2] if cz else 1 - w[:, 2])
    return out * 1.5


def fbm3(p, f=1., seed=0, oct=4, gain=.5):
    t, a, n = 0, 1., 0.
    for k in range(oct): t = t + a * perlin3(p, f * 2 ** k, seed + k * 7); n += a; a *= gain
    return t / n


def worley3(p, f=1., seed=0, stretch=(1, 1, 1)):
    """F1, F2, cell id, offset to the cell centre (cell units)"""
    q = np.asarray(p, float) * f * np.asarray(stretch, float)
    lo, hi = np.floor(q.min(0)).astype(int) - 1, np.ceil(q.max(0)).astype(int) + 1
    g = np.stack(np.meshgrid(*[np.arange(a, b) for a, b in zip(lo, hi)], indexing="ij"), -1).reshape(-1, 3)
    r = np.random.RandomState(seed)
    pts = g + r.rand(len(g), 3)
    d, i = cKDTree(pts).query(q, k=2)
    return d[:, 0], d[:, 1], i[:, 0], q - pts[i[:, 0]]


def facet3(p, f=1., seed=0, stretch=(1, 1, 1), slope=1.):
    """chiselled stone: every cell is a tilted plane"""
    f1, f2, i, o = worley3(p, f, seed, stretch)
    r = np.random.RandomState(seed + 5).rand(i.max() + 1, 4) - .5
    return (r[i, :3] * o).sum(1) * 2 * slope + r[i, 3] * .8, f2 - f1


# ------------------------------------------------------------------ geometry builder
def rot(rx=0, ry=0, rz=0): return np.array(Euler((rx, ry, rz), "XYZ").to_matrix())
def norm(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)


class Build:
    """collects shaped parts, then turns them into Blender meshes: one solid mesh and one leaf-card mesh"""
    def __init__(s, name, seed=1):
        s.name, s.r = name, random.Random(seed)
        s.V, s.F, s.UV, s.FM, s.VC, s.VW = [], [], [], [], [], []       # verts, faces, per-corner uv, per-face material, vertex colour multiplier + ao, wind
        s.n = 0
        s.L = []                                                         # leaf cards: (4+ verts, uvs, normals, colour, wind)
        s.PF = {}                                                        # which cards are camera-facing clusters
        s.meta = {}
        s.stack = [(np.eye(3), np.zeros(3), 1.)]

    # transform stack
    def push(s, at=(0, 0, 0), r=(0, 0, 0), k=1.):
        R, T, K = s.stack[-1]
        s.stack.append((R @ (r if isinstance(r, np.ndarray) else rot(*r)), T + R @ (np.asarray(at, float) * K), K * k)); return s
    def pop(s): s.stack.pop(); return s
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()

    def add(s, v, f, uv, mt, wind=None, smooth=True, col=None):
        R, T, K = s.stack[-1]
        v = np.asarray(v, float) * K @ R.T + T
        s.V.append(v)
        s.VW.append(np.zeros(len(v)) if wind is None else np.asarray(wind, float) * np.ones(len(v)))
        j = 1 + (s.r.random() - .5) * mt.jitter * 2
        s.VC.append(np.ones((len(v), 3)) * j if col is None else np.asarray(col, float) * j)
        for q, u in zip(f, uv): s.F.append([i + s.n for i in q]); s.UV.append(u); s.FM.append((mt, smooth))
        s.n += len(v)

    # ---- primitives
    def box(s, size, at=(0, 0, 0), mt=None, r=(0, 0, 0), bevel=None, taper=1., seg=0, sub=0, wob=0.):
        """bevelled box; wood grain follows the longest side. taper scales the top."""
        w, h, d = size
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * d))
        b = min(size) * .16 if bevel is None else bevel
        seg = seg or (2 if min(size) > .5 else 1)
        if sub: bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > max(size) * .8], cuts=sub, use_grid_fill=True)
        if b > 0: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .5], offset=b, segments=seg, profile=.6, affect="EDGES")
        if taper != 1:
            for v in bm.verts: k = lerp(1, taper, v.co.y / h + .5); v.co.x *= k; v.co.z *= k
        s._bm(bm, mt, at, r, size, wob); return s

    def _bm(s, bm, mt, at, r, size=None, wob=0., wind=None):
        bm.normal_update(); bm.verts.index_update()
        V = np.array([v.co[:] for v in bm.verts])
        if wob: V = V + np.stack([perlin3(V + s.r.random() * 50, 1.3, k) for k in range(3)], 1) * wob
        long = int(np.argmax(size)) if size is not None else 1
        o = np.array([s.r.random(), s.r.random()]) * 7
        F, UV = [], []
        for f in bm.faces:
            n = np.abs(np.array(f.normal[:])); a = int(np.argmax(n))
            ax = [i for i in range(3) if i != a]
            if size is not None:
                if long in ax: ua, va = [i for i in ax if i != long][0], long
                else: ua, va = ax
            else: ua, va = (2, 1) if a == 0 else (0, 2) if a == 1 else (0, 1)
            F.append([v.index for v in f.verts]); UV.append([(V[v.index][ua] / mt.tile + o[0], V[v.index][va] / mt.tile + o[1]) for v in f.verts])
        bm.free()
        with s.push(at, r): s.add(V, F, UV, mt, wind)

    def ring_mesh(s, rings, mt, closed_v=False, cap0=True, cap1=True, uv=None, wind=None, urep=None, vlen=None, col=None):
        """rings: list of (n,3) arrays with the same n; skin them into a tube"""
        n, m = len(rings[0]), len(rings)
        V = np.concatenate(rings)
        per = np.linalg.norm(np.roll(rings[0], -1, 0) - rings[0], axis=1).sum() if urep is None else 0
        ur = urep or max(1, round(max(per, np.linalg.norm(np.roll(rings[m // 2], -1, 0) - rings[m // 2], axis=1).sum()) / mt.tile))
        if vlen is None:
            c = [r.mean(0) for r in rings]
            vl = np.concatenate([[0], np.cumsum([np.linalg.norm(rings[i + 1] - rings[i], axis=1).mean() for i in range(m - 1)])]) / mt.tile
        else: vl = np.asarray(vlen)
        o = s.r.random()
        F, UV = [], []
        for i in range(m - 1 + (1 if closed_v else 0)):
            i2 = (i + 1) % m
            for j in range(n):
                j2 = (j + 1) % n
                F.append([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j])
                u0, u1, v0, v1 = j / n * ur + o, (j + 1) / n * ur + o, vl[i] + o, (vl[i2] if i2 else vl[i] + vl[1]) + o
                UV.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        def cap(i, flip):
            nonlocal V, wind, col
            c = rings[i].mean(0); k = len(V); V = np.concatenate([V, [c]])
            if wind is not None: wind = np.concatenate([np.ones(k) * wind if np.isscalar(wind) else wind, [np.mean(np.asarray(wind)[i * n:(i + 1) * n]) if not np.isscalar(wind) else wind]])
            if col is not None: col = np.concatenate([col, [np.asarray(col)[i * n:(i + 1) * n].mean(0)]])
            rr = np.linalg.norm(rings[i] - c, axis=1)
            for j in range(n):
                j2 = (j + 1) % n
                a, b = j / n * TAU, (j + 1) / n * TAU
                q = [i * n + j2, i * n + j, k] if flip else [i * n + j, i * n + j2, k]
                t = [(math.cos(b) * rr[j2] / mt.tile, math.sin(b) * rr[j2] / mt.tile), (math.cos(a) * rr[j] / mt.tile, math.sin(a) * rr[j] / mt.tile), (0, 0)]
                F.append(q); UV.append(t if flip else [t[1], t[0], t[2]])
        if not closed_v:
            if cap0: cap(0, True)
            if cap1: cap(m - 1, False)
        s.add(V, F, UV, mt, wind, True, col)

    def cyl(s, r0, r1, h, at=(0, 0, 0), mt=None, r=(0, 0, 0), seg=16, bevel=0., cap0=True, cap1=True, urep=None, squash=1., rings=1):
        """upright cylinder/cone, base at `at`, r0 = bottom radius, r1 = top"""
        P = [(r0 - bevel, 0), (r0, bevel)] if bevel else [(r0, 0)]
        for i in range(1, rings): P.append((lerp(r0, r1, i / rings), h * i / rings))
        P += [(r1, h - bevel), (r1 - bevel, h)] if bevel else [(r1, h)]
        return s.lathe(P, at, mt, r, seg, cap0, cap1, urep, squash)

    def lathe(s, prof, at=(0, 0, 0), mt=None, r=(0, 0, 0), seg=20, cap0=False, cap1=False, urep=None, squash=1., arc=TAU, wind=None):
        a = -np.arange(seg) / seg * arc
        R = [np.stack([np.cos(a) * max(p[0], 1e-4), np.full(seg, p[1]), np.sin(a) * max(p[0], 1e-4) * squash], 1) for p in prof]
        with s.push(at, r): s.ring_mesh(R, mt, cap0=cap0, cap1=cap1, urep=urep, wind=wind)
        return s

    def sph(s, r, at=(0, 0, 0), mt=None, rr=(0, 0, 0), seg=16, rings=10, scale=(1, 1, 1), y0=-1., y1=1.):
        t0, t1 = math.asin(clamp(y0, -1, 1)), math.asin(clamp(y1, -1, 1))
        P = [(math.cos(lerp(t0, t1, i / rings)), math.sin(lerp(t0, t1, i / rings))) for i in range(rings + 1)]
        a = -np.arange(seg) / seg * TAU
        R = [np.stack([np.cos(a) * max(p[0], 1e-4) * r * scale[0], np.full(seg, p[1] * r * scale[1]), np.sin(a) * max(p[0], 1e-4) * r * scale[2]], 1) for p in P]
        with s.push(at, rr): s.ring_mesh(R, mt, cap0=y0 > -.999, cap1=y1 < .999)
        return s

    def tube(s, pts, rad, mt, seg=8, cap0=True, cap1=True, closed=False, mod=None, wind=None, urep=None, sq=None, col=None):
        """sweep a circle along a path. mod(i, angles) may reshape each ring; sq=(w, h) makes it a flat strap instead of round"""
        P = np.asarray(pts, float); m = len(P)
        rad = np.ones(m) * rad if np.isscalar(rad) else np.asarray(rad, float)
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
        T = np.array([norm(t) for t in T])
        up = np.array([0, 1., 0]) if abs(T[0][1]) < .9 else np.array([1., 0, 0])
        N = norm(np.cross(up, T[0])); a = np.arange(seg) / seg * TAU
        R = []
        for i in range(m):
            N = norm(N - T[i] * np.dot(N, T[i])); B = np.cross(T[i], N)
            k = rad[i] * (mod(i, a) if mod else 1.)
            if sq: c, q = np.cos(a), np.sin(a); e = np.maximum(np.abs(c), np.abs(q)); x, y = c / e * sq[0] * rad[i], q / e * sq[1] * rad[i]
            else: x, y = np.cos(a) * k, np.sin(a) * k
            R.append(P[i] + np.outer(x, N) + np.outer(y, B))
        w = None if wind is None else np.repeat(np.ones(m) * wind if np.isscalar(wind) else np.asarray(wind, float), seg)
        c = None if col is None else np.repeat(np.asarray(col, float), seg, 0)
        s.ring_mesh(R, mt, closed_v=closed, cap0=cap0, cap1=cap1, wind=w, urep=urep, col=c); return s

    def extrude(s, shape, depth, at=(0, 0, 0), mt=None, r=(0, 0, 0), bevel=0., uvrot=False):
        """2D outline (x, y), counter-clockwise, extruded along z and centred"""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, y, -depth / 2)) for x, y in shape])
        ex = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .6], offset=bevel, segments=2, profile=.6, affect="EDGES")
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        ext = np.ptp(np.array(shape), axis=0)
        s._bm(bm, mt, at, r, (ext[0], ext[1], depth * .01) if not uvrot else (ext[0] * .01, ext[1], depth * .01)); return s

    def grid(s, fn, nu, nv, mt, uvs=1., two=False, wind=None, flip=False):
        """parametric sheet fn(u, v) -> xyz, u and v in 0..1"""
        U, W = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        V = np.array([fn(a, b) for a, b in zip(U.ravel(), W.ravel())])
        du, dv = np.linalg.norm(np.asarray(fn(1, .5)) - fn(0, .5)) / mt.tile * uvs, np.linalg.norm(np.asarray(fn(.5, 1)) - fn(.5, 0)) / mt.tile * uvs
        F, UV = [], []
        for j in range(nv):
            for i in range(nu):
                q = [j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i]
                t = [(i / nu * du, j / nv * dv), ((i + 1) / nu * du, j / nv * dv), ((i + 1) / nu * du, (j + 1) / nv * dv), (i / nu * du, (j + 1) / nv * dv)]
                if flip: q, t = q[::-1], t[::-1]
                F.append(q); UV.append(t)
        s.add(V, F, UV, mt, wind)
        if two: s.add(V, [q[::-1] for q in F], [t[::-1] for t in UV], mt, wind)
        return s

    def raw(s, V, F, mt, wind=None, col=None, tri=False):
        """mesh with world-scale box-projected uvs"""
        V = np.asarray(V, float); UV = []
        for q in F:
            n = np.abs(np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])); a = int(np.argmax(n))
            u, v = (2, 1) if a == 0 else (0, 2) if a == 1 else (0, 1)
            UV.append([(V[i][u] / mt.tile, V[i][v] / mt.tile) for i in q])
        s.add(V, F, UV, mt, wind, True, col); return s

    # ---- alpha-masked cards
    def card(s, cell, c, ux, uy, w, h, nrm=None, col=(1, 1, 1), ao=1., wind=(0, 0, 1, 1), flip=False, bend=0., nseg=1, pivot=.5):
        """flat cut-out: centre-bottom (pivot 0) or centre (pivot .5) at c, spanned by unit vectors ux, uy. bend curls it along uy."""
        R, T, K = s.stack[-1]
        u0, v0, du, dv = ATLAS[cell]
        c, ux, uy = np.asarray(c, float), norm(ux), norm(uy)
        n0 = np.cross(ux, uy)
        P, UV, W, N = [], [], [], []
        for j in range(nseg + 1):
            t = j / nseg
            off = uy * (t - pivot) * h + n0 * bend * h * (t * t)
            for i in (0, 1):
                P.append(c + ux * (i - .5) * w + off); UV.append((u0 + du * ((1 - i) if flip else i), v0 + dv * t))
                W.append(lerp(lerp(wind[0], wind[1], i), lerp(wind[3], wind[2], i), t))
        P = np.array(P) * K @ R.T + T
        F = [[j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2] for j in range(nseg)]
        nn = np.tile(R @ norm(n0 if nrm is None else nrm), (len(P), 1)) if nrm is None or np.ndim(nrm) == 1 else np.array([R @ norm(q) for q in nrm])
        s.L.append((P, F, UV, nn, np.ones((len(P), 3)) * col, np.ones(len(P)) * ao, W)); return s

    def puff(s, cell, c, ux, uy, size, nrm, col=(1, 1, 1), ao=1., wind=0., flip=False):
        """leaf cluster that turns towards the camera in the game (soft, fluffy crowns). In Blender it is a normal card spanned by ux, uy."""
        s.card(cell, c, ux, uy, size, size, nrm=nrm, col=col, ao=ao, wind=(wind,) * 4, flip=flip)
        R, T, K = s.stack[-1]; ctr = R @ (np.asarray(c, float) * K) + T; s.PF[len(s.L) - 1] = (ctr, size * K); return s

    def frond(s, cell, path, w, up=(0, 1, 0), col=(1, 1, 1), ao=(.7, 1.), wind=(0, 1), vfold=.0, alongv=False):
        """long leaf card following a path (palm, fern, vine). The texture runs along u, or along v when alongv."""
        R, T, K = s.stack[-1]
        P = np.asarray(path, float); m = len(P)
        u0, v0, du, dv = ATLAS[cell]
        D = np.array([norm(t) for t in np.gradient(P, axis=0)])
        up = np.asarray(up, float)
        V, UV, W, N, A, F = [], [], [], [], [], []
        cols = 3 if vfold else 2
        for i in range(m):
            t = i / (m - 1)
            sd = norm(np.cross(D[i], up)); n = np.cross(sd, D[i])
            ww = w if np.isscalar(w) else w[i]
            for j in range(cols):
                q = j / (cols - 1) - .5
                V.append(P[i] + sd * q * ww + n * (-abs(q) * 2 * vfold * ww)); N.append(n + sd * q * .5)
                UV.append((u0 + du * (j / (cols - 1)), v0 + dv * (1 - t)) if alongv else (u0 + du * t, v0 + dv * (j / (cols - 1))))
                W.append(lerp(wind[0], wind[1], t * t)); A.append(lerp(ao[0], ao[1], t))
        for i in range(m - 1):
            for j in range(cols - 1): a = i * cols + j; F.append([a, a + 1, a + cols + 1, a + cols])
        V = np.array(V) * K @ R.T + T
        s.L.append((V, F, UV, np.array([R @ norm(q) for q in N]), np.ones((len(V), 3)) * col, np.array(A), W)); return s

    # ---- finish: make Blender objects, bake occlusion, queue for export
    def done(s, smooth=38, ao=(26, 2.4), ground=True, ao_min=.28, deform=None, moss_noise=True, solid=True, meta=None):
        s.meta.update(meta or {})
        objs = []
        if s.F and solid:
            V = np.concatenate(s.V); W = np.concatenate(s.VW); C = np.concatenate(s.VC)
            if deform: V = deform(V)
            me = bpy.data.meshes.new(s.name)
            me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], s.F)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for q in s.UV for c in q], np.float32).ravel())
            me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
            sm = np.array([m[1] for m in s.FM])
            if not sm.all(): me.polygons.foreach_set("use_smooth", sm)
            me.update()
            A = bake_ao(me, *ao, ground, ao_min) if ao else np.ones(len(V))
            fm = [m[0] for m in s.FM]
            layer = np.array([m.layer for m in fm]); tint = np.array([m.tint for m in fm]); emit = np.array([m.emit for m in fm]); moss = np.array([m.moss for m in fm])
            cnt = np.array([len(f) for f in s.F]); fc = np.repeat(np.arange(len(s.F)), cnt)
            vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
            col = np.clip(tint[fc] * C[vi], 0, 1)
            attr(me, "tint", "FLOAT_COLOR", "CORNER", np.concatenate([col, A[vi][:, None]], 1), "color")
            attr(me, "layer", "INT", "FACE", layer, "value"); attr(me, "emit", "FLOAT", "FACE", emit, "value"); attr(me, "moss", "FLOAT", "FACE", moss, "value"); attr(me, "wind", "FLOAT", "POINT", W, "value")
            objs.append(place(me, s.name)); PACK.append((s.name, me, None, s.meta))
        if s.L:
            V, F, UV, N, C, A, W, n = [], [], [], [], [], [], [], 0; PC, PS = [], []
            for k, (v, f, uv, nn, c, a, w) in enumerate(s.L):
                q = s.PF.get(k); PC.append(np.tile(q[0], (4, 1)) if q else np.zeros((len(v), 3))); PS.append(np.array([(0, 0, q[1]), (1, 0, q[1]), (0, 1, q[1]), (1, 1, q[1])]) if q else np.zeros((len(v), 3)))
                V.append(v); F += [[i + n for i in q] for q in f]; UV.append(uv); N.append(nn); C.append(c); A.append(a); W.append(w); n += len(v)
            V, UV, N, C, A, W = map(np.concatenate, (V, UV, N, C, A, W))
            me = bpy.data.meshes.new(s.name + ".leaf")
            me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], F)
            vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[vi].astype(np.float32).ravel())
            attr(me, "tint", "FLOAT_COLOR", "CORNER", np.concatenate([np.clip(C, 0, 1), A[:, None]], 1)[vi], "color"); attr(me, "wind", "FLOAT", "POINT", W, "value")
            if s.PF: attr(me, "puff_c", "FLOAT_VECTOR", "POINT", np.concatenate(PC), "vector"); attr(me, "puff_s", "FLOAT_VECTOR", "POINT", np.concatenate(PS), "vector")
            me.update()
            objs.append(place(me, s.name + ".leaf")); PACK.append((s.name + ".leaf", me, N, s.meta))
        t = sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in objs)
        print(f"  {s.name:18s} {t:6d} tris", flush=True)
        return objs


def attr(me, name, typ, dom, data, key):
    a = me.color_attributes.new(name=name, type=typ, domain=dom) if "COLOR" in typ else me.attributes.new(name=name, type=typ, domain=dom)
    a.data.foreach_set(key, np.asarray(data, np.int32 if typ == "INT" else np.float32).ravel())


PACK, _slot = [], [0]
GROUP = [None]


def group(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); GROUP[0] = c; print(name, flush=True)


def place(me, name):
    """lay the models out on a grid so the .blend is easy to browse; leaf cards sit on their own trunk"""
    o = bpy.data.objects.new(name, me); (GROUP[0] or bpy.context.scene.collection).objects.link(o)
    if not name.endswith(".leaf"): _slot[0] += 1
    k = max(0, _slot[0] - 1); o.location = (k % 12 * 26, -(k // 12) * 26, 0)
    return o


def bake_ao(me, n, dist, ground, lo):
    """ambient occlusion per vertex: how much of the sky each point can see"""
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    nr = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", nr); nr = nr.reshape(-1, 3)
    polys = [tuple(p.vertices) for p in me.polygons]
    V = [tuple(v) for v in co]
    if ground:
        z, R = 0., np.abs(co[:, :2]).max() * 3 + 5; k = len(V)
        V += [(-R, -R, z), (R, -R, z), (R, R, z), (-R, R, z)]; polys.append((k, k + 1, k + 2, k + 3))
    t = BVHTree.FromPolygons(V, polys, all_triangles=False, epsilon=0.)
    g = math.pi * (3 - math.sqrt(5)); D = []
    for i in range(n): z = 1 - (i + .5) / n; r = math.sqrt(1 - z * z); D.append((math.cos(i * g) * r, math.sin(i * g) * r, z))
    D = np.array(D); wt = D[:, 2] + .15
    out = np.ones(len(co)); cast = t.ray_cast
    for i in range(len(co)):
        N = nr[i]
        a = np.array([1., 0, 0]) if abs(N[0]) < .8 else np.array([0, 1., 0])
        X = np.cross(N, a); X /= np.linalg.norm(X) + 1e-9; Y = np.cross(N, X)
        dirs = D @ np.stack([X, Y, N]); o = co[i] + N * .02
        occ = 0.
        for d, w in zip(dirs, wt):
            h = cast(o, d, dist)[3]
            if h is not None: occ += w * (1 - h / dist) ** .6
        out[i] = 1 - occ / wt.sum()
    return lo + (1 - lo) * np.clip(out, 0, 1) ** 1.15


# ------------------------------------------------------------------ pack writer: one small binary the game can read directly
def export(path):
    head, blobs, off = {}, [], 0
    tot = 0
    for name, me, N, meta in PACK:
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl)
        tp = np.empty(nt, np.int32); me.loop_triangles.foreach_get("polygon_index", tp)
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        co = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)
        if N is None:
            nn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", nn); nn = nn.reshape(-1, 3); nn = np.stack([nn[:, 0], nn[:, 2], -nn[:, 1]], 1)[tl]
        else: nn = N[vi[tl]]
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)[tl]
        c = np.empty(len(me.loops) * 4, np.float32); me.color_attributes["tint"].data.foreach_get("color", c); c = c.reshape(-1, 4)[tl]
        w = np.empty(len(me.vertices), np.float32); me.attributes["wind"].data.foreach_get("value", w); w = w[vi[tl]]
        def face(a):
            if a not in me.attributes: return np.zeros(nt * 3)
            q = np.empty(len(me.polygons), np.int32 if a == "layer" else np.float32); me.attributes[a].data.foreach_get("value", q); return np.repeat(q[tp], 3)
        m8x = None
        if "puff_s" in me.attributes:          # camera-facing clusters: store the centre, the corner and the size
            pc, ps = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32); me.attributes["puff_c"].data.foreach_get("vector", pc); me.attributes["puff_s"].data.foreach_get("vector", ps)
            pc, ps = pc.reshape(-1, 3), ps.reshape(-1, 3); co = np.where(ps[:, 2:] > 0, pc, co); m8x = np.clip(ps * [255, 255, 255 / 8], 0, 255)[vi[tl]]
        p = co[vi[tl]]
        lo, sz = p.min(0), np.maximum(p.max(0) - p.min(0), 1e-5)
        ul, us = uv.min(0), np.maximum(uv.max(0) - uv.min(0), 1e-5)
        q16 = np.round((p - lo) / sz * 65535).astype(np.uint16); u16 = np.round((uv - ul) / us * 65535).astype(np.uint16)
        n8 = np.round(np.clip(nn, -1, 1) * 127).astype(np.int8).view(np.uint8)
        c8 = np.round(np.clip(c, 0, 1) * 255).astype(np.uint8)
        m8 = np.stack([face("layer"), np.clip(face("emit"), 0, 1) * 255, np.clip(face("moss"), 0, 1) * 255, np.clip(w, 0, 1) * 255], 1).round().astype(np.uint8)
        if m8x is not None: m8[:, :3] = m8x.round().astype(np.uint8)
        row = np.concatenate([q16.view(np.uint8).reshape(-1, 6), n8.reshape(-1, 3), u16.view(np.uint8).reshape(-1, 4), c8, m8], 1)
        key = np.ascontiguousarray(row).view(np.dtype((np.void, row.shape[1]))).ravel()
        _, first, inv = np.unique(key, return_index=True, return_inverse=True)
        order = np.argsort(first); rank = np.empty(len(order), np.int64); rank[order] = np.arange(len(order))
        idx, sel = rank[inv.ravel()], first[order]
        assert len(sel) < 65536, f"{name}: {len(sel)} vertices"
        def planes(a):   # delta + byte planes: tiny after deflate
            a = np.asarray(a); b = a.reshape(len(a), -1); d = b.copy(); d[1:] = b[1:] - b[:-1]
            return b"".join(np.ascontiguousarray(d[:, k]).view(np.uint8).reshape(len(d), -1)[:, j].tobytes() for k in range(d.shape[1]) for j in range(b.itemsize))
        parts = [q16[sel], n8.reshape(-1, 3)[sel], u16[sel], c8[sel], m8[sel], idx.astype(np.uint16)[:, None]]
        data = b"".join(planes(a) for a in parts)
        f = lambda a: [round(float(x), 5) for x in a]
        head[name] = dict(v=len(sel), i=len(idx), o=off, p=f(lo) + f(sz), u=f(ul) + f(us), **({"m": meta} if meta else {}))
        blobs.append(data); off += len(data); tot += len(idx) // 3
    raw = b"".join(blobs); hj = json.dumps(head, separators=(",", ":")).encode()
    z = zlib.compress(struct.pack("<I", len(hj)) + hj + raw, 9)
    open(path, "wb").write(z)
    print(f"{os.path.basename(path)}: {len(head)} meshes, {tot} triangles, {len(raw) // 1024} KB raw, {len(z) // 1024} KB packed")


def save_blend(path):
    """the same models as a browsable Blender file: one material per texture, foliage atlas on the leaf cards, everything packed inside"""
    import cv2, tempfile
    tmp = tempfile.mkdtemp(); meta = json.load(open(os.path.join(OUT, "tex.json"))); S, C = meta["size"], meta["cols"]
    col = cv2.imread(os.path.join(OUT, "tex_color.webp")); fol = cv2.imread(os.path.join(OUT, "foliage.webp"), cv2.IMREAD_UNCHANGED); inv = {v: k for k, v in LAYER.items()}; mats = {}
    def img(n, a): f = os.path.join(tmp, n + ".png"); cv2.imwrite(f, a); i = bpy.data.images.load(f); i.pack(); return i
    def mat(l):
        if l in mats: return mats[l]
        n = "Foliage" if l < 0 else inv.get(l, str(l)).capitalize(); m = mats[l] = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
        vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "tint"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.; nt.links.new(vc.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1, 1, 1, 1)
        if l < 30:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(n, fol if l < 0 else col[l // C * S:(l // C + 1) * S, l % C * S:(l % C + 1) * S]); nt.links.new(t.outputs[0], mx.inputs[7])
            if l < 0: nt.links.new(t.outputs[1], b.inputs["Alpha"])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .8 if l < 30 else .35; b.inputs["Metallic"].default_value = 1. if n in ("Chrome", "Gold") else 0.
        if n in ("Lantern", "Window", "Glow", "Crystal"): nt.links.new(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.
        return m
    for name, me, N, _ in PACK:
        if name.endswith(".leaf"): me.materials.append(mat(-1)); continue
        L = np.zeros(len(me.polygons), np.int32)
        if "layer" in me.attributes: me.attributes["layer"].data.foreach_get("value", L)
        u = sorted(set(L.tolist())); [me.materials.append(mat(k)) for k in u]; me.polygons.foreach_set("material_index", np.searchsorted(u, L).astype(np.int32)); me.update()
    cube = bpy.data.objects.get("Cube")
    if cube: bpy.data.objects.remove(cube, do_unlink=True)      # Blender's own start-up cube
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True); print("saved", path, os.path.getsize(path) // 1024, "KB")
