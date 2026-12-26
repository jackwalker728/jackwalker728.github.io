"""Writes down the clay strokes for a head; clay_ui.py then draws them with Blender's own sculpt brushes"""
from clay import *
def front(G, pts): return drop(G, np.array(pts, f4), z0=.15, z1=-.05)
def side(G, pts):
    """(angle in degrees from the front, height) -> points on the surface"""
    a = np.array([p[0] for p in pts]) * math.pi / 180; y = np.array([p[1] for p in pts]); D = np.stack([np.sin(a), 0 * a, np.cos(a)], 1).astype(f4); P, _ = ray_in(G, np.stack([0 * a, y, 0 * a], 1).astype(f4) + D * .16, -D, .15); return P
def dense_(pts, k): pts = np.array(pts, float); u = np.linspace(0, 1, len(pts)); t = np.linspace(0, 1, k); return CubicSpline(u, pts)(t) if len(pts) > 2 else np.stack([np.interp(t, u, pts[:, i]) for i in range(pts.shape[1])], 1)
def plan(C, G, S):
    K = C.P; L = []; r = random.Random(2)
    def add(brush, P, rad, strength, inv=False, prof=(.3, 1, 1, .3)): L.append(dict(brush=brush, rad=rad, strength=strength, inv=inv, P=np.asarray(P, float).round(5).tolist(), pr=np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(prof)), prof).round(3).tolist()))
    F = lambda pts, k=14: front(G, dense_(pts, k)); W = lambda pts, k=14: side(G, dense_(pts, k)); ex = K["ex"]
    # round smiling cheeks, brow pads, chin
    for dy in (0, -.007, -.014): add("Clay Strips", F([(ex - .010, -.030 + dy), (ex + .010, -.030 + dy * 1.1), (ex + .026, -.022 + dy)]), .013, .34)
    for dy in (.0, .007): add("Clay Strips", F([(.012, .044 + dy), (.036, .049 + dy), (.066, .040 + dy)]), .012, .28)
    for x in (-.010, 0, .010): add("Clay", F([(x, K["chy"] + .010), (x * 1.1, K["chy"] - .002), (x, K["chy"] - .010)], 9), .013, .30)
    # the nose: a rounder tip and soft wings
    add("Inflate/Deflate", F([(-.003, K["ny"] + .002), (.003, K["ny"] + .002)], 5), .012, .22); add("Clay", F([(.013, K["ny"] - .004), (.016, K["ny"] - .008)], 5), .007, .25)
    # folds: smile lines, under the lip, wings of the nose, above the lids
    add("Crease", F([(.0195, K["ny"] + .001), (.0215, K["ny"] - .006), (.0200, K["ny"] - .011)], 9), .0060, .30, True); gm = K["gap"] > 0
    if not gm: add("Crease", F([(K["mw"] + .009, K["mc"] + .010), (K["mw"] + .0125, K["mc"] + .000), (K["mw"] + .0100, K["mc"] - .012)], 11), .0075, .22, True); add("Crease", F([(-.014, K["my"] - .0165), (0, K["my"] - .0175), (.014, K["my"] - .0165)], 9), .0080, .18, True)
    t = np.linspace(-.80, .92, 16); a = K["ea"] * 1.10; y = K["et"] * 1.44 * np.clip(1 - np.abs(t) ** 2.35, 0, 1) ** (1 / 2.35); P = [];  R = C.RL + .004
    for x_, y_ in zip(t * a, y): z_ = math.sqrt(max(R * R - x_ * x_ - y_ * y_, 1e-6)); P.append(C.c + C.o * x_ + np.array([0, 1, 0]) * (y_ + K["tilt"] * x_) + C.v * z_)
    P = np.array(P, f4); 
    for _ in range(8): g, d = grad(G, P, .0015); P = P - g * d[:, None]
    add("Crease", P, .0052, .34, True, (.4, 1, 1, 1, .3))
    if gm:
        # his mouth: clay on both lips, a crease along their edges, tucked corners, then clay strips for the moustache
        w = K["mw"]; q = np.linspace(-.72, .72, 13) * w; L_ = lambda x: C.lips(np.abs(x)); mid = lambda x, k: (lambda pl, gu, gl, tu, bl: gu + (tu - gu) * k)(*L_(x)); low = lambda x, k: (lambda pl, gu, gl, tu, bl: gl + (bl - gl) * k)(*L_(x)); at = lambda x, y: front(G, np.stack([x, y], 1))
        add("Clay", at(q, mid(q, .34)), .0056, .30); add("Clay", at(q, mid(q, .55)), .0060, .24); add("Clay", at(q * .92, low(q * .92, .45)), .0062, .34); add("Inflate/Deflate", at(q * .7, low(q * .7, .45)), .0068, .22); add("Inflate/Deflate", at(np.linspace(-.0035, .0035, 5), mid(np.linspace(-.0035, .0035, 5), .20)), .0046, .16)
        for sg in (1,): x = np.linspace(.02, .93, 15) * w * sg; add("Crease", at(x, L_(x)[3] + .0004), .0034, .20, True, (.6, 1, 1, .5)); x = np.linspace(.0, .80, 13) * w * sg; add("Crease", at(x, L_(x)[4] - .0005), .0040, .20, True, (1, 1, 1, .3))
        add("Crease", F([(w * .90, K["mc"] + .0002), (w * 1.00, K["mc"] + .0002), (w * 1.05, K["mc"] - .0012)], 7), .0038, .30, True); y0 = K["my"] - K["lh"][1]; add("Crease", F([(-.013, y0 - .0048), (0, y0 - .0056), (.013, y0 - .0048)], 9), .0095, .10, True); add("Smooth", F([(-.016, y0 - .0135), (0, y0 - .0150), (.016, y0 - .0135)], 11), .0120, .50)
        c, rr = (C.tash(np.zeros(1), np.zeros(1)), C.tc)[1]; T_ = np.gradient(c, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N_ = np.stack([-T_[:, 1], T_[:, 0]], 1)
        for o in (-.55, .0, .55):
            for a_, b_ in ((2, 26), (18, 46), (38, 66)): j = np.linspace(a_, b_, 10).astype(int); add("Clay Strips", at(*(c[j] + N_[j] * (o * rr[j])[:, None]).T), .0040, .34, False, (.3, 1, 1, .1))
    else:
        # fuller lower lip
        w = K["mw"]; q = np.linspace(-.6, .6, 11) * w; add("Inflate/Deflate", front(G, np.stack([q, C.smile(q) - .0058], 1)), .0070, .20)
    # the beard: strips that follow the hair, lower and lower round the jaw
    if S.get("beard") in ("full", "boxed"):
        for i, d in enumerate(np.linspace(2, 97, 30)):
            ln = S.get("cut", {}).get("line", [-.086, -.0790, -.0700, -.0640, -.0535, -.0400, -.0160, .020, .024]); y0 = min(float(np.interp(d, S.get("cut", {}).get("deg", [0, 24, 30, 46, 60, 74, 87, 95, 101]), ln)) + K["my"] + .059, -.004) - .004; y1 = min(y0 - .006, float(np.interp(d, [0, 40, 70, 97], [-.112, -.106, -.092, -.070])) + K["chy"] + .0985)
            for k in range(3): u = r.uniform(0, .55); a0 = d + r.uniform(-2, 2); add("Clay Strips", W([(a0, y0 + (y1 - y0) * u), (a0 - 2.5 - d * .02, y0 + (y1 - y0) * min(1, u + .28)), (a0 - 5 - d * .05, y0 + (y1 - y0) * min(1, u + .52))], 10), r.uniform(.0034, .0050), .42, False, (.2, 1, .9, .0))
    # ears: rounder lobes
    add("Inflate/Deflate", np.array([[.118, -.055, -.010], [.120, -.053, -.012]]), .009, .22)
    # calm the skin again: the strips stay as soft volume, only the beard keeps its strokes
    for _ in range(2):
        for dy in (.004, -.003, -.010, -.017): add("Smooth", F([(ex - .016, -.029 + dy), (ex + .010, -.031 + dy * 1.1), (ex + .030, -.021 + dy)]), .017, .85, prof=(.8, 1, 1, .8))
        for dy in (-.004, .003, .010): add("Smooth", F([(.004, .043 + dy), (.036, .049 + dy), (.072, .038 + dy)]), .015, .85, prof=(.8, 1, 1, .8))
    for pts in ([(.0, .070), (.03, .070), (.06, .060)], [(.0, .055), (.02, .058), (.05, .060)], [(ex - .008, -.034), (ex + .012, -.036), (ex + .028, -.028)], [(ex - .004, -.044), (ex + .012, -.046), (ex + .022, -.042)]): add("Smooth", F(pts), .016, .45)
    for pts in ([(62, .02), (66, -.01), (60, -.034)], [(72, .02), (76, .0), (70, -.02)]): add("Smooth", W(pts), .016, .4)
    return L
if __name__ == "__main__":
    S = JAG; C = Clay(S.get("shape", {})); t = time.time(); V, F, N, G = fast_poly(C.fn, LO, HI, .00125); L = plan(C, G, S); json.dump(L, open("/tmp/strokes.json", "w")); np.savez("/tmp/clay0.npz", V=V, F=F, N=N, D=G.D, lo=G.lo, h=G.h); print(len(V), "points", len(L), "strokes", round(time.time() - t, 1), "s")
