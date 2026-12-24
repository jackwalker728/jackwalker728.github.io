"""Fractal trees. One rule, repeated: a branch grows, bends, then splits into thinner copies of itself. Leaves are cut-out cards on the last twigs."""
from kit import *

GOLD = 2.39996


def frame(d):
    a = np.array([0, 1., 0]) if abs(d[1]) < .95 else np.array([1., 0, 0])
    x = norm(np.cross(a, d)); return x, np.cross(d, x)


def turn(d, ang, az):
    x, y = frame(d); return norm(d * math.cos(ang) + (x * math.cos(az) + y * math.sin(az)) * math.sin(ang))


class Tree:
    def __init__(s, name, seed, H, r0, bark, levels, split, ang, ratio, trunk, wob=.16, up=.1, sides=(12, 8, 6, 5, 4, 3), flare=1.9, lobes=5, leaves=None,
                 twist=0., seg=(7, 5, 4, 3, 3, 2), lod=0, rr=.74, spread=0., first=1., wind=1.):
        """leaves: dict(cells, size, n, tint, droop) ; trunk: share of H before the first split ; lod 1 drops the last branch level and uses fewer, bigger cards"""
        s.b, s.r = Build(name, seed), random.Random(seed)
        s.H, s.levels, s.split, s.ang, s.ratio, s.wob, s.up, s.sides, s.seg, s.lod, s.rr, s.spread, s.lv, s.wind = H, levels, split, ang, ratio, wob, up, sides, seg, lod, rr, spread, leaves, wind
        s.bark, s.tips, s.twist, s.flare, s.lobes = bark, [], twist, flare, lobes
        s.first = first
        s.cl = [0]; s.grow(np.zeros(3) - [0, .25, 0], np.array([0, 1., 0]), H * trunk, r0, 0, 0)
        s.crown()

    def noise(s): return np.array([s.r.gauss(0, 1), s.r.gauss(0, .5), s.r.gauss(0, 1)])

    def grow(s, p, d, L, r, lv, cid):
        if lv == min(2, s.levels - 1): s.cl[0] += 1; cid = s.cl[0]
        n = s.seg[lv]
        pts, rad = [p], [r]
        end = r * (.62 if lv else .7)
        for k in range(n):
            t = (k + 1) / n
            d = norm(d + s.noise() * s.wob * (1 if lv else .55) + np.array([0, 1., 0]) * s.up * (1.3 if lv < 2 else .6) + norm([d[0], 0, d[2]]) * s.spread * (lv > 0))
            p = p + d * L / n
            pts.append(p); rad.append(lerp(r, end, t))
        drawn = lv <= s.levels - s.lod
        if drawn:
            sd = max(3, s.sides[lv] - (3 if s.lod else 0) * (lv < 3))
            mod = None
            if lv == 0:   # root flare: the trunk widens and ripples into roots near the ground
                ph, lb, H0 = s.r.random() * TAU, s.lobes, r * 1.75
                ys = [q[1] for q in pts]
                def mod(i, a): y = max(0, ys[i]); e = math.exp(-(y / H0) ** 1.1 * 1.6); top = 1 - clamp(y / ys[-1]) ** 3; return 1 + (s.flare - 1) * e * (.55 + .45 * np.cos(a * lb + ph + s.twist * ys[i])) + .07 * top * top * np.cos(a * 3 + ys[i] * 1.1)
                if len(pts) < 10 and not s.lod:   # extra rings near the ground so the flare is smooth
                    q = []; w = []
                    for i in range(len(pts) - 1):
                        m = 3 if i == 0 else 1
                        for j in range(m): q.append(pts[i] + (pts[i + 1] - pts[i]) * j / m); w.append(lerp(rad[i], rad[i + 1], j / m))
                    pts, rad = q + [pts[-1]], w + [rad[-1]]; ys = [q[1] for q in pts]
            if lv < s.levels and lv < 3: rad[-1] *= .88; pts, rad = pts + [pts[-1] + d * end * .45, pts[-1] + d * end * .8, pts[-1] + d * end * .98], rad + [end * .8, end * .56, end * .2]; ys = [q[1] for q in pts]      # dome over the fork; the next branches grow out of it
            wd = [clamp(max(0, q[1] / s.H) ** 1.4 * .62 * s.wind + lv * .035) for q in pts]
            s.b.tube(pts, rad, s.bark, seg=sd, cap0=False, cap1=lv == s.levels, mod=mod, wind=wd, urep=max(1, round(TAU * r / s.bark.tile * (1 if lv else 1))))
        if lv >= s.levels:
            s.tips.append((p, d, L, cid)); s.tips.append((pts[len(pts) // 2], d, L, cid)); return
        k = s.split[lv]
        az = s.r.random() * TAU
        for i in range(k):
            lead = i == 0 and lv < 2
            a = (s.ang[lv] * (.32 if lead else 1)) * s.r.uniform(.8, 1.2)
            nd = turn(d, a, az + i * TAU / k + s.r.uniform(-.3, .3))
            l = L * s.ratio * s.r.uniform(.84, 1.14) * (1.08 if lead else 1) * (s.first if lv == 0 else 1)
            s.grow(p - nd * end * .35, nd, l, end * (.93 if lead else s.rr * s.r.uniform(.88, 1.1)), lv + 1, cid)
        if lv >= 1 and lv <= s.levels - 1:     # side shoots along the branch keep the crown full
            for q in range(1 if lv > 1 else 2):
                j = s.r.randint(1, len(pts) - 1); nd = turn(d, s.ang[lv] * 1.25, s.r.random() * TAU)
                s.grow(pts[j], nd, L * s.ratio * .74, rad[j] * .5, min(s.levels, lv + 2 if lv + 2 <= s.levels else lv + 1), cid)

    def crown(s):
        P = np.array([t[0] for t in s.tips]); c = P.mean(0); c[1] = lerp(P[:, 1].min(), P[:, 1].max(), .42)
        ext = np.maximum(np.percentile(np.abs(P - c), 97, axis=0), .5)
        s.c, s.ext = c, ext
        s.b.meta.update(h=round(float(P[:, 1].max()), 2), cr=round(float(max(ext[0], ext[2])), 2), cy=round(float(P[:, 1].min()), 2))
        lv = s.lv
        if not lv: return
        n = lv["n"]; tips = s.tips
        cc = {k: np.mean([t[0] for t in tips if t[3] == k], axis=0) for k in {t[3] for t in tips}}       # every big branch carries its own cloud of leaves
        if s.lod: tips = [t for i, t in enumerate(tips) if i % 5 in (0, 2)]
        for p, d, L, cid in tips:
            for q in range(n):
                sz = lv["size"] * s.r.uniform(.78, 1.2) * (1.55 if s.lod else 1)
                at = p + s.noise() * sz * .26 + d * sz * .12
                rel = (at - c) / ext; ro = float(np.linalg.norm(rel))
                out = norm(rel / ext + np.array([0, .22, 0]))
                ax = norm(np.cross(out, s.noise() + .01)); fc = norm(out + s.noise() * .55); ax = norm(ax - fc * np.dot(ax, fc)); ay = np.cross(fc, ax)
                loc = at - cc[cid]; ln = np.linalg.norm(loc); sc = max(ext) * .3
                nr = norm(out * .62 + loc / (ln + .3) * .75 + np.array([0, .42, 0]))
                ao = clamp(.3 + .34 * sstep(.2, 1.0, ro) + .2 * sstep(-.8, .7, rel[1]) + .3 * sstep(-.7, .9, loc[1] / sc + ln / sc * .5), .28, 1)
                w = clamp(max(0, at[1] / s.H) ** 1.3 * .62 * s.wind + .16)
                tint = lv.get("tint", (1, 1, 1)); j = s.r.uniform(.86, 1.12)
                s.b.puff(s.r.choice(lv["cells"]), at, ax, ay, sz, nr, col=[min(1, t * j) for t in tint], ao=float(ao), wind=w, flip=s.r.random() < .5)

    def done(s, **k): return s.b.done(smooth=70, ao=None if s.lod else (16, 1.6), **k)


BARK, CHERRY, BIRCH, DARK, PALE = Mt("bark", "#e2cfba", moss=.5), Mt("barkc", "#dcc0b6", moss=.2), Mt("barkc", "#ffffff"), Mt("bark", "#cdb5a2", moss=.2), Mt("bark", "#f3e8d6")


def both(fn, name, **k):
    """the same tree twice: full detail for close up, a light copy for the middle distance"""
    fn(name, 0, **k); fn(name + "_1", 1, **k)


def cherry(name, lod, seed=1, H=9.6, r0=.52):
    Tree(name, seed, H, r0, CHERRY, 4, (4, 3, 2, 2), (.78, .6, .55, .5), .74, .27, wob=.2, up=.13, spread=.12, lod=lod, twist=.5, first=1.42,
         leaves=dict(cells=("cherryA", "cherryB"), size=1.75, n=1)).done()


def oak(name, lod, seed=3, H=13, r0=.78):
    Tree(name, seed, H, r0, BARK, 4, (3, 3, 3, 2), (.62, .62, .55, .5), .76, .3, wob=.15, up=.12, lod=lod, flare=2.3, lobes=6, first=1.15,
         leaves=dict(cells=("broadA", "broadB", "broadA"), size=2.15, n=1)).done()


def maple(name, lod, seed=5, H=11, r0=.55, cells=("mapleA", "mapleB")):
    Tree(name, seed, H, r0, DARK, 4, (4, 3, 2, 2), (.56, .55, .55, .5), .76, .28, wob=.14, up=.17, lod=lod, first=1.2,
         leaves=dict(cells=cells, size=2.0, n=1)).done()


def birch(name, lod, seed=8, H=12.5, r0=.36):
    Tree(name, seed, H, r0, BIRCH, 4, (3, 3, 2, 2), (.42, .5, .55, .55), .76, .34, wob=.1, up=.22, lod=lod, flare=1.4, first=1.1,
         leaves=dict(cells=("bush", "broadA"), size=1.7, n=1, tint=(1, .97, .72))).done()


def gnarl(name, lod, seed=11, H=6.4, r0=.42):      # wind-bent desert tree with a flat crown
    Tree(name, seed, H, r0, PALE, 4, (2, 3, 2, 2), (.75, .6, .6, .55), .78, .3, wob=.3, up=.0, spread=.22, lod=lod, twist=1.,
         leaves=dict(cells=("dry", "bush"), size=1.25, n=1, tint=(1, .98, .8))).done()


def bare(name, lod, seed=13, H=8.5, r0=.4):        # leafless snow tree
    t = Tree(name, seed, H, r0, Mt("bark", "#cfc4bb", moss=1), 5, (3, 3, 2, 2, 2), (.55, .6, .5, .5, .5), .74, .28, wob=.2, up=.08, lod=lod, sides=(10, 7, 5, 4, 3, 3), leaves=None); t.done()


def heart(name, lod):
    """the giant cherry over HQ"""
    t = Tree(name, 21, 31, 2.35, Mt("bark", "#d9bcae", moss=.8, tile=3.4), 5, (5, 3, 3, 2, 2), (.7, .52, .5, .5, .5), .73, .34, wob=.13, up=.1, spread=.13, first=1.05, lod=lod, flare=2.3, lobes=7, twist=.16,
             seg=(12, 8, 6, 4, 3, 3), sides=(26, 14, 9, 6, 4, 3), leaves=dict(cells=("cherryA", "cherryB"), size=3.3, n=1), wind=.7)
    b = t.b
    if not lod:
        for i in range(9):       # roots that crawl over the ground
            a = i / 9 * TAU + t.r.uniform(-.2, .2); L = t.r.uniform(4.2, 7.5); pts, rad = [], []
            for k in range(9):
                q = k / 8; w = a + math.sin(q * 4 + i) * .22
                pts.append((math.cos(w) * (2.4 + q * L), .95 * (1 - q) ** 1.6 - q * .42 + math.sin(q * 7 + i) * .07, math.sin(w) * (2.4 + q * L))); rad.append(.78 * (1 - q) ** .8 + .1)
            b.tube(pts, rad, t.bark, seg=9, cap0=False)
    t.done()


def pine(name, lod, seed=31, H=15, r0=.42, cell="pine", snow=0., tiers=19):
    b, r = Build(name, seed), random.Random(seed)
    bark = Mt("bark", "#a98a72", moss=.35 + snow)
    n = 8 if not lod else 4
    pts = [(math.sin(i * 1.7) * .07 * i / n, H * i / n - .2, math.cos(i * 1.3) * .07 * i / n) for i in range(n + 1)]
    b.tube(pts, [r0 * (1 - i / n) ** 1.15 + .02 for i in range(n + 1)], bark, seg=9 if not lod else 5, cap0=False, mod=lambda i, a: 1 + .55 * math.exp(-i * 2.2) * (.7 + .3 * np.cos(a * 5)), wind=[clamp(max(0, p[1] / H) ** 1.5 * .5) for p in pts], urep=2)
    y0 = H * .17
    T = tiers if not lod else round(tiers * .62)
    for t in range(T):
        q = t / (T - 1)
        y = lerp(y0, H * .985, q ** .86)
        R = (H * .235) * (1 - q) ** .78 + .62
        m = max(4, round((11 if not lod else 6) * (1 - q) ** .55 + 2))
        for i in range(m):
            a = i * TAU / m + t * 1.1 + r.uniform(-.2, .2)
            L = R * r.uniform(.86, 1.12) * (1.12 if lod else 1)
            o, sd = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            tip, k0 = .34 - .15 * q, .1
            # each branch is one curved spray: up a little, then drooping under its weight
            path = [o * (.08 + L * u) + np.array([0, y + L * (.16 * u - (tip + .16) * u * u), 0]) for u in ([0, .35, .7, 1] if not lod else [0, .55, 1])]
            if not lod and q < .85: b.tube([path[0], path[1], path[2]], [.05, .035, .015], bark, seg=3, cap0=False, cap1=False, wind=[clamp(max(0, y / H) ** 1.5 * .5)] * 3)
            w = L * (.74 if not lod else 1.02); wy = clamp(max(0, y / H) ** 1.5 * .5 + .04)
            nn = norm(o * .75 + np.array([0, .8, 0]))
            v0, uv = len(b.L), None
            b.frond(cell, path, w, up=(0, 1, 0), ao=(.42 + .15 * q, 1.), wind=(wy, wy + .16), col=[r.uniform(.86, 1.1)] * 3, alongv=True, vfold=.1 if not lod else 0)
            P, F, U, N, C, A, W = b.L[-1]
            u0, v00, du, dv = ATLAS[cell]
            U = [(x, v00 + dv - (y_ - v00)) for x, y_ in U]                  # the drawing has its stem at the bottom
            b.L[-1] = (P, F, U, np.tile(nn, (len(P), 1)) + N * .4, C, A, W)
    b.meta.update(h=H, cr=round(H * .235, 2), cy=round(y0, 2))
    b.done(smooth=70, ao=None if lod else (12, 1.4))


def palm(name, lod, seed=41, H=9.5, r0=.3, lean=1.9, n=15):
    b, r = Build(name, seed), random.Random(seed)
    k = 12 if not lod else 5
    pts = [np.array([lean * (i / k) ** 1.8, H * i / k - .2, .25 * math.sin(i / k * 3)]) for i in range(k + 1)]
    b.tube(pts, [r0 * (1.28 if i == 0 else 1 - .36 * i / k) for i in range(k + 1)], Mt("palm", "#cdb595"), seg=11 if not lod else 6, cap0=False, wind=[clamp((i / k) ** 1.6 * .6) for i in range(k + 1)], urep=2, mod=lambda i, a: 1 + .5 * math.exp(-i * 1.6))
    top = pts[-1]
    if not lod:
        for i in range(5): a = i / 5 * TAU; b.sph(.2, top + [math.cos(a) * .3, -.22, math.sin(a) * .3], Mt("flat", "#6d4a2a" if i % 2 else "#7e8a3a"), seg=9, rings=6, scale=(1, 1.2, 1))
    m = n if not lod else 10
    for i in range(m):
        a = i * GOLD; q = (i % 5) / 4
        el, L = lerp(1.15, -.2, (i + .5) / m), r.uniform(3.7, 4.6)
        o = np.array([math.cos(a), 0, math.sin(a)])
        S = 7 if not lod else 3
        path = [top + o * math.cos(el) * L * u * (1 - .2 * u * u) + np.array([0, L * (math.sin(el) * u - (.62 + .22 * math.cos(el)) * u * u), 0]) for u in np.linspace(0, 1, S + 1)]
        b.frond("palm", path, 1.35 if not lod else 1.6, ao=(.55, 1), wind=(.6, .95), vfold=.32 if not lod else .2, col=[r.uniform(.85, 1.1)] * 3)
    b.meta.update(h=H + 2, cr=4, cy=H - 2.5, lean=lean)
    b.done(smooth=70, ao=None if lod else (14, 1.4))


def willow(name, lod, seed=51, H=11.5, r0=.62):
    """glow willow: curtains of light hanging from an arching crown"""
    t = Tree(name, seed, H, r0, Mt("bark", "#8f8fb4", moss=.4), 3, (4, 3, 2), (.72, .62, .55), .7, .36, wob=.18, up=.08, spread=.26, lod=0, sides=(12, 8, 5, 4) if not lod else (6, 4, 3, 3), leaves=None, flare=2.2, wind=.5)
    b, r = t.b, t.r
    tips = t.tips if not lod else t.tips[::2]
    for p, d, L, _ in tips:
        for q in range(3 if not lod else 2):
            a = r.random() * TAU; x = np.array([math.cos(a), 0, math.sin(a)]); at = p + np.array([r.gauss(0, .7), .25, r.gauss(0, .7)])
            if q == 0:
                out = norm([at[0], 2.2, at[2]]); ax = norm(np.cross(out, [r.gauss(0, 1), .3, r.gauss(0, 1)])); sz = 1.9 if not lod else 2.6
                j = r.uniform(.8, 1.02); b.puff(r.choice(("cherryA", "cherryB")), at + [0, .15, 0], ax, np.cross(out, ax), sz, out, col=(.4 * j, .98 * j, .93 * j), ao=.95, wind=.4)
            h = min(at[1] - 1.7, r.uniform(3.2, 5.6))
            if h < 1: continue
            wy = .34
            b.frond("willow", [at, at - [0, h * .5, 0] + x * .1, at - [0, h, 0]], 1.15 if not lod else 1.7, up=np.cross(x, [0, 1, 0]), wind=(wy, wy + .55), ao=(.75, 1), alongv=True)
            P, F, U, N, C, A, W = b.L[-1]; b.L[-1] = (P, F, U, np.tile(norm([p[0], 1.5, p[2]]), (len(P), 1)), C, A, W)
    b.meta.update(h=H, cr=5, cy=2)
    b.done(smooth=70, ao=None if lod else (14, 1.6))


def trees():
    group("Trees")
    both(cherry, "cherry1", seed=1); both(cherry, "cherry2", seed=7, H=8.2, r0=.44); both(cherry, "cherry3", seed=16, H=10.8, r0=.58)
    both(oak, "oak1", seed=3); both(oak, "oak2", seed=9, H=11, r0=.66); both(oak, "oak3", seed=27, H=15.5, r0=.95)
    both(maple, "maple1", seed=5); both(maple, "maple2", seed=12, H=9.2, r0=.46, cells=("mapleB", "mapleB", "mapleA")); both(birch, "birch1", seed=8)
    both(pine, "pine1", seed=31); both(pine, "pine2", seed=33, H=11.5, r0=.34, tiers=16)
    both(pine, "snowpine1", seed=35, H=15.5, cell="pineSnow", snow=.6); both(pine, "snowpine2", seed=37, H=11, r0=.33, cell="pineSnow", snow=.6, tiers=15)
    both(palm, "palm1"); both(palm, "palm2", seed=43, H=7.6, lean=2.6, n=13)
    both(willow, "willow1"); both(gnarl, "gnarl1"); both(bare, "bare1"); both(heart, "heart")


if __name__ == "__main__":
    trees(); export("/home/claude/wip/trees.pack")
