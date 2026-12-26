"""everybody else -> assets/people/villagers.pack + villagers_face.webp"""
from rig import *; import locks, heads, hairs, closet2 as C2
OUT = os.path.dirname(os.path.abspath(__file__)) + "/../../assets/people/"; bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); items = []; TEX = 512
HS_ = dict(m=1.40, f=1.38, k=1.36); NY = dict(m=.050, f=.040, k=.030); KIND = {n: ("k" if n in ("chintu", "pinky") else "m" if n in ("arjun", "kabir", "murali", "dev", "leo", "thatha", "singh", "omar") else "f") for n in heads.FACES}
BD = {q: C2.body(q) for q in "mfk"}; SK, HP = {}, {}
for q in "mfk": B, k = BD[q]; HP[q] = head_pos(B, HS_[q], NY[q]); P_ = heads.FACES[dict(m="arjun", f="priya", k="chintu")[q]]; C = Clay(P_["shape"]); J, G = canonical(B, C, HP[q], HS_[q]); SK[q] = (J, G, skeleton(J, G))
def lods(name, P, targets, ctx=(), bake=True):
    P = orient(P)
    if bake: ao.bake(list(ctx) + P, lambda p: any(p is q for q in P), n=18)
    for p in P:
        if p.kind in ("cloth", "velvet", "leather", "denim") and getattr(p, "AO", None) is not None: p.AO = np.maximum(p.AO, .64)
    A, F = merged(P); s = []
    for i, t in enumerate(targets): a, f = reduce_(A, F, t); items.append((name + (f"~{i}" if i else ""), a, f)); s.append(len(f))
    print(f"{name:12s}", len(F), "->", s, round(time.time() - t0), "s", flush=True)
faces, pics = {}, []; names = list(heads.FACES)
for i, n in enumerate(names):
    S = heads.FACES[n]; q = KIND[n]; f = f"/tmp/person_{n}.pkl"; key = hashlib.md5((json.dumps(S, default=str, sort_keys=True) + open("clay.py").read() + open("hairs.py").read() + open("locks.py").read()).encode()).hexdigest(); hit = pickle.load(open(f, "rb")) if os.path.exists(f) else None
    if hit is None or hit[0] != key:
        locks.LODN, locks.LODK, locks.LODD = 1., 0, 1.; C, G0, P, R0, T = heads.person(S, TEX); RL = []
        for a, b, c in ((.62, 2, .72), (.36, 3, .55)): locks.LODN, locks.LODK, locks.LODD = a, b, c; RL.append(hairs.HAIRS[S["hair"]](C, G0, S))
        locks.LODN, locks.LODK, locks.LODD = 1., 0, 1.; hit = (key, S["shape"], P, RL, T); pickle.dump(hit, open(f, "wb"))
    C = Clay(S["shape"]); _, _, P, RL, T = hit; pics += T; H, hs = HP[q], HS_[q]; put = lambda X: place([head_weights(copy.copy(p), C) for p in X], H, hs)
    lods("f." + n, put(P), (4300, 1500, 420), bake=False); cloth = S["hair"] in ("hijab", "turban", "wrap"); 
    for l, R in enumerate(RL):
        X = put(R); c0, r0 = np.array([0, .044, -.014]), np.array([C.P["w"], C.P["h"], C.P["d"]])
        for p in X: p.slot = "hat" if p.slot == "hat" else ""
        A, F = merged(X); tg = ((5200, 1700, 420), (1500, 380))[l]
        if l == 0: a, f_ = reduce_(A, F, tg[0]); items.append(("h." + n, a, f_)); s0 = len(f_)
        else:
            for m_, t in enumerate(tg): a, f_ = reduce_(A, F, t); items.append((f"h.{n}~{m_ + 1}", a, f_)); s0 = (s0, len(f_)) if m_ == 0 else s0 + (len(f_),)
    J = {b: np.round(np.asarray(v), 5).tolist() for b, v in dict(eyeL=C.c * hs + H, eyeR=C.c * [-1, 1, 1] * hs + H).items()}; J["lidL"], J["lidR"] = J["eyeL"], J["eyeR"]; faces[n] = dict(sk=q, layer=i, skin=S["skin"], hat=S.get("hatc", "#ffffff"), over=J); print("   hair", n, s0)
for q in "mfk":
    B, k = BD[q]; nk = place([heads and Part(np.array([[0, -.2, 0.], [.01, -.2, 0], [0, -.2, .01]]), [(0, 1, 2)])], HP[q], HS_[q])
    for n in C2.OUTFITS[q]: lods(f"{q}.{n}", C2.outfit(k, q, n), (4200, 1500, 460))
import subprocess
strip = np.concatenate([p[..., :3] for p in pics], 0); np.save("/tmp/vill_tex.npy", strip); write_pack(OUT + "villagers.pack", dict(skeleton=SK["m"][2], skeletons={q: SK[q][2] for q in "mfk"}, faces=faces, slots=SLOT), items); pickle.dump((items, {q: SK[q][:2] for q in "mfk"}, faces, HP), open("villager_items.pkl", "wb"))

import cv2
n = 512; K_ = len(pics); L_ = np.concatenate([strip[i * n:(i + 1) * n] for i in range(0, K_, 2)], 0); R_ = np.concatenate([strip[i * n:(i + 1) * n] for i in range(1, K_, 2)], 0); I_ = np.concatenate([L_, R_], 1); cv2.imwrite(OUT + "villagers_face.webp", I_[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 82]); print("faces", I_.shape, os.path.getsize(OUT + "villagers_face.webp") // 1024, "KB")
