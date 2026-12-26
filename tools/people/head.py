"""The cartoon head: one sculpt with many sliders. Origin = middle of the skull at eye height; metres; the face looks along +Z."""
import numpy as np, math
from sdf import *
DEF = dict(ex=.0465, ey=-.004, ez=.066, R=.0315, a=1.02, bu=.80, bl=.70, tilt=.10, sq=2.3,          # eyes: position, radius, opening (half width, up, down, in radii), outer corner up
           cran=1., jaw=.066, jawy=-.088, jawr=.03, chin=.024, chiny=-.126, chinz=.060, cheek=.040, cheeky=-.052, face=.087,
           nose=1., nosew=1., noseup=0., ear=1., mw=.029, my=-.0865, smile=.006, lipu=.0058, lipl=.0078, neck=.050, neckz=-.022, brow=.0)
def eye_open(P, q):
    """how far outside the eye opening a point is (negative: inside); q in eye radii, looking from the front, x outwards"""
    x = q[..., 0] / P["a"]; y = q[..., 1] - P["tilt"] * q[..., 0]; w = np.clip(1 - np.abs(x + .06 * (1 - x * x)) ** P["sq"], 0, None) ** .62
    return np.maximum(y - P["bu"] * w, -P["bl"] * w - y)
def head_fn(P, lids=True, eyes=True):
    P = {**DEF, **P}; ec = np.array([P["ex"], P["ey"], P["ez"]], f4); R = P["R"]
    def fn(p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); c = P["cran"]
        d = ell(q, (0, .040, -.014), (.1115 * c, .117 * c, .121 * c)); d = U(d, ell(q, (0, .045, .030), (.088, .072, .082)), .05)                          # skull, forehead
        d = U(d, ell(q, (0, -.046, .014), (P["face"], .092, .086)), .05); d = U(d, sph(q, (.047, P["cheeky"], .052), P["cheek"]), .045)                      # face, cheeks
        d = U(d, ell(q, (P["jaw"], P["jawy"], .004), (.028, P["jawr"], .036)), .045); d = U(d, ell(q, (0, P["chiny"], P["chinz"]), (P["chin"] * 1.25, P["chin"], P["chin"] * .95)), .04)      # jaw, chin
        d = U(d, ell(q, (0, P["my"] + .002, .079), (.036, .026, .021)), .03)                                                                               # muzzle under the lips
        n = P["nose"]; ny = P["noseup"]; d = U(d, cone(q, (0, .004, .088), (0, -.036 + ny, .104 + .008 * n), .0085, .0105 * n), .022); d = U(d, ell(q, (0, -.0445 + ny, .1085 + .010 * n), (.0135 * n * P["nosew"], .0125 * n, .013 * n)), .012); d = U(d, ell(q, (.0118 * n * P["nosew"], -.0485 + ny, .1035 + .006 * n), (.0078 * n, .0078 * n, .0095 * n)), .008)
        d = sub(d, ell(q, (.0066 * n * P["nosew"], -.0575 + ny, .1085 + .006 * n), (.0036 * n, .0045 * n, .0052 * n)), .004)                                                     # nostrils
        # ear: a soft dish with a rolled rim
        e = P["ear"]; E = rotm(0, -.38, 0) @ rotm(-.16, 0, 0); o = np.array([.110, -.012, -.020], f4); r = (q - o) @ E.astype(f4); s = np.array([1, 1, 1], f4) / e; r = r * s
        rim = np.sqrt((np.sqrt((r[..., 2] / .74) ** 2 + ((r[..., 1] - .004) / (1.18 + .10 * np.sign(r[..., 1]))) ** 2 + 1e-9) - .0205) ** 2 + (r[..., 0] - .010) ** 2) - .0052; body = ell(r, (.004, -.001, 0), (.0085, .0275, .0175)); body = sub(body, ell(r, (.0165, .003, .0015), (.0095, .017, .0105)), .006); lobe = ell(r, (.007, -.0265, .005), (.0055, .0085, .0075)); d = U(d, U(U(body, rim, .007), lobe, .008) * e, .010)
        d = U(d, cone(q, (0, -.075, P["neckz"]), (0, -.21, P["neckz"] - .010), P["neck"], P["neck"] * 1.04), .035); d = U(d, cone(q, (.022, -.176, P["neckz"] - .012), (.100, -.222, P["neckz"] - .012), .036, .040), .030); d = U(d, ell(q, (0, -.262, .004), (.105, .070, .060)), .045)                                          # neck
        if eyes:
            v = (q - ec) / R; l = np.sqrt((v ** 2).sum(-1)); A = eye_open(P, v)
            d = U(d, (l - 1.30) * R, .012) if P["brow"] else d
            if lids: shell = np.maximum(l - 1.115, .99 - l) * R; lid = np.where(v[..., 2] > -.2, shell, 1.); d = U(d, lid, .010)
            hole = np.maximum(np.maximum(A * R * .8, (l - 2.2) * R), -v[..., 2] * R); d = sub(d, hole, .0022); ball = (l - .99) * R; d = np.maximum(d, -np.where(v[..., 2] > .0, ball, 1.))
        return d
    return fn, P
def eyelid_curve(P, up=True, n=22, lo=-.985, hi=.985, r=1.115):
    """points along the edge of a lid, inner corner to outer corner, on the right side (x > 0)"""
    x = np.linspace(lo, hi, n); xx = x * P["a"]; w = np.clip(1 - np.abs(x + .06 * (1 - x * x)) ** P["sq"], 0, None) ** .62; y = (P["bu"] if up else -P["bl"]) * w + P["tilt"] * xx; z = np.sqrt(np.clip(r * r - xx * xx - y * y, .02, None)); return np.stack([xx, y, z], 1) * P["R"] + np.array([P["ex"], P["ey"], P["ez"]])
def tube(pts, rad, n=6, sq=1., up=None, cap=True):
    """a tapering tube along points; rad = radius per point; sq flattens it"""
    pts = np.asarray(pts, float); m = len(pts); rad = np.broadcast_to(np.asarray(rad, float), (m,)); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; V, F = [], []
    N = np.array(up if up is not None else (0, 0, 1.), float)
    for i in range(m):
        N = (up[i] if up is not None and np.ndim(up) == 2 else N); N = N - T[i] * (N @ T[i]); N /= np.linalg.norm(N) + 1e-12; B = np.cross(T[i], N)
        for k in range(n): a = k / n * 2 * math.pi; V.append(pts[i] + (B * math.cos(a) + N * math.sin(a) * sq) * rad[i])
    for i in range(m - 1):
        for k in range(n): F.append([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k])
    if cap: F.append(list(range(n))[::-1]); F.append([(m - 1) * n + k for k in range(n)])
    return np.array(V), F
def mirror(V, F): W = V.copy(); W[:, 0] *= -1; return W, [f[::-1] for f in F]
def brow(fn, P, inner=(.020, .043), peak=(.050, .055), outer=(.078, .041), th=.0062, lift=.0022, n=12):
    """an eyebrow lying on the forehead"""
    t = np.linspace(0, 1, n); a, b, c = map(np.array, (inner, peak, outer)); b2 = 2 * b - (a + c) / 2; xy = np.stack([(1 - t) ** 2 * a[k] + 2 * t * (1 - t) * b2[k] + t * t * c[k] for k in (0, 1)], 1); w = th * np.interp(t, [0, .12, .45, .8, 1], [.55, .95, 1., .62, .10]); dx = np.gradient(xy, axis=0); nr = np.stack([-dx[:, 1], dx[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1, keepdims=True); V, F = [], []
    rows = [(-1., 0.), (-.75, .8), (0, 1.), (.75, .8), (1., 0.)]
    for u, h in rows: q = drop(fn, xy + nr * (w * u)[:, None]); V.append(q + np.stack([q[:, 0] * 3, 0 * t, 0 * t + 1], 1) * ((h * lift + .0004) * np.interp(t, [0, .1, .8, 1], [.6, 1, 1, .3]))[:, None])
    V = np.concatenate(V); r = len(rows)
    for j in range(r - 1):
        for i in range(n - 1): F.append([j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i])
    return V, F
def lips(fn, P, n=25, bow=.0022, full=1.):
    """upper and lower lip as two soft ribbons on the face, meeting in the mouth line. returns {name: (V, F)}"""
    w, y0, sm = P["mw"], P["my"], P["smile"]; x = np.linspace(-1, 1, n); X = x * w; line = y0 + sm * np.abs(x) ** 2.2 - .0008 * np.cos(x * 3.1); taper = np.clip(1 - np.abs(x) ** 2.6, 0, None) ** .7; out = {}
    up = line + (P["lipu"] * taper + bow * np.exp(-((np.abs(x) - .27) / .16) ** 2) - bow * .5 * np.exp(-(x / .11) ** 2)); lo = line - P["lipl"] * np.clip(1 - np.abs(x * 1.06) ** 2.2, 0, None) ** .8
    for name, edge, bulge in (("lipU", up, .0034), ("lipL", lo, .0044)):
        rows = [(1.06, -.0006), (.92, .55), (.62, 1.), (.3, .86), (.06, .25), (0, -.25)]; V, F = [], []
        for u, h in rows: y = line + (edge - line) * u; q = drop(fn, np.stack([X, y], 1)); q[:, 2] += h * bulge * full * (taper * .85 + .15) + .0003; V.append(q)
        V = np.concatenate(V)
        for j in range(len(rows) - 1):
            for i in range(n - 1): a = [j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i]; F.append(a[::-1] if name == "lipU" else a)
        out[name] = (V, F)
    q = drop(fn, np.stack([X * .985, line], 1)); q[:, 2] += .0008; up2 = q + [0, .0011, 0]; lo2 = q - [0, .0011, 0]; V = np.concatenate([up2, lo2]); out["line"] = (V, [[i, i + n, i + n + 1, i + 1] for i in range(n - 1)]); return out
