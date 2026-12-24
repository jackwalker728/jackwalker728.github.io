"""Procedural textures for Jagadeesan's World. No photos, no downloads: every pixel comes from the code below.
Writes two sheets (4 columns, 512px tiles): colour, and normal.xy + roughness. Every tile repeats seamlessly.
Run:  python3 tools/world/textures.py            (needs numpy, scipy, opencv, pillow)"""
import os, sys, json, math
import numpy as np, cv2
from scipy.spatial import cKDTree
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "world")
S = 1024          # work size, reduced to T at the end
T = 512
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S


# ------------------------------------------------------------------ noise toolkit (all periodic in 0..1)
def smooth(t): return t * t * t * (t * (t * 6 - 15) + 10)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t


def perlin(fx, fy, seed, u=None, v=None):
    """gradient noise with fx * fy lattice cells across the tile, roughly -1..1"""
    r = np.random.RandomState(seed)
    a = r.rand(fy, fx) * 2 * np.pi
    gx, gy = np.cos(a).astype(np.float32), np.sin(a).astype(np.float32)
    u = xx if u is None else u
    v = yy if v is None else v
    X, Y = u * fx, v * fy
    x0, y0 = np.floor(X).astype(np.int32), np.floor(Y).astype(np.int32)
    dx, dy = X - x0, Y - y0
    sx, sy = smooth(dx), smooth(dy)
    def g(ix, iy, ox, oy):
        ix, iy = ix % fx, iy % fy
        return gx[iy, ix] * ox + gy[iy, ix] * oy
    n0 = mix(g(x0, y0, dx, dy), g(x0 + 1, y0, dx - 1, dy), sx)
    n1 = mix(g(x0, y0 + 1, dx, dy - 1), g(x0 + 1, y0 + 1, dx - 1, dy - 1), sx)
    return mix(n0, n1, sy) * 1.5


def fbm(fx, fy, seed, oct=5, gain=.5, u=None, v=None):
    t, a, n = 0, 1, 0
    for i in range(oct):
        t = t + a * perlin(fx * 2 ** i, fy * 2 ** i, seed + i * 17, u, v)
        n += a
        a *= gain
    return t / n


def warp(amount, f=3, seed=0, oct=3):
    return xx + amount * fbm(f, f, seed + 5, oct), yy + amount * fbm(f, f, seed + 91, oct)


def worley(n, seed, u=None, v=None, sx=1., sy=1., jitter=1.):
    """F1, F2, id of nearest feature point. sx/sy stretch the metric to get elongated cells (integers keep it seamless)."""
    r = np.random.RandomState(seed)
    m = max(1, int(round(math.sqrt(n))))
    g = (np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + .5 + (r.rand(m * m, 2) - .5) * jitter) / m
    u = xx if u is None else u
    v = yy if v is None else v
    pts = np.mod(g, 1) * [sx, sy]
    q = np.stack([np.mod(u, 1) * sx, np.mod(v, 1) * sy], -1).reshape(-1, 2)
    d, i = cKDTree(pts, boxsize=[sx, sy]).query(q, k=2)
    k = m / max(sx, sy)
    return (d[:, 0].reshape(u.shape) * k).astype(np.float32), (d[:, 1].reshape(u.shape) * k).astype(np.float32), i[:, 0].reshape(u.shape)


def facets(n, seed, u=None, v=None, slope=1., sy=1.):
    """chiselled planes: every cell is a small tilted face, like hand-cut stone. Returns height and edge distance."""
    r = np.random.RandomState(seed)
    m = max(1, int(round(math.sqrt(n))))
    g = np.mod((np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + .5 + (r.rand(m * m, 2) - .5)) / m, 1)
    u, v = np.mod(xx if u is None else u, 1), np.mod(yy if v is None else v, 1)
    q = np.stack([u, v * sy], -1).reshape(-1, 2)
    d, i = cKDTree(g * [1, sy], boxsize=[1, sy]).query(q, k=2)
    a = i[:, 0].reshape(S, S)
    dx, dy = (u - g[a, 0].astype(np.float32) + .5) % 1 - .5, (v - g[a, 1].astype(np.float32) + .5) % 1 - .5
    t = r.rand(m * m, 3).astype(np.float32) - .5
    h = (t[a, 0] * dx + t[a, 1] * dy) * 2 * m * slope + t[a, 2] * .6
    return h, ((d[:, 1] - d[:, 0]) * m).reshape(S, S).astype(np.float32), a


def per_id(ids, seed, lo=0., hi=1.):
    r = np.random.RandomState(seed)
    return (lo + r.rand(int(ids.max()) + 1) * (hi - lo)).astype(np.float32)[ids]


def blur(h, s):
    k = int(s * 3) | 1
    p = k + 2
    return cv2.GaussianBlur(cv2.copyMakeBorder(h.astype(np.float32), p, p, p, p, cv2.BORDER_WRAP), (0, 0), s)[p:-p, p:-p]


def rgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def fill(c): return np.ones((S, S, 1), np.float32) * (rgb(c) if isinstance(c, str) else np.asarray(c, np.float32))
def lay(a, c, m): return a + ((rgb(c) if isinstance(c, str) else c) - a) * np.clip(m, 0, 1)[..., None]
def ramp(v, stops):
    v = np.clip(v, 0, 1)
    p = [s[0] for s in stops]
    c = np.array([rgb(s[1]) for s in stops])
    return np.stack([np.interp(v, p, c[:, i]) for i in range(3)], -1).astype(np.float32)


def cavity(col, h, s=6, k=1.6):
    """darken hollows and lift edges, so the colour itself carries some depth"""
    return col * np.clip(1 + (h - blur(h, s)) * k, .45, 1.35)[..., None]


def wrap_draw(img, draw, x, y, r):
    """call draw(ox, oy) for every wrapped copy that touches the tile"""
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            if -r < x + ox < S + r and -r < y + oy < S + r: draw(ox, oy)


def strokes(img, h, n, lmin, lmax, wid, cols, seed, ang=None, curve=.35, hv=.5):
    """thousands of small tapered blades; later ones sit on top and are lighter"""
    r = np.random.RandomState(seed)
    for i in range(n):
        x, y = r.rand(2) * S
        a = r.rand() * 2 * np.pi if ang is None else ang + (r.rand() - .5) * 1.1
        L = lmin + r.rand() * (lmax - lmin)
        k = i / n
        c = cols[r.randint(len(cols))] * (.62 + .5 * k + (r.rand() - .5) * .16)
        b = a + (r.rand() - .5) * curve * 2
        p1 = np.array([x + math.cos(a) * L * .5, y + math.sin(a) * L * .5])
        p2 = p1 + [math.cos(b) * L * .5, math.sin(b) * L * .5]
        w = wid * (.7 + r.rand() * .6)
        na, nb = np.array([-math.sin(a), math.cos(a)]) * w, np.array([-math.sin(b), math.cos(b)]) * w * .7
        poly = np.array([[x, y] + na * .8, p1 + nb, p2, p1 - nb, [x, y] - na * .8])
        def d(ox, oy):
            q = np.round((poly + [ox, oy]) * 16).astype(np.int32)
            cv2.fillPoly(img, [q], tuple(float(v) for v in c), cv2.LINE_AA, 4)
            cv2.fillPoly(h, [q], float(.25 + .75 * k * hv + .1 * r.rand()), cv2.LINE_AA, 4)
        wrap_draw(img, d, x, y, L)


LEAF = {
    "oval": [(0, 0), (.22, .16), (.5, .22), (.78, .14), (1, 0), (.78, -.14), (.5, -.22), (.22, -.16)],
    "maple": [(0, 0), (.18, .1), (.1, .42), (.36, .3), (.46, .6), (.6, .3), (.8, .34), (.74, .14), (1, 0), (.74, -.14), (.8, -.34), (.6, -.3), (.46, -.6), (.36, -.3), (.1, -.42), (.18, -.1)],
    "petal": [(0, 0), (.3, .26), (.7, .34), (.95, .16), (.86, 0), (.95, -.16), (.7, -.34), (.3, -.26)],
}


def leaves(img, h, n, smin, smax, cols, seed, kinds=("oval",), hv=.5):
    r = np.random.RandomState(seed)
    sh = np.zeros((S, S), np.float32)
    for i in range(n):
        x, y = r.rand(2) * S
        a, L, k = r.rand() * 2 * np.pi, smin + r.rand() * (smax - smin), i / n
        c = cols[r.randint(len(cols))] * (.68 + .42 * k + (r.rand() - .5) * .2)
        pts = np.array(LEAF[kinds[r.randint(len(kinds))]]) * [L, L * (.7 + r.rand() * .5)]
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        poly = pts @ R.T + [x, y]
        tip = R @ [L, 0] + [x, y]
        def d(ox, oy):
            q = np.round((poly + [ox, oy]) * 16).astype(np.int32)
            cv2.fillPoly(img, [q + 48], tuple(float(v) for v in c * .28), cv2.LINE_AA, 4)
            cv2.fillPoly(img, [q], tuple(float(v) for v in c), cv2.LINE_AA, 4)
            p, e = np.round((np.array([x, y]) + [ox, oy]) * 16).astype(int), np.round((tip + [ox, oy]) * 16).astype(int)
            cv2.line(img, tuple(int(v) for v in p), tuple(int(v) for v in e), tuple(float(v) for v in np.minimum(1, c * 1.32)), 2, cv2.LINE_AA, 4)
            cv2.fillPoly(h, [q], float(.3 + .7 * k * hv + .1 * r.rand()), cv2.LINE_AA, 4)
        wrap_draw(img, d, x, y, L)


# ------------------------------------------------------------------ the layers: each returns colour (sRGB 0..1), height, roughness, normal strength
def t_flat():
    n = fbm(4, 4, 3, 4)
    return fill("#ffffff") * (1 + n * .03)[..., None], n * .02, .75 + n * .05, .2


def _grain(u, v, seed, f=7):
    """wood grain running along v: stretched rings, pores and a few knots"""
    k = np.zeros_like(u)
    r = np.random.RandomState(seed)
    uu = u + .02 * fbm(3, 2, seed, 3, u=u, v=v)
    for _ in range(3):
        cx, cy = r.rand(2)
        dx = (u - cx + .5) % 1 - .5
        dy = ((v - cy + .5) % 1 - .5) * .28
        d = np.sqrt(dx * dx + dy * dy)
        g = np.exp(-(d / .035) ** 2)
        k = np.maximum(k, np.exp(-(d / .012) ** 2))
        uu = uu + np.sign(dx) * g * .03
    rings = .5 + .5 * np.sin(2 * np.pi * (uu * f + 1.1 * fbm(2, 1, seed + 3, 3, u=uu, v=v)) * 2)
    fine = fbm(64, 3, seed + 9, 3, u=uu, v=v)
    pores = sstep(.35, .75, perlin(150, 7, seed + 21, uu, v))
    return rings, fine, pores, k


def t_planks():
    n = 4
    u = xx * n
    i = np.floor(u).astype(int) % n
    fu = u - np.floor(u)
    r = np.random.RandomState(5)
    off = r.rand(n).astype(np.float32)[i]
    vv = yy + off
    seg = np.floor(vv * 1).astype(int)
    fv = vv - np.floor(vv)
    rings, fine, pores, k = _grain((xx + off * .37) % 1, (yy + off) % 1, 11, 9)
    tone = per_id(i, 8, .78, 1.08)
    val = .62 + .2 * rings + .2 * fine - .2 * pores
    col = ramp(val, [(0, "#8d7c68"), (.45, "#c2ad93"), (.75, "#dccab0"), (1, "#efe2cc")]) * tone[..., None]
    col = lay(col, "#5e4a38", k * .85)
    e = np.minimum(fu, 1 - fu)
    ev = np.minimum(fv, 1 - fv) * n * .9
    gap = np.minimum(e, ev)
    edge = sstep(.0, .055, gap)
    nail = np.zeros_like(xx)
    for a in (.22, .78):
        for b in (.03, .97):
            nail = np.maximum(nail, 1 - sstep(.018, .03, np.hypot(fu - a, (fv - b) * n)))
    h = edge * (.75 + .06 * rings + .1 * fine - .1 * pores + per_id(i, 9, -.05, .05)) - nail * .12
    col = lay(col, "#2c2119", (1 - sstep(.012, .05, gap)) * .92)
    col = lay(col, "#4a4a4f", nail * .8)
    return cavity(col, h, 8, .9), h, .78 - .1 * rings + .1 * (1 - edge), 1.5


def t_grain():
    rings, fine, pores, k = _grain(xx, yy, 31, 6)
    crack = sstep(.62, .8, perlin(26, 2, 77, *warp(.02, 4, 6))) * .8
    val = .58 + .24 * rings + .24 * fine - .2 * pores
    col = ramp(val, [(0, "#86735d"), (.45, "#bda78c"), (.75, "#d9c6ab"), (1, "#efe1ca")])
    col = lay(lay(col, "#553f2d", k * .9), "#3b2b20", crack * .7)
    h = .7 + .1 * rings + .14 * fine - .14 * pores - crack * .4
    return cavity(col, h, 6, .8), h, .8 - .1 * rings, 1.3


def t_bark():
    """long vertical plates like an old oak, with lichen specks"""
    u, v = warp(.03, 4, 12, 4)
    f1, f2, i = worley(144, 21, u, v, sx=4, sy=1)
    g1, g2, j = worley(400, 22, u, v, sx=4, sy=1)
    ridge = sstep(.0, .3, f2 - f1) * (.8 + .2 * sstep(0, .25, g2 - g1))
    fib = fbm(44, 5, 33, 4, u=u, v=v)
    h = ridge * (.62 + per_id(i, 3, -.1, .16)) + fib * .26 + fbm(8, 5, 4, 4) * .14
    col = ramp(h, [(0, "#4a3b31"), (.28, "#7d6a59"), (.58, "#ab9883"), (1, "#d8c8b1")])
    lich = sstep(.25, .6, fbm(7, 7, 55, 5)) * sstep(.4, .7, h)
    col = lay(col, "#b9c7a4", lich * .45)
    return cavity(col, h, 8, .9), h, .92 - .1 * h, 2.4


def t_barkc():
    """cherry bark: satin, with thin horizontal breathing marks"""
    u, v = warp(.012, 5, 41)
    band = fbm(3, 26, 42, 4, u=u, v=v)
    len_ = sstep(.3, .62, perlin(9, 70, 43, u, v)) * sstep(-.15, .3, perlin(5, 11, 44, u, v))
    fib = fbm(6, 60, 46, 3, u=u, v=v)
    h = .55 + .18 * band + .2 * len_ + .1 * fib
    col = ramp(.5 + band * .7 + fib * .2, [(0, "#66473f"), (.45, "#94706380"[:7]), (.8, "#b39184"), (1, "#cfb3a3")])
    col = lay(col, "#d9bfae", len_ * .55)
    return cavity(col, h, 5, .9), h, .62 + .22 * len_, 1.5


def t_palm():
    n = 9
    v = yy * n + .16 * fbm(6, 3, 61, 4)
    f = v - np.floor(v)
    ring = sstep(0, .16, f) * (1 - .5 * sstep(.55, 1, f))
    fib = fbm(60, 9, 62, 3)
    h = .25 + ring * .6 + fib * .16
    col = ramp(h, [(0, "#4b3b2e"), (.4, "#8c7760"), (.8, "#c0aa8e"), (1, "#dac8ad")])
    return cavity(col, h, 8, 1.0), h, .9 - .05 * h, 2.0


def t_masonry():
    rows, r = 6, np.random.RandomState(71)
    u, v = warp(.008, 7, 71)
    R = np.floor(v * rows).astype(int) % rows
    fv = v * rows - np.floor(v * rows)
    ids, gap = np.zeros((S, S), int), np.zeros((S, S), np.float32)
    for q in range(rows):
        k = r.randint(3, 5)
        w = .7 + r.rand(k) * .7
        e = np.concatenate([[0], np.cumsum(w / w.sum())]) + r.rand() * .3
        for j in range(k):
            fu = (u - e[j]) % 1
            wj = e[j + 1] - e[j]
            m = (R == q) & (fu < wj)
            ids[m] = q * 8 + j
            gap[m] = np.minimum(np.minimum(fu, wj - fu) * rows, np.minimum(fv, 1 - fv))[m]
    st = sstep(.035, .16, gap + .03 * fbm(16, 16, 72, 3))
    rough = fbm(12, 12, 73, 5)
    h = st * (.72 + per_id(ids, 74, -.12, .12) + rough * .16)
    col = fill("#c9c2b6") * per_id(ids, 75, .76, 1.1)[..., None]
    col = lay(col, "#b9a68c", per_id(ids, 76) * .5) * (1 + rough * .22)[..., None]
    col = lay(col, "#7a7264", (1 - st) * .85)
    return cavity(col, h, 8, 1.0), h, .9 - .06 * h, 2.4


def t_rock():
    """cliff stone: chiselled faces at two scales, tilted strata, a few real fractures"""
    u, v = warp(.05, 3, 81, 5)
    a, ea, i = facets(25, 82, u, v, 1.0, 1.7)
    b, eb, j = facets(196, 83, *warp(.03, 6, 84, 4), .8, 1.4)
    strata = .5 + .5 * np.sin(2 * np.pi * (yy * 7 + .9 * fbm(3, 3, 85, 5)))
    n = fbm(5, 5, 86, 7, .55)
    frac = np.exp(-(np.abs(fbm(3, 3, 89, 6, .5)) / .018) ** 2)
    h = np.clip(.5 + a * .34 + b * .15 + strata * .1 + n * .32, 0, 1.1) - frac * .1
    col = ramp(.44 + n * .5 + a * .16 + per_id(i, 88, -.1, .1) + per_id(j, 87, -.06, .06), [(0, "#77736f"), (.35, "#9c968e"), (.65, "#bbb3a7"), (1, "#ddd5c7")])
    col = lay(col, "#6d6861", frac * .22 * sstep(-.1, .3, n))
    col = lay(col, "#e4dccd", (1 - sstep(.0, .07, ea)) * sstep(.45, .7, h) * .5)
    return cavity(col, h, 9, 1.0), h, .9 - .08 * h, 2.8


def t_sandstone():
    s = yy * 11 + .55 * fbm(2, 3, 91, 5)
    band = perlin(1, 11, 92, xx, (s / 11) % 1)
    fine = .5 + .5 * np.sin(2 * np.pi * s * 3)
    n = fbm(8, 8, 93, 5)
    pit = sstep(.5, .75, fbm(12, 16, 94, 4))
    h = .55 + band * .3 + fine * .1 + n * .16 - pit * .25
    col = ramp(.5 + band * .5 + n * .25, [(0, "#b98a63"), (.4, "#d8ac80"), (.7, "#ecc79b"), (1, "#f7dfbb")])
    col = lay(col, "#9c6b48", pit * .5)
    return cavity(col, h, 9, .9), h, .93 - .05 * h, 2.2


def t_shingle():
    rows, cols = 6, 6
    best, tone, col = np.full((S, S), .1, np.float32), np.zeros((S, S), np.float32), fill("#6f6a62").copy()
    r = np.random.RandomState(101)
    # upper rows lie over the lower ones: paint from the bottom of the roof up to the ridge
    for q in range(rows + 1, -2, -1):
        o = .5 * (q % 2)
        for c in range(-1, cols + 1):
            w = np.random.RandomState((q % rows) * 31 + (c % cols) + 7)
            jx, tn, ln = (w.rand() - .5) * .08, w.rand(), 1.45 + w.rand() * .12
            fu = xx * cols - (c + o + jx)
            fv = yy * rows - q
            half = .492
            cx = np.abs(fu - .5)
            tip = ln - .42 + np.sqrt(np.clip(half ** 2 - cx ** 2, 0, None)) * .9
            m = (cx < half) & (fv > 0) & (fv < tip)
            hh = .35 + .5 * (fv / ln) - .8 * np.maximum(cx - .36, 0)
            best = np.where(m, hh, best)
            tone = np.where(m, tn, tone)
            edge = np.where(m, np.minimum(half - cx, tip - fv), 0)
            shade = np.where(fv < .55, .55 + .45 * np.clip(fv / .55, 0, 1), 1)
            v = (.78 + .34 * tn) * shade * (.72 + .28 * sstep(0, .07, edge))
            col = np.where(m[..., None], np.stack([v * (1 + .05 * tn), v, v * (.97 - .06 * tn)], -1), col)
    g = fbm(40, 10, 103, 4)
    h = np.clip(best, 0, 1) + g * .05
    return np.clip(col * (.88 + g[..., None] * .22), 0, 1), h, .82 - .1 * tone, 2.6


def t_thatch():
    img, h = fill("#7f6536").copy(), np.zeros((S, S), np.float32)
    strokes(img, h, 7000, 70, 190, 2.6, [rgb("#d3b26a"), rgb("#c39d56"), rgb("#e4c984"), rgb("#a9854a")], 111, ang=math.pi / 2, curve=.1)
    row = yy * 3 - np.floor(yy * 3)
    img = img * (.72 + .28 * sstep(0, .3, row))[..., None]
    return cavity(img, h, 5, .6), h + row * .3, np.full((S, S), .95, np.float32), 1.6


def t_plaster():
    n, m = fbm(5, 5, 121, 6), fbm(26, 18, 122, 4)
    tro = sstep(.2, .7, perlin(9, 22, 123, *warp(.08, 3, 124)))
    h = .5 + n * .22 + m * .1 + tro * .1
    col = fill("#f3ebdd") * (1 + n * .13 + m * .05)[..., None]
    col = lay(col, "#dac9ae", sstep(.18, .6, n) * .35)
    return cavity(col, h, 8, .5), h, .92 - .04 * h, 1.0


def t_moss():
    f1, f2, i = worley(900, 131, *warp(.02, 9, 132))
    g1, _, _ = worley(5000, 133)
    big = fbm(5, 5, 134, 5)
    h = (1 - np.clip(f1, 0, 1)) * .55 + (1 - np.clip(g1, 0, 1)) * .25 + big * .4
    col = ramp(.42 + h * .55 + per_id(i, 135, -.12, .12), [(0, "#26401f"), (.35, "#46702b"), (.65, "#76a03c"), (1, "#b7cf6a")])
    return cavity(col, h, 5, .9), h, np.full((S, S), .97, np.float32), 2.0


def t_cobble():
    u, v = warp(.012, 6, 141)
    f1, f2, i = worley(49, 142, u, v, jitter=.62)
    e = f2 - f1
    st = sstep(.05, .3, e)
    dome = np.sqrt(np.clip(st, 0, 1))
    n = fbm(12, 12, 143, 5)
    h = dome * (.7 + per_id(i, 144, -.1, .1)) + n * .1
    base = ramp(per_id(i, 145), [(0, "#a89f92"), (.35, "#c2b7a5"), (.7, "#d9cdb8"), (1, "#b8b3ab")]) * (.92 + n * .3)[..., None]
    grit = ramp(.5 + fbm(40, 40, 146, 3) * .7, [(0, "#6b5f49"), (.5, "#8a7b5e"), (1, "#a59571")])
    grit = lay(grit, "#6f8a45", sstep(.05, .45, fbm(6, 6, 147, 4)) * .8)
    m = sstep(.05, .13, e)[..., None]
    return cavity(grit + (base - grit) * m, h, 9, .8), h, .86 - .14 * st, 2.4


def t_fabric():
    a, b = np.sin(2 * np.pi * xx * 64), np.sin(2 * np.pi * yy * 64)
    w = np.where((np.floor(xx * 64) + np.floor(yy * 64)) % 2 > 0, np.abs(a), np.abs(b))
    fold = fbm(3, 2, 151, 3)
    h = w * .4 + fold * .3
    return fill("#f4f0ea") * (.86 + w * .14 + fold * .08)[..., None], h, np.full((S, S), .95, np.float32), .8


def t_metal():
    f1, _, i = worley(400, 161, *warp(.01, 8, 162))
    n = fbm(30, 5, 163, 3)
    h = np.clip(f1, 0, 1) * .5 + n * .1
    col = fill("#c9c9cc") * (.88 + h * .2 + n * .14)[..., None]
    col = lay(col, "#8c6a4f", sstep(.35, .7, fbm(5, 5, 164, 5)) * .28)
    return col, h, .42 + n * .14, 1.0


def t_ice():
    f1, f2, i = worley(16, 171, *warp(.06, 4, 172, 4))
    g1, g2, _ = worley(90, 173, *warp(.04, 6, 174, 4))
    crack = np.exp(-((f2 - f1) / .018) ** 2) + .55 * np.exp(-((g2 - g1) / .02) ** 2) * sstep(-.1, .4, fbm(4, 4, 175, 3))
    n = fbm(5, 5, 176, 6)
    col = ramp(.5 + n * .75 + per_id(i, 177, -.08, .08), [(0, "#6fb2d6"), (.45, "#a7d8ea"), (.8, "#d3eff6"), (1, "#f4fcff")])
    col = lay(col, "#ffffff", np.clip(crack, 0, 1) * .75)
    h = .5 + n * .15 - crack * .1
    return col, h, .16 + np.clip(crack, 0, 1) * .3 + (n + .4) * .16, .8


def t_grass():
    img, h = fill("#4f8a35").copy(), np.zeros((S, S), np.float32)
    strokes(img, h, 15000, 16, 46, 2.3, [rgb("#6fae45"), rgb("#85c152"), rgb("#5b9a3c"), rgb("#9bd062"), rgb("#7ab84a")], 181)
    n = fbm(4, 4, 182, 5)
    img = img * (1 + n * .22)[..., None]
    img = lay(img, "#b4d56a", sstep(.25, .7, fbm(5, 5, 183, 4)) * .3)
    return cavity(img, h, 4, .5), h, np.full((S, S), .95, np.float32), 1.5


def t_forest():
    img, h = fill("#2f4a23").copy(), np.zeros((S, S), np.float32)
    strokes(img, h, 9000, 12, 34, 2.4, [rgb("#4c7a30"), rgb("#5f9139"), rgb("#3d682b"), rgb("#7aa546")], 191)
    leaves(img, h, 420, 22, 44, [rgb("#7d5b34"), rgb("#94703d"), rgb("#6a7a35"), rgb("#a58448")], 192)
    m = sstep(-.05, .4, fbm(5, 5, 193, 5))
    mc, mh, _, _ = t_moss()
    img = img + (mc * .92 - img) * (m * .75)[..., None]
    h = mix(h, mh, m * .75)
    return cavity(img * (1 + fbm(4, 4, 194, 4) * .2)[..., None], h, 5, .5), h, np.full((S, S), .95, np.float32), 1.8


def t_autumn():
    img, h = fill("#7a5a34").copy() * (1 + fbm(8, 8, 201, 5) * .3)[..., None], np.zeros((S, S), np.float32)
    img = img.astype(np.float32).copy()
    strokes(img, h, 7000, 14, 40, 2.2, [rgb("#8f8f42"), rgb("#b0a24c"), rgb("#7d7038"), rgb("#a98d43")], 202)
    leaves(img, h, 620, 26, 54, [rgb("#cf7a35"), rgb("#dc9a45"), rgb("#bd5a34"), rgb("#e6b95a"), rgb("#a8683a"), rgb("#ac4a34")], 203, ("maple", "oval", "maple"))
    return cavity(img, h, 5, .5), h, np.full((S, S), .93, np.float32), 1.7


def t_snow():
    n, m = fbm(4, 4, 211, 6), fbm(24, 24, 212, 4)
    u, v = warp(.05, 3, 213)
    wind = fbm(5, 17, 214, 4, u=u, v=v)
    h = .5 + n * .3 + wind * .18 + m * .05
    col = ramp(.55 + n * .45 + wind * .3, [(0, "#b9d0ea"), (.4, "#dbe8f6"), (.7, "#f1f6fc"), (1, "#ffffff")])
    r = np.random.RandomState(215).rand(S, S)
    return np.clip(col + (r > .9975)[..., None] * .12, 0, 1), h, .62 + m * .12 - blur((r > .9975).astype(np.float32), 1) * 1.6, 1.1


def t_sand():
    u, v = warp(.045, 3, 221, 4)
    w = 13
    p = (v * w + .42 * fbm(4, 4, 222, 3)) % 1
    rip = np.where(p < .68, p / .68, (1 - p) / .32)
    rip = blur(rip.astype(np.float32), 5) * (.72 + .28 * sstep(-.4, .3, fbm(3, 3, 223, 4)))
    g = np.random.RandomState(224).rand(S, S).astype(np.float32)
    g = blur(g, .8)
    n = fbm(5, 5, 225, 5)
    h = rip * .8 + n * .12 + (g - .5) * .16
    col = ramp(.3 + rip * .42 + n * .22 + (g - .5) * .6, [(0, "#c8935a"), (.35, "#e2b679"), (.65, "#f2d099"), (1, "#fdeabf")])
    return col, h, .95 - rip * .05, 1.7


def t_glowsoil():
    img, h = fill("#1f2f46").copy(), np.zeros((S, S), np.float32)
    strokes(img, h, 9000, 12, 36, 2.4, [rgb("#2f6b6f"), rgb("#3a5a86"), rgb("#4b4b8c"), rgb("#2a7f78"), rgb("#5a4a8f")], 231)
    f1, _, i = worley(500, 232)
    r = per_id(i, 233)
    dot = (1 - sstep(.05, .26, f1)) * (r > .8)
    halo = np.exp(-(f1 / .5) ** 2) * (r > .8)
    img = lay(img, "#4fd9c4", halo * .35)
    img = lay(img, "#c4fff0", dot * .9)
    h = np.maximum(h, dot)
    return cavity(img * (1 + fbm(4, 4, 234, 5) * .3)[..., None], h, 5, .5), h, np.full((S, S), .9, np.float32), 1.6


def t_dirt():
    n, m = fbm(6, 6, 241, 6), fbm(30, 30, 242, 4)
    f1, f2, i = worley(380, 243, *warp(.02, 8, 244))
    peb = (1 - sstep(.2, .46, f1)) * (per_id(i, 245) > .55)
    h = .4 + n * .22 + m * .1 + peb * .4 * np.sqrt(np.clip(1 - f1 * 1.8, 0, 1))
    col = ramp(.5 + n * .5 + m * .24, [(0, "#8a6a47"), (.4, "#ad8a5f"), (.7, "#c8a87b"), (1, "#dfc69c")])
    col = lay(col, ramp(per_id(i, 246), [(0, "#a79c8c"), (.5, "#c9beab"), (1, "#8f8577")]), peb)
    return cavity(col, h, 7, .8), h, .94 - peb * .15, 1.8


LAYERS = [("flat", t_flat), ("planks", t_planks), ("grain", t_grain), ("bark", t_bark), ("barkc", t_barkc), ("palm", t_palm),
          ("masonry", t_masonry), ("rock", t_rock), ("sandstone", t_sandstone), ("shingle", t_shingle), ("thatch", t_thatch), ("plaster", t_plaster),
          ("moss", t_moss), ("cobble", t_cobble), ("fabric", t_fabric), ("metal", t_metal), ("ice", t_ice), ("grass", t_grass),
          ("forest", t_forest), ("autumn", t_autumn), ("snow", t_snow), ("sand", t_sand), ("glowsoil", t_glowsoil), ("dirt", t_dirt)]
COLS = 4
LIFT = {"bark": (.62, 1.3), "barkc": (.7, 1.22), "palm": (.8, 1.1), "rock": (.85, 1.12), "masonry": (.9, 1.05)}


def build(only=None):
    rows = -(-len(LAYERS) // COLS)
    A, N = np.zeros((rows * T, COLS * T, 3), np.uint8), np.zeros((rows * T, COLS * T, 3), np.uint8)
    for k, (name, fn) in enumerate(LAYERS):
        if only and name not in only: continue
        col, h, ro, st = fn()
        if name in LIFT: q, g = LIFT[name]; m = np.asarray(col).mean((0, 1)); col = np.clip((m + (col - m) * q) * g, 0, 1)     # softer contrast, lighter overall
        h = np.asarray(h, np.float32)
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * S / 512 * 16 * st / 4
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * S / 512 * 16 * st / 4
        nx, ny, nz = -dx, dy, np.ones_like(h)     # +y points up the texture (v axis flipped like OpenGL)
        L = np.sqrt(nx * nx + ny * ny + nz * nz)
        nrm = np.stack([nx / L * .5 + .5, ny / L * .5 + .5, np.clip(ro, .04, 1)], -1)
        f = lambda a: (np.clip(cv2.resize(a.astype(np.float32), (T, T), interpolation=cv2.INTER_AREA), 0, 1) * 255 + .5).astype(np.uint8)
        y, x = k // COLS * T, k % COLS * T
        A[y:y + T, x:x + T], N[y:y + T, x:x + T] = f(col), f(nrm)
        print(f"{k:2d} {name:10s} mean {A[y:y+T, x:x+T].mean((0,1)).round()}", flush=True)
    return A, N


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    A, N = build(set(sys.argv[1:]) or None)
    Image.fromarray(A).save(os.path.join(OUT, "tex_color.webp"), quality=86, method=6)
    Image.fromarray(N).save(os.path.join(OUT, "tex_normal.webp"), quality=90, method=6)
    json.dump({"cols": COLS, "size": T, "layers": [n for n, _ in LAYERS]}, open(os.path.join(OUT, "tex.json"), "w"))
    for f in ("tex_color.webp", "tex_normal.webp"): print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")
