"""Jagadeesan as a toon young man: longer face, almond eyes, wide nose, full lips, short beard, faded sides, curls on top"""
from chibi import *
from body import borders, tris, vn, sub_faces
HAIR, HIGH, DEEP, FADE = "#2c2220", "#6f5a52", "#171010", "#3a2b26"
SK = "#985f3d"
def skull3(P={}):
    P = {**dict(w=.1085, fw=.0855, jaw=.0605, jawy=-.086, jawr=.026, chin=.031, chiny=-.1265, cheek=.035, nose=1.0, nosew=1.0, neck=.047), **P}
    def fn(p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); d = ell(q, (0, .036, -.012), (P["w"], .116, .120)); d = U(d, ell(q, (0, .034, .034), (.084, .066, .076)), .045); d = U(d, ell(q, (0, -.045, .014), (P["fw"], .092, .087)), .045); d = U(d, sph(q, (.046, -.046, .050), P["cheek"]), .040); d = U(d, ell(q, (P["jaw"], P["jawy"], .008), (.024, P["jawr"], .034)), .040); d = U(d, ell(q, (0, P["chiny"], .060), (P["chin"], .0185, .0205)), .035)
        n, w = P["nose"], P["nosew"]; d = U(d, cone(q, (0, .002, .0985), (0, -.040, .1125), .0062, .0100 * n), .020); d = U(d, ell(q, (0, -.0490, .1165), (.0150 * n * w, .0112 * n, .0120 * n)), .011); d = U(d, ell(q, (.0138 * n * w, -.0520, .1095), (.0086 * n, .0080 * n, .0095 * n)), .007)
        d = U(d, ell(q, (0, -.084, .088), (.031, .020, .014)), .024)
        r = (q - np.array([.1065, -.014, -.010], f4)) @ rotm(0, -.34, 0).astype(f4) @ rotm(-.12, 0, 0).astype(f4); b = ell(r, (.004, 0, 0), (.0115, .0300, .0195)); b = sub(b, ell(r, (.0155, .003, .003), (.0100, .0185, .0115)), .005); d = U(d, b, .008)
        d = U(d, cone(q, (0, -.080, -.020), (0, -.235, -.028), P["neck"], P["neck"] * 1.03), .030); return U(d, cone(q, (.020, -.205, -.034), (.110, -.250, -.034), .034, .040), .030)
    return fn
def patch(V, F, D, n, lift):
    """cut a clean-edged shape out of the face mesh (D < 0 stays) and lift it a little"""
    from body import Cloth
    c = Cloth.__new__(Cloth); c.V, c.F, c.K = V.copy(), np.asarray(F), n.copy(); c.cut(D); c.V = c.V + nrm(c.K) * lift; return c.V, c.F, nrm(c.K)
def beard_line(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; line = np.interp(x, [0, .026, .038, .048, .060, .076, .088, .098, .12], [-.1065, -.1050, -.0940, -.0900, -.0860, -.0680, -.0380, -.0040, .0]); a = y - line; back = np.interp(y, [-.15, -.10, -.05, .0], [.012, .004, .004, .012]) - z; low = (np.interp(z, [-.02, .02, .06, .1], [-.105, -.128, -.150, -.160]) - y); return np.maximum(np.maximum(a, back), low)
def fade_line(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; low = np.where(z > .040, .070 - .9 * x * x, 0); low = np.interp(z, [-.13, -.08, -.045, -.026, -.020, .004, .012, .034, .050, .066], [-.066, -.060, -.046, -.020, .020, .022, -.010, -.008, .040, .062]); return low - y
def eye3(fn, s, E):
    cx, cy, a, b = E["x"] * s, E["y"], E["a"], E["b"]; I_ = hexc(E["iris"]); L = "L" if s > 0 else "R"; ln = hexc("#1d110e"); out = []; tl = E.get("tilt", .10)
    # almond: upper and lower curve in units of a (sideways, outwards) and b
    up = lambda u: (1 - np.abs(u) ** 2.3) ** .70; lo = lambda u: -(1 - np.abs(u) ** 2.1) ** .80 * E.get("lo", .82); n = 23; u = np.linspace(-1, 1, n); X = lambda U_, W_: (cx + s * U_ * a, cy + W_ * b + tl * U_ * a)
    rows = np.linspace(0, 1, 6); P = [lay(fn, *X(u, lo(u) + (up(u) - lo(u)) * r), .0007) for r in rows]; C = np.concatenate([np.repeat((np.array([1., .985, .965]) * (1 - .24 * sst(.62, 1., r)))[None], n, 0) for r in rows]); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(5) for i in range(n - 1)]; out.append(drawn(fn, np.concatenate([p[0] for p in P]), F, np.concatenate([p[1] for p in P]), C, "eye" + L))
    # iris clipped by the lids
    ir = E["ir"]; ix, iy = .02, .02; m = 26
    def ring(r, k, lift, col, dx=0., dy=0., asp=1.):
        t = np.arange(k) / k * TAU; Q = [(0, 0)] + [(math.cos(q) * r * f, math.sin(q) * r * f) for f in np.linspace(0, 1, 6)[1:] for q in t]; Q = np.array(Q) * [1, asp]; U_ = ix + dx + Q[:, 0] * b / a * 1.; W_ = iy + dy + Q[:, 1]; top, bot = up(np.clip(U_, -1, 1)), lo(np.clip(U_, -1, 1)); W2 = np.clip(W_, bot, top); v, nn = lay(fn, *X(U_, W2), lift); F = [(0, i + 1, (i + 1) % k + 1) for i in range(k)] + [(1 + j * k + i, 1 + (j + 1) * k + i, 1 + (j + 1) * k + (i + 1) % k, 1 + j * k + (i + 1) % k) for j in range(4) for i in range(k)]; rr = np.hypot(Q[:, 0], Q[:, 1] / asp) / r; C = np.array([hexc(col)] * len(Q)) if isinstance(col, str) else np.clip(np.stack([col(q[1] / r, e) for q, e in zip(Q, rr)]), 0, 1); return drawn(fn, v, F, nn, C, "eye" + L, "glow" if col == "#ffffff" else "eye")
    ic = lambda y, r: (I_ * (.46 + 1.0 * (.5 - .5 * y) ** 1.1) + np.array([.15, .09, .03]) * max(0, -y) * .9) * (.42 if r > .88 else 1.); out += [ring(ir, m, .0013, ic), ring(ir * .50, 18, .0018, "#0e0807"), ring(ir * .27, 14, .0024, "#ffffff", ir * .30 * b / a, ir * .36), ring(ir * .12, 10, .0024, "#ffffff", -ir * .34 * b / a, -ir * .36)]
    U_ = np.array([-1.02, -.75, -.30, .25, .72, 1.04]); th = E.get("lash", .0058); W_ = up(np.clip(U_, -1, 1)) + .04; out.append(stroke(fn, np.stack(X(U_, W_), 1), [th * .30, th * .70, th * .95, th * 1.05, th * 1.10, th * .45], ln, .0030, "lid" + L)); U_ = np.array([-.55, .1, .80]); out.append(stroke(fn, np.stack(X(U_, lo(U_) - .05), 1), [.0005, .0015, .0007], hexc(E.get("skin", SK)) * .42, .0012, "head", 14)); U_ = np.array([-.80, -.1, .95]); out.append(stroke(fn, np.stack(X(U_, up(np.clip(U_ * .8, -1, 1)) + .42), 1), [.0004, .0016, .0005], hexc(E.get("skin", SK)) * .52, .0010, "head", 16)); return out
def lips3(fn, M):
    """closed smile: a line, a darker upper lip with a bow, a fuller lower lip with a soft light"""
    w, y0, up = M["w"], M["y"], M["up"]; n = 25; u = np.linspace(-1, 1, n); X = u * w; line = y0 + up * np.abs(u) ** 1.9 - .0010 * np.cos(u * 3.4); ar = np.clip(1 - np.abs(u) ** 2.2, 0, None) ** .75; top = line + M["hu"] * ar + .0016 * (np.exp(-((np.abs(u) - .26) / .16) ** 2) - np.exp(-(u / .12) ** 2)) * ar; bot = line - M["hl"] * np.clip(1 - np.abs(u * 1.05) ** 2.3, 0, None) ** .8; out = []
    for a, b, c, j in ((line, top, M["cu"], 0.), (bot, line, M["cl"], 1.)):
        P = [lay(fn, X, a + (b - a) * r, .0010 + .0022 * math.sin(math.pi * r)) for r in (0, .3, .6, 1.)]; F = [(q * n + i, q * n + i + 1, (q + 1) * n + i + 1, (q + 1) * n + i) for q in range(3) for i in range(n - 1)]; C = np.concatenate([np.repeat((hexc(c) * (1 + (.16 if j else .0) * math.sin(math.pi * r)))[None], n, 0) for r in (0, .3, .6, 1.)]); p = drawn(fn, np.concatenate([q[0] for q in P]), F, np.concatenate([q[1] for q in P]), C, "head", "skin"); p.jaw = np.full(len(p.V), j); out.append(p)
    e = 1.12; U2 = np.linspace(-e, e, 9); out.append(stroke(fn, np.stack([U2 * w, y0 + up * np.abs(U2) ** 1.9 - .0010 * np.cos(U2 * 3.4)], 1), [.0006, .0020, .0022, .0020, .0018, .0020, .0022, .0020, .0006], "#3a1614", .0030, "head", 26)); return out
def curls3(fn, seed=6, n=62):
    r = random.Random(seed); up = nrm([0, 1, .12]); fw = nrm(np.cross([1, 0, 0], up)); c0 = np.array([0, .034, -.006]); L, C = [], []; hi, lo = hexc(HIGH), hexc(HAIR)
    def surf(d):
        t = .24; d = np.asarray(d); p = c0 + d * t
        for _ in range(40): t -= float(fn(np.array([p], f4))[0]) * .9; p = c0 + d * t
        return p
    ln = lambda x, z: np.where(z > .050, .078 - .8 * x * x, np.where(z > .0, .050, .044 + np.clip(-z, 0, .08) * -.10))
    def cap(p): x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; e = np.clip((y - ln(x, z)) / .055, 0, 1); th = .008 + .026 * e * e * (3 - 2 * e); return I(fn(p) - th.astype(f4), ((ln(x, z) - y) * .8).astype(f4), .010)
    V, F, N = polygonise(cap, (-.17, .0, -.17), (.17, .22, .17), .0045); V, F, _ = decimate(V, F, np.zeros((len(V), 3)), 800); n2, _ = grad(cap, V, 2e-3); parts = [Part(V, F, DEEP, "hair", "hair", n2, "head", .8)]
    def add(g, k=1.): L.append(g); C.append(lo + (hi - lo) * (coil.shade ** 2. * k)[:, None])
    for i in range(n):
        a = math.acos(1 - (1 - math.cos(1.50)) * (i + .5) / n); b = i * 2.39996 + r.uniform(-.14, .14); d = up * math.cos(a) + (np.array([1., 0, 0]) * math.sin(b) + fw * math.cos(b)) * math.sin(a); p = surf(d); e = p[1] - float(ln(abs(p[0]), p[2]))
        if e < .002: continue
        k = sst(.0, .05, e); R = (.0165 + .0095 * k) * r.uniform(.82, 1.18); t = nrm(np.cross(d, [r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)])); al = r.uniform(.0, .65); ax = d * math.cos(al) + t * math.sin(al); add(coil(p + d * (.010 + .024 * k), ax, R, r.uniform(1.45, 1.85), R * r.uniform(.5, .85), .0082 + .0030 * k, r.uniform(0, TAU), 21, 6, r.uniform(.62, .74), r.choice((1, -1)), .5, p + d * .004))
    for x, y0, R, tr, hd in ((-.074, .062, .0160, 1.6, 1), (-.050, .064, .0195, 1.7, -1), (-.021, .060, .0185, 1.65, 1), (.006, .067, .0200, 1.75, -1), (.033, .061, .0190, 1.7, 1), (.060, .064, .0180, 1.6, -1), (.080, .058, .0150, 1.5, 1), (-.036, .050, .0135, 1.5, 1), (.019, .049, .0125, 1.5, -1)):
        f = drop(fn, [[x, y0]])[0]; g, _ = grad(fn, f[None], 2e-3); ax = nrm(g[0] + [r.uniform(-.25, .25), .12, 0]); add(coil(f + ax * .011, ax, R, tr, .011, .0088, r.uniform(0, TAU), 21, 6, .68, hd, .45, f + [0, .02, .006]))
    v, f = merge(L); parts.append(Part(v, f, np.concatenate(C), "hair", "hair", None, "head", 1.)); return parts
def hat_curls(seed=8):
    """the curls that still show under a hat: a fringe, the temples and the back"""
    fn = skull3(); r = random.Random(seed); L, C = [], []; hi, lo = hexc(HIGH), hexc(HAIR); pts = [(-.076, .040, .0150), (-.053, .050, .0165), (-.030, .046, .0150), (-.007, .052, .0170), (.017, .047, .0155), (.040, .051, .0160), (.063, .044, .0150), (-.040, .036, .0110), (.028, .036, .0105)]
    def add(p, ax, R, tr, hd): g = coil(p + ax * .008, ax, R, tr, .010, .0080, r.uniform(0, TAU), 19, 6, .68, hd, .45, p + np.array([0, .018, .002])); L.append(g); C.append(lo + (hi - lo) * (coil.shade ** 2.)[:, None])
    for i, (x, y, R) in enumerate(pts): f = drop(fn, [[x, y]])[0]; g, _ = grad(fn, f[None], 2e-3); add(f, nrm(g[0] + [0, .1, 0]), R, r.uniform(1.5, 1.75), (1, -1)[i % 2])
    for i in range(13):
        a = math.pi * (.50 + i / 12.) ; d = np.array([math.sin(a), 0, math.cos(a)]); o = np.array([0, .040, -.012]); t = .2
        for _ in range(40): t -= float(fn(np.array([o + d * t], f4))[0]) * .9
        add(o + d * t, nrm(d + [0, .05, 0]), .0150 * r.uniform(.9, 1.1), 1.6, (1, -1)[i % 2])
    v, f = merge(L); return Part(v, f, np.concatenate(C), "hair", "hair", None, "head", 1.)
def painted(fn, S, V, F, N):
    S_ = hexc(S["skin"]); C = np.repeat(S_[None], len(V), 0); x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; warm = np.clip(S_ * np.array(S.get("warm", (1.14, .82, .76))) + [.05, 0, 0], 0, 1); bl = S.get("blush", 1.)
    C = mixc(C, warm, .55 * bl * np.exp(-((x - .058) / .018) ** 2 - ((y + .040) / .012) ** 2) * (z > 0)); C = mixc(C, warm, .45 * bl * np.exp(-(V[:, 0] / .020) ** 2 - ((y + .049) / .010) ** 2) * (z > .10)); return mixc(C, warm * .9, .5 * sst(.110, .118, x) * (z > -.03) * (y > -.05))
def toon_head(S, hair=True):
    """any toon face: S = shape, skin, eyes, brows, lips, beard, hair"""
    fn = skull3(S.get("shape", {})); S_ = hexc(S["skin"]); V, F, N = polygonise(fn, (-.155, -.275, -.145), (.155, .165, .15), .0028); C = painted(fn, S, V, F, N); x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    keep = np.clip(1. * np.exp(-((x / .026) ** 2 + ((y + .046) / .024) ** 2)) * (z > .08) + .8 * (x > .100) * (np.abs(y + .014) < .036) + .3 * (z > .03) * (y > -.15), 0, 1); V2, F2, C2 = decimate(V, F, C, S.get("tris", 3600), keep); n, _ = grad(fn, V2, 1.2e-3); out = [Part(V2, F2, C2, "", "skin", n, "head")]
    Vm, Fm, _ = decimate(V, F, C, 9000, None) if (S.get("beard") or S.get("fade")) else (V2, F2, None); nm, _ = grad(fn, Vm, 1.2e-3)
    E = {**dict(x=.0425, y=-.003, a=.0230, b=.0165, ir=1.02, iris="#5a331b", lo=.80, tilt=.07, skin=S["skin"]), **S.get("eye", {})}; [out.extend(eye3(fn, s, E)) for s in (1, -1)]
    B = {**dict(x=(.0165, .031, .052, .0770), y=(.0275, .0322, .0342, .0245), th=(.0070, .0098, .0090, .0022), col="#1a110f"), **S.get("brow", {})}
    for s in (1, -1): out.append(stroke(fn, [(s * a_, b_) for a_, b_ in zip(B["x"], B["y"])], B["th"], B["col"], .0030, "brow" + ("L" if s > 0 else "R"), 20))
    out += lips3(fn, {**dict(w=.0300, y=-.0878, up=.0112, hu=.0046, hl=.0080, cu="#6b362d", cl="#98544a"), **S.get("lips", {})}); w = S.get("shape", {}).get("nosew", 1.); out.append(stroke(fn, [(-.0175 * w, -.0560), (-.008, -.0590), (0, -.0600), (.008, -.0590), (.0175 * w, -.0560)], [.0008, .0022, .0014, .0022, .0008], S_ * .42, .0010, "head", 18))
    bd, bc = S.get("beard"), S.get("beardc", FADE)
    if bd in ("full", "boxed"): vb, fb, nb_ = patch(Vm, Fm, beard_line, nm, .0020); out.append(Part(vb, fb, bc, "", "flat", nb_, "head", .8)); out.append(stroke(fn, [(0, -.0990), (0, -.1080)], [.0110, .0150], bc, .0024, "head", 8))
    if bd == "goatee": g = lambda p: np.sqrt((p[:, 0] / .030) ** 2 + ((p[:, 1] + .122) / .021) ** 2) * .02 - .02 + 9 * (p[:, 2] < .03); vb, fb, nb_ = patch(Vm, Fm, g, nm, .0020); out.append(Part(vb, fb, bc, "", "flat", nb_, "head", .8))
    if bd: th = dict(full=[.0060, .0088, .0078, .0060, .0050], boxed=[.0060, .0088, .0078, .0060, .0050], goatee=[.0060, .0085, .0075, .0060, .0050], tash=[.0075, .0120, .0105, .0060, .0006], thin=[.0040, .0058, .0050, .0028, .0006])[bd]; [out.append(stroke(fn, [(s * .0010, -.0685), (s * .012, -.0690), (s * .024, -.0745), (s * .0335, -.0835), (s * .0355, -.0960 if bd not in ("tash", "thin") else -.0890)], th, bc, .0028, "head", 20)) for s in (1, -1)]
    if S.get("fade"): vf, ff, nf = patch(Vm, Fm, fade_line, nm, .0022); out.append(Part(vf, ff, S.get("fadec", FADE), "", "flat", nf, "head", .7))
    for f in S.get("more", []): out += f(fn, S)
    if hair and S.get("hair"): out += S["hair"](fn, S)
    return fn, out
JAG = dict(skin=SK, beard="full", fade=True, hair=lambda fn, S: curls3(fn))
def head(beard=1, tri=4200): return toon_head(JAG)
if __name__ == "__main__":
    import bpy, labout, time, copy; bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); fn, A = head(); print(round(time.time() - t, 1), "s", sum(len(p.F) for p in A)); labout.write(A, floor=-.3)
