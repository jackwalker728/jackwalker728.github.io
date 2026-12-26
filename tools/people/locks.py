"""Hair made of locks: every lock is a tapered band of strands that flows over the hair volume and ends in a curl"""
from clay import *
class Hull:
    """the hair volume: how far the hair stands off the skull in every direction. It thins out towards the hair line, so the edge rolls in to the face"""
    def __init__(s, P={}, th=None, c=(0, .044, -.014), line=None, roll=.070, edge=.15):
        P = {**SH, **P}; s.c = np.array(c); s.r = np.array([P["w"], P["h"], P["d"]]); s.t0 = th or (lambda d: np.full(len(d), .07)); s.line = line; s.roll, s.edge = roll, edge
        if line is not None:
            from scipy.spatial import cKDTree
            a = np.linspace(-180, 180, 721); y = line(np.abs(a)); ys = np.concatenate([np.linspace(y[i], y[i + 1], 6)[:-1] for i in range(720)]); aa = np.concatenate([np.linspace(a[i], a[i + 1], 6)[:-1] for i in range(720)]) * math.pi / 180; e = (ys - s.c[1]) / s.r[1]; e = np.clip(e, -.98, .98); D = np.stack([np.sin(aa), 0 * aa, np.cos(aa)], 1); rr = 1 / np.sqrt((D[:, 0] / s.r[0]) ** 2 + (D[:, 2] / s.r[2]) ** 2) * np.sqrt(1 - e ** 2); s.tree = cKDTree(np.stack([D[:, 0] * rr, ys, D[:, 2] * rr + s.c[2]], 1))
    def skull(s, d): return 1 / np.sqrt(((d / s.r) ** 2).sum(-1))
    def dist(s, d):
        """metres behind the hair line (negative on the face)"""
        p = s.c + d * s.skull(d)[:, None]; g, _ = s.tree.query(p); deg = np.abs(np.arctan2(p[:, 0], p[:, 2])) * 180 / math.pi; return np.where(p[:, 1] > s.line(deg), g, -g)
    def th(s, d): t = s.t0(d); return t if s.line is None else t * (s.edge + (1 - s.edge) * np.sin(np.clip(s.dist(d) / s.roll, 0, 1) * math.pi / 2) ** .8)
    def at(s, d, h=0.): d = nrm(d); return s.c + d * (s.skull(d) + s.th(d) + h)[:, None]
LODN, LODK, LODD = 1., 0, 1.      # fewer steps, sides and locks for the lighter versions
def curve2(L, wave, turns, n, s0=.0, k0=0., ph=0., tight=1.35):
    """a flat curve: a gentle S that winds up into a curl. returns along, across, and the outward side of the bend"""
    u = np.linspace(0, 1, 120); e = np.clip((u - s0) / (1 - s0), 0, 1); a = k0 + wave * (np.sin(u * TAU * .75 + ph) - math.sin(ph)) + turns * TAU * e ** tight; ds = L / 119; x = np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * ds)]); y = np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * ds)]); t = np.linspace(0, 1, n); return np.interp(t, u, x), np.interp(t, u, y)
def lock3(H, d0, flow, L, w, wave=.5, turns=.8, plane=0., hand=1, h0=0., h1=0., n=16, k=7, sq=.62, s0=.0, k0=0., ph=0., prof=(.42, .90, 1., .80, .42, .03), dip=.0, tight=1.35):
    """one lock: d0 = direction of its start, flow = way it runs, plane = 0 lies flat on the hair, 1 stands up from it"""
    n, k = max(4, int(round(n * LODN))), max(3, k - LODK); d0 = nrm(d0); p0 = H.at(d0[None])[0]; e = 1e-3; n0 = d0; f = np.asarray(flow, float); f = nrm(f - n0 * (f @ n0)); b = np.cross(n0, f) * hand; a, c = curve2(L, wave, turns, n, s0, k0, ph, tight); lat, up = c * math.cos(plane * math.pi / 2), c * math.sin(plane * math.pi / 2); up = np.where(up > 0, .030 * np.tanh(up / .030), .012 * np.tanh(up / .012)); q = p0 + np.outer(a, f) + np.outer(lat, b); d = nrm(q - H.c); t = np.linspace(0, 1, n); hh = h0 + (h1 - h0) * t + up - dip * (1 - t) ** 2 * 1.; P = H.at(d, hh); W = w * np.interp(t, [0, .16, .42, .68, .88, 1], prof); v, F = tube(P, W, k, sq=sq, up=d); T = nrm(np.gradient(P, axis=0)); return v, F, T, t
class Locks:
    def __init__(s): s.V, s.F, s.U, s.A, s.T, s.S, s.b, s.i, s.q = [], [], [], [], [], [], 0, 0, 0.
    def add(s, L, k=6, shade=1.):
        s.q += LODD
        if s.q < .999: s.i += 1; return
        s.q -= 1.
        v, F, T, t = L; n = len(t); m = len(v); k = max(3, k - LODK); r = np.minimum(np.arange(m) // k, n - 1); s.V.append(v); s.F += [tuple(i + s.b for i in f) for f in F]; s.b += m; s.T.append(T[r]); s.A.append(t[r]); s.U.append(np.stack([1 - np.abs(1 - 2 * (np.arange(m) % k) / k), np.full(m, (s.i * .61803) % 1)], 1)); s.S.append(np.full(m, shade)); s.i += 1
    def part(s, col, tip=None, H=None, ink=0., root=.42):
        V = np.concatenate(s.V); A = np.concatenate(s.A); S = np.concatenate(s.S); c = hexc(col); tp = np.clip(c * 1.30 + .02, 0, 1) if tip is None else hexc(tip); C = (c + (tp - c) * np.clip(A * 1.1 - .15, 0, 1)[:, None]) * S[:, None]; p = Part(V, s.F, np.clip(C, 0, 1), "", "hair", None, "head", ink); p.uv = np.concatenate(s.U); p.along = A; p.T = np.concatenate(s.T)
        if H is not None: d = V - H.c; r = np.linalg.norm(d, axis=1); d = d / r[:, None]; e = r - (H.skull(d) + H.th(d)); out = (p.N * d).sum(1); p.N = nrm(p.N * .62 + d * .38 * (out > -.3)[:, None]); p.AO = np.clip(root + (1 - root) * sst(-.034, .010, e), 0, 1) * np.clip(.52 + .52 * out, .22, 1)
        return p
def fib(n, seed=0): i = np.arange(n) + .5; z = 1 - 2 * i / n; a = i * 2.399963 + seed; r = np.sqrt(1 - z * z); return np.stack([r * np.sin(a), z, r * np.cos(a)], 1)
def core(H, fn, line, col, th=.70, h=.0062, tris=1500, lo=(-.24, -.16, -.26), hi=(.24, .30, .20)):
    """the dark inside of the hair, so nothing shows through"""
    def f(p): d = p - H.c.astype(f4); r = np.sqrt((d ** 2).sum(-1)) + 1e-6; dd = d / r[..., None]; s = p.shape[:-1]; D = dd.reshape(-1, 3); q = (r.ravel() - H.skull(D) - H.th(D) * th).reshape(s); deg = np.abs(np.arctan2(p[..., 0], p[..., 2])) * 180 / math.pi; return I(q.astype(f4), (line(deg) - p[..., 1]).astype(f4), .02)
    V, F, N, _ = fast_poly(f, lo, hi, h); V, F, _ = decimate(V, F, np.zeros((len(V), 3)), tris); n, _ = grad(f, V.astype(f4), 2e-3); p = Part(V, F, np.clip(hexc(col) * .70, 0, 1), "", "hair", n, "head", 0.); p.uv = np.stack([np.arctan2(V[:, 0], V[:, 2]) * 2, 0 * V[:, 0]], 1); p.along = V[:, 1] * 6; p.T = nrm(np.cross(np.cross(n, [0, 1., 0]), n) + 1e-6); p.AO = np.full(len(V), .50); return p
# ---------------------------------------------------------------- styles
def big_curls(C, G, S, dens=1., seed=3):
    """a big soft cloud of curls, parted near the middle, with a fringe of hooks"""
    r = random.Random(seed); K = C.P; Q = {**dict(side=.090, top=.090, front=.022, small=.38, w=1., l=1., low=-.016, loose=1.), **S.get("curl", {})}; WS, LS = Q["w"], Q["l"]; lk = lambda H, d, f, ln, w, *a, **kw: lock3(H, d, f, ln * LS, w * WS, *a, **kw)
    def th(d): y, z, x = d[:, 1], d[:, 2], np.abs(d[:, 0]); front = sst(.35, .95, z) * sst(-.2, .5, y); t = Q["side"] + (Q["top"] - Q["side"]) * sst(.2, .9, y); return t - Q["front"] * front + Q["low"] * sst(-.30, -.85, y)
    line = lambda deg: np.interp(deg, [0, 38, 58, 72, 82, 92, 104, 114, 180], [.096, .097, .082, .052, .020, .004, .004, -.050, -.070]); H = Hull(K, th, line=line); col = S["hairc"]; out = [core(H, G, line, col)]; L = Locks(); crown = nrm([-.14, .93, .22])
    def okay(d, m=0.): return H.dist(d[None])[0] > m
    def flow(d, j=0.): f = d - crown * (d @ crown); f = f / (np.linalg.norm(f) + 1e-6) if np.linalg.norm(f) > .05 else np.array([1., 0, 0]); f = f + np.array([0, -.35, 0]); a = r.gauss(0, 1) * j; b = np.cross(d, f); return f * math.cos(a) + b * math.sin(a)
    # an inner layer of big waves, then round curls all over: big ones on top, smaller ones at the sides
    for i, d in enumerate(fib(int(130 * dens), .4)):
        if not okay(d, .012): continue
        L.add(lk(H, d, flow(d, .6), r.uniform(.14, .18), r.uniform(.0190, .0235), r.uniform(.3, .7), r.uniform(.5, .8), r.uniform(.3, .8), r.choice((1, -1)), -.020, r.uniform(-.016, -.008), 11, 6, .60, ph=r.uniform(0, 6), s0=.1), 6, r.uniform(.70, .90))
    for i, d in enumerate(fib(int(165 * dens), 1.7)):
        if not okay(d, .010): continue
        top = d[1] > .40; big = r.random() < (1.18 if top else .68) - Q["small"]; L.add(lk(H, d, flow(d, .55 if big else .9), r.uniform(.200, .255) if big else r.uniform(.130, .170), r.uniform(.0195, .0250) if big else r.uniform(.0115, .0155), r.uniform(.35, .8) if big else r.uniform(.1, .5), r.uniform(.55, .85) if big else r.uniform(.85, 1.25), r.uniform(.50, .95) if big else r.uniform(.15, .70), r.choice((1, -1)), -.012, r.uniform(.002, .012), 18, 7, .70, ph=r.uniform(0, 6), k0=r.uniform(-.7, -.1), s0=r.uniform(.25, .4) if big else .1, tight=1.5), 7, r.uniform(.92, 1.12))
    for i in range(9): a = i / 9 * TAU + .3; e1 = nrm(np.cross(crown, [0, 0, 1])); e2 = np.cross(crown, e1); rd = e1 * math.cos(a) + e2 * math.sin(a); d = nrm(crown + rd * r.uniform(.05, .30)); L.add(lk(H, d, rd * .7 + (e2 * math.cos(a) - e1 * math.sin(a)) * r.choice((1, -1)), r.uniform(.19, .23), r.uniform(.0190, .0235), .3, r.uniform(.95, 1.2), r.uniform(.10, .40), r.choice((1, -1)), .0, r.uniform(.006, .014), 18, 7, .66, ph=r.uniform(0, 6), k0=-.5), 7, r.uniform(1., 1.12))
    # the edge towards the face: hooks that hang over the forehead and roll in at the temples
    for deg, up_, ln, w, tn, hd, a in ((0, .020, .120, .0165, 1.10, 1, -.10), (-13, .018, .112, .0150, 1.15, -1, -.35), (12, .020, .116, .0155, 1.15, -1, .35), (-27, .018, .108, .0150, 1.15, 1, -.10), (26, .018, .110, .0150, 1.10, 1, .30), (-41, .016, .104, .0140, 1.2, -1, -.35), (40, .016, .106, .0140, 1.2, -1, .15), (-54, .016, .100, .0130, 1.2, 1, -.1), (53, .016, .100, .0130, 1.2, 1, .30), (-7, .010, .078, .0080, 1.4, 1, .3), (19, .010, .080, .0085, 1.35, 1, -.2), (-34, .010, .076, .0080, 1.4, 1, .2), (34, .010, .078, .0080, 1.4, -1, -.1), (-48, .010, .074, .0080, 1.4, -1, .1), (47, .010, .074, .0080, 1.35, 1, -.1)):
        t = deg * math.pi / 180; y = line(abs(deg)) + up_; e = (y - H.c[1]) / H.r[1]; d = nrm(np.array([math.sin(t) * math.sqrt(1 - e * e) * H.r[0] * 1., y - H.c[1], math.cos(t) * math.sqrt(1 - e * e) * H.r[2]])); L.add(lk(H, d, np.array([a, -1., .10]), ln, w, .2, tn, .22, hd, -.004, .006, 17, 7, .66, ph=1., k0=-.45, s0=.12), 7, r.uniform(1., 1.12))
    for s in (1, -1):
        for deg, up_, ln, w, tn in ((62, .012, .098, .0125, 1.2), (70, .016, .100, .0125, 1.25), (76, .012, .092, .0115, 1.3), (83, .016, .096, .0120, 1.25), (90, .022, .100, .0125, 1.2), (66, .030, .105, .0135, 1.2), (80, .036, .108, .0135, 1.2), (100, .024, .110, .0125, 1.2), (112, -.004, .115, .0125, 1.2), (122, -.012, .115, .0125, 1.25), (134, .0, .115, .0130, 1.2), (150, .0, .112, .0130, 1.2), (168, .0, .112, .0130, 1.2)):
            t = s * deg * math.pi / 180; y = line(deg) + up_; e = np.clip((y - H.c[1]) / H.r[1], -.97, .97); d = nrm(np.array([math.sin(t) * math.sqrt(1 - e * e) * H.r[0], y - H.c[1], math.cos(t) * math.sqrt(1 - e * e) * H.r[2]])); L.add(lk(H, d, np.array([s * .2, -1, .1 if deg < 90 else -.3]), ln, w, .3, tn, .35, s * r.choice((1, -1)), -.006, .010, 17, 7, .66, ph=r.uniform(0, 6), k0=-.45, s0=.08), 7, r.uniform(.94, 1.1))
    out.append(L.part(col, S.get("hairt"), H)); L = Locks()
    # thin loose ends around the outline
    for i, d in enumerate(fib(int(150 * dens * Q["loose"]), 2.9)):
        if not okay(d, .035) or (d[1] < -.45): continue
        L.add(lk(H, d, flow(d, 1.3), r.uniform(.10, .15), r.uniform(.0050, .0088), r.uniform(.2, .6), r.uniform(.70, 1.05), r.uniform(.6, 1.), r.choice((1, -1)), -.004, r.uniform(.014, .030), 14, 5, .7, ph=r.uniform(0, 6), k0=-.4), 5, r.uniform(1., 1.2))
    out.append(L.part(col, S.get("hairt"), H, root=.72)); return out
def hat_hair(C, G, S, y=.062, tilt=-.12):
    """what is left of the curls under a hat"""
    r = random.Random(8); K = C.P; col = S["hairc"]; line = lambda deg: np.interp(deg, [0, 38, 58, 72, 82, 92, 104, 114, 180], [.096, .097, .082, .052, .020, .004, .004, -.050, -.070]); H = Hull(K, lambda d: np.full(len(d), .030), line=line, roll=.05, edge=.3); L = Locks()
    def f(p): deg = np.abs(np.arctan2(p[..., 0], p[..., 2])) * 180 / math.pi; return I(ell(p, (0, .044, -.014), (K["w"] + .009, K["h"] + .008, K["d"] + .009)), np.maximum(line(deg) - p[..., 1], p[..., 1] - y - .03 - tilt * p[..., 2]).astype(f4), .008)
    V, F, n, _ = fast_poly(f, (-.16, -.10, -.16), (.16, .20, .14), .005); V, F, _ = decimate(V, F, np.zeros((len(V), 3)), 500); n, _ = grad(f, V.astype(f4), 2e-3); p = Part(V, F, np.clip(hexc(col) * .8, 0, 1), "", "hair", n, "head", 0.); p.uv = np.stack([np.arctan2(V[:, 0], V[:, 2]) * 2, 0 * V[:, 0]], 1); p.along = V[:, 1] * 6; p.T = nrm(np.cross(np.cross(n, [0, 1., 0]), n) + 1e-6); p.AO = np.full(len(V), .6); W = Q = {**dict(w=1., l=1.), **S.get("curl", {})}
    for s in (1, -1):
        for deg, up_, ln, w, tn in ((14, -.030, .075, .0125, 1.2), (30, -.028, .078, .0130, 1.2), (46, -.022, .078, .0125, 1.25), (62, -.006, .080, .0125, 1.2), (74, .012, .085, .0125, 1.2), (86, .026, .085, .0120, 1.2), (102, .024, .095, .0130, 1.2), (114, .020, .100, .0130, 1.15), (126, .024, .100, .0130, 1.2), (140, .020, .100, .0130, 1.2), (156, .024, .100, .0130, 1.2), (172, .020, .100, .0130, 1.2), (120, .055, .095, .0130, 1.2), (148, .058, .095, .0130, 1.2)):
            t = s * (deg + r.uniform(-4, 4)) * math.pi / 180; yy = min(line(deg) + up_ + (.036 if deg < 60 else 0), y + .015); e = np.clip((yy - H.c[1]) / H.r[1], -.97, .97); d = nrm(np.array([math.sin(t) * math.sqrt(1 - e * e) * H.r[0], yy - H.c[1], math.cos(t) * math.sqrt(1 - e * e) * H.r[2]])); L.add(lock3(H, d, np.array([s * .15, -1, .1 if deg < 90 else -.2]), ln * Q["l"], w * Q["w"], .3, tn, .35, s * r.choice((1, -1)), -.010, .004, 15, 6, .66, ph=r.uniform(0, 6), k0=-.45, s0=.08), 6, r.uniform(.94, 1.1))
    return [p, L.part(col, S.get("hairt"), H)]
STYLES = dict(curls=big_curls)
