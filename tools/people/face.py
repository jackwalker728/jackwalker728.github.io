"""Face lab: MakeHuman's head shaped into the painted comic look, plus eyes, lashes and brows."""
from style import *
from eyes import eyeball
from head import tube, mirror
import math, bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
V0, VT, FA, FT, FG, GI = base(); BODY = FA[FG == GI["body"]]
def shape(V, head=1.2, eye=1.18, eye_in=.35, eye_out=.0015, eye_up=0., legs=.965, hand=1.06, foot=1.05, neck=1., lash=0., soft=2, cran=1.02, nosek=None, crease=0.):
    """V in metres. gentle version of cute(): head bigger, eyes a bit bigger with the lids still hugging them"""
    V = V.copy(); W = ge_weights(); hw = headw(); side = lambda s: ("l", "r")[s < 0]; hip = joint(V, "l-upper-leg")[1]; y = V[:, 1]; V[:, 1] = np.where(y < hip, y * legs, y - hip * (1 - legs))
    for s in (1, -1):
        L = side(s); wr = joint(V, f"{L}-hand"); w = sum(W[b] for b in W if b.endswith("_" + L) and b.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")); w[NB:] = 0
        for g in VG:
            if g.startswith(f"joint-{L}-finger") or g.startswith(f"joint-{L}-hand"): w[VG[g]] = 1
        V += (np.clip(w, 0, 1) * (hand - 1))[:, None] * (V - wr); an = joint(V, f"{L}-ankle"); w = W[f"foot_{L}"] + W[f"ball_{L}"]; w[NB:] = 0
        for g in VG:
            if g.startswith(f"joint-{L}-toe") or g.startswith(f"joint-{L}-foot"): w[VG[g]] = 1
        q = V - an; q[:, 1] = 0; V += (np.clip(w, 0, 1) * (foot - 1))[:, None] * q
    nj, hj = joint(V, "neck"), joint(V, "head"); q = V - nj; q[:, 1] = 0; V += (W["neck_01"] * (neck - 1))[:, None] * q; piv = hj + np.array([0, -.02, -.01]); V += (hw * (head - 1))[:, None] * (V - piv)
    top = V[:NB, 1].max(); by = joint(V, "l-eye")[1]; k = hw * sst(by, top, V[:, 1]); c = np.array([0, by, joint(V, "head")[2]]); V += (k * (cran - 1))[:, None] * (V - c) * np.array([1, 1.4, 1.])
    dV = np.zeros_like(V)
    for s in (1, -1):
        L = side(s); G = V[VG[f"helper-{L}-eye"]]; c = (G.max(0) + G.min(0)) / 2; r = (G[:, 0].max() - G[:, 0].min()) / 2; own = hw * blob(V, c + [0, 0, r * .5], r * 1.05, r * 2.6, (1.25, 1., 1.2)) * sst(-r * 1.6, -r * .3, V[:, 0] * s); own[VG[f"helper-{L}-eye"]] = 1
        for n in ("1", "2"): own[VG[f"helper-{L}-eyelashes-{n}"]] = 1
        dV += (own * (eye - 1))[:, None] * (V - c) + own[:, None] * np.array([s * eye_out, eye_up, -(eye - 1) * r * eye_in])
    V += dV; return V
def feet0(V): V = V.copy(); V[:, 1] -= V[:NB, 1].min(); return V
def eye_of(V, L): G = V[VG[f"helper-{L}-eye"]]; return (G.max(0) + G.min(0)) / 2, (G[:, 0].max() - G[:, 0].min()) / 2
def tree(V, F=BODY): return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(map(int, f)) for f in F])
def front(T, x, y, z=1.): h = T.ray_cast(Vector((x, y, z)), Vector((0, 0, -1))); return np.array(h[0]) if h[0] is not None else None
