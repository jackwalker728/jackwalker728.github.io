"""Clothes, shoes and accessories, all grown from the body"""
from body import *
JB = dict(mac=dict(gender=1., muscle=.60, weight=.62, race=(.3, .3, .4)), tw=dict(torso__torso_scale_horiz=.25), sh=dict(head=1., eye=1., legs=.90, hand=1.12, foot=1.10))
NECKR = .076; HS, HC = 1.10, None                                   # head size; head centre is set per body
def head_at(B): return B.J["neck"] + np.array([0, .185 * HS - .01, .030 * HS])
def seg(P, a, b): d = b - a; return ((P - a) @ d) / (d @ d)
def radial(P, a, b): d = nrm(b - a); q = P - a; return np.linalg.norm(q - (q @ d)[:, None] * d, axis=1)
def neckhole(B, drop=.0, tilt=.30, vee=0., vw=.05, wide=.0):
    """opening at the root of the neck: a tilted plane, lower in front; vee cuts a V (or a wide scoop) into the chest"""
    n = B.J["neck"]; a, b = n + [0, -.10, -.022], n + [0, .06, .012]
    def D(P): y = n[1] - .016 - drop - tilt * (P[:, 2] - n[2]) - vee * np.clip(1 - np.abs(P[:, 0]) / vw, 0, 1) * (P[:, 2] > .0); q = P * [1 / (1 + wide), 1, 1]; return np.minimum(.125 - radial(q, a, b), P[:, 1] - y)
    return D
def sleeve(B, t):
    def D(P): s = np.where(P[:, 0] > 0, 1, -1); q = P * np.stack([s, s * 0 + 1, s * 0 + 1], 1); a, b = B.J["armL"], B.J["foreL"]; L = np.linalg.norm(b - a); return np.where((q[:, 0] > a[0] - .01) & (radial(q, a, b) < .13), (seg(q, a, b) - t) * L, -1.)
    def D2(P): s = np.where(P[:, 0] > 0, 1, -1); q = P * np.stack([s, s * 0 + 1, s * 0 + 1], 1); a, b = B.J["foreL"], B.J["handL"]; L = np.linalg.norm(b - a); return np.where((seg(q, B.J["armL"], a) > .8) & (radial(q, a, b) < .13), (seg(q, a, b) - (t - 1)) * L, -1.)
    return D if t <= 1 else D2
def above(y, tilt=0.): return lambda P: P[:, 1] - y - tilt * P[:, 2]
def below(y, tilt=0.): return lambda P: y + tilt * P[:, 2] - P[:, 1]
def arm_t(B, P): q = np.abs(P[:, 0])[:, None] * [1, 0, 0] + P * [0, 1, 1]; return seg(q, B.J["armL"], B.J["foreL"]), seg(q, B.J["foreL"], B.J["handL"])
def is_arm(B): return lambda P: (np.abs(P[:, 0]) > B.J["armL"][0] - .005) & (arm_t(B, P)[0] > .05) & (np.minimum(radial(np.abs(P[:, 0])[:, None] * [1, 0, 0] + P * [0, 1, 1], B.J["armL"], B.J["foreL"]), radial(np.abs(P[:, 0])[:, None] * [1, 0, 0] + P * [0, 1, 1], B.J["foreL"], B.J["handL"])) < .13)
def top(B, hem, slv, off=.012, fit=None, hemoff=.02, slvoff=.012, neck=-.014, tilt=.30, vee=0., vw=.05, wide=0., smooth=8, drape=.006, seed=1, lv=1, rim=True, belly=.0, flare=.04, legw=.5, pleat=0, waist=0., armfold=1.):
    """shirts, jackets, dresses. below the hips the cloth is a free tube, so it can end anywhere"""
    y0 = B.J["hips"][1] + .035; r = np.random.default_rng(seed); ph = r.uniform(0, TAU, 6); long = hem < y0 - .02; hc = max(hem, y0)
    def pick(P, W): t, u = arm_t(B, P); a = np.abs(P[:, 0]) > B.J["armL"][0]; return (P[:, 1] > hc - .07) & (W["shinL"] + W["shinR"] < .01) & ~(a & ((t > slv + .22) if slv <= 1 else (u > slv - 1 + .16)))
    c = Cloth(B, TIGHT, pick, lv); c.smooth(smooth); A = is_arm(B)
    def O(P): t, u = arm_t(B, P); arm = A(P); body = off + (hemoff - off) * sst(B.J["chest"][1], hc, P[:, 1]) + belly * np.exp(-((P[:, 1] - B.J["spine"][1]) / .10) ** 2) * (P[:, 2] > 0) - waist * np.exp(-((P[:, 1] - B.J["spine"][1] - .06) / .07) ** 2); return np.where(arm, off + (slvoff - off) * sst(.1, slv, t + np.maximum(u, 0)), body)
    c.push(O); c.smooth(4); q = relax(c.V, c.F, 60, .5, None); P = c.V; wb = sst(B.J["spine"][1] + .06, B.J["hips"][1] + .02, P[:, 1]) * (P[:, 2] < .0) * np.exp(-(P[:, 0] / .085) ** 2) * ~A(P); q[:, 2] = np.minimum(q[:, 2], P[:, 2]); zb = np.interp(P[:, 1], *back_line(P, A(P))); q[:, 2] = np.minimum(q[:, 2], zb + 2.2 * P[:, 0] ** 2); c.V = P + (q - P) * wb[:, None] * [0, 0, 1]; c.clear(.0045); c.cut(below(hc))
    if long:
        tail(B, c, hem, flare, legw); b_ = np.zeros(len(c.V), bool); [b_.__setitem__(l, True) for l in borders(c.F)]; q = relax(c.V, c.F, 14, .5, b_); wy = np.exp(-((c.V[:, 1] - hc) / .045) ** 2)[:, None] * ~is_arm(B)(c.V)[:, None]; c.V = c.V + (q - c.V) * wy; cz = np.array([0, 0, .02]); d = (c.V - cz) * [1, 0, 1]; c.V = c.V + nrm(d) * .0045 * wy
    def Fd(P):
        t, u = arm_t(B, P); arm = A(P) & (P[:, 1] > y0); th = np.arctan2(P[:, 0], P[:, 2]); k = sst(B.J["chest"][1] - .02, hem + .02, P[:, 1]); d = drape * k * (np.sin(th * 4 + ph[0] + P[:, 1] * 6) * .6 + np.sin(th * 7 + ph[1] - P[:, 1] * 9) * .4) + pleat * sst(y0 + .05, hem, P[:, 1]) * np.sin(th * 12); el = np.exp(-((t - 1.0) / .12) ** 2) * (slv > 1.05)
        return np.where(arm, armfold * drape * (.7 * np.sin(t * 26 + P[:, 2] * 40 + ph[2]) * el + .55 * np.sin(u * 30 + ph[3] + P[:, 2] * 25) * sst(.50, .95, u) * (slv > 1.5)), d)
    c.folds(Fd); c.cut(sleeve(B, slv)); c.cut(neckhole(B, neck, tilt, vee, vw, wide)); fit_neck(c, B, fit or getattr(B, "neckr", NECKR)); c.F0 = c.F.copy(); return c.rim() if rim else c
def back_line(P, arm):
    """how far the back reaches at every height"""
    ys = np.linspace(P[:, 1].min(), P[:, 1].max(), 24); m = ~arm & (np.abs(P[:, 0]) < .16); z = np.array([P[m & (np.abs(P[:, 1] - y) < .03), 2].min() if (m & (np.abs(P[:, 1] - y) < .03)).any() else 0. for y in ys]); return ys, z
def fit_neck(c, B, r=.066, reach=.032):
    """draw the neck opening in towards the neck"""
    from scipy.spatial import cKDTree
    n0 = B.J["neck"]; L = min((l for l in borders(c.F) if len(l) > 8), key=lambda l: np.linalg.norm(c.V[l] - n0, axis=1).min()); P = c.V[L]; ok = (P[:, 1] > n0[1] - .075) & (np.hypot(P[:, 0], P[:, 2] - n0[2]) < .135); P = P[ok]
    if len(P) < 12: return c
    d, _ = cKDTree(P).query(c.V); w = np.exp(-(d / reach) ** 2); q = c.V - n0 - [0, 0, -.006]; rr = np.hypot(q[:, 0], q[:, 2] * .92); fr = np.clip(-(q[:, 1] + .035) / .05, 0, 1); t = r + .035 * fr; k = np.where(rr > t, 1 - (1 - t / np.maximum(rr, 1e-6)) * w * .92, 1.); c.V = c.V.copy(); c.V[:, 0] *= k; c.V[:, 2] = n0[2] - .006 + q[:, 2] * k; c.V[:, 1] += .010 * w * (k < 1) * (1 - fr); return c
def outside(B, q, cen, gap):
    """keep hanging cloth clear of the hips and thighs"""
    out = q.copy()
    for i, v in enumerate(q):
        d = np.array([v[0] - cen[0], 0, v[2] - cen[2]]); r = np.linalg.norm(d); d /= r + 1e-9; o = np.array([cen[0], v[1], cen[2]]); h = B.TL.ray_cast(Vector(o + d * .6), Vector(-d))
        if h[0] is not None: rb = np.linalg.norm(np.array(h[0]) - o); out[i] = o + d * max(r, rb + gap)
    n = len(out); k = np.ones(5) / 5; return np.stack([np.convolve(np.concatenate([out[-2:, j], out[:, j], out[:2, j]]), k, "valid") for j in range(3)], 1) if n > 12 else out
def tail(B, c, hem, flare=.04, legw=.5, step=.034):
    """lengthen a garment downwards from its lower edge"""
    L = min(borders(c.F), key=lambda l: c.V[l][:, 1].mean()); L = np.array(L); P = c.V[L]; m = len(L); y0 = P[:, 1].mean(); n = max(1, int(round((y0 - hem) / step))); cen = np.array([0, 0, P[:, 2].mean()]); V, K, F = [c.V], [c.K], [tuple(f) for f in c.F]; b = len(c.V); prev = L; bi = {k: i for i, k in enumerate(c.bn)}
    c.V[L] = outside(B, P, cen, .016); P = c.V[L]
    for i in range(1, n + 1):
        u = i / n; q = P - cen; q = q * (1 + flare * u * (y0 - hem) / .15 + .02 * math.sin(min(1, u * (y0 - hem) / .10) * math.pi / 2)); q[:, 1] = P[:, 1] + (hem - P[:, 1]) * u; q = q + cen * [1, 0, 1]; q = outside(B, q, cen, .020 + .006 * u); w = c.K[L].copy(); k = legw * sst(0, .5, (y0 - q[:, 1])) * 1.; side = sst(-.10, .10, q[:, 0]); w *= (1 - k)[:, None]; w[:, bi["thighL"]] += k * side; w[:, bi["thighR"]] += k * (1 - side); V.append(q); K.append(w); cur = np.arange(b, b + m)
        F += tris([(int(prev[(j + 1) % m]), int(prev[j]), int(cur[j]), int(cur[(j + 1) % m])) for j in range(m)]).tolist()
        prev = cur; b += m
    c.V, c.K, c.F = np.concatenate(V), np.concatenate(K), np.array(F); return c
def trim(c, near, r=.004, col="#fff", slot="", kind="cloth", sq=.7, ink=.6, lift=.0, k=5):
    """a rib or piping along the open edge closest to a point"""
    L = min((l for l in borders(c.F0 if hasattr(c, "F0") else c.F) if len(l) > 8), key=lambda l: np.linalg.norm(c.V[l].mean(0) - near)); P = c.V[L]; m = len(L); n = vn(c.V, c.F)[L]; u = np.linspace(0, m, max(24, min(m, 64)), endpoint=False); g = lambda A: np.stack([np.interp(u, np.arange(m + 1), np.append(A[:, i], A[0, i])) for i in range(A.shape[1])], 1); Q, N, K = g(P), nrm(g(n)), g(c.K[L]); q = len(Q); T = nrm(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)); B_ = np.cross(T, N); V, F = [], []
    for i in range(q): V += [Q[i] + N[i] * lift + (B_[i] * math.cos(j / k * TAU) + N[i] * math.sin(j / k * TAU) * sq) * r for j in range(k)]
    for i in range(q): F += [(i * k + j, i * k + (j + 1) % k, (i + 1) % q * k + (j + 1) % k, (i + 1) % q * k + j) for j in range(k)]
    p = Part(np.array(V), F, col, slot, kind, None, None, ink); p.K = np.repeat(K, k, 0); p.bn = c.bn; return p
def pants(B, waist=None, cuff=.085, off=.007, knee=.012, hemoff=.020, stack=.004, seat=.004, smooth=16, seed=2, lv=1, rim=True):
    waist = waist or B.J["hips"][1] + .10; c = Cloth(B, TIGHT, lambda P, W: (P[:, 1] < waist + .06) & (W["armL"] + W["armR"] + W["foreL"] + W["foreR"] < .01) & (W["toeL"] + W["toeR"] < .3), lv); r = np.random.default_rng(seed); ph = r.uniform(0, TAU, 4); c.smooth(smooth); ky, ay = B.J["shinL"][1], B.J["footL"][1]
    c.push(lambda P: np.interp(P[:, 1], [ay, ay + .10, ky - .1, ky, ky + .12, waist], [hemoff, hemoff * .8, (knee + hemoff) / 2, knee, off, off]) + seat * (P[:, 2] < 0) * sst(waist, waist - .1, P[:, 1])); c.smooth(3)
    c.folds(lambda P: stack * (np.sin(P[:, 1] * 95 + P[:, 0] * 30 * np.sign(P[:, 0]) + ph[0]) * sst(ay + .20, ay + .05, P[:, 1]) + .7 * np.sin(P[:, 1] * 70 + P[:, 2] * 45 + ph[1]) * np.exp(-((P[:, 1] - ky) / .07) ** 2) + .5 * np.sin(np.abs(P[:, 0]) * 60 + P[:, 1] * 40 + ph[2]) * np.exp(-((P[:, 1] - B.J["thighL"][1] + .05) / .06) ** 2) * (P[:, 2] > 0)))
    c.clear(.0035); c.cut(above(waist)); c.cut(below(cuff)); return c.rim() if rim else c
def tree_of(*cs):
    V, F, b = [], [], 0
    for c in cs: V.append(c.V); F += [tuple(int(i) + b for i in f) for f in c.F]; b += len(c.V)
    return BVHTree.FromPolygons([tuple(v) for v in np.concatenate(V)], F)
def near_w(c, V):
    """skin weights copied from the closest garment points"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(c.V).query(V, k=3); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); return (c.K[i] * w[..., None]).sum(1)
def stitch(c, pts, r=.0016, col="#222", lift=.0008, k=4, sm=1, close=False, T=None, slot="", kind="flat", n=None):
    """a line drawn on a garment: each point is dropped onto the closest surface"""
    from scipy.interpolate import CubicSpline
    T = T or tree_of(c); P = np.asarray(pts, float); n = n or max(6, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / .012)); u = np.linspace(0, 1, len(P)); q = (CubicSpline(u, P) if sm and len(P) > 2 else lambda t: np.stack([np.interp(t, u, P[:, i]) for i in range(3)], 1))(np.linspace(0, 1, n)); S, N = [], []
    for p in q: h = T.find_nearest(Vector(p)); S.append(np.array(h[0]) + np.array(h[1]) * lift); N.append(np.array(h[1]))
    v, f = tube(np.array(S), r, k, sq=.8, up=np.array(N)); p = Part(v, f, col, slot, kind, None, None, 0.); p.K = near_w(c, v); p.bn = c.bn; return p
def decal(c, polys, col, at, size, T=None, lift=.0016, back=False, grid=.012, slot="", kind="flat"):
    """flat artwork printed on the front (or back) of a garment. polys: list of (outline, holes...) in units; at = centre (x, y)"""
    from mathutils.geometry import tessellate_polygon
    T = T or tree_of(c); V, F, b = [], [], 0; sg = -1 if back else 1
    for P in polys:
        rings = P if isinstance(P[0][0], (tuple, list, np.ndarray)) else [P]; pts = [q for r in rings for q in r]; tri = [list(t) for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings])]; q = np.array(pts, float) * size
        for _ in range(4):          # split long edges so the print bends with the cloth
            new, mid = [], {}; q = list(map(tuple, q))
            def m(a, b_):
                k = (min(a, b_), max(a, b_))
                if k not in mid: mid[k] = len(q); q.append(tuple((np.array(q[a]) + np.array(q[b_])) / 2))
                return mid[k]
            ln = lambda a, b_: np.linalg.norm(np.array(q[a]) - np.array(q[b_]))
            for t in tri:
                L = [ln(t[i], t[(i + 1) % 3]) > grid for i in range(3)]
                if not any(L): new.append(t); continue
                a, b_, d = t; ab, bc, ca = [m(t[i], t[(i + 1) % 3]) if L[i] else None for i in range(3)]; s = sum(L)
                if s == 3: new += [[a, ab, ca], [ab, b_, bc], [ca, bc, d], [ab, bc, ca]]
                elif s == 1: k = L.index(True); x, y, z = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; w = [ab, bc, ca][k]; new += [[x, w, z], [w, y, z]]
                else: k = L.index(False); x, y, z = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; w1, w2 = [ab, bc, ca][(k + 1) % 3], [ab, bc, ca][(k + 2) % 3]; new += [[x, y, w1], [x, w1, w2], [w2, w1, z]]
            tri = new; q = np.array(q)
        W, ok = [], []
        for x, y in q: h = T.ray_cast(Vector((at[0] + x * sg, at[1] + y, sg * 1.)), Vector((0, 0, -sg))); W.append(np.array(h[0]) + np.array(h[1]) * lift if h[0] is not None else np.array([at[0] + x * sg, at[1] + y, 0])); ok.append(h[0] is not None)
        for t in tri:
            if all(ok[i] for i in t):
                a, b_, d = (W[i] for i in t); nz = np.cross(b_ - a, d - a)[2] * sg; F.append(tuple(i + b for i in (t if nz > 0 else t[::-1])))
        V += W; b += len(W)
    p = Part(np.array(V), F, col, slot, kind, None, None, 0.); p.K = near_w(c, p.V); p.bn = c.bn; return p
def foot_frame(B): a, t = B.J["footL"], B.J["toeL"]; f = nrm((t - a) * [1, 0, 1]); return np.array([a[0], 0, a[2]]), np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1), np.linalg.norm((t - a) * [1, 0, 1])
def shoe(B, fn, lo, hi, col, h=.0035, tris=900, kind="gloss", slot="shoe", ink=1.):
    """sculpt one shoe in its own space (x out, y up, z to the toes, metres) and put one on each foot"""
    o, R, L = foot_frame(B); V, F, N = polygonise(fn, lo, hi, h); C = np.array([hexc(col)] * len(V)) if isinstance(col, str) else col(V); V, F, C = decimate(V, F, C, tris); n, _ = grad(fn, V); out = []
    for s in (1, -1):
        W = (V @ R.T + o) * [s, 1, 1]; f = [q if s > 0 else q[::-1] for q in F]; p = Part(W, f, C, slot, kind, (n @ R.T) * [s, 1, 1], None, ink); p.bn = ["foot" + "LR"[s < 0], "toe" + "LR"[s < 0], "shin" + "LR"[s < 0]]; t = sst(L - .035, L + .035, V[:, 2]); u = sst(.10, .16, V[:, 1]); p.K = np.stack([(1 - t) * (1 - u), t * (1 - u), u], 1); out.append(p)
    return out
def foot_core(p, L, w=.050, toe=.052, len_=.0):
    """the shape of a foot inside a shoe"""
    d = cone(p, (0, .050, -.040), (.004, .040, L * .55), .046, .044); return U(d, ell(p, (.006, .036, L + .02 + len_), (toe, .034, .072)), .04)
def crocs(B):
    _, _, L = foot_frame(B)
    def shell(q, g=0.): d = ell(q, (.004, .034, L * .50), (.057 + g, .058 + g, L * .50 + .098 + g)); d = U(d, ell(q, (.008, .040, L + .004), (.064 + g, .054 + g, .080 + g)), .03); return d
    def fn(q):
        d = shell(q); d = np.maximum(d, -q[..., 1]); d = sub(d, ell(q, (.0, .110, -.050), (.043, .074, .092)), .010); s = np.maximum(shell(q * np.array([1, .2, 1], f4), .006), np.abs(q[..., 1] - .015) - .013); d = U(d, s, .004)
        for x, z in ((-.022, L + .016), (.006, L + .032), (.034, L + .014), (-.008, L - .002), (.022, L - .006), (-.030, L - .020), (.044, L - .016), (.007, L - .026)): d = sub(d, cone(q, (x, .05, z), (x * 1.1, .14, z + .02), .0062, .0062), .002)
        return d
    def strap(p): r = np.sqrt((p[..., 0] / .056) ** 2 + ((p[..., 2] - .012) / .098) ** 2); a = np.abs(r - 1) * .06 - .0042; a = np.maximum(a, p[..., 2] - .006); return np.maximum(a, np.abs(p[..., 1] - .058 - p[..., 2] * .10) - .0085)
    return shoe(B, fn, (-.085, -.005, -.13), (.095, .12, L + .11), "#ffffff", .0032, 1500, "cloth") + shoe(B, lambda p: strap(p) - .001, (-.08, .02, -.12), (.085, .1, .03), "#d6d6d6", .0030, 260, "cloth")
def wrist(B, side=1, t=.86):
    """frame around the forearm: centre, axes (across, along, up) and the radius of the arm there"""
    a, b = B.J["foreL"], B.J["handL"]; d = nrm(b - a); c = a + (b - a) * t; P = B.V[:NB]; q = P - c; h = q @ d; near = (np.abs(h) < .012) & (np.linalg.norm(q, axis=1) < .07); c = c + (q[near] - np.outer(h[near], d)).mean(0); q = P[near] - c; q -= np.outer(q @ d, d); r = np.linalg.norm(q, axis=1).mean(); k = nrm(B.J["fingL"] - B.J["thumbL"]); up = nrm(np.cross(d, k)); up = up if up[1] > 0 else -up; ac = np.cross(up, d); return c, np.stack([ac, up, d], 1), r
def on_wrist(B, V, F, col, side, t=.86, kind="metal", ink=.6, slot=""):
    c, R, r = wrist(B, side, t); W = V @ R.T + c; W = W * [side, 1, 1]; p = Part(W, [f if side > 0 else f[::-1] for f in F], col, slot, kind, None, None, ink); p.bn = ["fore" + "LR"[side < 0], "hand" + "LR"[side < 0]]; k = sst(.80, 1., np.full(len(V), t)) * .6; p.K = np.stack([1 - k, k], 1); return p
def band(r, w, th, n=26, sq=1., k=4):
    """a flat ring in the across/up plane"""
    a = np.arange(n) / n * TAU; V, F = [], []
    for i in range(n):
        for q, e in ((r, -w), (r + th, -w * .9), (r + th, w * .9), (r, w)): V.append((math.cos(a[i]) * q, math.sin(a[i]) * q * sq, e))
    for i in range(n):
        for j in range(4): F.append((i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) % n * 4 + (j + 1) % 4, (i + 1) % n * 4 + j))
    return np.array(V), F
def puck(r, h, y, n=22, bevel=.0012):
    V, F = [], []; rings = [(r * .98, 0), (r, h * .3), (r, h - bevel), (r - bevel, h), (r * .80, h * .96)]
    for q, e in rings: V += [(math.cos(i / n * TAU) * q, y + e, math.sin(i / n * TAU) * q) for i in range(n)]
    for j in range(4): F += [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for i in range(n)]
    V.append((0, y + h * .96, 0)); F += [(4 * n + i, len(V) - 1, 4 * n + (i + 1) % n) for i in range(n)]; return np.array(V), F
def watch(B, strap="#eceae6", case="#c9ccd2", dial="#23242e", side=1):
    _, _, r = wrist(B, side, .86); P = [on_wrist(B, *band(r + .0006, .0105, .0036), strap, side, .86, "cloth", .8), on_wrist(B, *puck(.0215, .0085, r - .001), case, side, .86, "metal", .9), on_wrist(B, *puck(.0172, .0022, r + .0068, bevel=.0004), dial, side, .86, "gloss", 0.)]
    for a, ln in ((.5, .0125), (2.2, .0085)): V, F = tube([(0, r + .0096, 0), (math.cos(a) * ln, r + .0096, math.sin(a) * ln)], .0011, 4, up=(0, 1, 0)); P.append(on_wrist(B, V, F, "#ffffff", side, .86, "glow", 0.))
    return P
def bracelet(B, col="#d9dde2", side=-1, links=18):
    _, _, r = wrist(B, side, .90); L = []
    for i in range(links): a = i / links * TAU; c = np.array([math.cos(a), math.sin(a), 0]) * (r + .0035); tdir = np.array([-math.sin(a), math.cos(a), 0]); L.append(tube([c - tdir * .0065 + [0, 0, .0035 * (-1) ** i], c + tdir * .0065 - [0, 0, .0035 * (-1) ** i]], .0036, 5, up=c))
    return [on_wrist(B, *merge(L), col, side, .90, "metal", .5)]
def sneakers(B, sole="#ffffff", trim="#d8d4cc"):
    _, _, L = foot_frame(B)
    def up(p): d = foot_core(p, L); d = U(d, cone(p, (0, .06, -.022), (0, .118, -.026), .050, .047), .02); d = I(d, .020 - p[..., 1], .004); return sub(d, cone(p, (0, .100, -.026), (0, .17, -.030), .037, .041), .004)
    def so(p): s = ell(p, (.004, .022, L * .52), (.060, .3, L * .52 + .100)); s = U(s, ell(p, (.007, .02, L + .015), (.064, .3, .078)), .02); return I(s, np.abs(p[..., 1] - .016 - .012 * sst(L, L + .10, p[..., 2])) - .0155, .006)
    P = shoe(B, up, (-.08, .0, -.11), (.09, .14, L + .11), "#ffffff", .0032, 1000, "cloth") + shoe(B, so, (-.085, -.005, -.12), (.095, .05, L + .12), sole, .0032, 500, "cloth", "sole"); o, R, _ = foot_frame(B)
    for s in (1, -1):
        for i in range(4):
            z = L * .30 + i * .020; y = .098 - i * .0095; g = tube([(-.026, y - .010, z), (-.012, y, z + .004), (.012, y, z + .004), (.028, y - .010, z)], .0042, 5, sq=.7, up=(0, 1, 0)); v = (g[0] @ R.T + o) * [s, 1, 1]; p = Part(v, [f if s > 0 else f[::-1] for f in g[1]], trim, "", "cloth", None, None, .6); p.bn = ["foot" + "LR"[s < 0]]; p.K = np.ones((len(v), 1)); P.append(p)
        g = tube([(-.024, .124, -.004), (0, .131, .006), (.024, .124, -.004)], .009, 6, sq=.5, up=(0, .5, 1)); v = (g[0] @ R.T + o) * [s, 1, 1]; p = Part(v, [f if s > 0 else f[::-1] for f in g[1]], trim, "", "cloth", None, None, .8); p.bn = ["foot" + "LR"[s < 0]]; p.K = np.ones((len(v), 1)); P.append(p)
    return P

# ---------- tailoring ----------
def arms(B, t0, col):
    """the bare part of the arms: t0 < 1 from the upper arm, 1..2 from the forearm"""
    def pick(P, W): t, u = arm_t(B, P); a = sum(W[b + S] for b in ("arm", "fore", "hand", "thumb", "thumb2", "fing", "fing2") for S in "LR") > .5; return a & ((t > t0) if t0 < 1 else (u > t0 - 1))
    return skin(B, pick, col).part("#ffffff", "skin", "skin")
def shins(B, y0, y1, zmax=9., col=None): return skin(B, lambda P, W: (P[:, 1] < y1) & (P[:, 1] > y0) & (P[:, 2] < zmax) & (W["shinL"] + W["shinR"] + W["footL"] + W["footR"] + W["thighL"] + W["thighR"] + W["toeL"] + W["toeR"] > .5), col).part("#ffffff", "skin", "skin")
def split(c, w0, w1, y0, y1, side=0.):
    """open a jacket at the front: half width w0 at height y0 up to w1 at y1"""
    return c.cut(lambda P: np.where(P[:, 2] > .0, np.interp(P[:, 1], [y0, (y0 + y1) / 2, y1], [w0, (w0 + w1) / 2 * .9, w1]) - np.abs(P[:, 0] - side), -1.))
def window(c, w0, w1, y0, y1, m=.03): return c.cut(lambda P: np.maximum(np.where(P[:, 2] > .0, np.abs(P[:, 0]) - np.interp(P[:, 1], [y0, y1], [w0, w1]) - m, 1.), y0 - m - P[:, 1]) * np.where(P[:, 1] > y1 + .015, 0, 1) - 1e-5)
def quad_strip(rows, closed=False, flip=False):
    n = len(rows[0]); V = np.concatenate(rows); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n if closed else n - 1)]; return V, [f[::-1] for f in F] if flip else F
def neck_ring(c, B, gap=0., n=36):
    """points along the neck opening from the front left round the back to the front right, with outward directions"""
    L = min((l for l in borders(c.F0) if len(l) > 8), key=lambda l: np.linalg.norm(c.V[l] - B.J["neck"], axis=1).min()); P = c.V[L]; n0 = B.J["neck"]; ok = (P[:, 1] > n0[1] - .075) & (np.hypot(P[:, 0], P[:, 2] - n0[2]) < .135); P = P[ok] if ok.sum() > 12 else P; cen = np.array([0, P[:, 1].mean(), n0[2] - .004]); a = np.arctan2(P[:, 0] - cen[0], P[:, 2] - cen[2]); o = np.argsort(a); a, P = a[o], P[o]; t = np.linspace(gap, TAU - gap, n); t2 = (t + math.pi) % TAU - math.pi; Q = np.stack([np.interp(t2, a, P[:, i], period=TAU) for i in range(3)], 1); D = nrm((Q - cen) * [1, 0, 1]); return Q, D, t
def give(c, V, F, col, slot, kind="cloth", ink=.7, n=None): p = Part(V, F, col, slot, kind, n, None, ink); p.K = near_w(c, p.V); p.bn = c.bn; return p
def both(V, F): return np.concatenate([V, V]), list(F) + [tuple(i + len(V) for i in f[::-1]) for f in F]
def stand_collar(c, B, h=.032, gap=.10, col="#ffffff", slot="top", lean=-.10, th=.005, kind="cloth"):
    Q, D, t = neck_ring(c, B, gap); up = np.array([0, 1., 0]); r = [Q + D * .003 - up * .006, Q + D * (th + lean * h * .5) + up * h * .5, Q + D * (th + lean * h) + up * h, Q + D * (lean * h) + up * (h + .002), Q + D * (-.002 + lean * h * .5) + up * h * .4]; V, F = quad_strip(r, flip=True); return give(c, V, F, col, slot, kind)
def flap_collar(c, B, h=.022, w=.036, point=.030, gap=.10, col="#ffffff", slot="top", kind="cloth", drop=.0, out=.35):
    """a folded shirt collar with points at the front"""
    Q, D, t = neck_ring(c, B, gap, 40); up = np.array([0, 1., 0]); f = np.exp(-((np.minimum(t, TAU - t) - gap) / .32) ** 2)[:, None]; T = np.gradient(Q, axis=0); T = nrm(T); side = np.where(t < math.pi, -1., 1.)[:, None]; tip = f * point; O = Q + D * (w * (1 - .15 * f)) - up * (w * out + tip * 1.0 + drop) + T * side * tip * -.10
    r = [Q - D * .002 - up * .004, Q + up * h * .8 - D * .002, Q + up * h + D * .004, Q + D * .013 + up * (h * .55), O]; V, F = quad_strip(r, flip=True); V, F = both(V, F); V[len(V) // 2:] += -.0012 * np.concatenate([np.repeat(D, 1, 0)] * 5); return give(c, V, F, col, slot, kind)
def drop_on(T, x, y, back=False):
    s = -1 if back else 1; h = T.ray_cast(Vector((x, y, s * 1.)), Vector((0, 0, -s))); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (np.array([x, y, 0.]), np.array([0, 0, s]))
def button(c, T, x, y, r=.006, col="#e2b04a", kind="metal", back=False, th=.0035, slot=""):
    p, n = drop_on(T, x, y, back); n = n if n[2] * (-1 if back else 1) > 0 else -n; V, F = puck(r, th, -.0005, 12, .0008); a = nrm(np.cross([0, 1, 0], n)); R = np.stack([a, n, np.cross(a, n)], 1); return give(c, V @ R.T + p, F, col, slot, kind, .5)
def panel(c, poly, col, slot, T=None, lift=.0035, ink=.7, kind="cloth", back=False, grid=.02): p = decal(c, [poly], col, (0, 0), 1., T, lift, back, grid, slot, kind); p.ink = ink; return p
def line(c, pts, T, r=.0013, col="#222222", slot="", back=False, kind="flat", lift=.0006, sm=0): P = [drop_on(T, x, y, back)[0] for x, y in dense(pts)]; return stitch(c, P, r, col, lift, 4, sm, T=T, slot=slot, kind=kind, n=len(P))
def dense(pts, step=.016):
    out = []
    for a, b in zip(pts[:-1], pts[1:]): n = max(1, int(np.linalg.norm(np.subtract(b, a)) / step)); out += [tuple(np.add(a, np.multiply(np.subtract(b, a), i / n))) for i in range(n)]
    return out + [tuple(pts[-1])]
def hood(c, B, col="#ffffff", slot="top"):
    Q, D, t = neck_ring(c, B, .16, 30); b = np.exp(-((t - math.pi) / 1.15) ** 2); V, F = tube(Q + D * (.008 + .030 * b)[:, None] + np.array([0, 1, 0]) * (.010 + .006 * b)[:, None] - np.array([0, 1, 0]) * (.020 * b)[:, None], .017 + .026 * b, 9, sq=.9, up=(0, 1, 0)); p = give(c, V, F, col, slot); q = Q + D * .004 + [0, .012, 0]; return [p]
def text_polys(s, size=1., font=None):
    """letters as polygons (outline + holes), from Blender's own font"""
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = 3; o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); V = np.array([v.co[:2] for v in m.vertices]); F = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu); L = [V[l] for l in borders(F)]; ar = lambda q: .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); A = [q for q in L if ar(q) > 0]; H = [q for q in L if ar(q) < 0]; out = []
    for a in A: inside = lambda q: (a[:, 0].min() < q[:, 0].mean() < a[:, 0].max()) and (a[:, 1].min() < q[:, 1].mean() < a[:, 1].max()); out.append([[tuple(p) for p in a * size]] + [[tuple(p) for p in h * size] for h in H if inside(h)])
    return out
circ = lambda cx, cy, r, n=20, sx=1.: [(cx + math.cos(i / n * TAU) * r * sx, cy + math.sin(i / n * TAU) * r) for i in range(n)]
def ngon(cx, cy, r, q, n=5, a0=math.pi / 2): return [(cx + math.cos(a0 + i * math.pi / n) * (r if i % 2 == 0 else q), cy + math.sin(a0 + i * math.pi / n) * (r if i % 2 == 0 else q)) for i in range(2 * n)]
