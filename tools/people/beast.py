"""Animals: soft clay shapes (distance fields -> mesh -> Blender's decimation), coloured by position, each with a small skeleton.
Units: metres (the game shows them 1.5 times as big, like the people). The nose looks to +Z, the feet stand at y = 0."""
import bpy, sys, time, copy, json, os, math, random, pickle
import numpy as np
import toon; toon.KIND.update(fur=13, scale=14, wing=15, sky=16)
from rig import *; import rig
from clay import fast_poly, taubin, ao_of, gradG, sst, mixc, noise2, GridFn
f4 = np.float32
def sabs(x, e=.006): return np.sqrt(x * x + e * e) - e * .75
def rgbs(h): return hexc(h)
def rot(yaw=0, pitch=0, roll=0):
    """columns: right, up, forward of something that looks to +Z, then is turned"""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); X = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Z = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]); return Y @ X @ Z
def noise3(p, f, seed=0):
    """soft blobs in space, 0..1"""
    p = np.asarray(p, float) * f + seed * 17.31; i = np.floor(p); u = p - i; u = u * u * (3 - 2 * u); h = lambda a: (lambda v: v - np.floor(v))(np.sin(a @ np.array([127.1, 311.7, 74.7])) * 43758.5453); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + h(i + [a, b, c]) * (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
    return o
def segd(V, a, b): a, b = np.asarray(a, float), np.asarray(b, float); ba = b - a; t = np.clip(((V - a) @ ba) / max(ba @ ba, 1e-9), 0, 1); return np.linalg.norm(V - a - t[:, None] * ba, axis=1)
class Eye:
    """a round shiny eye: socket for the clay, the ball, lashes and a lid that can close"""
    def __init__(s, c, R, yaw, pitch=0., roll=0., a=.86, t=.80, b=.66, ep=2.2, iris="#4a2a16", ri=.86, lash=.0042, lashes=3, lid=1.10): s.c = np.array(c, float); s.R = R; s.yaw = yaw; M = rot(math.radians(yaw), math.radians(-pitch), math.radians(roll)); s.o, s.u, s.v = M.T; s.a, s.t, s.b, s.ep = a * R, t * R, b * R, ep; s.iris, s.ri, s.lash, s.lashes, s.lid = iris, ri, lash, lashes, lid
    def op(s, q): r = q - s.c.astype(f4); x, y, z = r @ s.o.astype(f4), r @ s.u.astype(f4), r @ s.v.astype(f4); h = np.where(y > 0, s.t, s.b); return ((np.abs(x / s.a) ** s.ep + np.abs(y / h) ** s.ep) ** (1 / s.ep) - 1) * min(s.a, s.t) * .95, z, np.sqrt((r ** 2).sum(-1))
    def socket(s, d, q, k=.03): op, z, r = s.op(q); d = U(d, r - s.R * s.lid, k); d = sub(d, np.maximum(op, s.R * .1 - z).astype(f4), s.R * .10); return sub(d, r - s.R * 1.03, s.R * .02)
    def parts(s, B, S, m, lashc="#1a0f0d", lidc=None, blink=True):
        """S = L or R, m = mirror (+1 left side x > 0)"""
        M = np.array([m, 1, 1.]); c, o, u, v = s.c * M, s.o * M, s.u * M, s.v * M; e1 = np.cross(u, v) if m > 0 else np.cross(u, v); R = s.R; rings, k = 10, 24; V, UV = [], []
        for i in range(rings + 1):
            a = math.radians(98) * i / rings
            for j in range(k if i else 1): b = j / k * TAU; X, Y = math.cos(b) * math.sin(a), math.sin(b) * math.sin(a); V.append(c + (v * math.cos(a) + e1 * X + u * Y) * R); UV.append((X / s.ri, Y / s.ri))
        V = np.array(V); F = [(0, 1 + j, 1 + (j + 1) % k) for j in range(k)] + [(1 + i * k + j, 1 + (i + 1) * k + j, 1 + (i + 1) * k + (j + 1) % k, 1 + i * k + (j + 1) % k) for i in range(rings - 1) for j in range(k)]; p = Part(V, F, s.iris, "", "eye", nrm(V - c)); p.uv = np.clip(np.array(UV), -3.9, 3.9); y = (V - c) @ u; p.AO = np.clip(.42 + .58 * sst(s.t * 1.05, s.t * .35, y), 0, 1); B.add(p, "head")
        t = np.linspace(-1.02, 1.04, 22); y = s.t * np.clip(1 - np.abs(t / 1.05) ** s.ep, 0, 1) ** (1 / s.ep); X = t * s.a; RL = R * s.lid + .001; on = lambda x, y: c + np.outer(x, o) + np.outer(y, u) + np.outer(np.sqrt(np.maximum(RL ** 2 - x ** 2 - y ** 2, 1e-7)), v)
        if s.lash: P = on(X, y); r = s.lash * np.interp(np.linspace(0, 1, 22), [0, .1, .5, .85, 1], [.25, .7, 1, 1.2, .4]); g = tube(P, r, 6, sq=.7, up=nrm(P - c)); B.add(Part(g[0], g[1] if m > 0 else [q[::-1] for q in g[1]], lashc, "", "flat"), "head")
        for i in range(s.lashes): w = (.96, .80, .58)[i]; x0 = w * s.a; y0 = s.t * (1 - (w / 1.05) ** s.ep) ** (1 / s.ep); P = on(np.array([x0, x0 + R * .10, x0 + R * .22]), np.array([y0, y0 + R * .10, y0 + R * (.26 + .05 * i)])); P[1:] += v * np.array([[R * .04], [R * .06]]); g = tube(P, [s.lash * .85, s.lash * .6, s.lash * .05], 5); B.add(Part(g[0], g[1], lashc, "", "flat"), "head")
        if blink:
            n1, n2 = 9, 16; V = []; RS = R * 1.016
            for i in range(n1 + 1):
                e = .96 + (2.85 - .96) * i / n1
                for j in range(n2 + 1): az = -1.5 + 3. * j / n2; e_ = e - .52 * (az / 1.5) ** 2 * (1 - i / n1); V.append(c + (o * math.sin(az) * math.cos(e_) + u * math.sin(e_) + v * math.cos(az) * math.cos(e_)) * RS)
            V = np.array(V); F = [(i * (n2 + 1) + j, i * (n2 + 1) + j + 1, (i + 1) * (n2 + 1) + j + 1, (i + 1) * (n2 + 1) + j) for i in range(n1) for j in range(n2)]; C = np.repeat((lidc if lidc is not None else hexc("#8a5a40"))[None] if not isinstance(lidc, str) else hexc(lidc)[None], len(V), 0); C[:n2 + 1] = hexc(lashc); b = B.bone("lid" + S, c, "head"); B.axis["lid" + S] = np.round(e1, 4).tolist(); B.add(Part(V, F if m > 0 else [q[::-1] for q in F], C, "", "flat", nrm(V - c)), "lid" + S)
class Beast:
    def __init__(s, name, scale=1.): s.name = name; s.scale = scale; s.bones, s.par, s.J, s.parts, s.segs, s.axis = [], [], [], [], {}, {}
    def bone(s, n, p, par=None, *segs): s.bones.append(n); s.par.append(-1 if par is None else s.bones.index(par)); s.J.append(np.array(p, float)); s.segs[n] = segs; return n
    def w(s, V, only=None, p=6., soft=1.):
        """weights from the distance to each bone's capsules (a, b, radius)"""
        W = np.zeros((len(V), len(s.bones)))
        for i, b in enumerate(s.bones):
            if (only and b not in only) or not s.segs[b]: continue
            d = np.min([segd(V, a, e) / r for a, e, r in s.segs[b]], 0); W[:, i] = 1 / (np.maximum(d, .02) ** p + 1e-5)
        top = np.sort(W, 1)[:, -3][:, None] if W.shape[1] > 2 else 0; W = np.where(W >= top, W, 0); W = W / W.sum(1, keepdims=True); W = np.where(W < .04, 0, W); return W / W.sum(1, keepdims=True)
    def add(s, p, bone=None, W=None):
        """a finished piece on one bone, or with its own weights"""
        s.parts.append(p); p.bone_ = bone; p.W_ = W; return p
    def both(s, f):
        for S, m in (("L", 1), ("R", -1)): f(S, m)
    def skin(s, fn, lo, hi, h, tris, keep=None, A="#ffffff", B="#888888", m=None, uv=None, only=None, taub=4, kind="fur", ao=(.03, .07, .15, .30), p=6., W=None, sm=None):
        t = time.time(); V, F, N, G = fast_poly(fn, lo, hi, h); V = taubin(V, F, taub); s.G, s.fn = G, fn; k = np.clip(keep(V), 0, 1) if keep else np.zeros(len(V)); 
        if len(F) > tris * 5: V, F, K = decimate(V, F, np.repeat(k[:, None], 3, 1), tris * 5)
        else: K = np.repeat(k[:, None], 3, 1)
        V, F, K = decimate(V, np.array(F), K, tris, np.clip(K[:, 0], 0, 1) * .72); V = np.asarray(V); N = gradG(G, V.astype(f4), h * 1.1); C = A(V, N) if callable(A) else np.repeat(hexc(A)[None], len(V), 0); q = Part(V, F, np.clip(C, 0, 1), "", kind, N); q.AO = .34 + .66 * ao_of(G, V.astype(f4), N.astype(f4), ao); q.T = np.clip(B(V, N) if callable(B) else np.repeat(hexc(B)[None], len(V), 0), 0, 1); q.along = np.clip(m(V, N), 0, 2) if m is not None else np.zeros(len(V)); q.uv = uv(V, N) if uv else None; s.add(q, None, W(V) if W else s.w(V, only, p)); print(f"  {s.name}: {len(F)} tris {time.time() - t:.1f} s", flush=True); return q
    def blob(s, c, r, col, bone, kind="fur", M=None, n=(8, 12), **k):
        a, b = n; V = [(0, 1, 0)] + [(math.sin(math.pi * i / a) * math.cos(j / b * TAU), math.cos(math.pi * i / a), math.sin(math.pi * i / a) * math.sin(j / b * TAU)) for i in range(1, a) for j in range(b)] + [(0, -1, 0)]; e = 1 + (a - 1) * b; F = [(0, 1 + (j + 1) % b, 1 + j) for j in range(b)] + [(1 + i * b + j, 1 + i * b + (j + 1) % b, 1 + (i + 1) * b + (j + 1) % b, 1 + (i + 1) * b + j) for i in range(a - 2) for j in range(b)] + [(e, e - b + j, e - b + (j + 1) % b) for j in range(b)]; V = np.array(V, float); r = np.array(r, float) * np.ones(3); N = nrm(V / r); V = V * r
        if M is not None: V, N = V @ M.T, N @ M.T
        q = Part(V + np.array(c), F, col, "", kind, N); q.T = q.C.copy(); s.add(q, bone); return q
    def hoof(s, x, z, r, h, col, bone):
        """a small rounded hoof under a leg that ends at (x, z)"""
        q = s.tube([(x, h * 1.25, z), (x, h * .8, z + r * .05), (x, h * .25, z + r * .22), (x, .002, z + r * .28), (x, .0, z + r * .28)], [r * .80, r * .96, r * 1.10, r * 1.14, r * .1], col, bone, "gloss", 12); return q
    def tube(s, P, r, col, bone=None, kind="fur", k=8, W=None, sq=1., up=None, cols=None):
        P = np.asarray(P, float); g = tube(P, np.asarray(r, float) * np.ones(len(P)), k, sq=sq, **({} if up is None else dict(up=up))); q = Part(g[0], g[1], col, "", kind); 
        if cols is not None: i = np.minimum(np.arange(len(q.V)) // k, len(P) - 1); q.C = np.asarray(cols)[i]
        q.T = q.C.copy(); s.add(q, bone, W(q.V) if W else None); return q
    def warp(s, f):
        """change the proportions of everything at once: f(points) -> points"""
        for p in s.parts: p.V = f(p.V); p.N = p.N if p.kind in ("fur", "scale", "sky", "eye") or getattr(p, "keepN", False) or isinstance(s, tuple(c for c in Beast.__subclasses__())) else vnormals(p.V, p.F)
        s.J = [f(j[None])[0] for j in s.J]
    def shade(s, parts, n=16, far=.25): ao.bake(s.parts, lambda p: any(p is q for q in parts), n=n, far=far)
    def merged(s):
        A, F, b = [], [], 0
        for p in orient([q for q in s.parts]):
            n = len(p.V); f = lambda a, d: np.full(n, d, float) if a is None else np.asarray(a, float); uv = getattr(p, "uv", None); uv = np.full((n, 2), -4. if toon.KIND[p.kind] >= 13 else -1.) if uv is None else np.asarray(uv, float); T = getattr(p, "T", None); T = p.C if T is None else T; W = p.W_
            if W is None: W = np.zeros((n, len(s.bones))); W[:, s.bones.index(p.bone_)] = 1
            nb = max(4, len(s.bones)); W = np.concatenate([W, np.zeros((n, nb - W.shape[1]))], 1) if W.shape[1] < nb else W
            A.append(np.concatenate([p.V * s.scale, p.N, np.clip(p.C, 0, 1), f(getattr(p, "tint", None), 0.)[:, None], np.full((n, 1), toon.KIND[p.kind]), f(getattr(p, "AO", None), 1.)[:, None], f(getattr(p, "along", None), 0.)[:, None], uv, T, W], 1)); F += [(q[0] + b, q[i] + b, q[i + 1] + b) for q in p.F for i in range(1, len(q) - 1)]; b += n
        return np.concatenate(A), np.array(F)
    def head(s): return dict(bones=s.bones, parent=s.par, joint=[np.round(j * s.scale, 5).tolist() for j in s.J], axis=s.axis, size=round(1 / s.scale, 4))
_q = rig.quant
def quant2(A):
    pos, uv, pl = _q(A); raw = A[:, 10] >= 12.5; t = np.clip(np.round(A[:, 15:18] * 127), 0, 127).astype(np.int8).view(np.uint8); pl[8] = np.where(raw[:, None], t, pl[8]); return pos, uv, pl
rig.quant = quant2
