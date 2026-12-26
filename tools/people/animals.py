from beast import *
from scipy.interpolate import CubicSpline
ALL = {}
def animal(f): ALL[f.__name__] = f; return f
def mix(a, b, w): return mixc(a, hexc(b) if isinstance(b, str) else b, w)
def bighead(c, k, w):
    """a bigger head: w(points) = 1 on the head, 0 on the body"""
    c = np.array(c, float); return lambda V: c + (V - c) * (1 + (k - 1) * w(V))[:, None]
def bump(q, c, r): return np.exp(-(((q - np.array(c)) / np.array(r)) ** 2).sum(-1))
@animal
def cow():
    """a white and brown Indian cow, dressed for Pongal: painted horns, bell and marigolds"""
    B = Beast("cow"); E = Eye((.118, 1.245, 1.015), .067, 42, 2, 4, iris="#5a2f16", lashes=3, lash=.0046)
    B.bone("root", (0, .80, -.05), None, ((0, .82, .18), (0, .84, -.42), .30)); B.bone("chest", (0, .84, .22), "root", ((0, .80, .30), (0, .86, .34), .26)); B.bone("neck", (0, .96, .46), "chest", ((0, .98, .52), (0, 1.08, .70), .15)); B.bone("head", (0, 1.13, .82), "neck", ((0, 1.21, .93), (0, 1.10, 1.14), .15)); B.bone("jaw", (0, 1.10, .96), "head", ((0, 1.035, 1.10), (0, 1.035, 1.16), .045))
    B.both(lambda S, m: B.bone("ear" + S, (.150 * m, 1.265, .875), "head", ((.215 * m, 1.245, .860), (.330 * m, 1.190, .850), .045)))
    for S, m in (("L", 1), ("R", -1)):
        B.bone("fa" + S, (.165 * m, .66, .33), "chest", ((.165 * m, .56, .34), (.165 * m, .36, .34), .085)); B.bone("fb" + S, (.165 * m, .33, .34), "fa" + S, ((.165 * m, .26, .345), (.165 * m, .02, .355), .065)); B.bone("ha" + S, (.160 * m, .72, -.44), "root", ((.170 * m, .60, -.46), (.175 * m, .40, -.50), .105)); B.bone("hb" + S, (.175 * m, .345, -.515), "ha" + S, ((.175 * m, .27, -.515), (.175 * m, .02, -.485), .062))
    B.bone("tailA", (0, 1.00, -.60), "root", ((0, .98, -.63), (0, .78, -.70), .035)); B.bone("tailB", (0, .74, -.715), "tailA", ((0, .70, -.72), (0, .38, -.735), .045))
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0]); d = ell(q, (0, .80, -.08), (.310, .310, .50)); d = U(d, ell(q, (0, .81, .28), (.255, .285, .26)), .12); d = U(d, ell(q, (.075, .87, -.44), (.200, .215, .215)), .12); d = U(d, ell(q, (0, 1.065, .28), (.105, .125, .165)), .11); d = U(d, cone(q, (0, .93, .42), (0, 1.13, .80), .175, .120), .11); d = U(d, ell(q, (0, .80, .55), (.030, .17, .13)), .08)
        h = ell(q, (0, 1.225, .92), (.158, .148, .175)); h = U(h, cone(q, (0, 1.20, .95), (0, 1.125, 1.10), .118, .098), .07); h = U(h, ell(q, (0, 1.105, 1.150), (.118, .088, .092)), .05); h = U(h, ell(q, (0, 1.050, 1.105), (.085, .055, .090)), .035); h = U(h, ell(q, (.090, 1.300, .930), (.060, .040, .060)), .05); h = E.socket(h, q, .035); d = U(d, h, .07)
        n = np.sqrt((((q - np.array([.050, 1.128, 1.232], f4)) / np.array([.021, .016, .020], f4)) ** 2).sum(-1)); d = sub(d, (n - 1) * .016, .008); mo = 1.062 + .020 * np.clip(q[..., 0] / .085, 0, 1.2) ** 2; d = d + (.0070 * np.exp(-((q[..., 1] - mo) / .0055) ** 2) * sst(1.02, 1.12, q[..., 2]) * sst(.118, .095, q[..., 0])).astype(f4)
        r = (q - np.array([.238, 1.222, .858], f4)) @ rot(.10, -.18, -.42).astype(f4); e = ell(r, (0, 0, 0), (.110, .056, .024)); e = sub(e, ell(r, (.012, .002, .026), (.082, .036, .020)), .010); d = U(d, e, .030)
        d = U(d, cone(q, (.160, .64, .33), (.165, .34, .345), .112, .066), .07); d = U(d, cone(q, (.165, .35, .345), (.165, .06, .355), .064, .062), .03); d = U(d, ell(q, (.168, .64, -.45), (.125, .205, .165)), .07); d = U(d, cone(q, (.175, .52, -.46), (.175, .335, -.520), .098, .064), .05); d = U(d, cone(q, (.175, .335, -.520), (.175, .06, -.485), .060, .060), .03); d = U(d, ell(q, (0, .505, -.25), (.105, .075, .115)), .04); return d.astype(f4)
    cream, br, pink = hexc("#f4eadc"), hexc("#9c5a34"), hexc("#e6a596")
    def A(V, N):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(cream[None], len(V), 0); C = mix(C, "#ddcdb9", .7 * sst(.62, .50, y) * (z < .8)); mz = sst(1.085, 1.150, z + .25 * (1.13 - y)) * (y > .95); C = mix(C, pink, mz); C = mix(C, "#cf8577", .6 * mz * sst(1.10, 1.03, y)); C = mix(C, "#7c3a34", .9 * np.exp(-(((x - .050) / .020) ** 2 + ((y - 1.128) / .016) ** 2)) * (z > 1.18)); mo = 1.062 + .020 * np.clip(x / .085, 0, 1.2) ** 2; C = mix(C, "#8a4640", .85 * np.exp(-((y - mo) / .005) ** 2) * (z > 1.08) * sst(.115, .095, x)); C = mix(C, "#f0b3a2", .7 * np.exp(-(((x - .125) / .035) ** 2 + ((y - 1.155) / .030) ** 2)) * (z > .98) * (z < 1.12))
        r = (np.stack([x, y, z], 1) - [.238, 1.222, .858]) @ rot(.10, -.18, -.42); C = mix(C, "#eeb0a0", sst(.004, .012, r[:, 2]) * sst(1.02, .85, np.sqrt((r[:, 0] / .095) ** 2 + (r[:, 1] / .046) ** 2)) * (x > .16)); C = mix(C, pink, sst(.555, .52, y) * np.exp(-((x / .13) ** 2 + ((z + .25) / .14) ** 2))); return C
    def m(V, N):
        x, y, z = V[:, 0], V[:, 1], V[:, 2]; n = noise3(V * [1, 1, 1], 2.6, 3) * .72 + noise3(V, 6., 5) * .28; v = (n - .5) * 2.6 + .42; v = v + .9 * bump(V, (.25, .92, -.18), (.22, .24, .22)) + .8 * bump(V, (-.28, .80, .20), (.22, .26, .18)) + .8 * bump(V, (-.12, 1.02, -.52), (.20, .20, .20)); f = sst(.80, .88, z) * (y > .98); face_ = 1.25 * np.exp(-(((np.abs(x) - .135) / .062) ** 2 + ((y - 1.250) / .110) ** 2 + ((z - .97) / .12) ** 2)); v = v * (1 - f) + face_ * f; ear = (np.abs(x) > .165) * (y > 1.05) * (z > .7); v = np.where(ear, 1.1, v); v = v * sst(.30, .46, y) * (1 - .9 * sst(.60, .50, y) * (z > -.4) * (z < .2)); return np.clip(v, 0, 1.6) * (1 - sst(1.09, 1.14, z + .25 * (1.13 - y)) * (y > .95))
    keep = lambda V: 1.0 * np.exp(-((np.linalg.norm((np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1]) - E.c, axis=1) - .05) / .035) ** 2) + .9 * (V[:, 2] > 1.05) * (V[:, 1] > .98) + .5 * (np.abs(V[:, 0]) > .15) * (V[:, 1] > 1.1) + .15
    body = B.skin(fn, (-.42, -.03, -.80), (.42, 1.46, 1.32), .0075, 6000, keep, A, lambda V, N: np.repeat(br[None], len(V), 0), m)
    for S, s in (("L", 1), ("R", -1)):
        E.parts(B, S, s, lidc=hexc("#8a4c2c")); P = [(.088, 1.330, .905), (.140, 1.400, .885), (.185, 1.490, .890), (.178, 1.590, .935), (.145, 1.655, .985)]; t = np.linspace(0, 1, 15); from scipy.interpolate import CubicSpline as CS; P = CS(np.linspace(0, 1, 5), np.array(P))(t); r = np.interp(t, [0, .2, 1], [.036, .032, .010]); c = np.where(t[:, None] < .36, hexc("#e8553c"), np.where(t[:, None] < .66, hexc("#f6c22f"), hexc("#2fa7a0"))); B.tube(P * [s, 1, 1], r, "#ffffff", "head", "gloss", 10, cols=c); B.blob(P[-1] * [s, 1, 1], .0155, "#d9a441", "head", "metal", n=(5, 8))
        for a, z_, yy in (("fb", .362, 0), ("hb", -.480, 0)): B.hoof(.1665 * s if a == "fb" else .1755 * s, z_ - .010, .068, .080, "#5b463c", a + S)
        for z_ in (-.21, -.30): B.blob((.050 * s, .432, z_), (.013, .030, .013), "#dd8f80", "root", "skin", n=(5, 7))
    t = np.linspace(0, 1, 12); P = np.stack([0 * t, np.interp(t, [0, .15, 1], [1.02, .97, .44]), np.interp(t, [0, .15, .4, 1], [-.585, -.655, -.70, -.735])], 1); B.tube(P, np.interp(t, [0, 1], [.034, .017]), "#f0e4d4", None, "fur", 8, W=B.w); 
    for i in range(9): a = i / 9 * TAU; B.tube([(0, .47, -.733), (.020 * math.cos(a), .40, -.735 + .020 * math.sin(a)), (.030 * math.cos(a), .31, -.738 + .028 * math.sin(a)), (.010 * math.cos(a), .235, -.740 + .012 * math.sin(a))], [.012, .017, .013, .001], "#7d4527", "tailB", "fur", 5)
    # rope, bell, marigolds
    n = 26; C0, ax = np.array([0, .955, .575]), nrm([0, .46, .89]); e2 = np.cross(ax, [1, 0, 0]); ringp = lambda a, k=1.: C0 + np.array([1, 0, 0]) * math.cos(a) * .188 * k + e2 * math.sin(a) * (.205 if math.sin(a) * e2[1] < 0 else .180) * k; fnp = B.fn; W_ = lambda V: B.w(V, ("neck", "chest"))
    def onto(P, o): P = np.asarray(P, f4)[None]; return np.asarray(P[0], float)
    for i in range(n): a = i / n * TAU; p = ringp(a); g, d = grad(fnp, p[None].astype(f4)); p = p - g[0] * (d[0] - .022); q = B.blob(p, .034, ("#f49b1f", "#f7c531", "#ef7d1a")[i % 3], None, "fur", n=(6, 8)); q.W_ = W_(q.V); q.V = q.V + nrm(q.V - p) * (.0035 * np.sin(q.V @ np.array([900., 700., 800.])))[:, None]
    p = np.array([0, .735, .700]); g, d = grad(fnp, p[None].astype(f4)); p = p - g[0] * (d[0] - .045); pr = [(.0, .040), (.022, .036), (.036, .018), (.043, -.020), (.054, -.044), (.050, -.050), (.0, -.046)]; k = 14; V = np.array([(r * math.cos(j / k * TAU), y, r * math.sin(j / k * TAU)) for r, y in pr for j in range(k)]) + p; F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(pr) - 1) for j in range(k)]; b = Part(V, F, "#d8a23a", "", "metal"); B.add(b, "neck"); B.blob(p + [0, -.054, 0], .014, "#a87a2a", "neck", "metal", n=(5, 7))
    g, d = grad(fnp, np.array([[0, 1.318, 1.075]], f4)); p = np.array([0, 1.318, 1.075]) - g[0] * d[0]; Mx = np.stack([[1, 0, 0], np.cross(g[0], [1, 0, 0]), g[0]], 1); B.blob(p, (.017, .024, .004), "#c4242c", "head", "flat", M=Mx, n=(5, 12)); B.blob(p + Mx[:, 1] * -.034, (.008, .008, .003), "#f2c12e", "head", "flat", M=Mx, n=(5, 8))
    B.shade(B.parts[1:], 14); big = bighead((0, 1.10, .74), 1.22, lambda V: sst(.62, .80, V[:, 2] + .35 * (V[:, 1] - 1.05)) * sst(.86, .98, V[:, 1])); B.warp(lambda V: big(V)); y = lambda t: np.interp(t, [0, .10, .52, .80, 3], [0, .10, .43, .70, 2.90]); B.warp(lambda V: np.stack([V[:, 0], y(V[:, 1]), V[:, 2]], 1)); return B

def quadbones(B, body, chest, neck, head, fa, fb, ha, hb, foot, r):
    """the usual four legged skeleton. points: (x, y, z) of the joints, r = thickness of the parts"""
    B.bone("root", body, None, ((0, body[1], body[2] + .06), (0, body[1] + .02, ha[2]), r[0])); B.bone("chest", chest, "root", ((0, chest[1] - .01, chest[2]), (0, chest[1], chest[2] + .04), r[0] * .95)); B.bone("neck", neck[0], "chest", (neck[0], neck[1], r[1])); B.bone("head", head[0], "neck", *head[1:])
def flat_wing(fn_, n, m):
    """a thin surface from fn_(s, c) -> xyz"""
    V = np.array([fn_(i / n, j / m) for i in range(n + 1) for j in range(m + 1)]); F = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]; return V, F
def deer_(name, stag):
    B = Beast(name); E = Eye((.0655, 1.046, .452), .0420, 47, 2, 3, iris="#4a2612", lashes=3, lash=.0032, a=.90, t=.84, b=.70)
    B.bone("root", (0, .62, -.02), None, ((0, .63, .06), (0, .65, -.20), .135)); B.bone("chest", (0, .64, .13), "root", ((0, .63, .15), (0, .66, .18), .125)); B.bone("neck", (0, .71, .22), "chest", ((0, .74, .25), (0, .90, .34), .075)); B.bone("head", (0, .955, .365), "neck", ((0, 1.03, .40), (0, .97, .54), .080)); B.bone("jaw", (0, .955, .44), "head", ((0, .925, .52), (0, .925, .545), .018))
    for S, m in (("L", 1), ("R", -1)):
        B.bone("ear" + S, (.066 * m, 1.100, .365), "head", ((.105 * m, 1.145, .350), (.155 * m, 1.205, .335), .030)); B.bone("fa" + S, (.072 * m, .57, .16), "chest", ((.074 * m, .48, .17), (.075 * m, .31, .175), .045)); B.bone("fb" + S, (.075 * m, .285, .175), "fa" + S, ((.075 * m, .24, .176), (.075 * m, .02, .18), .030)); B.bone("ha" + S, (.075 * m, .62, -.20), "root", ((.082 * m, .54, -.22), (.085 * m, .37, -.25), .062)); B.bone("hb" + S, (.085 * m, .325, -.272), "ha" + S, ((.085 * m, .27, -.27), (.085 * m, .02, -.245), .030))
    B.bone("tailA", (0, .72, -.315), "root", ((0, .69, -.345), (0, .64, -.362), .032))
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0], .004); d = ell(q, (0, .625, -.03), (.130, .140, .265)); d = U(d, ell(q, (0, .630, .150), (.118, .150, .135)), .07); d = U(d, ell(q, (.030, .655, -.205), (.105, .130, .120)), .07); d = U(d, cone(q, (0, .70, .20), (0, .955, .365), .088, .058), .06)
        h = ell(q, (0, 1.032, .400), (.090, .083, .096)); h = U(h, cone(q, (0, 1.010, .435), (0, .963, .545), .064, .037), .045); h = U(h, ell(q, (0, .940, .520), (.030, .022, .045)), .02); h = E.socket(h, q, .022); d = U(d, h, .035); mo = .944 + .012 * np.clip(q[..., 0] / .035, 0, 1.3) ** 2; d = d + (.0032 * np.exp(-((q[..., 1] - mo) / .0030) ** 2) * sst(.485, .53, q[..., 2]) * (q[..., 0] < .045)).astype(f4)
        r = (q - np.array([.110, 1.152, .348], f4)) @ rot(.35, -.25, -.82).astype(f4); e = ell(r, (0, 0, 0), (.036, .092, .015)); e = sub(e, ell(r, (0, -.006, .013), (.024, .072, .012)), .006); d = U(d, e, .016)
        d = U(d, cone(q, (.070, .56, .16), (.075, .29, .175), .052, .027), .04); d = U(d, cone(q, (.075, .29, .175), (.075, .05, .18), .027, .021), .015); d = U(d, ell(q, (.078, .575, -.215), (.062, .125, .092)), .04); d = U(d, cone(q, (.084, .48, -.225), (.085, .325, -.272), .050, .028), .03); d = U(d, cone(q, (.085, .325, -.272), (.085, .05, -.245), .027, .021), .015); d = U(d, ell(q, (0, .690, -.340), (.034, .062, .028)), .025); return d.astype(f4)
    fawn, cr = hexc("#c78a55"), hexc("#fbf0dd")
    def A(V, N):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(fawn[None], len(V), 0); C = mix(C, "#9a5f35", .75 * sst(.69, .765, y) * (z < .24) * (z > -.33)); C = mix(C, cr, sst(.585, .515, y) * (z > -.30) * (z < .26) * (x < .085)); C = mix(C, cr, .95 * sst(.25, .33, z) * sst(.05, .02, x) * sst(.92, .86, y) * sst(.62, .70, y) * (N[:, 2] > .1)); C = mix(C, "#a9713f", .6 * sst(.34, .20, y)); C = mix(C, cr, np.exp(-(((x) / .042) ** 2 + ((y - .925) / .022) ** 2)) * (z > .42)); C = mix(C, cr, .85 * np.exp(-(((x - .058) / .026) ** 2 + ((y - 1.002) / .016) ** 2)) * (z > .42)); C = mix(C, "#8a5230", .8 * np.exp(-((x / .035) ** 2 + ((y - 1.095) / .035) ** 2)) * (z > .38)); C = mix(C, "#f2b7a0", .45 * np.exp(-(((x - .066) / .018) ** 2 + ((y - .985) / .014) ** 2)) * (z > .44)); C = mix(C, cr, sst(.70, .62, y) * (z < -.335)); mo = .944 + .012 * np.clip(x / .035, 0, 1.3) ** 2; C = mix(C, "#6b3a28", .8 * np.exp(-((y - mo) / .0028) ** 2) * (z > .50) * (x < .040))
        r = (np.stack([x, y, z], 1) - [.110, 1.152, .348]) @ rot(.35, -.25, -.82); C = mix(C, "#f3cdb4", sst(.001, .006, r[:, 2]) * sst(1.02, .82, np.sqrt((r[:, 0] / .030) ** 2 + (r[:, 1] / .082) ** 2)) * (x > .06) * (y > 1.07)); return C
    m = lambda V, N: np.clip(sst(.555, .62, V[:, 1]) * sst(.24, .17, V[:, 2]) * sst(-.345, -.28, V[:, 2]) * (V[:, 1] < .86), 0, 1)
    uv = lambda V, N: np.stack([V[:, 2] / .050, np.arctan2(V[:, 0], V[:, 1] - .56) * .150 / .046], 1) / 3 * np.where(m(V, N) > .01, 1, 0)[:, None] + np.where(m(V, N) > .01, 0, -4)[:, None]
    keep = lambda V: np.exp(-((np.linalg.norm(np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1] - E.c, axis=1) - .03) / .024) ** 2) + .8 * (V[:, 2] > .47) * (V[:, 1] > .88) + .5 * (np.abs(V[:, 0]) > .07) * (V[:, 1] > 1.08) + .12
    B.skin(fn, (-.22, -.02, -.40), (.22, 1.27, .62), .0052, 5200, keep, A, lambda V, N: np.repeat(cr[None], len(V), 0), m, uv, ao=(.015, .035, .08, .16))
    B.blob((0, .985, .578), (.021, .015, .013), "#2a1a18", "head", "gloss", n=(6, 10))
    for S, s in (("L", 1), ("R", -1)):
        E.parts(B, S, s, lidc="#b07343")
        for a, z_ in (("fb", .187), ("hb", -.238)): B.hoof(.075 * s if a == "fb" else .085 * s, z_ - .007, .0245, .042, "#33241f", a + S)
        if stag:
            P = CubicSpline(np.linspace(0, 1, 5), [(.030, 1.100, .372), (.052, 1.175, .340), (.092, 1.260, .322), (.105, 1.345, .345), (.080, 1.425, .385)])(np.linspace(0, 1, 13)); B.tube(P * [s, 1, 1], np.interp(np.linspace(0, 1, 13), [0, .1, .8, 1], [.0165, .0135, .0095, .003]), "#d9bd94", "head", "fur", 8)
            for i, e in ((3, (.046, 1.222, .420)), (7, (.142, 1.345, .300))): p = P[i]; e = np.array(e); B.tube(np.array([p, (p + e) / 2 + [0, -.008, 0], e]) * [s, 1, 1], [.010, .0085, .0025], "#e0c7a0", "head", "fur", 7)
    big = bighead((0, .955, .365), 1.24, lambda V: sst(.90, .985, V[:, 1] + .35 * (V[:, 2] - .36))); B.shade(B.parts[1:], 12, .12); B.warp(big); y = lambda t: np.interp(t, [0, .05, .50, .70, 3], [0, .05, .43, .61, 2.91]); B.warp(lambda V: np.stack([V[:, 0], y(V[:, 1]), V[:, 2]], 1)); return B
@animal
def deer(): return deer_("deer", True)
@animal
def doe(): return deer_("doe", False)
@animal
def rabbit():
    B = Beast("rabbit"); E = Eye((.0575, .292, .152), .0315, 50, 2, 0, iris="#4a2414", lashes=2, lash=.0022, a=.92, t=.90, b=.80)
    B.bone("root", (0, .10, -.05), None, ((0, .14, -.06), (0, .16, .04), .095)); B.bone("chest", (0, .15, .04), "root", ((0, .15, .06), (0, .17, .07), .072)); B.bone("head", (0, .215, .075), "chest", ((0, .27, .11), (0, .25, .18), .080)); B.bone("tailA", (0, .115, -.165), "root", ((0, .12, -.19), (0, .122, -.195), .034))
    for S, m in (("L", 1), ("R", -1)): B.bone("ear" + S, (.028 * m, .335, .085), "head", ((.034 * m, .39, .078), (.046 * m, .43, .072), .024)); B.bone("tip" + S, (.050 * m, .435, .070), "ear" + S, ((.056 * m, .46, .066), (.066 * m, .52, .058), .022)); B.bone("fa" + S, (.040 * m, .095, .085), "chest", ((.041 * m, .06, .100), (.042 * m, .02, .125), .026)); B.bone("ha" + S, (.070 * m, .115, -.055), "root", ((.074 * m, .10, -.055), (.075 * m, .07, -.050), .062)); B.bone("hb" + S, (.075 * m, .028, -.045), "ha" + S, ((.075 * m, .018, -.03), (.075 * m, .018, .06), .024))
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0], .003); d = ell(q, (0, .140, -.050), (.096, .110, .132)); d = U(d, ell(q, (0, .155, .055), (.074, .088, .074)), .05); h = ell(q, (0, .270, .110), (.083, .076, .084)); h = U(h, sph(q, (.036, .247, .152), .037), .03); h = U(h, ell(q, (0, .247, .186), (.027, .021, .022)), .02); h = E.socket(h, q, .016); d = U(d, h, .030); d = d + (.0022 * np.exp(-(q[..., 0] / .0022) ** 2) * np.exp(-((q[..., 1] - .243) / .008) ** 2) * (q[..., 2] > .19)).astype(f4)
        r = (q - np.array([.048, .430, .072], f4)) @ rot(.10, -.10, -.16).astype(f4); e = ell(r, (0, 0, 0), (.0275, .108, .0135)); e = sub(e, ell(r, (0, -.006, .012), (.018, .088, .0105)), .005); d = U(d, e, .014)
        d = U(d, cone(q, (.040, .095, .080), (.042, .022, .115), .029, .021), .022); d = U(d, ell(q, (.042, .017, .128), (.021, .0165, .032)), .012); d = U(d, ell(q, (.072, .092, -.055), (.048, .080, .080)), .025); d = U(d, ell(q, (.076, .019, .012), (.024, .0185, .068)), .014); tl = np.sqrt(((q - np.array([0, .122, -.190], f4)) ** 2).sum(-1)) - .036 - .0035 * np.sin(q[..., 0] * 190) * np.sin(q[..., 1] * 170) * np.sin(q[..., 2] * 180); return U(d, tl.astype(f4), .010).astype(f4)
    def A(V, N):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(hexc("#f7f0e8")[None], len(V), 0); C = mix(C, "#dcc9b6", .55 * sst(.12, .05, y) * (z < .1)); C = mix(C, "#ffffff", np.exp(-((x / .04) ** 2 + ((y - .238) / .022) ** 2)) * (z > .16)); C = mix(C, "#f7b5a8", .65 * np.exp(-(((x - .058) / .018) ** 2 + ((y - .250) / .013) ** 2)) * (z > .12)); C = mix(C, "#8f5a50", .7 * np.exp(-(x / .0018) ** 2) * np.exp(-((y - .242) / .008) ** 2) * (z > .19)); r = (np.stack([x, y, z], 1) - [.048, .430, .072]) @ rot(.10, -.10, -.16); return mix(C, "#f2ada2", sst(.000, .005, r[:, 2]) * sst(1.02, .80, np.sqrt((r[:, 0] / .023) ** 2 + (r[:, 1] / .098) ** 2)) * (y > .335))
    keep = lambda V: np.exp(-((np.linalg.norm(np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1] - E.c, axis=1) - .024) / .018) ** 2) + .8 * (V[:, 2] > .165) + .6 * (V[:, 1] > .345) + .12
    b = B.skin(fn, (-.16, -.01, -.24), (.16, .56, .24), .0036, 4200, keep, A, "#c9b8a8", ao=(.010, .022, .05, .10)); b.tint = np.ones(len(b.V)); B.blob((0, .262, .2085), (.0095, .0068, .0055), "#e8808a", "head", "gloss", n=(5, 8))
    for S, s in (("L", 1), ("R", -1)):
        E.parts(B, S, s, lidc="#e8d3c6")
        for k in (-1, 0, 1): B.tube([(.018 * s, .247 + .004 * k, .203), (.050 * s, .250 + .012 * k, .208), (.082 * s, .247 + .020 * k, .196)], [.0011, .0009, .0002], "#ffffff", "head", "flat", 4)
    B.shade(B.parts[1:], 10, .06); return B
def bird_eyes(B, c, R, yaw, **k):
    E = Eye(c, R, yaw, **{**dict(lashes=0, lash=R * .05, a=.95, t=.92, b=.88, ri=.95), **k}); return E
@animal
def duck():
    """a drake with a green head"""
    B = Beast("duck"); E = bird_eyes(B, (.0470, .293, .180), .0225, 50, iris="#4a2614"); duckbones(B)
    fn = duckfn(E); 
    def A(V, N):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(hexc("#d9d2c6")[None], len(V), 0); C = mix(C, "#7b4a31", sst(.03, .075, z) * sst(.205, .19, y)); C = mix(C, "#f7f4ee", np.exp(-((y - .196) / .0085) ** 2) * (z > .02)); C = mix(C, "#8f8576", .75 * sst(.115, .15, y) * (z < .02)); C = mix(C, "#2c2a30", sst(-.165, -.215, z)); C = mix(C, "#f3efe7", sst(-.12, -.15, z) * sst(-.19, -.165, z)); return C
    b = B.skin(fn, (-.14, -.07, -.30), (.14, .37, .26), .0036, 3600, duckkeep(E), A, "#1c7a52", lambda V, N: 1.2 * sst(.199, .208, V[:, 1]) * (V[:, 2] > .02), ao=(.010, .022, .05, .10)); b2 = b
    duckparts(B, E, "#8d8375", "#b9ae9d", "#3a57a8", "#f0b429", "#155c3e"); t = np.linspace(0, TAU, 21); P = np.stack([np.sin(t) * .10, .201 + .010 * np.cos(t), .128 + np.cos(t) * .10], 1)
    for _ in range(30): g, d = grad(fn, P.astype(f4), .002); d = np.asarray(d); P[:, [0, 2]] -= (nrm(g * [1, 0, 1]) * np.clip(d - .001, -.02, .02)[:, None])[:, [0, 2]] * .8
    B.tube(P, .0078, "#fbf8f2", None, "fur", 7, W=lambda V: B.w(V, ("neck", "head"), 6), sq=.8); return B
@animal
def duckling():
    B = Beast("duckling", .62); E = bird_eyes(B, (.0470, .293, .180), .0255, 48, iris="#2a1610"); duckbones(B); fn = duckfn(E)
    def A(V, N): y, z = V[:, 1], V[:, 2]; C = np.repeat(hexc("#fbd548")[None], len(V), 0); C = mix(C, "#ffe98f", sst(.09, .02, y)); return mix(C, "#e3a92c", .7 * sst(.30, .335, y) + .5 * sst(.12, .16, y) * (z < .02))
    B.skin(fn, (-.14, -.07, -.30), (.14, .37, .26), .0036, 2600, duckkeep(E), A, "#f3b93a", ao=(.010, .022, .05, .10)); duckparts(B, E, "#f2c03a", "#fbd960", None, "#ef8b2c", "#e0a42c"); big = bighead((0, .20, .13), 1.42, lambda V: sst(.165, .235, V[:, 1]) * (V[:, 2] > -.02)); B.warp(big); return B
def duckbones(B):
    B.bone("root", (0, .06, -.02), None, ((0, .07, -.08), (0, .08, .05), .095)); B.bone("neck", (0, .14, .115), "root", ((0, .165, .125), (0, .215, .133), .046)); B.bone("head", (0, .235, .137), "neck", ((0, .275, .145), (0, .270, .17), .062)); B.bone("tailA", (0, .115, -.170), "root", ((0, .14, -.21), (0, .165, -.255), .03))
    for S, m in (("L", 1), ("R", -1)): B.bone("wing" + S, (.070 * m, .135, .045), "root"); B.bone("foot" + S, (.045 * m, .000, -.02), "root")
def duckfn(E):
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0], .003); d = ell(q, (0, .070, -.025), (.104, .088, .170)); d = U(d, ell(q, (0, .085, .085), (.082, .088, .085)), .05); d = U(d, cone(q, (0, .105, -.145), (0, .170, -.258), .052, .010), .04); d = U(d, cone(q, (0, .13, .115), (0, .235, .137), .050, .043), .035); h = ell(q, (0, .278, .145), (.064, .061, .069)); h = U(h, sph(q, (.026, .262, .172), .036), .02); h = E.socket(h, q, .012); return U(d, h, .022).astype(f4)
    return fn
def duckkeep(E): return lambda V: np.exp(-((np.linalg.norm(np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1] - E.c, axis=1) - .017) / .013) ** 2) + .15
def duckparts(B, E, wing, wing2, mirror_, beak, lid):
    B.blob((0, .262, .226), (.031, .0105, .040), beak, "head", "gloss", M=rot(0, -.10), n=(7, 14)); B.blob((0, .2665, .250), (.027, .0085, .020), beak, "head", "gloss", M=rot(0, -.35), n=(6, 12)); B.blob((0, .250, .218), (.024, .0070, .032), np.clip(hexc(beak) * .86, 0, 1), "head", "gloss", n=(6, 12))
    for S, s in (("L", 1), ("R", -1)):
        E.parts(B, S, s, lidc=lid); B.blob((.009 * s, .2715, .238), (.0022, .0012, .0036), "#4a2a14", "head", "flat", n=(4, 6))
        def w(u, v): """u along the wing, v from the top edge down""" ; z = .085 - .255 * u; x = .086 + .030 * math.sin(math.pi * min(1, u * 1.12)) ** .8 * (1 - .15 * v) - .050 * u ** 2.2; y = .150 - .022 * u + .030 * u ** 2 - v * (.105 * math.sin(math.pi * (.10 + .80 * (1 - u) ** .8)) ** .7 + .010) * (1 - .55 * u); return (x + .010 * math.sin(v * math.pi), y - .006 * abs(math.sin(u * 5 * math.pi)) * v, z)
        V, F = flat_wing(w, 14, 6); u, v = np.repeat(np.linspace(0, 1, 15), 7), np.tile(np.linspace(0, 1, 7), 15)
        for _ in range(4): g, d = grad(B.fn, V.astype(f4), .002); V = V - g * np.clip(d - (.0045 + .009 * np.sin(np.pi * np.clip(v * .8 + .15, 0, 1)) * np.sin(np.pi * np.clip(u * .9 + .08, 0, 1))), -.03, .03)[:, None] * .9
        g, d = grad(B.fn, V.astype(f4), .002); V2 = V - g * .011; n = len(V); q = Part(np.concatenate([V, V2]) * [s, 1, 1], ([f for f in F] + [tuple(i + n for i in f[::-1]) for f in F]) if s > 0 else ([f[::-1] for f in F] + [tuple(i + n for i in f) for f in F]), wing, "", "fur"); u = np.tile(np.repeat(np.linspace(0, 1, 15), 7), 2); v = np.tile(np.tile(np.linspace(0, 1, 7), 15), 2); C = np.repeat(hexc(wing)[None], len(q.V), 0); C = mix(C, wing2, .8 * sst(.5, .1, u)); 
        if mirror_: C = mix(C, mirror_, sst(.50, .56, u) * sst(.80, .74, u) * sst(.35, .5, v)); C = mix(C, "#f4f0e8", np.exp(-((u - .50) / .03) ** 2) * sst(.35, .5, v)); C = mix(C, "#4b443c", sst(.80, .88, u))
        q.C = C; q.T = C.copy(); B.add(q, "wing" + S); B.blob((.047 * s, -.040, -.030), (.024, .006, .034), "#f08a2a", "foot" + S, "gloss", n=(5, 10)); B.tube([(.045 * s, .00, -.02), (.047 * s, -.036, -.035)], [.008, .007], "#e87f22", "foot" + S, "gloss", 6)
    B.shade(B.parts[1:], 10, .05)
@animal
def penguin():
    B = Beast("penguin"); E = bird_eyes(B, (.0480, .428, .102), .0280, 24, iris="#2a1a14", a=.92, t=.92, b=.86)
    B.bone("root", (0, .10, 0), None, ((0, .14, 0), (0, .20, .01), .135)); B.bone("chest", (0, .23, 0), "root", ((0, .25, 0), (0, .29, .0), .115)); B.bone("head", (0, .335, .005), "chest", ((0, .41, .015), (0, .43, .02), .105)); B.bone("tailA", (0, .055, -.105), "root", ((0, .045, -.13), (0, .035, -.16), .025))
    for S, m in (("L", 1), ("R", -1)): B.bone("wing" + S, (.108 * m, .318, .0), "chest", ((.142 * m, .25, 0), (.172 * m, .15, 0), .026)); B.bone("foot" + S, (.055 * m, .035, .01), "root")
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0], .003); d = ell(q, (0, .185, .0), (.136, .165, .126)); d = U(d, ell(q, (0, .295, .003), (.103, .095, .092)), .06); d = U(d, ell(q, (0, .155, .035), (.112, .120, .108)), .05); h = ell(q, (0, .415, .012), (.112, .098, .102)); h = U(h, sph(q, (.045, .392, .062), .050), .03); h = E.socket(h, q, .012); d = U(d, h, .035); r = (q - np.array([.148, .225, .0], f4)) @ rot(0, 0, .26).astype(f4); d = U(d, ell(r, (0, 0, 0), (.0165, .110, .043)), .020); d = U(d, cone(q, (0, .055, -.095), (0, .032, -.165), .035, .010), .02); return d.astype(f4)
    def m(V, N):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; belly = ((x / .098) ** 2 + ((y - .165) / .160) ** 2); w = np.where(z > -.01, sst(.88, 1.06, belly), 1.3); face = np.minimum(((x - .040) / .046) ** 2 + ((y - .418) / .056) ** 2, (x / .055) ** 2 + ((y - .375) / .045) ** 2); w = np.where((y > .315) & (z > .02), np.minimum(w, sst(.86, 1.06, face)), w); return np.where(x > .128, 1.3, w)
    def A(V, N): x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(hexc("#fdfaf3")[None], len(V), 0); C = mix(C, "#f8c33f", .95 * np.exp(-(((x - .066) / .026) ** 2 + ((y - .345) / .030) ** 2)) * (z > .01)); C = mix(C, "#fbe3a0", .7 * np.exp(-((x / .06) ** 2 + ((y - .305) / .035) ** 2)) * (z > .02)); return mix(C, "#f7a79a", .55 * np.exp(-(((x - .066) / .016) ** 2 + ((y - .398) / .012) ** 2)) * (z > .04))
    keep = lambda V: np.exp(-((np.linalg.norm(np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1] - E.c, axis=1) - .021) / .016) ** 2) + .25 * (np.abs(V[:, 0]) > .12) + .15
    B.skin(fn, (-.24, -.01, -.19), (.24, .53, .18), .0042, 3600, keep, A, "#2b3447", m, ao=(.010, .025, .06, .12)); B.blob((0, .404, .130), (.021, .0125, .034), "#f39a2c", "head", "gloss", M=rot(0, .08), n=(7, 12)); B.blob((0, .394, .122), (.016, .0075, .024), "#d97b1c", "head", "gloss", n=(6, 10))
    for S, s in (("L", 1), ("R", -1)):
        E.parts(B, S, s, lidc="#39435a")
        for k in (-1, 0, 1): B.blob(((.055 + .021 * k) * s, .012, .060 - .006 * abs(k)), (.0145, .011, .036), "#f39a2c", "foot" + S, "gloss", M=rot(.30 * k * s), n=(6, 8))
        B.blob((.055 * s, .018, .030), (.030, .016, .034), "#f39a2c", "foot" + S, "gloss", n=(6, 10))
    t = np.linspace(0, TAU, 25)[:-1]; P = np.stack([np.sin(t) * .108, .328 + .006 * np.sin(t * 2), .006 + np.cos(t) * .100], 1); P = np.concatenate([P, P[:1]]); s_ = B.tube(P, .0215, "#ffffff", "chest", "fur", 9); s_.tint = np.ones(len(s_.V)); e = B.tube([(.055, .322, .098), (.066, .275, .128), (.072, .215, .150), (.070, .165, .152)], [.021, .023, .025, .025], "#ffffff", "chest", "fur", 8, sq=.42, up=np.array([0, .2, 1.])); e.tint = np.ones(len(e.V)); B.shade(B.parts[1:], 10, .07); return B
@animal
def crab():
    B = Beast("crab"); B.bone("root", (0, .085, 0), None, ((0, .085, -.02), (0, .085, .02), .10)); CO, DK = "#f0603c", "#c8412a"
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0], .003); d = ell(q, (0, .088, 0), (.128, .058, .092)); d = U(d, ell(q, (0, .100, .025), (.100, .050, .075)), .03); return (d - .0035 * np.sin(q[..., 0] * 95) * np.sin(q[..., 2] * 90) * sst(.10, .13, q[..., 1])).astype(f4)
    def A(V, N): x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(hexc(CO)[None], len(V), 0); C = mix(C, "#ff8a5a", .8 * sst(.115, .145, y)); C = mix(C, "#ffb9a0", .7 * np.exp(-(((x - .068) / .020) ** 2 + ((y - .083) / .012) ** 2)) * (z > .04)); return C
    b = B.skin(fn, (-.15, .01, -.12), (.15, .17, .12), .0040, 1500, lambda V: .3 + 0 * V[:, 0], A, "#fbe0c0", lambda V, N: 1.2 * sst(.066, .054, V[:, 1]), ao=(.010, .025, .06, .12), kind="fur"); t = np.linspace(-1, 1, 9); P = np.stack([t * .030, .071 + .012 * t ** 2, 0 * t], 1); P = drop(fn, P[:, :2].astype(f4), z0=.12, z1=0.) + [0, 0, .001]; B.tube(P, .0024 * (1 - .6 * np.abs(t) ** 4), "#6b1f16", "root", "flat", 5)
    for S, s in (("L", 1), ("R", -1)):
        E = Eye((.050, .205, .078), .0310, 10, 0, 0, iris="#1c1210", lashes=0, lash=0, ri=.72); B.bone("eye" + S, (.040 * s, .125, .055), "root"); q0 = len(B.parts); keep_ = B.bones.append if 0 else None
        for w in ("head",): B.bones.append(w); B.par.append(0); B.J.append(np.array([0, .1, 0.])); B.segs[w] = ()
        E.parts(B, S, s, blink=False); B.bones.pop(); B.par.pop(); B.J.pop(); 
        for p in B.parts[q0:]: p.bone_ = "eye" + S
        B.tube([(.036 * s, .118, .050), (.044 * s, .150, .062), (.050 * s, .185, .074)], [.0150, .0125, .0150], CO, "eye" + S, "fur", 8); B.blob((.050 * s, .213, .066), (.033, .030, .028), CO, "eye" + S, "fur", n=(8, 12))
        B.bone("claw" + S, (.108 * s, .078, .055), "root"); B.bone("hand" + S, (.180 * s, .092, .108), "claw" + S); B.bone("pinch" + S, (.162 * s, .108, .185), "hand" + S); B.tube([(.095 * s, .080, .045), (.150 * s, .074, .070), (.186 * s, .092, .112)], [.020, .023, .020], CO, "claw" + S, "fur", 8); k = 1.18 if s > 0 else .95; B.blob((.170 * s, .108, .160), (.041 * k, .034 * k, .050 * k), "#f56a44", "hand" + S, "fur", n=(8, 12))
        for o, bn, tw in ((.024, "hand", -.30), (-.022, "pinch", .42)): P = np.array([(.168 + o * .9, .110, .190), (.170 + o * 1.45, .112, .228), (.166 + o * .75, .112, .262)]) * [s, 1, 1]; B.tube(P, [.0215 * k, .0160 * k, .0030], "#fff0d8" if 0 else "#f56a44", bn + S, "fur", 8, cols=np.array([hexc("#f56a44"), hexc("#f8875c"), hexc("#fff1da")]))
        for i, (z0, z1, ph) in enumerate(((.030, .055, 0), (-.015, -.020, 1), (-.055, -.090, 2))): n = f"leg{i}" + S; B.bone(n, (.100 * s, .075, z0), "root"); B.tube([(.095 * s, .078, z0), (.150 * s, .110, z0 + (z1 - z0) * .5), (.195 * s, .095, z1), (.232 * s, .004, z1 * 1.18)], [.0150, .0135, .0115, .0030], CO, n, "fur", 7, cols=np.array([hexc(CO), hexc(CO), hexc("#f8875c"), hexc("#7a2a1c")]))
    B.shade(B.parts[1:], 10, .05); return B
@animal
def bird():
    """seen from below most of the time: a long tailed parakeet, or white like an egret, by its colour"""
    B = Beast("bird"); B.bone("root", (0, 0, 0), None, ((0, 0, -.06), (0, 0, .06), .05)); B.bone("head", (0, .020, .085), "root", ((0, .036, .118), (0, .036, .125), .040)); B.bone("tailA", (0, .004, -.095), "root")
    def fn(p): q = p.copy(); q[..., 0] = sabs(q[..., 0], .002); d = ell(q, (0, 0, 0), (.046, .044, .112)); d = U(d, ell(q, (0, .034, .116), (.041, .038, .043)), .035); return U(d, cone(q, (0, .0, -.08), (0, .004, -.145), .030, .010), .03).astype(f4)
    def A(V, N): y = V[:, 1]; C = np.repeat(hexc("#ffffff")[None], len(V), 0); return mix(C, "#e9e6da", .6 * sst(.0, -.03, y))
    b = B.skin(fn, (-.07, -.06, -.17), (.07, .09, .18), .0040, 900, None, A, "#ffffff", ao=(.01, .02, .04, .08)); b.tint = np.ones(len(b.V)); B.tube([(0, .034, .150), (0, .032, .172), (0, .018, .184)], [.0150, .0115, .0015], "#e5533a", "head", "fur", 8)
    V, F = flat_wing(lambda u, v: ((v - .5) * (.034 + .030 * u * (1 - u) * 4 * .5 + .014 * u), .004 + .004 * math.sin(v * math.pi), -.090 - .235 * u * (1 - .55 * abs(v - .5) * 1.2)), 8, 6); q = Part(V, F, "#ffffff", "", "fur"); q.T = q.C.copy(); q.tint = np.ones(len(V)); q.C = mix(q.C, "#8fb4c8", .6 * np.repeat(np.linspace(0, 1, 9), 7)); B.add(q, "tailA")
    for S, s in (("L", 1), ("R", -1)):
        B.blob((.030 * s, .044, .130), .0095, "#120c0c", "head", "flat", n=(5, 8)); B.blob((.0335 * s, .0475, .1345), .0028, "#ffffff", "head", "glow", n=(4, 6)); B.bone("wingA" + S, (.030 * s, .018, .035), "root", ((.03 * s, .018, .02), (.16 * s, .018, .02), .05)); B.bone("wingB" + S, (.165 * s, .020, .045), "wingA" + S, ((.175 * s, .02, .01), (.36 * s, .02, -.02), .05))
        def w(u, v): x = .024 + .345 * u; lead = .058 + .040 * math.sin(math.pi * min(1, u * 1.35) * .8) - .100 * max(0, u - .42) ** 1.45 * 2.2; ch = .115 * (1 - .10 * u) * (1 if u < .55 else 1 - .62 * ((u - .55) / .45) ** 1.7); sc = .012 * abs(math.sin(u * 9.5 * math.pi)) * v ** 6 * (1 + 1.4 * u); return (x * 1. + .020 * u * v, .018 + .012 * math.sin(v * math.pi) * (1 - .5 * u) + .010 * u, lead - ch * v + sc)
        V, F = flat_wing(w, 22, 6); q = Part(V * [s, 1, 1], F, "#ffffff", "", "fur"); u, v = np.repeat(np.linspace(0, 1, 23), 7), np.tile(np.linspace(0, 1, 7), 23); q.C = mix(q.C, "#5e6a72", .85 * sst(.55, 1., v) * sst(.25, .9, u) + .35 * sst(.75, 1., u)); q.T = q.C.copy(); q.tint = np.ones(len(V)); q.AO = np.interp(v, [0, 1], [1, .9]); B.add(q, None, B.w(q.V, ("wingA" + S, "wingB" + S), 8))
    return B
def koi_(name, a, b, seed, dens):
    B = Beast(name); Z = [.075, -.005, -.075, -.135]; B.bone("root", (0, 0, .03), None, ((0, 0, .05), (0, 0, .02), .05)); B.bone("head", (0, 0, .075), "root", ((0, 0, .11), (0, 0, .15), .045)); B.bone("s1", (0, 0, -.015), "root", ((0, 0, -.02), (0, 0, -.06), .05)); B.bone("s2", (0, 0, -.085), "s1", ((0, 0, -.09), (0, 0, -.13), .045)); B.bone("s3", (0, 0, -.150), "s2", ((0, 0, -.16), (0, 0, -.30), .06))
    def fn(p): q = p.copy(); q[..., 0] = sabs(q[..., 0], .002); d = ell(q, (0, 0, .025), (.047, .056, .150)); d = U(d, cone(q, (0, 0, -.07), (0, .002, -.185), .036, .013), .04); return U(d, ell(q, (0, -.004, .125), (.040, .040, .056)), .03).astype(f4)
    m = lambda V, N: np.clip((noise3(V * [1, .6, 1], 14., seed) - .5) * 3.2 + dens, 0, 1.6) * sst(-.030, -.004, V[:, 1]); A = lambda V, N: mix(np.repeat(hexc(a)[None], len(V), 0), "#ffffff", .5 * sst(0, -.04, V[:, 1])); uv = lambda V, N: np.stack([np.arctan2(V[:, 0], V[:, 1]) * .05 / .0125, V[:, 2] / .0115], 1) / 3 * [1, .5]
    B.skin(fn, (-.07, -.08, -.21), (.07, .08, .20), .0040, 1100, lambda V: .3 * (V[:, 2] > .08), A, b, m, lambda V, N: np.where((V[:, 2] < .085)[:, None], uv(V, N), [[0., .1 / 3]]), kind="scale", ao=(.01, .02, .04, .08)); fin = np.clip(hexc(a) * .9 + .1, 0, 1)
    def add(f, n, m_, bone, W=None): V, F = flat_wing(f, n, m_); q = Part(V, F, fin, "", "scale"); u = np.repeat(np.linspace(0, 1, n + 1), m_ + 1); q.C = mix(q.C, "#ffffff", .5 * u); q.T = q.C.copy(); q.uv = np.zeros((len(V), 2)) + [0., .1 / 3]; B.add(q, bone, None if W is None else W(V)); return q
    add(lambda u, v: (.004 * math.sin(v * 9 + u * 3) * u, (v - .5) * 2 * (.012 + .080 * u ** .8) * (1 - .10 * abs(math.sin(v * 5 * math.pi)) * u), -.170 - .150 * u * (.55 + .9 * abs(v - .5))), 7, 8, None, lambda V: B.w(V, ("s2", "s3"), 6)); add(lambda u, v: (.0, .050 - .004 * v * 2 + .040 * u * math.sin(math.pi * (.15 + .75 * (1 - v))) - .020 * v ** 2, .060 - .125 * v - .030 * u), 4, 8, None, lambda V: B.w(V, ("root", "s1", "s2"), 5))
    for S, s in (("L", 1), ("R", -1)):
        B.blob((.0330 * s, .012, .145), .0080, "#f4ead8", "head", "gloss", n=(5, 8)); B.blob((.0365 * s, .0135, .1470), .0058, "#0f0a0a", "head", "gloss", n=(5, 8)); B.bone("fin" + S, (.036 * s, -.020, .085), "root"); add(lambda u, v: (s * (.034 + .078 * u * math.sin(math.pi * (.22 + .60 * v))), -.022 - .018 * u, .092 - .050 * v - .055 * u), 5, 5, "fin" + S); B.tube([(.012 * s, -.018, .176), (.022 * s, -.028, .186), (.030 * s, -.036, .182)], [.0024, .0018, .0004], a, "head", "scale", 4)
    return B
@animal
def koi1(): return koi_("koi1", "#fdf6ee", "#f0521f", 4, .55)
@animal
def koi2(): return koi_("koi2", "#f9a52a", "#2a2026", 9, .28)
def butter_(name, a, b, eyes, k):
    B = Beast(name); B.bone("root", (0, 0, 0)); B.tube([(0, 0, .036), (0, .001, .016), (0, 0, -.006), (0, -.002, -.050)], [.0035, .0068, .0052, .0014], "#2b2230", "root", "fur", 7); B.blob((0, .002, .040), .0062, "#2b2230", "root", "fur", n=(6, 8))
    for S, s in (("L", 1), ("R", -1)):
        B.bone("wing" + S, (.003 * s, .002, .006), "root"); B.tube([(.003 * s, .005, .043), (.012 * s, .014, .062), (.022 * s, .020, .078)], [.0009, .0007, .0007], "#2b2230", "root", "flat", 4); B.blob((.0225 * s, .0205, .079), .0019, "#2b2230", "root", "flat", n=(4, 5))
        for lo, hi, R, sc, z0, e in ((.12, 1.46, .112, k[0], .012, 0), (-1.42, .10, .084, k[1], .000, 1)):      # fore wing, hind wing
            def w(u, v): t = hi + (lo - hi) * u; bul = 1 + .10 * math.sin(math.pi * u) - sc * abs(math.sin(u * 5.5 * math.pi)) * v ** 4; r = R * v * bul * ((.72 + .28 * math.sin(math.pi * min(1, .18 + .80 * u))) if not e else (.80 + .20 * math.sin(math.pi * u))); return (.003 + r * math.cos(t), .003 + .010 * v * v + (.0015 if not e else 0), z0 + r * math.sin(t))
            V, F = flat_wing(w, 16, 6); q = Part(V * [s, 1, 1], F, a, "", "wing"); q.T = np.repeat(hexc(b)[None], len(V), 0); q.uv = np.stack([np.repeat(np.linspace(0, 1, 17), 7), np.tile(np.linspace(0, 1, 7), 17)], 1); q.along = np.full(len(V), eyes * (1. if e or eyes > 1 else 0.)); q.N = np.repeat([[0, 1., 0]], len(V), 0); B.add(q, "wing" + S)
    return B
@animal
def butter1(): return butter_("butter1", "#ef7a1c", "#fbbf3c", 0, (.05, .07))
@animal
def butter2(): return butter_("butter2", "#2b86e0", "#86dcff", 0, (.03, .10))
@animal
def butter3(): return butter_("butter3", "#e86aa8", "#ffe08a", 1, (.06, .05))
@animal
def whale():
    """the sky whale: a gentle giant with stars on its back"""
    B = Beast("whale"); E = Eye((.108, -.004, .330), .0285, 76, 4, 0, iris="#2f5688", lashes=0, lash=.0022, a=.95, t=.80, b=.66, ri=.80); B.bone("root", (0, 0, .10), None, ((0, 0, .16), (0, 0, .06), .12)); B.bone("head", (0, 0, .20), "root", ((0, 0, .26), (0, 0, .40), .12)); B.bone("jaw", (0, -.03, .26), "head"); B.bone("s1", (0, 0, -.03), "root", ((0, 0, -.05), (0, 0, -.12), .11)); B.bone("s2", (0, .004, -.17), "s1", ((0, .005, -.19), (0, .01, -.26), .07)); B.bone("s3", (0, .010, -.31), "s2", ((0, .01, -.33), (0, .015, -.39), .05)); B.bone("s4", (0, .015, -.43), "s3", ((0, .015, -.44), (0, .015, -.55), .07))
    for S, s in (("L", 1), ("R", -1)): B.bone("fin" + S, (.105 * s, -.055, .150), "root", ((.14 * s, -.07, .13), (.32 * s, -.12, .02), .05))
    def fn(p):
        q = p.copy(); q[..., 0] = sabs(q[..., 0], .004); x, y, z = q[..., 0], q[..., 1], q[..., 2]; d = ell(q, (0, 0, .175), (.135, .118, .245)); d = U(d, ell(q, (0, .006, .310), (.118, .092, .125)), .06); d = U(d, ell(q, (0, -.030, .270), (.122, .092, .175)), .05); d = U(d, cone(q, (0, .0, .02), (0, .012, -.42), .112, .022), .10)
        g = np.sin(np.arctan2(x, -(y - .02)) * 17) * sst(-.018, -.050, y) * sst(-.06, .05, z) * sst(.455, .40, z); d = d + (.0030 * g).astype(f4); mo = -.022 + .050 * np.clip((.40 - z) / .22, 0, 1) ** 2 * np.clip(1.4 - (.40 - z) / .22, 0, 1) - .010; d = d + (.0050 * np.exp(-((y - mo) / .0050) ** 2) * sst(.225, .27, z)).astype(f4); d = E.socket(d, q, .016)
        r = (q - np.array([.215, -.095, .080], f4)) @ rot(-.62, 0, -.30).astype(f4); d = U(d, ell(r, (0, 0, 0), (.135, .0125, .050)), .030); r2 = (q - np.array([.072, .018, -.485], f4)) @ rot(-.46, 0, .12).astype(f4); d = U(d, ell(r2, (.015, 0, 0), (.118, .0100, .046)), .028); d = U(d, ell(q, (0, .078, -.215), (.010, .034, .038)), .03); bp = np.sin(x * 160 + 1.) * np.sin(z * 150) * np.exp(-((z - .40) / .05) ** 2) * sst(.02, .06, y); return (d - .0030 * np.maximum(bp, 0)).astype(f4)
    m = lambda V, N: np.clip(.5 + (V[:, 1] + .020 + .030 * np.sin(V[:, 2] * 14)) * 14, 0, 1.4)
    def A(V, N): x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; C = np.repeat(hexc("#e6f1fb")[None], len(V), 0); C = mix(C, "#a9c6e4", .8 * (.5 + .5 * np.sin(np.arctan2(x, -(y - .02)) * 17)) * sst(-.02, -.05, y) * sst(-.06, .05, z) * (x < .15)); C = mix(C, "#ffc2c8", .8 * np.exp(-(((x - .112) / .022) ** 2 + ((y + .030) / .016) ** 2 + ((z - .345) / .026) ** 2))); return C
    def Bc(V, N): y, z = V[:, 1], V[:, 2]; C = np.repeat(hexc("#3d6cb4")[None], len(V), 0); C = mix(C, "#27478a", .8 * sst(.04, .11, y)); C = mix(C, "#6fa6e0", .5 * sst(.02, -.03, y)); return mix(C, "#7a6cc8", .45 * sst(-.15, -.5, z))
    keep = lambda V: np.exp(-((np.linalg.norm(np.abs(V[:, :1]) * [1, 0, 0] + V * [0, 1, 1] - E.c, axis=1) - .015) / .014) ** 2) + .35 * (np.abs(V[:, 0]) > .15) + .25 * (V[:, 2] > .15) + .15
    B.skin(fn, (-.40, -.21, -.64), (.40, .16, .50), .0055, 7000, keep, A, Bc, m, kind="sky", ao=(.02, .05, .10, .2))
    for S, s in (("L", 1), ("R", -1)): E.parts(B, S, s, lidc="#335fa6", lashc="#14233f")
    # a little garden rides on its back
    R = random.Random(5); G = B.fn
    for i in range(46):
        x, z = max(-.066, min(.066, R.gauss(0, .036))), max(-.02, min(.27, R.gauss(.12, .070))); P = np.array([[x, .3, z]], f4)
        for _ in range(40): P[:, 1] -= np.maximum(G(P), 0) * .9
        p = P[0] + [0, -.002, 0]; k = R.random()
        if i < 26: B.blob(p, (.016 + .010 * k, .007 + .005 * k, .016 + .010 * k), ("#5fae4e", "#7cc455", "#4a9650")[i % 3], "root" if z > -.0 else "s1", "fur", n=(6, 9))
        elif i < 42: c = ("#ff8fb4", "#ffd34d", "#ffffff", "#b58bff")[i % 4]; B.blob(p + [0, .014, 0], (.0062, .0045, .0062), c, "root" if z > 0 else "s1", "fur", n=(5, 7))
        else: h = .038 + .02 * k; B.tube([p, p + [0, h * .6, 0]], [.0042, .0030], "#8a5a3a", "root", "fur", 5); B.blob(p + [0, h, 0], (.021, .019, .021), "#ff9cc0" if i % 2 else "#57a84c", "root", "fur", n=(7, 9)); B.blob(p + [.012, h * .82, .006], (.013, .011, .013), "#ffb6d0" if i % 2 else "#6cc05a", "root", "fur", n=(6, 8))
    B.shade(B.parts[1:], 10, .05); return B
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); names = sys.argv[1:] or list(ALL); items, heads_ = [], {}; cache = "animals_items.pkl"
    if sys.argv[1:] and os.path.exists(cache): items, heads_ = pickle.load(open(cache, "rb"))
    for n in names:
        B = ALL[n](); A, F = B.merged(); items = [i for i in items if i[0].split("~")[0] != n]; a1, f1 = reduce_(A, F, max(700, int(len(F) * .28))); items += [(n, A, F), (n + "~1", a1, f1)]; heads_[n] = B.head(); print(n, len(F), len(f1), "bones", len(B.bones), "x", A[:, :3].min(0).round(2), A[:, :3].max(0).round(2), flush=True)
    pickle.dump((items, heads_), open(cache, "wb")); write_pack(os.path.dirname(os.path.abspath(__file__)) + "/../../assets/people/animals.pack", dict(animals=heads_, slots=[""]), items)
