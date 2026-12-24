"""Alpha-masked foliage atlas for Jagadeesan's World: every leaf, fern, vine, petal and blade is a vector shape drawn by code.
Run:  python3 tools/world/foliage.py            (needs cairocffi, numpy, opencv, pillow)"""
import os, json, math, random
import numpy as np, cv2, cairocffi as cairo
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "world")
W = 2048
TAU = math.tau
RECTS = {
    "cherryA": (0, 0, 512, 512), "cherryB": (512, 0, 512, 512), "broadA": (1024, 0, 512, 512), "broadB": (1536, 0, 512, 512),
    "mapleA": (0, 512, 512, 512), "mapleB": (512, 512, 512, 512), "pine": (1024, 512, 512, 512), "pineSnow": (1536, 512, 512, 512),
    "bush": (0, 1024, 512, 512), "dry": (512, 1024, 512, 512), "palm": (1024, 1024, 1024, 256), "fern": (1024, 1280, 1024, 256),
    "vine": (0, 1536, 256, 512), "willow": (256, 1536, 128, 512), "reed": (384, 1536, 128, 512), "tropic": (512, 1536, 512, 256),
    "grass": (512, 1792, 256, 256), "wheat": (768, 1792, 256, 256),
    **{n: (1024 + i * 128, 1536, 128, 256) for i, n in enumerate(["daisy", "poppy", "tulip", "lavender", "bluebell", "buttercup", "cosmos", "glowbell"])},
    "lily": (1024, 1792, 256, 256), "clover": (1280, 1792, 256, 256),
    **{n: (1536 + i % 8 * 64, 1792 + i // 8 * 64, 64, 64) for i, n in enumerate(["petal", "leaf", "mapleleaf", "flake", "spark", "soft", "drop", "feather"])},
    **{n: (1536 + i * 128, 1856, 128, 128) for i, n in enumerate(["wingA", "wingB", "wingC", "birdwing"])},
}


def hexc(h, k=1.): h = h.lstrip("#"); return [min(1, int(h[i:i + 2], 16) / 255 * k) for i in (0, 2, 4)]
def mixc(a, b, t): return [x + (y - x) * t for x, y in zip(a, b)]


class Cell:
    """one atlas cell drawn at 2x, origin at bottom-centre, y up, unit = cell height"""
    def __init__(s, name, seed):
        s.x, s.y, s.w, s.h = RECTS[name]
        s.k = 2
        s.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, s.w * s.k, s.h * s.k)
        s.c = cairo.Context(s.surf)
        s.c.translate(s.w * s.k / 2, s.h * s.k)
        s.c.scale(s.h * s.k, -s.h * s.k)
        s.c.set_line_cap(cairo.LINE_CAP_ROUND); s.c.set_line_join(cairo.LINE_JOIN_ROUND)
        s.r = random.Random(seed)

    def line(s, pts, w0, w1, col):
        c = s.c
        c.set_source_rgb(*col)
        n = len(pts) - 1
        for i in range(n):
            c.set_line_width(w0 + (w1 - w0) * i / max(1, n - 1)); c.move_to(*pts[i]); c.line_to(*pts[i + 1]); c.stroke()

    def leaf(s, x, y, a, L, wd, col, kind="oval", vein=True, fold=.16, shadow=.35):
        """a leaf from its stem at (x, y) pointing along angle a. Two halves get slightly different light, like a real fold."""
        c = s.c
        def outline(ofs=0):
            c.new_path(); c.move_to(0, 0)
            if kind == "oval": c.curve_to(L * .2, wd * .62, L * .62, wd * .62, L, 0); c.curve_to(L * .62, -wd * .62, L * .2, -wd * .62, 0, 0)
            elif kind == "long": c.curve_to(L * .16, wd * .6, L * .8, wd * .34, L, 0); c.curve_to(L * .8, -wd * .34, L * .16, -wd * .6, 0, 0)
            elif kind == "heart": c.curve_to(-L * .16, wd * .6, L * .5, wd * .8, L, 0); c.curve_to(L * .5, -wd * .8, -L * .16, -wd * .6, 0, 0)
            elif kind == "petal": c.curve_to(L * .2, wd * .6, L * .9, wd * .72, L * .98, wd * .16); c.line_to(L * .86, 0); c.line_to(L * .98, -wd * .16); c.curve_to(L * .9, -wd * .72, L * .2, -wd * .6, 0, 0)
            elif kind == "maple":
                P = [(0, 0), (.2, .09), (.08, .4), (.22, .36), (.34, .28), (.4, .5), (.47, .62), (.52, .44), (.6, .28), (.74, .36), (.84, .33), (.76, .14), (1, 0)]
                for px, py in P[1:]: c.line_to(px * L, py * wd)
                for px, py in P[-2::-1]: c.line_to(px * L, -py * wd)
            c.close_path()
        if shadow:
            c.save(); c.translate(x + L * .02, y - L * .07); c.rotate(a); outline(); c.set_source_rgba(.02, .05, .02, shadow); c.fill(); c.restore()
        c.save(); c.translate(x, y); c.rotate(a)
        up = math.cos(a) > 0
        for sd in (1, -1):
            c.save(); outline(); c.clip(); c.rectangle(-L, 0 if sd > 0 else -L * 2, L * 3, L * 2)
            k = 1 + fold * (1 if (sd > 0) == up else -1)
            g = cairo.LinearGradient(0, 0, L, 0)
            g.add_color_stop_rgb(0, *[min(1, v * k * .74) for v in col]); g.add_color_stop_rgb(.55, *[min(1, v * k) for v in col]); g.add_color_stop_rgb(1, *[min(1, v * k * 1.16) for v in col])
            c.set_source(g); c.fill(); c.restore()
        if vein:
            v = [min(1, q * 1.3 + .05) for q in col]
            c.set_source_rgba(*v, .75); c.set_line_width(L * .02); c.move_to(L * .04, 0); c.line_to(L * .93, 0); c.stroke()
            c.set_source_rgba(*v, .4); c.set_line_width(L * .012)
            for t in (.26, .44, .62):
                for sd in (1, -1): c.move_to(L * t, 0); c.line_to(L * (t + .17), sd * wd * .24); c.stroke()
        c.restore()

    def blossom(s, x, y, R, col, core="#d8577f", squash=1., turn=0.):
        c = s.c
        c.save(); c.translate(x, y); c.rotate(turn); c.scale(1, squash)
        c.arc(R * .06, -R * .1, R * .92, 0, TAU); c.set_source_rgba(.35, .08, .18, .3); c.fill()
        for i in range(5):
            a = i / 5 * TAU
            c.save(); c.rotate(a); c.new_path(); c.move_to(0, 0)
            c.curve_to(R * .25, R * .5, R * .85, R * .52, R, R * .13); c.line_to(R * .86, 0); c.line_to(R, -R * .13); c.curve_to(R * .85, -R * .52, R * .25, -R * .5, 0, 0)
            g = cairo.RadialGradient(0, 0, 0, 0, 0, R)
            g.add_color_stop_rgb(0, *mixc(col, hexc(core), .55)); g.add_color_stop_rgb(.42, *col); g.add_color_stop_rgb(1, *mixc(col, [1, 1, 1], .4))
            c.set_source(g); c.fill_preserve(); c.set_source_rgba(*mixc(col, hexc(core), .5), .5); c.set_line_width(R * .035); c.stroke(); c.restore()
        c.set_source_rgb(*hexc(core)); c.arc(0, 0, R * .13, 0, TAU); c.fill()
        c.set_line_width(R * .035)
        for i in range(9):
            a = i / 9 * TAU + .2; c.set_source_rgb(*hexc("#ffe9a8")); c.move_to(math.cos(a) * R * .1, math.sin(a) * R * .1); c.line_to(math.cos(a) * R * .32, math.sin(a) * R * .32); c.stroke()
            c.set_source_rgb(*hexc("#f2b33d")); c.arc(math.cos(a) * R * .34, math.sin(a) * R * .34, R * .045, 0, TAU); c.fill()
        c.restore()

    def done(s, sheet):
        a = np.ndarray((s.h * s.k, s.w * s.k, 4), np.uint8, s.surf.get_data()).astype(np.float32) / 255
        a = cv2.resize(a, (s.w, s.h), interpolation=cv2.INTER_AREA)
        sheet[s.y:s.y + s.h, s.x:s.x + s.w] = a[..., [2, 1, 0, 3]]      # premultiplied RGBA


def scatter_cluster(s, n, rad, fn, cy=.5):
    """back to front: outer and lower things first and darker, inner top things last and brighter"""
    P = []
    for i in range(n):
        a, d = s.r.random() * TAU, math.sqrt(s.r.random()) * rad
        P.append((math.cos(a) * d, cy + math.sin(a) * d * .95, a, d))
    P.sort(key=lambda p: -p[3] + s.r.random() * rad * .9)
    for i, (x, y, a, d) in enumerate(P): fn(x, y, a, d, i / n)


def twigs(s, col, n=9, L=.4, cy=.5, w=.012):
    for i in range(n):
        a = i / n * TAU + s.r.random() * .5
        pts = [(0, cy)]
        for k in range(1, 6): b = a + math.sin(k * 1.3 + i) * .22; pts.append((pts[-1][0] + math.cos(b) * L / 5, pts[-1][1] + math.sin(b) * L / 5))
        s.line(pts, w, w * .35, col)


def cherry(name, seed, cols, n=92):
    s = Cell(name, seed)
    twigs(s, hexc("#5d3b36"))
    def f(x, y, a, d, t):
        r = s.r
        if r.random() < .13: s.leaf(x, y, a + r.uniform(-.8, .8), .11, .05, hexc(r.choice(["#a7c35a", "#c98a5a", "#8fb255"]), .8 + t * .3))
        s.blossom(x, y, r.uniform(.05, .075), hexc(r.choice(cols), .8 + .22 * t), squash=r.uniform(.6, 1), turn=r.random() * TAU)
    scatter_cluster(s, n, .42, f)
    return s


def leafy(name, seed, cols, kind="oval", n=120, L=(.11, .17), ratio=.52, twig="#4d3a28", rad=.4):
    s = Cell(name, seed)
    twigs(s, hexc(twig))
    def f(x, y, a, d, t):
        r = s.r
        l, b = r.uniform(*L), a + r.uniform(-.95, .95)
        s.leaf(x - math.cos(b) * l * .55, y - math.sin(b) * l * .55, b, l, l * ratio * r.uniform(.85, 1.15), hexc(r.choice(cols), .6 + .5 * t + r.uniform(-.06, .06)), kind)
    scatter_cluster(s, n, rad, f)
    return s


def pine(name, seed, snow):
    """flat spray: a main twig with side twigs, each lined with needles"""
    s = Cell(name, seed)
    r = s.r
    cols = ["#2f6b45", "#3a7d4e", "#285c3c", "#4a8f5a"]
    def needles(p0, p1, L, k):
        n = int(math.dist(p0, p1) / .0062)
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        for i in range(n):
            t = i / n
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            for sd in (1, -1):
                b, l = a + sd * r.uniform(.45, .85), L * (1 - t * .45) * r.uniform(.8, 1.1)
                c = hexc(r.choice(cols), k * r.uniform(.8, 1.2))
                s.line([(x, y), (x + math.cos(b) * l * .5, y + math.sin(b) * l * .5), (x + math.cos(b + .06 * sd) * l, y + math.sin(b) * l)], .0062, .0032, c)
        s.line([p0, p1], .008, .004, hexc("#5a4130"))
    B = []
    for i in range(9):
        t = .06 + i * .1
        for sd in (1, -1):
            l = (.42 - t * .3) * r.uniform(.88, 1.08)
            a = math.pi / 2 - sd * r.uniform(.85, 1.1)
            B.append(((0, t), (math.cos(a) * l, t + math.sin(a) * l), .62 + .5 * t))
    for b in B: needles(b[0], b[1], .074, b[2])
    needles((0, .02), (0, .95), .07, 1.05)
    if snow:
        c = s.c
        for b in B + [((0, .05), (0, .95), 1)]:
            for i in range(11):
                t = r.uniform(.12, .98)
                x, y = b[0][0] + (b[1][0] - b[0][0]) * t, b[0][1] + (b[1][1] - b[0][1]) * t
                R = r.uniform(.012, .03) * (1.25 - t * .5)
                g = cairo.RadialGradient(x - R * .2, y + R * .4, 0, x, y, R)
                g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, .78, .87, .97)
                c.save(); c.translate(x, y); c.scale(1.5, .8); c.translate(-x, -y); c.set_source(g); c.arc(x, y, R, 0, TAU); c.fill(); c.restore()
    return s


def frond(name, seed, cols, n, wid, kind="long", rib="#8a9a4a", droop=.12, gap=.0, tipw=.25):
    """long leaf along +x: base at the left edge, tip at the right"""
    s = Cell(name, seed)
    r, asp = s.r, s.w / s.h
    X = lambda t: -asp / 2 + .02 + t * (asp - .06)
    Y = lambda t: .5
    order = sorted(range(n), key=lambda i: r.random())
    for i in order:
        t = .05 + .93 * i / n
        env = math.sin(math.pi * min(1, t * .9 + .16)) ** .7 * (1 - tipw * t)
        for sd in (1, -1):
            l = wid * env * r.uniform(.9, 1.08)
            a = sd * (1.25 - .85 * t + r.uniform(-.07, .07))
            s.leaf(X(t), Y(t), a, l, l * (.2 if kind == "long" else .42) * (1 - gap), hexc(r.choice(cols), r.uniform(.78, 1.12)), kind, vein=kind != "long", shadow=.25)
    s.line([(X(0), .5), (X(.4), .5), (X(.75), .5), (X(.965), .5)], .022, .006, hexc(rib))
    return s


def vine():
    s = Cell("vine", 71)
    r = s.r
    for st in range(3):
        x0 = (st - 1) * .13
        pts = [(x0 + math.sin(k * .7 + st * 2) * .035, .995 - k * .0495) for k in range(20 - st * 2)]
        s.line(pts, .008, .004, hexc("#4c5a2c"))
        for k, (x, y) in enumerate(pts[1:]):
            for sd in (1, -1):
                l = r.uniform(.055, .09) * (1 - k / 34)
                s.leaf(x, y, -math.pi / 2 + sd * r.uniform(.5, 1.25), l, l * .85, hexc(r.choice(["#5b9440", "#74ae4c", "#4a7f38", "#8cc05a"]), r.uniform(.72, 1.12)), "heart")
        if st != 1:
            for k in range(3): x, y = r.choice(pts[3:]); s.blossom(x + r.uniform(-.03, .03), y, .032, hexc("#f7f0ff"), "#b58be0")
    return s


def willow():
    s = Cell("willow", 81)
    r = s.r
    for st in range(3):
        x0 = (st - 1) * .068
        pts = [(x0 + math.sin(k * .5 + st) * .012, .998 - k * .0415) for k in range(24 - (st % 2) * 3)]
        s.line(pts, .005, .002, hexc("#9fd8c8"))
        for k, (x, y) in enumerate(pts[1:]):
            for sd in (1, -1):
                l = r.uniform(.04, .062)
                s.leaf(x, y, -math.pi / 2 + sd * r.uniform(.3, .75), l, l * .34, mixc(hexc("#4fb7a6"), hexc("#d9fff0"), (k / 24) ** 1.6 * .9 + r.uniform(-.1, .1)), "long", vein=False, shadow=0)
    return s


def blades(name, seed, n, cols, hgt, wid, spread, heads=None):
    s = Cell(name, seed)
    r, c = s.r, s.c
    for i in range(n):
        t = i / n
        x0 = r.gauss(0, spread * .33)
        H, lean = hgt * r.uniform(.55, 1) * (.8 + .2 * t), (x0 * 1.1 + r.uniform(-.16, .16))
        w = wid * r.uniform(.8, 1.2)
        tip = (max(-.485, min(.485, x0 + lean)), H * .985)
        mid = (x0 + lean * .32, H * .55)
        g = cairo.LinearGradient(0, 0, 0, H)
        col = hexc(r.choice(cols), .68 + .42 * t)
        g.add_color_stop_rgb(0, *[v * .5 for v in col]); g.add_color_stop_rgb(.4, *col); g.add_color_stop_rgb(1, *[min(1, v * 1.25 + .03) for v in col])
        c.move_to(x0 - w, 0); c.curve_to(x0 - w * .9, H * .3, mid[0] - w * .7, mid[1], *tip); c.curve_to(mid[0] + w * .7, mid[1], x0 + w * .9, H * .3, x0 + w, 0); c.close_path()
        c.set_source(g); c.fill()
        if heads and r.random() < .5:
            for k in range(10):
                y = H * (.985 - k * .024); x = tip[0] - lean * k * .017
                for sd in (1, -1): s.leaf(x, y, math.pi / 2 + sd * .6, .036, .017, hexc(r.choice(heads), r.uniform(.85, 1.1)), "oval", vein=False, shadow=0)
    return s


def flower(name, seed):
    s = Cell(name, seed)
    r, c = s.r, s.c
    G = ["#5e9a45", "#77b355", "#4c8339"]
    def stem(x0, x1, y1, w=.009, leaves=3):
        pts = [(x0 + (x1 - x0) * (k / 8) ** 1.5, y1 * k / 8) for k in range(9)]
        s.line(pts, w, w * .7, hexc("#5a8f42"))
        for k in range(leaves): x, y = pts[1 + k]; sd = 1 if k % 2 else -1; s.leaf(x, y, math.pi / 2 + sd * r.uniform(.6, 1.05), r.uniform(.11, .16), .042, hexc(r.choice(G)), "long" if name in ("tulip", "lavender", "bluebell") else "oval")
        return pts
    def head(x, y, R, n, col, core, pw=.42, kind="petal", sq=.8):
        c.save(); c.translate(x, y); c.scale(1, sq); c.translate(-x, -y)
        for q in range(2):
            for i in range(n): a = (i + q * .5) / n * TAU + r.uniform(-.06, .06); s.leaf(x, y, a, R * (1 - q * .12), R * pw, hexc(col, .86 + q * .18), kind, vein=False, fold=.08, shadow=.18)
        c.arc(x, y, R * .27, 0, TAU); g = cairo.RadialGradient(x - R * .05, y + R * .07, 0, x, y, R * .27); g.add_color_stop_rgb(0, *hexc(core, 1.25)); g.add_color_stop_rgb(1, *hexc(core, .75)); c.set_source(g); c.fill(); c.restore()
    P = {"daisy": ("#ffffff", "#f5b92e", 12, .3, "oval"), "poppy": ("#ee4a3a", "#2c1a22", 5, .95, "petal"), "buttercup": ("#ffd23c", "#e09a1c", 5, .9, "petal"), "cosmos": ("#f48bc0", "#f7c63e", 8, .55, "petal")}
    if name in P:
        col, core, n, pw, kind = P[name]
        for x0, x1, y1, R in [(-.06, -.13, .62, .1), (.07, .14, .72, .105), (0, .0, .87, .115)]: stem(x0, x1, y1); head(x1, y1, R, n, col, core, pw, kind)
    elif name == "tulip":
        for (x1, y1), col in zip([(-.13, .66), (.13, .74), (0, .86)], ["#ff9ab4", "#ffcf5a", "#f2566f"]):
            stem(x1 * .4, x1, y1)
            for a, k in [(.42, .8), (-.42, .82), (.18, .95), (-.18, .98), (0, 1.1)]: s.leaf(x1, y1 - .02, math.pi / 2 + a, .13, .085, hexc(col, k), "oval", vein=False, shadow=.12)
    elif name == "lavender":
        for x1, y1 in [(-.17, .7), (-.08, .86), (.02, .95), (.1, .84), (.18, .68)]:
            stem(x1 * .35, x1, y1, .006, 2)
            for k in range(15):
                y = y1 - k * .024
                for sd in (1, -1): s.leaf(x1 * (.62 + .38 * (y / y1) ** 1.5), y, math.pi / 2 + sd * r.uniform(.5, 1.0), .042, .024, hexc(r.choice(["#9b7be0", "#b79af0", "#7f5fd0"]), r.uniform(.85, 1.15)), "petal", vein=False, shadow=0)
    elif name == "bluebell":
        for x1, y1 in [(-.13, .72), (.12, .82), (0, .93)]:
            p = stem(x1 * .4, x1, y1, .007, 3)
            for k in range(6):
                x, y = x1 + (k % 2 - .5) * .07, y1 - .02 - k * .05
                for a in (-.35, .35, 0): s.leaf(x, y, -math.pi / 2 + a, .066, .042, hexc("#6f9df2", .82 + .1 * (a == 0) + r.uniform(0, .16)), "petal", vein=False, shadow=.1)
    elif name == "glowbell":
        for x1, y1 in [(-.14, .66), (.14, .76), (0, .9)]:
            stem(x1 * .4, x1, y1, .007, 2)
            for k in range(4):
                x, y = x1 + (k % 2 - .5) * .09, y1 - .02 - k * .075
                for a in (-.4, .4, 0): s.leaf(x, y, -math.pi / 2 + a, .085, .055, mixc(hexc("#4be3d0"), [1, 1, 1], .2 + .5 * (a == 0)), "petal", vein=False, shadow=0)
    return s


def misc(sheet):
    s = Cell("lily", 91); c = s.c                            # lily pad seen from above
    c.new_path(); c.move_to(0, .5); c.arc(0, .5, .47, .22, TAU - .22); c.close_path()
    g = cairo.RadialGradient(0, .5, 0, 0, .5, .47); g.add_color_stop_rgb(0, *hexc("#a9d66b")); g.add_color_stop_rgb(.7, *hexc("#5fa84a")); g.add_color_stop_rgb(1, *hexc("#3d7f3d")); c.set_source(g); c.fill()
    c.set_line_width(.006); c.set_source_rgba(*hexc("#d4f0a0"), .6)
    for i in range(15): a = .3 + i / 14 * (TAU - .6); c.move_to(0, .5); c.line_to(math.cos(a) * .43, .5 + math.sin(a) * .43); c.stroke()
    s.done(sheet)
    s = Cell("clover", 92)
    for i in range(60):
        x, y = s.r.uniform(-.42, .42), s.r.uniform(.06, .94)
        if math.hypot(x, y - .5) > .46: continue
        k = .7 + .5 * i / 60
        for q in range(3): s.leaf(x, y, q / 3 * TAU + i, .075, .075, hexc(s.r.choice(["#5da345", "#74b955", "#4a8f3c"]), k), "petal", vein=False)
    s.done(sheet)
    for n, col, kind, wd in [("petal", "#ffc4da", "petal", .62), ("leaf", "#7db84f", "oval", .5), ("mapleleaf", "#e58a35", "maple", .95), ("feather", "#ffffff", "long", .3)]:
        s = Cell(n, 5); s.leaf(0, .06, math.pi / 2, .88, wd, hexc(col), kind, shadow=0); s.done(sheet)
    for n, st in [("spark", [(0, 1), (.12, .9), (.4, .18), (1, 0)]), ("soft", [(0, .9), (.5, .35), (1, 0)]), ("drop", [(0, 1), (.55, .75), (1, 0)])]:
        s = Cell(n, 6); g = cairo.RadialGradient(0, .5, 0, 0, .5, .48)
        for o, a in st: g.add_color_stop_rgba(o, 1, 1, 1, a)
        s.c.set_source(g); s.c.arc(0, .5, .48, 0, TAU); s.c.fill(); s.done(sheet)
    s = Cell("flake", 7); c = s.c; c.set_source_rgb(1, 1, 1); c.set_line_width(.05)
    for i in range(6):
        c.save(); c.translate(0, .5); c.rotate(i / 6 * TAU); c.move_to(0, 0); c.line_to(0, .42); c.move_to(0, .24); c.line_to(.11, .35); c.move_to(0, .24); c.line_to(-.11, .35); c.stroke(); c.restore()
    s.done(sheet)
    for n, a, b, e in [("wingA", "#ff9d3c", "#ffd98a", "#3a1f1a"), ("wingB", "#5aa9ff", "#cdeaff", "#1d2550"), ("wingC", "#ff86c0", "#fff0fa", "#5a2348")]:
        s = Cell(n, 8); c = s.c                              # butterfly wing: body on the left edge
        for (x, y, L, w, an) in [(-.47, .4, .62, .46, -.5), (-.47, .46, .86, .6, .5)]:
            s.leaf(x, y, an, L, w, hexc(e), "heart", vein=False, fold=0, shadow=0); s.leaf(x + .02, y, an, L * .86, w * .76, hexc(a), "heart", vein=False, fold=.05, shadow=0); s.leaf(x + .03, y, an, L * .5, w * .4, hexc(b), "heart", vein=False, fold=0, shadow=0)
        for x, y, R in [(.12, .8, .028), (.18, .7, .024), (.02, .84, .02)]: c.set_source_rgb(1, 1, 1); c.arc(x, y, R, 0, TAU); c.fill()
        s.done(sheet)
    s = Cell("birdwing", 9)
    for i in range(9): s.leaf(-.46, .62, .28 - i * .135, .95 - i * .062, .16, hexc("#f4f6fa", 1 - i * .035), "long", vein=False, shadow=.2)
    s.done(sheet)


def main():
    sheet = np.zeros((W, W, 4), np.float32)
    P = ["#ffc9dd", "#ffb3cf", "#ffdce9", "#ff9fc4", "#fff0f6"]
    cells = [
        cherry("cherryA", 1, P), cherry("cherryB", 2, P, 78),
        leafy("broadA", 3, ["#5d9c3d", "#76b549", "#4a8534", "#93c95a"]), leafy("broadB", 4, ["#4f9040", "#69aa4a", "#3e7834", "#86c05a"], "heart", 96, (.12, .17), .62),
        leafy("mapleA", 5, ["#e8772e", "#f29b3a", "#d4502a", "#f6b94c"], "maple", 92, (.14, .2), .95, "#5a3a2a", .35), leafy("mapleB", 6, ["#f3b13c", "#f7cc5c", "#e58f30", "#dc6a2c"], "maple", 92, (.14, .2), .95, "#5a3a2a", .35),
        pine("pine", 7, False), pine("pineSnow", 8, True),
        leafy("bush", 9, ["#6aa84a", "#86c25a", "#558f3e", "#a3d572"], "oval", 210, (.07, .11), .62, rad=.44), leafy("dry", 10, ["#b9ab63", "#cdbd77", "#9d9552", "#a8b06a"], "long", 170, (.09, .16), .24, "#7a5f3e", .42),
        frond("palm", 11, ["#6aa63f", "#83bd4c", "#558f37", "#9acb5e"], 52, .47), frond("fern", 12, ["#5fa345", "#79bb52", "#4b8a39", "#95cf66"], 34, .45, "oval", "#7d9a48", tipw=.75),
        vine(), willow(), blades("reed", 13, 9, ["#7da24a", "#93b657", "#6a8f40"], .95, .012, .16),
        blades("grass", 14, 46, ["#7cc04a", "#93d158", "#66a93f", "#a9dd6a"], .92, .017, .74), blades("wheat", 15, 26, ["#b9b45a", "#cfc56c", "#9fa650"], .97, .011, .6, ["#e8d58a", "#f3e4a4"]),
        *[flower(n, 30 + i) for i, n in enumerate(["daisy", "poppy", "tulip", "lavender", "bluebell", "buttercup", "cosmos", "glowbell"])],
    ]
    # broad tropical leaf: one big blade with side veins and a few natural splits
    s = Cell("tropic", 16); s.leaf(-.96, .5, 0, 1.9, .86, hexc("#5aa84c"), "heart", vein=False, shadow=0); c = s.c
    c.set_operator(cairo.OPERATOR_ATOP)
    for i in range(17):
        x = -.86 + i * .1
        for sd in (1, -1): c.set_source_rgba(*hexc("#a4dc7c"), .6); c.set_line_width(.008); c.move_to(x, .5); c.curve_to(x + .06, .5 + sd * .14, x + .12, .5 + sd * .28, x + .2, .5 + sd * .4); c.stroke()
        if i % 4 == 2:
            sd = 1 if i % 8 == 2 else -1
            c.save(); c.set_operator(cairo.OPERATOR_CLEAR); c.set_line_width(.016); c.move_to(x + .08, .5 + sd * .17); c.line_to(x + .24, .5 + sd * .46); c.stroke(); c.restore()
    s.line([(-.96, .5), (0, .5), (.9, .5)], .026, .008, hexc("#cdea9a")); cells.append(s)
    for q in cells: q.done(sheet)
    # cattail heads on the reeds
    x, y, w, h = RECTS["reed"]
    misc(sheet)
    a = sheet[..., 3:4]
    col, wt = sheet[..., :3].copy(), a.copy()                # bleed leaf colour into the empty pixels so edges never turn dark
    acc, aw = col.copy(), wt.copy()
    for sg in (2, 5, 12, 30, 70):
        acc += cv2.GaussianBlur(col, (0, 0), sg) * .02 ** (.25 * (1 + math.log2(sg) / 3)); aw += cv2.GaussianBlur(wt, (0, 0), sg)[..., None] * .02 ** (.25 * (1 + math.log2(sg) / 3))
    under = acc / np.maximum(aw, 1e-5)
    out = np.where(a > .02, sheet[..., :3] / np.maximum(a, 1e-4), under)
    img = np.concatenate([np.clip(out, 0, 1), a], -1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((img * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "foliage.webp"), quality=84, alpha_quality=90, method=6, exact=True)
    json.dump({k: [v[0] / W, 1 - (v[1] + v[3]) / W, v[2] / W, v[3] / W] for k, v in RECTS.items()}, open(os.path.join(OUT, "foliage.json"), "w"))   # u, v (bottom), w, h
    print("foliage.webp", os.path.getsize(os.path.join(OUT, "foliage.webp")) // 1024, "KB")


if __name__ == "__main__":
    main()
