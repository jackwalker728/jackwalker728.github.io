"""clothes of the villagers: women, men, kids"""
from fig import *
import closet as CL
MB = dict(mac=dict(gender=1., muscle=.56, weight=.54, race=(.3, .3, .4)), tw=dict(torso__torso_scale_horiz=.15), sh=dict(head=1., eye=1., legs=.90, hand=1.10, foot=1.08), bones=TOONB)
SLIM = {**TOONB, "thigh": (.82, .90), "shin": (.80, .90), "arm": (.82, .90), "fore": (.77, .92), "hand": (.86, .86), "thumb": (.86, .98), "thumb2": (.84, .98), "fing": (.84, .96), "fing2": (.80, .96), "hips": (.86, .90), "spine": (.82, .86), "chest": (.84, .88), "clav": (.82, .90), "foot": (1.02, 1.02), "toe": (1.02, 1.02)}
FB = dict(mac=dict(gender=0., muscle=.48, weight=.50, race=(.3, .35, .35), cup=.42, firm=.75), tw={}, sh=dict(head=1., eye=1., legs=.93, hand=1.04, foot=1.02), bones=SLIM)
KB = dict(mac=dict(gender=.55, muscle=.5, weight=.56, race=(.3, .35, .35), child=1.), tw={}, sh=dict(head=1., eye=1., legs=.94, hand=1.06, foot=1.06), bones={**TOONB, "thigh": (.82, 1.0), "shin": (.80, 1.0), "arm": (.84, 1.0), "fore": (.78, 1.02), "clav": (.86, .95)})
def strip(k, T, path, width, lift=.010, n=30, m=8, pleats=4, amp=.0045, free=1.01, col="#ffffff", slot="accent", edge=None, ref=None, thick=.0022):
    """a long cloth laid over the body: path = points, width = along it; past `free` it hangs loose"""
    P = np.array(path, float); u = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, n); C = CubicSpline(u, P)(t); W = np.interp(t, np.linspace(0, 1, len(width)), width); D = nrm(np.gradient(C, axis=0)); rows = []; cen = np.array([0, 0, k.B.J["chest"][2] * .4]); prev = None
    for i in range(n):
        h = T.find_nearest(Vector(C[i])); nn = np.array(h[1]) if t[i] < free else nrm((C[i] - cen) * [.35, 0, 1]); lat = nrm(np.cross(nn, D[i])); lat = lat if prev is None or lat @ prev > 0 else -lat; prev = lat; r = []
        for j in range(m + 1):
            s = j / m - .5; q = C[i] + lat * s * W[i]; w = amp * math.sin(s * TAU * pleats + 1.) * (1 - .3 * t[i])
            if t[i] < free: h = T.find_nearest(Vector(q)); a, b = np.array(h[0]), np.array(h[1]); q = a + b * (lift + w)
            else: q = q + nn * (lift + w)
            r.append(q)
        rows.append(np.array(r))
    A = np.array(rows)
    for _ in range(2): A[1:-1] = A[1:-1] * .5 + (A[:-2] + A[2:]) * .25
    for _ in range(3):          # never sink into what lies underneath
        for i in range(n):
            if t[i] >= free: continue
            for j in range(m + 1):
                h = T.find_nearest(Vector(A[i, j])); a, b = np.array(h[0]), np.array(h[1]); d = (A[i, j] - a) @ b
                if d < lift * .8 and np.linalg.norm(A[i, j] - a) < .06: A[i, j] = A[i, j] + b * (lift * .8 - d)
        A[1:-1] = A[1:-1] * .7 + (A[:-2] + A[2:]) * .15
    N = np.cross(np.gradient(A, axis=1), np.gradient(A, axis=0)); N = nrm(N); ou = nrm((A - cen) * [1, 0, 1]); N = N * np.sign((N * ou).sum(-1, keepdims=True).mean() or 1); V = np.concatenate([(A + N * thick).reshape(-1, 3), (A - N * thick).reshape(-1, 3)]); q = m + 1; F = []; o = n * q
    for i in range(n - 1):
        for j in range(m): F += [(i * q + j, i * q + j + 1, (i + 1) * q + j + 1, (i + 1) * q + j), (o + i * q + j + 1, o + i * q + j, o + (i + 1) * q + j, o + (i + 1) * q + j + 1)]
        F += [(i * q, (i + 1) * q, o + (i + 1) * q, o + i * q), ((i + 1) * q + m, i * q + m, o + i * q + m, o + (i + 1) * q + m)]
    for j in range(m): F += [(j + 1, j, o + j, o + j + 1), ((n - 1) * q + j, (n - 1) * q + j + 1, o + (n - 1) * q + j + 1, o + (n - 1) * q + j)]
    C_ = np.repeat(hexc(col)[None], len(V), 0); p = Part(V, F, C_, slot, "cloth", None, None, 0.); p.K = near_w(ref, V); p.bn = ref.bn
    if edge is not None:          # a border in another colour: split the faces
        jx = lambda i: (i % o) % q; ix = lambda i: (i % o) // q; b = [f for f in p.F if all(jx(i) <= 1 for i in f) or all(jx(i) >= m - 1 for i in f) or all(ix(i) >= n - 3 for i in f)]; s_ = set(map(tuple, b)); p2 = copy.copy(p); p2.F = b; p2.slot = edge; p.F = [f for f in p.F if tuple(f) not in s_]; return [clean(p), clean(p2)]
    return [p]
def clean(p):
    """drop the points no face uses"""
    u = sorted({i for f in p.F for i in f}); r = {a: b for b, a in enumerate(u)}; p.V, p.N, p.C, p.K = p.V[u], p.N[u], p.C[u], p.K[u]; p.F = [tuple(r[i] for i in f) for f in p.F]; return p
def tube_skirt(k, y0, y1, flare=.03, pl=.007, npl=9, legw=.95, off=.010, front=False, slot="top", border="accent", bw=.0085):
    """a wrapped skirt from the waist to y1"""
    B = k.B; c = Cloth(B, TIGHT, lambda P, W: (P[:, 1] > k.hip + .00) & (P[:, 1] < y0 + .05) & (W["armL"] + W["armR"] < .01), 1); c.smooth(5); c.push(off); c.cut(below(k.hip + .030)); c.cut(above(y0)); tail(B, c, y1, flare, legw, .034); q = relax(c.V, c.F, 6, .5, None); c.V = c.V + (q - c.V) * np.exp(-((c.V[:, 1] - k.hip - .03) / .05) ** 2)[:, None]; th = lambda P: np.arctan2(P[:, 0], P[:, 2]); lo = lambda P: sst(y0 - .02, y1, P[:, 1])
    c.folds((lambda P: pl * lo(P) * np.sin(th(P) * npl + 1) * np.where(np.abs(th(P)) < .75, 1.3, .35)) if front else (lambda P: pl * lo(P) * np.sin(th(P) * npl + 1))); c.F0 = c.F.copy(); T = tree_of(c); c.rim(); out = [c.part("#ffffff", slot)]
    if border: out.append(trim(c, np.array([0, y1, 0]), bw, "#ffffff", border, sq=.45, k=6))
    return c, T, out
def belt_ring(k, T, c, y, r=.0115, slot="accent", sq=.42):
    ring = []
    for a in np.linspace(0, TAU, 44)[:-1]: h = T.ray_cast(Vector((math.sin(a) * .205, y, math.cos(a) * .205 + .01)), Vector((-math.sin(a), 0, -math.cos(a)))); q = np.array(h[0]) if h[0] is not None else np.array([math.sin(a) * .1, y, math.cos(a) * .1]); ring.append(q if abs(q[0]) < .22 else np.array([.13 * np.sign(q[0]), y, q[2]]))
    R = np.array(ring); V, F = tube(np.concatenate([R, R[:2]]), r, 7, sq=sq, up=nrm((np.concatenate([R, R[:2]]) - [0, y, .01]) * [1, 0, 1]), cap=False); return give(c, V, F, "#ffffff", slot)
def belly(k, y0, y1):
    """bare midriff"""
    return skin(k.B, lambda P, W: (P[:, 1] > y0) & (P[:, 1] < y1) & (np.abs(P[:, 0]) < .24) & (W["armL"] + W["armR"] + W["foreL"] + W["foreR"] < .02), None).part("#ffffff", "skin", "skin")
def saree(k):
    B = k.B; y0 = k.hip + .085; cS, TS, out = tube_skirt(k, y0, k.ank + .004, .035, .010, 16, .92, .011, True); bl = top(B, k.spine + .055, .72, off=.007, hemoff=.008, slvoff=.009, drape=.002, neck=.002, tilt=.55, vee=.03, vw=.06, flare=0.); sk_ = skin(B, lambda P, W: (P[:, 1] > k.hip + .02) & (P[:, 1] < k.spine + .12) & (np.abs(P[:, 0]) < .24) & (W["armL"] + W["armR"] + W["foreL"] + W["foreR"] < .02), None); T = tree_of(bl, cS, sk_); out += [bl.part("#ffffff", "shirt"), trim(bl, np.array([0, k.spine + .055, 0]), .0045, "#ffffff", "accent"), belly(k, k.hip + .05, k.spine + .10), arms(B, .50, None)]; out += [trim(bl, np.array([s * .25, .9, .02]), .0050, "#ffffff", "accent") for s in (1, -1)]; J = B.J; sh = J["armL"]; ref = Cloth.__new__(Cloth); ref.V, ref.K, ref.bn = np.concatenate([bl.V, cS.V]), np.concatenate([bl.K, cS.K]), bl.bn
    zf = lambda x, y: drop_on(T, x, y)[0]; zb = lambda x, y: drop_on(T, x, y, True)[0]; top_ = np.array([sh[0] * .66, k.nk - .012, sh[2] - .005]); P = [zb(-.085, y0 - .02), np.array([-.150, y0 - .025, .02]), zf(-.098, y0 - .03), zf(-.060, k.spine - .005), zf(-.008, k.ch - .055), zf(.046, k.ch + .030), top_ + [0, .004, .045], top_ + [.004, .010, -.03], zb(.075, k.ch + .02), zb(.080, k.spine) + [0, 0, -.012], zb(.078, k.hip) + [0, 0, -.020], np.array([.082, k.knee + .10, zb(.08, k.hip)[2] - .035])]
    out += strip(k, T, P, [.12, .15, .18, .20, .205, .17, .115, .105, .135, .16, .18, .20], .0120, 44, 9, 3, .0042, .80, "#ffffff", "top", "accent", ref); return out
def kurti(k):
    B = k.B; hem = k.knee + .035; c = top(B, hem, 1.55, off=.010, hemoff=.020, slvoff=.014, drape=.005, flare=.055, legw=.80, neck=.004, vee=.030, vw=.03, waist=.004); T = tree_of(c); y = k.nk - .05; out = [c.part("#ffffff", "top"), trim(c, B.J["neck"], .0045, "#ffffff", "accent"), trim(c, np.array([0, hem, .02]), .0075, "#ffffff", "accent")] + [trim(c, np.array([s * .36, .85, .12]), .0060, "#ffffff", "accent") for s in (1, -1)]; out += [decal(c, [ngon(s * .024, y - d, .0085, .0036, 4)], "#ffffff", (0, 0), 1., T, .0016, slot="accent") for s in (1, -1) for d in (.04, .075, .11, .145)]; J = B.J; zf = lambda x, y: drop_on(T, x, y)[0]; n = J["neck"]; sx = J["armL"][0] * .52
    P = [zf(.082, k.hip - .02), zf(.078, k.spine), zf(.074, k.ch - .01), zf(.066, k.nk - .062), n + [sx, .008, .03], n + [sx * .95, .020, -.045], n + [0, .012, -.088], n + [-sx * .95, .020, -.045], n + [-sx, .008, .03], zf(-.066, k.nk - .062), zf(-.074, k.ch - .01), zf(-.078, k.spine), zf(-.082, k.hip - .02)]
    out += strip(k, T, P, [.075, .075, .07, .065, .06, .06, .065, .06, .06, .065, .07, .075, .075], .010, 44, 6, 2, .0035, 1.01, "#ffffff", "shirt", "accent", c); pa, _ = CL.pants if False else (None, None); q = pants(B, waist=k.hip + .07, cuff=k.ank + .018, off=.004, knee=.005, hemoff=.006, stack=.002, smooth=8); return out + [q.part("#ffffff", "pants"), arms(B, 1.40, None)]
def sundress(k, hem=None, slv=.10):
    B = k.B; hem = hem or k.knee + .015; c = top(B, hem, slv, off=.009, hemoff=.026, slvoff=.010, drape=.003, flare=.26, legw=.72, pleat=.013, neck=.018, tilt=.42, waist=.006, wide=.12, fit=.092); T = tree_of(c); yb = k.spine + .035; out = [c.part("#ffffff", "top"), trim(c, B.J["neck"], .0050, "#ffffff", "accent"), trim(c, np.array([0, hem, .02]), .0080, "#ffffff", "accent", sq=.5)]; r = random.Random(5); W = [drop_on(T, math.sin(a) * .2, yb)[0] if False else None for a in ()]
    out.append(belt_ring(k, T, c, yb, .0125))
    for i in range(22):
        a, y = r.uniform(-1.25, 1.25), r.uniform(hem + .03, k.ch); bk = i % 2; x = math.sin(a) * .16; s = .0125 * r.uniform(.8, 1.2)
        if abs(y - yb) < .03: continue
        out.append(decal(c, [[(x + math.cos(t) * s * (.62 + .38 * abs(math.cos(t * 2.5))), y + math.sin(t) * s * (.62 + .38 * abs(math.cos(t * 2.5)))) for t in np.linspace(0, TAU, 16)[:-1]]], "#ffffff", (0, 0), 1., T, .0016, bool(bk), .03, slot="shirt"))
    return out + [arms(B, max(.02, slv - .16), None), shins(B, k.ank - .02, hem + .09)]
def longskirt(k):
    B = k.B; y0 = k.hip + .095; cS, TS, out = tube_skirt(k, y0, k.ank + .035, .16, .013, 14, .85, .010, slot="pants"); bl = top(B, k.hip + .060, .80, off=.009, hemoff=.012, slvoff=.018, drape=.005, neck=.006, tilt=.40, flare=0.); T = tree_of(bl); out += [bl.part("#ffffff", "top"), trim(bl, B.J["neck"], .0052, "#ffffff", "accent"), belt_ring(k, tree_of(bl, cS), bl, k.hip + .072)] + [trim(bl, np.array([s * .25, .9, .02]), .0052, "#ffffff", "accent") for s in (1, -1)]; return out + [arms(B, .56, None)]
def abaya(k):
    B = k.B; hem = k.ank + .010; c = top(B, hem, 1.93, off=.013, hemoff=.026, slvoff=.022, drape=.006, flare=.060, legw=.90, pleat=.004, neck=-.006); T = tree_of(c); out = [c.part("#ffffff", "top"), trim(c, np.array([0, hem, .02]), .0085, "#ffffff", "accent", sq=.5)] + [trim(c, np.array([s * .40, .80, .17]), .0080, "#ffffff", "accent") for s in (1, -1)]
    for s in (1, -1): out.append(panel(c, [(s * .012, hem + .012), (s * .030, hem + .012), (s * .020, k.nk - .06), (s * .008, k.nk - .06)][::s], "#ffffff", "accent", T, .0020, 0., grid=.03))
    return out + [arms(B, 1.80, None)]
def coat(k):
    """winter coat with soft fur"""
    B = k.B; hem = k.knee + .085; c = top(B, hem, 1.86, off=.021, hemoff=.030, slvoff=.024, drape=.004, flare=.050, legw=.72, waist=.004, neck=-.012, fit=.088); T = tree_of(c); out = [c.part("#ffffff", "top"), line(c, [(.0, k.nk - .06), (.0, hem + .004)], T, .0020, "#9a9a9a", "top")]; out += [button(c, T, .022, y, .0085, "#ffffff", "gloss", slot="accent") for y in np.linspace(k.nk - .10, k.hip - .02, 4)]; Q, D, t = neck_ring(c, B, .10, 30)
    fur = lambda V: V + nrm(V - V.mean(0)) * (.0045 * np.sin(V[:, 0] * 260) * np.sin(V[:, 1] * 260) * np.sin(V[:, 2] * 260))[:, None]; V, F = tube(Q + D * .010 + [0, .006, 0], .029, 10, sq=1., up=(0, 1, 0)); out.append(give(c, fur(V), F, "#fbf6ec", "", "cloth"))
    for near, r in ((np.array([0, hem, .02]), .0200), (np.array([.38, .80, .16]), .0185), (np.array([-.38, .80, .16]), .0185)): p = trim(c, near, r, "#fbf6ec", "", sq=.9, k=8); p.V = fur(p.V); out.append(p)
    q = pants(B, waist=k.hip + .07, cuff=k.ank + .020, off=.005, knee=.006, hemoff=.008, stack=.002); return out + [q.part("#ffffff", "pants"), arms(B, 1.76, None)]
def plain(k, stripes=True, slv=.88):
    B = k.B; c = top(B, k.hem, slv, off=.010, hemoff=.018, slvoff=.017, drape=.005, flare=.03); T = tree_of(c); out = [c.part("#ffffff", "top"), trim(c, B.J["neck"], .0055, "#ffffff", "accent")] + [trim(c, np.array([s * .28, .93, .02]), .0055, "#ffffff", "accent") for s in (1, -1)]
    if stripes:          # two bands cut out of the cloth, so their edges are clean
        ar = is_arm(B); st = lambda P: np.where(ar(P), -1., .0135 - np.minimum(np.abs(P[:, 1] - (k.ch - .015)), np.abs(P[:, 1] - (k.ch - .062)))); cp = lambda: (lambda q: (setattr(q, "V", c.V.copy()), setattr(q, "F", tris(c.F)), setattr(q, "K", c.K.copy()), setattr(q, "B", B), setattr(q, "bn", c.bn), q)[-1])(Cloth.__new__(Cloth)); a1, a2 = cp(), cp(); a1.cut(st); a2.cut(lambda P: -st(P)); n1 = vn(c.V, c.F); from scipy.spatial import cKDTree; tr = cKDTree(c.V); q1, q2 = a1.part("#ffffff", "top"), a2.part("#ffffff", "accent"); q1.N = nrm(n1[tr.query(q1.V)[1]]); q2.N = nrm(n1[tr.query(q2.V)[1]]); out[0] = q1; out.append(q2)
    return out + [arms(B, .60, None)]
def robe(k):
    """a long desert robe with a waistcoat edge"""
    B = k.B; hem = k.ank + .030; c = top(B, hem, 1.92, off=.012, hemoff=.024, slvoff=.021, drape=.006, flare=.040, legw=.85, pleat=.003, neck=-.008, vee=.012, vw=.02); T = tree_of(c); y = k.nk - .05; out = [c.part("#ffffff", "top"), stand_collar(c, B, .020, .16, "#ffffff", "top", -.05, .005), panel(c, [(-.013, y - .19), (.013, y - .19), (.013, y), (-.013, y)], "#e8e8e8", "top", T, .0022, 0.)] + [button(c, T, 0, y - d, .0045, "#e2b04a", "metal") for d in (.03, .075, .12, .165)]
    out.append(belt_ring(k, T, c, k.hip + .10, .021, "accent", .40)); return out + [arms(B, 1.78, None)]
def elder_top(k):
    """white shirt, rolled sleeves and a towel over the shoulder"""
    out = CL.shirt(k, 1.10, k.hem + .01, off=.011, hemoff=.034); B = k.B; c = top(B, k.hem + .01, 1.10, off=.011, hemoff=.034, slvoff=.012, drape=.006, vee=.050, vw=.040, flare=.03); T = tree_of(c); sh = B.J["armL"]; zf = lambda x, y: drop_on(T, x, y)[0]; zb = lambda x, y: drop_on(T, x, y, True)[0]; tp = np.array([sh[0] * .62, k.nk - .010, sh[2]]); P = [zf(.082, k.spine + .02), zf(.080, k.ch - .02), zf(.078, k.ch + .05), tp + [0, .004, .040], tp + [0, .010, -.030], zb(.078, k.ch + .02), zb(.080, k.spine + .02)]; return out + strip(k, T, P, [.095, .095, .09, .085, .085, .09, .095], .010, 26, 6, 1, .0025, 1.01, "#f6f2e6", "", "accent", c) + [arms(B, .96, None)]
W = lambda f, *a: (lambda k: f(k, *a))
OUTFITS = dict(
  m=dict(shirt=(W(CL.shirt), "chinos", "loafers"), tee=(plain, "jeans", "sneakers"), beach=(CL.beach, "shorts", "sandals"), polo=(CL.polo, "chinos", "sneakers"), kurta=(CL.kurta, "chinos", "sandals"), veshti=(CL.veshtis, "veshti", "sandals"), hoodie=(CL.hoodie, "joggers", "sneakers"), puffer=(CL.puffer, "jeans", "boots"), robe=(robe, None, "sandals"), elder=(elder_top, "veshti", "sandals")),
  f=dict(saree=(saree, None, "sandals"), kurti=(kurti, None, "sandals"), dress=(sundress, None, "sandals"), skirt=(longskirt, None, "loafers"), abaya=(abaya, None, "loafers"), coat=(coat, None, "boots"), tee=(plain, "jeans", "sneakers")),
  k=dict(tee=(plain, "shorts", "sneakers"), frock=(sundress, None, "sneakers"), hoodie=(CL.hoodie, "joggers", "sneakers")))
def outfit(k, kind, name):
    f, b, s = OUTFITS[kind][name]; P = f(k)
    if name == "shirt": P = P + [arms(k.B, .62, None)]
    if b: P = P + BOTTOMS[b](k)
    S = SHOES[s](k.B); z = dict(m=1., f=.86, k=.80)[kind]
    if z != 1:          # smaller feet
        for p in S:
            for sd in (1, -1): m = p.V[:, 0] * sd > 0; o = k.B.J["foot" + ("L" if sd > 0 else "R")]; q = 1 + (z - 1) * (1 - sst(k.ank + .0, k.ank + .075, p.V[:, 1])); p.V[m, 0] = o[0] + (p.V[m, 0] - o[0]) * q[m]; p.V[m, 2] = o[2] + (p.V[m, 2] - o[2]) * q[m]; p.V[m, 1] = p.V[m, 1] * (1 + (z - 1) * .6 * (1 - sst(k.ank, k.ank + .075, p.V[m, 1])))
    return P + S
BODIES = dict(m=MB, f=FB, k=KB); NECK = dict(m=.074, f=.060, k=.058)
def body(kind): B = Body(BODIES[kind]); B.neckr = NECK[kind]; return B, Kit(B)
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); kind = sys.argv[1]; B, k = body(kind); names = sys.argv[2:] or list(OUTFITS[kind]); print({q: B.J[q].round(3).tolist() for q in ("neck", "chest", "hips", "shinL", "footL", "armL")}); out = []; n = len(names); TN = [dict(top="#c0392b", accent="#f0b04c", shirt="#2f8f7a", pants="#3b4a6b"), dict(top="#2f8f9f", accent="#ffd166", shirt="#ff9f6b", pants="#f0ebe0"), dict(top="#e8715f", accent="#fff3dc", shirt="#ffe08a", pants="#3f5f8a"), dict(top="#f4efe6", accent="#d43c55", shirt="#ffffff", pants="#7b5ca8"), dict(top="#2f3b59", accent="#c9a14a", shirt="#ffffff", pants="#2f3b59"), dict(top="#7fb3d9", accent="#8a5a3a", shirt="#ffffff", pants="#4a4a58"), dict(top="#5b9a5a", accent="#f4efe6", shirt="#ffffff", pants="#c9b38c")]
    for i, nm in enumerate(names):
        t = time.time(); P = tinted(outfit(k, kind, nm), {**dict(skin="#b57a50", shoe="#6a4430", sole="#ffffff"), **TN[i % 7]}); ao.bake(P, n=10); Q = pose.apply(P, B.J, pose.stand(B.J, B.hand, False)); print(nm, sum(len(f) - 2 for p in P for f in p.F), round(time.time() - t, 1), "s", flush=True)
        for p in Q: p.V = p.V + [(i - (n - 1) / 2) * .8, 0, 0]
        out += Q
    lab2out.write(out)
