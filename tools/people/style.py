"""From an anatomically correct human to a cute one: proportions, big eyes, small nose, soft face."""
from human import *
@functools.lru_cache(None)
def ge_weights():
    w = json.load(open(D + "rigs/standard/weights.game_engine.json")); w = w.get("weights", w); out = {}
    for b, L in w.items():
        a = np.zeros(NV); out[b] = a
        if len(L): L = np.array(L, float).reshape(-1, 2); a[L[:, 0].astype(int)] = L[:, 1]
    return out
def blob(V, c, r0, r1, sq=(1, 1, 1)):
    d = np.sqrt((((V - c) / np.asarray(sq)) ** 2).sum(1)); return 1 - sst(r0, r1, d)
def headw():
    """1 inside the head, soft through the neck; helpers of the head (eyes, lashes, teeth, hair) count as head"""
    W = ge_weights(); h = W["head"].copy(); h[NB:] = 0
    for g in ("helper-l-eye", "helper-r-eye", "helper-l-eyelashes-1", "helper-l-eyelashes-2", "helper-r-eyelashes-1", "helper-r-eyelashes-2", "helper-lower-teeth", "helper-upper-teeth", "helper-tongue", "helper-hair", "joint-head", "joint-head-2", "joint-jaw", "joint-l-eye", "joint-r-eye", "joint-mouth", "joint-l-upperlid", "joint-r-upperlid", "joint-l-lowerlid", "joint-r-lowerlid", "joint-l-eye-target", "joint-r-eye-target"): h[VG[g]] = 1
    return h
def cute(V, head=1.42, eye=1.42, eye_out=.0035, eye_up=0., eye_in=.004, nose=.74, mouth=.94, cran=1.05, legs=.93, arm=.97, hand=1.12, foot=1.1, neck=.96, chin=.0, slant=.0, open_=0.):
    """V in metres, feet at 0"""
    V = V.copy(); W = ge_weights(); hw = headw(); side = lambda s: ("l", "r")[s < 0]
    # legs shorter, body drops with them
    hip = joint(V, "l-upper-leg")[1]; y = V[:, 1]; V[:, 1] = np.where(y < hip, y * legs, y - hip * (1 - legs))
    # hands and feet a little bigger
    for s in (1, -1):
        L = side(s); wr = joint(V, f"{L}-hand"); w = sum(W[b] for b in W if b.endswith("_" + L) and b.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")); w[NB:] = 0
        for g in VG:
            if g.startswith(f"joint-{L}-finger") or g.startswith(f"joint-{L}-hand"): w[VG[g]] = 1
        V += (np.clip(w, 0, 1) * (hand - 1))[:, None] * (V - wr)
        an = joint(V, f"{L}-ankle"); w = W[f"foot_{L}"] + W[f"ball_{L}"]; w[NB:] = 0
        for g in VG:
            if g.startswith(f"joint-{L}-toe") or g.startswith(f"joint-{L}-foot"): w[VG[g]] = 1
        q = V - an; q[:, 1] = 0; V += (np.clip(w, 0, 1) * (foot - 1))[:, None] * q
    # neck slimmer, head bigger
    nj, hj = joint(V, "neck"), joint(V, "head"); nw = W["neck_01"].copy(); q = V - nj; q[:, 1] = 0; V += (nw * (neck - 1))[:, None] * q
    piv = hj + np.array([0, -.015, -.01]); V += (hw * (head - 1))[:, None] * (V - piv)
    # skull: more room above the brows
    top = V[:NB, 1].max(); brow = joint(V, "l-eye")[1]; k = hw * sst(brow, top, V[:, 1]); c = np.array([0, brow, joint(V, "head")[2]]); V += (k * (cran - 1))[:, None] * (V - c) * np.array([1, 1.3, 1])
    # eyes: everything around the eyeball grows with it, so the lids keep hugging it
    E = {s: joint(V, side(s) + "-eye") for s in (1, -1)}; r = np.linalg.norm(V[VG["helper-l-eye"]] - E[1], axis=1).max(); dV = np.zeros_like(V)
    for s in (1, -1):
        c = E[s]; own = hw * blob(V, c, r * 1.55, r * 3.6, (1.1, 1., 1.3)) * sst(-r * .9, r * .5, V[:, 0] * s); g = VG[f"helper-{side(s)}-eye"]; own[g] = 1
        for n in ("1", "2"): own[VG[f"helper-{side(s)}-eyelashes-{n}"]] = 1
        q = V - c; dV += (own * (eye - 1))[:, None] * q + own[:, None] * np.array([s * eye_out, eye_up, -eye_in])
        if slant: dV[:, 1] += own * q[:, 0] * s * slant
        if open_: dV[:, 1] += own * q[:, 1] * open_ * (1 - blob(V, c, 0, r * .2)) * (np.arange(NV) < NB)
    V += dV
    # nose and mouth
    tip = V[np.argmax(np.where((np.abs(V[:, 0]) < .004) & (np.arange(NV) < NB) & (hw > .9) & (V[:, 1] < E[1][1]) & (V[:, 1] > E[1][1] - .09), V[:, 2], -9))]; c = tip + np.array([0, .004, -.022]); w = hw * blob(V, c, .012, .05, (1.05, 1.25, 1.)); q = V - c; V += w[:, None] * q * (np.array([nose, nose * .9 + .1, nose]) - 1)
    m = joint(V, "mouth"); w = hw * blob(V, m + [0, 0, .02], .02, .06, (1.2, .8, 1)); V += w[:, None] * (V - m) * np.array([mouth - 1, 0, 0])
    if chin: V[:, 1] += hw * sst(m[1] - .01, m[1] - .06, V[:, 1]) * chin
    return V
