"""shared set-up for full figures in the soft style"""
import bpy, sys, time, copy, json, os, pickle, hashlib
from locks import *; from extras import *; import lab2out, pose, ao
HS = 1.42
BIG = {**TOONB, "hips": (.88, .96), "spine": (.82, .95), "chest": (.86, .97), "clav": (.93, .98), "arm": (.82, 1.03), "fore": (.76, 1.04), "hand": (.86, .90), "thumb": (.86, 1.04), "thumb2": (.84, 1.04), "fing": (.82, 1.02), "fing2": (.80, 1.02), "thigh": (.80, .99), "shin": (.78, .97)}      # his own build: taller and broader
def head_pos(B, hs=HS, ny=.056): return B.J["neck"] + np.array([0, .118 * hs + ny, .027 * hs])
def jag_head(tex=1024):
    f = "jag_head.pkl"; k = hashlib.md5((open("clay.py").read() + open("locks.py").read() + open("strokes.py").read() + str(tex)).encode()).hexdigest()
    if os.path.exists(f):
        q = pickle.load(open(f, "rb"))
        if q[0] == k: return q[1:]
    C, G, P, T = soft_head(JAG, tex, 7000); R = big_curls(C, G, JAG); pickle.dump((k, G, P, R, T), open(f, "wb")); return G, P, R, T
def place(P, H, hs=HS):
    out = []
    for p in P: q = copy.copy(p); q.V = p.V * hs + H; out.append(q)
    return out
def tinted(P, tint):
    out = []
    for p in orient(P):
        q = copy.copy(p)
        if getattr(q, "slotv", None) is not None: T_ = np.stack([hexc(tint.get(s, "#ffffff")) for s in q.names]); q.C = q.C * T_[q.slotv]; q.slot = ""; q.slotv = None
        elif q.slot in tint: q.C = q.C * hexc(tint[q.slot]); q.slot = ""
        out.append(q)
    return out
COL = dict(bandhgala=("#7d1526", "#e2b04a", "#f3efe7"), tee=("#e9e7e1", "#26262e", "#ffffff"), polo=("#2f3b59", "#f0a04b", "#ffffff"), suit=("#2b2b38", "#17161d", "#f2b9b8"), hoodie=("#c8321f", "#c39a6b", "#17383d"), kurta=("#f2b84b", "#b52f46", "#ffffff"), jersey=("#d43c55", "#ffffff", "#ffffff"), campus=("#5e2230", "#ffffff", "#ffffff"), rider=("#26252c", "#d3283a", "#ffffff"), denim=("#4a74ad", "#ffffff", "#f1efe9"), varsity=("#8f1f33", "#20202a", "#f1e6cf"), puffer=("#ef7d2f", "#23242c", "#ffffff"), beach=("#1fa3a0", "#ffffff", "#ffffff"), sherwani=("#f0e4c8", "#c9973a", "#ffffff"), veshti=("#f4f2ec", "#ffffff", "#ffffff"))
SKH = "#995f45"

def orient(P):
    """closed pieces must look outwards"""
    for p in P:
        if getattr(p, "oriented", False) or p.kind == "eye": continue
        E = {}; ok = True
        for q in p.F:
            for i in range(len(q)): a, b = q[i], q[(i + 1) % len(q)]; E[(a, b)] = E.get((a, b), 0) + 1
        op = sum(1 for e in E if (e[1], e[0]) not in E)
        if op == 0 and len(p.F) > 5:
            c = p.V.mean(0); v = 0.
            for q in p.F:
                for k in range(1, len(q) - 1): v += np.dot(p.V[q[0]] - c, np.cross(p.V[q[k]] - c, p.V[q[k + 1]] - c))
            if v < 0: p.F = [tuple(q[::-1]) for q in p.F]; p.N = vnormals(p.V, p.F)
        p.oriented = True
    return P
