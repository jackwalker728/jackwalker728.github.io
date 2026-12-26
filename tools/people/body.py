"""Bodies with real anatomy (MakeHuman CC0 base) and clothes grown from them."""
from toon import *
import face as MH, bpy
from human import macro, tweak, joint, base, VG, NB, NV
from style import ge_weights
from mathutils.bvhtree import BVHTree
from mathutils import Vector
V0, VT, FA, FT, FG, GI = base(); BODY = FA[FG == GI["body"]]; TIGHT = FA[FG == GI["helper-tights"]]; SKIRT = FA[FG == GI["helper-skirt"]]
BONES = [("hips", None, "pelvis"), ("spine", "hips", "spine-3"), ("chest", "spine", "spine-1"), ("neck", "chest", "neck"), ("head", "neck", "head"), ("clavL", "chest", "l-clavicle"), ("armL", "clavL", "l-shoulder"), ("foreL", "armL", "l-elbow"), ("handL", "foreL", "l-hand"), ("thumbL", "handL", "l-finger-1-1"), ("thumb2L", "thumbL", "l-finger-1-3"), ("fingL", "handL", "l-finger-3-1"), ("fing2L", "fingL", "l-finger-3-2"), ("thighL", "hips", "l-upper-leg"), ("shinL", "thighL", "l-knee"), ("footL", "shinL", "l-ankle"), ("toeL", "footL", "l-foot-1")]
MAP = dict(Root="hips", pelvis="hips", spine_01="spine", spine_02="spine", spine_03="chest", neck_01="neck", head="head", clavicle="clav", upperarm="arm", lowerarm="fore", hand="hand", thumb_01="thumb", thumb_02="thumb", thumb_03="thumb2", index_01="fing", middle_01="fing", ring_01="fing", pinky_01="fing", index_02="fing2", middle_02="fing2", ring_02="fing2", pinky_02="fing2", index_03="fing2", middle_03="fing2", ring_03="fing2", pinky_03="fing2", thigh="thigh", calf="shin", foot="foot", ball="toe")
def make(R): V = MH.feet0(MH.shape(tweak(macro(**R["mac"]), **R["tw"]) / 10, **R["sh"])); return V
def weights():
    """{bone: weight per base vertex}, helpers included"""
    W = ge_weights(); out = {}
    for b, w in W.items(): k = b[:-2] if b[-2:] in ("_l", "_r") else b; s = {"_l": "L", "_r": "R"}.get(b[-2:], "") if k != b else ""; n = MAP[k] + s; out[n] = out.get(n, 0) + w
    return out
TOONB = dict(thigh=(.80, .96), shin=(.78, .97), foot=(1.10, 1.10), toe=(1.10, 1.10), arm=(.82, .98), fore=(.76, 1.), hand=(.96, 1.0), thumb=(.95, 1.16), thumb2=(.92, 1.16), fing=(.90, 1.14), fing2=(.86, 1.14), hips=(.86, .92), spine=(.80, .90), chest=(.84, .92), clav=(.86, .95), neck=(.7, .8), head=(1, 1))
CHILD = dict(hips="spine", spine="chest", chest="neck", neck="head", clavL="armL", armL="foreL", foreL="handL", handL="fingL", fingL="fing2L", thumbL="thumb2L", thighL="shinL", shinL="footL", footL="toeL")
class Body:
    def __init__(s, R):
        s.V = make(R); s.W = weights(); J = {}
        for n, p, j in BONES:
            J[n] = joint(s.V, j)
            if n.endswith("L"): J[n[:-1] + "R"] = J[n] * [-1, 1, 1]
        s.J = J; k = R.get("bones")
        if k: s.squash(k)
        s.V[:, 1] -= (y := s.V[:NB, 1].min()); s.J = {n: v - [0, y, 0] for n, v in s.J.items()}
        i, p, m = (joint(s.V, f"l-finger-{k}-1") for k in (2, 5, 3)); h = s.J["handL"]; d = nrm(m - h); ax = nrm(i - p); ax = nrm(ax - d * (ax @ d)); pn = np.cross(ax, d); th = s.J["thumb2L"] - h; pn = pn if pn @ th > 0 else -pn; s.hand = dict(d=d, ax=ax, palm=pn, thumb=nrm(np.cross(pn, d)) if np.cross(pn, d) @ th > 0 else -nrm(np.cross(pn, d)))      # the left hand at rest: finger direction, knuckle axis, palm side, thumb side
        s.T = BVHTree.FromPolygons([tuple(v) for v in s.V[:NB]], [tuple(map(int, f)) for f in BODY]); am = sum(s.W[b + S] for b in ('arm', 'fore', 'hand', 'thumb', 'thumb2', 'fing', 'fing2') for S in 'LR'); s.TL = BVHTree.FromPolygons([tuple(v) for v in s.V[:NB]], [tuple(map(int, f)) for f in BODY if am[f].max() < .4])
    def squash(s, k):
        """toon proportions: every bone gets its own length and thickness, the skin blends between them"""
        J, N, M = s.J, {}, {}
        for n, p, _ in BONES:
            for S in (("L", "R") if n.endswith("L") else ("",)):
                b = n[:-1] + S if S else n; q = (p[:-1] + S if p and p.endswith("L") else p); base_ = b[:-1] if S else b; ch = CHILD.get(n); L, R = k.get(base_, (1., 1.))
                if ch: c = ch[:-1] + S if ch.endswith("L") else ch; d = nrm(J[c] - J[b])
                else: d = nrm(J[b] - J[q]) if q else np.array([0, 1., 0])
                M[b] = R * np.eye(3) + (L - R) * np.outer(d, d); N[b] = J[b] * [1, 1, 1] if q is None else N[q] + M[q] @ (J[b] - J[q])
        V = np.zeros_like(s.V); t = np.zeros(len(V))
        for b, w in s.W.items(): V += w[:, None] * (N[b] + (s.V - J[b]) @ M[b].T); t += w
        s.V = np.where(t[:, None] > .01, V / np.maximum(t, 1e-6)[:, None], s.V); s.J = N
def sub_faces(V, F, keep):
    F = np.asarray(F)[np.asarray(keep)]; u = np.unique(F); r = np.full(len(V), -1); r[u] = np.arange(len(u)); return V[u], r[F], u
def subsurf(V, F, attrs, lv=1):
    """Catmull-Clark through Blender; attrs (n x k) travel along"""
    me = bpy.data.meshes.new("t"); me.from_pydata(np.asarray(V).tolist(), [], [list(map(int, f)) for f in F]); k = attrs.shape[1]
    for i in range(k): a = me.attributes.new(f"a{i}", "FLOAT", "POINT"); a.data.foreach_set("value", attrs[:, i].astype(np.float32))
    o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = lv; m.boundary_smooth = "PRESERVE_CORNERS"; g = o.modifiers.new("n", "NODES") if False else None
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); n = len(q.vertices); W = np.empty(n * 3); q.vertices.foreach_get("co", W); A = np.empty((n, k)); 
    for i in range(k): b = np.empty(n, np.float32); q.attributes[f"a{i}"].data.foreach_get("value", b); A[:, i] = b
    G = np.array([tuple(p.vertices) for p in q.polygons]); e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return W.reshape(-1, 3), G, A
def nb(F, n):
    from scipy.sparse import coo_matrix
    F = np.asarray(F); a = np.concatenate([F[:, i] for i in range(F.shape[1])]); b = np.concatenate([F[:, (i + 1) % F.shape[1]] for i in range(F.shape[1])]); M = coo_matrix((np.ones(len(a) * 2), (np.concatenate([a, b]), np.concatenate([b, a]))), (n, n)).tocsr(); M.data[:] = 1; d = np.asarray(M.sum(1)).ravel(); return M, d
def relax(V, F, it, w=.5, fix=None):
    M, d = nb(F, len(V)); d = np.maximum(d, 1)[:, None]
    for _ in range(it): q = V + (M @ V / d - V) * w; V = q if fix is None else np.where(fix[:, None], V, q)
    return V
def vn(V, F):
    F = np.asarray(F); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3 % F.shape[1]]] - V[F[:, 1]]) if F.shape[1] == 4 else np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, k], n) for k in range(F.shape[1])]; return nrm(N)
def borders(F):
    """boundary loops as ordered vertex lists"""
    E = set(); nx = {}
    for f in F:
        for i in range(len(f)): E.add((int(f[i]), int(f[(i + 1) % len(f)])))
    for a, b in E:
        if (b, a) not in E: nx.setdefault(a, []).append(b)
    L = []
    while nx:
        a = next(iter(nx)); q = [a]; b = nx[a].pop(); nx.pop(a) if not nx[a] else None
        while b != a and b in nx: q.append(b); c = nx[b].pop(); nx.pop(b) if not nx[b] else None; b = c
        L.append(q)
    return L
def tris(F): return np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)], int)
class Cloth:
    """a garment: vertices, quads and skin weights (columns = bones)"""
    def __init__(s, B, F, pick, lv=1, src=None):
        """pick(P, W) -> True for the base vertices to use"""
        V = B.V; s.bn = sorted(B.W); K = np.stack([B.W[b] for b in s.bn], 1); m = pick(V, B.W); v, f, u = sub_faces(V, F, m[np.asarray(F)].all(1)); s.B = B; s.V, s.F, s.K = subsurf(v, f, K[u], lv)
    def cut(s, D, snap=True):
        """cut along a surface with scissors: D(V) > 0 falls away. New points sit exactly on the line, so every hem is clean"""
        d = np.asarray(D(s.V), float); d = np.where(np.abs(d) < 1e-6, -1e-6, d); keep, new, V, K, mid = [], [], [], [], {}; n = len(s.V)
        def edge(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                t = d[a] / (d[a] - d[b]); lo, hi = (0., 1.) if d[a] < 0 else (1., 0.)
                for _ in range(9): m = (lo + hi) / 2; q = s.V[a] + (s.V[b] - s.V[a]) * m; v = float(D(q[None])[0]); lo, hi = (m, hi) if v < 0 else (lo, m)
                t = (lo + hi) / 2; mid[k] = n + len(V); V.append(s.V[a] + (s.V[b] - s.V[a]) * t); K.append(s.K[a] + (s.K[b] - s.K[a]) * t)
            return mid[k]
        for f in s.F:
            f = [int(i) for i in f]; out = [d[i] > 0 for i in f]
            if not any(out): keep.append(f); continue
            if all(out): continue
            p = []
            for i, a in enumerate(f):
                b = f[(i + 1) % len(f)]
                if not out[i]: p.append(a)
                if out[i] != out[(i + 1) % len(f)]: p.append(edge(a, b))
            if len(p) > 2: keep.append(p)
        F = tris(keep); P = np.concatenate([s.V, np.array(V).reshape(-1, 3)]); Q = np.concatenate([s.K, np.array(K).reshape(-1, s.K.shape[1])]); _, first, inv = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_index=True, return_inverse=True); F = first[inv.ravel()][F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; s.V, s.F, u = sub_faces(P, F, np.ones(len(F), bool)); s.K = Q[u]; return s
    def push(s, off): n = vn(s.V, s.F); off = off(s.V) if callable(off) else off; s.V = s.V + n * np.reshape(np.broadcast_to(off, (len(s.V),)), (-1, 1)); return s
    def smooth(s, it, w=.5, hold=True): b = np.zeros(len(s.V), bool); [b.__setitem__(l, True) for l in borders(s.F)] if hold else None; s.V = relax(s.V, s.F, it, w, b); return s
    def folds(s, fn): n = vn(s.V, s.F); s.V = s.V + n * fn(s.V)[:, None]; return s
    def clear(s, gap=.004):
        """never let the body poke through"""
        for i, v in enumerate(s.V):
            h = s.B.T.find_nearest(Vector(v)); p, n = np.array(h[0]), np.array(h[1]); d = (v - p) @ n
            if d < gap and np.linalg.norm(v - p) < .06: s.V[i] = v + n * (gap - d)
        return s
    def rim(s, depth=.012, thick=.003):
        """fold the open edges inwards so the cloth has thickness"""
        n = vn(s.V, s.F); V, F, K = [s.V], [tuple(int(i) for i in f) for f in s.F], [s.K]; b = len(s.V); M, d = nb(s.F, len(s.V)); av = M @ s.V / np.maximum(d, 1)[:, None]; tri = np.asarray(s.F).shape[1] == 3
        for L in borders(s.F):
            L = np.array(L); m = len(L)
            if m < 5: continue
            P = s.V[L]; T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T = sum(np.roll(T, k, 0) for k in (-2, -1, 0, 1, 2)); N = n[L]; N = nrm(sum(np.roll(N, k, 0) for k in (-1, 0, 1))); inn = nrm(np.cross(nrm(T), N)); sg = np.sign(((av[L] - P) * inn).sum(1).sum()) or 1; inn = inn * sg; a = P - N * thick; c = a + inn * depth - N * thick * .5; V += [a, c]; K += [s.K[L], s.K[L]]; Q = []
            for i in range(m): j = (i + 1) % m; Q += [(int(L[j]), int(L[i]), b + i, b + j), (b + j, b + i, b + m + i, b + m + j)]
            F += tris(Q).tolist() if tri else Q; b += 2 * m
        s.V, s.K = np.concatenate(V), np.concatenate(K); s.F = np.array(F); return s
    def part(s, col, slot, kind="cloth", ink=1., C=None): p = Part(s.V, s.F, col if C is None else C, slot, kind, None, None, ink); p.K = s.K; p.bn = s.bn; return p
def skin(B, pick, col, lv=0, slot="skin"):
    c = Cloth.__new__(Cloth); K = np.stack([B.W[b] for b in sorted(B.W)], 1)[:NB]; m = pick(B.V, B.W)[:NB]; c.V, c.F, u = sub_faces(B.V[:NB], BODY, m[BODY].all(1)); c.K = K[u]; c.B = B; c.bn = sorted(B.W); return c
