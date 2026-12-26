import numpy as np
from body import BONES
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
PAR = {}
for n, p, _ in BONES:
    PAR[n] = p
    if n.endswith("L"): PAR[n[:-1] + "R"] = (p[:-1] + "R") if p and p.endswith("L") else p
def between(a, b):
    """the smallest turn that takes direction a to direction b"""
    a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c + 1e-9)
def aim(J, want):
    """want: {bone: (child, direction in body space, extra twist round the bone)} -> local turns"""
    G, P = {}, {}
    def g(n):
        if n is None: return np.eye(3)
        if n in G: return G[n]
        up = g(PAR.get(n))
        if n in want:
            ch, d, tw = want[n]; r = J[ch] - J[n]; R = between(up @ r, d) @ up; u = np.asarray(d, float) / np.linalg.norm(d); c, s = np.cos(tw), np.sin(tw); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); R = (np.eye(3) + s * K + (1 - c) * K @ K) @ R; G[n] = R; P[n] = up.T @ R
        else: G[n] = up
        return G[n]
    for n in J: g(n)
    return P
def turn(ax, t): u = np.asarray(ax, float) / np.linalg.norm(ax); c, s = np.cos(t), np.sin(t); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def world(J, P, n):
    R = np.eye(3); L = []
    while n: L.append(n); n = PAR.get(n)
    for b in L[::-1]: R = R @ P.get(b, np.eye(3))
    return R
def arm(J, H, P, S, up, fore, hand=None, thumb=(0, 0, 1), curl=.45, spread=0., thumbin=.25, fist=0.):
    """aim one arm: directions of upper arm, forearm and hand in body space, and where the thumb points"""
    s = 1 if S == "L" else -1; m = np.array([s, 1, 1.]); hand = fore if hand is None else hand; par = world(J, P, "chest"); up, fore, hand, thumb = (par @ np.asarray(v, float) for v in (up, fore, hand, thumb))
    R0 = between(world(J, P, "clav" + S) @ (J["fore" + S] - J["arm" + S]), up) @ world(J, P, "clav" + S); P["arm" + S] = world(J, P, "clav" + S).T @ R0
    d0 = H["d"] * m; t0 = H["thumb"] * m; hd = np.asarray(hand) / np.linalg.norm(hand); th = np.asarray(thumb, float); th = th - hd * (th @ hd); th /= np.linalg.norm(th); A = np.stack([d0, t0, np.cross(d0, t0)], 1); C = np.stack([hd, th, np.cross(hd, th)], 1); RH = C @ np.linalg.inv(A)      # where the hand has to end up
    R1 = between(R0 @ (J["hand" + S] - J["fore" + S]), fore) @ R0; f = np.asarray(fore) / np.linalg.norm(fore); rel = RH @ R1.T; tw = 2 * np.arctan2(np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]) @ f / 2, 1 + np.trace(rel)) * 1.; tw = (tw + np.pi) % (2 * np.pi) - np.pi; R1 = turn(f, np.clip(tw * .6, -1.3, 1.3)) @ R1; P["fore" + S] = R0.T @ R1; P["hand" + S] = R1.T @ RH
    ax = np.cross(H["d"], H["palm"]) * np.array([1, s, s]); 
    P["fing" + S] = turn(ax, curl + fist); P["fing2" + S] = turn(ax, curl * 1.3 + fist * 1.25); P["thumb" + S] = turn(H["d"] * m, s * thumbin); P["thumb2" + S] = turn(ax, .2 + fist * .5); return P
def leg(J, P, S, thigh, shin, foot=0.):
    s = 1 if S == "L" else -1; Rp = world(J, P, "hips"); R0 = between(Rp @ (J["shin" + S] - J["thigh" + S]), thigh) @ Rp; P["thigh" + S] = Rp.T @ R0; R1 = between(R0 @ (J["foot" + S] - J["shin" + S]), shin) @ R0; P["shin" + S] = R0.T @ R1; P["foot" + S] = R1.T @ ry(s * foot); return P
def stand(J, H, wave=False):
    P = dict(hips=rz(.045) @ ry(.06), spine=rz(-.05), chest=rz(-.035) @ rx(-.03) @ ry(-.05), neck=rx(.05), head=rz(.05) @ ry(.06)); arm(J, H, P, "L", (.20, -1, -.02), (.10, -1, .16), (.06, -1, .10), (-.42, 0, 1), .30, thumbin=.55)
    if wave: arm(J, H, P, "R", (-.62, -.72, .25), (-.30, .95, .30), (-.12, 1, .08), (.95, .1, .3), .10, thumbin=-.2)
    else: arm(J, H, P, "R", (-.21, -1, -.03), (-.10, -1, .18), (-.05, -1, .12), (.42, 0, 1), .34, thumbin=.55)
    leg(J, P, "L", (.05, -1, .03), (.045, -1, -.03), .10); leg(J, P, "R", (-.13, -1, .05), (-.10, -1, -.06), .02); return P
def mats(J, pose, root=(0, 0, 0)):
    G = {}
    def g(n):
        if n in G: return G[n]
        R = pose.get(n, np.eye(3)); p = PAR.get(n)
        if p is None: G[n] = (R, J[n] + np.array(root))
        else: Rp, tp = g(p); G[n] = (Rp @ R, tp + Rp @ (J[n] - J[p]))
        return G[n]
    for n in J: g(n)
    return G
def apply(parts, J, pose, root=(0, 0, 0)):
    G = mats(J, pose, root); out = []
    for p in parts:
        K, bn = (p.K, p.bn) if hasattr(p, "K") else (np.ones((len(p.V), 1)), ["head"]); w = K.sum(1, keepdims=True); K = K / np.maximum(w, 1e-6); V, N = np.zeros_like(p.V), np.zeros_like(p.V)
        for i, b in enumerate(bn):
            R, t = G.get(b, G["head"]); V += K[:, i:i + 1] * ((p.V - J.get(b, J["head"])) @ R.T + t); N += K[:, i:i + 1] * (p.N @ R.T)
        import copy; q = copy.copy(p); q.V = V; q.N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9); out.append(q)
    return out
