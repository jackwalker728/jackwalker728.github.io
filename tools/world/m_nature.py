"""Plants, rocks, displaced cliffs and floating islands."""
from kit import *
from m_trees import GOLD, turn

ROCK, SAND, MOSSY, ICE = Mt("rock", "#d9d2c8", moss=.75), Mt("sandstone", "#f4e3cf", moss=.35), Mt("rock", "#cfcdbf", moss=1.), Mt("ice", "#e6f6ff", moss=.5)
STEM = Mt("flat", "#6f9a4a")


# ------------------------------------------------------------------ small plants (alpha-masked cards)
def fern(name, seed, n=9, L=1.5, col=(1, 1, 1), arch=1.):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(n):
        a = i * GOLD + r.uniform(-.2, .2); l = L * r.uniform(.75, 1.1); e = lerp(1.25, .55, i / n)
        o = np.array([math.cos(a), 0, math.sin(a)])
        P = [o * (.04 + math.cos(e) * l * u) + np.array([0, l * (math.sin(e) * u * 1.05 - .62 * arch * u * u), 0]) for u in np.linspace(0, 1, 6)]
        b.frond("fern", P, l * .46, wind=(.05, .42), ao=(.42, 1.), vfold=.22, col=[c * r.uniform(.85, 1.1) for c in col])
    b.done()


def tropic(name, seed, n=8, L=2.6):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(n):
        a = i * GOLD; l = L * r.uniform(.7, 1.1); e = lerp(1.35, .6, i / n); o = np.array([math.cos(a), 0, math.sin(a)])
        stem = [o * .05 * u + np.array([0, l * .35 * u, 0]) + o * math.cos(e) * l * .3 * u for u in (0, .5, 1)]
        b.tube(stem, [.05, .04, .03], STEM, seg=5, wind=[0, .1, .2])
        s = stem[-1]; P = [s + o * math.cos(e) * l * .8 * u + np.array([0, l * (math.sin(e) * .75 * u - .55 * u * u), 0]) for u in np.linspace(0, 1, 5)]
        b.frond("tropic", P, l * .4, wind=(.2, .5), ao=(.55, 1.), vfold=.2, col=[r.uniform(.8, 1.1)] * 3)
    b.done()


def tuft(name, cell, seed, n=3, w=1., h=.9, col=(1, 1, 1), wind=.32, spread=.12):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(n):
        a = i * math.pi / n + r.uniform(-.2, .2); ux = np.array([math.cos(a), 0, math.sin(a)])
        b.card(cell, (r.uniform(-spread, spread), -.03, r.uniform(-spread, spread)), ux, (r.uniform(-.08, .08), 1, r.uniform(-.08, .08)), w, h * r.uniform(.9, 1.1), nrm=(ux[2] * .2, 1, -ux[0] * .2), col=[c * r.uniform(.9, 1.1) for c in col], wind=(0, 0, wind, wind), pivot=0)
    b.done()


def bush(name, seed, cells=("bush",), R=.95, n=26, col=(1, 1, 1), size=1.05, flat=.8, dots=None):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(n):
        z = 1 - (i + .5) / n * 1.05; q = math.sqrt(max(0, 1 - z * z)); a = i * GOLD
        o = np.array([math.cos(a) * q, z * flat, math.sin(a) * q]); at = o * R * r.uniform(.55, .85) + np.array([0, R * flat * .55, 0])
        fc = norm(o + np.array([r.gauss(0, .4), r.gauss(0, .3), r.gauss(0, .4)])); ax = norm(np.cross(fc, [r.gauss(0, 1), .2, r.gauss(0, 1)])); s = size * r.uniform(.8, 1.2)
        b.puff(r.choice(cells), at, ax, np.cross(fc, ax), s, norm(o + [0, .45, 0]), col=[c * r.uniform(.85, 1.12) for c in col], ao=clamp(.45 + at[1] / R * .5), wind=.2)
    if dots:
        for i in range(16): a, z = r.random() * TAU, r.uniform(.25, 1); q = math.sqrt(1 - z * z); b.sph(.075, (math.cos(a) * q * R * 1.05, z * flat * R + R * flat * .5, math.sin(a) * q * R * 1.05), Mt("gloss", dots), seg=5, rings=3)
    b.done(ao=None)


def cactus(name, seed, H=4., arms=2, r0=.42):
    b, r = Build(name, seed), random.Random(seed)
    g = Mt("flat", "#5f9350", jitter=.08); rib = lambda i, a: 1 + .1 * np.abs(np.cos(a * 5)) ** .6 - .05
    def col(p0, pts, rad):
        P = [np.array(p0) + q for q in pts]; b.tube(P, rad, g, seg=15, cap0=False, mod=rib)
        t = P[-1]; b.sph(rad[-1] * 1.02, t, g, seg=15, rings=4, y0=0, scale=(1, .8, 1))
        for i in range(4): a = i / 4 * TAU + r.random(); b.sph(.09, t + [math.cos(a) * rad[-1] * .6, rad[-1] * .62, math.sin(a) * rad[-1] * .6], Mt("flat", "#ff7fa8"), seg=6, rings=3)
    col((0, -.1, 0), [np.array([0, H * u, 0]) for u in np.linspace(0, 1, 8)], [r0 * (.86 + .2 * math.sin(math.pi * min(1, u * 1.1 + .1))) for u in np.linspace(0, 1, 8)])
    for i in range(arms):
        a = i * math.pi + r.uniform(-.4, .4); y, l, h = H * r.uniform(.32, .55), r.uniform(.75, 1.), H * r.uniform(.25, .42); o = np.array([math.cos(a), 0, math.sin(a)])
        P = [o * r0 * .6 + [0, y, 0], o * (r0 + l * .55) + [0, y + .05, 0], o * (r0 + l * .92) + [0, y + .28, 0], o * (r0 + l) + [0, y + .7, 0], o * (r0 + l) + [0, y + .7 + h * .5, 0], o * (r0 + l) + [0, y + .7 + h, 0]]
        col((0, 0, 0), P, [r0 * .58] * 6)
    b.done(smooth=60)


def pear(name, seed):     # prickly pear
    b, r = Build(name, seed), random.Random(seed); g = Mt("flat", "#6fa35a", jitter=.1)
    def pad(p, d, L, lv):
        x = norm(np.cross(d, [r.gauss(0, .3), .1, 1])); n = np.cross(x, d); M = np.stack([x, d, n], 1)
        b.push(p, M); b.sph(L * .5, (0, L * .5, 0), g, seg=10, rings=7, scale=(.86, 1, .24))
        for i in range(5): a = lerp(.4, 2.7, i / 4); b.sph(.06, (math.cos(a) * L * .43, L * .5 + math.sin(a) * L * .5, 0), Mt("flat", "#e0507a"), seg=5, rings=3)
        b.pop()
        if lv:
            for q in (-1, 1): pad(p + d * L * .86 + x * q * L * .22, turn(norm(d + x * q * .75), r.uniform(0, .3), r.random() * 6), L * r.uniform(.72, .88), lv - 1)
    for i in range(3): a = i * 2.1; pad(np.array([math.cos(a) * .3, -.1, math.sin(a) * .3]), norm([math.cos(a) * .4, 1, math.sin(a) * .4]), .95, 2 if i == 0 else 1)
    b.done(smooth=60)


def mushroom(name, seed, H=.5, R=.42, capc="#d9503f", spots="#fff4e6", glow=0., n=1, spread=0., shape=.62, stem="#f3e6d2", gill=None, seg=22):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(n):
        k = 1 if i == 0 else r.uniform(.35, .7); a = i * GOLD; at = np.array([math.cos(a), 0, math.sin(a)]) * spread * (0 if i == 0 else r.uniform(.6, 1.1)); h, R1 = H * k, R * k
        ln = r.uniform(-.12, .12) * h; top = at + [ln, h, ln * .5]; sm = Mt("glow" if glow else "flat", stem, emit=glow * .22)
        b.tube([at - [0, .1 * h, 0], at + [ln * .2, h * .35, 0], at + [ln * .6, h * .7, ln * .3], top + [0, R1 * .12, 0]], [R1 * .36, R1 * .23, R1 * .2, R1 * .24], sm, seg=max(8, seg // 2), cap0=False, wind=[0, .05, .1, .14])
        prof = [(R1 * .22, 0), (R1 * .7, -R1 * .02), (R1 * .97, R1 * .02), (R1 * 1.02, R1 * .1)] + [(R1 * 1.0 * math.cos(t) ** .8, R1 * (.1 + shape * math.sin(t))) for t in np.linspace(.15, math.pi / 2, 8 if n == 1 else 5)]
        b.push(top, (r.uniform(-.1, .1), 0, r.uniform(-.12, .12)))
        b.lathe(prof[:4], mt=Mt("glow" if glow else "flat", gill or "#f2dcc0", emit=glow * .8), seg=seg, wind=.14)
        b.lathe(prof[3:], mt=Mt("glow" if glow else "gloss", capc, emit=glow * .42, moss=0 if glow else .1), seg=seg, wind=.14)
        for q in range(9 if n == 1 else 6 if R1 > .2 else 3):
            t, z = q * GOLD, .25 + .7 * ((q * .618) % 1); rr = R1 * math.cos(z * 1.45) ** .8; y = R1 * (.1 + shape * math.sin(z * 1.45)); nr = norm([math.cos(t) * rr, y * 1.4, math.sin(t) * rr])
            s = R1 * r.uniform(.07, .16); X = norm(np.cross(nr, [0.1, 0, 1])); b.push((math.cos(t) * rr, y, math.sin(t) * rr), np.stack([X, nr, np.cross(X, nr)], 1)); b.sph(s, mt=Mt("glow" if glow else "flat", spots, emit=glow), seg=7 if n == 1 else 5, rings=3 if n == 1 else 2, scale=(1, .35, 1), y0=0); b.pop()
        b.pop()
    b.done(smooth=60)


def crystal(name, seed, n=7, H=2.2, col="#8fe3ff", emit=.55):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(n):
        k = 1 if i == 0 else r.uniform(.3, .75); a = i * GOLD; tilt = 0 if i == 0 else r.uniform(.25, .75); h, w = H * k, H * .15 * k * r.uniform(.8, 1.25)
        b.push((math.cos(a) * w * 1.6 * (i > 0), -.15, math.sin(a) * w * 1.6 * (i > 0)), (math.sin(a) * tilt, r.random() * 3, -math.cos(a) * tilt))
        m = Mt("crystal", col, emit=emit, jitter=.12)
        for (r0, y0, r1, y1) in [(w * .8, 0, w, h * .62), (w, h * .62, .01, h)]:
            A = -np.arange(6) / 6 * TAU
            for j in range(6):
                q = [(math.cos(A[j]) * r0, y0, math.sin(A[j]) * r0), (math.cos(A[(j + 1) % 6]) * r0, y0, math.sin(A[(j + 1) % 6]) * r0), (math.cos(A[(j + 1) % 6]) * r1, y1, math.sin(A[(j + 1) % 6]) * r1), (math.cos(A[j]) * r1, y1, math.sin(A[j]) * r1)]
                b.add(q, [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], m, smooth=False)
        b.pop()
    b.done(smooth=10, ao=(12, 1.2))


def lotus(name, seed):
    b, r = Build(name, seed), random.Random(seed)
    for i in range(6):
        a = i * GOLD; q = 0 if i == 0 else r.uniform(.8, 1.5); s = r.uniform(.8, 1.3); b.card("lily", (math.cos(a) * q, .03 + i * .004, math.sin(a) * q), (math.cos(a * 3), 0, math.sin(a * 3)), (-math.sin(a * 3), 0, math.cos(a * 3)), s, s, nrm=(0, 1, 0), wind=(0, 0, 0, 0))
    for (x, z, k) in [(.1, 0, 1.), (1.05, .7, .7)]:
        for ring, (cnt, el, L) in enumerate([(9, .35, .42), (8, .8, .38), (5, 1.2, .3)]):
            for i in range(cnt):
                a = i / cnt * TAU + ring * .3; o = np.array([math.cos(a), 0, math.sin(a)]); d = norm(o * math.cos(el) + [0, math.sin(el), 0]); sd = np.cross(d, o + [0, .01, 0]); sd = np.array([-o[2], 0, o[0]])
                b.card("petal", np.array([x, .1, z]) + o * .04, sd, d, .24 * k, L * k, nrm=norm(d + [0, 1, 0]), col=[1.0, .82 + ring * .09, .95], wind=(0, 0, .03, .03), pivot=0)
        b.sph(.07 * k, (x, .16, z), Mt("flat", "#f5c944"), seg=8, rings=5)
    b.done(ao=None)


def vines():
    r = random.Random(5)
    for n, (w, h, k) in enumerate([(1.5, 3.0, 3), (2.6, 5.2, 5), (1.1, 1.8, 2)]):    # hanging curtains for cliffs, arches and islands; top edge at y = 0
        b = Build(f"vine{n + 1}", n)
        for i in range(k):
            x = (i / max(1, k - 1) - .5) * (w - .6); l = h * r.uniform(.65, 1.); a = r.uniform(-.35, .35)
            ux = np.array([math.cos(a), 0, math.sin(a)]); P = [np.array([x, .1, .02 * i]), np.array([x, -l * .33, .16]), np.array([x + .04, -l * .7, .1]), np.array([x, -l, .16])]
            b.frond("vine", P, min(1.35, l * .5), up=np.cross(ux, [0, 1, 0]), wind=(0, .4), ao=(.65, 1.), alongv=True, col=[r.uniform(.8, 1.1)] * 3)
            Q = b.L[-1]; b.L[-1] = (*Q[:3], np.tile(norm([0, .55, 1.]), (len(Q[0]), 1)), *Q[4:])
        b.done()


# ------------------------------------------------------------------ rocks: subdivided, then displaced
def ico(sub):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); bm.verts.index_update()
    V, F = np.array([v.co[:] for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]; bm.free(); return V, F


def decimate(V, F, ratio):
    """Blender's own decimate modifier: keeps the carved shapes, drops flat triangles"""
    me = bpy.data.meshes.new("tmp"); me.from_pydata(V.tolist(), [], F); o = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh()
    co = np.empty(len(ev.vertices) * 3, np.float32); ev.vertices.foreach_get("co", co); P = [list(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(o); return co.reshape(-1, 3).astype(float), P


def carve(p, seed, k=1., crack=.16, chip=.12):
    """displacement for cliffs: chiselled blocks, rock layers, and dark fractures cut inwards. Returns offset along the normal and a cavity mask."""
    w = p + np.stack([fbm3(p, .5 / k, seed + q, 3) for q in range(3)], 1) * .55 * k
    a, ea = facet3(w, .42 / k, seed, (1, 1.5, 1), .5); b, eb = facet3(w, 1.15 / k, seed + 3, (1, 1.3, 1), .4)
    cut = np.exp(-(ea / .085) ** 2) * sstep(-.35, .25, fbm3(p, .28 / k, seed + 9, 2)); fine = np.exp(-(eb / .07) ** 2) * .45
    layer = np.abs(((p[:, 1] + .35 * k * fbm3(p, .5 / k, seed + 4, 3)) / (.95 * k)) % 1 - .5) * 2
    return (a * .3 + b * chip + fbm3(p, 1.6 / k, seed + 6, 3) * .1 - cut * crack * 2.2 - fine * crack * .6 + sstep(.0, .5, layer) * .1) * k, np.clip(cut + fine * .5, 0, 1)


def rock(name, seed, S=(1, .8, 1), mt=ROCK, sub=5, ratio=.09, flatb=-.25, amp=.34, tri=True, **k):
    V, F = ico(sub); r = np.random.RandomState(seed)
    P = V * np.array(S); q = V * 1.25 * max(S)
    d, cav = carve(q + seed * 3.1, seed, max(S) * .62)
    P = P + V * d[:, None] * amp * 1.6 / max(S) * np.array(S).mean() + V * (fbm3(V, .8, seed + 30, 2) * .35)[:, None] * np.array(S)
    y0 = P[:, 1].min() * .55; P[:, 1] = np.maximum(P[:, 1] - y0 + flatb * S[1], flatb * S[1])
    P, F = decimate(P, F, ratio)
    b = Build(name, seed); b.meta["rock"] = 1; b.raw(P, F, mt); b.done(smooth=32, ao=(22, max(S) * .9), ao_min=.35, **k)


def slab(name, seed, w, h, d, mt=ROCK, res=.2, ratio=.3, shape=None, crack=.2, amp=1., top=None):
    """free-standing cliff block: a dense box pushed in and out by the carve map"""
    V, F, idx = [], [], {}
    nx, ny, nz = [max(2, int(round(x / res))) for x in (w, h, d)]
    def vid(i, j, k):
        if (i, j, k) not in idx: idx[(i, j, k)] = len(V); V.append((i / nx - .5, j / ny, k / nz - .5))
        return idx[(i, j, k)]
    for i in range(nx):
        for j in range(ny): F += [[vid(i, j, nz), vid(i + 1, j, nz), vid(i + 1, j + 1, nz), vid(i, j + 1, nz)], [vid(i + 1, j, 0), vid(i, j, 0), vid(i, j + 1, 0), vid(i + 1, j + 1, 0)]]
        for k in range(nz): F.append([vid(i, ny, k + 1), vid(i + 1, ny, k + 1), vid(i + 1, ny, k), vid(i, ny, k)])
    for k in range(nz):
        for j in range(ny): F += [[vid(nx, j, k + 1), vid(nx, j, k), vid(nx, j + 1, k), vid(nx, j + 1, k + 1)], [vid(0, j, k), vid(0, j, k + 1), vid(0, j + 1, k + 1), vid(0, j + 1, k)]]
    U = np.array(V); a, y = np.arctan2(U[:, 2], U[:, 0]), U[:, 1]
    m = np.maximum(np.abs(U[:, 0]), np.abs(U[:, 2])) * 2; rd = np.hypot(U[:, 0], U[:, 2]) + 1e-6
    sq = lerp(1, m * .5 / rd, .62)                                              # rounder than a box
    P = np.stack([U[:, 0] * w * sq, y * h, U[:, 2] * d * sq], 1)
    if shape: P = shape(P, U)
    N = np.stack([np.cos(a), np.zeros(len(a)), np.sin(a)], 1) * sstep(.0, .4, m)[:, None] + np.array([0, 1, 0]) * (sstep(.985, 1, y) * .6)[:, None]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-6
    off, cav = carve(P + seed * 5.3, seed, 1.7 * amp, crack); P = P + N * off[:, None]
    P, F = decimate(P, F, ratio); b = Build(name, seed); b.meta["rock"] = 1; b.raw(P, F, mt); return b


def rocks():
    group("Rocks and cliffs")
    rock("rock1", 1, (1, .75, .9)); rock("rock2", 2, (.8, 1.15, .75)); rock("rock3", 3, (1.35, .6, 1.)); rock("pebble", 4, (.42, .28, .36), sub=3, ratio=.45)
    rock("boulder1", 5, (2.5, 2.1, 2.2), sub=6, ratio=.045); rock("boulder2", 6, (3.4, 2.6, 2.6), sub=6, ratio=.045)
    rock("sandrock1", 7, (1.4, .8, 1.1), SAND); rock("sandrock2", 8, (2.6, 1.9, 2.2), SAND, sub=6, ratio=.04)
    rock("icerock1", 9, (1.2, 1.25, 1.1), ICE)
    def spire(P, U): y = U[:, 1]; k = 1 - .62 * y ** 1.2 + .1 * np.sin(y * 9); return np.stack([P[:, 0] * k + y * 1.1, P[:, 1], P[:, 2] * k], 1)
    slab("crag1", 11, 9, 11, 6, shape=lambda P, U: np.stack([P[:, 0] * (1 - .34 * U[:, 1]), P[:, 1] * (1 + .16 * np.sin(U[:, 0] * 5)), P[:, 2] * (1 - .28 * U[:, 1])], 1), res=.3, ratio=.2).done(smooth=34, ao=(24, 2.6), ao_min=.3)
    slab("crag2", 12, 5.5, 14, 5, shape=spire, res=.3, ratio=.2).done(smooth=34, ao=(24, 2.6), ao_min=.3)
    def mesa(P, U): y = U[:, 1]; k = 1.12 - .3 * sstep(.05, .5, y) + .1 * sstep(.62, .8, y) - .09 * sstep(.95, 1, y); return np.stack([P[:, 0] * k, P[:, 1], P[:, 2] * k], 1)
    slab("mesa1", 13, 15, 13, 12, SAND, shape=mesa, res=.42, ratio=.2, crack=.1).done(smooth=34, ao=(24, 3.4), ao_min=.35); slab("mesa2", 14, 7, 17, 6.5, SAND, shape=mesa, res=.38, ratio=.2, crack=.1).done(smooth=34, ao=(24, 3.), ao_min=.35)
    for n, mt, sd in [("arch_rock", ROCK, 21), ("arch_sand", SAND, 22)]:           # natural arch: a fat displaced tube
        k, seg = 46, 30; P = []; R = []
        for i in range(k + 1): t = i / k; a = lerp(-.12, math.pi + .12, t); P.append((-math.cos(a) * 6.4 * (1 + .1 * math.sin(3 * a)), math.sin(a) * 7.6 - .7, math.sin(t * 7 + sd) * .7)); R.append(lerp(2.5, 1.25, math.sin(math.pi * clamp(t))) * (1 + .13 * math.sin(t * 17 + sd)))
        t = Build("x", 1); t.tube(P, R, mt, seg=seg); V, F = np.concatenate(t.V), t.F; c = np.repeat(np.array(P), seg, 0); c = np.concatenate([c, [P[0], P[-1]]]); N = V - c; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-6
        off, _ = carve(V + sd, sd, 1.15, .2); V = V + N * off[:, None]; V, F = decimate(V, F, .55); b = Build(n, sd); b.meta["rock"] = 1; b.raw(V, F, mt); b.done(smooth=34, ao=(22, 2.6), ao_min=.35)


def grid_normals(P, nu, nv):
    G = P.reshape(nv + 1, nu + 1, 3); du, dv = np.gradient(G, axis=1), np.gradient(G, axis=0)
    N = np.cross(du, dv); return (N / (np.linalg.norm(N, axis=2)[..., None] + 1e-9)).reshape(-1, 3)


def falls_cliff(name, res, ratio, seed=61):
    """the amphitheatre behind the falls. Pool centre is the origin, viewers stand on +z. Tall stone columns, ledges and cracks are all displacement."""
    nu, nv = int(72 / res), int(31 / res)
    U, W = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); u, v = U.ravel(), W.ravel()
    a = (u - .5) * math.radians(244)                                          # angle around the pool, 0 = straight back
    e = np.abs(u - .5) * 2
    Ht = 24 - 14.5 * sstep(.5, 1., e) + 1.5 * np.sin(a * 4.1 + 1) * (1 - e) - 1.7 * np.exp(-(a / .2) ** 2)             # rim height; a notch where the river pours over
    R0 = 16 + 1.3 * np.sin(a * 5 + .6) + .7 * np.sin(a * 11) - 1.6 * np.exp(-(a / .27) ** 2) + 5.5 * sstep(.62, 1., e)
    vv = np.clip(v / .82, 0, 1); top = np.clip((v - .82) / .18, 0, 1)         # the last part folds back into the plateau
    y = -2.6 + (Ht + 2.6) * vv
    ledge = 0
    for hy, dep, ph in [(.24, 1.7, .4), (.52, 1.5, 2.1), (.76, 1.2, 4.)]:
        h = hy + .06 * np.sin(a * 3.7 + ph) + .03 * np.sin(a * 8.3 + ph * 2); ledge = ledge + dep * sstep(h - .035, h + .035, vv) * (.35 + .65 * (np.sin(a * 2.9 + ph) * .5 + .5)) * (1 - .85 * np.exp(-(a / .24) ** 2))
    r = R0 + ledge + vv * .9 + top * 7.5
    y = y + top * .7 - top ** 2 * 1.3
    P = np.stack([np.sin(a) * r, y, -np.cos(a) * r], 1); N = grid_normals(P, nu, nv); N *= np.sign((N * np.stack([-np.sin(a), top * 3, np.cos(a)], 1)).sum(1))[:, None] + 1e-9
    q = P + np.stack([fbm3(P, .2, seed + k, 3) for k in range(3)], 1) * 1.5
    big, eb = facet3(q, .24, seed, (1, .42, 1), .8); mid, em = facet3(q, .62, seed + 3, (1, .6, 1), .7); sm, es = facet3(q, 1.5, seed + 5, (1, .9, 1), .5)
    cut = np.exp(-(eb / .07) ** 2) * sstep(-.45, .15, fbm3(P, .1, seed + 9, 2)); c2 = np.exp(-(em / .07) ** 2)
    fall = np.exp(-((np.sin(a) * r) / 4.4) ** 2) * (np.cos(a) > 0)
    off = big * 1.15 + mid * .34 + sm * .05 + fbm3(P, .5, seed + 6, 3) * .34 - cut * 1.25 - c2 * .26
    off = off * lerp(1, .3, top) * (1 - .5 * fall) + fall * (1 - vv) * .9
    P = P + N * off[:, None]
    F = [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i] for j in range(nv) for i in range(nu)]
    P, F = decimate(P, F, ratio); b = Build(name, seed); b.meta["rock"] = 1; b.raw(P, F, Mt("rock", "#d3cdc0", moss=.9)); b.done(smooth=34, ao=(28, 5.), ao_min=.2, ground=False)


def island(name, seed, R=9., H=11., flat=False, res=1.):
    """floating island: grassy cap, layered rock tapering into hanging spikes"""
    nr, na = int(24 * res), int(64 * res); r = np.random.RandomState(seed)
    ph = r.rand(6) * TAU
    edge = lambda a: 1 + .13 * np.sin(a * 2 + ph[0]) + .09 * np.sin(a * 3 + ph[1]) + .06 * np.sin(a * 5 + ph[2]) + .03 * np.sin(a * 9 + ph[3])
    b = Build(name, seed); A = np.arange(na) / na * TAU
    def sheet(fn, n, mt, flip):
        V = [fn(0., np.zeros(1))[0]]; F = []
        for i in range(1, n + 1): V += list(fn(i / n, A))
        for j in range(na):
            j2 = (j + 1) % na; q = [0, 1 + j2, 1 + j]; F.append(q if not flip else q[::-1])
            for i in range(n - 1): x = [1 + i * na + j, 1 + i * na + j2, 1 + (i + 1) * na + j2, 1 + (i + 1) * na + j]; F.append(x if not flip else x[::-1])
        return np.array(V), F
    def topf(t, a):
        q = min(1., t / .84); fold = max(0., (t - .84) / .16); rr = R * edge(a) * (q + .025 * math.sin(min(1, fold * 1.6) * math.pi / 2)); x, z = np.cos(a) * rr, np.sin(a) * rr; p = np.stack([x, np.zeros_like(x), z], 1)
        h = (fbm3(p, .16, seed, 3) * (.35 if flat else 1.5) + (0 if flat else .9) * (1 - q * q)) * sstep(1.02, .72, q)
        drip = .5 + 1.5 * np.clip(perlin3(p, 1.1 * 9 / R ** .5 / 3, seed + 2) + .15, 0, 1) + .5 * np.clip(perlin3(p, 1.6, seed + 4), 0, 1)      # turf hangs over the rim in uneven tongues
        return np.stack([x, h - .1 - fold ** 1.4 * drip, z], 1)
    V, F = sheet(topf, 15, None, False); b.meta["rock"] = 1
    G = Mt("grass", "#ffffff", moss=.0); b.raw(V, F, G)
    n = int(20 * res)
    def low(t, a):
        s = 1 - t                                                             # t = 1 is the rim
        rr = R * edge(a) * t; x, z = np.cos(a) * rr, np.sin(a) * rr
        q = np.stack([x, np.zeros_like(x), z], 1); f1, f2, _, _ = worley3(q, 2.6 / R, seed + 3); spike = np.clip(1 - f1 * 1.15, 0, 1) ** 1.6
        d = H * (.09 * sstep(0, .05, s) + .5 * s ** .92 + spike * s ** .45 * .55)
        return np.stack([x, -.55 - d, z], 1)
    V, F = sheet(low, n, None, True); k = R / 9
    off, cav = carve(V * [1, .8, 1] + seed, seed, 1.25 * k, .2, .12); d = V * [1, 0, 1]; ln = np.linalg.norm(d, axis=1); d = d / (ln[:, None] + 1e-6)
    m = sstep(.0, .12, (-.55 - V[:, 1]) / H); V = V + d * (off * m)[:, None] * 1.1 + np.stack([0 * m, fbm3(V, .5 / k, seed + 8, 3) * m * 1.2 * k, 0 * m], 1)
    W, F2 = V, F; b.raw(W, F2, Mt("rock", "#d6c9b8", moss=.0))
    rr = random.Random(seed)
    for i in range(int(R * 1.7)):                                             # vines over the edge
        a = rr.random() * TAU; o = np.array([math.cos(a), 0, math.sin(a)]); q = o * R * float(edge(np.array([a]))[0]) * 1.03; l = rr.uniform(1.8, 4.6) * (R / 9) ** .4
        b.frond("vine", [q + [0, .1, 0], q + o * .22 - [0, l * .35, 0], q + o * .1 - [0, l * .7, 0], q - o * .1 - [0, l, 0]], min(1.7, l * .5), up=o, wind=(0, .4), ao=(.75, 1.), alongv=True, col=[rr.uniform(.85, 1.1)] * 3)
        Q = b.L[-1]; b.L[-1] = (*Q[:3], np.tile(norm(o + [0, .5, 0]), (len(Q[0]), 1)), *Q[4:])
    b.meta.update(R=R, H=H, ph=[round(float(q), 4) for q in ph]); b.done(smooth=38, ao=(18, 3.), ao_min=.4, ground=False)


def plants():
    group("Plants")
    fern("fern1", 1); fern("fern2", 2, 7, 1.05); fern("fern3", 3, 12, 2.1); tropic("tropic1", 4); tropic("tropic2", 5, 6, 1.8)
    tuft("grassA", "grass", 6, 3, 1.15, .95); tuft("wheat1", "wheat", 7, 3, 1.1, 1.25); tuft("reed1", "reed", 8, 4, .55, 2.1, spread=.3); tuft("clover1", "clover", 9, 2, .8, .42, wind=.1)
    for i, f in enumerate(["daisy", "poppy", "tulip", "lavender", "bluebell", "buttercup", "cosmos", "glowbell"]): tuft("fl_" + f, f, 20 + i, 2, .55 if f != "lavender" else .7, 1.05 if f in ("tulip", "lavender") else .95, wind=.26, spread=.08)
    bush("bush1", 31); bush("bush2", 32, ("bush", "broadA"), 1.35, 34, size=1.35); bush("bush_berry", 33, dots="#d83a4a"); bush("bush_pink", 34, ("cherryA", "cherryB", "cherryB", "bush"), 1.05, 28, size=1.1); bush("bush_dry", 35, ("dry",), .8, 18, flat=.7); bush("bush_maple", 36, ("mapleA", "mapleB"), 1., 26, size=1.05)
    bush("bush_snow", 37, ("bush",), 1., 24, (.72, .84, .95)); bush("bush_glow", 38, ("bush",), 1., 24, (.35, .8, .95))
    cactus("cactus1", 41); cactus("cactus2", 42, 2.6, 1, .36); cactus("cactus3", 43, 5.4, 3, .5); pear("pear1", 44)
    mushroom("shroom1", 51, n=5, spread=.55, seg=12); mushroom("shroom2", 52, .4, .36, "#e8a13a", n=4, spread=.45, seg=12)
    mushroom("glow1", 53, 1.1, .75, "#3ecfd0", "#e6fff8", .9, 5, 1.2, .5, "#a9c8e8", "#7ff5e6", 14); mushroom("glow2", 54, 1.0, .6, "#a77bf0", "#f3e6ff", .9, 4, 1., .8, "#cfc0ee", "#e0a8ff", 14)
    mushroom("glowtree1", 55, 9.5, 4.6, "#3aa9c9", "#d8fff6", .75, 1, 0, .5, "#a9b8d8", "#6fe8e0", 40); mushroom("glowtree2", 56, 13, 5.8, "#7d62d8", "#f0dcff", .75, 1, 0, .42, "#b5aad6", "#d59bff", 44); mushroom("glowtree3", 57, 6.4, 3.2, "#d0679f", "#ffe3f2", .75, 1, 0, .62, "#d8b8cc", "#ffa8d6", 34)
    crystal("crystal1", 61); crystal("crystal2", 62, 9, 3.4, "#b9a2ff"); crystal("icecrystal", 63, 8, 2.8, "#c9f0ff", .3)
    lotus("lotus1", 71); vines()


def cliffs():
    group("Falls and floating islands")
    falls_cliff("falls_cliff", .3, .36); falls_cliff("falls_cliff_1", .7, .4)
    island("island1", 71, 9, 12); island("island2", 72, 6, 9); island("island3", 73, 13, 15); island("island4", 74, 4, 6, res=.7); island("skyisle", 75, 19, 21, flat=True, res=1.45)


if __name__ == "__main__":
    import sys
    plants(); rocks(); cliffs(); export("/home/claude/wip/nature.pack")
