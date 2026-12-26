"""Cute toon people: big round head, drawn anime face, small soft body. Everything is sculpted from soft shapes."""
from toon import Part, KIND, hexc, nrm, tube, mirror, merge, decimate, vnormals, coil
import toon
from sdf import *
import numpy as np, math, random, sys
TAU = math.pi * 2
def sst(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mixc(a, b, w): return a + (np.asarray(b, float) - a) * np.clip(np.asarray(w, float), 0, 1)[..., None]
HD = dict(w=.122, h=.122, fw=.102, cheek=.046, cheeky=-.050, chin=.030, chiny=-.098, nose=1., nosew=1., ear=1.)
def skull(P):
    P = {**HD, **P}
    def fn(p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); d = ell(q, (0, .030, -.008), (P["w"], P["h"], .120)); d = U(d, ell(q, (0, -.042, .018), (P["fw"], .078, .092)), .05); d = U(d, sph(q, (.052, P["cheeky"], .050), P["cheek"]), .045); d = U(d, ell(q, (0, P["chiny"], .058), (P["chin"], .022, .024)), .045)
        n = P["nose"]; d = U(d, ell(q, (0, -.041, .1215), (.0135 * n * P["nosew"], .0105 * n, .0125 * n)), .014); d = U(d, ell(q, (.0105 * n * P["nosew"], -.0445, .1170), (.0080 * n, .0070 * n, .0085 * n)), .008)
        e = P["ear"]; r = (q - np.array([.1185, -.016, -.006], f4)) / e; r = r @ rotm(0, -.35, 0).astype(f4); b = ell(r, (.004, 0, 0), (.0125, .0290, .0215)); b = sub(b, ell(r, (.0165, .002, .004), (.0110, .0175, .0125)), .006); return U(d, b * e, .008)
    return fn, P
def lay(fn, x, y, lift):
    """put flat drawn points onto the face"""
    q = drop(fn, np.stack([np.ravel(x), np.ravel(y)], 1), z0=.2, z1=-.05); n, _ = grad(fn, q, 1.5e-3); return q + n * lift, n
def drawn(fn, V, F, n, col, bone, kind="eye", ink=0.):
    F = [f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] > 0 else f[::-1] for f in F]; return Part(V, F, col, "", kind, n, bone, ink)
def disc(fn, cx, cy, a, b, col, lift, bone, p=2.2, rings=5, n=32, rot=0., kind="eye"):
    """a filled superellipse with a colour per point: col(u, v) with u, v in -1..1"""
    U_, V_, F = [0], [0], []
    for k in range(1, rings + 1):
        r = k / rings
        for i in range(n): t = i / n * TAU; c, s = math.cos(t), math.sin(t); U_.append(r * math.copysign(abs(c) ** (2 / p), c)); V_.append(r * math.copysign(abs(s) ** (2 / p), s))
    U_, V_ = np.array(U_), np.array(V_); x, y = U_ * a, V_ * b; X, Y = cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot); v, nn = lay(fn, X, Y, lift); F = [(0, i + 1, (i + 1) % n + 1) for i in range(n)] + [(1 + k * n + i, 1 + (k + 1) * n + i, 1 + (k + 1) * n + (i + 1) % n, 1 + k * n + (i + 1) % n) for k in range(rings - 1) for i in range(n)]; C = np.array([hexc(col)] * len(U_)) if isinstance(col, str) else np.clip(np.stack([col(u, w) for u, w in zip(U_, V_)]), 0, 1); return drawn(fn, v, F, nn, C, bone, kind)
def stroke(fn, pts, th, col, lift, bone, n=26, kind="flat"):
    """a brush stroke on the face: points (x, y), thickness along the way"""
    from scipy.interpolate import CubicSpline
    pts = np.asarray(pts, float); u = np.linspace(0, 1, len(pts)); t = np.linspace(0, 1, n); P = CubicSpline(u, pts)(t); T = np.gradient(P, axis=0); N = np.stack([-T[:, 1], T[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; w = np.interp(t, np.linspace(0, 1, len(th)), th) / 2; A = np.concatenate([P + N * w[:, None], P, P - N * w[:, None]]); v, nn = lay(fn, A[:, 0], A[:, 1], lift); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(2) for i in range(n - 1)]; return drawn(fn, v, F, nn, col, bone, kind)
def eye(fn, s, E):
    """one anime eye: s = side"""
    cx, cy, a, b = E["x"] * s, E["y"], E["a"], E["b"]; I = hexc(E["iris"]); L = "L" if s > 0 else "R"; out = []; ln = hexc(E.get("line", "#20130f")); lid = E.get("lid", .10)
    white = lambda u, v: np.array([1., .985, .965]) * (1 - .22 * sst(.35, .95, v)); out.append(disc(fn, cx, cy, a, b, white, .0006, "eye" + L, 2.5))
    def iris(u, v): r = math.hypot(u, v); g = .5 - .5 * v; c = I * (.42 + 1.05 * g ** 1.2) + np.array([.16, .10, .03]) * max(0, g - .45) * 1.3; return c * (.45 if r > .90 else 1.)
    ix, iy, ia, ib = cx - s * a * .08, cy + b * .02, a * .80, b * .86; out.append(disc(fn, ix, iy, ia, ib, iris, .0013, "eye" + L, 2.05, 10)); out.append(disc(fn, ix, iy + ib * .06, ia * .48, ib * .50, "#120a09", .0019, "eye" + L, 2.05, 3))
    out.append(disc(fn, ix + ia * .34, iy + ib * .42, ia * .32, ib * .30, "#ffffff", .0025, "eye" + L, 2.1, 2, 18, kind="glow")); out.append(disc(fn, ix - ia * .36, iy - ib * .44, ia * .15, ib * .13, "#ffffff", .0025, "eye" + L, 2.1, 2, 12, kind="glow"))
    th = E.get("lash", .0072); X = lambda u, v: (cx + u * a * s, cy + v * b); top = [X(-1.02, .12 - lid), X(-.82, .66 - lid), X(-.30, 1.0 - lid), (X(.35, 1.0 - lid)), X(.88, .62 - lid), X(1.12, .10 - lid)]; out.append(stroke(fn, top, [th * .35, th * .8, th, th * 1.15, th * 1.25, th * .5], ln, .0032, "lid" + L))
    if E.get("fem"): out += [stroke(fn, [X(.92, .52 - lid), X(1.18, .70 - lid), X(1.36, 1.0 - lid)], [th * .8, th * .55, th * .1], ln, .0032, "lid" + L, 8), stroke(fn, [X(1.04, .26 - lid), X(1.30, .36 - lid), X(1.50, .58 - lid)], [th * .7, th * .5, th * .1], ln, .0032, "lid" + L, 8)]
    out.append(stroke(fn, [X(-.45, -.99), X(.1, -1.06), X(.72, -.84)], [.0006, .0020, .0008], ln * 1.6, .0016, "head", 14)); out.append(stroke(fn, [X(-.70, 1.16 - lid), X(0, 1.42 - lid), X(.80, 1.14 - lid)], [.0004, .0017, .0005], hexc(E["skin"]) * .58, .0010, "head", 16)); return out
def mouth(fn, M):
    """happy open mouth with teeth and tongue; the lower rows follow the jaw bone"""
    w, y0, op, up = M["w"], M["y"], M["open"], M.get("up", .0045); n = 25; u = np.linspace(-1, 1, n); X = u * w; top = y0 + up * np.abs(u) ** 1.8 * 1.; arch = np.clip(1 - np.abs(u) ** 2.2, 0, None) ** .62; out = []
    def row(t, l): return lay(fn, X, top - op * arch * t, l)
    def strip(ts, l, c, jaw):
        V, N = zip(*[row(t, l) for t in ts]); F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(ts) - 1) for i in range(n - 1)]; p = drawn(fn, np.concatenate(V), F, np.concatenate(N), c, "head", "eye"); p.jaw = np.repeat(np.array(ts, float), n) * jaw; out.append(p)
    strip((0, .35, .7, 1.), .0010, "#5a1c20", 1.); strip((.0, .18, .34), .0017, "#fffdf8", .15); strip((.62, .80, .985), .0017, "#ea7f7c", 1.)
    lc = hexc(M.get("lip", "#7a3a32"))
    for t, th in ((0., M.get("lipu", .0030)), (1., M.get("lipl", .0042))): v0 = top - op * arch * t + (th * .3 if t == 0 else -th * .45) * arch ** .5; g = stroke(fn, np.stack([X, v0], 1)[::2], [th * .5, th * .9, th, th, th, th * .9, th * .5], lc if t == 0 else lc * 1.18, .0024, "head", 26, "skin"); g.jaw = np.full(len(g.V), t) * np.tile(np.clip(1 - np.linspace(-1, 1, 26) ** 2, 0, 1) ** .5, 3); out.append(g)
    return out
def person_head(L):
    """L: the look. returns the surface function and the parts, in head space"""
    fn, P = skull(L.get("shape", {})); S_ = hexc(L["skin"]); V, F, N = polygonise(fn, (-.16, -.135, -.14), (.16, .165, .15), .0030); x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(S_[None], len(V), 0); warm = np.clip(S_ * [1.18, .80, .74] + [.06, 0, 0], 0, 1); bl = L.get("blush", 1.)
    C = mixc(C, warm, .85 * bl * np.exp(-((x - .066) / .017) ** 2 - ((y + .052) / .011) ** 2) * (z > 0)); C = mixc(C, warm, .5 * np.exp(-(V[:, 0] / .017) ** 2 - ((y + .040) / .010) ** 2) * (z > .11)); C = mixc(C, warm * .9, .6 * sst(.120, .128, x) * (z > -.02))
    if L.get("scalp"): c, w = L["scalp"](V); C = mixc(C, c, w)
    keep = np.clip(1. * np.exp(-((x / .024) ** 2 + ((y + .042) / .020) ** 2)) * (z > .09) + .8 * (x > .110) * (np.abs(y + .016) < .036) + .35 * (z > .03), 0, 1); V, F, C = decimate(V, F, C, L.get("tris", 3400), keep); n, _ = grad(fn, V, 1.2e-3); out = [Part(V, F, C, "skin", "skin", n, "head")]
    E = dict(x=.0445, y=-.008, a=.0225, b=.0275, iris="#5a3017", skin=L["skin"]); E.update(L.get("eye", {}))
    for s in (1, -1): out += eye(fn, s, E)
    b = L.get("brow", {}); bx, by, bt = b.get("x", (.020, .046, .074)), b.get("y", (.0285, .0350, .0265)), b.get("th", .0098)
    for s in (1, -1): q = stroke(fn, [(s * X, Y) for X, Y in zip(bx, by)], [bt * .75, bt, bt * .95, bt * .35], hexc(b.get("col", "#1b1210")), .0034, "brow" + ("L" if s > 0 else "R"), 18); out.append(q)
    out += mouth(fn, {**dict(w=.0205, y=-.0665, open=.0125), **L.get("mouth", {})}); return fn, out
def beard_shell(fn, mask, th, col, tris=1100, slot="hair", ink=.7, h=.0028):
    """a soft-edged layer on the face, wherever mask(p) < 0"""
    f = lambda p: I(fn(p) - th, mask(p), .005); g = lambda p: sub(f(p), fn(p) + .004, 0.); V, F, N = polygonise(g, (-.14, -.135, -.03), (.14, .02, .15), h); V, F, C = decimate(V, F, np.repeat(hexc(col)[None], len(V), 0), tris); n, _ = grad(f, V, 1.2e-3); return Part(V, F, C, slot, "hair", n, "head", ink)
