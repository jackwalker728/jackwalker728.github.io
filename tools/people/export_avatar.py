"""Jagadeesan with his whole wardrobe -> assets/people/avatar.pack"""
import rig; from rig import *; import locks
OUT = os.path.dirname(os.path.abspath(__file__)) + "/../../assets/people/"; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); B = Body({**JB, "bones": BIG}); k = Kit(B); G0, P0, R0, T = jag_head(1024); C = Clay(JAG["shape"]); H = head_pos(B); J, G = canonical(B, C, H); fn = C.fn; items = []; t0 = time.time()
def loosen(P, C):
    """hair far from the skull swings"""
    c = np.array([0, .044, -.014]); r = np.array([C.P["w"], C.P["h"], C.P["d"]])
    for p in P:
        if p.kind == "hair": q = (p.V - c) / r; p.loose = np.clip((np.linalg.norm(q, axis=1) - 1.05) / .75, 0, 1) * .75
    return P
def headset(P): return place([head_weights(copy.copy(p), C) for p in P], H)
def add(name, P, target, *more, bake=True, ctx=()):
    P = orient(P)
    if bake: ao.bake(list(ctx) + P, lambda p: any(p is q for q in P), n=22)
    for p in P:
        if p.kind in ("cloth", "velvet", "leather", "denim") and getattr(p, "AO", None) is not None: p.AO = np.maximum(p.AO, .64)
    A, F = merged(P); sizes = []
    for i, t in enumerate((target,) + more): a, f = reduce_(A, F, t); items.append((name + (f"~{i}" if i else ""), a, f)); sizes.append(len(f))
    print(f"{name:14s}", len(F), "->", sizes, round(time.time() - t0), "s", flush=True)
skin_part = headset(P0[:1])
def headpiece(tag, P, lim):
    """skin keeps its own lighter version (made with care round eyes and mouth), the rest is reduced by kind"""
    A = []; b = 0; Fs = []; groups = dict(skin=P[:1], brow=[p for p in P[1:] if p.kind == "brow"], rest=[p for p in P[1:] if p.kind != "brow"])
    for g, Q in groups.items(): a, f = merged(headset(Q)); n0 = len(f); a, f = reduce_(a, f, lim[g]); A.append(a); Fs.append(np.asarray(f) + b); b += len(a); print("  ", tag, g, n0, "->", len(f))
    items.append((tag, np.concatenate(A), np.concatenate(Fs)))
headpiece("head", P0, dict(skin=9999, brow=6800, rest=1900)); P1 = soft_head(JAG, 0, 2700, tash=dict(n=46, w=.00150, rings=2))[2]; headpiece("head~1", P1, dict(skin=9999, brow=1500, rest=800))
for tag, (n_, k_, d_) in (("", (.80, 1, 1.)), ("~1", (.45, 3, .80))):
    locks.LODN, locks.LODK, locks.LODD = n_, k_, d_; h = headset(loosen(big_curls(C, G0, JAG), C)); [setattr(p, "slot", "") for p in h]; A, F = merged(h); items.append(("hair" + tag, A, F)); hh = headset(loosen(locks.hat_hair(C, G0, JAG), C)); A2, F2 = merged(hh); items.append(("hathair" + tag, A2, F2)); print("hair" + tag, len(F), len(F2))
locks.LODN, locks.LODK, locks.LODD = 1., 0, 1.
for n in TOPS: add("top." + n, TOPS[n](k), 5200 if n not in ("puffer", "hoodie", "denim", "bandhgala", "suit") else 6400, 1900, ctx=skin_part)
for n in BOTTOMS: add("pants." + n, BOTTOMS[n](k), 3000, 1000)
for n in SHOES: add("shoes." + n, SHOES[n](B), 2400, 760)
hx = lambda P: [head_weights(p, C) for p in P]
for n in HATS: add("hat." + n, place(hx(HATS[n](fn)), H), 2000, 800, ctx=skin_part)
for n in GLASSES: add("glasses." + n, place(hx(GLASSES[n](fn)), H), 1100, 420, bake=False)
for n in NECKS: add("neck." + n, NECKS[n](k), 900, 420)
for n in HANDS: add("hand." + n, held(B, HANDS[n]()), 1100, 400)
add("always", watch(B) + bracelet(B, "#d9b04a"), 1100, 300)
write_pack(OUT + "avatar.pack", dict(skeleton=skeleton(J, G), slots=SLOT, height=round(float(H[1] + .30 * HS), 3)), items); pickle.dump((items, J, G, B.J, H), open("avatar_items.pkl", "wb")); np.save("/tmp/jag_tex.npy", np.stack(T))
