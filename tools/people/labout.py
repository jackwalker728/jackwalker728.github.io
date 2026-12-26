import numpy as np, json, struct
def write(parts, tint=None, path="/tmp/lab.bin", floor=0.):
    from toon import KIND, hexc
    V, N, C, K, I_, X, b = [], [], [], [], [], [], 0
    for p in parts:
        t = hexc(tint[p.slot]) if tint and p.slot in tint else np.ones(3); V.append(p.V); N.append(p.N); C.append(p.C * t); K.append(np.full(len(p.V), KIND[p.kind], float)); I_.append(np.full(len(p.V), p.ink, float))
        for f in p.F:
            for k in range(1, len(f) - 1): X.append((f[0] + b, f[k] + b, f[k + 1] + b))
        b += len(p.V)
    V, N, C, K, I_ = map(np.concatenate, (V, N, C, K, I_)); X = np.array(X, np.uint32); h = json.dumps(dict(v=len(V), i=X.size, floor=floor)).encode(); h += b" " * (-(len(h)) % 4)
    open(path, "wb").write(struct.pack("<I", len(h)) + h + b"".join(np.asarray(a, np.float32).tobytes() for a in (V, N, C, K, I_)) + X.tobytes()); print("lab:", len(V), "verts", X.size // 3, "tris")
