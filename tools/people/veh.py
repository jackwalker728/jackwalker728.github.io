"""Vehicles: soft hard-surface shapes. Side views are drawn as outlines, given a width and rounded edges, then meshed and reduced in Blender.
Units: metres (x 1.5 in the game). Front = +Z, wheels stand on y = 0. Slot 1 = the part that takes the paint colour."""
from beast import *
toon.KIND.update(paint=17, lamp=18, tyre=19, screen=20); rig.LO_, rig.HI_ = -2.0, 2.1
from scipy.interpolate import CubicSpline
def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def poly2(u, v, P):
    """signed distance to a closed outline"""
    P = np.asarray(P, f4); n = len(P); d = np.full(u.shape, 1e9, f4); s = np.ones(u.shape, f4)
    for i in range(n):
        a, b = P[i], P[i - 1]; ex, ey = b[0] - a[0], b[1] - a[1]; wx, wy = u - a[0], v - a[1]; t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2); c = np.stack([v >= a[1], v < b[1], ex * wy > ey * wx]); s = np.where(c.all(0) | (~c).all(0), -s, s)
    return s * np.sqrt(d)
def curve(P, n=8, closed=True):
    """round outline through the points"""
    P = np.asarray(P, float); m = len(P); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for t in np.arange(n) / n: out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out)
def fillet(P, r, n=5):
    """an outline with crisp, slightly rounded corners. r = one radius or one per corner"""
    P = np.asarray(P, float); m = len(P); R = np.ones(m) * r; out = []
    for i in range(m):
        a, b, c = P[i - 1], P[i], P[(i + 1) % m]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; th = math.acos(np.clip(u @ v, -1, 1)); 
        if th > 3.05: out.append(b); continue
        d = min(R[i] / math.tan(th / 2), lu * .48, lv * .48); p0, p1 = b + u * d, b + v * d
        for t in np.linspace(0, 1, n): out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1)
    return np.array(out)
def slab(q, P, x0, t, r):
    """outline P (z, y) with thickness: centre x0, half thickness t (numbers or functions of z, y), edge radius r"""
    z, y = q[..., 2], q[..., 1]; X = x0(z, y) if callable(x0) else x0; T = t(z, y) if callable(t) else t; a = poly2(z, y, P) + r; b = np.abs(q[..., 0] - X) - T + r; return (np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r).astype(f4)
def rbox(q, c, h, r, M=None):
    d = q - np.array(c, f4); d = d @ M.astype(f4) if M is not None else d; d = np.abs(d) - np.array(h, f4) + r; return np.sqrt((np.maximum(d, 0) ** 2).sum(-1)) + np.minimum(d.max(-1), 0) - r
def cyl(q, a, b, r, e=.004):
    """rounded cylinder from a to b"""
    a, b = np.array(a, f4), np.array(b, f4); ax = b - a; L = np.linalg.norm(ax); ax = ax / L; w = q - a; h = w @ ax; rr = np.sqrt(np.maximum((w ** 2).sum(-1) - h * h, 0)); u = rr - r + e; v = np.abs(h - L / 2) - L / 2 + e; return np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) + np.minimum(np.maximum(u, v), 0) - e
class Veh(Beast):
    def solid(s, fn, lo, hi, h, tris, col="#ffffff", kind="paint", bone="body", tint=False, mirror=False, keep=None, shell=None, rest=None, ao=(.02, .05, .12), taub=1):
        """fn -> part. shell = distance function of the body it sits on: faces that look inwards are dropped"""
        V, F, N, G = fast_poly(fn, lo, hi, h); V = taubin(V, F, taub) if taub else V; k = np.clip(keep(V), 0, 1) if keep else np.full(len(V), .1)
        if len(F) > tris: V, F, _ = decimate(V, F, np.repeat(k[:, None], 3, 1), tris, k * .72 if keep else None)
        V = np.asarray(V); F = np.array([f if len(f) == 3 else f[:3] for f in F]) if not isinstance(F, np.ndarray) else F; N = gradG(G, V.astype(f4), h * .9)
        if shell is not None: g, d = grad(shell, V.astype(f4), .003); c = (N * g).sum(1); ok = ~((c[F].mean(1) < -.35) & (np.asarray(d)[F].mean(1) < -.004)); F = F[ok]; u = np.unique(F); r = np.full(len(V), -1); r[u] = np.arange(len(u)); V, N, F = V[u], N[u], r[F]
        C = col(V, N) if callable(col) else col; p = Part(V, F, C, "", kind, N); p.AO = .45 + .55 * ao_of(G, V.astype(f4), N.astype(f4), ao); p.T = p.C.copy()
        if tint: p.tint = np.ones(len(V))
        s.add(p, bone)
        if mirror: q = copy.copy(p); q.V = p.V * [-1, 1, 1]; q.N = p.N * [-1, 1, 1]; q.F = [tuple(f[::-1]) for f in p.F]; s.add(q, mirror if isinstance(mirror, str) else bone)
        return p
    def bar(s, P, r, col, kind="metal", bone="body", k=8, mirror=False, smooth=0, **kw):
        P = np.asarray(P, float); r = np.asarray(r, float) * np.ones(len(P))
        if smooth: u = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, smooth); P, r = CubicSpline(u, P)(t), np.interp(t, u, r)
        # closed ends
        d0, d1 = nrm(P[0] - P[1]), nrm(P[-1] - P[-2]); P = np.concatenate([[P[0] + d0 * r[0] * .25], P, [P[-1] + d1 * r[-1] * .25]]); r = np.concatenate([[r[0] * .15], r, [r[-1] * .15]]); p = s.tube(P, r, col, bone, kind, k, **kw)
        if mirror: s.tube(P * [-1, 1, 1], r, col, bone if mirror is True else mirror, kind, k, **kw)
        return p
    def lathe(s, prof, c, axis, col, kind, bone, n=28, cols=None):
        """profile (radius, along) round an axis"""
        a = nrm(axis); e1 = nrm(np.cross(a, [0, 1, 0] if abs(a[1]) < .9 else [1, 0, 0])); e2 = np.cross(a, e1); m = len(prof); V = np.array([np.array(c) + a * h + (e1 * math.cos(j / n * TAU) + e2 * math.sin(j / n * TAU)) * r for r, h in prof for j in range(n)]); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]; p = Part(V, F, col, "", kind)
        if cols is not None: p.C = np.repeat(np.array([hexc(q) for q in cols]), n, 0)
        Vf = p.V[np.array(F)]; fc = Vf.mean(1) - np.array(c); fn_ = np.cross(Vf[:, 2] - Vf[:, 0], Vf[:, 3] - Vf[:, 1])
        if (fn_ * fc).sum() < 0: p.F = [f[::-1] for f in p.F]; p.N = -p.N
        p.oriented = True; p.T = p.C.copy(); s.add(p, bone); return p
    def plate(s, P, x0, t, col, kind="paint", bone="body", tint=False, mirror=False, bev=.006, step=.014, back=True, grid_=.030, cols=None):
        """a panel cut from an outline (z, y): x0(z, y) = how far out its middle lies, t = half thickness, bevelled edge"""
        from scipy.spatial import Delaunay
        P = np.asarray(P, float); x0f = x0 if callable(x0) else (lambda z, y: np.zeros_like(z) + x0); d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); L = np.concatenate([[0], np.cumsum(d)]); n = max(8, int(L[-1] / step)); u = np.arange(n) / n * L[-1]; C = np.concatenate([P, P[:1]]); Q = np.stack([np.interp(u, L, C[:, 0]), np.interp(u, L, C[:, 1])], 1)
        ar = .5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]); Q = Q if ar > 0 else Q[::-1]; tg = nrm(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)); nn = np.stack([tg[:, 1], -tg[:, 0]], 1); In = Q - nn * bev
        lo, hi = Q.min(0), Q.max(0); g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], grid_), np.arange(lo[1], hi[1], grid_), indexing="ij"), -1).reshape(-1, 2) + 1e-4; g = g[poly2(g[:, 0].astype(f4), g[:, 1].astype(f4), Q) < -(bev + grid_ * .45)]; A = np.concatenate([In, g]); T = Delaunay(A).simplices; c = A[T].mean(1); T = T[poly2(c[:, 0].astype(f4), c[:, 1].astype(f4), In) < 1e-5]; a2 = np.cross(np.c_[A[T[:, 1]] - A[T[:, 0]], np.zeros(len(T))], np.c_[A[T[:, 2]] - A[T[:, 0]], np.zeros(len(T))])[:, 2]; T = T[np.abs(a2) > 1e-9]; T = np.where((a2[np.abs(a2) > 1e-9] > 0)[:, None], T, T[:, ::-1])
        def sheet(q, dx): return np.stack([x0f(q[:, 0], q[:, 1]) + dx, q[:, 1], q[:, 0]], 1)
        e = 1e-3; gz, gy = (x0f(A[:, 0] + e, A[:, 1]) - x0f(A[:, 0] - e, A[:, 1])) / (2 * e), (x0f(A[:, 0], A[:, 1] + e) - x0f(A[:, 0], A[:, 1] - e)) / (2 * e); Nf = nrm(np.stack([np.ones(len(A)), -gy, -gz], 1)); side_ = np.stack([np.zeros(n), nn[:, 1], nn[:, 0]], 1); m = len(A)
        V = [sheet(A, t), sheet(In, t), sheet(Q, t - bev), sheet(Q, -t + bev)]; N = [Nf, nrm(Nf[:n] + .35 * side_), nrm(side_ + .25 * Nf[:n]), side_]; F = [tuple(f[::-1]) for f in T]; o = m
        for k in range(2): F += [(o + k * n + i, o + k * n + (i + 1) % n, o + (k + 1) * n + (i + 1) % n, o + (k + 1) * n + i)[::-1] for i in range(n)]
        if back: b = o + 3 * n; V += [sheet(In, -t), sheet(A, -t)]; N += [nrm(-Nf[:n] + .35 * side_), -Nf]; F += [(o + 2 * n + i, o + 2 * n + (i + 1) % n, b + (i + 1) % n, b + i)[::-1] for i in range(n)] + [tuple(int(j) + b + n for j in f) for f in T]
        V, N = np.concatenate(V), np.concatenate(N); f0 = F[0]; fn_ = np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]]); F = F if fn_ @ N[f0[0]] > 0 else [f[::-1] for f in F]; out = None
        for sd in ((1, -1) if mirror else (1,)):
            p = Part(V * [sd, 1, 1], F if sd > 0 else [f[::-1] for f in F], col, "", kind, N * [sd, 1, 1]); p.oriented = True
            if cols: p.C = cols(p.V)
            p.T = p.C.copy(); 
            if tint: p.tint = np.ones(len(V))
            s.add(p, bone if sd > 0 or mirror is True else mirror); out = out or p
        return out
    def surf(s, f, nu, nv, col, kind="paint", bone="body", tint=False, thick=.0, mirror=False):
        """f(u, v) -> xyz, a smooth sheet; thick = second layer inside"""
        V = np.array([f(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]); F = [(i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j) for i in range(nu) for j in range(nv)]; N = vnormals(V, F)
        if thick:
            m = len(V); Vb = V - N * thick; E = [j for j in range(nv + 1)] + [i * (nv + 1) + nv for i in range(1, nu + 1)] + [nu * (nv + 1) + j for j in range(nv - 1, -1, -1)] + [i * (nv + 1) for i in range(nu - 1, 0, -1)]; F = F + [tuple(j + m for j in q[::-1]) for q in F] + [(E[k], E[(k + 1) % len(E)], E[(k + 1) % len(E)] + m, E[k] + m)[::-1] for k in range(len(E))]; V = np.concatenate([V, Vb]); N = np.concatenate([N, -N])
        for sd in ((1, -1) if mirror else (1,)):
            p = Part(V * [sd, 1, 1], F if sd > 0 else [q[::-1] for q in F], col, "", kind, N * [sd, 1, 1]); p.oriented = bool(not thick); p.T = p.C.copy()
            if tint: p.tint = np.ones(len(V))
            s.add(p, bone if sd > 0 or mirror is True else mirror)
        return p
    def ring(s, c, axis, R, r, col, kind, bone, n=36, k=8): a = nrm(axis); e1 = nrm(np.cross(a, [0, 1, 0] if abs(a[1]) < .9 else [1, 0, 0])); e2 = np.cross(a, e1); t = np.arange(n) / n * TAU; V = np.array([np.array(c) + (e1 * math.cos(u) + e2 * math.sin(u)) * (R + r * math.cos(j / k * TAU)) + a * r * math.sin(j / k * TAU) for u in t for j in range(k)]); F = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j) for i in range(n) for j in range(k)]; p = Part(V, F, col, "", kind); p.T = p.C.copy(); s.add(p, bone); return p
    def text(s, t, size, at, M, col, kind, bone, depth=.002):
        cu = bpy.data.curves.new("t", "FONT"); cu.body = t; cu.size = size; cu.extrude = depth; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = 2; o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); V = np.array([v.co[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o); p = Part(V @ np.asarray(M, float).T + np.array(at), F, col, "", kind); p.T = p.C.copy(); p.oriented = True; s.add(p, bone); return p
    def wheel(s, bone, c, R, w, side=0, spokes=5, rim="#c9ccd4", dark="#2a2a30", accent=None, cover=0., split=True, disc=None, caliper=None, rr=.68, dish=.3):
        """side 0: both sides show (bike), +1 / -1: the outer side"""
        c = np.array(c, float); X = np.array([1., 0, 0]); T = [(R * rr, -w * .46), (R * .80, -w * .52), (R * .93, -w * .50), (R * .985, -w * .38), (R, -w * .18), (R, w * .18), (R * .985, w * .38), (R * .93, w * .50), (R * .80, w * .52), (R * rr, w * .46)]; s.lathe(T, c, X, "#1d1c20", "tyre", bone, 36)
        lip = [(R * (rr - .075), -w * .40), (R * (rr + .012), -w * .475), (R * (rr + .012), -w * .43), (R * (rr - .02), -w * .36), (R * (rr - .02), w * .36), (R * (rr + .012), w * .43), (R * (rr + .012), w * .475), (R * (rr - .075), w * .40)]; s.lathe(lip, c, X, accent or rim, "metal", bone, 36)
        for sd in ((1, -1) if side == 0 else (side,)):
            f0 = w * (.40 if side else .22); hub = f0 - w * dish * .55; s.lathe([(R * .16, 0), (R * .165, hub * sd), (R * .13, (hub + w * .05) * sd), (R * .055, (hub + w * .06) * sd), (R * .001, (hub + w * .055) * sd)] if sd > 0 else [(R * .001, (hub + w * .055) * sd), (R * .055, (hub + w * .06) * sd), (R * .13, (hub + w * .05) * sd), (R * .165, hub * sd), (R * .16, 0)], c, X, rim, "metal", bone, 18); s.lathe([(R * .060, (hub + w * .05) * sd), (R * .055, (hub + w * .075) * sd), (R * .001, (hub + w * .080) * sd)], c, X, accent or "#c9252f", "gloss", bone, 14)
            if side: s.lathe([(R * .10, f0 * .10 * sd), (R * (rr - .06), f0 * .10 * sd)], c, X, dark, "flat", bone, 24)
            for i in range(spokes):
                for tw in ((-.13, .13) if split else (0,)):
                    a0 = i / spokes * TAU; ra, rb = R * .13, R * (rr - .045); m = 5; rows = []
                    for k in range(m): t = k / (m - 1); r = ra + (rb - ra) * t; a = a0 + tw * (.35 + 1.25 * t); wd = R * (.050 - .012 * t) * (1.0 if split else 1.9); x1 = (hub + (f0 - hub) * t ** 1.6) * sd; x0 = x1 - w * .16 * sd; u = np.array([0, math.cos(a), math.sin(a)]); v = np.array([0, -math.sin(a), math.cos(a)]); rows.append([c + u * r + v * wd + X * x0, c + u * r + v * wd * .75 + X * x1, c + u * r - v * wd * .75 + X * x1, c + u * r - v * wd + X * x0])
                    V = np.array(rows).reshape(-1, 3); F = [(k * 4 + j, k * 4 + j + 1, (k + 1) * 4 + j + 1, (k + 1) * 4 + j) for k in range(m - 1) for j in range(3)]; F = F if sd > 0 else [q[::-1] for q in F]; p = Part(V, F, rim, "", "metal"); n = p.N; want = X * sd; 
                    if (n @ want).sum() < 0: p = Part(V, [q[::-1] for q in F], rim, "", "metal")
                    p.T = p.C.copy(); p.oriented = True; s.add(p, bone)
    def shade(s, parts=None, n=16, far=.30): ao.bake(s.parts, lambda p: p.kind not in ("lamp", "screen", "glow") and (parts is None or any(p is q for q in parts)), n=n, far=far, low=.42)
V_ALL = {}
def vehicle(f): V_ALL[f.__name__] = f; return f
RED, DK, GR = "#ffffff", "#25252b", "#8b8e98"
@vehicle
def bike():
    """Minnal: my own electric street bike"""
    B = Veh("bike"); R = .318; zf, zr = .690, -.650; B.bone("body", (0, .55, 0)); sa = np.array([0, .945, .435]); ax = nrm([0, .945 - R, .435 - zf]); B.bone("fork", sa, "body"); B.axis["fork"] = np.round(ax, 4).tolist(); B.bone("wheel0", (0, R, zf), "fork"); B.bone("wheel1", (0, R, zr), "body")
    B.wheel("wheel0", (0, R, zf), R, .128, 0, 5, rim="#33333b", accent="#d2222f", split=True, rr=.74); B.wheel("wheel1", (0, R, zr), R, .188, 0, 5, rim="#33333b", accent="#d2222f", split=True, rr=.74)
    for z, b, x, rd in ((zf, "wheel0", .072, .155), (zr, "wheel1", .092, .115)):
        for s in ((1, -1) if b == "wheel0" else (1,)): B.lathe([(rd * .58, -.003), (rd, -.003), (rd, .003), (rd * .58, .003), (rd * .58, -.003)], (x * s, R, z), (1, 0, 0), "#b9bcc4", "metal", b, 30); B.lathe([(rd * .20, -.002), (rd * .60, -.002), (rd * .60, .002), (rd * .20, .002)], (x * s, R, z), (1, 0, 0), "#d2222f", "gloss", b, 5)
    up = lambda t: sa + (np.array([0, R, zf]) - sa) * t
    for s in (1, -1):
        off = np.array([.098 * s, 0, -.022]); B.bar([up(-.04) + off, up(.45) + off], .0275, "#c08a3a", "metal", "fork", 12); B.bar([up(.42) + off, up(.98) + off], [.0235, .0215], "#c7cad1", "metal", "fork", 12); B.bar([up(.88) + off, up(1.02) + off + [0, 0, .012]], [.030, .026], DK, "gloss", "fork", 10); c = np.array([.082 * s, R + .100, zf - .112]); B.solid(lambda q, c=c: rbox(q, c, (.020, .046, .030), .012, rot(0, -.75)), c - .08, c + .08, .006, 160, "#d2222f", "gloss", "fork")
    B.solid(lambda q: smin(rbox(q, up(.02) + [0, .006, -.012], (.118, .013, .034), .010, rot(0, -.36)), rbox(q, up(.27) + [0, 0, -.022], (.118, .015, .034), .010, rot(0, -.36)), .01), (-.16, .70, .30), (.16, 1.0, .62), .008, 420, "#2f3038", "metal", "fork")
    # front mudguard: hugs the wheel
    def guard(zc, rr, a0, a1, w, tip=.45, peak=.0):
        def f(u, v): a = a0 + (a1 - a0) * u; k = abs(2 * u - 1); ww = w * (1 - tip * k ** 3.2); x = (2 * v - 1); r = rr - .026 * x * x - .05 * max(0, abs(x) - .80) + peak * max(0, 1 - 6 * abs(x)); return np.array([x * ww, R + math.sin(a) * r, zc + math.cos(a) * r])
        return f
    B.surf(guard(zf, R + .040, .55, 2.50, .080, .55, .006), 26, 12, RED, "paint", "fork", True, .006)
    for s in (1, -1): B.bar([(.070 * s, R + .235, zf - .245), (.092 * s, R + .16, zf - .13), (.095 * s, R + .02, zf - .02)], [.010, .012, .012], DK, "gloss", "fork", 6)
    # bars, grips, levers, mirrors, instruments
    H = np.array([0, 1.030, .395]); P = [H + [0, .0, .015], H + [.11, .004, .012], H + [.20, .040, -.004], H + [.375, .030, -.070]]; B.bar(P, .0135, "#2c2c33", "metal", "fork", 9, mirror=True, smooth=12)
    for s in (1, -1):
        g0, g1 = H + [.255 * s, .037, -.026], H + [.385 * s, .029, -.074]; B.bar([g0, g1], .0190, "#17171b", "tyre", "fork", 10); B.bar([g1 - (g1 - g0) * .02, g1 + (g1 - g0) * .06], .0215, "#c9252f", "gloss", "fork", 9); B.bar([H + [.235 * s, .036, .004], H + [.300 * s, .030, .034], H + [.390 * s, .018, -.004]], [.008, .0075, .0055], "#c7cad1", "metal", "fork", 6); c = H + [.215 * s, .042, -.006]; B.solid(lambda q, c=c: rbox(q, c, (.026, .017, .020), .009), c - .05, c + .05, .006, 120, "#1f1f24", "flat", "fork")
        m = H + [.330 * s, .150, .030]; B.bar([H + [.225 * s, .050, .006], H + [.265 * s, .110, .040], m + [-.03 * s, -.012, .012]], [.0065, .0060, .0060], "#1f1f24", "gloss", "fork", 6); M = rot(-.10 * s, .10, -.16 * s); B.solid(lambda q, m=m, M=M: rbox(q, m, (.066, .030, .013), .013, M), m - .10, m + .10, .006, 240, "#1f1f24", "gloss", "fork"); q = B.solid(lambda q, m=m, M=M: rbox(q, m + M @ np.array([0, 0, -.0065]), (.058, .024, .009), .008, M), m - .10, m + .10, .006, 100, "#a8c4d8", "metal", "fork")
    c = np.array([0, 1.075, .455]); M = rot(0, -.62); B.solid(lambda q: rbox(q, c, (.078, .044, .010), .010, M), c - .12, c + .12, .007, 160, "#17171b", "gloss", "fork"); B.solid(lambda q: rbox(q, c + M @ np.array([0, 0, -.0075]), (.068, .035, .006), .004, M), c - .12, c + .12, .006, 60, "#3fd8ff", "screen", "fork")
    # head light: a shield with a ring and a bolt
    Lc = np.array([0, .935, .565]); LM = rot(0, .22); sh = curve([(-.092, .070), (0, .088), (.092, .070), (.098, .010), (.050, -.072), (0, -.098), (-.050, -.072), (-.098, .010)], 5)
    def mask(q, g=0., t=.030): r = (q - Lc.astype(f4)) @ LM.astype(f4); a = poly2(r[..., 0], r[..., 1], sh) + .020 - g; b = np.abs(r[..., 2] + .75 * (r[..., 0] ** 2) + .5 * r[..., 1] ** 2) - t + .020; return (np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - .020).astype(f4)
    B.solid(mask, Lc - .16, Lc + .16, .006, 900, RED, "paint", "fork", tint=True); B.solid(lambda q: mask(q - np.array([0, 0, -.034], f4), -.004, .040), Lc - .17, Lc + .16, .007, 500, "#1c1c21", "gloss", "fork"); f = Lc + LM @ np.array([0, -.004, .031]); B.lathe([(.046, -.012), (.046, .006), (.0405, .010), (.036, .004)], f, LM[:, 2], "#1a1a1f", "gloss", "fork", 26); B.ring(f + LM[:, 2] * .006, LM[:, 2], .0360, .0048, "#eaf8ff", "lamp", "fork", 30, 6); B.lathe([(.032, .002), (.020, .010), (.001, .013)], f, LM[:, 2], "#cfe6f4", "gloss", "fork", 20)
    for s in (1, -1): Z = [np.array(p) for p in ((.030, .066, .020), (.074, .050, .010), (.058, .026, .015), (.084, .004, .004))]; B.bar([f + LM @ (p * [s, 1, 1]) for p in Z], [.0050, .0046, .0046, .0030], "#eaf8ff", "lamp", "fork", 5)
    # battery core with cooling fins, frame, motor, swing arm
    core = curve([(.300, .700), (.330, .560), (.250, .385), (.060, .335), (-.130, .360), (-.170, .520), (-.110, .690), (.120, .735)], 5); fin = lambda q: .006 * (.5 + .5 * np.cos(q[..., 1] * TAU / .034)) * sst(.335, .36, q[..., 1]) * sst(.72, .69, q[..., 1]); B.solid(lambda q: (slab(q, core, 0, .128, .030) + fin(q) * (np.abs(q[..., 0]) > .09)).astype(f4), (-.16, .30, -.20), (.16, .78, .36), .0070, 2600, "#4a4c56", "metal")
    B.bar([(.108, .900, .370), (.130, .800, .270), (.138, .700, .020), (.120, .560, -.150), (.108, .455, -.155)], [.022, .021, .020, .021, .024], "#c7cad1", "metal", "body", 8, mirror=True, smooth=14); B.bar([(.108, .845, .385), (.137, .620, .335), (.137, .420, .245), (.128, .335, .060)], [.019, .018, .017, .016], "#c7cad1", "metal", "body", 8, mirror=True, smooth=12)
    for s in (1, -1):
        mc = np.array([.105 * s, .430, -.085]); B.lathe([(.098, -.03 * s), (.100, .030 * s), (.090, .046 * s), (.062, .050 * s), (.058, .044 * s), (.001, .044 * s)], mc, (1, 0, 0), "#2f3038", "metal", "body", 30); B.ring(mc + [.047 * s, 0, 0], (1, 0, 0), .0720, .0042, "#43dcff", "lamp", "body", 30, 5)
    arm = curve([(-.115, .480), (-.125, .385), (-.400, .292), (zr - .040, R - .042), (zr - .058, R + .032), (-.420, .400)], 4); B.plate(arm, lambda z, y: .106 + .014 * sst(-.15, -.45, z), .018, "#b9bcc4", "metal", "body", mirror=True, bev=.010); B.solid(lambda q: rbox(q, (0, .415, -.205), (.10, .040, .035), .02), (-.12, .36, -.26), (.12, .47, -.15), .008, 160, "#b9bcc4", "metal")
    for s in (1, -1): B.lathe([(.030, 0), (.030, .012 * s), (.020, .018 * s), (.001, .018 * s)], (.128 * s, R, zr), (1, 0, 0), "#2c2c33", "metal", "body", 14)
    t = np.linspace(0, 1, 76); a0, a1 = np.array([0, .455, -.215]), np.array([0, .800, -.175]); d = nrm(a1 - a0); e1 = np.array([1., 0, 0]); e2 = np.cross(d, e1); L = np.linalg.norm(a1 - a0); B.tube(a0 + np.outer(.16 * L + t * .60 * L, d) + np.outer(np.cos(t * TAU * 6), e1) * .036 + np.outer(np.sin(t * TAU * 6), e2) * .036, .0068, "#f2b632", "body", "gloss", 6); B.bar([a0, a1], .016, "#c7cad1", "metal", "body", 9)
    B.bar([(-.118, R + .085, zr - .02), (-.118, .520, -.095), (-.118, .385, -.075), (-.118, R - .082, zr)], .0085, "#1a1a1e", "tyre", "body", 5); B.lathe([(.090, -.006), (.094, 0), (.090, .006)], (-.118, R, zr), (1, 0, 0), "#7d808a", "metal", "wheel1", 24)
    B.surf(guard(zr, R + .034, .80, 2.15, .100, .40), 18, 10, "#1f1f24", "flat", "body", False, .007)
    # red bodywork
    tank = curve([(.500, .905), (.430, 1.000), (.270, 1.080), (.070, 1.062), (-.110, .955), (-.150, .885), (.020, .835), (.240, .770), (.440, .800)], 6); tw = lambda z, y: .148 * (1 - .42 * sst(.10, -.15, z)) * (1 - .55 * sst(.96, 1.075, y)) * (1 - .22 * sst(.84, .76, y)) * (1 - .30 * sst(.34, .50, z)); 
    def tankf(q): d = slab(q, tank, 0, tw, .045); k = ell(np.stack([np.abs(q[..., 0]), q[..., 1], q[..., 2]], -1), (.205, .865, -.020), (.088, .085, .150)); d = sub(d, k, .030); return (d + .0035 * np.exp(-((q[..., 1] - 1.022 + .20 * np.abs(q[..., 2] - .15) ** 1.6) / .006) ** 2) * (np.abs(q[..., 0]) > .045)).astype(f4)
    B.solid(tankf, (-.19, .74, -.18), (.19, 1.11, .53), .0062, 3000, RED, "paint", "body", tint=True); sp = curve([(.400, 1.028), (.270, 1.092), (.070, 1.073), (-.090, .985), (-.060, .960), (.10, 1.0), (.300, 1.0)], 5); B.solid(lambda q: slab(q, sp, 0, .034, .012), (-.05, .94, -.11), (.05, 1.09, .40), .0055, 420, "#1c1c21", "gloss"); B.lathe([(.026, 0), (.026, .006), (.020, .009), (.001, .009)], (0, 1.086, .175), (0, 1, -.08), "#43dcff", "lamp", "body", 18)
    # side blades: a swept wing and a belly blade, a glowing bolt between them
    wing = fillet([(.575, .915), (.380, .962), (.170, .952), (.000, .912), (.135, .842), (.205, .742), (.238, .632), (.318, .612), (.385, .700), (.490, .800)], [.012, .10, .10, .008, .06, .08, .015, .02, .08, .08]); B.plate(wing, lambda z, y: .150 + .040 * np.exp(-((z - .34) / .16) ** 2 - ((y - .80) / .12) ** 2) - .06 * sst(.44, .58, z) - .02 * sst(.14, .0, z), .0085, RED, "paint", "body", True, True, bev=.007)
    belly = fillet([(.352, .590), (.262, .604), (.020, .350), (.120, .312), (.268, .340), (.352, .462)], [.02, .016, .012, .04, .05, .05]); B.plate(belly, lambda z, y: .148 + .012 * np.exp(-((z - .22) / .10) ** 2) - .35 * np.clip(.42 - y, 0, 1) ** 1.6, .0085, RED, "paint", "body", True, True, bev=.007)
    zz = np.array([(.072, .672), (.170, .672), (.128, .585), (.196, .585), (.018, .392), (.068, .530), (.000, .530)]); B.plate(zz, .1400, .0060, "#3fd0f2", "lamp", "body", mirror=True, bev=.003, step=.012)
    fr_ = np.array([(.060, .686), (.196, .686), (.158, .600), (.236, .600), (.002, .352), (.048, .515), (-.024, .515)]); B.plate(fr_, .1330, .0060, "#1b1b20", "gloss", "body", mirror=True, bev=.003, step=.014)
    B.solid(lambda q: slab(q, curve([(.20, .345), (.10, .270), (-.10, .285), (-.16, .355), (.05, .36)], 5), 0, .105, .025), (-.13, .24, -.20), (.13, .39, .26), .0080, 360, "#1f1f24", "gloss")
    # seat and tail
    seat = curve([(-.070, .958), (-.180, .905), (-.330, .895), (-.405, .945), (-.380, .880), (-.230, .845), (-.090, .885)], 5); B.solid(lambda q: slab(q, seat, 0, lambda z, y: .100 + .035 * sst(-.12, -.30, z), .024), (-.16, .82, -.44), (.16, .98, -.04), .0070, 620, "#232228", "leather"); pil = curve([(-.415, .975), (-.560, 1.015), (-.690, 1.050), (-.660, 1.000), (-.430, .925)], 5); B.solid(lambda q: slab(q, pil, 0, lambda z, y: .092 - .035 * sst(-.50, -.70, z), .016), (-.12, .90, -.72), (.12, 1.07, -.39), .0065, 360, "#232228", "leather")
    tail = curve([(-.150, .868), (-.330, .902), (-.440, .955), (-.660, 1.050), (-.775, 1.066), (-.690, 1.000), (-.470, .872), (-.300, .806), (-.165, .800)], 5); B.plate(tail, lambda z, y: .124 - .068 * sst(-.35, -.80, z) + .010 * np.exp(-((z + .36) / .12) ** 2), .0095, RED, "paint", "body", True, True, bev=.008); B.solid(lambda q: slab(q, curve([(-.20, .845), (-.44, .925), (-.70, 1.030), (-.70, 1.000), (-.45, .872), (-.25, .800)], 5), 0, lambda z, y: .108 - .060 * sst(-.35, -.76, z), .015), (-.11, .78, -.76), (.11, 1.05, -.16), .0085, 400, "#1c1c21", "flat")
    B.solid(lambda q: rbox(q, (0, 1.040, -.742), (.052, .0085, .012), .006, rot(0, .25)), (-.08, 1.0, -.79), (.08, 1.08, -.70), .0045, 160, "#ff2b3a", "lamp")
    for s in (1, -1): B.bar([(.040 * s, 1.000, -.690), (.098 * s, .985, -.715)], [.006, .010], "#ff9a2c", "lamp", "body", 6); B.bar([(.118 * s, .455, -.150), (.128 * s, .400, -.150), (.205 * s, .392, -.150)], [.012, .012, .0125], "#8b8e98", "metal", "body", 7); B.bar([(.150 * s, .392, -.150), (.212 * s, .392, -.150)], .0165, "#1a1a1e", "tyre", "body", 8)
    B.bar([(0, .990, -.640), (0, .900, -.740), (0, .850, -.775)], [.016, .013, .011], "#1f1f24", "flat", "body", 6); pM = rot(math.pi, .30); pc = np.array([0, .842, -.788]); B.solid(lambda q: rbox(q, pc, (.088, .042, .0045), .004, pM), pc - .11, pc + .11, .006, 60, "#f7f7f2", "gloss"); B.text("KA 03 JD", .040, pc + pM[:, 2] * .0055, pM, "#16161a", "flat", "body", .0008)
    B.bar([(-.110, .335, .020), (-.150, .190, -.090), (-.158, .150, -.120)], [.0105, .0090, .0110], "#2c2c33", "metal", "body", 6)
    B.text("minnal", .052, (.166, .905, .085), np.stack([[0, -.05, -1.], [.16, .985, -.05], [.985, -.16, 0.]], 1), "#ffffff", "gloss", "body", .0010); B.text("minnal", .052, (-.166, .905, .085), np.stack([[0, .05, 1.], [-.16, .985, -.05], [-.985, -.16, 0.]], 1), "#ffffff", "gloss", "body", .0010)
    K = .885; B.warp(lambda V: V * [1.12 * K, K, K]); B.shade(n=14, far=.20); B.info = dict(seat=[0, .985 * K, -.250 * K], hands=[[-.358 * K, 1.063 * K, .345 * K], [.358 * K, 1.063 * K, .345 * K]], feet=[[-.208 * K, .492 * K, -.215 * K], [.208 * K, .492 * K, -.215 * K]], foot=.28, wr=R * K, r=.8); return B

def build_car(name, S):
    """S: outlines and numbers. The body is cut from a side view, a width that changes along the car, wheel arches and a cabin with real windows"""
    if S.get("cab") is not None:
        k_ = S.get("tall", 1.13); b_ = S["belt"]; up_ = lambda P: np.stack([np.asarray(P)[:, 0], np.where(np.asarray(P)[:, 1] > b_, b_ + (np.asarray(P)[:, 1] - b_) * k_, np.asarray(P)[:, 1])], 1); u1 = lambda y: b_ + (y - b_) * k_; S["cab"], S["cabin_in"] = up_(S["cab"]), up_(S["cabin_in"]); S["windows"] = [up_(P) for P in S["windows"]]; S["front_win"] = (u1(S["front_win"][0]), u1(S["front_win"][1]), S["front_win"][2]); S["rear_win"] = (u1(S["rear_win"][0]), u1(S["rear_win"][1]), S["rear_win"][2]); S["roof"] = (u1(S["roof"][0]),) + tuple(S["roof"][1:])
    B = Veh(name); R, w, zf, zr = S["R"], S["tw"], S["zf"], S["zr"]; tx = S["tx"]; B.bone("body", (0, .60, 0))
    for i, (x, z) in enumerate(((-tx, zf), (tx, zf), (-tx, zr), (tx, zr))): 
        if z > 0: B.bone(f"steer{i}", (x, R, z), "body"); B.axis[f"steer{i}"] = [0, 1, 0]
        B.bone(f"wheel{i}", (x, R, z), f"steer{i}" if z > 0 else "body"); B.wheel(f"wheel{i}", (x, R, z), R, w, 1 if x > 0 else -1, S.get("spokes", 5), rim=S.get("rim", "#d5d7de"), accent=S.get("lip"), split=S.get("split", True), rr=.70, dish=S.get("dish", .30)); B.lathe([(R * .52, -.008), (R * .52, .008), (R * .15, .008)], (x * .97, R, z), (1 if x > 0 else -1, 0, 0), "#9a9ca4", "metal", f"wheel{i}", 20); c = np.array([x * .955, R + .11, z - .16]); B.solid(lambda q, c=c: rbox(q, c, (.035, .075, .045), .015, rot(0, -.9)), c - .12, c + .12, .012, 90, S.get("caliper", "#d2222f"), "gloss", "body")
    low, W = np.array(S["low"], float), S["W"]; well = S.get("well", R + .062)
    def Wl(z, y): return W * (1 - S.get("nose", .17) * sst(zf + .02, low[:, 0].max() + .03, z) ** 1.6 - S.get("rear", .11) * sst(zr - .10, low[:, 0].min() - .03, z) ** 1.6) - S.get("tum", .035) * sst(S["belt"] - .16, S["belt"] + .02, y) - .045 * sst(.44, .24, y) - S.get("waist", .016) * np.exp(-((y - .50) / .10) ** 2) * sst(zf - .40, zf - .62, z) * sst(zr + .40, zr + .62, z) + S.get("flare", .022) * sum(np.exp(-((np.sqrt((z - q) ** 2 + (y - R) ** 2) - well - .02) / .06) ** 2) for q in (zf, zr)) * sst(R - .02, R + .12, y)
    lowf = lambda q: smax(poly2(q[..., 2], q[..., 1], low), np.abs(q[..., 0]) - Wl(q[..., 2], q[..., 1]), S.get("k", .085)); cab = np.array(S["cab"], float) if S.get("cab") is not None else None
    def Wc(z, y): return (S["cw"] - S.get("ctum", .135) * np.clip((y - S["belt"]) / (.62 * (S.get("tall", 1.13) if S.get("cab") is not None else 1)), 0, 1.2) ** 1.15) * (1 - S.get("cn", .09) * sst(.35, .90, z) - S.get("cr", .10) * sst(-.95, -1.5, z))
    cabf = lambda q: smax(poly2(q[..., 2], q[..., 1], cab), np.abs(q[..., 0]) - Wc(q[..., 2], q[..., 1]), S.get("ck", .075))
    ins = S["ins"]; cavity = lambda q: rbox(q, ((0, (ins[2] + ins[3]) / 2, (ins[0] + ins[1]) / 2)), (S.get("iw", .655), (ins[3] - ins[2]) / 2, (ins[1] - ins[0]) / 2), .08)
    arches = lambda q: np.minimum(*[np.maximum(np.sqrt((q[..., 2] - z) ** 2 + (q[..., 1] - R) ** 2) - well, .46 - np.abs(q[..., 0])) for z in (zf, zr)])
    cuts = []; crease = lambda q: S.get("crease", .010) * np.exp(-((q[..., 1] - S["cy"] - S.get("cs", .04) * q[..., 2]) / .020) ** 2) * (np.abs(q[..., 0]) > .5) * sst(1.35, 1.1, np.abs(q[..., 2])) if S.get("cy") else 0.
    z0, z1, y1 = low[:, 0].min(), low[:, 0].max(), low[:, 1].max(); lo, hi = (-W - .06, .15, z0 - .05), (W + .06, y1 + .06, z1 + .05)
    B.solid(lambda q: rbox(q, (0, .27, (zf + zr) / 2), (W - .14, .055, (zf - zr) / 2 + .30), .03), (-W, .18, z0), (W, .36, z1), .024, 220, "#1d1d21", "flat")
    for z in (zf, zr): B.solid(lambda q, z=z: np.maximum(np.abs(np.sqrt((q[..., 2] - z) ** 2 + (q[..., 1] - R) ** 2) - well - .004) - .010, np.maximum(np.maximum(np.abs(q[..., 0]) - W + .035, .40 - np.abs(q[..., 0])), R - .05 - q[..., 1])).astype(f4), (-W, R - .08, z - well - .04), (W, R + well + .04, z + well + .04), .016, 420, "#1a1a1e", "flat")
    base_ = lambda q: sub(lowf(q) - crease(q), arches(q), .012).astype(f4)
    def patch(region, box, col, kind, out=.003, h=.0085, tris=500, deep=.030, gap=.0025, cut=True):
        """a piece let into the body: lamps, grilles, cladding. The body gets a matching hole"""
        if cut: cuts.append((region, deep))
        f = lambda q: np.maximum(smax(base_(q) - out, region(q) + (gap if cut else 0), .004), -(base_(q) + deep * .8)).astype(f4); return B.solid(f, box[0], box[1], h, tris, col, kind, "body", shell=base_, taub=0)
    on = lambda z, y, o=.0: np.stack([Wl(np.asarray(z, float), np.asarray(y, float)) + o, np.asarray(y, float) * 1., np.asarray(z, float) * 1.], -1)
    def seam(P, r=.0036, col="#121215"): P = np.asarray(P, float); u = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, 6 * (len(P) - 1) + 1); z, y = np.interp(t, u, P[:, 0]), np.interp(t, u, P[:, 1]); V = on(z, y, .0); g, d = grad(lowf_, V.astype(f4), .004); V = V - g * np.asarray(d)[:, None]; [B.tube(V * [m, 1, 1], r, col, "body", "flat", 4) for m in (1, -1)]
    lowf_ = base_; S["extra"](B, S, dict(Wl=Wl, Wc=Wc, patch=patch, seam=seam, on=on, lowf=base_, cabf=cabf if cab is not None else None, zf=zf, zr=zr, well=well, z0=z0, z1=z1))
    def body(q):
        d = base_(q); b0 = d
        for r, deep in cuts: d = np.maximum(d, -np.maximum(r(q), -(b0 + deep)))
        return sub(d, cavity(q), .015).astype(f4)
    paint_ = B.solid(body, lo, hi, S.get("h", .0095), S.get("tris", 15000), RED, "paint", "body", tint=True, ao=(.03, .08, .18)); c = (cavity(paint_.V.astype(f4)) < .014) | ((base_(paint_.V.astype(f4)) < -.010) & (paint_.V[:, 1] > .30)); paint_.C[c] = hexc("#26252b"); paint_.tint[c] = 0; paint_.T = paint_.C.copy()      # what faces the cabin is dark lining
    top = lambda x, z: (lambda P: [P.__setitem__((slice(None), 1), P[:, 1] - np.clip(cabf(P), -.05, .5) * .9) for _ in range(40)] and float(P[0, 1]))(np.array([[x, 2.1, z]], f4))
    if S.get("roofbits"): S["roofbits"](B, top)
    # cabin: black frame with real openings, glass set a little inside, painted roof
    if cab is not None:
        inner = np.array(S["cabin_in"], float); cin = lambda q: smax(poly2(q[..., 2], q[..., 1], inner), np.abs(q[..., 0]) - Wc(q[..., 2], q[..., 1]) + .045, .05); wins = [np.array(P, float) for P in S["windows"]]; fw = S["front_win"]; rw = S["rear_win"]
        def holes(q):
            z, y, x = q[..., 2], q[..., 1], np.abs(q[..., 0]); d = np.minimum.reduce([np.maximum(poly2(z, y, P), .30 - x) for P in wins]); e = Wc(z, y) - .070; f_ = smax(np.maximum(fw[0] - y, y - fw[1]), np.maximum(x - e, fw[2] - z), .05); r_ = smax(np.maximum(rw[0] - y, y - rw[1]), np.maximum(x - e, z - rw[2]), .05); d = np.minimum(d, np.minimum(f_, r_)); return d
        roof = S["roof"]; roofr = lambda q: np.maximum(roof[0] - q[..., 1] + roof[1] * np.abs(q[..., 2] - roof[2]) ** 2 * -1., -9.)
        def frame_(q): d = sub(cabf(q), cin(q), .008); d = sub(d, holes(q), .010); d = np.maximum(d, -(roofr(q))); return np.maximum(d, S["belt"] - .075 - q[..., 1]).astype(f4)
        cz0, cz1, cy1 = cab[:, 0].min(), cab[:, 0].max(), cab[:, 1].max(); B.solid(frame_, (-S["cw"] - .04, S["belt"] - .10, cz0 - .04), (S["cw"] + .04, cy1 + .05, cz1 + .04), .0100, 5200, "#17171b", "gloss", "body")
        for P in wins: B.plate(P, lambda z, y: Wc(z, y) - .016, .002, "#223038", "glass", "body", mirror=True, bev=.001, back=False, step=.03, grid_=.07)
        def sheet(y0, y1_, sg):
            def f(u, v): y = y0 + (y1_ - y0) * v; P = np.array([[0, y, sg * 2.2]], f4); zc = None
            ys = np.linspace(y0 - .02, y1_ + .02, 9); us = np.linspace(-1, 1, 13); pts = []
            for y in ys:
                zz = np.full(13, 1.1 * sg, f4); xx = np.zeros(13, f4)
                for _ in range(60): xx = (us * (Wc(zz, np.full(13, y)) - .058)).astype(f4); d = cabf(np.stack([xx, np.full(13, y, f4), zz], -1)); zz = zz - sg * np.clip(d + .016, -.03, .06) * .8
                pts.append(np.stack([xx, np.full(13, y), zz], 1))
            V = np.array(pts); G_ = lambda u, v: V[int(round(u * 8)), int(round(v * 12))]; p = B.surf(G_, 8, 12, "#223038", "glass"); 
            if (p.N[:, 2] * sg).sum() < 0: p.F = [f[::-1] for f in p.F]; p.N = -p.N
        sheet(fw[0], fw[1], 1); sheet(rw[0], rw[1], -1)
        B.solid(lambda q: smax(np.maximum(cabf(q) - .004, -(cabf(q) + .040)), roofr(q) + .002, .006).astype(f4), (-S["cw"] - .02, roof[0] - .16, cz0 - .02), (S["cw"] + .02, cy1 + .05, cz1 + .02), .0100, 2200, S.get("roofc", RED), "paint" if S.get("rooft", True) else "gloss", "body", tint=S.get("rooft", True)); r_ = B.parts[-1]; c = cabf(r_.V.astype(f4)) < -.022; r_.C[c] = hexc("#cdc6ba"); r_.T = r_.C.copy()
        if getattr(r_, "tint", None) is not None: r_.tint[c] = 0
    # inside
    seat = S["seat"]; C1, C2 = S.get("seatc", ("#d9cdbb", "#3a3840"))
    for sx in (-1, 1):
        x = seat[0] * -sx if sx < 0 else -seat[0]; x = seat[0] * sx; c = np.array([x, seat[1], seat[2]]); B.solid(lambda q, c=c: smin(smin(rbox(q, c + [0, -.055, .02], (.235, .075, .235), .055), rbox(q, c + [0, .245, -.215], (.225, .295, .070), .060, rot(0, .20)), .05), rbox(q, c + [0, .62, -.305], (.110, .075, .042), .036, rot(0, .12)), .02), c + [-.30, -.18, -.45], c + [.30, .76, .32], .016, 760, lambda V, N, c=c: np.where((np.abs(V[:, 0] - c[0]) < .135)[:, None], hexc(C1), hexc(C2)), "leather")
    if S.get("bench"): c = np.array([0, seat[1] + .02, S["bench"]]); B.solid(lambda q: smin(rbox(q, c + [0, -.05, .02], (.585, .075, .20), .05), rbox(q, c + [0, .23, -.17], (.585, .26, .065), .055, rot(0, .16)), .05), c + [-.65, -.16, -.34], c + [.65, .55, .28], .020, 520, C2, "leather")
    d = S["dash"]; B.solid(lambda q: rbox(q, (0, d[1], d[0]), (.645, .085, .135), .05, rot(0, .10)), (-.70, d[1] - .16, d[0] - .22), (.70, d[1] + .16, d[0] + .22), .018, 420, "#2a2930", "leather"); M = rot(math.pi, .12); B.solid(lambda q: rbox(q, (-.02, d[1] + .115, d[0] - .105), (.150, .062, .008), .006, M), (-.24, d[1] + .0, d[0] - .18), (.20, d[1] + .22, d[0] - .03), .009, 60, "#46c8ff", "screen"); hw = np.array([-seat[0], d[1] + .010, d[0] - .245]); a = nrm([0, -.42, .91]); B.bone("wheelHand", hw, "body"); B.axis["wheelHand"] = np.round(a, 4).tolist(); B.ring(hw, a, .168, .0165, "#1b1b20", "leather", "wheelHand", 30, 8); e1 = np.array([1., 0, 0]); e2 = np.cross(a, e1); B.bar([hw - e1 * .160, hw + a * .018, hw + e1 * .160], [.014, .024, .014], "#2e2e36", "gloss", "wheelHand", 6); B.bar([hw + a * .018, hw - e2 * .158 * np.sign(-e2[1] or 1) * -1], [.020, .013], "#2e2e36", "gloss", "wheelHand", 6); B.bar([hw + a * .02, hw + a * .24], .030, "#1b1b20", "flat", "body", 8)
    B.info = dict(seat=[-seat[0], S["hip"], seat[2] - .035], hands=[(hw + e1 * -.160 + e2 * 0).round(3).tolist(), (hw + e1 * .160).round(3).tolist()], feet=[[-seat[0] - .10, .40, d[0] + .00], [-seat[0] + .10, .40, d[0] + .04]], foot=-.55, wr=R, r=S.get("r", 1.25)); B.shade(n=12, far=.32); return B
def lights_bolt(B, z, y, s_=.05, col="#ffffff"):
    """my little badge: a bolt"""
    P = np.array([(-.10, .9), (.45, .9), (.10, .15), (.55, .15), (-.40, -1.), (-.05, -.05), (-.50, -.05)]) * s_; V = np.array([(x, y + v, z) for x, v in P] + [(x, y + v, z + .006) for x, v in P]); from mathutils.geometry import tessellate_polygon as tp; from mathutils import Vector as Ve; T = tp([[Ve((x, v, 0)) for x, v in P]]); F = [tuple(int(i) + 7 for i in t) for t in T] + [(i, (i + 1) % 7, (i + 1) % 7 + 7, i + 7) for i in range(7)]; p = Part(V, F, col, "", "metal"); p.T = p.C.copy(); B.add(p, "body"); return p
@vehicle
def suv():
    """a small electric SUV: tall, friendly, light bar in front and behind"""
    low = fillet([(1.560, .430), (1.578, .640), (1.545, .800), (1.440, .930), (.760, 1.030), (-1.440, 1.060), (-1.560, .960), (-1.585, .760), (-1.560, .430), (-1.450, .235), (1.440, .235)], [.05, .10, .10, .12, .2, .06, .06, .1, .05, .10, .10], 4); cab = fillet([(.900, .990), (.330, 1.625), (-.200, 1.690), (-1.020, 1.672), (-1.290, 1.560), (-1.520, 1.010), (-1.520, .940), (.900, .940)], [.02, .16, .5, .3, .12, .05, .02, .02], 5)
    def extra(B, S, F):
        patch, seam, on, zf, zr, z0, z1 = F["patch"], F["seam"], F["on"], F["zf"], F["zr"], F["z0"], F["z1"]; X = np.abs
        patch(lambda q: rbox(q, (0, .800, 1.45), (.72, .0165, .30), .012), ((-.80, .76, 1.10), (.80, .84, 1.62)), "#f1fbff", "lamp", .004, .0085, 700); patch(lambda q: np.minimum(rbox(np.stack([X(q[..., 0]), q[..., 1], q[..., 2]], -1), (.610, .725, 1.40), (.105, .040, .25), .02), 9), ((-.80, .66, 1.05), (.80, .79, 1.60)), "#121216", "gloss", .003, .009, 420)
        for k in (0, 1): patch(lambda q, k=k: rbox(np.stack([X(q[..., 0]), q[..., 1], q[..., 2]], -1), (.555 + .085 * k, .725, 1.40), (.026, .020, .25), .008), ((-.72, .69, 1.15), (.72, .76, 1.60)), "#eefaff", "lamp", .006, .0070, 260, cut=False)
        patch(lambda q: rbox(q, (0, .425, 1.50), (.56, .085, .20), .05), ((-.66, .30, 1.25), (.66, .56, 1.64)), "#18181c", "flat", .004, .010, 420); [patch(lambda q, y=y: rbox(q, (0, y, 1.50), (.50, .008, .20), .006), ((-.60, y - .03, 1.25), (.60, y + .03, 1.64)), "#4a4c55", "metal", .009, .008, 160) for y in (.395, .455)]
        clad = lambda q: np.minimum(np.maximum(q[..., 1] - .345, .60 - X(q[..., 0])), np.minimum(*[np.sqrt((q[..., 2] - z) ** 2 + (q[..., 1] - S["R"]) ** 2) - F["well"] - .042 for z in (zf, zr)])); patch(lambda q: np.maximum(clad(q), .5 - X(q[..., 0])), ((-.90, .18, z0 - .03), (.90, .86, z1 + .03)), "#232328", "flat", .008, .0125, 2200, .020)
        patch(lambda q: rbox(q, (0, .905, -1.52), (.74, .0190, .30), .014), ((-.84, .86, -1.66), (.84, .95, -1.15)), "#ff2436", "lamp", .004, .0085, 700); patch(lambda q: rbox(q, (0, .415, -1.52), (.60, .105, .20), .05), ((-.70, .28, -1.66), (.70, .56, -1.28)), "#18181c", "flat", .005, .011, 420); pc = np.array([0, .640, -1.592]); B.solid(lambda q: rbox(q, pc, (.150, .045, .006), .004), pc - .17, pc + .17, .008, 40, "#f7f7f2", "gloss"); B.text("KA 03 JD", .052, pc + [0, 0, -.0068], rot(math.pi), "#16161a", "flat", "body", .0006); pf = np.array([0, .560, 1.583]); B.solid(lambda q: rbox(q, pf, (.150, .042, .006), .004), pf - .17, pf + .17, .008, 40, "#f7f7f2", "gloss"); B.text("KA 03 JD", .050, pf + [0, 0, .0068], rot(0), "#16161a", "flat", "body", .0006); lights_bolt(B, 1.553, .880, .040)
        seam([(.700, 1.010), (.640, .800), (.600, .400), (.560, .345)]); seam([(-.190, 1.020), (-.180, .700), (-.170, .345)]); seam([(-1.010, 1.030), (-.960, .860), (-.800, .800)]); seam([(1.44, .880), (.78, .985)], .003)
        for z in (-.060, -.830): p = B.plate(fillet([(z - .075, .905), (z + .075, .915), (z + .075, .938), (z - .075, .930)], .010), lambda a, b: F["Wl"](a, b) + .004, .005, "#ffffff", "paint", "body", True, True, bev=.004, step=.01)
        for m in (1, -1): c = np.array([.865 * m, 1.075, .620]); B.solid(lambda q, c=c, m=m: rbox(q, c, (.085, .060, .050), .035, rot(.25 * m)), c - .14, c + .14, .011, 260, RED, "paint", "body", tint=True); B.solid(lambda q, c=c, m=m: rbox(q, c + [0, 0, -.045], (.068, .045, .008), .006, rot(.20 * m)), c - .14, c + .14, .010, 60, "#a8c4d8", "metal"); B.bar([(.74 * m, 1.020, .640), (.82 * m, 1.050, .630)], [.018, .016], "#17171b", "gloss", "body", 6); 
        [B.bar([(.12 + .42 * k, 1.035, .835), (-.22 + .42 * k, 1.090, .770)], [.007, .004], "#121215", "flat", "body", 4) for k in (0, 1)]
    def bits(B, top):
        for m in (1, -1): B.bar([(.560 * m, top(.56, .06) - .004, .06), (.560 * m, top(.56, -.02) + .030, -.04), (.560 * m, top(.56, -.45) + .034, -.45), (.560 * m, top(.56, -.88) + .030, -.88), (.560 * m, top(.56, -.98) - .004, -.98)], [.012, .0125, .0125, .0125, .012], "#c7cad1", "metal", "body", 7, smooth=16)
        y = top(0, -.95); B.solid(lambda q: slab(q, fillet([(-1.04, y - .01), (-.86, y - .005), (-1.00, y + .070), (-1.045, y + .070)], .012), 0, .016, .010), (-.04, y - .03, -1.10), (.04, y + .10, -.82), .008, 90, "#17171b", "gloss"); y = top(0, -1.20); B.solid(lambda q: slab(q, fillet([(-1.12, y - .02), (-1.12, y + .012), (-1.40, y - .010), (-1.41, y - .034), (-1.25, y - .06)], .01), 0, lambda z, y: .50 - .05 * sst(-1.25, -1.4, z), .010), (-.56, y - .10, -1.46), (.56, y + .05, -1.06), .010, 420, RED, "paint", "body", tint=True)
    S = dict(low=low, cab=cab, roofbits=bits, W=.812, belt=1.035, cw=.748, R=.352, tw=.245, zf=.985, zr=-.955, tx=.700, cy=.800, cs=.030, ins=(-1.36, .70, .33, 1.20), iw=.665, cabin_in=fillet([(.800, .90), (.300, 1.585), (-.200, 1.640), (-1.000, 1.622), (-1.240, 1.520), (-1.440, 1.000), (-1.440, .90)], [.02, .16, .5, .3, .12, .05, .02], 4),
        windows=[fillet([(.690, 1.085), (.300, 1.545), (-.165, 1.590), (-.165, 1.085)], [.03, .06, .02, .02]), fillet([(-.225, 1.085), (-.225, 1.592), (-.960, 1.572), (-1.030, 1.085)], [.02, .02, .06, .03]), fillet([(-1.085, 1.130), (-1.030, 1.540), (-1.170, 1.500), (-1.330, 1.130)], [.02, .03, .05, .03])], front_win=(1.080, 1.560, .10), rear_win=(1.130, 1.560, -1.15), roof=(1.615, .10, -.38), seat=(.325, .430, -.16), hip=.500, bench=-.86, dash=(.600, .985), spokes=5, rim="#d8dae0", extra=extra); return build_car("suv", S)
@vehicle
def hatch():
    """a round little city car with a black glass roof"""
    low = fillet([(1.440, .420), (1.480, .600), (1.420, .800), (1.240, .925), (.700, 1.010), (-1.250, 1.080), (-1.420, .960), (-1.455, .720), (-1.430, .420), (-1.330, .220), (1.320, .220)], [.06, .18, .22, .25, .3, .10, .10, .2, .06, .10, .10], 5); cab = fillet([(.980, .960), (.380, 1.560), (-.100, 1.660), (-.780, 1.630), (-1.140, 1.460), (-1.400, 1.030), (-1.400, .920), (.980, .920)], [.02, .30, .6, .4, .20, .06, .02, .02], 6)
    def extra(B, S, F):
        patch, seam, on, zf, zr, z0, z1 = F["patch"], F["seam"], F["on"], F["zf"], F["zr"], F["z0"], F["z1"]; X = np.abs
        for m in (1, -1):
            n = nrm([m * .42, .22, 1]); c = np.array([m * .565, .765, 1.300]); g, d = grad(F["lowf"], c[None].astype(f4)); c = c - g[0] * d[0]; n = nrm(g[0] + [0, 0, .25]); B.lathe([(.118, -.03), (.118, .004), (.108, .012), (.098, .006)], c, n, "#141418", "gloss", "body", 28); B.ring(c + n * .010, n, .088, .0105, "#f1fbff", "lamp", "body", 30, 6); B.lathe([(.078, .000), (.050, .016), (.001, .022)], c, n, "#26303a", "gloss", "body", 22); B.lathe([(.030, .016), (.024, .026), (.001, .030)], c, n, "#e9f7ff", "lamp", "body", 14)
            c = np.array([m * .600, .800, -1.330]); g, d = grad(F["lowf"], c[None].astype(f4)); c = c - g[0] * d[0]; n = nrm(g[0] + [0, 0, -.2]); B.lathe([(.090, -.03), (.090, .004), (.082, .010), (.074, .004)], c, n, "#141418", "gloss", "body", 26); B.ring(c + n * .008, n, .064, .0105, "#ff2436", "lamp", "body", 28, 6); B.lathe([(.052, 0), (.030, .010), (.001, .012)], c, n, "#8a1420", "gloss", "body", 18)
        patch(lambda q: rbox(q, (0, .400, 1.36), (.50, .070, .22), .05), ((-.60, .30, 1.10), (.60, .50, 1.54)), "#18181c", "flat", .004, .010, 360); patch(lambda q: rbox(q, (0, .395, -1.36), (.52, .080, .22), .05), ((-.62, .28, -1.52), (.62, .50, -1.10)), "#18181c", "flat", .005, .011, 360); patch(lambda q: np.maximum(q[..., 1] - .300, .55 - X(q[..., 0])), ((-.86, .16, z0), (.86, .34, z1)), "#232328", "flat", .006, .0125, 800, .02)
        smile = lambda q: np.abs(q[..., 1] - (.560 + .085 * (q[..., 0] / .42) ** 2)) - .0055; patch(lambda q: np.maximum(np.maximum(smile(q), X(q[..., 0]) - .42), 1.0 - q[..., 2]), ((-.46, .52, 1.10), (.46, .70, 1.54)), "#141418", "flat", .003, .0070, 320); pc = np.array([0, .610, -1.452]); B.solid(lambda q: rbox(q, pc, (.150, .045, .006), .004), pc - .17, pc + .17, .008, 40, "#f7f7f2", "gloss"); B.text("KA 03 JD", .052, pc + [0, 0, -.0068], rot(math.pi), "#16161a", "flat", "body", .0006); lights_bolt(B, 1.432, .790, .038)
        seam([(.740, .990), (.660, .800), (.600, .400), (.570, .300)]); seam([(-.300, 1.020), (-.290, .700), (-.260, .300)]); seam([(1.20, .895), (.78, .970)], .003); B.plate(fillet([(-.235, .895), (-.095, .900), (-.095, .924), (-.235, .920)], .011), lambda a, b: F["Wl"](a, b) + .004, .005, "#ffffff", "paint", "body", True, True, bev=.004, step=.01)
        for m in (1, -1): c = np.array([.830 * m, 1.060, .640]); B.solid(lambda q, c=c, m=m: ell(q, c, (.088, .062, .052)).astype(f4), c - .14, c + .14, .011, 260, "#17171b", "gloss", "body"); B.solid(lambda q, c=c, m=m: rbox(q, c + [0, 0, -.040], (.062, .042, .010), .008, rot(.20 * m)), c - .14, c + .14, .010, 60, "#a8c4d8", "metal"); B.bar([(.71 * m, 1.010, .660), (.79 * m, 1.040, .650)], [.018, .016], "#17171b", "gloss", "body", 6)
        [B.bar([(.12 + .42 * k, 1.005, .905), (-.22 + .42 * k, 1.065, .835)], [.007, .004], "#121215", "flat", "body", 4) for k in (0, 1)]
    def bits(B, top): y = top(0, -.70); B.bar([(0, y - .005, -.68), (0, y + .075, -.80)], [.012, .004], "#17171b", "flat", "body", 5)
    S = dict(low=low, cab=cab, roofbits=bits, W=.790, belt=1.020, cw=.730, k=.12, ck=.11, nose=.26, rear=.18, tum=.05, R=.335, tw=.225, zf=.930, zr=-.880, tx=.690, cy=.780, cs=.025, crease=.007, flare=.030, ins=(-1.20, .72, .32, 1.18), iw=.640, cabin_in=fillet([(.880, .90), (.350, 1.515), (-.100, 1.610), (-.760, 1.580), (-1.080, 1.420), (-1.320, 1.000), (-1.320, .90)], [.02, .30, .6, .4, .20, .06, .02], 5),
        windows=[fillet([(.760, 1.070), (.340, 1.495), (-.060, 1.570), (-.270, 1.572), (-.270, 1.070)], [.04, .14, .2, .02, .02]), fillet([(-.335, 1.075), (-.335, 1.568), (-.740, 1.530), (-1.010, 1.380), (-1.140, 1.130), (-1.080, 1.080)], [.02, .02, .14, .14, .05, .04])], front_win=(1.065, 1.510, .10), rear_win=(1.130, 1.460, -1.00), roof=(1.555, .16, -.25), rooft=False, roofc="#17171b", seat=(.315, .425, -.14), hip=.495, bench=-.78, dash=(.620, .960), spokes=8, split=False, rim="#eceef2", dish=.18, caliper="#2f3038", seatc=("#e8743c", "#3a3840"), r=1.2, extra=extra); return build_car("hatch", S)
@vehicle
def roadster():
    """an open electric sports car"""
    low = fillet([(1.600, .360), (1.635, .500), (1.560, .660), (1.250, .790), (.640, .905), (-.700, .905), (-1.050, .950), (-1.560, .945), (-1.610, .840), (-1.580, .480), (-1.440, .205), (1.440, .205)], [.04, .08, .14, .3, .2, .12, .3, .03, .06, .08, .10, .10], 5)
    def extra(B, S, F):
        patch, seam, on, zf, zr, z0, z1 = F["patch"], F["seam"], F["on"], F["zf"], F["zr"], F["z0"], F["z1"]; X = np.abs; sx = lambda q: np.stack([X(q[..., 0]), q[..., 1], q[..., 2]], -1)
        patch(lambda q: rbox(sx(q), (.600, .645, 1.42), (.150, .0130, .30), .010, rot(0, 0, .16)), ((-.80, .58, 1.10), (.80, .72, 1.62)), "#f1fbff", "lamp", .004, .0085, 460); patch(lambda q: rbox(sx(q), (.590, .600, 1.42), (.150, .034, .28), .016, rot(0, 0, .16)), ((-.80, .52, 1.08), (.80, .70, 1.62)), "#121216", "gloss", .0025, .009, 420); patch(lambda q: rbox(q, (0, .375, 1.54), (.46, .070, .20), .04), ((-.56, .26, 1.30), (.56, .47, 1.70)), "#15151a", "flat", .003, .010, 360); patch(lambda q: rbox(sx(q), (.640, .400, 1.45), (.085, .085, .26), .03, rot(0, 0, .30)), ((-.80, .28, 1.10), (.80, .52, 1.66)), "#15151a", "flat", .003, .010, 420); B.solid(lambda q: slab(q, fillet([(1.30, .228), (1.690, .250), (1.690, .266), (1.30, .262)], .006), 0, lambda z, y: .70 - .55 * np.clip(z - 1.45, 0, 1) ** 1.4, .006), (-.74, .20, 1.26), (.74, .30, 1.72), .012, 260, "#1b1b20", "gloss")
        patch(lambda q: rbox(q, (0, .800, -1.55), (.76, .0130, .28), .010), ((-.84, .76, -1.68), (.84, .84, -1.20)), "#ff2436", "lamp", .005, .0085, 620); patch(lambda q: rbox(q, (0, .720, -1.55), (.70, .052, .20), .03), ((-.80, .64, -1.68), (.80, .80, -1.28)), "#141418", "gloss", .002, .010, 420); patch(lambda q: rbox(q, (0, .335, -1.52), (.60, .105, .22), .04), ((-.70, .20, -1.66), (.70, .47, -1.25)), "#18181c", "flat", .005, .011, 420); [B.plate(fillet([(-1.40, .215), (-1.60, .215), (-1.62, .330), (-1.40, .280)], .01), x, .007, "#1b1b20", "gloss", "body", bev=.004, step=.02) for x in (-.36, -.12, .12, .36)]
        pc = np.array([0, .560, -1.592]); B.solid(lambda q: rbox(q, pc, (.150, .045, .006), .004), pc - .17, pc + .17, .008, 40, "#f7f7f2", "gloss"); B.text("KA 03 JD", .052, pc + [0, 0, -.0068], rot(math.pi), "#16161a", "flat", "body", .0006); lights_bolt(B, 1.590, .660, .034)
        patch(lambda q: np.maximum(q[..., 1] - .285, .55 - X(q[..., 0])), ((-.90, .15, z0), (.90, .32, z1)), "#1b1b20", "gloss", .007, .0125, 800, .02); patch(lambda q: rbox(sx(q), (.26, .85, .92), (.030, .20, .17), .020, rot(-.10)), ((-.40, .70, .70), (.40, 1.0, 1.14)), "#15151a", "flat", .003, .009, 300); pass
        seam([(.560, .880), (.500, .640), (.470, .300)]); seam([(-.520, .890), (-.480, .640), (-.420, .300)]); seam([(1.30, .750), (.70, .872)], .003); B.plate(fillet([(-.410, .775), (-.270, .775), (-.270, .797), (-.410, .797)], .010), lambda a, b: F["Wl"](a, b) + .004, .005, "#ffffff", "paint", "body", True, True, bev=.004, step=.01)
        # screen: a dark hoop with curved glass, two roll hoops behind the seats
        P = np.array([(.690, .880, .560), (.640, 1.070, .400), (.560, 1.200, .290), (.30, 1.232, .285), (0, 1.238, .295), (-.30, 1.232, .285), (-.560, 1.200, .290), (-.640, 1.070, .400), (-.690, .880, .560)]); u = np.linspace(0, 1, 9); T = CubicSpline(u, P); B.bar(P, .017, "#17171b", "gloss", "body", 8, smooth=44)
        def g(a, v): p = P[0] * 0; x = (1 - 2 * a); y0 = np.array([.675 * x, .880, .560 + .10 * (1 - x * x)]); y1 = np.array([.565 * x, 1.222 - .012 * abs(x) ** 3, .288 + .012 * (1 - x * x)]); q = y0 * (1 - v) + y1 * v; q[0] += .030 * x * math.sin(v * math.pi); q[2] += .02 * math.sin(v * math.pi); return q
        q = B.surf(g, 14, 6, "#223038", "glass"); 
        if q.N[:, 2].sum() < 0: q.F = [f[::-1] for f in q.F]; q.N = -q.N
        for m in (1, -1): x = .325 * m; B.bar([(x - .17, .900, -.62), (x - .165, 1.080, -.60), (x, 1.170, -.590), (x + .165, 1.080, -.60), (x + .17, .900, -.62)], .021, "#c7cad1", "metal", "body", 8, smooth=22); B.solid(lambda q, x=x: ell(q, (x, .915, -.95), (.20, .105, .36)).astype(f4), (x - .24, .78, -1.36), (x + .24, 1.06, -.54), .014, 420, RED, "paint", "body", tint=True); c = np.array([.850 * m, .985, .430]); B.solid(lambda q, c=c, m=m: rbox(q, c, (.080, .046, .045), .030, rot(.25 * m)), c - .13, c + .13, .010, 240, RED, "paint", "body", tint=True); B.solid(lambda q, c=c, m=m: rbox(q, c + [0, 0, -.040], (.064, .034, .008), .006, rot(.20 * m)), c - .13, c + .13, .010, 60, "#a8c4d8", "metal"); B.bar([(.74 * m, .900, .450), (.81 * m, .960, .440)], [.012, .013], "#17171b", "gloss", "body", 6)
        B.solid(lambda q: slab(q, fillet([(-1.40, .945), (-1.60, .985), (-1.655, 1.030), (-1.640, .985), (-1.58, .940)], .008), 0, lambda z, y: .70, .007), (-.74, .90, -1.70), (.74, 1.06, -1.34), .011, 420, "#17171b", "gloss")
    S = dict(low=low, W=.838, belt=.900, k=.095, nose=.20, rear=.10, tum=.045, R=.350, tw=.262, zf=1.000, zr=-.985, tx=.715, cy=.700, cs=-.035, crease=.014, waist=.030, flare=.040, ins=(-.560, .470, .280, 1.30), iw=.630, seat=(.325, .400, -.10), hip=.470, dash=(.445, .815), spokes=5, rim="#3a3b44", lip="#c7cad1", caliper="#f2b632", seatc=("#c9302c", "#26252b"), r=1.25, extra=extra); return build_car("roadster", S)
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); names = [a for a in sys.argv[1:] if a in V_ALL] or list(V_ALL); items, heads_ = [], {}; cache = "veh_items.pkl"
    if os.path.exists(cache): items, heads_ = pickle.load(open(cache, "rb"))
    for n in names:
        t = time.time(); B = V_ALL[n](); g = [p for p in B.parts if p.kind == "glass"]; B.parts = [p for p in B.parts if p.kind != "glass"]; A, F = B.merged(); items = [i for i in items if i[0].split("~")[0].split(".")[0] != n]; a1, f1 = reduce_(A, F, int(len(F) * .34)); a2, f2 = reduce_(A, F, int(len(F) * .10)); items += [(n, A, F), (n + "~1", a1, f1), (n + "~2", a2, f2)]
        if g: B.parts = g; Ag, Fg = B.merged(); items.append((n + ".glass", Ag, Fg))
        heads_[n] = {**B.head(), **getattr(B, "info", {})}; print(n, len(F), len(f1), "glass", sum(len(p.F) for p in g), "x", A[:, :3].min(0).round(2), A[:, :3].max(0).round(2), round(time.time() - t, 1), "s", flush=True)
    pickle.dump((items, heads_), open(cache, "wb")); write_pack(os.path.dirname(os.path.abspath(__file__)) + "/../../assets/people/vehicles.pack", dict(vehicles=heads_, slots=[""]), items)
