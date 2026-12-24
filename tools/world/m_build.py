"""Buildings and props. Scale: a character is about 3.2 units tall, a car 3.9 long. Fronts face +z."""
from kit import *
from m_trees import GOLD

WOOD, DARKW, BEAM = Mt("planks", "#d2a272", moss=.2), Mt("planks", "#a67c58", moss=.2), Mt("grain", "#ab835f", moss=.22)
LOG, PALEW = Mt("grain", "#c0956a", moss=.25), Mt("planks", "#ecd0a8", moss=.12)
STONE, STONED, SLAB = Mt("masonry", "#e6dfd2", moss=.6), Mt("masonry", "#b9b1a5", moss=.6), Mt("rock", "#e2dbcf", moss=.55, tile=2.6)
PLASTER, IRON, BRASS, GOLDM = Mt("plaster", "#fbf1df"), Mt("metal", "#5b5f6b"), Mt("gold", "#d9a441"), Mt("gold", "#f3c24e")
LAMP, WIN = Mt("lantern", "#ffc46a", emit=1.), Mt("window", "#ffd58a", emit=1.)
RED, TEAL, CREAM = Mt("shingle", "#e07a66", moss=.38), Mt("shingle", "#5fb0aa", moss=.36), Mt("fabric", "#fff3dc")
ROPE = Mt("fabric", "#c9a878")


def beam(b, p, q, w, mt, h=None, bevel=None):
    p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = np.linalg.norm(d); d = d / L
    up = np.array([0, 1., 0]) if abs(d[1]) < .95 else np.array([0, 0, 1.]); x = norm(np.cross(up, d)); y = np.cross(d, x)
    b.push((p + q) / 2, np.stack([x, y, d], 1)); b.box((w, h or w, L), mt=mt, bevel=bevel); b.pop()


def text(b, s, size, at, mt, depth=.06, ry=0., rx=0.):
    """real 3D letters from Blender's font"""
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = size; c.extrude = depth / 2; c.align_x = "CENTER"; c.align_y = "CENTER"; c.resolution_u = 2; c.bevel_depth = 0
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh()
    V = np.array([v.co[:] for v in me.vertices]); F = [list(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o)
    b.push(at, (rx, ry, 0)); b.raw(V, F, mt); b.pop()


def gable(b, w, d, h, at, mt, sag=.55, over=.5, th=.16, board=BEAM, n=8, kick=.35):
    """storybook roof: two curved shingle sheets, planked underneath, with carved edge boards"""
    W, D = w / 2 + over, d / 2 + over
    def prof(t): return W * (1 - t), h * (t ** (1 + sag)) + kick * (1 - t) ** 5
    b.push(at)
    for s in (1, -1):
        def f(u, v, s=s): x, y = prof(v); return (s * x, y + .1 * (2 * u - 1) ** 2 * (1 - v), (u - .5) * 2 * D * (-1 if s > 0 else 1))
        b.grid(f, 4, n, mt); b.grid(lambda u, v, s=s: np.array(f(1 - u, v)) - [0, th, 0], 4, n, DARKW)
        for z in (-D, D):
            P = [np.array([s * prof(t)[0], prof(t)[1] + .1 * (1 - t) - th * .4, z]) for t in np.linspace(0, 1, n + 1)]; b.tube(P, .13, board, seg=4, sq=(.8, 1.35))
        b.tube([(s * W, kick + .1 - th * .5, -D), (s * W, kick - th * .5, 0), (s * W, kick + .1 - th * .5, D)], .1, board, seg=6)
    b.tube([(0, h + .1, -D - .1), (0, h, 0), (0, h + .1, D + .1)], .17, board, seg=8)
    b.pop()


def arch_shape(w, h, n=10): return [(-w / 2, 0), (w / 2, 0)] + [(math.cos(t) * w / 2, h - w / 2 + math.sin(t) * w / 2) for t in np.linspace(0, math.pi, n)]


def door(b, at, w=2.1, h=3.5, ry=0., col="#5c8f7a"):
    b.push(at, (0, ry, 0)); b.extrude(arch_shape(w + .5, h + .25), .34, (0, 0, 0), BEAM, bevel=.05); b.extrude(arch_shape(w, h), .2, (0, .02, .12), Mt("planks", col, tile=1.7), bevel=.03)
    for y in (h * .26, h * .68): b.box((w * .8, .12, .04), (-.1, y, .25), IRON, bevel=.02)
    b.sph(.1, (w * .32, h * .45, .3), BRASS, seg=10, rings=6); b.pop()


def window(b, at, w=1.3, h=1.35, ry=0., box=True, frame=BEAM, round_=False):
    b.push(at, (0, ry, 0))
    if round_:
        b.lathe([(w * .5, -.1), (w * .62, -.1), (w * .62, .12), (w * .5, .12)], (0, h / 2, 0), frame, (math.pi / 2, 0, 0), 20); b.lathe([(.001, 0), (w * .52, 0)], (0, h / 2, .02), WIN, (math.pi / 2, 0, 0), 20)
        b.box((.08, h, .1), (0, h / 2, .06), frame, bevel=.02); b.box((w, .08, .1), (0, h / 2, .06), frame, bevel=.02); b.pop(); return
    b.box((w, h, .05), (0, h / 2, .0), WIN, bevel=0)
    for x in (-w / 2, w / 2): b.box((.15, h + .2, .2), (x, h / 2, .04), frame, bevel=.03)
    for y in (0, h): b.box((w + .36, .15, .24), (0, y, .05), frame, bevel=.03)
    b.box((.07, h, .1), (0, h / 2, .04), frame, bevel=.015); b.box((w, .07, .1), (0, h * .52, .04), frame, bevel=.015)
    if box:
        b.box((w + .2, .3, .38), (0, -.26, .26), WOOD, bevel=.03); r = b.r
        for i in range(int(w * 5)): b.card(r.choice(["fl_x"] and ["cosmos", "daisy", "poppy", "buttercup"]), (-w / 2 + (i + .5) / int(w * 5) * w, -.16, .28 + r.uniform(-.07, .07)), (1, 0, r.uniform(-.6, .6)), (0, 1, .25), .42, .75, nrm=(0, .7, .7), pivot=0, wind=(0, 0, .12, .12))
    b.pop()


def lamp_body(b, k=1.):
    """hanging lantern, top at y = 0"""
    b.lathe([(.03 * k, 0), (.05 * k, -.06 * k), (.3 * k, -.2 * k), (.27 * k, -.24 * k)], mt=IRON, seg=8); b.lathe([(.2 * k, -.7 * k), (.23 * k, -.45 * k), (.2 * k, -.23 * k)], mt=LAMP, seg=8, cap0=True)
    for i in range(4): a = i / 4 * TAU + .39; b.box((.035 * k, .5 * k, .035 * k), (math.cos(a) * .235 * k, -.47 * k, math.sin(a) * .235 * k), IRON, bevel=0)
    b.lathe([(.05 * k, -.8 * k), (.24 * k, -.72 * k), (.24 * k, -.68 * k)], mt=IRON, seg=8, cap0=True)


def railing(b, p, q, h=1.15, mt=BEAM, post=.17, gap=1.7, ends=True):
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); n = max(1, round(L / gap))
    for i in range(n + 1):
        if not ends and i in (0, n): continue
        c = p + (q - p) * i / n; b.box((post, h + .16, post), c + [0, (h + .16) / 2, 0], mt, bevel=.03); b.sph(post * .62, c + [0, h + .22, 0], mt, seg=8, rings=5)
    for y, w in ((h, .13), (h * .52, .09)): beam(b, p + [0, y, 0], q + [0, y, 0], w, mt)
    m = max(2, int(L / .42))
    for i in range(1, m): c = p + (q - p) * i / m; b.box((.055, h * .46, .055), c + [0, h * .76, 0], mt, bevel=0)


# ------------------------------------------------------------------ HQ
def hq():
    b = Build("hq", 1)
    b.box((9.6, .7, 7.8), (0, .3, 0), STONE, bevel=.12); b.box((8.8, 4.4, 7), (0, 2.8, 0), PLASTER, bevel=.05)
    for x in (-4.4, 4.4):
        for z in (-3.5, 3.5): b.box((.42, 4.6, .42), (x, 2.8, z), BEAM, bevel=.06)
    for z in (-3.52, 3.52):
        for y in (.75, 4.9): b.box((9., .32, .2), (0, y, z), BEAM, bevel=.05)
        for x in (-1.75, 1.75): b.box((.28, 4.2, .2), (x, 2.8, z), BEAM, bevel=.05)
        for s in (-1, 1): beam(b, (s * 4.2, 1.0, z), (s * 1.9, 2.0, z), .2, BEAM);
    for x in (-4.42, 4.42):
        for y in (.75, 4.9): b.box((.2, .32, 7.2), (x, y, 0), BEAM, bevel=.05)
        for z in (-1.2, 1.2): b.box((.2, 4.2, .26), (x, 2.8, z), BEAM, bevel=.05)
    # gable walls
    for z in (-3.45, 3.45): b.extrude([(-4.4, 0), (4.4, 0), (2.9, .75), (1.35, 1.95), (0, 3.7), (-1.35, 1.95), (-2.9, .75)], .16, (0, 4.95, z), PLASTER)
    gable(b, 9, 7.2, 4.4, (0, 4.95, 0), RED, sag=.5, over=.95)
    window(b, (0, 5.6, 3.56), 1.2, 1.2, box=False, round_=True)
    door(b, (0, .62, 3.5)); b.box((3.2, .22, 1.5), (0, .5, 4.3), SLAB, bevel=.06); b.box((3.8, .24, 2.2), (0, .24, 4.6), SLAB, bevel=.06)
    for x in (-3.05, 3.05): window(b, (x, 2.2, 3.56), 1.45, 1.5)
    for s in (-1, 1): window(b, (s * 4.46, 2.2, 0), 1.6, 1.5, ry=s * math.pi / 2)
    # porch roof on carved posts, with the studio sign
    for x in (-1.9, 1.9): beam(b, (x, .5, 5.2), (x, 4.1, 5.2), .24, BEAM); beam(b, (x, 3.3, 5.2), (x, 4.15, 4.3), .15, BEAM)
    b.push((0, 4.0, 4.5)); b.grid(lambda u, v: ((u - .5) * 5, .75 * v ** 1.4 + .12 * (2 * u - 1) ** 2, 1.35 - 2.3 * v), 6, 5, RED); b.grid(lambda u, v: ((.5 - u) * 5, .75 * v ** 1.4 + .12 * (2 * u - 1) ** 2 - .14, 1.35 - 2.3 * v), 6, 5, DARKW); b.tube([(-2.5, .06, 1.35), (0, -.07, 1.35), (2.5, .06, 1.35)], .1, BEAM, seg=6); b.pop()
    b.box((5.4, .95, .16), (0, 5.62, 5.0), DARKW, bevel=.05); b.box((5.7, .14, .24), (0, 6.12, 5.0), BEAM, bevel=.03); b.box((5.7, .14, .24), (0, 5.12, 5.0), BEAM, bevel=.03); text(b, "SINGLETON GAMES", .62, (0, 5.62, 5.1), Mt("glow", "#ffe2a0", emit=.6))
    for x in (-1.9, 1.9): b.push((x, 3.75, 5.45)); lamp_body(b, 1.); b.pop()
    # chimney, barrels, crates, flower pots
    b.box((1.2, 4.4, 1.2), (2.7, 7.9, -1.6), STONE, bevel=.1); b.box((1.5, .3, 1.5), (2.7, 10.1, -1.6), STONED, bevel=.08); b.cyl(.28, .24, .5, (2.7, 10.2, -1.6), Mt("flat", "#b5633f"), seg=12)
    for x, k in ((-4.0, 1.), (4.1, .8)): b.lathe([(.36 * k, 0), (.5 * k, .4 * k), (.46 * k, .75 * k), (.52 * k, .85 * k)], (x, .62, 4.35), Mt("flat", "#c0714a"), seg=14, cap0=True)
    b.done()


# ------------------------------------------------------------------ project shrines
def shrines():
    b = Build("shrine", 2)
    b.lathe([(3.0, 0), (3.0, .22), (2.85, .3), (2.45, .3), (2.4, .56), (2.25, .64), (1.75, .64), (1.7, 1.0), (1.55, 1.08), (.001, 1.08)], mt=STONE, seg=40)
    for i in range(8):
        a = i / 8 * TAU; b.push((math.cos(a) * 2.72, .3, math.sin(a) * 2.72), (0, -a, 0)); b.box((.3, .1, .3), (0, .03, 0), Mt("glow", "#ffffff", emit=.8), bevel=.03); b.pop()
    for i in range(4): a = i / 4 * TAU + .785; b.push((math.cos(a) * 2.05, .6, math.sin(a) * 2.05), (0, -a, 0)); b.box((.42, 1.5, .42), (0, .7, 0), SLAB, bevel=.06, taper=.7); b.sph(.2, (0, 1.62, 0), Mt("glow", "#ffffff", emit=.9), seg=10, rings=7); b.pop()
    b.done()
    # floating emblems, one per kind of project (white parts take the project colour in the game)
    W, C = Mt("gloss", "#ffffff"), Mt("glow", "#ffffff", emit=.55)
    b = Build("em_cube", 3); b.box((1.7,) * 3, mt=W, bevel=.16); [b.box((1.1, 1.1, .05), (0, 0, z), C, bevel=.02) for z in (.86, -.86)]; [b.box((.05, 1.1, 1.1), (x, 0, 0), C, bevel=.02) for x in (.86, -.86)]; [b.box((1.1, .05, 1.1), (0, y, 0), C, bevel=.02) for y in (.86, -.86)]; b.done(ground=False)
    b = Build("em_spire", 4)
    for y0, r0, y1, r1 in [(-1.3, .001, -.5, .75), (-.5, .75, 1.7, .001)]: A = [[(math.cos(i / 6 * -TAU) * r, y, math.sin(i / 6 * -TAU) * r) for i in range(6)] for r, y in ((r0, y0), (r1, y1))]; [b.add([A[0][i], A[0][(i + 1) % 6], A[1][(i + 1) % 6], A[1][i]], [[0, 1, 2, 3]], [[(0, 0)] * 4], Mt("crystal", "#ffffff", emit=.6), smooth=False) for i in range(6)]
    b.lathe([(1.15, -.1), (1.3, -.1), (1.3, .1), (1.15, .1), (1.15, -.1)], mt=W, seg=32); b.done(ground=False, smooth=20)
    b = Build("em_ring", 5); t = [(math.cos(a) * 1.35, math.sin(a) * 1.35, 0) for a in np.arange(40) / 40 * TAU]; b.tube(t, .24, W, seg=10, closed=True); b.sph(.5, mt=C, seg=18, rings=12); [b.sph(.16, (math.cos(a) * 1.35, math.sin(a) * 1.35, .22), C, seg=8, rings=6) for a in np.arange(6) / 6 * TAU]; b.done(ground=False)
    b = Build("em_phone", 6); b.box((1.35, 2.5, .24), mt=W, bevel=.11); b.box((1.12, 2.0, .04), (0, .04, .125), C, bevel=.02); b.box((.3, .06, .05), (0, 1.14, .13), IRON, bevel=.01); b.done(ground=False)
    b = Build("em_trophy", 7); b.lathe([(.001, -.95), (.62, -.95), (.62, -.75), (.24, -.6), (.17, -.25), (.42, .02), (.8, .5), (.92, 1.05), (.84, 1.05), (.7, .5), (.001, .12)], mt=GOLDM, seg=24)
    for s in (-1, 1): b.tube([(s * .8, .9, 0), (s * 1.25, .82, 0), (s * 1.2, .35, 0), (s * .66, .2, 0)], .075, GOLDM, seg=7)
    b.box((.5, .5, .06), (0, .62, .86), C, r=(0, 0, .785), bevel=.02); b.done(ground=False)
    b = Build("em_orb", 8); b.sph(.95, mt=C, seg=24, rings=16)
    for rx, rz in ((.4, .2), (-.5, 1.2)): b.push((0, 0, 0), (rx, 0, rz)); b.lathe([(1.35, -.06), (1.5, -.06), (1.5, .06), (1.35, .06), (1.35, -.06)], mt=W, seg=32); b.pop()
    b.done(ground=False)
    # picture frame: a little roofed notice board; the game puts the project's real cover inside (4.8 x 2.7, centre y 3.35)
    b = Build("frame", 9)
    for x in (-2.85, 2.85): b.box((.36, 5.4, .36), (x, 2.6, 0), BEAM, bevel=.06); b.cyl(.44, .36, .55, (x, -.1, 0), STONE, seg=10); beam(b, (x, 4.6, 0), (x * .72, 5.25, 0), .17, BEAM)
    b.box((5.6, 3.2, .16), (0, 3.35, -.06), DARKW, bevel=.04)
    for y in (1.84, 4.86): b.box((5.6, .24, .34), (0, y, .02), BEAM, bevel=.05)
    for x in (-2.55, 2.55): b.box((.22, 3.0, .32), (x, 3.35, .02), BEAM, bevel=.05)
    gable(b, 5.8, .9, 1.35, (0, 5.2, 0), TEAL, sag=.35, over=.45, n=5, kick=.18)
    for x in (-2.85, 2.85): b.push((x * 1.12, 4.95, .55)); lamp_body(b, .8); b.pop()
    b.done()
    # arcade cabinet: storybook wood outside, neon inside. Screen plane goes at y 2.32, z .37, tilted -.16
    b = Build("arcade", 10); side = [(-.72, 0), (.78, 0), (.78, 1.3), (.95, 1.55), (.5, 1.75), (.28, 2.95), (.7, 3.25), (.7, 3.65), (-.72, 3.65)]
    for x in (-.86, .86): b.push((x, 0, 0), (0, -math.pi / 2, 0)); b.extrude(side, .14, (0, 0, 0), Mt("gloss", "#ffffff"), bevel=.03); b.pop()
    b.box((1.6, 1.35, 1.3), (0, .68, 0), DARKW, bevel=.04); b.box((1.6, .1, .78), (0, 1.5, .52), Mt("gloss", "#241c33"), r=(.3, 0, 0), bevel=.03); b.box((1.6, 1.5, .1), (0, 2.35, .3), Mt("gloss", "#17121f"), r=(-.16, 0, 0), bevel=.02); b.box((1.6, .62, .75), (0, 3.4, .26), Mt("glow", "#ffffff", emit=.7), bevel=.05); b.box((1.64, 3.6, .1), (0, 1.8, -.7), DARKW, bevel=.03)
    b.cyl(.035, .035, .3, (-.42, 1.52, .55), IRON, (.3, 0, 0), seg=8); b.sph(.1, (-.42, 1.86, .65), Mt("gloss", "#ff4d5e"), seg=10, rings=7)
    for i, c in enumerate(("#ffd34d", "#4de0c8", "#ff6fae")): b.cyl(.085, .08, .07, (.12 + i * .24, 1.52 + .02 * (i % 2), .58), Mt("glow", c, emit=.6), (.3, 0, 0), seg=10)
    b.box((.5, .36, .04), (0, .78, .67), IRON, bevel=.01); b.box((.05, .16, .03), (0, .8, .7), LAMP, bevel=0); b.done()


# ------------------------------------------------------------------ places
def places():
    # skill tower: every floor is one skill group
    b = Build("tower", 21); b.lathe([(3.0, 0), (3.0, .3), (2.75, .5), (2.5, 3.2), (2.7, 3.35), (2.7, 3.6)], mt=STONE, seg=28)
    door(b, (0, .3, 2.62), 1.6, 2.6, col="#7a5fb0")
    y, cols = 3.6, ["#e8715f", "#f2b94b", "#57b0a5", "#7f8be0"]
    for i in range(4):
        r = 2.25 - i * .2; b.cyl(r, r * .94, 2.3, (0, y, 0), PLASTER if i % 2 == 0 else WOOD, seg=24)
        for k in range(8): a = k / 8 * TAU; b.box((.2, 2.3, .16), (math.cos(a) * r * .985, y + 1.15, math.sin(a) * r * .985), BEAM, r=(0, -a + math.pi / 2, 0), bevel=.03)
        b.lathe([(r + .62, y + 2.2), (r + .66, y + 2.32), (r + .1, y + 2.36)], mt=DARKW, seg=24); b.lathe([(r * .9, y + 2.1), (r + .62, y + 2.2)], mt=DARKW, seg=24)
        for k in range(12): a = k / 12 * TAU; b.box((.09, .62, .09), (math.cos(a) * (r + .55), y + 2.62, math.sin(a) * (r + .55)), BEAM, bevel=.01)
        b.tube([(math.cos(a) * (r + .55), y + 2.95, math.sin(a) * (r + .55)) for a in np.arange(24) / 24 * TAU], .06, BEAM, seg=6, closed=True)
        for a in (math.pi / 2, math.pi / 2 + 2.1, math.pi / 2 - 2.1): window(b, (math.cos(a) * r * .97, y + .7, math.sin(a) * r * .97), .8, 1.0, ry=math.pi / 2 - a, box=False)
        for s in (-1, 1): b.push((s * 1.05, y + 2.1, math.sqrt(max(.1, (r + .62) ** 2 - 1.1)))); b.grid(lambda u, v: ((u - .5) * .72, -1.5 * v - (.28 * (1 - abs(2 * u - 1)) if v > .98 else 0), .05 + .07 * math.sin(v * 5)), 4, 5, Mt("fabric", cols[i]), two=True, wind=.1); b.pop()
        y += 2.36
    b.lathe([(2.5, y + .25), (2.3, y + .5), (1.55, y + 1.5), (.85, y + 3.), (.3, y + 4.6), (.06, y + 5.4)], mt=TEAL, seg=24); b.lathe([(1.5, y + .1), (2.5, y + .25)], mt=DARKW, seg=24)
    b.push((0, y + 5.7, 0)); [b.add([(math.cos(i / 6 * -TAU) * r0, y0, math.sin(i / 6 * -TAU) * r0), (math.cos((i + 1) / 6 * -TAU) * r0, y0, math.sin((i + 1) / 6 * -TAU) * r0), (math.cos((i + 1) / 6 * -TAU) * r1, y1, math.sin((i + 1) / 6 * -TAU) * r1), (math.cos(i / 6 * -TAU) * r1, y1, math.sin(i / 6 * -TAU) * r1)], [[0, 1, 2, 3]], [[(0, 0)] * 4], Mt("crystal", "#ffe48a", emit=1.), smooth=False) for i in range(6) for (y0, r0, y1, r1) in ((-.5, .001, .3, .55), (.3, .55, 1.6, .001))]; b.pop()
    b.done()
    # hobby park: gazebo around a fountain
    b = Build("gazebo", 22); b.lathe([(3.5, 0), (3.5, .25), (3.35, .32), (.001, .32)], mt=Mt("cobble", moss=.4), seg=32)
    for i in range(8):
        a = (i + .5) / 8 * TAU; c, s = math.cos(a), math.sin(a); b.box((.26, 3.9, .26), (c * 3.05, 2.2, s * 3.05), PALEW, r=(0, -a, 0), bevel=.05); b.cyl(.28, .24, .4, (c * 3.05, .3, s * 3.05), SLAB, seg=10)
        a2 = (i + 1.5) / 8 * TAU; beam(b, (c * 3.05, 4.05, s * 3.05), (math.cos(a2) * 3.05, 4.05, math.sin(a2) * 3.05), .2, PALEW, .28)
        if i not in (1, 5): beam(b, (c * 3.05, 1.35, s * 3.05), (math.cos(a2) * 3.05, 1.35, math.sin(a2) * 3.05), .1, PALEW); [b.box((.06, .85, .06), (lerp(c, math.cos(a2), t) * 3.05, .92, lerp(s, math.sin(a2), t) * 3.05), PALEW, bevel=0) for t in (.2, .4, .6, .8)]
        b.push((c * 2.9, 3.85, s * 2.9)); lamp_body(b, .7) if i % 2 else None; b.pop()
    b.lathe([(3.85, 4.1), (3.7, 4.3), (2.4, 5.1), (1.1, 6.3), (.5, 7.4), (.14, 7.9)], mt=Mt("shingle", "#e08fae", moss=.35), seg=32); b.lathe([(.2, 5.6), (3.85, 4.1)], mt=PALEW, seg=32); b.sph(.24, (0, 8.0, 0), GOLDM, seg=12, rings=8)
    b.lathe([(1.5, .3), (1.5, .85), (1.3, .85), (1.25, .6), (.35, .6), (.24, 1.3), (.75, 1.6), (.7, 1.68), (.16, 1.55), (.12, 2.1), (.36, 2.3), (.3, 2.34), (.001, 2.25)], mt=SLAB, seg=28); b.lathe([(.001, .78), (1.32, .78)], mt=Mt("water", "#8fe0ee"), seg=24); b.lathe([(.001, 1.64), (.7, 1.64)], mt=Mt("water", "#a8ecf5"), seg=18); b.done()
    b = Build("iconpost", 23); b.box((.22, 2.7, .22), (0, 1.35, 0), LOG, bevel=.04, taper=.85); b.cyl(.34, .28, .3, (0, -.05, 0), STONE, seg=10); b.lathe([(.8, -.09), (.86, -.05), (.86, .05), (.8, .09), (.001, .09)], (0, 3.35, 0), BEAM, (math.pi / 2, 0, 0), 26, cap0=True); b.done()
    # memory lane: old stone gate, milestones
    b = Build("gate", 24)
    for s in (-1, 1):
        b.box((1.7, .6, 1.7), (s * 3, .25, 0), SLAB, bevel=.08); b.box((1.25, 4.2, 1.25), (s * 3, 2.5, 0), STONE, bevel=.08, taper=.94); b.box((1.6, .35, 1.6), (s * 3, 4.75, 0), SLAB, bevel=.07); b.push((s * 2.15, 4.2, .95)); lamp_body(b, 1.); b.pop(); beam(b, (s * 2.15, 4.25, .3), (s * 2.15, 4.25, 1.05), .07, IRON)
    P = [(math.cos(a) * 3.0, 4.9 + math.sin(a) * 2.2, 0) for a in np.linspace(math.pi, 0, 15)]; b.tube(P, [1.] * 15, STONE, seg=4, sq=(.6, .5)); b.box((1.0, 1.15, 1.3), (0, 7.3, 0), SLAB, bevel=.1, taper=1.15)
    b.box((4.0, .85, .2), (0, 5.35, .55), DARKW, bevel=.05); text(b, "MEMORY LANE", .52, (0, 5.35, .68), Mt("glow", "#ffe2a0", emit=.6)); [b.tube([(x, 6.4, .5), (x, 5.75, .55)], .03, IRON, seg=5) for x in (-1.6, 1.6)]
    for i in range(9): x = lerp(-3.2, 3.2, i / 8); y = 4.95 + math.sqrt(max(0, 1 - (x / 3.4) ** 2)) * 2.3; l = b.r.uniform(1.0, 2.2); b.frond("vine", [(x, y, .75), (x, y - l * .5, .85), (x, y - l, .75)], .8, up=(0, 0, 1), alongv=True, wind=(0, .3)); Q = b.L[-1]; b.L[-1] = (*Q[:3], np.tile(norm([0, .5, 1]), (len(Q[0]), 1)), *Q[4:])
    b.done()
    b = Build("milestone", 25); b.extrude(arch_shape(1.5, 1.9), .42, (0, -.1, 0), SLAB, bevel=.07); b.box((2., .35, .9), (0, .1, 0), SLAB, bevel=.08); b.done()
    # post office: a small hut, an Indian pillar box beside it
    b = Build("postoffice", 26); b.box((4.6, .5, 3.6), (0, .2, -1.4), STONE, bevel=.1); b.box((4, 3.2, 3), (0, 2., -1.4), Mt("plaster", "#f7dcc4"), bevel=.05)
    for x in (-2, 2): [b.box((.3, 3.3, .3), (x, 2., z), BEAM, bevel=.05) for z in (.1, -2.9)]
    for z in (.1, -2.9): b.extrude([(-2, 0), (2, 0), (.62, 1.0), (0, 2.0), (-.62, 1.0)], .14, (0, 3.6, z), Mt("plaster", "#f7dcc4"))
    gable(b, 4.2, 3.2, 2.5, (0, 3.6, -1.4), RED, sag=.4, over=.6); door(b, (-1.0, .4, .1), 1.3, 2.5, col="#c8483c"); window(b, (.95, 1.5, .14), 1.3, 1.1)
    b.box((3.1, .7, .14), (0, 4.05, .32), DARKW, bevel=.04); text(b, "POST OFFICE", .42, (0, 4.05, .42), Mt("glow", "#ffe2a0", emit=.6)); b.push((2.3, 3.4, .75)); lamp_body(b, .9); b.pop(); beam(b, (2.1, 3.45, .1), (2.3, 3.45, .8), .08, IRON); b.done()
    b = Build("pillarbox", 27); R = Mt("gloss", "#cf2536"); b.lathe([(.86, 0), (.86, .22), (.74, .3), (.7, .4), (.7, 2.3), (.8, 2.36), (.8, 2.5), (.72, 2.58), (.52, 2.82), (.25, 2.95), (.001, 2.98)], mt=R, seg=30); b.lathe([(.88, 0), (.88, .2)], mt=Mt("gloss", "#1e1e26"), seg=30); b.box((.62, .1, .1), (0, 2.02, .69), Mt("gloss", "#15151c"), bevel=.02); b.box((.7, .46, .04), (0, 1.5, .7), Mt("gloss", "#f3d36b"), bevel=.02); text(b, "POST", .24, (0, 1.5, .73), Mt("flat", "#2a1a1a"), .02); b.done()
    b = Build("flag", 28); b.box((.08, .9, .08), (0, .45, 0), IRON, bevel=.01); b.box((.06, .36, .6), (0, .75, .28), Mt("gloss", "#f7b93e"), bevel=.02); b.done(ao=None)
    # coffee stall
    b = Build("stall", 29); b.box((4.2, 1.35, 1.7), (0, .95, 0), WOOD, bevel=.07); b.box((4.5, .16, 2.), (0, 1.7, .05), PALEW, bevel=.05)
    for x in (-2, 2): [b.box((.17, 3.3, .17), (x, 1.95, z), BEAM, bevel=.03) for z in (-.75, .75)]
    n = 10
    for i in range(n): u0, u1 = i / n, (i + 1) / n; b.push((0, 3.45, 0)); b.grid(lambda u, v, u0=u0, u1=u1: ((lerp(u0, u1, u) - .5) * 5, .85 - .95 * v ** 1.25 - (.22 * math.sin(u * math.pi) if v > .98 else 0), -1.2 + 2.9 * v), 3, 6, Mt("fabric", "#d94f4f" if i % 2 else "#fff6e6"), two=True); b.pop()
    for x, r in ((-1.45, .4), (-.6, .34), (1.35, .36)): b.lathe([(r * .92, 1.78), (r, 1.85), (r, 2.35), (r * .7, 2.5), (r * .25, 2.62), (.001, 2.66)], (x, 0, -.25), BRASS, seg=18); b.sph(.07, (x, 2.7, -.25), IRON, seg=8, rings=5)
    for i in range(5): b.lathe([(.08, 0), (.12, .2), (.1, .2), (.001, .05)], (.1 + i * .26, 1.78, .6), Mt("chrome", "#e8e8ee"), seg=10, cap0=True)
    b.box((3, .62, .12), (0, 1.0, .93), DARKW, bevel=.04); text(b, "FILTER COFFEE", .34, (0, 1.0, 1.02), Mt("glow", "#ffe2a0", emit=.6)); [(b.push((x, 3.35, 1.45)), lamp_body(b, .8), b.pop()) for x in (-2.1, 2.1)]
    for x in (-1.4, 1.4): b.cyl(.36, .36, .12, (x, .95, 1.9), Mt("fabric", "#d94f4f"), seg=16, bevel=.03); b.cyl(.06, .06, .95, (x, 0, 1.9), IRON, seg=8); b.cyl(.28, .24, .06, (x, 0, 1.9), IRON, seg=12)
    b.done()
    # football goal, corner flag
    b = Build("goal", 30); WH = Mt("gloss", "#ffffff")
    for x in (-2.9, 2.9): b.cyl(.13, .13, 2.75, (x, 0, 0), WH, seg=12); b.tube([(x, 2.7, 0), (x, 2.5, -1.1), (x, 0, -1.7)], .06, WH, seg=6)
    b.tube([(-2.9, 2.75, 0), (2.9, 2.75, 0)], .13, WH, seg=12); b.tube([(-2.9, .05, -1.7), (2.9, .05, -1.7)], .05, WH, seg=6); N = Mt("flat", "#f4f4f4")
    for i in range(17): x = lerp(-2.9, 2.9, i / 16); b.tube([(x, 2.7, 0), (x, 2.45, -1.12), (x, 0, -1.68)], .014, N, seg=3, cap0=False, cap1=False)
    for y, z in ((2.55, -.75), (2.1, -1.24), (1.65, -1.33), (1.2, -1.42), (.75, -1.52), (.3, -1.61)): b.tube([(-2.9, y, z), (2.9, y, z)], .014, N, seg=3, cap0=False, cap1=False)
    for s in (-1, 1): [b.tube([(s * 2.9, y, 0), (s * 2.9, y, lerp(-1.68, -1.12, y / 2.45))], .014, N, seg=3, cap0=False, cap1=False) for y in (.4, .85, 1.3, 1.75, 2.2)]
    b.done(ao=None)
    b = Build("cornerflag", 31); b.cyl(.045, .045, 1.9, mt=WH, seg=8); b.grid(lambda u, v: (u * .75, 1.4 + v * .45 * (1 - u * .85) + .22 * u, .06 * math.sin(u * 6)), 5, 2, Mt("fabric", "#ff5a6e"), two=True, wind=.2); b.done(ao=None)


# ------------------------------------------------------------------ roadside and landscape props
def props():
    b = Build("lantern", 41); P = [(0, -.2, 0), (0, 1.6, 0), (.03, 3.2, 0), (.2, 4.2, 0), (.62, 4.75, 0), (1.12, 4.8, 0), (1.35, 4.62, 0)]; b.tube(P, [.2, .15, .13, .12, .1, .08, .05], LOG, seg=8, mod=lambda i, a: 1 + .12 * np.cos(a * 2 + i)); b.lathe([(.46, -.1), (.42, .3), (.26, .5)], mt=STONE, seg=10); beam(b, (.12, 3.5, 0), (.62, 4.5, 0), .07, LOG); b.tube([(1.05, 4.78, 0), (1.05, 4.45, 0)], .025, IRON, seg=5); b.push((1.05, 4.45, 0)); lamp_body(b, 1.25); b.pop(); b.done()
    b = Build("lantern_hang", 42); b.tube([(0, 0, 0), (0, -1.6, 0)], .025, ROPE, seg=4); b.push((0, -1.6, 0)); lamp_body(b, 1.35); b.pop(); b.done(ground=False)
    b = Build("lantern_stone", 43); b.lathe([(.55, 0), (.55, .2), (.38, .32), (.22, .4), (.2, 1.0), (.42, 1.15), (.45, 1.28)], mt=SLAB, seg=6); b.lathe([(.27, 1.28), (.3, 1.75)], mt=LAMP, seg=6); [b.box((.12, .5, .12), (math.cos(a) * .32, 1.52, math.sin(a) * .32), SLAB, r=(0, -a, 0), bevel=.02) for a in np.arange(6) / 6 * TAU]; b.lathe([(.25, 1.74), (.74, 1.74), (.7, 1.84), (.3, 2.1), (.12, 2.2), (.13, 2.36), (.001, 2.44)], mt=SLAB, seg=6); b.done(smooth=20)
    b = Build("bench", 44)
    for z in (-.2, .06, .32): b.box((2.5, .1, .24), (0, .72, z), WOOD, bevel=.03, wob=.02)
    for y, z in ((1.12, -.44), (1.45, -.52)): b.box((2.5, .25, .09), (0, y, z), WOOD, r=(-.2, 0, 0), bevel=.03)
    for x in (-1.05, 1.05): beam(b, (x, 0, .36), (x, .7, .3), .15, BEAM); beam(b, (x, 0, -.4), (x, 1.62, -.6), .15, BEAM); beam(b, (x, .66, -.42), (x, .66, .4), .12, BEAM)
    b.done()
    b = Build("planter", 45); b.box((1.5, .7, .8), (0, .35, 0), WOOD, bevel=.05); [b.box((.16, .85, .16), (x, .42, z), BEAM, bevel=.03) for x in (-.75, .75) for z in (-.4, .4)]; b.box((1.35, .08, .66), (0, .68, 0), Mt("dirt", "#8a6a4a"), bevel=.02)
    for i in range(16): b.card(b.r.choice(["tulip", "daisy", "lavender", "cosmos", "poppy"]), (b.r.uniform(-.6, .6), .66, b.r.uniform(-.25, .25)), (math.cos(i), 0, math.sin(i)), (0, 1, 0), .5, .95, nrm=(0, 1, .3), pivot=0, wind=(0, 0, .15, .15))
    b.done()
    b = Build("signpost", 46); b.box((.24, 3.2, .24), (0, 1.5, 0), LOG, bevel=.05, taper=.85); arrow = [(-1.15, -.42), (.8, -.42), (1.25, 0), (.8, .42), (-1.15, .42), (-1.0, 0)]; b.extrude(arrow, .14, (.12, 2.55, .14), WOOD, bevel=.03); text(b, "READ ME", .38, (.02, 2.55, .24), Mt("flat", "#4a2f1d"), .03); b.cyl(.42, .34, .3, (0, -.08, 0), STONE, seg=9); b.done()
    b = Build("ramp", 47); L, H, W = 6., 1.5, 4.8; n = 14
    for i in range(n): t0, t1 = i / n, (i + 1) / n; c = (t0 + t1) / 2; b.box((W, .14, L / n * .93), (0, H * c + .02, -L / 2 + L * c), Mt("planks", "#e8a24e" if i % 4 < 2 else "#f6ead2", tile=2.2), r=(-math.atan2(H, L), 0, 0), bevel=.03)
    for x in (-W / 2 + .15, 0, W / 2 - .15): beam(b, (x, .0, -L / 2 + .1), (x, H - .12, L / 2 - .1), .18, BEAM); [beam(b, (x, 0, z), (x, H * (z + L / 2) / L - .1, z), .18, BEAM) for z in (.2, 1.5, L / 2 - .15)]
    for x in (-W / 2 + .15, W / 2 - .15): beam(b, (x, .1, .3), (x, H - .3, L / 2 - .2), .11, BEAM)
    b.done()
    for nme, L, h, sd in (("bridge_s", 13., 1.0, 48), ("bridge_l", 20., 1.5, 49)):       # arched deck: y = h * (1 - (2z/L)^2)
        b = Build(nme, sd); W = 7.; Y = lambda z: h * (1 - (2 * z / L) ** 2); n = round(L / .55)
        for i in range(n): z = (i + .5) / n * L - L / 2; b.box((W + b.r.uniform(-.1, .1), .16, L / n * .9), (0, Y(z) - .04, z), Mt("planks", "#c9945f", moss=.12, jitter=.1), r=(math.atan(8 * h * z / L ** 2), 0, 0), bevel=.03)
        for x in (-W / 2 + .3, 0, W / 2 - .3): b.tube([(x, Y(z) - .3, z) for z in np.linspace(-L / 2, L / 2, 11)], .2, BEAM, seg=6, sq=(.9, 1.2))
        for x in (-W / 2 + .18, W / 2 - .18):
            zs = np.linspace(-L / 2 + .3, L / 2 - .3, round(L / 1.9) + 1)
            for k, z in enumerate(zs):
                b.box((.22, 1.45, .22), (x, Y(z) + .62, z), BEAM, bevel=.04); b.sph(.15, (x, Y(z) + 1.42, z), BEAM, seg=8, rings=5)
                if k in (0, len(zs) - 1): b.box((.34, 1.9, .34), (x, Y(z) + .75, z), LOG, bevel=.05); b.push((x, Y(z) + 1.72, z)); b.lathe([(.001, .75), (.34, .6), (.3, .55), (.2, .55), (.22, .08), (.3, .02), (.001, .0)][::-1], mt=LAMP, seg=8); b.lathe([(.4, .5), (.16, .76), (.001, .86)], mt=IRON, seg=8); b.pop()
            for y, r in ((1.18, .09), (.62, .065)): b.tube([(x, Y(z) + y, z) for z in np.linspace(-L / 2 + .3, L / 2 - .3, 13)], r, BEAM, seg=6)
        for z in np.linspace(-L * .28, L * .28, 3): [beam(b, (x, -2.6, z), (x, Y(z) - .3, z), .32, LOG) for x in (-W / 2 + .5, W / 2 - .5)]; beam(b, (-W / 2 + .3, -.35, z), (W / 2 - .3, -.35, z), .2, LOG)
        b.meta.update(L=L, h=h, W=W); b.done()
    # the deck at the falls: planks, railing, four lantern posts. Origin at the back edge centre, water side is -z
    b = Build("deck", 50); W, D = 12., 8.
    for i in range(22): z = -D + (i + .5) / 22 * D; b.box((W + b.r.uniform(-.12, .12), .15, D / 22 * .92), (0, 0, z), Mt("planks", "#cf9c66", moss=.08, jitter=.1), bevel=.025)
    for x in (-W / 2 + .4, -2, 2, W / 2 - .4): beam(b, (x, -.2, -D), (x, -.2, 0), .24, BEAM); [beam(b, (x, -3.2, z), (x, -.1, z), .34, LOG) for z in (-D + .3, -D / 2, -.4)]
    y = .07; railing(b, (-W / 2 + .2, y, -D + .2), (W / 2 - .2, y, -D + .2), 1.25); railing(b, (-W / 2 + .2, y, -D + .2), (-W / 2 + .2, y, -.2), 1.25, ends=False); railing(b, (W / 2 - .2, y, -D + .2), (W / 2 - .2, y, -.2), 1.25, ends=False)
    for x in (-W / 2 + .2, W / 2 - .2):
        for z in (-D + .2, -.2): b.box((.3, 3.5, .3), (x, 1.75, z), LOG, bevel=.05); s = -np.sign(x); beam(b, (x, 3.2, z), (x + s * .85, 3.35, z), .12, LOG); b.push((x + s * .7, 3.28, z)); lamp_body(b, 1.35); b.pop()
    b.meta.update(W=W, D=D); b.done()
    b = Build("pier", 51); W, D = 3.6, 16.
    for i in range(36): z = -D + (i + .5) / 36 * D; b.box((W + b.r.uniform(-.15, .15), .13, D / 36 * .9), (0, 0, z), Mt("planks", "#dcb483", jitter=.12), bevel=.02)
    for x in (-W / 2 + .3, W / 2 - .3): beam(b, (x, -.17, -D), (x, -.17, 0), .2, BEAM); [b.cyl(.2, .17, 4.2 if k % 2 else 3.6, (x, -2.8, z), LOG, seg=9) for k, z in enumerate((-D + .3, -D * .75, -D / 2, -D / 4, -.3))]
    b.box((.26, 3.3, .26), (W / 2 - .3, 1.6, -D + .3), LOG, bevel=.05); beam(b, (W / 2 - .3, 3.05, -D + .3), (W / 2 - 1.1, 3.2, -D + .3), .1, LOG); b.push((W / 2 - .98, 3.12, -D + .3)); lamp_body(b, 1.35); b.pop(); b.meta.update(W=W, D=D); b.done()
    b = Build("steps", 52); [b.box((3.6, .26, .7), (0, .13 + i * .24 - .24, .35 + (2 - i) * .62), SLAB, bevel=.06) for i in range(4)]; b.done()
    b = Build("liftring", 53); b.lathe([(3.1, 0), (3.1, .35), (2.95, .45), (2.35, .45), (2.3, .34), (.001, .34)], mt=SLAB, seg=36)
    for i in range(12): a = i / 12 * TAU; b.push((math.cos(a) * 2.65, .46, math.sin(a) * 2.65), (0, -a, 0)); b.box((.34, .06, .2 if i % 2 else .42), mt=Mt("glow", "#8ff5ff", emit=.9), bevel=.02); b.pop()
    for i in range(3): a = i / 3 * TAU + .5; b.push((math.cos(a) * 2.75, .2, math.sin(a) * 2.75), (math.sin(a) * .18, -a, -math.cos(a) * .18)); b.box((.5, 3.4, .5), (0, 1.6, 0), SLAB, bevel=.09, taper=.55); b.box((.12, 1.5, .54), (.0, 1.7, 0), Mt("glow", "#8ff5ff", emit=.9), bevel=.02, taper=.7); b.pop()
    b.lathe([(1.5, .36), (1.62, .36)], mt=Mt("glow", "#8ff5ff", emit=.8), seg=30); b.lathe([(.6, .36), (.7, .36)], mt=Mt("glow", "#8ff5ff", emit=.8), seg=24); b.done()
    b = Build("pavilion", 54); b.lathe([(4.2, 0), (4.2, .3), (3.9, .4), (3.9, .65), (3.7, .72), (.001, .72)], mt=STONE, seg=32)
    for i in range(6): a = i / 6 * TAU; c, s = math.cos(a) * 3.1, math.sin(a) * 3.1; b.lathe([(.5, .7), (.5, .95), (.36, 1.05), (.3, 4.5), (.46, 4.7), (.52, 4.95)], (c, 0, s), Mt("plaster", "#f4ecdf", moss=.4), seg=14)
    b.lathe([(2.6, 4.95), (3.7, 4.95), (3.8, 5.2), (3.7, 5.45), (3.45, 5.5)], mt=SLAB, seg=32); b.lathe([(3.45 * math.cos(t), 5.45 + 2.9 * math.sin(t)) for t in np.linspace(0, 1.5, 9)] + [(.001, 8.4)], mt=Mt("shingle", "#6fa7d8", moss=.35), seg=32); b.lathe([(.001, 8.1), (3.3, 5.0)], mt=PLASTER, seg=32); b.sph(.34, (0, 8.6, 0), GOLDM, seg=14, rings=9); b.push((0, 7.2, 0)); lamp_body(b, 2.); b.pop(); b.done()
    for nme, h, sd in (("ruin1", 5.2, 55), ("ruin2", 2.6, 56)):
        b = Build(nme, sd); M = Mt("sandstone", "#f6e6d2", moss=.5); b.box((1.8, .5, 1.8), (0, .15, 0), M, bevel=.1); k = 9; b.tube([(math.sin(i) * .02, .4 + h * i / k, 0) for i in range(k + 1)], [.62 * (1 - .012 * i) for i in range(k + 1)], M, seg=18, mod=lambda i, a: 1 - .07 * np.abs(np.cos(a * 6)) - (.16 * np.clip(np.cos(a + 1), 0, 1) if i > k - 2 else 0))
        if h > 4: b.box((1.7, .45, 1.7), (.05, h + .55, 0), M, r=(.04, .3, .05), bevel=.09)
        else: b.cyl(.6, .6, 2.2, (1.9, .55, .6), M, (0, .5, math.pi / 2), seg=18)
        b.done()
    b = Build("windmill", 57); b.lathe([(3.4, 0), (3.3, .5), (2.5, 6.5), (2.2, 9.5)], mt=STONE, seg=20); b.lathe([(2.1, 9.5), (2.8, 9.55), (2.75, 9.9)], mt=DARKW, seg=20); b.lathe([(2.95, 9.8), (2.5, 10.6), (1.3, 12.1), (.35, 13.3), (.05, 13.6)], mt=RED, seg=20); door(b, (0, .2, 3.32), 1.7, 2.9, col="#6a8fc0")
    for y, a in ((4.6, 0), (7.2, .0), (5.6, 2.2), (5.6, -2.2)): r = lerp(3.3, 2.2, y / 9.5); window(b, (math.sin(a) * r, y - .5, math.cos(a) * r), .9, 1.1, ry=a, box=False)
    b.cyl(.34, .3, 1.7, (0, 10.6, 1.7), BEAM, (math.pi / 2, 0, 0), seg=10); b.done()
    b = Build("sails", 58); b.sph(.5, (0, 0, .1), BEAM, seg=12, rings=8)
    for i in range(4):
        b.push((0, 0, 0), (0, 0, i * math.pi / 2)); b.box((.22, 7.2, .2), (0, 3.7, 0), BEAM, bevel=.04); [b.box((1.75, .08, .08), (.85, 1.6 + k * .92, .02 + .02 * k), BEAM, bevel=0) for k in range(7)]; b.box((.08, 5.6, .08), (1.68, 4.35, .08), BEAM, bevel=0)
        b.grid(lambda u, v: (.12 + u * 1.55, 1.65 + v * 5.4, .1 + .2 * math.sin(u * math.pi) * math.sin(v * math.pi)), 4, 8, CREAM, two=True); b.pop()
    b.done(ground=False)
    b = Build("balloon", 59); n = 32; prof = [(.55, -5.2), (1.2, -4.4), (2.6, -2.6), (3.8, -.4), (4.2, 1.5), (3.9, 3.2), (2.9, 4.6), (1.5, 5.4), (.001, 5.7)]
    a = -np.arange(n) / n * TAU; cols = [hexc(c) for c in ("#ff8f7a", "#fff2dc", "#ffc45e", "#fff2dc")]; R = [np.stack([np.cos(a) * r, np.full(n, y), np.sin(a) * r], 1) for r, y in prof]; c = np.tile(np.array([cols[(i // 2) % 4] for i in range(n)]), (len(R), 1)); b.ring_mesh(R, Mt("fabric", "#ffffff"), cap0=False, cap1=False, col=c, urep=16)
    b.box((1.5, 1.2, 1.5), (0, -8., 0), Mt("thatch", "#c99a5c", tile=1.2), bevel=.12); b.tube([(math.cos(q) * .95, -7.36, math.sin(q) * .95) for q in np.arange(16) / 16 * TAU], .1, LOG, seg=6, closed=True); [beam(b, (x * .7, -7.4, z * .7), (x * .5, -5.1, z * .5), .05, ROPE) for x in (-1, 1) for z in (-1, 1)]; b.cyl(.2, .3, .4, (0, -6.2, 0), BRASS, seg=10); b.sph(.28, (0, -5.6, 0), Mt("lantern", "#ffb347", emit=1.), seg=8, rings=6, scale=(1, 1.7, 1)); b.done(ground=False, ao=(14, 2))
    b = Build("fence", 60)
    for x in (-1.5, 1.5): b.box((.22, 1.5, .22), (x, .65, 0), LOG, bevel=.05, r=(0, 0, x * .02))
    for y in (.55, 1.05): b.box((3.4, .15, .1), (0, y, .12), LOG, r=(0, 0, b.r.uniform(-.02, .02)), bevel=.03)
    b.done()
    b = Build("barrel", 61); b.lathe([(.42, 0), (.55, .35), (.58, .6), (.55, .85), (.42, 1.2), (.38, 1.16), (.001, 1.14)], mt=WOOD, seg=18, cap0=True, urep=2); [b.lathe([(r, y), (r + .02, y + .02), (r + .02, y + .1), (r, y + .12)], mt=IRON, seg=18) for r, y in ((.5, .16), (.51, .92))]; b.done()
    b = Build("crate", 62); b.box((1., 1., 1.), (0, .5, 0), PALEW, bevel=.03); [b.box(s, p, BEAM, bevel=.02) for s, p in [((1.06, .14, 1.06), (0, .07, 0)), ((1.06, .14, 1.06), (0, .93, 0)), ((.14, 1., 1.06), (.46, .5, 0)), ((.14, 1., 1.06), (-.46, .5, 0))]]; b.done()
    b = Build("hay", 63); b.push((0, .8, 0), (0, 0, math.pi / 2)); b.lathe([(.001, -.7), (.75, -.7), (.8, -.62), (.8, .62), (.75, .7), (.001, .7)], mt=Mt("thatch", "#ffe9b0"), seg=22); b.pop(); b.done()
    b = Build("pumpkin", 64)
    for x, z, k in ((0, 0, 1.), (.95, .3, .65), (-.7, .55, .5)): b.tube([(x, y * k, z) for y in (0, .1, .35, .62, .72)], [.2 * k, .5 * k, .62 * k, .42 * k, .1 * k], Mt("gloss", "#f08a2c"), seg=20, mod=lambda i, a: 1 - .13 * np.abs(np.sin(a * 4)) ** 3); b.tube([(x, .68 * k, z), (x + .05, .85 * k, z), (x + .14, .95 * k, z)], [.07 * k, .05 * k, .05 * k], STEM2, seg=6)
    b.done()
    b = Build("snowman", 65); S = Mt("snow", "#ffffff"); [b.sph(r, (0, y, 0), S, seg=20, rings=14, scale=(1, .92, 1)) for r, y in ((1., .8), (.72, 2.05), (.5, 3.0))]; [b.sph(.06, (x, 3.12, .44), Mt("gloss", "#1a1a20"), seg=8, rings=5) for x in (-.17, .17)]; b.cyl(.09, .01, .55, (0, 3.0, .45), Mt("flat", "#ff8c2e"), (math.pi / 2, 0, 0), seg=8); [b.sph(.06, (0, y, .7), Mt("gloss", "#1a1a20"), seg=8, rings=5) for y in (1.85, 2.1, 2.35)]
    b.tube([(math.cos(a) * .52, 2.62 + .04 * math.sin(a * 3), math.sin(a) * .52) for a in np.arange(18) / 18 * TAU], .13, Mt("fabric", "#e0485a"), seg=7, closed=True); b.box((.24, .8, .1), (.3, 2.25, .52), Mt("fabric", "#e0485a"), r=(.1, 0, -.12), bevel=.03); b.cyl(.62, .62, .07, (0, 3.36, 0), Mt("fabric", "#33324a"), seg=18, bevel=.02); b.cyl(.4, .37, .55, (0, 3.4, 0), Mt("fabric", "#33324a"), seg=18, bevel=.04)
    for s in (-1, 1): b.tube([(s * .6, 2.2, 0), (s * 1.15, 2.55, .1), (s * 1.5, 2.95, .1)], [.05, .04, .025], LOG, seg=5); b.tube([(s * 1.15, 2.55, .1), (s * 1.45, 2.5, .15)], [.03, .015], LOG, seg=4)
    b.done()
    b = Build("campfire", 66); [b.sph(.24, (math.cos(a) * .95, .1, math.sin(a) * .95), SLAB, seg=8, rings=6, scale=(1, .8, .9)) for a in np.arange(9) / 9 * TAU]
    for i in range(5): a = i / 5 * TAU; beam(b, (math.cos(a) * .7, .1, math.sin(a) * .7), (math.cos(a + .3) * .08, .85, math.sin(a + .3) * .08), .17, Mt("grain", "#6b4a33"))
    for i in range(4): a = i / 4 * TAU; b.sph(.24, (math.cos(a) * .12, .45 + .18 * (i % 2), math.sin(a) * .12), Mt("lantern", "#ff9a3c", emit=1.), seg=8, rings=7, scale=(.9, 1.9, .9))
    b.done()
    b = Build("cone", 67); b.box((.62, .07, .62), (0, .035, 0), Mt("rubber", "#26262c"), bevel=.02); b.lathe([(.24, .06), (.15, .42)], mt=Mt("gloss", "#ff7a2a"), seg=14); b.lathe([(.153, .42), (.115, .6)], mt=Mt("gloss", "#ffffff"), seg=14); b.lathe([(.117, .6), (.04, .92), (.001, .93)], mt=Mt("gloss", "#ff7a2a"), seg=14); b.done()
    b = Build("coin", 68); b.push((0, 0, 0), (math.pi / 2, 0, 0)); b.lathe([(.001, -.05), (.42, -.05), (.44, -.09), (.54, -.09), (.56, -.06), (.56, .06), (.54, .09), (.44, .09), (.42, .05), (.001, .05)], mt=GOLDM, seg=22); b.pop(); [text(b, "S", .66, (0, 0, z), Mt("gold", "#c98a22"), .03, ry=ry) for z, ry in ((.06, 0), (-.06, math.pi))]; b.done(ao=None)
    b = Build("bug", 69); M = Mt("glow", "#ffffff", emit=.8); b.sph(.36, (0, 0, -.05), M, seg=14, rings=9, scale=(1, .72, 1.25)); b.sph(.2, (0, .02, .42), Mt("gloss", "#2a2036"), seg=10, rings=7); [b.sph(.06, (x, .1, .58), Mt("glow", "#ffffff", emit=1.), seg=7, rings=5) for x in (-.1, .1)]; b.box((.03, .04, .85), (0, .25, -.05), Mt("gloss", "#2a2036"), bevel=0)
    for s in (-1, 1): [b.tube([(s * .28, -.05, z), (s * .55, .08, z + .05), (s * .66, -.26, z + .08)], [.035, .03, .015], Mt("gloss", "#2a2036"), seg=5) for z in (-.3, 0, .25)]; b.tube([(s * .07, .12, .52), (s * .16, .34, .68), (s * .26, .4, .72)], [.02, .015, .02], Mt("gloss", "#2a2036"), seg=4)
    b.done(ao=None)
    # football: panels painted from the real icosahedron pattern
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.6); V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); ph = (1 + 5 ** .5) / 2
    ic = np.array([norm(q) for q in [(0, s, t * ph) for s in (1, -1) for t in (1, -1)] + [(s, t * ph, 0) for s in (1, -1) for t in (1, -1)] + [(t * ph, 0, s) for s in (1, -1) for t in (1, -1)]]); C = np.array([V[f].mean(0) for f in F]); C /= np.linalg.norm(C, axis=1)[:, None]; m = (C @ ic.T).max(1) > .93
    b = Build("football", 70)
    for w, mt in ((m, Mt("gloss", "#22202c")), (~m, Mt("gloss", "#ffffff"))): b.raw(V, [f for f, k in zip(F, w) if k], mt)
    b.done(ao=None, smooth=180)


STEM2 = Mt("flat", "#6d8a3c")


def hangs():
    b = Build("boombox", 81); D = Mt("gloss", "#2e2a40"); b.box((1.7, .95, .5), (0, .5, 0), D, bevel=.08); [b.lathe([(.3, 0), (.34, .02), (.34, .06), (.28, .06), (.2, .02), (.001, .05)], (x, .46, .25), Mt("chrome", "#d8d8e2"), (math.pi / 2, 0, 0), 20) for x in (-.5, .5)]; b.box((.42, .26, .04), (0, .62, .26), Mt("glow", "#6cf0ff", emit=.7), bevel=.02); [b.box((.08, .07, .05), (-.18 + i * .12, .34, .26), Mt("glow", c, emit=.6), bevel=.01) for i, c in enumerate(("#ff6f91", "#ffd166", "#6cf0a8", "#a78bff"))]; b.tube([(-.6, .95, 0), (-.55, 1.22, 0), (.55, 1.22, 0), (.6, .95, 0)], .05, Mt("chrome", "#d8d8e2"), seg=8); b.done()
    b = Build("stumps", 82); [b.cyl(.05, .05, 1.35, (x, 0, 0), PALEW, seg=8) for x in (-.2, 0, .2)]; [b.box((.24, .05, .06), (x, 1.37, 0), PALEW, bevel=.01) for x in (-.11, .11)]; b.done()
    b = Build("bat", 83); b.box((.22, 1.0, .12), (0, -.95, 0), PALEW, bevel=.04); b.cyl(.045, .045, .5, (0, -.47, 0), Mt("rubber", "#c0392b"), seg=8); b.done(ground=False)
    b = Build("chaitable", 84); b.cyl(1., 1., .1, (0, 1.12, 0), WOOD, seg=24, bevel=.03); b.cyl(.1, .1, 1.1, (0, .04, 0), IRON, seg=10); b.lathe([(.55, 0), (.5, .08), (.1, .12)], mt=IRON, seg=16, cap0=True); [b.lathe([(.08, 0), (.12, .24), (.1, .24), (.08, .18), (.001, .18)], (math.cos(a) * .5, 1.22, math.sin(a) * .5), Mt("gloss", "#c98a52"), seg=10, cap0=True) for a in np.arange(3) / 3 * TAU]; b.lathe([(.18, 0), (.24, .12), (.2, .32), (.08, .4), (.001, .44)], (0, 1.22, 0), BRASS, seg=16, cap0=True); b.tube([(.2, 1.35, 0), (.36, 1.42, 0), (.42, 1.56, 0)], [.045, .035, .025], BRASS, seg=7); b.done()
    b = Build("phone", 85); b.box((.42, .75, .06), mt=Mt("gloss", "#1b1b24"), bevel=.025); b.box((.36, .64, .02), (0, 0, .032), Mt("glow", "#9ed7ff", emit=.5), bevel=0); b.done(ao=None)
    b = Build("mat", 86); b.box((1.3, .05, 2.7), (0, .03, 0), Mt("fabric", "#ffffff"), bevel=.015); b.done()
    b = Build("drum", 87); b.push((0, .75, 0), (math.pi / 2 - .2, 0, 0)); b.cyl(.75, .75, .6, (0, -.3, 0), Mt("gloss", "#d8434f"), seg=26); [b.lathe([(.75, y), (.8, y), (.8, y + .07), (.75, y + .07)], mt=Mt("chrome", "#d8d8e2"), seg=26) for y in (-.32, .25)]; b.lathe([(.001, .31), (.74, .31)], mt=Mt("flat", "#fff6e8"), seg=26); b.pop()
    for x, z, y in ((-.8, .25, 1.25), (.8, .25, 1.25)): b.cyl(.34, .34, .3, (x, y, z), Mt("gloss", "#f3b94d"), seg=18, bevel=.02); b.cyl(.03, .03, y, (x, 0, z), IRON, seg=6)
    for x, y in ((-1.25, 2.05), (1.25, 2.2)): b.lathe([(.001, .05), (.1, .04), (.5, -.03), (.5, -.045), (.001, .0)], (x, y, -.1), BRASS, seg=20); b.cyl(.025, .025, y, (x, 0, -.1), IRON, seg=6)
    b.done()
    b = Build("guitar", 88); body = [(math.cos(t) * (.42 + .1 * math.cos(2 * t) ** 2) * (1 if math.sin(t) < .1 else .82), math.sin(t) * .58) for t in np.arange(26) / 26 * TAU]; b.extrude(body, .16, mt=Mt("gloss", "#c8752e"), bevel=.03); b.lathe([(.001, 0), (.15, 0)], (0, .1, .085), Mt("flat", "#2a1a12"), (math.pi / 2, 0, 0), 16); b.box((.13, 1.35, .08), (0, 1.1, .06), Mt("grain", "#6b4630"), bevel=.015); b.box((.22, .36, .07), (0, 1.88, .05), Mt("gloss", "#2a1a12"), bevel=.02); b.done(ground=False)
    b = Build("mic", 89); b.cyl(.03, .03, 2.25, mt=IRON, seg=8); b.lathe([(.4, 0), (.38, .06), (.04, .1)], mt=IRON, seg=16, cap0=True); b.sph(.13, (0, 2.36, .06), Mt("chrome", "#b8b8c4"), seg=12, rings=8); b.done()


def boats():
    def hull(b, L, W, H, mt, trim, n=16):
        S = []
        for i in range(n + 1):
            t = i / n * 2 - 1; w = W / 2 * max(.02, (1 - abs(t) ** 2.4)) ** .8; y0 = H * .62 * abs(t) ** 3; S.append((t * L / 2, w, y0, H + H * .55 * t ** 4))
        for side in (0, 1):
            k = .9 if side else 1.
            def f(u, v, k=k): i = u * n; a = int(min(i, n - 1)); g = i - a; z, w, y0, y1 = [lerp(S[a][q], S[a + 1][q], g) for q in range(4)]; an = lerp(-math.pi / 2, math.pi / 2, v); return (math.sin(an) * w * k, (y0 + (1 - k) * .6) + (y1 - y0) * abs(math.sin(an)) ** 1.7, z * (1 if k == 1 else .97))
            b.grid(f, n, 12, mt if side == 0 else DARKW, flip=side == 1)
        for s in (-1, 1): b.tube([(s * q[1], q[3], q[0]) for q in S], .09, trim, seg=6)
    b = Build("sailboat", 91); hull(b, 9.5, 2.9, 1.15, Mt("planks", "#c65348", tile=1.8), Mt("grain", "#fff0d8")); [b.box((2.3, .1, .5), (0, .95, z), WOOD, bevel=.03) for z in (-2., .3, 2.4)]; b.cyl(.15, .1, 7.6, (0, .2, .8), LOG, seg=10)
    b.push((0, 6.6, .8), (.45, 0, 0)); b.tube([(0, 0, -3.4), (0, .15, 0), (0, 0, 3.6)], [.06, .1, .05], LOG, seg=7); b.pop()
    def sail(u, v): z = lerp(-2.9, 3.7, u); top = 6.6 - .48 * (z - .1); return (.45 * math.sin(u * math.pi) * math.sin(v * math.pi * .9 + .2) + .1, lerp(top - .1, 1.75 + .5 * (1 - u), v), .8 + z * lerp(1, .82, v))
    cream, red = hexc("#fff1d6"), hexc("#d8433c"); nu, nv = 22, 18; U = [(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; V = np.array([sail(*q) for q in U]); col = [red if abs(math.hypot((u * 5) % 1 - .5, (v * 5) % 1 - .5) - .3) < .1 else cream for u, v in U]
    F = [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i] for j in range(nv) for i in range(nu)]; uv = [[(V[k][2] / 1.4, V[k][1] / 1.4) for k in q] for q in F]; m = Mt("fabric", "#ffffff"); b.add(V, F, uv, m, .25, True, np.array(col)); b.add(V, [q[::-1] for q in F], [q[::-1] for q in uv], m, .25, True, np.array(col))
    for s in (-1, 1): b.lathe([(.001, .0), (.16, .0), (.2, .03)], (s * 1.18, 1.02, 3.25), Mt("flat", "#ffffff"), (0, 0, -s * math.pi / 2), 14); b.sph(.09, (s * 1.24, 1.02, 3.25), Mt("gloss", "#1a1a22"), seg=8, rings=6)
    b.done(ground=False)
    b = Build("rowboat", 92); hull(b, 4.6, 1.8, .75, Mt("planks", "#5fa3b8", tile=1.6), Mt("grain", "#fff0d8"), 12); [b.box((1.4, .08, .36), (0, .55, z), WOOD, bevel=.02) for z in (-.9, .7)]
    for s in (-1, 1): beam(b, (s * .5, .75, -.2), (s * 1.9, .35, .7), .06, LOG); b.box((.24, .05, .7), (s * 2.1, .28, .86), LOG, r=(0, s * 1.0, 0), bevel=.02)
    b.done(ground=False)


def build():
    group("HQ and shrines"); hq(); shrines(); group("Places"); places(); group("Props"); props(); hangs(); boats()


if __name__ == "__main__":
    build(); export("/home/claude/wip/build.pack")
