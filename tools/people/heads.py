"""the faces of the villagers (all invented)"""
from hairs import *
def mix_(a, b):
    d = {k: (dict(v) if isinstance(v, dict) else v) for k, v in a.items()}
    for k, v in b.items(): d[k] = {**d[k], **v} if isinstance(v, dict) and isinstance(d.get(k), dict) else v
    return d
def wrinkles(col, C, P, th):
    K = C.P; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; fr = sst(.02, .05, z); w = 0
    for y0, a in ((.066, .35), (.076, .42), (.086, .30)): w = w + a * np.exp(-((y - y0 - .006 * np.cos(x * 42)) / .0012) ** 2) * sst(.056, .040, x)
    s = np.interp(y, [-.085, -.060, -.040, -.028], [.050, .0545, .040, .026]); w = w + .55 * np.exp(-((x - s) / .0016) ** 2) * sst(-.088, -.070, y) * sst(-.026, -.036, y)
    for a0 in (.35, .0, -.35): u, v = x - (K["ex"] + K["ea"] + .004), y - .002; c, q = math.cos(a0), math.sin(a0); w = w + .45 * np.exp(-((v * c - u * q) / .0011) ** 2) * sst(-.001, .003, u * c + v * q) * sst(.018, .010, u * c + v * q)
    return mixc(col, col * [.70, .58, .54], np.clip(w * fr, 0, .6))
def bindi(col, C, P, th): d = np.sqrt(P[:, 0] ** 2 + ((P[:, 1] - .036) * .9) ** 2); return mixc(col, hexc("#b3142c"), sst(.0046, .0036, d) * (P[:, 2] > .05))
def freckles(col, C, P, th): x, y = P[:, 0], P[:, 1]; n = noise2(x * 330, y * 330, 5); m = np.exp(-((np.abs(x) - .036) / .030) ** 2 - ((y + .030) / .012) ** 2) * (P[:, 2] > .05); return mixc(col, col * [.74, .58, .48], np.clip((n - .74) * 6, 0, 1) * m * .8)
M = dict(beardc="#2b1c16", hairc="#2a201c", browc="#241813", iris="#6a3513", lip="#b06a5a", lipu="#8f4c40", blush=.62, shape=dict(fw=.0940, cheek=.0400, cx=.0485, jw=.0395, jy=-.0690, jr=.0345, chw=.0265, chy=-.1020, chz=.062, nose=.95, nosew=1.0, wing=1.08, ny=-.0275, ex=.0503, ea=.0290, et=.0196, eb=.0155, mw=.0400, my=-.0620, mc=-.0520, neck=.039, jowl=.6), brow=dict(x=(.0150, .031, .0565, .0845), y=(.0445, .0500, .0500, .0300), h=(.0056, .0070, .0060, .0007)))
F_ = dict(hairc="#241a17", browc="#2a1b16", iris="#6a3513", lip="#c8606a", lipu="#a8434f", blush=.95, lash=1.25, wing=.42, lashes=[(.95, .34, .0074, .0050, .0012), (.86, .58, .0062, .0062, .0011), (.72, .78, .0046, .0066, .0009)], shape=dict(fw=.0915, cheek=.0390, cx=.0480, jw=.0325, jy=-.0640, jr=.0310, chw=.0220, chy=-.0970, chz=.0615, chr=.0190, nose=.80, nosew=.86, ny=-.0245, nz=.1080, ex=.0500, ea=.0292, et=.0224, eb=.0172, eR=.0338, ep=2.30, tilt=.09, mw=.0345, my=-.0585, mc=-.0500, ll=1.12, lu=1.12, neck=.0325, ear=.90, fw_=0), brow=dict(x=(.0170, .031, .0545, .0800), y=(.0475, .0545, .0550, .0410), h=(.0032, .0046, .0038, .0005), n=46))
F_["shape"].pop("fw_")
m = lambda **k: mix_(M, k); f = lambda **k: mix_(F_, k)
KID = dict(fw=.0960, cheek=.0430, cx=.0500, jw=.0310, jy=-.0590, jr=.0300, chw=.0200, chy=-.0860, chr=.0180, nose=.74, nosew=.86, ny=-.0235, nz=.1060, ex=.0508, ea=.0304, et=.0246, eb=.0186, eR=.0350, ep=2.35, mw=.0330, my=-.0550, mc=-.0465, neck=.029, ear=.95)
FACES = dict(
  arjun=m(skin="#bd8258", hair="quiff", beard="stubble", hairt="#4a382f"), kabir=m(skin="#d9a578", hair="crop", hairc="#4a2f1f", hairt="#7a5236", browc="#3f281a", iris="#4d5a2c", lip="#c47a68", lipu="#9e5648", shape=dict(jw=.0360, nosew=.92, wing=1.0, chw=.0240)),
  murali=m(skin="#7d4d33", hair="buzz", hairc="#1c1512", beard="tash", cut=dict(tash=2.4), lip="#8f5047", lipu="#6b3932", blush=.35, shape=dict(fw=.0965, nosew=1.20, wing=1.35, ll=1.2, lu=1.2, jowl=1.)), dev=m(skin="#ab7048", hair="bun_m", beard="full", hairt="#44332b"),
  leo=m(skin="#efc09a", hair="wavy", hairc="#8a5a30", hairt="#c08a4e", browc="#6e4726", iris="#3f6f8f", lip="#cf8274", lipu="#a85f54", paint=[freckles], shape=dict(jw=.0355, nosew=.88, wing=.95, chw=.0235)), thatha=m(skin="#a06a47", hair="elder", hairc="#cfcbc4", hairt="#f2efe9", browc="#c4bfb7", beard="tash", beardc="#dcd8d1", cut=dict(tash=2.6), blush=.5, paint=[wrinkles], specs="#c9a14a", shape=dict(nose=1.08, nosew=1.12, wing=1.25, ear=1.15, et=.0176, jowl=1.)),
  singh=m(skin="#bd8058", hair="turban", hatc="#e0862e", beard="full", cut=dict(chin=[.060, .034, .020, .010, .006]), shape=dict(chy=-.1080, fur=.0050)), omar=m(skin="#a87048", hair="wrap", hatc="#f3ece0", beard="goatee", shape=dict(nose=1.04, nosew=.96, jw=.0370, ear=.62)),
  meena=f(skin="#a86c46", hair="braid", hairc="#1d1513", hairt="#3f302a", paint=[bindi], ears="jhumka"), zoya=f(skin="#d6a27a", hair="hijab", hatc="#7f9fc9", iris="#5a4a26", shape=dict(ear=.60)), anu=f(skin="#8a563a", hair="curly", hairc="#1d1512", hairt="#4d372c", lip="#a8505a", lipu="#83353f", blush=.6, ears="hoops", shape=dict(nosew=1.0, wing=1.1, ll=1.3, lu=1.3)),
  mia=f(skin="#f1c8a6", hair="long", hairc="#a8642f", hairt="#e0a262", browc="#7d4a26", iris="#3f7f6f", lip="#d87878", lipu="#b85c60", ears="studs", paint=[freckles]), yuki=f(skin="#edc39f", hair="bob", hairc="#231c22", hairt="#4a4048", iris="#4a2f26", shape=dict(tilt=.05, et=.0212, nose=.74)), priya=f(skin="#bd8156", hair="pony", hairc="#2c1c16", hairt="#6a4630", ears="studs"),
  paati=f(skin="#9a6542", hair="bun", hairc="#c4bfb8", hairt="#f0ede8", browc="#aaa49c", flower="#ff8a5c", paint=[wrinkles, bindi], ears="jhumka", specs="#8a6a3a", lash=.9, wing=.2, lashes=[], blush=.7, shape=dict(cheek=.0415, et=.0196, jowl=.9, neck=.034)), farah=f(skin="#b98056", hair="long", part=-.3, hairc="#241815", hairt="#5a3d2e", len=.125, iris="#7a4a1c", ears="hoops"),
  chintu=m(skin="#b1764d", hair="mop", hairt="#4a382f", blush=1.0, brow=dict(h=(.0042, .0054, .0046, .0006), y=(.0500, .0550, .0545, .0390)), shape=KID), pinky=f(skin="#c98d62", hair="pigtails", hairt="#4f3a30", tie="#ff5d8f", blush=1.1, wing=.25, lashes=[(.93, .40, .0056, .0040, .0010)], shape=KID, ears="studs"))
for n_, q_ in FACES.items():      # lips that can really open: a small gap with the teeth behind it
    p_ = q_["shape"]; u_ = p_["mw"] / .0405; kid_ = n_ in ("chintu", "pinky"); p_.update(gap=.0036 if kid_ else .0040, gapw=.74, gapu=.46, lh=((.0098 if kid_ else .0116) * p_.get("lu", 1.) * u_ ** .5, (.0092 if kid_ else .0108) * p_.get("ll", 1.) * u_ ** .5), hang=.16)
    if not q_.get("beard"): p_["tashz"] = 0.
def trinkets(kind, C, G):
    """earrings: hang under the ears"""
    k = C.P["ear"]; out = []
    for s in (1, -1):
        c = np.array([s * (.1185 + .004), -.028 - .0335 * k + .004, -.012]); ball = lambda q, r, col, sc=(1, 1, 1), kd="metal": out.append(sph_part(c + np.array(q) * [s, 1, 1], r, col, kd, sc))
        if kind == "studs": ball((-.002, .006, .006), .0048, "#eef4ff")
        if kind == "jhumka": ball((0, .0, .002), .0050, "#ffd466"); ball((0, -.013, .002), .0098, "#ffd466", (1, .82, 1)); ball((0, -.0235, .002), .0040, "#e23b52", (1, 1, 1), "gloss")
        if kind == "hoops": V, F = tube([c + [0, -.013 + math.cos(a) * .0145, .002 + math.sin(a) * .0145] for a in np.linspace(0, TAU, 16)], .0022, 5); out.append(Part(V, F, "#ffd466", "", "metal", None, "head", 0.))
    return out
def sph_part(c, r, col, kind, sc=(1, 1, 1)): from extras import sphp; return sphp(c, r, col, "", kind, 0., 8, sc)
def person(S, tex=512, tris=3600, h=.0016, brush=True):
    """everything on the shoulders: parts of the face, parts of the hair, pictures"""
    C, G, P, T = soft_head(S, tex, tris, h=h, brush=brush, tash=dict(n=64, w=.00125, rings=2))
    if S.get("specs"): from extras import specs, ell2; Q = specs(ell2(.0345, .0330), .0028, lens="clear", kind="metal"); [setattr(p, "C", p.C * hexc(S["specs"])) or setattr(p, "slot", "") for p in Q if p.slot == "glasses"]; P = P + Q
    if S.get("ears"): P = P + trinkets(S["ears"], C, G)
    R = HAIRS[S["hair"]](C, G, S); return C, G, P, R, T
if __name__ == "__main__":
    import bpy, lab2out, copy; bpy.ops.wm.read_factory_settings(use_empty=True); names = [a for a in sys.argv[1:] if a in FACES]; out, TX = [], []; n = len(names)
    for i, nm in enumerate(names):
        t = time.time(); S = FACES[nm]; C, G, P, R, T = person(S); print(nm, sum(len(f) - 2 for p in P for f in p.F), sum(len(f) - 2 for p in R for f in p.F), round(time.time() - t, 1), "s", flush=True)
        for p in P + R:
            q = copy.copy(p); q.V = p.V + [(i - (n - 1) / 2) * .56, 0, 0]
            if q.slot == "hat": q.C = q.C * hexc(S.get("hatc", "#ffffff"))
            if q.kind == "skin" and getattr(q, "uv", None) is not None: q.uv = q.uv.copy(); q.uv[:, 0] = np.clip(q.uv[:, 0], .0005, .9995) + i
            out.append(q)
        TX += T
    lab2out.write(out, tex=TX)
