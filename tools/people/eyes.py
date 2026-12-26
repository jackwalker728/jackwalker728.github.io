import numpy as np, math
TAU = math.pi * 2
def eyeball(R, iris="#5a3018", n=28, ir=.60, pu=.30, sclera=(.97, .95, .93)):
    """a round eye looking along +Z; crisp iris made of rings. returns V, F, colour"""
    from studio import hexc
    I = np.array(hexc(iris)); rings = [(0, (.02, .015, .02)), (pu * .96, (.02, .015, .02)), (pu, I * .55), (pu * 1.35, np.clip(I * 1.15 + .03, 0, 1)), (ir * .78, np.clip(I * 1.5 + .06, 0, 1)), (ir * .93, I * .75), (ir * .985, I * .28), (ir, I * .28), (ir * 1.035, np.array(sclera) * .93), (.75, np.array(sclera)), (.92, np.array(sclera) * .97), (1., np.array(sclera) * .93)]
    V, C, F = [(0, 0, R)], [rings[0][1]], []
    for s, c in rings[1:]:
        a = math.asin(min(1, s))
        for k in range(n): t = k / n * TAU; V.append((math.cos(t) * math.sin(a) * R, math.sin(t) * math.sin(a) * R, math.cos(a) * R)); C.append(c)
    for a in (2.0, 2.6):
        for k in range(n): t = k / n * TAU; V.append((math.cos(t) * math.sin(a) * R, math.sin(t) * math.sin(a) * R, math.cos(a) * R)); C.append(sclera)
    m = (len(V) - 1) // n
    for k in range(n): F.append([0, 1 + k, 1 + (k + 1) % n])
    for j in range(m - 1):
        for k in range(n): a, b = 1 + j * n + k, 1 + j * n + (k + 1) % n; F.append([a, a + n, b + n, b])
    return np.array(V), F, np.clip(np.array([tuple(c) for c in C]), 0, 1)
