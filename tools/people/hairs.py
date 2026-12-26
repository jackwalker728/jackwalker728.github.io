"""hairstyles for everybody, all made of locks on a hair volume"""
from locks import *
import locks as LK
def onskull(H, deg, y):
    """direction of the point on the skull at an angle and height"""
    t = deg * math.pi / 180; e = np.clip((y - H.c[1]) / H.r[1], -.97, .97); q = math.sqrt(1 - e * e); return nrm(np.array([math.sin(t) * q * H.r[0], y - H.c[1], math.cos(t) * q * H.r[2]]))
LINE = dict(short=([0, 38, 58, 72, 80, 88, 97, 112, 180], [.098, .096, .084, .060, .030, .004, .010, -.040, -.055]), long=([0, 38, 58, 72, 84, 96, 108, 122, 180], [.100, .096, .078, .040, .000, -.010, -.030, -.060, -.075]))
def lines(k, up=0.): a, b = LINE[k]; return lambda deg: np.interp(deg, a, np.array(b) + up * (np.array(a) < 70))
class Style:
    """collects the locks of one hairdo"""
    def __init__(s, C, G, S, th, line, roll=.05, edge=.3, th_core=.80, tris=1100, seed=1): s.S, s.G, s.C = S, G, C; s.H = Hull(C.P, th, line=line, roll=roll, edge=edge); s.line = line; s.r = random.Random(seed); s.L = Locks(); s.out = [core(s.H, G, line, S["hairc"], th_core, .0056, tris)]
    def cover(s, n, flow, L, w, wave=(.1, .3), turns=(.0, .1), plane=(.0, .1), h=(-.004, .002), dip=.0, m=.0, off=0., seg=12, k=6, sq=.45, ok=None, shade=(.88, 1.12), h1=None, **kw):
        r, H = s.r, s.H; u = lambda q: r.uniform(*q)
        for d in fib(n, off):
            if H.dist(d[None])[0] < m or (ok and not ok(d)): continue
            f = flow(d); s.L.add(lock3(H, d, f, u(L), u(w), u(wave), u(turns), u(plane), r.choice((1, -1)), u(h) - dip, u(h1 or h), seg, k, sq, ph=r.uniform(0, 6), **kw), k, u(shade))
    def one(s, deg, y, f, L, w, wave=.2, turns=.1, plane=.1, hand=1, h0=.0, h1=.0, seg=12, k=6, sq=.5, shade=1., **kw): s.L.add(lock3(s.H, onskull(s.H, deg, y), np.array(f, float), L, w, wave, turns, plane, hand, h0, h1, seg, k, sq, **kw), k, shade)
    def done(s, tip=None, root=.55): s.out.append(s.L.part(s.S["hairc"], tip or s.S.get("hairt"), s.H, root=root)) if s.L.V else None; return s.out
def gather(d, to, down=.0): f = np.asarray(to, float) - d; return f + np.array([0, -down, 0])
def h_quiff(C, G, S):
    """side part, sides short, the top swept up and over"""
    th = lambda d: .012 + .026 * sst(.25, .85, d[:, 1]) + .016 * sst(.3, .9, d[:, 2]) * sst(.3, .8, d[:, 1]); s = Style(C, G, S, th, lines("short"), .035, .5); side = S.get("part", 1); top = lambda d: d[1] > .52
    s.cover(150, lambda d: np.array([-.25 * side, -.75, -.65]), (.060, .080), (.0085, .0110), m=.004, ok=lambda d: not top(d), seg=8, k=5); s.cover(170, lambda d: np.array([-.95 * side, .10, -.25 + .5 * max(0, d[2])]), (.105, .135), (.0110, .0150), (.15, .35), (.05, .16), (.1, .5), (.0, .010), ok=top, seg=12, h1=(.004, .012), off=1.)
    for i, x in enumerate(np.linspace(-34, 34, 9)): s.one(x, .102, (-.55 * side, .9, .35), .105, .0135, .2, .28, .55, -side, .002, .012, 13, 6, .5, s.r.uniform(.95, 1.12), k0=.2)
    return s.done()
def h_crop(C, G, S):
    """short textured crop"""
    th = lambda d: .013 + .020 * sst(.2, .8, d[:, 1]); s = Style(C, G, S, th, lines("short", -.004), .035, .5); s.cover(150, lambda d: np.array([0, -.8, -.5]), (.055, .075), (.0085, .0110), m=.004, ok=lambda d: d[1] < .5, seg=8, k=5); s.cover(230, lambda d: np.array([s.r.uniform(-.6, .6), -.25, .75 + s.r.uniform(-.3, .3)]), (.055, .080), (.0095, .0130), (.1, .5), (.1, .3), (.2, .8), (.0, .008), ok=lambda d: d[1] > .42, seg=9, k=5, h1=(.006, .016), off=.7)
    for i, x in enumerate(np.linspace(-46, 46, 13)): s.one(x, .100, (s.r.uniform(-.4, .4), -1, .1), s.r.uniform(.038, .055), .0105, .2, .22, .3, (1, -1)[i % 2], .004, .006, 9, 5, .5, s.r.uniform(.9, 1.1))
    return s.done()
def h_buzz(C, G, S): th = lambda d: np.full(len(d), .0065); s = Style(C, G, S, th, lines("short"), .02, .6, 1., 900); p = s.out[0]; p.C = np.repeat(hexc(S["hairc"])[None], len(p.V), 0); p.AO = np.full(len(p.V), .9); return s.out
def h_wavy(C, G, S):
    """medium length waves falling to the ears"""
    th = lambda d: .030 + .016 * sst(.2, .9, d[:, 1]) - .008 * sst(.6, 1, d[:, 2]) + .010 * sst(.1, -.6, d[:, 1]); s = Style(C, G, S, th, lines("long", -.012), .045, .3); cr = nrm([.18 * S.get("part", 1), .95, .05]); fl = lambda d: (d - cr * (d @ cr)) * 1.2 + np.array([0, -.7, -.12 * (d[2] < .3)]); s.cover(110, fl, (.120, .160), (.0150, .0195), (.35, .6), (.1, .35), (.0, .3), (-.006, .004), m=.006, seg=12); s.cover(100, fl, (.100, .140), (.0130, .0170), (.4, .7), (.25, .55), (.2, .7), (.0, .008), m=.012, off=1.3, seg=12)
    for x, a, tn in ((-44, -.5, .45), (-30, -.55, .5), (-15, -.5, .4), (0, -.4, .45), (14, .35, .5), (28, .5, .4), (42, .5, .5)): s.one(x, .108, (a, -1, .1), s.r.uniform(.070, .090), .0145, .4, tn, .2, 1 if a > 0 else -1, .002, .006, 13, 6, .5, 1.05)
    return s.done()
def h_bun_m(C, G, S):
    th = lambda d: np.full(len(d), .012); s = Style(C, G, S, th, lines("short", -.002), .03, .6); knot = np.array([0, .80, -.62]); s.cover(170, lambda d: gather(d, nrm(knot)), (.085, .120), (.0095, .0125), (.02, .08), (.0, .02), (.0, .02), (-.001, .002), m=.002, seg=9, k=5); s.out += knot_of(S, H_at(s.H, knot, .016), .036, 9); s.one(-24, .092, (-.5, -1, .2), .085, .0045, .5, .5, .4, -1, .004, .012, 11, 4); s.one(28, .090, (.5, -1, .2), .080, .0042, .5, .6, .4, 1, .004, .012, 11, 4); return s.done()
def H_at(H, d, h): return H.at(nrm(np.array(d, float))[None], h)[0]
def knot_of(S, c, R, n=9, sc=(1, .92, 1), tilt=.0):
    """a bun: strands wound round a ball"""
    L = Locks(); r = random.Random(3); c = np.asarray(c, float)
    for i in range(n):
        ax = nrm([r.gauss(0, 1), r.gauss(0, 1) * .6 + .5, r.gauss(0, 1)]); e1 = nrm(np.cross(ax, [.3, .5, .8])); e2 = np.cross(ax, e1); a0 = r.uniform(0, TAU); t = np.linspace(0, 1, max(6, int(14 * LK.LODN))); a = a0 + t * TAU * r.uniform(.62, .85); q = R * (.72 + .30 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) ** .5); P = (e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]) * q[:, None] + ax * (r.uniform(-.25, .25) * R); d = nrm(P); k = max(4, 6 - LK.LODK); v, F = tube(P * np.array(sc) + c, R * .50 * np.interp(t, [0, .2, .8, 1], [.3, 1, 1, .2]), k, sq=.45, up=d); T = nrm(np.gradient(P, axis=0)); L.add((v, F, T, t), 6, r.uniform(.85, 1.12))
    p = L.part(S["hairc"], S.get("hairt")); p.AO = np.clip(.45 + .55 * sst(R * .75, R * 1.15, np.linalg.norm((p.V - c) / np.array(sc), axis=1)), 0, 1); return [p]
def h_elder(C, G, S):
    """thin grey hair round a bald top"""
    ln = lambda deg: np.interp(deg, [0, 30, 48, 62, 76, 88, 97, 112, 180], [.200, .165, .120, .084, .050, .010, .010, -.040, -.058]); th = lambda d: np.full(len(d), .013); s = Style(C, G, S, th, ln, .03, .4, .9, 700); s.cover(210, lambda d: np.array([.25 * np.sign(d[0]), -.75, -.75]), (.060, .090), (.0085, .0115), (.1, .3), (.05, .2), (.0, .3), (-.001, .004), m=.004, seg=8, k=5); return s.done()
# ---------------- long hair
def h_long(C, G, S):
    """long soft waves over the shoulders"""
    ln = S.get("len", .115); th = lambda d: .020 + .012 * sst(.2, .9, d[:, 1]) + ln * sst(-.10, -.92, d[:, 1]) * sst(.35, -.2, d[:, 2]) + .010 * sst(.5, 1, np.abs(d[:, 0])); s = Style(C, G, S, th, lines("long", -.004), .05, .3, .86, 1500); px = S.get("part", .25); pt = np.array([px, .90, .25]); w = S.get("wave", 1.)
    def fl(d): x = d[0] - px * .4; return np.array([.55 * np.sign(x) * (d[1] > .25), -1., -.35 * (d[2] > .1) * (d[1] > .3) - .05])
    s.cover(120, fl, (.150, .200), (.0150, .0195), (.25 * w, .5 * w), (.0, .12 * w), (.0, .2), (-.006, .002), m=.006, seg=14, ok=lambda d: d[1] > -.55); s.cover(110, fl, (.140, .200), (.0120, .0165), (.35 * w, .7 * w), (.05, .30 * w), (.1, .5), (.0, .008), m=.012, off=1.1, seg=15, ok=lambda d: d[1] > -.45)
    for sd in (1, -1):          # strands that frame the face
        for i, (y, L_, wd) in enumerate(((.106, .235, .0165), (.098, .225, .0150), (.088, .215, .0140))): x0 = px * 38 + sd * (7 + i * 7); s.one(x0, y + .012, (sd * 1.0, -.62, -.05), L_, wd, .42 * w, .10 * w, .08, sd, .003, .010, 17, 6, .5, 1.06, k0=.0)
    return s.done()
def h_bob(C, G, S):
    """a chin length bob with a full fringe"""
    th = lambda d: .022 + .010 * sst(.2, .9, d[:, 1]) + .026 * sst(.05, -.60, d[:, 1]); ln = lambda deg: np.interp(deg, [0, 38, 58, 70, 80, 90, 100, 120, 180], [.098, .094, .072, .030, -.030, -.055, -.060, -.070, -.075]); s = Style(C, G, S, th, ln, .035, .35, .90, 1300); cr = nrm([0, .97, -.10]); fl = lambda d: (d - cr * (d @ cr)) * .9 + np.array([0, -.9, 0]); s.cover(190, fl, (.120, .165), (.0135, .0170), (.03, .10), (.05, .16), (.0, .4), (-.004, .003), m=.004, seg=11, ok=lambda d: d[1] > -.35, shade=(.92, 1.08))
    for i, x in enumerate(np.linspace(-52, 52, 15)): s.one(x, .112, (x * .004, -1, .10), .068 - abs(x) * .0001, .0130, .03, .05, .3, 1 if x > 0 else -1, .001, .004, 10, 6, .5, s.r.uniform(.95, 1.08))
    for sd in (1, -1):
        for i, y in enumerate((.070, .050, .030)): s.one(sd * (62 + i * 7), y + .02, (sd * .05, -1, .10), .125, .0150, .05, .14, .3, -sd, .002, .004, 11, 6, .5, 1.02)
    return s.done()
def h_pony(C, G, S):
    """high ponytail with a soft fringe"""
    th = lambda d: np.full(len(d), .013); s = Style(C, G, S, th, lines("long", -.002), .03, .5); knot = nrm([0, .62, -.80]); s.cover(200, lambda d: gather(d, knot), (.090, .130), (.0100, .0130), (.02, .08), (.0, .02), (.0, .02), (-.001, .002), m=.002, seg=9, k=5); c = H_at(s.H, knot, .020); L = Locks(); r = s.r
    for i in range(16): a = i / 16 * TAU; o = np.array([math.cos(a) * .017, math.sin(a) * .010, -math.sin(a) * .010]); q = r.uniform(.85, 1.1); P = np.array([c + o * .5, c + o + [0, .010, -.030], c + o * 2.6 + [r.uniform(-.01, .01), -.050, -.066], c + o * 2.4 + [r.uniform(-.015, .015), -.140, -.052], c + o * 1.0 + [r.uniform(-.02, .02), -.215 * q, -.030]]); u = np.linspace(0, 1, 5); n = max(6, int(14 * LK.LODN)); t = np.linspace(0, 1, n); W = CubicSpline(u, P)(t); v, F = tube(W, .0165 * np.interp(t, [0, .15, .5, .85, 1], [.5, .9, 1, .6, .05]), max(4, 6 - LK.LODK), sq=.55, up=nrm(W - (c + [0, -.08, -.04]))); L.add((v, F, nrm(np.gradient(W, axis=0)), t), 6, r.uniform(.88, 1.12))
    tail = L.part(S["hairc"], S.get("hairt")); tail.AO = np.full(len(tail.V), .88); s.out.append(tail); V, F = tube([c + [math.sin(a) * .017, .004 + math.cos(a) * .013, -.010 - math.cos(a) * .010] for a in np.linspace(0, TAU, 16)], .0085, 6); s.out.append(Part(V, F, S.get("tie", "#ff6f91"), "", "cloth", None, "head", 0.))
    for x, a, L_ in ((-36, -.5, .075), (-24, -.4, .070), (-11, -.25, .066), (2, .1, .066), (15, .3, .070), (28, .45, .074)): s.one(x, .108, (a, -1, .1), L_, .0125, .12, .12, .25, 1 if a > 0 else -1, .001, .005, 11, 6, .5, 1.05)
    for sd in (1, -1): s.one(sd * 70, .060, (sd * .05, -1, .05), .120, .0080, .35, .25, .3, sd, .001, .006, 13, 5, .5, 1.05)
    return s.done()
def h_braid(C, G, S):
    """centre part, one long plait over the shoulder and jasmine in the hair"""
    th = lambda d: np.full(len(d), .011) + .004 * sst(.4, .9, d[:, 1]); s = Style(C, G, S, th, lines("long", -.004), .03, .5); knot = nrm([0, -.10, -1.]); s.cover(230, lambda d: np.array([.42 * np.sign(d[0] + 1e-3) * (d[2] > -.2), -.55, -.85]), (.095, .140), (.0095, .0125), (.02, .10), (.0, .03), (.0, .03), (-.001, .002), m=.002, seg=10, k=5)
    for sd in (1, -1):
        for i, y in enumerate((.110, .102, .092)): s.one(sd * (3 + i * 8), y + .010, (sd * 1.0, -.60, -.25), .165, .0125, .06, .02, .02, sd, .001, .003, 13, 6, .5, 1.05)
    c = H_at(s.H, knot, .004); side = 1; m = 15; L = Locks(); r = s.r; pth = lambda t: np.array([side * (.012 + .105 * sst(.22, .60, t)), c[1] - .02 - .400 * t, c[2] - .012 + (.150 * sst(.20, .62, t))])
    for i in range(m * 2):
        t0 = i / (m * 2); sd = (1, -1)[i % 2]; R = .0225 * (1 - .42 * t0); a, b = pth(t0), pth(min(1, t0 + .085)); T = nrm(b - a); O = nrm(np.cross(T, [0, 0, 1])); Z = np.cross(O, T); P = np.array([a + O * sd * R * 1.10 + Z * .1 * R, a + O * sd * R * 1.05 + Z * R * .85 + T * .010, (a + b) / 2 + O * sd * R * .1 + Z * R * 1.0 + T * .008, b - O * sd * R * .75 + Z * R * .25 + T * .006]); n = max(5, int(8 * LK.LODN)); t = np.linspace(0, 1, n); W = CubicSpline(np.linspace(0, 1, 4), P)(t); v, F = tube(W, R * .80 * np.interp(t, [0, .25, .7, 1], [.45, 1, .95, .35]), max(4, 6 - LK.LODK), sq=.62, up=np.repeat(Z[None], n, 0)); L.add((v, F, nrm(np.gradient(W, axis=0)), t), 6, r.uniform(.92, 1.1))
    pl = L.part(S["hairc"], S.get("hairt")); pl.AO = np.full(len(pl.V), .85); s.out.append(pl); e = pth(1.); V, F = tube([e + [math.sin(a) * .013, 0, math.cos(a) * .011] for a in np.linspace(0, TAU, 12)], .0055, 5); s.out.append(Part(V, F, "#c22f49", "", "cloth", None, "head", 0.)); q = Locks()
    for i in range(6): a = i / 6 * TAU; P = np.array([e, e + [math.sin(a) * .010, -.022, math.cos(a) * .010], e + [math.sin(a) * .004, -.052, math.cos(a) * .004]]); t = np.linspace(0, 1, 6); W = CubicSpline([0, .5, 1], P)(t); v, F = tube(W, .0085 * np.interp(t, [0, .5, 1], [.6, 1, .05]), 4, sq=.7, up=nrm(W - e + [0, .01, 0])); q.add((v, F, nrm(np.gradient(W, axis=0)), t), 4)
    s.out.append(q.part(S["hairc"])); s.out[-1].AO = np.full(len(s.out[-1].V), .85)
    if S.get("jasmine", True): s.out += flowers([c + [math.cos(a) * .062, .030 + math.sin(a) * .036, -.002 + .010 * math.sin(a)] for a in np.linspace(-.15, math.pi + .15, 13)], "#fffdf2", .0115)
    return s.done()
def flowers(P, col, R, mid="#ffe9a8"):
    """small five-petal flowers"""
    V, F, C, b = [], [], [], 0
    for i, p in enumerate(P):
        p = np.asarray(p, float); n = nrm(p - np.array([0, .03, -.03])); a1 = nrm(np.cross(n, [.2, 1, .1])); a2 = np.cross(n, a1); V.append(p[None] + n * R * .35); C.append(hexc(mid)[None]); q = [p + (a1 * math.cos(t) + a2 * math.sin(t)) * R * (1.0 if j % 2 == 0 else .55) + n * R * (.25 if j % 2 == 0 else .05) for j, t in enumerate(np.arange(10) / 10 * TAU + i)]; V.append(np.array(q)); C.append(np.repeat(hexc(col)[None], 10, 0)); F += [(b, b + 1 + j, b + 1 + (j + 1) % 10) for j in range(10)]; b += 11
    V = np.concatenate(V); p = Part(V, F, np.concatenate(C), "", "cloth", None, "head", 0.); p.noorient = True; k = nrm(V - np.array([0, .03, -.03])); fl = (p.N * k).sum(1).mean() < 0
    if fl: p.F = [f[::-1] for f in p.F]
    p.N = k; p.AO = np.full(len(V), .95); return [p]
def h_bun(C, G, S):
    """neat low bun"""
    th = lambda d: np.full(len(d), .011) + .004 * sst(.4, .9, d[:, 1]); s = Style(C, G, S, th, lines("long", -.004), .03, .5); knot = nrm([0, -.02, -1.]); s.cover(230, lambda d: np.array([.42 * np.sign(d[0] + 1e-3) * (d[2] > -.2), -.45, -.90]), (.095, .140), (.0095, .0125), (.02, .10), (.0, .03), (.0, .03), (-.001, .002), m=.002, seg=10, k=5)
    for sd in (1, -1):
        for i, y in enumerate((.110, .102, .092)): s.one(sd * (3 + i * 8), y + .010, (sd * 1.0, -.60, -.25), .165, .0125, .06, .02, .02, sd, .001, .003, 13, 6, .5, 1.05)
    c = H_at(s.H, knot, .018); s.out += knot_of(S, c, .046, 11, (1.08, .95, .72))
    if S.get("flower"): s.out += flowers([c + [.044, .022, .012], c + [.050, .002, .010], c + [.036, .040, .012]], S["flower"], .0165)
    return s.done()
def h_curly(C, G, S):
    """shoulder length curls"""
    S = {**S, "curl": {**dict(side=.070, top=.050, front=.020, small=.50, w=.92, l=.90, low=.030, loose=.7), **S.get("curl", {})}}; return big_curls(C, G, S, .85, 11)
def h_pigtails(C, G, S):
    """two bunches for little girls"""
    th = lambda d: np.full(len(d), .012); s = Style(C, G, S, th, lines("long", -.004), .03, .5); K = {1: nrm([.86, .30, -.36]), -1: nrm([-.86, .30, -.36])}; s.cover(220, lambda d: gather(d, K[1 if d[0] >= 0 else -1]), (.085, .125), (.0095, .0125), (.02, .08), (.0, .02), (.0, .02), (-.001, .002), m=.002, seg=9, k=5); r = s.r
    for sd in (1, -1):
        c = H_at(s.H, K[sd], .018); L = Locks()
        for i in range(12): a = i / 12 * TAU; o = np.array([math.cos(a) * .010 * sd, math.sin(a) * .014, math.cos(a) * .012]); P = np.array([c + o * .5, c + o * 1.4 + [sd * .026, .010, -.004], c + o * 2.5 + [sd * .046, -.036, -.006], c + o * 1.9 + [sd * .044, -.090, -.002], c + o * .8 + [sd * (.032 + r.uniform(0, .016)), -.135 * r.uniform(.9, 1.1), .002]]); n = max(6, int(12 * LK.LODN)); t = np.linspace(0, 1, n); W = CubicSpline(np.linspace(0, 1, 5), P)(t); v, F = tube(W, .0145 * np.interp(t, [0, .15, .5, .85, 1], [.5, .9, 1, .6, .05]), max(4, 6 - LK.LODK), sq=.55, up=nrm(W - (c + [sd * .03, -.05, 0]))); L.add((v, F, nrm(np.gradient(W, axis=0)), t), 6, r.uniform(.9, 1.1))
        p = L.part(S["hairc"], S.get("hairt")); p.AO = np.full(len(p.V), .88); s.out.append(p); ax = nrm(np.array([sd, .1, 0])); e1 = np.array([0, 1., 0]); e2 = np.cross(ax, e1); V, F = tube([c + (e1 * math.cos(a) + e2 * math.sin(a)) * .0145 + ax * .010 for a in np.linspace(0, TAU, 14)], .0080, 6); s.out.append(Part(V, F, S.get("tie", "#ff6f91"), "", "cloth", None, "head", 0.))
    for i, x in enumerate(np.linspace(-40, 40, 11)): s.one(x, .108, (x * .006, -1, .1), .058, .0120, .08, .08, .25, 1 if x > 0 else -1, .001, .004, 10, 6, .5, s.r.uniform(.95, 1.08))
    return s.done()
def h_mop(C, G, S):
    """a boy's messy mop"""
    th = lambda d: .022 + .016 * sst(.2, .9, d[:, 1]) + .006 * sst(.1, -.5, d[:, 1]); s = Style(C, G, S, th, lines("short", -.010), .04, .4); cr = nrm([.1, .95, -.2]); fl = lambda d: (d - cr * (d @ cr)) * 1.1 + np.array([s.r.uniform(-.3, .3), -.6, 0]); s.cover(210, fl, (.075, .110), (.0115, .0155), (.1, .4), (.05, .3), (.1, .6), (-.004, .008), m=.004, seg=10, h1=(.0, .010))
    for i, x in enumerate(np.linspace(-46, 46, 11)): s.one(x, .108, (s.r.uniform(-.5, .5), -1, .1), s.r.uniform(.055, .072), .0130, .2, .15, .3, (1, -1)[i % 2], .001, .006, 10, 6, .5, s.r.uniform(.95, 1.1))
    return s.done()
# ---------------- cloth on the head
def cloth_part(f, lo, hi, col, tris=1700, h=.0045, slot="hat"): V, F, n, _ = fast_poly(f, lo, hi, h); C = np.repeat(hexc(col)[None], len(V), 0); V, F, C = decimate(V, F, C, tris); n, _ = grad(f, V.astype(f4), 1.6e-3); p = Part(V, F, C, slot, "cloth", n, "head", 0.); p.AO = np.full(len(V), 1.); return p
def h_turban(C, G, S):
    K = C.P
    def f(p): x, y, z = p[..., 0], p[..., 1], p[..., 2]; d = ell(p, (0, .090, -.016), (.140, .088, .148)); w = np.abs(x) * .62 + y * .95 - z * .22; d = d + .0050 * np.abs(np.sin(w * 82)) ** .7 - .003; front = .064 - .62 * np.abs(x) * (z > -.01) - .02 * (z < -.02); return sub(I(d, front - y, .012), G(p) + .002, .0).astype(f4)
    return [cloth_part(f, (-.17, -.02, -.19), (.17, .20, .16), "#ffffff", 1900)] + [cloth_part(lambda p: (ell(p, (0, .070, .128), (.016, .020, .008), rotm(-.25, 0, 0))).astype(f4), (-.03, .04, .10), (.03, .10, .15), S.get("gem", "#f3d36a"), 160, .003, "")]
def h_hijab(C, G, S):
    def f(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; d = U(U(ell(p, (0, .030, -.018), (.132, .138, .140)), ell(p, (0, -.120, -.006), (.094, .080, .094)), .05), ell(p, (0, -.195, .000), (.145, .055, .112)), .05); fo = .0030 * np.sin((y + x * .7) * 64) * sst(-.09, -.12, y) + .0018 * np.sin((y * 1.2 - np.abs(x)) * 50) * sst(.0, .06, z); op = np.maximum(ell(p, (0, -.016, .100), (.082, .098, .095)), .01 - z); return sub(d + fo.astype(f4), op, .010).astype(f4)
    return [cloth_part(f, (-.17, -.26, -.18), (.17, .19, .15), "#ffffff", 2300)]
def h_wrap(C, G, S):
    """a desert scarf: wrapped round the head, the ends falling on the shoulders"""
    def f(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; ax = np.abs(x); d = ell(p, (0, .054, -.018), (.130, .118, .142)); q = p.copy(); q[..., 0] = ax; tail = U(cone(q, (.100, .010, -.020), (.112, -.120, -.010), .034, .042), cone(q, (.112, -.120, -.010), (.102, -.215, .030), .042, .026), .03); bk = ell(p, (0, -.080, -.080), (.110, .130, .052)); d = U(U(d, tail, .04), bk, .05); d = d + (.0032 * np.sin((ax * .5 + y) * 62) * sst(.05, -.02, y)).astype(f4); return sub(I(d, .060 - .55 * ax * (z > 0) - y - 9 * (z < .035) , .010), G(p) + .002, .0).astype(f4)
    rg = lambda p: (np.maximum(np.abs(ell(p, (0, .066, -.018), (.131, .124, .143))) - .008, np.abs(p[..., 1] - .078 + .10 * p[..., 2]) - .010)).astype(f4); return [cloth_part(f, (-.17, -.25, -.19), (.17, .19, .15), "#ffffff", 2300), cloth_part(rg, (-.16, .04, -.18), (.16, .12, .15), "#2a1d18", 500, .0042, "")]
HAIRS = dict(quiff=h_quiff, crop=h_crop, buzz=h_buzz, wavy=h_wavy, bun_m=h_bun_m, elder=h_elder, long=h_long, bob=h_bob, pony=h_pony, braid=h_braid, bun=h_bun, curly=h_curly, pigtails=h_pigtails, mop=h_mop, turban=h_turban, hijab=h_hijab, wrap=h_wrap, curls=big_curls)
