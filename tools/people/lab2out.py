import numpy as np, json, struct
LAB = "/tmp/"
def rows(p):
    n = len(p.V); ao = getattr(p, "AO", None); uv = getattr(p, "uv", None); T = getattr(p, "T", None); z = getattr(p, "along", None); w = getattr(p, "seed", None); from toon import KIND
    return p.V, p.N, p.C, np.stack([np.full(n, KIND[p.kind] / 255.), np.ones(n) if ao is None else ao, np.zeros(n) if z is None else z, np.zeros(n) if w is None else w], 1), (np.repeat([[0, 1., 0]], n, 0) if T is None else T), (np.full((n, 2), -1.) if uv is None else uv)
def write(parts, tint=None, tex=None, floor=0., name="lab2"):
    """tex: list of size x size x 4 uint8 pictures"""
    from toon import hexc
    A, X, b = [[] for _ in range(6)], [], 0
    for p in parts:
        r = list(rows(p)); r[2] = r[2] * (hexc(tint[p.slot]) if tint and p.slot in tint else 1.); [a.append(q) for a, q in zip(A, r)]
        for f in p.F:
            for k in range(1, len(f) - 1): X.append((f[0] + b, f[k] + b, f[k + 1] + b))
        b += len(p.V)
    A = [np.concatenate(a).astype(np.float32) for a in A]; X = np.array(X, np.uint32); S = tex[0].shape[0] if tex else 0; h = json.dumps(dict(v=len(A[0]), i=X.size, floor=floor, layers=len(tex or []), tex=S)).encode(); h += b" " * (-len(h) % 4); open(LAB + name + ".bin", "wb").write(struct.pack("<I", len(h)) + h + b"".join(a.tobytes() for a in A) + X.tobytes()); open(LAB + name + ".tex", "wb").write(b"".join(t.tobytes() for t in tex) if tex else b""); print("lab2:", len(A[0]), "verts", X.size // 3, "tris")
