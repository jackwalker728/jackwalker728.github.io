"""Soft 3D cartoon heads. Stage 1: the clay base (big sockets, lids, nose, lips, ears). Stage 2: Blender's own clay brushes go over it (clay_ui.py).
Stage 3: the skin is painted onto a picture, brows / lashes / eyes are added. Head space: metres, eye line at y = 0, the face looks to +Z."""
import numpy as np, math, random, sys, os, json, time
from sdf import *
from toon import Part, hexc, nrm, tube, merge, decimate, TAU, vnormals
from scipy.ndimage import map_coordinates, zoom, gaussian_filter
from scipy.interpolate import CubicSpline, PchipInterpolator
def sst(a, b, x): t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mixc(a, b, w): return a + (np.asarray(b, float) - a) * np.clip(np.asarray(w, float), 0, 1)[..., None]
SH = dict(w=.1035, h=.106, d=.116, top=.044, fw=.0945, cheek=.0395, cx=.049, cy=-.036, cz=.047, jw=.036, jy=-.066, jr=.033, chw=.0245, chy=-.0985, chz=.062, chr=.0200, nose=.95, nosew=.90, ny=-.0255, nz=.1085, noselen=0., brow=1., mw=.0405, my=-.0592, mc=-.0490, ll=1., lu=1., neck=.036, ear=1., ex=.0514, ey=0., ez=.0585, eR=.0325, ea=.0288, et=.0204, eb=.0163, er=.16, tilt=.05, crease=1., fem=0., old=0., wing=1., ep=2.35, jowl=0., bridge=1., fur=0., gap=0., gapw=.80, lh=(.0137, .0106), lipz=(.0052, .0058), mdeep=.0135, tashz=.0030, tashr=1., muz=.0060, hang=.62, gapu=.52)
LO, HI = (-.165, -.236, -.150), (.165, .165, .150)
DEG = [0, 24, 30, 46, 60, 74, 87, 95, 101]
# a parted mouth. t = distance from the middle / half the width of the mouth
_tab = lambda t, v, a=0., b=1.: (np.linspace(a, b, 160), PchipInterpolator(t, v)(np.linspace(a, b, 160)))
LIPT = _tab([0, .20, .42, .61, .79, .93, 1.], [.955, 1., .90, .69, .39, .12, 0])                 # top edge of the upper lip: a broad soft hill
LIPB = _tab([0, .30, .43, .61, .79, .92, 1.], [1., .95, .88, .71, .43, .18, 0])                 # bottom edge of the lower lip
LIPU = _tab([-1., -.2, 0, .24, .5, .75, .92, 1., 1.16, 1.4], [.70, .76, .86, 1., .93, .68, .42, .26, .06, 0], -1., 1.4)      # how far the upper lip stands out, from the gap to its edge
LIPL = _tab([-1., -.2, 0, .30, .6, .85, 1., 1.18, 1.4], [.62, .70, .84, 1., .86, .50, .22, .03, 0], -1., 1.4)
class Clay:
    """the shape as a function; P = proportions"""
    def __init__(s, P={}):
        s.P = P = {**SH, **P}; s.c = np.array([P["ex"], P["ey"], P["ez"]], f4); e = P["er"]; s.o = np.array([math.cos(e), 0, -math.sin(e)], f4); s.v = np.array([math.sin(e), 0, math.cos(e)], f4); s.R = P["eR"]; s.RL = P["eR"] * 1.115
    def eye2(s, q):
        """coordinates in the eye: sideways (outwards), up, towards the viewer, and the signed distance to the opening (in metres, < 0 inside)"""
        P = s.P; r = q - s.c; x, z = r @ s.o, r @ s.v; y = r[..., 1] - P["tilt"] * x; return x, y, z, s.open2(x, y)
    def open2(s, x, y, kx=1., kt=1., kb=1.):
        P = s.P; a, t, b = P["ea"] * kx, P["et"] * kt, P["eb"] * kb; h = np.where(y > 0, t, b); p = P["ep"]; return ((np.abs(x / a) ** p + np.abs(y / h) ** p) ** (1 / p) - 1) * np.minimum(h, a) * .95
    def lips(s, x):
        """parted mouth at |x|: middle line, gap top, gap bottom, top of the upper lip, bottom of the lower lip"""
        P = s.P; w = P["mw"]; t = np.clip(np.sqrt(x * x + 2e-6) / w, 0, 1); pl = s.smile(x); g = P["gap"] * np.clip(1 - (t / P["gapw"]) ** 2.3, 0, 1) ** .5; return pl, pl + g * P["gapu"], pl - g * (1 - P["gapu"]), pl + P["lh"][0] * np.interp(t, *LIPT), pl - P["lh"][1] * np.interp(t, *LIPB)
    def zt(s):
        """how far the face stands forward at the height of the mouth"""
        if not hasattr(s, "zt_"): X = np.linspace(0, .06, 31); s.zt_ = X, drop(s.base, np.stack([X, 0 * X + s.P["my"]], 1), z0=.15, z1=0.)[:, 2]
        return s.zt_
    def gapd(s, x, y):
        """distance to the edge of the gap between the lips, < 0 inside"""
        P = s.P; a = P["gapw"] * P["mw"]; dy = y - s.smile(x); h = P["gap"] * np.where(dy > 0, P["gapu"], 1 - P["gapu"]); return ((np.abs(x / a) ** 2.3 + np.abs(dy / h) ** 2.3) ** (1 / 2.3) - 1) * h * .95
    def tash(s, x, y, full=False):
        """distance to the edge of the moustache, > 0 inside. it lies on the upper lip, goes round the corners and hangs down"""
        if not hasattr(s, "tc"):
            P = s.P; w = P["mw"]; mc = P["mc"]; k = P["hang"]; r = np.array([.0022, .0034, .0043, .0050, .0052, .0047, .0039, .0029, .0018, .0007]) * P["tashr"]; X = np.array([.075, .25, .42, .62, .83]) * w; top = s.lips(X)[3]; A = np.array([(a, b + c * e) for a, b, c, e in zip(X, top, r, (1.0, 1.02, 1.02, .98, .90))] + [(w * 1.020, mc + .0056 - .0020 * k), (w * 1.130, mc + .0022 - .0044 * k), (w * 1.205, mc - .0070 * k), (w * 1.250, mc - .0016 - .0100 * k), (w * 1.280, mc - .0030 - .0118 * k)]); u = np.linspace(0, 1, len(A)); q = np.linspace(0, 1, 70); s.tc = CubicSpline(u, A)(q).astype(f4), PchipInterpolator(u, r)(q).astype(f4)
        c, r = s.tc; x, y = np.asarray(x, f4), np.asarray(y, f4); sh = x.shape; x, y = x.ravel(), y.ravel(); out = np.full(len(x), -.02, f4); arg = np.zeros(len(x), int); near = np.nonzero((x < c[:, 0].max() + .02) & (y > c[:, 1].min() - .02) & (y < c[:, 1].max() + .02))[0]
        for i in range(0, len(near), 200000): j = near[i:i + 200000]; e = r[None] - np.sqrt((x[j, None] - c[None, :, 0]) ** 2 + (y[j, None] - c[None, :, 1]) ** 2); arg[j] = e.argmax(1); out[j] = e[np.arange(len(j)), arg[j]]
        return (out.reshape(sh), arg.reshape(sh)) if full else out.reshape(sh)
    def smile(s, x): P = s.P; return P["my"] + (P["mc"] - P["my"]) * (np.abs(x) / P["mw"]) ** 1.9
    def base(s, p):
        P = s.P; q = p.copy(); q[..., 0] = np.sqrt(q[..., 0] ** 2 + 1.2e-4) - .0012; x, y, z = q[..., 0], q[..., 1], q[..., 2]
        d = ell(q, (0, P["top"], -.014), (P["w"], P["h"], P["d"])); d = U(d, ell(q, (0, -.022, .010), (P["fw"], .084, .090)), .040); d = U(d, ell(q, (.043, -.002, .040), (.054, .046, .046)), .030); d = U(d, sph(q, (P["cx"], P["cy"], P["cz"]), P["cheek"]), .035)
        d = U(d, ell(q, (P["jw"], P["jy"], .022), (.034, P["jr"], .044)), .035); d = U(d, ell(q, (0, P["chy"], P["chz"]), (P["chw"], P["chr"], .027)), .030); d = U(d, ell(q, (0, -.056, .073), (.041, .027, .026)), .030); d = U(d, ell(q, (.038, .046, .076), (.036, .015, .0150 * P["brow"])), .034)
        if P["gap"]: d = U(d, ell(q, (0, P["my"] + .002, .0705 + P["muz"]), (.0370, .0235, .0300)), .034)
        if P["jowl"]: d = U(d, sph(q, (.0465, P["my"] - .010, .040), .034 * P["jowl"]), .040)
        d = U(d, cone(q, (0, -.075, -.016), (0, -.250, -.026), P["neck"], P["neck"] * 1.02), .024); d = U(d, cone(q, (.022, -.214, -.030), (.058, -.236, -.030), .030, .028), .034); return d
    def ear(s, q, d):
        P = s.P; k = P["ear"]; c = np.array([.1185, -.028, -.017], f4); fl = .95; u = np.array([math.sin(fl), 0, -math.cos(fl)], f4); w = np.array([math.cos(fl), 0, math.sin(fl)], f4); r = (q - c) / k; r = r @ rotm(0, 0, 0).astype(f4); U_, V_, W_ = r @ u, r[..., 1] + .10 * (r @ u), r @ w; e = np.stack([U_, V_, W_], -1)
        b = ell(e, (0, 0, -.002), (.0240, .0335, .0078)); a = np.arctan2(V_, U_); rr = np.sqrt((U_ / .0208) ** 2 + (V_ / .0300) ** 2); rim = np.sqrt(((rr - 1) * .0240) ** 2 + (W_ - .0040) ** 2) - (.0050 - .0030 * np.exp(-((a + 2.55) / .75) ** 2)); b = U(b, rim, .005); b = sub(b, ell(e, (-.0035, -.0020, .0088), (.0125, .0195, .0085)), .005)
        b = U(b, cone(e, (.0055, -.0135, .0030), (.0085, .0085, .0036), .0026, .0030), .005); b = U(b, cone(e, (.0085, .0085, .0036), (-.002, .0195, .0030), .0030, .0020), .005); b = U(b, ell(e, (-.0165, -.0085, .0035), (.0055, .0075, .0050)), .006); b = U(b, ell(e, (-.0065, -.0265, .0015), (.0095, .0090, .0062)), .008); return U(d, b * k, .010)
    def fn(s, p):
        P = s.P; q = p.copy(); q[..., 0] = np.abs(q[..., 0]); x, y, z = q[..., 0], q[..., 1], q[..., 2]; d = s.base(p); fr = sst(.02, .05, z)
        # nose: a soft ball with small wings
        n, nw, ny, nz = P["nose"], P["nosew"], P["ny"], P["nz"]; d = U(d, cone(q, (0, .020, .0840), (0, ny + .004, nz - .010 * 1), .0090 * P["bridge"], .0120 * n * P["bridge"]), .026); d = U(d, ell(q, (0, ny, nz), (.0165 * n * nw, .0135 * n, .0150 * n)), .012); wg = P["wing"]; d = U(d, ell(q, (.0128 * n * nw + .0040 * (wg - 1) * 3, ny - .0046 * n, nz - .0090), (.0088 * n * wg, .0084 * n * wg, .0100 * n * wg ** .5)), .007); d = sub(d, ell(q, (.0078 * n * nw * wg ** .7, ny - .0128 * n * wg ** .4, nz - .0040), (.0052 * n * wg ** .5, .0028 * n, .0058 * n)), .004)
        # eyes: a ball of lid, the almond cut out of it
        ex, ey, ez, op = s.eye2(q); d = U(d, np.sqrt(((q - s.c) ** 2).sum(-1)) - s.RL, .020)
        cr = s.open2(ex, ey, 1.12, 1.46, 1.2); d = d + (.0021 * P["crease"] * np.exp(-(cr / .0027) ** 2) * sst(.2, .5, ey / P["et"]) * sst(1.25, 1.05, np.abs(ex) / P["ea"]) * (ez > 0)).astype(f4); bag = s.open2(ex, ey, 1.10, 1.2, 1.42); d = d + (.0008 * np.exp(-(bag / .0020) ** 2) * sst(-.2, -.6, ey / P["eb"]) * (ez > 0) * (np.abs(ex) < P["ea"] * 1.1)).astype(f4)
        d = sub(d, np.maximum(op, .004 - ez).astype(f4), .0040); d = sub(d, np.sqrt(((q - s.c) ** 2).sum(-1)) - s.R * 1.05, .0010)
        if P["gap"]: return s.ear(q, s.mouth(d, x, y, z, fr).astype(f4)).astype(f4)
        # mouth: a smile line, two soft lips, puffed corners
        w = P["mw"]; ly = s.smile(x); t = np.clip(x / w, 0, 1.3); ins = sst(1.04, .92, t) * fr; dy = y - ly; ll, lu = .0098 * P["ll"], .0058 * P["lu"]
        low = np.clip(1 - (t / .80) ** 2.4, 0, 1) ** .6; up = np.clip(1 - (t / .92) ** 2.2, 0, 1) ** .7 * (1 - .25 * np.exp(-(x / .0045) ** 2)); d = d - (.0046 * P["ll"] * low * np.exp(-((dy + ll * .52) / (ll * .52)) ** 2) * fr).astype(f4) - (.0026 * P["lu"] * up * np.exp(-((dy - lu * .50) / (lu * .55)) ** 2) * fr).astype(f4)
        d = d + (.0032 * np.exp(-(dy / .0019) ** 2) * ins).astype(f4); d = d + (.0030 * np.exp(-(((x - w * 1.05) / .0045) ** 2 + ((y - P["mc"] - .0005) / .0050) ** 2)) * fr).astype(f4); d = d - (.0022 * np.exp(-(((x - w * 1.28) / .0085) ** 2 + ((y - P["mc"] + .001) / .0130) ** 2)) * fr).astype(f4)
        d = d + (.0012 * np.exp(-(((x) / .0036) ** 2 + ((y - (P["ny"] + ly) / 2 + .004) / .0065) ** 2)) * fr).astype(f4); d = d + (.0018 * np.exp(-((x / .018) ** 2 + ((y - P["my"] + .0175) / .0048) ** 2)) * fr).astype(f4); 
        if P["fur"]: d = s.furry(d, x, y, z)
        return s.ear(q, d.astype(f4)).astype(f4)
    def furry(s, d, x, y, z): P = s.P; dg = np.arctan2(x, z) * 180 / math.pi; o = P["my"] + .059; ln = np.interp(dg, P.get("furdeg", DEG), P.get("furline", [-.0945, -.0920, -.0890, -.0800, -.0660, -.0440, -.0140, .02, .024])) + o; f_ = sst(-.002, .014, ln - y) * sst(100, 88, dg) * sst(P["chy"] - .060, P["chy"] - .030, y) * sst(.050, .066, np.sqrt(x * x + (z + .020) ** 2)); return d - (P["fur"] * f_).astype(f4)
    def mouth(s, d, x, y, z, fr):
        """full lips, a little open, the teeth stand behind them; the moustache and the beard are soft raised clay"""
        P = s.P; w = P["mw"]; t = x / w; pl, gu, gl, tu, bl = s.lips(x); a0, a1 = P["lipz"]
        if P["fur"]: d = s.furry(d, x, y, z)
        d = d - (P["tashz"] * sst(-.0012, .0040, s.tash(x, y)) * fr * (z > .02)).astype(f4)
        up = a0 * np.clip(1 - np.clip(t, 0, 1) ** 2.7, 0, 1) ** .72 * np.interp((y - gu) / (tu - gu + 2e-4), *LIPU); lo = a1 * np.clip(1 - np.clip(t / .985, 0, 1) ** 2.5, 0, 1) ** .68 * np.interp((gl - y) / (gl - bl + 2e-4), *LIPL); k = sst(-.0007, .0007, y - pl); d = d - ((up * k + lo * (1 - k)) * fr).astype(f4)
        d = d + (.0034 * np.exp(-((y - pl) / .0014) ** 2) * sst(P["gapw"] - .16, P["gapw"] - .02, t) * sst(1.05, .95, t) * fr).astype(f4); d = d + (.0026 * np.exp(-(((x - w * 1.0) / .0040) ** 2 + ((y - P["mc"]) / .0040) ** 2)) * fr).astype(f4)
        b0 = P["my"] - P["lh"][1]; d = d + (.0015 * np.exp(-((x / .0205) ** 2 + ((y - b0 + .0058) / .0050) ** 2)) * fr).astype(f4); d = d + (.0010 * np.exp(-((x / .0032) ** 2 + ((y - P["my"] - P["lh"][0] - .0050) / .0050) ** 2)) * fr).astype(f4)
        zs = np.interp(x, *s.zt()); return sub(d.astype(f4), np.maximum(s.gapd(x, y), zs - P["mdeep"] - z).astype(f4), .0020)
def fast_poly(fn, lo, hi, h, k=4, polish=2):
    """marching cubes that only works near the surface. returns mesh, normals and the distance grid"""
    lo, hi = np.array(lo, float), np.array(hi, float); H = h * k; n = np.ceil((hi - lo) / H).astype(int); ax = [lo[i] + np.arange(n[i] + 1) * H for i in range(3)]; C = fn(np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype(f4)); m = np.abs(C) < H * 1.5; b = np.zeros(n, bool)
    for i in (0, 1):
        for j in (0, 1):
            for l in (0, 1): b |= m[i:n[0] + i, j:n[1] + j, l:n[2] + l]
    N = n * k + 1; D = zoom(C, (N[0] / C.shape[0], N[1] / C.shape[1], N[2] / C.shape[2]), order=1, grid_mode=False, mode="nearest").astype(f4); M = np.repeat(np.repeat(np.repeat(b, k, 0), k, 1), k, 2); Z = np.zeros(N, bool); Z[:-1, :-1, :-1] = M; Z[1:, :-1, :-1] |= M; Z[:-1, 1:, :-1] |= M; Z[:-1, :-1, 1:] |= M; Z[1:, 1:, 1:] |= M; Z[1:, 1:, :-1] |= M; Z[1:, :-1, 1:] |= M; Z[:-1, 1:, 1:] |= M
    I_ = np.argwhere(Z); D[Z] = np.concatenate([fn((lo + I_[i:i + 400000] * h).astype(f4)) for i in range(0, len(I_), 400000)]); G = GridFn(D, lo, h); V, F, _, _ = measure.marching_cubes(D, 0., spacing=(h, h, h)); V = V + lo
    for _ in range(polish): g, dv = grad(fn, V); V = V - g * np.clip(dv, -h, h)[:, None] * .9
    g, _ = grad(fn, V); return V, F, g, G
class GridFn:
    """a distance grid that behaves like the shape function"""
    def __init__(s, D, lo, h): s.D, s.lo, s.h = D, np.array(lo, float), h
    def __call__(s, p): p = np.asarray(p, f4); q = (p.reshape(-1, 3) - s.lo.astype(f4)) / s.h; return map_coordinates(s.D, q.T, order=1, mode="nearest").reshape(p.shape[:-1]).astype(f4)
def ray_in(G, P, D, t1, steps=26):
    """march from P along D (unit) until the surface; t1 = furthest"""
    t = np.zeros(len(P), f4); 
    for _ in range(steps): d = G(P + D * t[:, None]); t = np.minimum(t + np.maximum(d, -.002) * .92, t1)
    return P + D * t[:, None], G(P + D * t[:, None])
def ao_of(G, P, N, hs=(.004, .010, .022, .044), k=1.0):
    o = 0; w = 1.
    for h in hs: o = o + w * np.clip(h - G(P + N * h), 0, h) / h; w *= .72
    return np.clip(1 - k * o / sum(.72 ** i for i in range(len(hs))), 0, 1)
def gradG(G, V, e=.0016): return grad(G, V, e)[0]
# ---------------------------------------------------------------- picture coordinates of the skin
Y0, YH = -.172, .330
def warp(t): t = np.clip(t, -1, 1); return np.sign(t) * (1 - (1 - np.abs(t)) ** 2.3)
def unwarp(w): w = np.clip(w, -1, 1); return np.sign(w) * (1 - (1 - np.abs(w)) ** (1 / 2.3))
def face_uv(V): th = np.arctan2(V[:, 0], V[:, 2]) / math.pi; return np.stack([.5 + .5 * warp(th), np.clip((V[:, 1] - Y0) / YH, 0, 1)], 1)
def seam(V, F, *A):
    """double the vertices along the back so the picture does not smear across the seam"""
    F = np.asarray(F).copy(); th = np.arctan2(V[:, 0], V[:, 2]); t = th[F]; bad = (t.max(1) - t.min(1)) > math.pi; new = {}; X = [V] + list(A); ext = []; flip = np.zeros(len(V), bool); n = len(V)
    for f in np.nonzero(bad)[0]:
        for k in range(3):
            i = F[f, k]
            if th[i] < 0:
                if i not in new: new[i] = n + len(ext); ext.append(i)
                F[f, k] = new[i]
    return [np.concatenate([a, a[ext]]) if ext else a for a in X], F, np.concatenate([flip, np.ones(len(ext), bool)])
def noise2(x, y, seed=0):
    def h(i, j): v = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453; return v - np.floor(v)
    i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g
def paint(S, C, G, size=1024):
    """the skin picture: colours by position on the head. returns RGBA uint8, row 0 = bottom"""
    n = size; u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); th = (unwarp(u * 2 - 1) * math.pi).ravel(); y = (v * YH + Y0).ravel(); D = np.stack([np.sin(th), 0 * th, np.cos(th)], 1).astype(f4); P0 = np.stack([0 * th, y, 0 * th], 1).astype(f4) + D * .162; P, dv = ray_in(G, P0, -D, .155); N = gradG(G, P, .0012).astype(f4); return paint_at(S, C, G, P, N, th).reshape(n, n, 4)
def paint_at(S, C, G, P, N, th):
    K = C.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; fr = sst(.0, .03, z); ab = np.abs(th); skin = hexc(S["skin"]); col = np.repeat(skin[None], len(P), 0); g = lambda cx, cy, rx, ry: np.exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2) * fr
    warm = np.clip(skin * np.array([1.16, .74, .62]) + [.06, 0, 0], 0, 1); red = np.clip(skin * np.array([1.10, .62, .54]) + [.07, 0, .01], 0, 1); bl = S.get("blush", 1.); q = P.copy(); q[:, 0] = x; ex, ey, ez, op = C.eye2(q); ezone = (ez > 0) & (z > 0)
    col = col * (1 + .035 * (noise2(P[:, 0] * 60, y * 60) - .5) + .03 * (noise2(P[:, 0] * 260, y * 260, 3) - .5))[:, None]
    col = mixc(col, np.clip(skin * [1.05, 1.04, 1.0] + .02, 0, 1), .55 * g(0, .035, .05, .03)); col = mixc(col, red, .62 * bl * g(K["ex"] + .018, -.0355, .0185, .0115)); col = mixc(col, warm, .55 * bl * g(K["ex"] + .012, -.034, .032, .020)); col = mixc(col, red, .58 * bl * g(0, K["ny"] - .001, .0165, .0110) * (z > .09)); col = mixc(col, warm, .5 * g(K["nosew"] * .016, K["ny"] - .005, .008, .008))
    ear = sst(.100, .114, x) * sst(.02, .0, z) * sst(.048, .038, np.abs(y + .028)); col = mixc(col, red, .30 * ear)
    lid = np.exp(-(np.maximum(op, 0) / .0065) ** 2) * ezone; col = mixc(col, np.clip(skin * [.98, .82, .74], 0, 1), .40 * lid); col = mixc(col, np.clip(skin * [1.08, .86, .80] + [.05, .02, .02], 0, 1), .85 * sst(.0012, -.0008, op) * ezone)
    ao = ao_of(G, P, N); fine = ao_of(G, P, N, (.0015, .0035, .007), 1.1); ne = np.exp(-(np.maximum(op, 0) / .012) ** 2) * ezone; a = np.clip(.25 + .75 * ao, 0, 1) * np.clip(.35 + .65 * fine, 0, 1); a = a + (1 - a) * .55 * ne * (op > .0002); shade = np.stack([a ** .55, a ** .95, a ** 1.05], 1); gloss = np.ones(len(P))
    rin = np.sqrt(((q - C.c) ** 2).sum(-1)); sock = sst(-.0004, -.0022, op) * ezone * sst(C.R * 1.10, C.R * 1.07, rin); col = mixc(col, hexc("#e6d2c6"), sock); shade = shade + (np.clip(.62 + .38 * ao, 0, 1)[:, None] * np.array([1., .95, .92]) - shade) * sock[:, None]
    if K["gap"]: L1, L2, col, gloss, line = lip_paint(S, C, P, N, col, gloss, fr)
    else:
        # lips
        w = K["mw"]; ly = C.smile(x); t = x / w; dy = y - ly; ll, lu = .0098 * K["ll"], .0058 * K["lu"]; lowm = np.clip(1 - (t / .86) ** 2.4, 0, 1) ** .55; upm = np.clip(1 - (t / .97) ** 2.2, 0, 1) ** .7 * (1 - .22 * np.exp(-(x / .0042) ** 2)); L1 = sst(-.0010, .0012, np.minimum(-dy + .0004, dy + ll * 1.12 * lowm)) * (lowm > 0) * fr; L2 = sst(-.0010, .0010, np.minimum(dy + .0004, lu * 1.05 * upm - dy)) * (upm > 0) * fr
        cl, cu = hexc(S.get("lip", "#c65f4c")), hexc(S.get("lipu", "#a5493b")); col = mixc(col, cu, .85 * L2); col = mixc(col, cl, .90 * L1); col = mixc(col, np.clip(cl * 1.2 + .06, 0, 1), .5 * L1 * np.exp(-((dy + ll * .42) / .0022) ** 2) * (t < .6)); gloss = gloss + .35 * L1
        line = np.exp(-(dy / .0013) ** 2) * sst(1.06, .95, t) * fr
    # beard: soft edged, made of little strokes
    if S.get("beard"): B, st = beard_map(S, C, P, th, noise2); bc = hexc(S["beardc"]); hi = np.clip(bc * 1.75 + .03, 0, 1); al = sst(.0, 1., (B * 1.55 - (1 - st) * .95 + .12) * 1.25) * sst(.02, .22, B); al = np.maximum(al, sst(.55, .95, B) * .93); bcol = bc + (hi - bc) * np.clip(st * 1.25 - .35, 0, 1)[:, None] * .75; al = al * (1 - L1) * (1 - L2); col = mixc(col, np.clip(skin * .62, 0, 1), .55 * sst(.0, .5, B) * (1 - L1) * (1 - L2)); col = mixc(col, bcol, al); gloss = gloss * (1 - .75 * al)
    col = mixc(col, hexc("#4a1713" if not K["gap"] else "#260d0c"), .92 * line); nst = np.exp(-(((x - .0078 * K["nose"] * K["nosew"] * K["wing"] ** .7) / (.0044 * K["wing"] ** .5)) ** 2 + ((y - K["ny"] + .0130 * K["nose"] * K["wing"] ** .4) / .0026) ** 2)) * (z > .09); col = mixc(col, hexc("#3a120e"), .85 * nst)
    # shade under the brows and where the hair starts
    if S.get("hairc"): hl = S.get("hairline", hairline); e = y - hl(ab * 180 / math.pi); col = mixc(col, np.clip(hexc(S["hairc"]) * .9, 0, 1), np.clip(sst(-.006, .010, e + .004 * (noise2(th * 160, y * 60, 9) - .5)) * S.get("scalp", 1.), 0, 1)); col = mixc(col, skin * [.62, .45, .40], .38 * np.exp(-(np.minimum(e, 0) / .016) ** 2))
    for f in S.get("paint", []): col = f(col, C, P, th)
    return np.concatenate([np.clip(col * shade, 0, 1) * 255, np.clip(gloss * .62, 0, 1)[:, None] * 255], 1).round().astype(np.uint8)
def lip_paint(S, C, P, N, col, gloss, fr):
    """the colours of his lips: dusky brown above, softer pink below, a wet inner edge, dark inside"""
    K = C.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; w = K["mw"]; t = x / w; pl, gu, gl, tu, bl = C.lips(x); cl, cu = hexc(S["lip"]), hexc(S["lipu"]); ci = hexc(S.get("lipin", "#a8605a")); n = noise2(P[:, 0] * 520, y * 170, 21) - .5; ins = (t < 1.0) * fr
    L2 = sst(-.0010, .0013, np.minimum(y - pl + .0010, tu - y + .0003)) * ins; L1 = sst(-.0012, .0015, np.minimum(pl - y + .0010, y - bl + .0003)) * ins * sst(1., .90, t)
    s2 = np.clip((y - gu) / (tu - gu + 2e-4), 0, 1); s1 = np.clip((gl - y) / (gl - bl + 2e-4), 0, 1); up = cu * (1 + .10 * n)[:, None]; lo = cl * (1 + .14 * n)[:, None]; up = mixc(up, ci * .82, .62 * sst(.34, .0, s2)); up = mixc(up, np.clip(cu * 1.22, 0, 1), .30 * np.exp(-((s2 - .93) / .10) ** 2)); lo = mixc(lo, ci, .60 * sst(.42, .0, s1)); lo = mixc(lo, np.clip(cl * 1.22 + .05, 0, 1), .42 * np.exp(-((s1 - .42) / .20) ** 2) * sst(.75, .2, t))
    col = mixc(col, up, .93 * L2); col = mixc(col, lo, .92 * L1); gloss = gloss + .10 * L2 + .34 * L1 * np.exp(-((s1 - .40) / .30) ** 2)
    g = C.gapd(x, y); hole = sst(.0002, -.0009, g) * fr; tongue = sst(gu, gl, y) if 0 else np.clip((gu - y) / (gu - gl + 1e-5), 0, 1); col = mixc(col, mixc(np.repeat(hexc("#240a0a")[None], len(P), 0), hexc("#7a3431"), .75 * tongue ** 1.6), hole); gloss = gloss * (1 - .85 * sst(.0022, .0002, g) * fr) * (1 - .8 * np.exp(-(((x - w * .90) / .0095) ** 2 + ((y - pl) / .0032) ** 2)) * fr)
    line = np.exp(-((y - pl) / .0012) ** 2) * sst(K["gapw"] - .12, K["gapw"] + .02, t) * sst(1.06, .97, t) * fr; line = np.maximum(line, .85 * np.exp(-(((x - w * .985) / .0036) ** 2 + ((y - K["mc"] - .0001) / .0024) ** 2)) * fr); return np.maximum(L1, hole), np.maximum(L2, hole), col, gloss, line
def hairline(deg): return np.interp(deg, [0, 40, 62, 74, 84, 92, 104, 118, 180], [.0860, .0880, .068, .040, .004, .006, .010, -.040, -.062])
def beard_map(S, C, P, th, nz):
    """0..1 how dense, and the stroke pattern. S["cut"] can change: line (cheek edge by angle), soul, strip, droop, chin"""
    K = C.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; deg = np.abs(th) * 180 / math.pi; w = K["mw"]; my, mc = K["my"], K["mc"]; sty = S["beard"]; full = sty in ("full", "boxed"); o = my + .059; Q = {**dict(line=[-.086, -.0790, -.0700, -.0640, -.0535, -.0400, -.0160, .020, .024], soul=1., strip=1., droop=-.049, chin=[.050, .034, .0165, .0066, .0040], soft=.0125, tash=1.), **S.get("cut", {})}; soft = Q["soft"]
    line = np.interp(deg, Q.get("deg", DEG), Q["line"]) + o; back = sst(103, 97, deg); jawb = np.where(y < my - .000, sst(112, 104, deg), back); B = np.zeros(len(P)); low = sst(K["chy"] - .060, K["chy"] - .032, y)
    if full: B = sst(-soft * .5, soft, line - y) * jawb * low
    # moustache: from under the nose, round the corners of the mouth, down
    ly = C.smile(x); t = x / w; lu = .0058 * (K["lu"] - 1); bot = ly + (.0050 + lu) * np.clip(1 - t ** 2, 0, 1) ** .5 + .0008; topm = np.interp(x, [0, .004, .010, .022, .034, .044, .050], np.array([-.0470, -.0455, -.0432, -.0415, -.0412, -.0440, -.0505]) + .0010 * (Q["tash"] - 1) * 4) + o * .75 + lu * .8; m = np.minimum(topm - y, y - bot + .0016 * (t > .8)); mo = sst(-.0022, .0036, m) * (x < w + .0115) * (z > .04) * (1 - .62 * np.exp(-(x / .0030) ** 2)) * .9
    if K["gap"]:
        e, _ = C.tash(x, y, True); pl, gu, gl, tu, bl = C.lips(x); wob = .0016 * (nz(P[:, 0] * 420, y * 420, 13) - .5); notch = np.exp(-(x / (.0026 + .34 * np.clip(y - tu - .0010, 0, .02))) ** 4); fade = sst(mc - .0185, mc - .0085, y); mo = sst(-.0020, .0034, e + wob) * (z > .02) * (1 - .90 * notch) * (.35 + .65 * fade)
        b0 = bl.min() if 0 else my - K["lh"][1]; v = (b0 - .0016 - y) / .0120; sp = .46 * sst(-.02, .16, v) * sst(1.05, .35, v) * np.exp(-np.abs(x / (.0135 - .0085 * np.clip(v, 0, 1))) ** 3.0) * Q["soul"]; B = np.maximum(np.maximum(B, mo), sp * (z > .02)); sty = sty if sty in ("goatee", "stubble") else "done"
    if sty in ("full", "goatee", "circle", "droop"): cx = np.interp(y - o, [-.092, -.075, -.060, -.048], [.0350, .0400, .0428, .0425]) + (w - .0395); st = sst(.0076, .0018, np.abs(x - cx)) * sst(-.040, -.047, y - (mc + .050)) * sst(Q["droop"] + my - .012, Q["droop"] + my + .006, y) * (z > .02) * Q["strip"]; mo = np.maximum(mo, st)
    if Q.get("ends") and sty != "done":          # ends of the moustache curl down round the mouth
        A = np.array([(w * .66, mc + .0070), (w * .94, mc + .0046), (w * 1.09, mc - .0012), (w * 1.14, mc - .0030 - Q["ends"])]); T_ = np.linspace(0, 1, 40); cv = CubicSpline(np.linspace(0, 1, 4), A)(T_); th_ = np.interp(T_, [0, .45, .8, 1], [.0050, .0050, .0034, .0010]); near = (x > w * .6) & (x < w * 1.35) & (np.abs(y - mc) < .03) & (z > .02); e = np.full(len(P), -.01); q = np.stack([x[near], y[near]], 1); e[near] = (th_[None] - np.sqrt(((q[:, None] - cv[None]) ** 2).sum(-1))).max(1); mo = np.maximum(mo, sst(-.0018, .0028, e) * .92)
    if sty in ("full", "goatee", "circle"): sp = np.interp(y - o, [-.100, -.092, -.086, -.079, -.073], Q["chin"]); g = sst(-.0040, .0040, sp - x) * sst(my - .0125 - .0098 * (K["ll"] - 1), my - .0165 - .0098 * (K["ll"] - 1), y) * (z > .02); k = np.where(y > my - .029, Q["soul"], 1.); g = g * k * (low if full else sst(my - .069, my - .051, y)); mo = np.maximum(mo, g if full else g * sst(.052, .040, x))
    if sty == "boxed": g = sst(.004, -.004, y - o - np.interp(x, [0, .02, .04, .05], [-.0885, -.0875, -.081, -.070])) * (z > .02) * low; mo = np.maximum(mo, g)
    if sty != "done": B = np.maximum(B, mo)
    if sty == "stubble": B = np.maximum(B, sst(-soft * .5, soft, line - y) * jawb * low) * .62
    B = B * (1 - sst(.1005, .1040, x) * (y > my - .007) * (y < .012)); rn = np.sqrt(P[:, 0] ** 2 + (z + .020) ** 2); B = B * (sst(.056, .068, rn) * sst(K["chy"] - .0365, K["chy"] - .0225, y) if not K["gap"] else sst(.043, .050, rn) * sst(K["chy"] - .0285, K["chy"] - .0262, y))
    a = th * .095; s1 = nz(a * 900 + y * 210 * np.sign(th), y * 105, 1); s2 = nz(a * 1900 + y * 380 * np.sign(th), y * 190, 2); return B, s1 * .62 + s2 * .38
# ---------------------------------------------------------------- eyes, lashes, lids, brows
def eye_parts(S, C, G):
    K = C.P; out = []; I = S.get("iris", "#8a4a1c"); R = C.R; ri = .0186 * S.get("irisr", 1.) / R; gz = .55 * K["er"]; g = np.array([math.sin(gz), .02, math.cos(gz)]); g /= np.linalg.norm(g); lash = S.get("lash", 1.); ln = S.get("lashc", "#1a0f0d")
    for s in (1, -1):
        L = "L" if s > 0 else "R"; m = np.array([s, 1, 1.]); c = C.c * m
        # eyeball: a cap that faces the opening
        rings, k = 11, 26; V, UV, A = [], [], []; ax = C.v / np.linalg.norm(C.v); e1 = C.o; e2 = np.array([0, 1., 0])
        for i in range(rings + 1):
            a = math.radians(84) * i / rings
            for j in range(k if i else 1): b = j / k * TAU; d = ax * math.cos(a) + (e1 * math.cos(b) + e2 * math.sin(b)) * math.sin(a); V.append(d * R * 1.015); X, Y = (d @ np.array([math.cos(gz), 0, -math.sin(gz)])), d @ np.array([0, 1, .03]); UV.append((X / ri * s, Y / ri))
        V = np.array(V); F = [(0, 1 + j, 1 + (j + 1) % k) for j in range(k)] + [(1 + i * k + j, 1 + (i + 1) * k + j, 1 + (i + 1) * k + (j + 1) % k, 1 + i * k + (j + 1) % k) for i in range(rings - 1) for j in range(k)]; q = V + C.c; ex, ey, ez, op = C.eye2(q.astype(f4)); ao = np.clip(.30 + .70 * sst(.0005, -.0065, op + .0028 * sst(0, .014, ey)), 0, 1); p = Part(V * m + c, F if s > 0 else [f[::-1] for f in F], I, "", "eye", nrm(V) * m, "eye" + L, 0.); p.uv = np.array(UV); p.AO = ao; out.append(p)
        # lash line on the upper lid, growing towards the outside
        def on(x, y, r): z = np.sqrt(np.maximum(r * r - x * x - (y + 0 * x) ** 2, 1e-9)); y2 = y + K["tilt"] * x; return C.c + np.outer(x, C.o) + np.outer(y2, [0, 1, 0]) + np.outer(z, C.v)
        a, t, b_ = K["ea"], K["et"], K["eb"]; pw = K["ep"]; x = np.linspace(-.985, 1.0, 26); y = t * np.clip(1 - np.abs(x) ** pw, 0, 1) ** (1 / pw); X = x * a; tail = S.get("wing", .16); X = np.append(X, a * (1 + tail * .62)); Y = np.append(y, .10 * t * (1 + tail)); u = np.linspace(0, 1, len(X)); r = lash * .00330 * np.interp(u, [0, .08, .35, .75, .93, 1], [.18, .55, .85, 1.15, 1.0, .10]); P = on(X, Y - .0002 + r * .10, C.RL + .0012); v, f = tube(P, r, 7, sq=.70, up=nrm(P - C.c)); p = Part(v * m, f if s > 0 else [q[::-1] for q in f], ln, "", "flat", None, "head", 0.); out.append(p)
        L_ = [(x0, y0, dx, dy, w) for x0, y0, dx, dy, w in S.get("lashes", [(.93, .40, .0052, .0036, .0011), (.80, .62, .0040, .0044, .0009)])]; g2 = []
        for x0, y0, dx, dy, w in L_: P = on(np.array([x0 * a, x0 * a + dx * .55, x0 * a + dx]), np.array([y0 * t, y0 * t + dy * .40, y0 * t + dy]), C.RL + .0006); P[1:] += nrm(P[1:] - C.c) * np.array([[.0008], [.0022]]); g2.append(tube(P, [w, w * .7, w * .08], 5, up=nrm(P - C.c)))
        if g2: v, f = merge(g2); out.append(Part(v * m, f if s > 0 else [q[::-1] for q in f], ln, "", "flat", None, "head", 0.))
        # the lid that closes: a hidden shell that turns down over the eye
        n1, n2 = 9, 18; V, F = [], []; el0 = .60; RS = R * 1.036
        for i in range(n1 + 1):
            e = el0 + (1.95 - el0) * i / n1
            for j in range(n2 + 1): az = -1.35 + 2.70 * j / n2; e_ = e - (.50 * (az / 1.35) ** 2) * (1 - i / n1); d = np.array([math.sin(az) * math.cos(e_), math.sin(e_), math.cos(az) * math.cos(e_)]); V.append(d * RS)
        V = np.array(V); F = [(i * (n2 + 1) + j, i * (n2 + 1) + j + 1, (i + 1) * (n2 + 1) + j + 1, (i + 1) * (n2 + 1) + j) for i in range(n1) for j in range(n2)]; B = np.stack([C.o, [0, 1, 0], C.v]); col = np.clip(hexc(S["skin"]) * [.90, .74, .66], 0, 1); lc = np.repeat(col[None], len(V), 0); lc[:n2 + 1] = hexc(ln); p = Part((V @ B) * m + c, F if s > 0 else [q[::-1] for q in F], lc, "", "skin", nrm(V @ B) * m, "lid" + L, 0.); out.append(p)
    return out
def strands(L, k=4, n=6, root=.55):
    """many small tapered hairs: (points, width, thickness, up)"""
    V, F, U_, A, T, Sd, b = [], [], [], [], [], [], 0; prof = np.interp(np.linspace(0, 1, n), [0, .18, .55, 1], [root, 1, .85, .03]) if n > 3 else np.array([root * .8, 1., .04])
    for q, (pts, w, up) in enumerate(L):
        u = np.linspace(0, 1, len(pts)); t = np.linspace(0, 1, n); P = CubicSpline(u, pts)(t) if len(pts) > 2 else np.stack([np.interp(t, u, np.array(pts)[:, i]) for i in range(3)], 1); v, f = tube(P, w * prof, k, sq=.55, up=np.asarray(up)); tn = nrm(np.gradient(P, axis=0)); V.append(v); F += [tuple(i + b for i in g) for g in f]; b += len(v); m = len(v); r = np.repeat(np.arange(n), k)[:m] if m == n * k else np.minimum(np.arange(m) // k, n - 1); T.append(tn[r]); A.append(r / (n - 1)); U_.append(np.stack([1 - np.abs(1 - 2 * (np.arange(m) % k) / k), np.full(m, (q * .61803) % 1)], 1))
    return np.concatenate(V), F, np.concatenate(U_), np.concatenate(A), np.concatenate(T)
def brow_parts(S, C, G):
    B = {**dict(x=(.0150, .030, .0560, .0850), y=(.0480, .0530, .0500, .0265), h=(.0082, .0090, .0078, .0008), n=74, up=1.), **S.get("brow", {})}; col = hexc(B.get("col", S.get("browc", "#1f1210"))); out = []; r = random.Random(4); u = np.linspace(0, 1, 4); sx, sy, sh = CubicSpline(u, B["x"]), CubicSpline(u, B["y"]), lambda t: np.interp(t, u, B["h"])
    for s in (1, -1):
        L = "L" if s > 0 else "R"; n = 17; t = np.linspace(0, 1, n); T = np.stack([sx(t, 1), sy(t, 1)], 1); T /= np.linalg.norm(T, axis=1, keepdims=True); Nn = np.stack([-T[:, 1], T[:, 0]], 1); rows = []; lift = [.0004, .0030, .0040, .0030, .0004]
        def put(x, y, l): q = drop(G, np.stack([np.ravel(x) * s, np.ravel(y)], 1), z0=.15, z1=-.02); nn = gradG(G, q.astype(f4)); return q + nn * np.reshape(l, (-1, 1)), nn
        V, N = zip(*[put(sx(t) + Nn[:, 0] * k * sh(t) * .84, sy(t) + Nn[:, 1] * k * sh(t) * .84, np.full(n, l) * np.interp(t, [0, .06, .9, 1], [.55, 1, .8, .2])) for k, l in zip((-1, -.55, 0, .55, 1), lift)]); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(4) for i in range(n - 1)]; p = Part(np.concatenate(V), F if s > 0 else [f[::-1] for f in F], col, "", "brow", None, "brow" + L, 0.); p.uv = np.stack([np.repeat(np.linspace(0, 1, 5), n), np.zeros(5 * n)], 1); p.along = np.tile(t, 5) * 1.6; p.T = np.tile(np.stack([T[:, 0] * s, T[:, 1], 0 * t], 1), (5, 1)); out.append(p); H = []
        for i in range(B["n"]):
            q = ((i * .61803) % 1) ** 1.25 * .95; o = [-.95, .92, -.5, .97, .3, -.2, .95, -.92][i % 8] * r.uniform(.86, 1.); ang = np.interp(q, [0, .10, .30, .6, 1], [.95, .62, .32, .08, -.06]) * B["up"] - max(o, 0) * .10 + min(o, 0) * -.10; ln = .0120 * np.interp(q, [0, .12, .5, 1], [.80, 1, .85, .75]) * r.uniform(.8, 1.2); tx, ty = sx(q, 1), sy(q, 1); l = math.hypot(tx, ty); tx, ty = tx / l, ty / l; dx, dy = tx * math.cos(ang) - ty * math.sin(ang), tx * math.sin(ang) + ty * math.cos(ang); x0, y0 = sx(q) - ty * o * sh(q) * .80, sy(q) + tx * o * sh(q) * .80; P, nn = put([x0, x0 + dx * ln * .5, x0 + dx * ln], [y0, y0 + dy * ln * .5 - .0002, y0 + dy * ln - .0006], np.array([.0012, .0036, .0016]) if abs(o) > .8 else np.array([.0036, .0052, .0042])); H.append((P, .00105 * r.uniform(.8, 1.25), nn.mean(0)))
        v, f, uv, al, T_ = strands(H, 3, 4); p = Part(v, f, col * 1.05, "", "brow", None, "brow" + L, 0.); p.uv, p.along, p.T = uv, al, T_; out.append(p)
    return out
def teeth_part(S, C):
    """the upper row: one soft rounded strip, the gaps between the teeth are only hinted"""
    K = C.P; e = np.cumsum([0, .0082, .0069, .0071, .0068]) * S.get("toothw", 1.); X, B = [], []
    for a, b in zip(e[:-1], e[1:]):
        for u in np.linspace(-1, 1, 9)[:-1]: X.append((a + b) / 2 + u * (b - a) / 2); B.append(u)
    X.append(e[-1]); B.append(1.); X = np.array([-v for v in X[:0:-1]] + X); B = np.array(B[:0:-1] + B); ax = np.abs(X); z0 = C.zt()[1][0] - K["mdeep"] * .30; arch = z0 - (ax / .0300) ** 2 * .0105; bow = np.clip(np.cos(B * math.pi / 2), 0, 1) ** .55; pl, gu, gl, *_ = C.lips(ax); g = K["gap"]; lo = pl - g * (1 - K["gapu"]) + g * .20 + .0005 * np.abs(B) ** 6 + .0006 * sst(.008, .016, ax); lo = np.minimum(lo, pl + g * .2); hi = pl + g * K["gapu"] + .0050; V, C_, A = [], [], []
    for r, dz, sh, ao in ((1., -.0004, .70, .35), (.50, 0., .74, .42), (.42, .0002, .90, .66), (.30, .0004, 1., .92), (.14, .0005, 1., 1.), (.04, .0002, .97, 1.), (.0, -.0009, .86, .7)): V.append(np.stack([X, lo + (hi - lo) * r, arch + dz + .00035 * bow], 1)); q = sh * np.interp(ax, [0, .009, .016, .022], [1, .97, .82, .50]) * (.955 + .045 * bow); C_.append(hexc("#ece1d6")[None] * q[:, None]); A.append(np.full(len(X), ao))
    n = len(X); m = len(V); V = np.concatenate(V); F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(m - 1) for i in range(n - 1)]; p = Part(V, F, np.concatenate(C_), "", "skin", None, "head", 0.)
    if p.N[:, 2].mean() < 0: p.F = [f[::-1] for f in p.F]; p.N = -p.N
    p.AO = np.concatenate(A); p.fixed = True; return p
def nostril_parts(S, C):
    """dark, smooth fillings, so the nostrils have clean edges"""
    P = C.P; n, nw, wg = P["nose"], P["nosew"], P["wing"]; out = []; k, m = 12, 6; V = [(math.cos(j / k * TAU) * math.sin(math.pi * i / m), -math.cos(math.pi * i / m), math.sin(j / k * TAU) * math.sin(math.pi * i / m)) for i in range(1, m) for j in range(k)] + [(0, -1, 0), (0, 1, 0)]; N = (m - 1) * k; F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(m - 2) for j in range(k)] + [(N, j, (j + 1) % k) for j in range(k)] + [((m - 2) * k + j, N + 1, (m - 2) * k + (j + 1) % k) for j in range(k)]; V = np.array(V)
    for s in (1, -1): p = Part(V * [.0052 * n * wg ** .5 * 1.02, .0028 * n * .92, .0058 * n * 1.02] + [s * .0078 * n * nw * wg ** .7, P["ny"] - .0128 * n * wg ** .4 + .0004, P["nz"] - .0040], F, np.clip(hexc(S["skin"]) * [.24, .16, .15], 0, 1), "", "flat", None, "head", 0.); p.AO = np.full(len(V), .5); out.append(p)
    return out
def tash_parts(S, C, G, n=140, w=.00080, rings=3):
    """hairs of the moustache: out of the middle, along the lip, down past the corners. then a few short ones under the lip"""
    c, r = C.tc if hasattr(C, "tc") else (C.tash(np.zeros(1), np.zeros(1)), C.tc)[1]; out = []; R = random.Random(8); base = hexc(S.get("tashc", S["beardc"])); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L = len(c) - 1; up = np.stack([-T[:, 1], T[:, 0]], 1); up = up * np.where(up[:, 1:] < 0, -1, 1); up[int(L * .62):] = np.stack([-T[:, 1], T[:, 0]], 1)[int(L * .62):] * np.sign((-T[int(L * .62), 1]) or 1); ang = lambda d: math.atan2(d[0], -d[1])
    def lay(s, pts, lift, w_): xy = np.array([(x * s, y) for x, y in pts]); D = drop(G, xy, z0=.15, z1=-.02); N_ = gradG(G, D.astype(f4), .0030); return D + N_ * np.asarray(lift)[:, None], w_, N_.mean(0)
    for s in (1, -1):
        H = []
        for i in range(n):
            q = max(0., -.02 + .95 * ((i * .61803) % 1) ** 1.06); o = ((i * .75488) % 1) * 2 - 1; k = q * L; j = min(int(k), L - 1); a = k - j; p = c[j] * (1 - a) + c[j + 1] * a; h = r[j] * (1 - a) + r[j + 1] * a; t_ = T[j]; p = p + up[j] * o * h * .90; A0 = np.interp(q, [0, .10, .30, .55, .75, 1], [.18, .55, .95, .92, .62, .30]) - .10 * o; A0 += R.uniform(-.09, .09); d0 = np.array([math.sin(A0 + .16), -math.cos(A0 + .16)]); d1 = np.array([math.sin(A0 - .22), -math.cos(A0 - .22)]); ln = np.interp(q, [0, .1, .5, .8, 1], [.0066, .0092, .0126, .0112, .0074]) * R.uniform(.86, 1.14) * (1 - .22 * max(-o, 0)); P0 = p - d0 * ln * .42; m = P0 + d0 * ln * .5; e = m + d1 * ln * .5; H.append(lay(s, (P0, m, e), np.array([.0001, .0013, .0003]) + .0005 * (i % 3) / 2, w * R.uniform(.75, 1.25) * np.interp(q, [0, .78, 1], [1, 1, .62])))
        for g in range(3):
            v, f, uv, al, T_ = strands(H[g::3], 3, rings + 1, .34); p = Part(v, f, base * (.86, 1.02, 1.22)[g], "", "brow", None, "head", 0.); p.uv, p.along, p.T = uv, al, T_; out.append(p)
    return out
def taubin(V, F, it=6, a=.5, b=-.53, w=None):
    from body import nb
    M, d = nb(F, len(V)); d = np.maximum(d, 1)[:, None]
    for i in range(it * 2): q = (M @ V / d - V) * (a if i % 2 == 0 else b); V = V + (q if w is None else q * w[:, None])
    return V
def moved(G, V, N, W):
    """the distance grid after the surface moved from V to W"""
    from scipy.spatial import cKDTree
    d = ((W - V) * N).sum(1); D = G.D.copy(); I_ = np.argwhere(np.abs(D) < 4.5 * G.h); p = G.lo + I_ * G.h; k, i = cKDTree(V).query(p, k=4, workers=2); w = 1 / (k + 2e-4); w /= w.sum(1, keepdims=True); D[tuple(I_.T)] -= ((d[i] * w).sum(1)).astype(f4); return GridFn(D, G.lo, G.h)
def sculpt(S, h=.00125, brush=True, key=None):
    """clay base -> strokes with Blender's sculpt brushes -> smoothed. returns V, F, N, grid"""
    import subprocess, hashlib, pickle; key = hashlib.md5(json.dumps([S.get("shape", {}), S.get("beard"), h, brush, open("clay.py").read().split("def fast_poly")[0], open("strokes.py").read()], sort_keys=True, default=str).encode()).hexdigest()[:12]; f = f"/tmp/clay_{key}.pkl"
    if os.path.exists(f): return pickle.load(open(f, "rb"))
    C = Clay(S.get("shape", {})); V, F, N, G = fast_poly(C.fn, LO, HI, h); V0 = V.copy(); V = taubin(V, F, 5)
    if brush:
        import strokes; g = grad(G, V.astype(f4), .0014)[0]; json.dump(strokes.plan(C, G, S), open("/tmp/strokes.json", "w")); np.savez("/tmp/clay0.npz", V=V, F=F, N=g); r = subprocess.run("rm -f /tmp/clay1.npy; xvfb-run -a -s '-screen 0 1400x1100x24' /usr/bin/blender --factory-startup --python clay_ui.py", shell=True, capture_output=True, text=True, timeout=240, env=dict(PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", HOME="/root", LIBGL_ALWAYS_SOFTWARE="1", LANG="C.UTF-8")); print(r.stdout[-600:] + r.stderr[-600:]) if not os.path.exists("/tmp/clay1.npy") else None; print([l for l in r.stdout.splitlines() if l.startswith("strokes")]); W = np.load("/tmp/clay1.npy").astype(float); d = W - V; l = np.linalg.norm(d, axis=1); d = d * (np.minimum(l, .0032) / np.maximum(l, 1e-9))[:, None]; q = V.copy(); q[:, 0] = np.abs(q[:, 0]); op = C.eye2(q.astype(f4)); inside = (op[3] < .0004) & (op[2] > 0); inside |= (C.gapd(q[:, 0], q[:, 1]) < .0008) & (q[:, 2] > .03) if C.P["gap"] else False; d[inside] = 0; V = V + d
    G2 = moved(G, V0, N, V); N2 = grad(G2, V.astype(f4), .0016)[0]; out = (V, F, N2, G2); pickle.dump(out, open(f, "wb")); return out
def normal_picture(G, size=1024):
    n = size; u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); th = (unwarp(u * 2 - 1) * math.pi).ravel(); y = (v * YH + Y0).ravel(); D = np.stack([np.sin(th), 0 * th, np.cos(th)], 1).astype(f4); P, _ = ray_in(G, np.stack([0 * th, y, 0 * th], 1).astype(f4) + D * .162, -D, .155); N = .55 * grad(G, P, .0013)[0] + .45 * grad(G, P, .0030)[0]; N = N / np.linalg.norm(N, axis=1, keepdims=True); return np.concatenate([(N * .5 + .5) * 255, np.full((n * n, 1), 255.)], 1).round().astype(np.uint8).reshape(n, n, 4)
def soft_head(S, tex=1024, tris=6000, G=None, clay=None, h=.00125, brush=True, tash={}):
    """everything but the hair. returns distance grid, parts, picture"""
    C = Clay(S.get("shape", {})); V, F, N, G = clay if clay else sculpt(S, h, brush); x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; q = V.copy(); q[:, 0] = x; ex, ey, ez, op = C.eye2(q.astype(f4)); K = C.P
    keep = np.clip(1.1 * np.exp(-(op / .007) ** 2) * (ez > 0) + .9 * np.exp(-((x / .030) ** 2 + ((y - K["ny"] + .003) / .020) ** 2)) * (z > .07) + 1. * np.exp(-((y - C.smile(x)) / (.011 if not K["gap"] else .014)) ** 2) * (x < .056) * (z > .04) + .75 * (x > .104) * (np.abs(y + .028) < .042) + .32 * (z > .0) * (y > -.12) + (.34 * np.exp(-((y - K["chy"] + .004) / .026) ** 2) * (z > -.02) if K["gap"] else 0.), 0, 1); V2, F2, K2 = decimate(V, F, np.repeat(keep[:, None], 3, 1), tris * 5); V2, F2, _ = decimate(V2, F2, K2, tris, np.clip(K2[:, 0], 0, 1) * .72); n2 = gradG(G, V2.astype(f4), .0011); (V3, N3), F3, hi = seam(V2, F2, n2); uv = face_uv(V3); uv[hi, 0] = 1. - 1e-4 * 0 + np.minimum(0, 0); th = np.arctan2(V3[:, 0], V3[:, 2]); uv[hi, 0] = 1. ; uv[:, 0] = np.clip(uv[:, 0], .0005, .9995)
    p = Part(V3, F3, S["skin"], "", "skin", N3, "head"); p.uv = uv; p.AO = .35 + .65 * ao_of(G, V3.astype(f4), N3.astype(f4), (.010, .022, .044)); p.along = .55 * sst(.103, .118, np.abs(V3[:, 0])) * (np.abs(V3[:, 1] + .028) < .045) + .25 * np.exp(-((V3[:, 0] / .02) ** 2 + ((V3[:, 1] - K["ny"]) / .014) ** 2)) * (V3[:, 2] > .09); return C, G, [p] + eye_parts(S, C, G) + brow_parts(S, C, G) + nostril_parts(S, C) + ([teeth_part(S, C)] + (tash_parts(S, C, G, **tash) if S.get("beard") not in (None, "stubble") else []) if K["gap"] else []), [paint(S, C, G, tex), normal_picture(G, tex)] if tex else None
JAG = dict(skin="#9e6a52", beard="full", beardc="#211916", hairc="#1f1a1a", hairt="#3d3635", browc="#33241f", iris="#43220f", irisr=.98, lip="#9c5a52", lipu="#6b423d", lipin="#a85f5a", blush=.30, lash=.95,
  shape=dict(fw=.0950, cheek=.0410, cx=.0480, cy=-.040, jw=.0440, jy=-.0790, jr=.0380, jowl=1., chw=.0320, chy=-.1190, chz=.0610, chr=.0225, nose=1.06, nosew=1.20, wing=1.42, bridge=1.25, ny=-.0320, nz=.1070, ex=.0503, ea=.0294, et=.0184, eb=.0147, eR=.0335, ep=2.14, tilt=.07, er=.17, mw=.0405, my=-.0742, mc=-.0650, gap=.0078, gapw=.76, gapu=.46, lh=(.0136, .0122), hang=.16, tashr=.92, neck=.040, ear=1.08, fur=.0042, furdeg=[0, 4.5, 9, 14, 22, 28, 34, 40, 48, 60, 74, 87, 95, 101], furline=[-.1052, -.1032, -.1004, -.0972, -.0940, -.0898, -.0830, -.0748, -.0660, -.0545, -.0375, -.0133, .0207, .0247]),
  brow=dict(x=(.0140, .0300, .0560, .0840), y=(.0400, .0440, .0455, .0305), h=(.0052, .0066, .0056, .0006), up=.7),
  cut=dict(deg=[0, 4.5, 9, 14, 22, 28, 34, 40, 48, 60, 74, 87, 95, 101], line=[-.1052, -.1032, -.1004, -.0972, -.0940, -.0898, -.0830, -.0748, -.0660, -.0545, -.0375, -.0133, .0207, .0247], soul=1., soft=.0210),
  curl=dict(side=.062, top=.066, front=.018, small=.62, w=.86, l=.80, low=-.030, loose=.8))
