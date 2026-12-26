"""skeleton, weights for the head pieces, lighter versions and the file format of the characters"""
from fig import *
import zlib, struct
EXTRA = [("hair", "head"), ("eyeL", "head"), ("eyeR", "head"), ("lidL", "head"), ("lidR", "head"), ("browL", "head"), ("browR", "head"), ("jaw", "head"), ("mouL", "head"), ("mouR", "head")]
ORDER = ["hips", "spine", "chest", "neck", "head"] + [n[:-1] + S for S in "LR" for n in ("clavL", "armL", "foreL", "handL", "thumbL", "thumb2L", "fingL", "fing2L", "thighL", "shinL", "footL", "toeL")] + [n for n, _ in EXTRA]
PARENT = {**pose.PAR, **dict(EXTRA)}
SLOT = ["", "top", "accent", "shirt", "skin", "pants", "shoe", "sole", "hat", "glasses", "neck", "hand", "hair"]
KINDS = lab2out.__dict__.get("KIND") or __import__("toon").KIND
def canonical(B, C, H, hs=HS):
    """the straight pose the game counts from: arms and legs hang down, thumbs to the front. returns joints at rest, turn per bone, canonical joints"""
    J = dict(B.J); P = {}
    for S in "LR": pose.arm(J, B.hand, P, S, (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, 0, 1), .16, thumbin=.35)
    for S in "LR":
        pose.leg(J, P, S, (0, -1, 0), (0, -1, 0), 0.); G = pose.mats(J, P); f = G["foot" + S][0] @ ((J["toe" + S] - J["foot" + S]) * [1, 0, 1]); a = math.atan2(f[0], f[2]); P["foot" + S] = P["foot" + S] @ (G["foot" + S][0].T @ pose.ry(-a) @ G["foot" + S][0])
    J["head"] = B.J["neck"] + (B.J["head"] - B.J["neck"]) * .75; k = C.P
    J["hair"] = np.array([0, .06, -.01]) * hs + H; J["jaw"] = np.array([0, -.030, .002]) * hs + H
    for s, L in ((1, "L"), (-1, "R")): J["eye" + L] = J["lid" + L] = C.c * [s, 1, 1] * hs + H; J["brow" + L] = np.array([s * k["ex"], .045, .085]) * hs + H; J["mou" + L] = np.array([s * k["mw"], k["mc"], .070]) * hs + H
    par = pose.PAR.copy(); pose.PAR.update(dict(EXTRA)); G = pose.mats(J, P); pose.PAR.clear(); pose.PAR.update(par); return J, G
def jawline(C, x, y):
    """how much a point follows the lower jaw when the lips are parted: the lower lip fully, the corners half"""
    Q = C.P; w = Q["mw"]; pl, gu, gl, tu, bl = C.lips(x); s = sst(.62, 1.15, x / w); hi = np.where(x < w * 1.2, pl + .0006, Q["mc"]); lo = np.where(x < w * 1.2, pl - .0010, Q["mc"]); a = sst(hi, lo - 1e-5, y); b = sst(Q["mc"] + .006, Q["mc"] - .016, y); return a * (1 - s) + b * s
def corner(C, V):
    """how much a point follows the corner of the mouth: nothing in the middle of the lips, all of it at the corner, fading out over the cheek"""
    Q = C.P; x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; t = x / Q["mw"]; dy = y - Q["mc"]
    return np.clip(t, 0, 1) ** 1.7 * np.exp(-(np.maximum(x - Q["mw"], 0) / .021) ** 2) * np.exp(-(np.where(dy > 0, dy / .023, dy / .017)) ** 2) * sst(.012, .045, z)
def head_weights(p, C, G=None):
    """head pieces in head space: which bone moves which point"""
    n = len(p.V); b = p.bone or "head"; b = b if b in dict(EXTRA) else "head"; K = {b: np.ones(n)}
    if getattr(p, "fixed", False): pass
    elif p.kind == "brow" and b == "head" and C.P["gap"]: j = jawline(C, np.abs(p.V[:, 0]), p.V[:, 1]) * sst(-.01, .045, p.V[:, 2]); K = {"head": 1 - j, "jaw": j}
    elif p.kind == "hair" and b == "head" and getattr(p, "loose", None) is not None: h = np.clip(p.loose, 0, 1); K = {"head": 1 - h, "hair": h}
    elif p.kind == "skin" and b == "head":
        Q = C.P; x, y, z = np.abs(p.V[:, 0]), p.V[:, 1], p.V[:, 2]; nk = sst(Q["chy"] - .035, Q["chy"] - .085, y) * sst(.062, .050, np.sqrt(x ** 2 + (z + .02) ** 2)); nk = np.maximum(nk, sst(-.150, -.205, y)); j = (sst(Q["my"] + .001, Q["my"] - .010, y - (C.smile(x) - Q["my"]) * (x < Q["mw"])) if not Q["gap"] else jawline(C, x, y)) * sst(-.01, .045, z) * (1 - nk); K = {"head": (1 - nk) * (1 - j), "neck": nk, "jaw": j * (1 - nk)}
    elif b == "head" and p.kind in ("flat", "brow") and p.V[:, 1].mean() < C.P["my"]: K = {"head": np.ones(n)}
    if b == "head" and p.kind in ("skin", "brow") and not getattr(p, "fixed", False):
        m = corner(C, p.V); L = p.V[:, 0] > 0; K = {q: w * (1 - m) for q, w in K.items()}; K["mouL"] = m * L; K["mouR"] = m * ~L
    p.bn = list(K); p.K = np.stack([K[q] for q in p.bn], 1); return p
def dense(p):
    """weights as one column per bone"""
    n = len(p.V); W = np.zeros((n, len(ORDER))); K, bn = (p.K, p.bn) if hasattr(p, "K") else (np.ones((n, 1)), [p.bone if p.bone in ORDER else "head"])
    for i, b in enumerate(bn): W[:, ORDER.index(b if b in ORDER else "head")] += K[:, i]
    return W / np.maximum(W.sum(1, keepdims=True), 1e-6)
def pack_part(p, slot_of=None):
    """every per-point value side by side: pos 3, normal 3, colour 3, slot, kind, ao, along, uv 2, tangent 3, weights"""
    n = len(p.V); f = lambda a, d: np.full(n, d, float) if a is None else np.asarray(a, float); uv = getattr(p, "uv", None); T = getattr(p, "T", None); uv = np.full((n, 2), -1.) if uv is None else np.asarray(uv, float); T = np.zeros((n, 3)) if T is None else np.asarray(T, float)
    return np.concatenate([p.V, p.N, np.clip(p.C, 0, 1), (np.full((n, 1), SLOT.index(p.slot)) if getattr(p, "slotv", None) is None else np.array([SLOT.index(s) for s in p.names])[p.slotv][:, None].astype(float)), np.full((n, 1), KINDS[p.kind]), f(getattr(p, "AO", None), 1.)[:, None], f(getattr(p, "along", None), 0.)[:, None], uv, T, dense(p)], 1), [(q[0], q[i], q[i + 1]) for q in p.F for i in range(1, len(q) - 1)]
def merged(P):
    A, F, b = [], [], 0
    for p in P: a, f = pack_part(p); A.append(a); F += [(x + b, y + b, z + b) for x, y, z in f]; b += len(a)
    return np.concatenate(A), np.array(F)
def reduce_(A, F, target, minr=.02):
    """Blender's collapse decimation; every value travels along"""
    if len(F) <= target: return A, F
    me = bpy.data.meshes.new("r"); me.from_pydata(A[:, :3].tolist(), [], F.tolist()); X = A[:, 3:]; k = (X.shape[1] + 3) // 4
    for i in range(k): q = np.zeros((len(A), 4), np.float32); c = X[:, i * 4:i * 4 + 4]; q[:, :c.shape[1]] = c; me.color_attributes.new(f"c{i}", "FLOAT_COLOR", "POINT").data.foreach_set("color", q.ravel())
    o = bpy.data.objects.new("r", me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = max(minr, target / len(F)); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); n = len(q.vertices); V = np.empty(n * 3); q.vertices.foreach_get("co", V); out = np.zeros((n, k * 4)); b = np.empty(n * 4, np.float32)
    for i in range(k): q.color_attributes[f"c{i}"].data.foreach_get("color", b); out[:, i * 4:i * 4 + 4] = b.reshape(-1, 4)
    G = np.array([tuple(p.vertices) for p in q.polygons]); e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return np.concatenate([V.reshape(-1, 3), out[:, :X.shape[1]]], 1), G
# ---------------------------------------------------------------- file: header (json) + one deflated block per piece
LO_, HI_ = -1.35, 2.05
def quant(A):
    """bytes per point, stored as planes with differences so they shrink well"""
    n = len(A); W = A[:, 18:]; top = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top, 1); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); wi = np.floor(w * 255 + .5).astype(int); wi[:, 0] += 255 - wi.sum(1); top = np.where(wi > 0, top, 0); i8 = lambda a: np.clip(np.round(nrm(a) * 127), -127, 127).astype(np.int8).view(np.uint8); u8 = lambda a, k=255.: np.clip(np.round(a * k), 0, 255).astype(np.uint8)
    pos = np.clip(np.round((A[:, :3] - LO_) / (HI_ - LO_) * 65535), 0, 65535).astype(np.uint16); uv = np.clip(np.round(A[:, 13:15] / 4 * 32767), -32767, 32767).astype(np.int16); T = A[:, 15:18]; t = np.where(np.linalg.norm(T, axis=1, keepdims=True) > .2, nrm(T), 0); t = np.clip(np.round(t * 127), -127, 127).astype(np.int8).view(np.uint8)
    pl = [np.concatenate([pos.view(np.uint8).reshape(n, 6)[:, [0, 2, 4, 1, 3, 5]], ], 1), i8(A[:, 3:6]), u8(A[:, 6:9]), u8(A[:, 9:10], 1.), u8(A[:, 10:11], 1.), u8(A[:, 11:12]), u8(A[:, 12:13], 127.5), uv.view(np.uint8).reshape(n, 4)[:, [0, 2, 1, 3]], t, top.astype(np.uint8), wi.astype(np.uint8)]; return pos, uv, pl
def cache_order(F, n):
    """points in the order the triangles use them, so neighbours differ little"""
    F = np.asarray(F); q, first = np.unique(F.ravel(), return_index=True); o = q[np.argsort(first)]; r = np.full(n, -1); r[o] = np.arange(len(o)); return o, r[F]
def tri_order(A, F):
    """triangles sorted along a space filling curve, then greedy strips"""
    c = A[F, :3].mean(1); q = np.clip((c - c.min(0)) / (np.ptp(c, axis=0).max() + 1e-9) * 1023, 0, 1023).astype(np.int64); m = np.zeros(len(c), np.int64)
    for b in range(10):
        for a in range(3): m |= ((q[:, a] >> b) & 1) << (3 * b + a)
    return F[np.argsort(m, kind="stable")]
def block(A, F):
    F = tri_order(A, F); o, F = cache_order(F, len(A)); A = A[o]; n = len(A); pos, uv, pl = quant(A); raw = []
    d16 = lambda a: np.diff(a.astype(np.int32), axis=0, prepend=np.zeros((1, a.shape[1]), np.int32)).astype(np.int64)
    p = d16(pos.astype(np.int32)); z = ((p << 1) ^ (p >> 63)) & 0x1ffff; p16 = (np.diff(pos.astype(np.int64), axis=0, prepend=0) & 0xffff).astype(np.uint16); u16 = (np.diff(uv.astype(np.int64), axis=0, prepend=0) & 0xffff).astype(np.uint16)
    for a in (p16, u16):
        for c in range(a.shape[1]): raw += [(a[:, c] & 255).astype(np.uint8).tobytes(), (a[:, c] >> 8).astype(np.uint8).tobytes()]
    for a in (pl[1], pl[2], pl[3], pl[4], pl[5], pl[6], pl[8], pl[9], pl[10]):
        for c in range(a.shape[1]): raw.append((np.diff(a[:, c].astype(np.int16), prepend=0) & 255).astype(np.uint8).tobytes())
    f = F.astype(np.int64).ravel(); hi = 0; code = np.empty(len(f), np.int64); mx = 0
    for i, v in enumerate(f.tolist()):          # distance back from the newest point: small numbers
        code[i] = mx - v
        if v == mx: mx += 1
    c = code.astype(np.uint32); raw += [(c & 255).astype(np.uint8).tobytes(), ((c >> 8) & 255).astype(np.uint8).tobytes(), ((c >> 16) & 255).astype(np.uint8).tobytes()]
    co = zlib.compressobj(9, zlib.DEFLATED, -15); z = co.compress(b"".join(raw)) + co.flush(); return n, len(F), z
def write_pack(path, head, items):
    """items: [(name, A, F)]. X.pack gets the rough versions (roughest first), X.fine.pack the fine ones, index.json says where every piece is"""
    import hashlib, os
    lev = lambda n: int(n.split("~")[1]) if "~" in n else 9 if n.endswith(".glass") else 0; every = {n for n, _, _ in items}; fine = lambda n: lev(n) == 0 and n + "~1" in every
    items = sorted(items, key=lambda i: -lev(i[0])); L, D, tris = [], [[], []], 0
    for nm, A, F in items: k = int(fine(nm)); n, t, z = block(A, F); L.append([nm, n, t, k, sum(map(len, D[k])), len(z)]); D[k].append(z); tris += t
    files = [b"".join(d) for d in D]; at = os.path.dirname(path) + "/index.json"; I = json.load(open(at)) if os.path.exists(at) else {}; key = os.path.basename(path)[:-5]
    I[key] = {**head, "parts": L, "lo": LO_, "hi": HI_, "files": [[len(d), hashlib.sha1(d).hexdigest()[:8]] for d in files]}
    json.dump(dict(sorted(I.items())), open(at, "w"), separators=(",", ":")); open(path, "wb").write(files[0]); open(path[:-5] + ".fine.pack", "wb").write(files[1])
    print(key, [round(len(d) / 1024) for d in files], "KB (rough, fine),", sum(q[1] for q in L), "points,", tris, "tris")
def skeleton(J, G): return dict(bones=ORDER, parent=[ORDER.index(PARENT[b]) if PARENT.get(b) else -1 for b in ORDER], joint=[np.round(G[b][1], 5).tolist() for b in ORDER], bind=[np.round(np.concatenate([G[b][0].ravel(), -G[b][0] @ J[b]]), 5).tolist() for b in ORDER])
