"""The toon people. Heads are sculpted from soft shapes (head.py), hair is chunky, bodies keep real anatomy underneath.
Every piece is a Part: vertices, faces, a colour per vertex, a slot (which outfit colour tints it) and a kind (how it is shaded)."""
import sys; sys.path.insert(0, "."); import numpy as np, math, random, json
from head import *; from sdf import *
TAU = math.pi * 2
KIND = dict(skin=0, hair=1, cloth=2, gloss=3, metal=4, eye=5, flat=6, glow=7, velvet=8, leather=9, denim=10, glass=11, brow=12)
def hexc(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def nrm(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def vnormals(V, F):
    V = np.asarray(V, float); N = np.zeros_like(V)
    for f in F:
        n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) if len(f) == 3 else np.cross(V[f[2]] - V[f[0]], V[f[3 % len(f)]] - V[f[1]])
        for i in f: N[i] += n
    return nrm(N)
class Part:
    def __init__(s, V, F, col="#ffffff", slot="", kind="flat", N=None, bone=None, ink=1.):
        s.V = np.asarray(V, float); s.F = [tuple(map(int, f)) for f in F]; c = np.asarray(col if not isinstance(col, str) else hexc(col), float); s.C = np.repeat(c[None], len(s.V), 0) if c.ndim == 1 else c; s.slot = slot; s.kind = kind; s.N = vnormals(s.V, s.F) if N is None else np.asarray(N, float); s.bone = bone; s.ink = ink
def coil(c, axis, R, turns, rise, th, start=0., n=17, k=6, shrink=.72, hand=1, tip=.45, root=None, sq=.86):
    a = nrm(axis); e1 = nrm(np.cross(a, [.31, .52, .79])); e2 = np.cross(a, e1); t = np.linspace(0, 1, n) ** .92; w = start + hand * t * turns * TAU; rr = R * (1 - shrink * t ** .85); P = c + a * (rise * t)[:, None] + (e1 * np.cos(w)[:, None] + e2 * np.sin(w)[:, None]) * rr[:, None]
    if root is not None: P[0] = P[0] * .4 + root * .6
    v, f = tube(P, th * np.interp(t, [0, .12, .6, 1], [.65, 1, .95, tip]), k, sq=sq, up=np.repeat(a[None], n, 0)); g = np.array([.5 + .5 * math.sin(j / k * TAU) for j in range(k)]); coil.shade = np.concatenate([g * (.55 + .45 * (1 - q)) for q in t]); return v, f
def lock(pts, th, k=6, n=14, sq=.62, up=(0, 0, 1.)):
    """a fat strand through a few points, thick in the middle and pointed at the end"""
    pts = np.asarray(pts, float); u = np.linspace(0, 1, len(pts)); t = np.linspace(0, 1, n); from scipy.interpolate import CubicSpline; P = CubicSpline(u, pts)(t); return tube(P, th * np.interp(t, [0, .15, .5, .85, 1], [.72, .95, 1, .55, .06]), k, sq=sq, up=np.array(up))
def merge(L):
    V, F, b = [], [], 0
    for v, f in L: V.append(v); F += [[i + b for i in q] for q in f]; b += len(v)
    return np.concatenate(V), F
def decimate(V, F, C, target, keep=None):
    """Blender's collapse decimation; keep = weight per vertex, 1 keeps detail"""
    import bpy
    F = np.asarray(F); me = bpy.data.meshes.new("d"); me.from_pydata(np.asarray(V).tolist(), [], F.tolist()); a = me.color_attributes.new("c", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([C, np.ones((len(V), 1))], 1).ravel()); o = bpy.data.objects.new("d", me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1., target / (len(F) * (2 if F.shape[1] == 4 else 1))); m.use_symmetry = True; m.symmetry_axis = "X"
    if keep is not None: g = o.vertex_groups.new(name="k"); [g.add([i], float(1 - w), "REPLACE") for i, w in enumerate(keep) if w < 1]; m.vertex_group = "k"; m.vertex_group_factor = 6.
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); W = np.empty(len(q.vertices) * 3); q.vertices.foreach_get("co", W); K = np.empty(len(q.vertices) * 4); q.color_attributes["c"].data.foreach_get("color", K); G = [tuple(p.vertices) for p in q.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return W.reshape(-1, 3), G, K.reshape(-1, 4)[:, :3]
def face(P, look, tris=5200):
    """head with eyes, lids, brows, mouth and (optionally) beard. look: skin, iris, lip, brow colours and shapes"""
    fn, P = head_fn(P); V, F, N = polygonise(fn, (-.155, -.262, -.15), (.155, .175, .15), .0024); S_ = hexc(look["skin"]); x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; mix = lambda C, c, w: C + (np.asarray(c) - C) * np.clip(w, 0, 1)[:, None]; C = np.repeat(S_[None], len(V), 0)
    warm = np.clip(S_ * np.array(look.get("warm", (1.18, .84, .78))) + [.05, 0, 0], 0, 1); C = mix(C, warm, .62 * np.exp(-((x - .062) / .020) ** 2 - ((y + .046) / .015) ** 2) * (z > 0) * look.get("blush", 1.)); C = mix(C, warm, .45 * np.exp(-(V[:, 0] / .016) ** 2 - ((y + .046) / .012) ** 2) * (z > .08)); C = mix(C, warm * .9, .5 * sst(.108, .118, x) * (y > -.06)); C = mix(C, S_ * .45, .85 * np.exp(-((x - .0068 * P["nosew"]) / .0042) ** 2 - ((y + .0585 - P["noseup"]) / .0032) ** 2) * (z > .09))
    keep = np.clip(1.3 * np.exp(-(((x - P["ex"]) / .045) ** 2 + ((y - P["ey"]) / .042) ** 2)) * (z > .02) + .9 * np.exp(-((x / .022) ** 2 + ((y + .045) / .022) ** 2)) * (z > .06) + .7 * (x > .098) * (np.abs(y) < .05) + .5 * np.exp(-((x / .04) ** 2 + ((y - P["my"]) / .02) ** 2)) * (z > .05), 0, 1); parts = []
    if look.get("beard"): C, parts = beard(fn, P, V, F, C, look, parts); 
    if look.get("fade"): c, w = look["fade"](V); C = mix(C, c, w)
    V2, F2, C2 = decimate(V, F, C, tris, keep); n2, _ = grad(fn, V2); parts.insert(0, Part(V2, F2, C2, "skin", "skin", n2, "head"))
    for s, L in ((1, "L"), (-1, "R")):
        from eyes import eyeball
        c = np.array([P["ex"] * s, P["ey"], P["ez"]]); R = P["R"]; ev, ef, ec = toon_eye(R * .985, look["iris"], look.get("ir", .66), look.get("pu", .36)); parts.append(Part(ev + c, ef, ec, "", "eye", nrm(ev), "eye" + L, 0.))
        for nx, ny, r in ((.30, .36, .175), (-.27, -.25, .085)): n = nrm([nx, ny, .9]); d, f = disc(r * R); parts.append(Part(d @ frame(n).T + c + n * R * 1.012, f, "#ffffff", "", "glow", np.repeat(n[None], len(d), 0), "eye" + L, 0.))
        U_ = eyelid_curve(P, True, 24, -.97, 1.0, 1.125); t = np.linspace(0, 1, len(U_)); la = look.get("lash", .0030); r = la * np.interp(t, [0, .12, .5, .85, 1], [.25, .6, .92, 1.15, .5]); g = tube(U_ + np.array([[0, .0006, .0006]]), r, 6, sq=.75); parts.append(Part(*(g if s > 0 else mirror(*g)), look.get("lashc", "#1c1210"), "", "flat", None, "lid" + L, 0.))
        if look.get("wing"):
            for k, (u, ln) in enumerate(((.80, .010), (.90, .013), (.985, .015))): i = int(u * 23); b = U_[i]; d = nrm(b - c * [s, 1, 1] + [.012, .014, 0]); g = tube([b, b + d * ln * .55 + [0, .001, 0], b + d * ln + [.001, .0045, -.001]], [la * .95, la * .6, .0001], 5); parts.append(Part(*(g if s > 0 else mirror(*g)), look.get("lashc", "#1c1210"), "", "flat", None, "lid" + L, 0.))
        D = eyelid_curve(P, False, 18, -.9, .95, 1.122); g = tube(D, .0011, 5); parts.append(Part(*(g if s > 0 else mirror(*g)), S_ * .55, "skin", "flat", None, "head", 0.))
        b = brow(fn, P, **look.get("browshape", {})); b = (b[0], [q[::-1] for q in b[1]]); parts.append(Part(*(b if s > 0 else mirror(*b)), look.get("browc", "#1b1412"), "hair", "flat", None, "brow" + L, .6))
    parts += mouth(fn, P, look); return fn, P, parts
def sst(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def frame(n): a = nrm(np.cross([0, 1, 0], n)); return np.stack([a, np.cross(n, a), n], 1)
def disc(r, n=14, sy=1.12): return np.array([(0, 0, 0)] + [(math.cos(i / n * TAU) * r, math.sin(i / n * TAU) * r * sy, 0) for i in range(n)]), [(0, i + 1, (i + 1) % n + 1) for i in range(n)]
def toon_eye(R, iris, ir=.66, pu=.36, n=28):
    """flat graphic iris: dark rim, main colour, lighter glow at the bottom, pupil; the white has a soft shade under the lid"""
    I = hexc(iris); W = np.array([.985, .975, .96]); rings = [(0, "p"), (pu * .97, "p"), (pu, "i"), (ir * .86, "i"), (ir * .87, "r"), (ir, "r"), (ir * 1.01, "w"), (.80, "w"), (.95, "w"), (1., "w")]; V, C, F = [(0, 0, R)], [(.05, .03, .03)], []
    def col(t, k):
        if k == "p": return np.array([.05, .03, .035])
        if k == "r": return I * .34
        if k == "i": g = .5 - .5 * math.sin(t); return np.clip(I * (.72 + .95 * g) + np.array([.10, .07, .02]) * g, 0, 1)
        return W * (1 - .26 * max(0, math.sin(t)) ** 1.5)
    for s, k in rings[1:]:
        a = math.asin(min(1, s))
        for j in range(n): t = j / n * TAU; V.append((math.cos(t) * math.sin(a) * R, math.sin(t) * math.sin(a) * R, math.cos(a) * R)); C.append(col(t, k))
    for a in (1.9, 2.4):
        for j in range(n): t = j / n * TAU; V.append((math.cos(t) * math.sin(a) * R, math.sin(t) * math.sin(a) * R, math.cos(a) * R)); C.append(W)
    m = (len(V) - 1) // n; F += [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]; F += [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]; return np.array(V), F, np.clip(np.array(C), 0, 1)
def mouth(fn, P, look):
    """a drawn smile lying on the face: dark inside, a row of teeth, a hint of tongue, a line around it and a soft lower lip. Rows follow the jaw bone by their weight"""
    w, y0, sm, op = P["mw"], P["my"], P["smile"], look.get("open", .0095); n = 23; u = np.linspace(-1, 1, n); X = u * w; top = y0 + sm * np.abs(u) ** 2.0; arch = np.clip(1 - np.abs(u) ** 2.4, 0, None) ** .75; out = []
    def row(t, dz): q = drop(fn, np.stack([X, top - op * arch * t], 1)); q[:, 2] += dz; return q
    def strip(ts, dz): V = np.concatenate([row(t, dz) for t in ts]); return V, [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(ts) - 1) for i in range(n - 1)], np.repeat(ts, n)
    for ts, c, dz in (((0, .5, 1.), "#4a1518", .0012), ((.02, .30, .56), "#fffaf2", .0018), ((.72, .98), "#d9696a", .0018)): V, F, j = strip(np.array(ts), dz); p = Part(V, F, c, "", "flat", np.repeat([[0, 0, 1.]], len(V), 0), "head", 0.); p.jaw = np.clip(j * 1.0, 0, 1) if c != "#fffaf2" else np.clip(j * .25, 0, 1); out.append(p)
    lc = look.get("lip", "#8f4a40"); 
    for t0, r, c, jw in ((0, .0019, look.get("lipu", lc), 0.), (1., .0034 * look.get("lipfull", 1.), lc, 1.)):
        q = row(t0, .0016); th = r * np.interp(np.abs(u), [0, .7, .95, 1], [1, .85, .55, .35]); q[:, 1] += (th * .55 if t0 == 0 else -th * .75) * arch ** .5; g = tube(q, th, 6, sq=.75, up=(0, 0, 1.)); p = Part(*g, c, "", "skin", None, "head", 0.); p.jaw = np.full(len(g[0]), jw) * np.repeat(arch ** .5, 6); out.append(p)
    return out
def beard(fn, P, V, F, C, look, parts):
    """drawn beard: a crisp shape on the skin with a little thickness"""
    b = hexc(look.get("beardc", "#1d1412")); d = look.get("beard"); my, op = P["my"], look.get("open", .0095); mixc = lambda C, c, w: C + (np.asarray(c) - C) * np.clip(w, 0, 1)[:, None]
    def mask(V):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; line = np.interp(x, [0, .030, .040, .056, .074, .088, .098, .12], [my - .024, my - .022, my + .006, my - .010, my + .004, my + .036, my + .078, my + .08]); low = np.interp(z, [-.02, .02, .05, .09], [.03, -.100, -.128, -.150]); a = np.minimum(line - y, y - low); a = np.minimum(a, z - np.interp(y, [-.13, -.05, 0], [.004, .020, .018])); lip = (np.sqrt((x / (P["mw"] + .0075)) ** 2 + ((y - my + op * .5) / (op * .5 + .0100)) ** 2) - 1) * .012; a = np.minimum(a, lip)
        m = np.minimum(np.minimum(my + .0245 - .34 * x - 5 * np.maximum(0, .006 - x) ** 1.5 - y, y - (my + .0056 + .16 * x)), (P["mw"] + .011 - x)); m = np.where((x < P["mw"] + .013) & (z > .05), m, -1); c = np.minimum(np.minimum(x - P["mw"] - .0005, P["mw"] + .0135 - x), np.minimum(my + .012 - y, y - my + .034)); c = np.where(z > .04, c, -1); return np.maximum(np.maximum(a, m), c)
    m = mask(V); C = mixc(C, b, sst(-.0022, .0012, m) * d); F = np.asarray(F); k = (m[F] > -.004).any(1); u = np.unique(F[k]); r = np.full(len(V), -1); r[u] = np.arange(len(u)); v = V[u]; n, _ = grad(fn, v); mm = m[u]; v = v + n * np.where(mm > 0, .0030 * np.clip(mm / .006, 0, 1) ** .6, -.0025)[:, None]; v2, f2, c2 = decimate(v, r[F[k]], np.repeat(b[None], len(v), 0), 1500); parts.append(Part(v2, f2, c2, "hair", "hair", None, "head", .4)); parts[-1].jaw_auto = True; return C, parts
