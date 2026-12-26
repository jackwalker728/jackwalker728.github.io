"""A human from MakeHuman's CC0 base mesh: load, shape with targets, restyle. Units: metres, Y up, Z forward (the game's axes)."""
import numpy as np, gzip, os, json, functools
D = os.environ.get("MPFB", "mpfb2/src/mpfb/data/")
NV, NB = 19158, 13380
@functools.lru_cache(None)
def base():
    v, vt, f, ft, g, gi = [], [], [], [], [], {}
    cur = 0; names = []
    for l in open(D + "3dobjs/base.obj"):
        p = l.split()
        if not p: continue
        if p[0] == "v": v.append([float(x) for x in p[1:4]])
        elif p[0] == "vt": vt.append([float(x) for x in p[1:3]])
        elif p[0] == "g": cur = gi.setdefault(p[1], len(gi))
        elif p[0] == "f": q = [x.split("/") for x in p[1:]]; f.append([int(x[0]) - 1 for x in q]); ft.append([int(x[1]) - 1 for x in q]); g.append(cur)
    return np.array(v), np.array(vt), np.array(f), np.array(ft), np.array(g), {k: i for k, i in gi.items()}
VG = {k: np.concatenate([np.arange(a, b + 1) for a, b in r]) for k, r in json.load(open(D + "mesh_metadata/basemesh_vertex_groups.json")).items()}
@functools.lru_cache(None)
def target(n):
    d = np.zeros((NV, 3))
    with gzip.open(D + "targets/" + n + ".target.gz", "rt") as fh:
        for l in fh:
            p = l.split()
            if len(p) == 4 and p[0][0] != "#": d[int(p[0])] = [float(p[1]), float(p[2]), float(p[3])]
    return d
def has(n): return os.path.exists(D + "targets/" + n + ".target.gz")
def macro(gender=1., muscle=.5, weight=.5, race=(1 / 3, 1 / 3, 1 / 3), height=.5, prop=.5, child=0., cup=.5, firm=.6, old=0.):
    """gender 1 = male. returns the shaped vertices in decimetres"""
    V = base()[0].copy(); G = [("male", gender), ("female", 1 - gender)]; young = 1 - child - old; A = [("young", young), ("child", child), ("old", old)]
    tri = lambda x, a, b, c: [(a, max(0, 1 - 2 * x)), (b, 1 - abs(2 * x - 1)), (c, max(0, 2 * x - 1))]
    M, W = tri(muscle, "minmuscle", "averagemuscle", "maxmuscle"), tri(weight, "minweight", "averageweight", "maxweight")
    for g, wg in G:
        for a, wa in A:
            w = wg * wa
            if w < 1e-4: continue
            for r, wr in zip(("african", "asian", "caucasian"), race):
                if wr > 1e-4: V += target(f"macrodetails/{r}-{g}-{a}") * w * wr
            for m, wm in M:
                for q, wq in W:
                    k = w * wm * wq
                    if k < 1e-4: continue
                    V += target(f"macrodetails/universal-{g}-{a}-{m}-{q}") * k
                    if height != .5: n = f"macrodetails/height/{g}-{a}-{m}-{q}-" + ("maxheight" if height > .5 else "minheight"); V += target(n) * k * abs(height - .5) * 2 if has(n) else 0
                    if prop != .5: n = f"macrodetails/proportions/{g}-{a}-{m}-{q}-" + ("idealproportions" if prop > .5 else "uncommonproportions"); V += target(n) * k * abs(prop - .5) * 2 if has(n) else 0
                    if g == "female":
                        for c, wc in tri(cup, "mincup", "averagecup", "maxcup"):
                            for fi, wf in tri(firm, "minfirmness", "averagefirmness", "maxfirmness"):
                                n = f"breast/{g}-{a}-{m}-{q}-{c}-{fi}"
                                if k * wc * wf > 1e-4 and has(n): V += target(n) * k * wc * wf
    return V
def tweak(V, **k):
    """tweak(V, eyes__eye_scale=1.2): both sides at once; the sign picks incr/decr (or the pair given)"""
    PAIR = (("incr", "decr"), ("up", "down"), ("out", "in"), ("forward", "backward"), ("convex", "concave"), ("uncompress", "compress"))
    for n, w in k.items():
        if not w: continue
        d, t = n.split("__"); t = t.replace("_", "-"); done = False
        for pre in ("", "l-", "r-"):
            for a, b in PAIR + (("", ""),):
                p = f"{d}/{pre}{t}" + (f"-{a if w > 0 else b}" if a else "")
                if has(p): V = V + target(p) * abs(w); done = True; break
        if not done: raise KeyError(n)
    return V
def joint(V, n): return V[VG["joint-" + n]].mean(0)
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
