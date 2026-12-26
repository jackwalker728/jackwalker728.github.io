"""bottoms, shoes, hats, glasses, neck pieces and things to hold"""
from closet import *
from chibi import mixc
import jag3
# ---------- bottoms ----------
def _p(k, **kw): B = k.B; c = pants(B, waist=k.hip + .07, cuff=kw.pop("cuff", k.ank + .022), **{**dict(hemoff=.015, off=.006, stack=.005), **kw}); return c, tree_of(c)
def side_pt(k, s, y, z=.02): return (s * .2, y, z)
def chinos(k):
    c, T = _p(k, hemoff=.013); out = [c.part("#ffffff", "pants")]
    for s in (1, -1): out += [line(c, [(s * .060, k.hip + .062), (s * .118, k.hip + .012)], T, .0014, "#8c8c8c", "pants"), line(c, [(s * .112, k.hip - .10), (s * .122, k.ank + .08)], T, .0012, "#c4c4c4", "pants")]
    return out + [line(c, [(.004, k.hip + .065), (.004, k.hip - .02)], T, .0014, "#8c8c8c", "pants"), trim(c, np.array([.17, k.ank, 0]), .0052, "#e2e2e2", "pants", ink=.3), trim(c, np.array([-.17, k.ank, 0]), .0052, "#e2e2e2", "pants", ink=.3)]
def belt(c, k, col): t = trim(c, np.array([0, k.hip + .07, 0]), .0095, col, "", sq=.45, kind="leather", k=6, lift=-.001); return t
def jeans(k):
    c, T = _p(k, hemoff=.017); out = [c.part("#ffffff", "pants", "denim")]; st = "#d9a566"
    for s in (1, -1): out += [line(c, [(s * .058, k.hip + .060), (s * .078, k.hip + .022), (s * .122, k.hip + .020)], T, .0012, st), trim(c, np.array([s * .17, k.ank, 0]), .0075, "#d2dbe6", "pants", sq=.6, ink=.5), panel(c, [(s * .035, k.hip - .035), (s * .100, k.hip - .035), (s * .098, k.hip - .100), (s * .067, k.hip - .118), (s * .037, k.hip - .100)][::-s], "#e6e6e6", "pants", T, .0026, .6, "denim", back=True)]
    return out + [line(c, [(.010, k.hip + .062), (.012, k.hip - .012), (.0, k.hip - .035)], T, .0012, st)]
def joggers(k):
    c, T = _p(k, hemoff=.020, off=.010, knee=.017, cuff=k.ank + .050, stack=.007); out = [c.part("#ffffff", "pants"), trim(c, np.array([0, k.hip + .07, 0]), .0110, "#d8d8d8", "pants", sq=.5, k=6)] + [trim(c, np.array([s * .16, k.ank + .05, 0]), .0120, "#d8d8d8", "pants", sq=.6, k=6, ink=.4) for s in (1, -1)]
    for s in (1, -1): p, n = drop_on(T, s * .012, k.hip + .055); q, m = drop_on(T, s * .020, k.hip + .000); V, F = tube([p + n * .010, (p + q) / 2 + n * .013, q + m * .010], .0030, 5); out.append(give(c, V, F, "#ffffff", "", "cloth", .5)); out.append(panel(c, [(s * .128, k.ank + .07), (s * .140, k.ank + .07), (s * .150, k.hip - .04), (s * .136, k.hip - .04)][::s], "#ffffff", "", T, .002, 0.))
    return out
def cargo(k):
    c, T = _p(k, hemoff=.022, off=.010, knee=.018, stack=.007); out = [c.part("#ffffff", "pants")]
    for s in (1, -1):
        for dz in (0,): out += [panel(c, [(s * .098, k.knee + .150), (s * .150, k.knee + .150), (s * .150, k.knee + .070), (s * .098, k.knee + .070)][::-s], "#dcdcdc", "pants", T, .0055, .8), panel(c, [(s * .094, k.knee + .158), (s * .152, k.knee + .158), (s * .152, k.knee + .130), (s * .094, k.knee + .130)][::-s], "#ececec", "pants", T, .0085, .8), button(c, T, s * .124, k.knee + .138, .0042, "#3a3a3a", "gloss")]
        out.append(line(c, [(s * .085, k.knee + .012), (s * .172, k.knee + .012)], T, .0014, "#8c8c8c", "pants")); out.append(line(c, [(s * .088, k.knee - .030), (s * .172, k.knee - .030)], T, .0014, "#8c8c8c", "pants"))
    return out
def shorts(k):
    c, T = _p(k, cuff=k.knee + .035, hemoff=.030, off=.010, knee=.028, stack=.003); return [c.part("#ffffff", "pants"), trim(c, np.array([0, k.hip + .07, 0]), .0100, "#d8d8d8", "pants", sq=.5, k=6)] + [trim(c, np.array([s * .13, k.knee, 0]), .0055, "#e0e0e0", "pants", ink=.3) for s in (1, -1)] + [line(c, [(s * .064, k.hip + .056), (s * .118, k.hip + .006)], T, .0013, "#8c8c8c", "pants") for s in (1, -1)] + [shins(k.B, k.ank - .02, k.knee + .07)]
def veshti(k):
    """a white veshti with a gold border, folded at the front"""
    B = k.B; y0 = k.hip + .075; c = Cloth(B, TIGHT, lambda P, W: (P[:, 1] > k.hip + .02) & (P[:, 1] < y0 + .05) & (W["armL"] + W["armR"] < .01), 1); c.smooth(4); c.push(.010); c.cut(below(k.hip + .035)); c.cut(above(y0)); tail(B, c, k.ank + .012, .030, .95, .036); th = lambda P: np.arctan2(P[:, 0], P[:, 2]); c.folds(lambda P: .007 * sst(y0, k.ank, P[:, 1]) * np.sin(th(P) * 9 + 1) * (np.cos(th(P)) > -.2) + .004 * sst(y0, k.ank, P[:, 1]) * np.sin(th(P) * 5)); c.F0 = c.F.copy(); T = tree_of(c); c.rim(); yb = k.ank + .012; out = [c.part("#fbf8f0", "")]
    out += [panel(c, [(.018, y0 - .004), (.040, y0 - .004), (.052, yb + .003), (.026, yb + .003)][::-1], "#d9a23a", "", T, .0025, .3), panel(c, [(.012, y0 - .004), (.015, y0 - .004), (.021, yb + .003), (.018, yb + .003)][::-1], "#a3283c", "", T, .0025, 0.), trim(c, np.array([0, yb, 0]), .0085, "#d9a23a", "", sq=.4, ink=.4, k=6)]; return out
BOTTOMS = dict(chinos=chinos, jeans=jeans, joggers=joggers, cargo=cargo, shorts=shorts, veshti=veshti)
# ---------- shoes ----------
def loafers(B):
    _, _, L = foot_frame(B)
    def up(p): d = foot_core(p, L, toe=.047); d = I(d, .016 - p[..., 1], .004); d = I(d, p[..., 1] - .078 + .10 * np.clip(p[..., 2] - .0, 0, 1), .004); return sub(d, cone(p, (0, .092, -.045), (.004, .092, L * .42), .036, .034), .005)
    def so(p): s = ell(p, (.004, .012, L * .50), (.053, .3, L * .5 + .092)); s = U(s, ell(p, (.007, .01, L + .010), (.055, .3, .074)), .02); a = np.abs(p[..., 1] - .009) - .0095; heel = np.where(p[..., 2] < -.012, np.abs(p[..., 1] - .010) - .0125, a); return I(s, heel, .003)
    P = shoe(B, up, (-.075, .0, -.11), (.085, .11, L + .10), "#ffffff", .0030, 800, "gloss") + shoe(B, so, (-.08, -.008, -.12), (.09, .04, L + .11), "#2a1c14", .0030, 360, "leather", ""); o, R, _ = foot_frame(B)
    for s in (1, -1): V, F = tube([(-.040, .050, L * .62), (-.018, .078, L * .60), (.022, .078, L * .60), (.046, .050, L * .62)], .0090, 6, sq=.45, up=(0, 1, 0)); v = (V @ R.T + o) * [s, 1, 1]; p = Part(v, F if s > 0 else [f[::-1] for f in F], "#d8d8d8", "shoe", "gloss", None, None, .7); p.bn = ["foot" + "LR"[s < 0]]; p.K = np.ones((len(v), 1)); P.append(p)
    return P
def boots(B):
    _, _, L = foot_frame(B)
    def up(p): d = foot_core(p, L, toe=.054); d = U(d, cone(p, (0, .06, -.020), (0, .172, -.018), .053, .050), .02); d = I(d, .020 - p[..., 1], .004); d = I(d, p[..., 1] - .168, .006); return sub(d, cone(p, (0, .130, -.018), (0, .24, -.018), .041, .041), .004)
    def so(p): s = ell(p, (.004, .02, L * .52), (.061, .3, L * .52 + .102)); s = U(s, ell(p, (.007, .02, L + .015), (.065, .3, .080)), .02); g = .004 * np.sign(np.sin(p[..., 2] * 260)) * (p[..., 1] < .012); return I(s, np.abs(p[..., 1] - .013) - .0165, .004) + g * .0
    P = shoe(B, up, (-.08, .0, -.11), (.09, .19, L + .11), "#ffffff", .0032, 1000, "leather") + shoe(B, so, (-.09, -.008, -.12), (.10, .05, L + .12), "#26211e", .0032, 420, "cloth", ""); o, R, _ = foot_frame(B)
    for s in (1, -1):
        for i in range(5): z, y = (L * .36 - i * .016, .100 + i * .017) if i < 2 else (.034, .100 + i * .0165); V, F = tube([(-.026, y - .004, z - .008), (0, y, z + .004), (.026, y - .004, z - .008)], .0032, 5, up=(0, 1, 0)); v = (V @ R.T + o) * [s, 1, 1]; p = Part(v, F if s > 0 else [f[::-1] for f in F], "#e8d7a8", "", "cloth", None, None, .5); p.bn = ["foot" + "LR"[s < 0]]; p.K = np.ones((len(v), 1)); P.append(p)
    return P
def sandals(B):
    _, _, L = foot_frame(B)
    def so(p): s = ell(p, (.004, .012, L * .50), (.054, .3, L * .5 + .094)); s = U(s, ell(p, (.007, .01, L + .012), (.057, .3, .078)), .02); return I(s, np.abs(p[..., 1] - .008) - .0095, .003)
    P = shoe(B, so, (-.08, -.006, -.12), (.09, .03, L + .12), "#ffffff", .0030, 420, "leather"); o, R, _ = foot_frame(B)
    for s in (1, -1):
        for q in ([(-.046, .016, L * .55), (-.030, .058, L * .62), (.010, .068, L * .74), (.040, .048, L * .70), (.054, .016, L * .62)], [(-.040, .016, L * .22), (-.030, .070, L * .20), (.0, .092, L * .24), (.034, .070, L * .20), (.044, .016, L * .22)]): V, F = tube(q, .0085, 6, sq=.4, up=(0, 1, 0)); v = (V @ R.T + o) * [s, 1, 1]; p = Part(v, F if s > 0 else [f[::-1] for f in F], "#c8c8c8", "shoe", "leather", None, None, .7); p.bn = ["foot" + "LR"[s < 0]]; p.K = np.ones((len(v), 1)); P.append(p)
    P.append(shins(B, .012, B.J["footL"][1] + .06)); return P
SHOES = dict(sneakers=lambda B: sneakers(B), loafers=loafers, crocs=lambda B: crocs(B) + [shins(B, .035, B.J["footL"][1] + .06, .04)], boots=boots, sandals=sandals)
# ---------- head space: hats, glasses. fn = the head surface ----------
def hp(V, F, col, slot="", kind="cloth", ink=1., n=None): return Part(V, F, col, slot, kind, n, "head", ink)
def sdfp(f, lo, hi, col, slot="", kind="cloth", h=.0035, tris=900, ink=1.): V, F, _ = polygonise(f, lo, hi, h); C = np.repeat(hexc(col)[None], len(V), 0) if isinstance(col, str) else col(V); V, F, C = decimate(V, F, C, tris); n, _ = grad(f, V, 1.5e-3); return hp(V, F, C, slot, kind, ink, n)
def crown_shape(p, g=0.): return ell(p, (0, .040, -.010), (.124 + g, .128 + g, .136 + g))
TILT = rotm(.10, 0, 0).astype(f4)
def cap(fn):
    f = lambda p: sub(I(U(crown_shape(p), ell(p, (0, .10, .01), (.10, .085, .10)), .03), .052 - .10 * p[..., 2] - p[..., 1], .006), crown_shape(p, -.007), 0.); V = sdfp(f, (-.15, .02, -.17), (.15, .21, .17), "#ffffff", "hat", tris=1100)
    def br(p): d = np.sqrt((p[..., 0] / 1.02) ** 2 + ((p[..., 2] - .075) / 1.15) ** 2) - .100; y = p[..., 1] - (.052 - .9 * p[..., 0] ** 2 * 1.4 - .10 * (p[..., 2] - .10)); return np.maximum(np.maximum(d, np.abs(y) - .0045), .085 - p[..., 2])
    out = [V, sdfp(br, (-.12, .0, .06), (.12, .08, .21), "#d6d6d6", "hat", tris=420), hp(*jag3_puck(.010, (0, .189, -.002)), "#d6d6d6", "hat")]; f2 = lambda p: crown_shape(p) if False else f(p)
    V, F, b = [], [], 0; out.append(front_badge(f2, text_polys("S"), .058, (0, .112), "#ffffff")); return out
def jag3_puck(r, at, h=.007): V, F = puck(r, h, 0, 14); return V + np.array(at), F
def front_badge(f, polys, size, at, col, slot="", lift=.0022, kind="flat"):
    from mathutils.geometry import tessellate_polygon
    V, F, b = [], [], 0
    for P in polys: q = [p for r in P for p in r]; t = [list(x) for x in tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in P])]; xy = np.array(q) * size + at; v = drop(f, xy, z0=.3, z1=-.05); n, _ = grad(f, v, 1.5e-3); v = v + n * lift; F += [tuple(i + b for i in (x if np.cross(v[x[1]] - v[x[0]], v[x[2]] - v[x[0]])[2] > 0 else x[::-1])) for x in t]; V.append(v); b += len(v)
    return hp(np.concatenate(V), F, col, slot, kind, 0.)
def beanie(fn):
    def f(p): a = np.arctan2(p[..., 0], p[..., 2]); d = U(crown_shape(p, .004), ell(p, (0, .125, -.018), (.088, .085, .095)), .04); d = d + .0022 * np.cos(a * 26); return sub(I(d, .062 - .12 * p[..., 2] - p[..., 1], .004), crown_shape(p, -.007))
    def r(p): a = np.arctan2(p[..., 0], p[..., 2]); d = np.abs(crown_shape(p, .008)) - .011 + .0022 * np.cos(a * 34); return I(d, np.abs(p[..., 1] - .066 + .12 * p[..., 2]) - .022, .010)
    pm = lambda p: sph(p, (0, .222, -.022), .036) + .004 * np.sin(p[..., 0] * 190) * np.sin(p[..., 1] * 190) * np.sin(p[..., 2] * 190); return [sdfp(f, (-.16, .03, -.18), (.16, .23, .17), "#ffffff", "hat", tris=1300), sdfp(r, (-.17, .01, -.19), (.17, .12, .18), "#e2e2e2", "hat", tris=1100), sdfp(pm, (-.05, .17, -.07), (.05, .27, .03), "#f6f1e8", "", tris=420)]
def cowboy(fn):
    def cr(p): d = ell(p, (0, .110, -.010), (.106, .105, .124)); d = I(d, p[..., 1] - .198, .012); d = sub(d, ell(p, (0, .222, -.01), (.030, .040, .115)), .020); d = sub(d, ell(np.abs(p) * np.array([1, 1, 1], f4), (.098, .200, .075), (.030, .040, .040)), .02); return I(d, .058 - p[..., 1], .004)
    def br(p): r = np.sqrt((p[..., 0] / 1.0) ** 2 + ((p[..., 2] + .008) / 1.10) ** 2); y = p[..., 1] - (.062 + 2.6 * np.maximum(np.abs(p[..., 0]) - .06, 0) ** 2 * 1.5 - .20 * np.maximum(np.abs(p[..., 2] + .01) - .09, 0)); return np.maximum(np.maximum(r - .212, np.abs(y) - .0050), .092 - r)
    bd = lambda p: I(np.abs(ell(p, (0, .110, -.010), (.107, .106, .125))) - .005, np.abs(p[..., 1] - .072) - .011, .003); return [sdfp(cr, (-.13, .04, -.15), (.13, .22, .14), "#ffffff", "hat", "leather", tris=900), sdfp(br, (-.23, .0, -.26), (.23, .16, .25), "#f0f0f0", "hat", "leather", tris=1300), sdfp(bd, (-.13, .05, -.15), (.13, .10, .14), "#2a1a12", "", "leather", .0030, 500), hp(*jag3_star((0, .073, .119)), "#e9c15a", "", "metal", .7)]
def jag3_star(at): V = np.array([(x, y, 0) for x, y in ngon(0, 0, .014, .006)] + [(0, 0, .005)]) + at; return V, [(i, (i + 1) % 10, 10) for i in range(10)]
def crown(fn):
    n = 48; a = np.arange(n) / n * TAU; tip = .5 + .5 * np.cos(a * 8); r0, r1 = .100, .114; rows = []; up = .034
    for R, t in ((0, 0), (0, 1), (-.006, 1), (-.006, 0)): y = .160 + up + (.034 + .046 * tip ** 1.4) * t; q = r0 + (r1 - r0) * t * (.6 + .4 * tip) + R; rows.append(np.stack([np.sin(a) * q, y - .012 * np.cos(a) * 0, np.cos(a) * q - .012], 1))
    V, F = quad_strip(rows + [rows[0]], True); out = [hp(V, F, "#ffffff", "hat", "metal"), hp(*band_y(.103, .160 + up, .010, .008), "#f2f2f2", "hat", "metal")]
    for i in range(8): b = i / 8 * TAU; c = np.array([math.sin(b) * .116, .246 + up, math.cos(b) * .116 - .012]); out.append(sphp(c, .0085, "#ffffff", "hat", "metal")); d = np.array([math.sin(b + .39) * .1100, .176 + up, math.cos(b + .39) * .1100 - .012]); out.append(sphp(d, .0085, ("#e23b52", "#3fb7e8")[i % 2], "", "gloss"))
    return out
def band_y(r, y, h, th, n=36): V, F = band(r, h, th, n); return np.stack([V[:, 0], V[:, 2] + y, V[:, 1] - .012], 1), [f[::-1] for f in F]
def sphp(c, r, col, slot="", kind="gloss", ink=.7, n=10, sc=(1, 1, 1)):
    V, F = [(0, 1, 0)], []; m = n // 2 + 1
    for j in range(1, m): a = j / m * math.pi; V += [(math.sin(a) * math.cos(i / n * TAU), math.cos(a), math.sin(a) * math.sin(i / n * TAU)) for i in range(n)]
    V.append((0, -1, 0)); F += [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]; F += [(1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j + 1) * n + (i + 1) % n, 1 + (j + 1) * n + i) for j in range(m - 2) for i in range(n)]; q = len(V) - 1; F += [(q, q - n + i, q - n + (i + 1) % n) for i in range(n)]; V = np.array(V); return hp(V * r * np.array(sc) + np.array(c), F, col, slot, kind, ink, nrm(V / np.array(sc)))
def headphones(fn):
    t = np.linspace(-1.42, 1.42, 30); band_ = lambda k, r: np.stack([np.sin(t[k]) * (.192 + r) * (1 - .14 * np.clip(np.abs(t[k]) - 1.0, 0, 1) / .42), np.cos(t[k]) * (.226 + r) + .008, t[k] * 0 - .012], 1); V, F = tube(band_(slice(None), 0.), .0095, 8, sq=1.5, up=(0, 0, 1)); out = [hp(V, F, "#26262e", "", "gloss")]; V, F = tube(band_(slice(8, -8), -.001), .0125, 8, sq=1.7, up=(0, 0, 1)); out.append(hp(V, F, "#ffffff", "hat", "cloth"))
    for s in (1, -1):
        f = lambda p, s=s: I(ell(p, (s * .148, -.026, -.014), (.034, .054, .048)), .124 - s * p[..., 0], .01); out.append(sdfp(f, (s * .14 - .05, -.10, -.08), (s * .14 + .06, .05, .05), "#26262e", "", "gloss", tris=360)); V, F = puck(.033, .006, 0, 18); V = np.stack([V[:, 1] * s + s * .181, V[:, 0] - .026, V[:, 2] - .014], 1); out.append(hp(V, F if s < 0 else [q[::-1] for q in F], "#ffffff", "hat", "gloss", .8))
    return out
def party(fn):
    R = rotm(-.10, 0, -.16).astype(f4); n = 24; m = 12; o = np.array([.016, .200, .010]); V = np.array([np.array([math.cos(i / n * TAU + j * .16) * .054 * (1 - j / m) + 1e-4, j / m * .135, math.sin(i / n * TAU + j * .16) * .054 * (1 - j / m)]) @ R.T + o for j in range(m + 1) for i in range(n)]); Q = [[], []]
    for j in range(m):
        for i in range(n): Q[(i // 3) % 2].append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    t = np.array([0, .138, 0]) @ R.T + o; pm = lambda p: sph(p, t, .017) + .004 * np.sin(p[..., 0] * 300) * np.sin(p[..., 1] * 300) * np.sin(p[..., 2] * 300); return [hp(V, Q[0], "#ffffff", "hat"), hp(V, Q[1], "#ffd166", ""), sdfp(pm, tuple(t - .03), tuple(t + .03), "#ff5d8f", "", tris=260)]
def helmet(fn):
    """riding helmet with a raised visor"""
    sh = lambda p, g=0.: U(ell(p, (0, .030, -.010), (.138 + g, .148 + g, .150 + g)), ell(p, (0, -.075, .040), (.098 + g, .062 + g, .098 + g)), .05); op = lambda p: np.maximum(np.maximum(np.sqrt((p[..., 0] / .102) ** 2 + ((p[..., 1] - .002) / .070) ** 2) * .070 - .070, .02 - p[..., 2]), -1.)
    f = lambda p: sub(sub(I(sh(p), -.118 - p[..., 1], .006), op(p), .006), sh(p, -.020), .004); st = lambda V: np.where((np.abs(V[:, 0]) < .026)[:, None] & (V[:, 1] > .06)[:, None], hexc("#ffffff") * 1.0, hexc("#ffffff") * 1.0); out = [sdfp(f, (-.16, -.14, -.18), (.16, .20, .17), "#ffffff", "hat", "gloss", .0035, 2600)]
    stp = lambda p: I(np.abs(sh(p, .0015)) - .0018, np.abs(p[..., 0]) - .020 + .06 * np.maximum(-p[..., 2], 0), .001) + np.where(p[..., 1] < .055, 1, 0); out.append(sdfp(stp, (-.05, .05, -.18), (.05, .20, .16), "#26252c", "", "gloss", .0028, 420, 0.)); vs = lambda p: np.maximum(np.maximum(np.abs(sh(p, .010)) - .0028, np.sqrt((p[..., 0] / .118) ** 2 + ((p[..., 1] - .104) / .040) ** 2) * .040 - .040), .01 - p[..., 2]); out.append(sdfp(vs, (-.16, .02, -.02), (.16, .16, .19), "#2b3a55", "", "gloss", .0030, 700))
    for s in (1, -1): V, F = puck(.016, .008, 0, 16); V = np.stack([V[:, 1] * s + s * .143, V[:, 0] + .058, V[:, 2] + .010], 1); out.append(hp(V, F if s < 0 else [q[::-1] for q in F], "#c9ccd2", "", "metal", .8))
    return out
def santa(fn):
    f = lambda p: U(U(I(crown_shape(p, .003), .070 - .10 * p[..., 2] - p[..., 1], .004), cone(p, (0, .150, -.02), (.055, .215, -.065), .085, .050), .05), cone(p, (.055, .215, -.065), (.138, .150, -.100), .044, .018), .03); g = lambda p: sub(f(p), crown_shape(p, -.007)); r = lambda p: I(np.abs(crown_shape(p, .010)) - .018, np.abs(p[..., 1] - .066 + .12 * p[..., 2]) - .018, .018) + .0030 * np.sin(p[..., 0] * 160) * np.sin(p[..., 1] * 160) * np.sin(p[..., 2] * 160); pm = lambda p: sph(p, (.150, .128, -.106), .030) + .0035 * np.sin(p[..., 0] * 200) * np.sin(p[..., 1] * 200) * np.sin(p[..., 2] * 200); return [sdfp(g, (-.16, .03, -.19), (.18, .28, .17), "#ffffff", "hat", tris=1400), sdfp(r, (-.18, .01, -.20), (.18, .13, .19), "#fbf7f0", "", tris=1100), sdfp(pm, (.10, .08, -.15), (.19, .17, -.06), "#fbf7f0", "", tris=320)]
def lifted(fn_, up, back=0.):
    def f(fn):
        P = fn_(fn)
        for p in P: p.V = p.V + [0, up, back]
        return P
    return f
HATS = dict(cap=lifted(cap, .016, -.004), beanie=lifted(beanie, .014, -.004), cowboy=lifted(cowboy, .014, -.002), crown=crown, headphones=headphones, party=party, helmet=helmet, santa=lifted(santa, .014, -.004)); COVER = {"cap", "beanie", "cowboy", "helmet", "santa"}
EX, EY = .0503, -.001
def loop(pts, r, col, slot="", kind="gloss", ink=.6, k=6, sq=1.): P = np.array(pts + pts[:1] + pts[1:2], float); V, F = tube(P, r, k, sq=sq, up=(0, 0, 1.), cap=False); return hp(V, F, col, slot, kind, ink)
def specs(shape, r, col="#ffffff", slot="glasses", lens=None, z=.1175, bar=.012, kind="gloss"):
    out = []
    for s in (1, -1):
        P = [(s * (EX + x), EY + y, z - 1.9 * (abs(EX + x) ** 2) + .003) for x, y in shape]; out.append(loop(P, r, col, slot, kind))
        if lens == "clear":
            c = np.mean(P, 0) + [0, 0, .0005]; w = np.ptp(np.array(P)[:, 0]) / 2
            for q, l in ((-.18, .62), (.16, .40)): V = np.array([(q * w - .10 * w, -.45 * l * w, 0), (q * w + .02 * w, -.45 * l * w, 0), (q * w + .34 * l * w + .06 * w, .62 * l * w, 0), (q * w + .34 * l * w - .06 * w, .62 * l * w, 0)]) + c; out.append(hp(V, [(0, 1, 2, 3)], "#ffffff", "", "glow", 0.))
        elif lens: c = np.mean(P, 0); V = np.array([c] + P); F = [(0, i + 1, (i + 1) % len(P) + 1)[::s] for i in range(len(P))]; out.append(hp(V, F, lens if isinstance(lens, str) else lens[s < 0], "", "glass", 0.))
        x1 = max(x for x, y in shape); V, F = tube([(s * (EX + x1), EY + .008, z - 1.9 * (EX + x1) ** 2 + .002), (s * .1035, EY + .010, .058), (s * .1085, EY + .010, .010), (s * .1090, EY - .004, -.022)], r * .85, 6, up=(0, 1, 0)); out.append(hp(V, F, col, slot, kind, .6))
    x0 = min(x for x, y in shape); V, F = tube([(-(EX + x0), EY + .004, z), (0, EY + bar, z + .005), (EX + x0, EY + .004, z)], r * .9, 6, up=(0, 1, 0)); out.append(hp(V, F, col, slot, kind, .6)); return out
ell2 = lambda a, b, n=26, p=2.: [(a * math.copysign(abs(math.cos(t)) ** (2 / p), math.cos(t)), b * math.copysign(abs(math.sin(t)) ** (2 / p), math.sin(t))) for t in np.arange(n) / n * TAU]
def vr(fn):
    f = lambda p: sub(np.maximum.reduce([np.abs(p[..., 0]) - .104, np.abs(p[..., 1] + .001) - .050, np.abs(p[..., 2] - .112) - .044]) * .5 + .5 * ell(p, (0, -.001, .104), (.124, .064, .068)), ell(p, (0, -.078, .125), (.034, .040, .06)), .01); scr = lambda p: np.maximum(np.maximum(np.abs(f(p) - .0030) - .0022, np.sqrt((p[..., 0] / .088) ** 2 + ((p[..., 1] - .004) / .033) ** 2) * .03 - .03), .125 - p[..., 2]); out = [sdfp(f, (-.14, -.08, .02), (.14, .08, .20), "#f3f0ea", "", "gloss", .0036, 900), sdfp(scr, (-.12, -.06, .11), (.12, .07, .20), "#15151f", "", "gloss", .0026, 420, 0.)]
    st = lambda p: I(np.abs(ell(p, (0, .010, -.010), (.122, .5, .134))) - .004, np.abs(p[..., 1] - .016) - .013, .003) + np.where(p[..., 2] > .070, 1., 0.); out.append(sdfp(st, (-.14, -.01, -.16), (.14, .040, .09), "#26262e", "", "cloth", .0036, 500)); V, F = tube([(-.056, .006, .1770), (0, .008, .1820), (.056, .006, .1770)], .0032, 6, up=(0, 1, 0)); out.append(hp(V, F, "#ffffff", "glasses", "glow", 0.)); return out
GLASSES = dict(round=lambda fn: specs(ell2(.0340, .0330), .0030, lens="clear", kind="metal"), shades=lambda fn: specs(ell2(.0370, .0290, 26, 2.7), .0040, lens="#17171f"), nerd=lambda fn: specs(ell2(.0360, .0290, 28, 4.5), .0052, lens="clear"), **{"3d": lambda fn: specs(ell2(.0375, .0270, 28, 7.), .0055, lens=("#22c3ee", "#ff3048"))}, vr=vr)
# ---------- neck ----------
def chain(k):
    B = k.B; n = B.J["neck"]; P = [np.array([math.sin(t) * .088, n[1] - .030 - .030 * (1 + math.cos(t)) - .045 * max(0, math.cos(t)) ** 2, n[2] + math.cos(t) * .10 + .004]) for t in np.arange(40) / 40 * TAU]; return neck_part(k, [merge_links(P, .0052), ], "#ffffff", "neck", "metal", pend=True)
def merge_links(P, r):
    L = []; m = len(P)
    for i in range(m): a, b = P[i], P[(i + 1) % m]; d = (b - a) * .62; c = (a + b) / 2; L.append(tube([c - d, c + d], r, 6, sq=.7 if i % 2 else 1.2, up=(0, .3, 1)))
    from toon import merge; return merge(L)
def wrap(k, V):
    """sit neck pieces on the chest"""
    T = k.B.T; out = V.copy()
    for i, v in enumerate(V):
        h = T.find_nearest(Vector(v)); p, n = np.array(h[0]), np.array(h[1]); d = (v - p) @ n; g = .030
        if d < g and np.linalg.norm(v - p) < .08: out[i] = v + n * (g - d)
    return out
def neck_part(k, L, col, slot, kind, pend=False):
    out = []
    for V, F in L: p = Part(wrap(k, V), F, col, slot, kind, None, None, .6); out.append(p)
    if pend: y = k.nk - .165; h = drop_on(k.B.TL, 0, y); q = sphp(h[0] + [0, 0, .040], .015, col, slot, kind, .7, 8, (1, 1.25, .5)); q.bone = None; out.append(q)
    for p in out: chestw(k, p)
    return out
def chestw(k, p): t = sst(k.nk - .02, k.nk + .03, p.V[:, 1])[:, None]; s = sst(k.ch - .02, k.spine, p.V[:, 1])[:, None]; p.bn = ["chest", "neck", "spine"]; p.K = np.concatenate([(1 - t) * (1 - s), t * .5, s], 1); p.K[:, 0] += t[:, 0] * .5; return p
def scarf(k):
    n = k.B.J["neck"]; t = np.arange(30) / 30 * TAU; P = np.stack([np.sin(t) * .094, n[1] + .016 + .012 * np.sin(t * 2) - .016 * np.cos(t), n[2] - .006 + np.cos(t) * .098], 1); V, F = tube(np.concatenate([P, P[:2]]), .031 + .004 * np.sin(t[np.arange(32) % 30] * 5), 9, sq=1.05, up=(0, 1, 0), cap=False); a = Part(V, F, "#ffffff", "neck", "cloth"); h = lambda x, y: drop_on(k.B.TL, x, y)[0] + [0, 0, .034]; V, F = tube([n + [.045, -.012, .098], h(.056, k.nk - .10), h(.066, k.nk - .20), h(.070, k.nk - .27)], [.024, .030, .031, .032], 9, sq=.42, up=(0, 0, 1)); y = V[:, 1]; b = Part(V, F, np.where((np.sin(y * 130) > .55)[:, None], hexc("#fff3dc") * 1.0, hexc("#ffffff")), "neck", "cloth"); return [chestw(k, a), chestw(k, b)]
def bowtie(k):
    c = drop_on(k.B.TL, 0, k.nk - .045)[0] + [0, 0, .042]; out = []
    for s in (1, -1): V, F = tube([c + [s * .006, 0, 0], c + [s * .026, .001, .004], c + [s * .046, .003, .0]], [.009, .018, .025], 9, sq=.5, up=(0, 0, 1)); out.append(chestw(k, Part(V, F, "#ffffff", "neck", "cloth")))
    q = sphp(c + [0, 0, .004], .0115, "#d8d8d8", "neck", "cloth", .8, 10, (1, 1.1, .8)); q.bone = None; return out + [chestw(k, q)]
def lanyard(k):
    n = k.B.J["neck"]; y1 = k.spine + .075; f = lambda x, y: drop_on(k.B.TL, x, y)[0] + [0, 0, .030]; out = []
    for s in (1, -1): P = [n + [s * .02, .030, -.075], n + [s * .072, .018, -.035], n + [s * .083, .002, .025], f(s * .066, k.nk - .07), f(s * .040, k.ch - .03), f(s * .010, y1 + .02)]; V, F = tube(np.array(P), .0085, 6, sq=.35, up=nrm(np.array(P) - (n + [0, -.06, -.02]))); out.append(chestw(k, Part(V, F, "#ffffff", "neck", "cloth", None, None, .6)))
    c = f(0, y1 - .035) + [0, 0, .006]; bx = lambda w, h, d, z=0., dy=0.: (np.array([(x * w, y * h + dy, q * d + z) for q in (-1, 1) for y in (-1, 1) for x in (-1, 1)]) + c, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); fl = lambda V, F, col, slot="", ink=.7, kind="gloss": chestw(k, Part(V, F, col, slot, kind, None, None, ink)); out += [fl(*bx(.032, .042, .0025), "#f8f5ee"), fl(*bx(.032, .009, .0032, dy=.032), "#ffffff", "neck", 0.), fl(*bx(.013, .013, .0032, dy=.004), jag3.SK, "", 0.), fl(*bx(.015, .008, .0034, dy=.017), "#241a18", "", 0.), fl(*bx(.022, .0022, .0032, dy=-.018), "#8a8a92", "", 0.), fl(*bx(.016, .0022, .0032, dy=-.026), "#b9b9c0", "", 0.), fl(*bx(.006, .006, .004, dy=.046), "#c9ccd2", "", .6, "metal")]; return out
NECKS = dict(chain=chain, scarf=scarf, bowtie=bowtie, lanyard=lanyard)

def held(B, P, side=-1):
    """put parts made in palm space into a hand"""
    J = B.J; h, H = J["handL"], B.hand; o = h + H["d"] * np.linalg.norm(J["fingL"] - h) * .82 + H["palm"] * .030; R = np.stack([H["thumb"], H["d"], H["palm"]], 1); out = []
    if np.linalg.det(R) < 0: R[:, 2] *= 1
    for p in P:
        q = copy_part(p); q.V = (p.V @ R.T + o) * [side, 1, 1]; q.N = nrm(p.N @ R.T) * [side, 1, 1]; fl = (np.linalg.det(R) < 0) != (side < 0); q.F = [f[::-1] for f in p.F] if fl else p.F; q.bone = None; q.K = np.ones((len(q.V), 1)); q.bn = ["hand" + "LR"[side < 0]]; out.append(q)
    return out
def copy_part(p): import copy; return copy.copy(p)
def bxp(c, w, h, d, col, slot="", kind="gloss", r=.0): x, y, z = c; V = np.array([(x + a * w, y + b * h, z + e * d) for e in (-1, 1) for b in (-1, 1) for a in (-1, 1)]); return hp(V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], col, slot, kind)
def controller():
    f = lambda p: U(U(ell(p, (0, .004, .010), (.074, .026, .016)), ell(p * np.array([1, 1, 1], f4), (.058, -.018, .008), (.024, .034, .016), rotm(0, 0, .35)), .02), ell(p, (-.058, -.018, .008), (.024, .034, .016), rotm(0, 0, -.35)), .02); P = [sdfp(f, (-.10, -.07, -.02), (.10, .05, .04), "#2a2832", "", "gloss", .0035, 700)]
    for x, y, c in ((.040, .016, "#ffd166"), (.052, .006, "#ff5d6c"), (.028, .006, "#4db7ff"), (.040, -.004, "#5fd38a")): P.append(sphp((x, y, .0255), .0056, c, "", "gloss", .3, 7, (1, 1, .6)))
    P += [bxp((-.040, .006, .0255), .0125, .0040, .0030, "#c9c7d2"), bxp((-.040, .006, .0255), .0040, .0125, .0030, "#c9c7d2"), sphp((-.018, -.012, .0265), .0095, "#15141b", "", "gloss", .4, 9, (1, 1, .8)), sphp((.018, -.012, .0265), .0095, "#15141b", "", "gloss", .4, 9, (1, 1, .8)), bxp((0, .012, .0265), .012, .0060, .0012, "#ffffff", "hand", "glow")]; return P
def lathe(rows, col, slot="", kind="gloss", n=22):
    """rows: (radius, height) along x (the thumb side), so a cup stands upright in the hand"""
    V = np.array([(h, r * math.cos(i / n * TAU), r * math.sin(i / n * TAU)) for r, h in rows for i in range(n)]); F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(rows) - 1) for i in range(n)]; p = hp(V, F, col, slot, kind); s = np.sign(((p.N * (V * [0, 1, 1])).sum(1)).sum()) or 1; return p if s > 0 else hp(V, [f[::-1] for f in F], col, slot, kind)
def coffee():
    m = lambda P: [setattr(p, "V", p.V + [0, .010, .022]) or p for p in P]; return m([lathe([(.0, -.052), (.026, -.052), (.0275, -.049), (.0355, .050)], "#f7f2e8", kind="cloth"), lathe([(.0302, -.020), (.0312, -.021), (.0345, .024), (.0335, .025)], "#ffffff", "hand", "cloth"), lathe([(.0375, .048), (.0390, .050), (.0385, .056), (.0340, .060), (.0335, .066), (.0, .066)], "#3b2a22", kind="gloss")])
def phone():
    P = [bxp((.012, .008, .012), .056, .0285, .0042, "#1b1a22"), bxp((.012, .008, .0165), .0525, .0262, .0006, "#ffffff", "hand", "glow"), bxp((.040, .000, .0075), .012, .010, .0012, "#34323e")]; return P
def sword():
    """a chunky pixel sword"""
    P = [bxp((-.035, 0, .018), .035, .0085, .0085, "#5a3a26", "", "leather"), bxp((-.074, 0, .018), .0095, .0125, .0125, "#e2b04a", "", "metal"), bxp((.008, 0, .018), .0095, .0420, .0135, "#e2b04a", "", "metal")]; a = .0165
    for i in range(12): P.append(bxp((.034 + i * a * 2 * .98, 0, .018), a, .0165 if i < 11 else .0085, .0055, "#ffffff", "hand", "gloss")); P.append(bxp((.034 + i * a * 2 * .98, .0055, .018), a, .0045, .0062, "#f4fbff", "", "glow"))
    return P
HANDS = dict(controller=controller, coffee=coffee, phone=phone, sword=sword)
