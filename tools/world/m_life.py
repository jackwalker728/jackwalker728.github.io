"""Vehicles, villagers and animals. White parts are tinted in the game (paint, shirts, skin, hair)."""
from kit import *

PAINT, CHR, TYR, DARK, GLASS = Mt("gloss", "#ffffff"), Mt("chrome", "#dfe3ea"), Mt("rubber", "#1c1c22"), Mt("gloss", "#25222e"), Mt("water", "#bfe7ff")
SKIN, CLOTH = Mt("skin", "#ffffff"), Mt("fabric", "#ffffff")
EYE, WHT = Mt("gloss", "#17131a"), Mt("gloss", "#ffffff")


def text(b, s, size, at, mt, depth=.03, ry=0.):
    from m_build import text as t; t(b, s, size, at, mt, depth, ry)


def cr(P, k):
    """Catmull-Rom: k extra points between each pair of rows"""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        for j in range(k + 1): t = j / (k + 1); a, b_, c, d = Q[i - 1:i + 3]; out.append(.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


def loft(b, S, mt, seg=18, cap=True, belly=None, pw=2., wind=None, sub=2):
    """S: (z, y, rx, ry[, x]) ellipses along z, smoothed. pw > 2 squares the section off."""
    a = np.arange(seg) / seg * TAU; R, C = [], []
    n0 = len(S); S = cr([(*q, 0) if len(q) == 4 else q for q in S], sub); S[:, 2:4] = np.maximum(S[:, 2:4], .004)
    if wind is not None: w = np.asarray(wind, float).reshape(n0, seg)[:, :1]; wind = np.repeat(np.clip(cr(np.hstack([w, w]), sub)[:, 0], 0, 1), seg)
    c, s = np.cos(a), np.sin(a); k = (np.abs(c) ** pw + np.abs(s) ** pw) ** (-1 / pw)
    for q in S:
        z, y, rx, ry = q[:4]; x = q[4] if len(q) > 4 else 0
        R.append(np.stack([x + c * k * rx, y + s * k * ry, np.full(seg, z)], 1))
        if belly: t = sstep(-.55, .0, s); C.append(np.array(belly[1]) * (1 - t)[:, None] + np.array(belly[0]) * t[:, None])
    b.ring_mesh(R, mt, cap0=cap, cap1=cap, col=np.concatenate(C) if belly else None, wind=wind)


def wheel(name, R, w, spokes, motor=False):
    """axle along x"""
    b = Build(name, 1); b.push((0, 0, 0), (0, 0, math.pi / 2))
    b.lathe([(R * .66, -w * .5), (R * .92, -w * .5), (R, -w * .3), (R, w * .3), (R * .92, w * .5), (R * .66, w * .5), (R * .66, -w * .5)], mt=TYR, seg=28); b.lathe([(R * .6, -w * .42), (R * .68, -w * .46), (R * .68, w * .46), (R * .6, w * .42), (R * .6, -w * .42)], mt=CHR, seg=28)
    b.lathe([(.001, -w * .4), (R * .2, -w * .36), (R * .24, 0), (R * .2, w * .36), (.001, w * .4)], mt=CHR if not motor else DARK, seg=16); b.pop()
    for i in range(spokes): b.box((w * .28, R * .5, R * .12), (0, math.cos(i / spokes * TAU) * R * .4, math.sin(i / spokes * TAU) * R * .4), CHR, r=(i / spokes * TAU, 0, 0), bevel=.01)
    b.done(ground=False)


def car():
    b = Build("car_paint", 2)
    S = [(-1.98, .82, .62, .22), (-1.94, .84, .88, .33), (-1.7, .88, 1.04, .42), (-1.2, .92, 1.1, .47), (-.4, .9, 1.11, .44), (.5, .9, 1.11, .43), (1.15, .88, 1.08, .42), (1.62, .84, .98, .37), (1.88, .8, .82, .29), (1.95, .78, .58, .2)]
    loft(b, S, PAINT, 28, pw=3.2)
    loft(b, [(.5, 1.2, .74, .08), (.75, 1.24, .82, .17), (1.2, 1.2, .8, .17), (1.6, 1.08, .66, .12), (1.8, .98, .44, .05)], PAINT, 20, pw=2.6)                       # bonnet
    loft(b, [(-1.86, 1.05, .5, .06), (-1.6, 1.16, .74, .14), (-1.2, 1.26, .84, .15), (-.92, 1.28, .84, .1)], PAINT, 20, pw=2.6)                                      # boot
    for x in (-1.02, 1.02):
        for z in (1.25, -1.25): b.push((x, .52, z), (0, 0, 0)); a = np.linspace(-.25, math.pi + .25, 13); P = [(np.sign(x) * .04, math.sin(t) * .6, math.cos(t) * .62) for t in a]; b.tube(P, .13, PAINT, seg=8, sq=(1.5, .7)); b.pop()
        b.box((.12, .1, 1.5), (x * 1.09, .66, 0), CHR, bevel=.03); b.sph(.12, (x * 1.13, 1.5, .62), PAINT, seg=10, rings=7, scale=(.8, .8, 1.2))
    b.done(ground=False, smooth=50)
    b = Build("car_trim", 3)
    b.box((1.72, .16, 1.5), (0, 1.28, -.2), DARK, bevel=.05); b.box((1.7, .28, .22), (0, 1.42, .5), DARK, bevel=.08); L = Mt("fabric", "#b5744a")
    for x in (-.45, .45): b.box((.72, .2, .66), (x, 1.38, -.3), L, bevel=.08); b.box((.7, .82, .2), (x, 1.76, -.72), L, r=(-.16, 0, 0), bevel=.09); b.box((.4, .24, .15), (x, 2.3, -.84), L, bevel=.06)
    b.push((-.45, 1.72, .32), (-.55, 0, 0)); b.tube([(math.cos(t) * .23, math.sin(t) * .23, 0) for t in np.arange(18) / 18 * TAU], .035, DARK, seg=6, closed=True); b.box((.42, .05, .03), mt=CHR, bevel=0); b.box((.05, .22, .03), (0, -.1, 0), CHR, bevel=0); b.pop()
    b.tube([(-.86, 1.38, .72), (-.8, 2.0, .46), (-.68, 2.12, .4), (0, 2.16, .38), (.68, 2.12, .4), (.8, 2.0, .46), (.86, 1.38, .72)], .04, CHR, seg=7)
    for z, s in ((2.02, 1), (-2.02, -1)): b.tube([(-.95, .6, z - s * .22), (-.7, .58, z), (0, .58, z + s * .05), (.7, .58, z), (.95, .6, z - s * .22)], .085, CHR, seg=9)
    for x in (-.66, .66): b.push((x, .95, 1.84), (math.pi / 2, 0, 0)); b.lathe([(.17, -.02), (.23, .0), (.23, .1), (.18, .13)], mt=CHR, seg=18); b.lathe([(.001, .15), (.1, .13), (.18, .09)][::-1], mt=Mt("lantern", "#fff1c4", emit=.8), seg=18); b.pop(); b.push((x * 1.05, .92, -1.9), (-math.pi / 2, 0, 0)); b.lathe([(.14, .0), (.12, .07), (.001, .1)], mt=Mt("glow", "#ff3b4e", emit=.8), seg=14); b.pop()
    for i in range(4): b.box((.72 - i * .05, .035, .04), (0, .74 + i * .075, 1.95 - i * .012), CHR, bevel=.01)
    for z, ry in ((2.2, 0), (-2.2, math.pi)): b.box((.86, .22, .03), (0, .58, z), WHT, bevel=.01); text(b, "KA 03 JK", .15, (0, .58, z + (.025 if ry == 0 else -.025)), EYE, .01, ry)
    b.done(ground=False, smooth=45)
    b = Build("car_glass", 4); b.grid(lambda u, v: (lerp(-1, 1, u) * lerp(.84, .7, v), lerp(1.4, 2.12, v), lerp(.71, .39, v) - .05 * (2 * u - 1) ** 2), 6, 3, GLASS, two=True); b.done(ao=None)
    wheel("car_wheel", .5, .34, 6)


def bike():
    b = Build("bike_paint", 5)
    loft(b, [(-.42, 1.14, .1, .06), (-.2, 1.24, .2, .14), (.12, 1.32, .27, .2), (.42, 1.34, .27, .18), (.62, 1.28, .18, .1)], PAINT, 18, pw=2.4)            # tank
    b.extrude([(-.55, .78), (-.1, .5), (.5, .52), (.78, .92), (.6, 1.24), (-.15, 1.12)], .36, (0, 0, 0), PAINT, (0, -math.pi / 2, 0), bevel=.07)                 # body, drawn in z-y
    loft(b, [(.62, 1.3, .1, .06), (.8, 1.38, .22, .17), (.98, 1.34, .24, .2), (1.12, 1.24, .17, .14), (1.18, 1.2, .08, .06)], PAINT, 16, pw=2.4)               # nose
    for z, y in ((.95, .55), (-.95, .55)): a = np.linspace(.35, 2.5, 10); b.tube([(0, y + math.sin(t) * .64, z + math.cos(t) * .64) for t in a], .1, PAINT, seg=8, sq=(1.35, .3))
    loft(b, [(-.98, 1.3, .05, .03), (-.8, 1.28, .13, .06), (-.5, 1.18, .17, .07), (-.3, 1.14, .16, .05)], PAINT, 12); b.done(ground=False, smooth=50)
    b = Build("bike_trim", 6); loft(b, [(-.82, 1.32, .1, .04), (-.55, 1.27, .19, .07), (-.2, 1.23, .2, .07), (.0, 1.27, .16, .05)], Mt("fabric", "#26232c"), 14)
    for x in (-.14, .14): b.tube([(x, .52, .97), (x, .95, .86), (x, 1.42, .72)], [.05, .055, .045], CHR, seg=8)
    b.tube([(-.52, 1.5, .5), (-.3, 1.55, .66), (0, 1.52, .7), (.3, 1.55, .66), (.52, 1.5, .5)], .035, DARK, seg=7); [b.tube([(x, 1.5, .5), (x * 1.28, 1.48, .44)], .055, TYR, seg=8) for x in (-.5, .5)]
    for s in (-1, 1): b.tube([(s * .3, 1.55, .66), (s * .42, 1.8, .66)], .016, CHR, seg=5); b.sph(.1, (s * .45, 1.84, .64), DARK, seg=9, rings=6, scale=(1, .7, .3)); b.tube([(s * .16, .62, -.1), (s * .19, .56, -.95)], .055, CHR, seg=8); b.tube([(s * .2, .42, .12), (s * .42, .42, .12)], .035, TYR, seg=6)
    b.push((0, 1.24, 1.18), (math.pi / 2, 0, 0)); b.lathe([(.12, -.02), (.12, .03), (.001, .06)], mt=Mt("lantern", "#e8f6ff", emit=1.), seg=16); b.pop(); b.box((.24, .06, .04), (0, 1.3, -.98), Mt("glow", "#ff3b4e", emit=.9), bevel=.01); b.box((.42, .22, .5), (0, .72, .1), Mt("metal", "#8a8f9c"), bevel=.05); b.box((.4, .06, .56), (0, .86, .1), Mt("glow", "#59e0ff", emit=.6), bevel=.01)
    b.box((.5, .15, .02), (0, .98, -1.1), WHT, r=(.25, 0, 0), bevel=.005); text(b, "KA 03 JK", .1, (0, .98, -1.115), EYE, .008, math.pi); b.done(ground=False, smooth=45); wheel("bike_wheel", .55, .2, 7, True)


# ------------------------------------------------------------------ villagers, in parts that hang on simple bones
def people():
    b = Build("p_torso", 11); b.lathe([tuple(q) for q in cr([(.02, 0), (.36, .01), (.43, .12), (.42, .4), (.37, .7), (.26, .88), (.14, .96), (.004, .98)], 1)], (0, .78, 0), CLOTH, seg=22, squash=.82); b.lathe([(.16, 0), (.2, .02), (.19, .09), (.15, .1)], (0, 1.68, 0), CLOTH, seg=14); b.done(ground=False)
    b = Build("p_dress", 12); b.lathe([(.62, -.52), (.64, -.48), (.52, -.1), (.42, .16), (.41, .3)], (0, .82, 0), CLOTH, seg=22, squash=.86, wind=.05); b.lathe([(.645, -.5), (.65, -.42), (.63, -.41)], (0, .82, 0), Mt("gold", "#f0c46a"), seg=22, squash=.86); b.done(ground=False)
    b = Build("p_scarf", 13); b.tube([(math.cos(a) * .24, 1.68 + .03 * math.sin(a * 2), math.sin(a) * .22) for a in np.arange(14) / 14 * TAU], .085, CLOTH, seg=7, closed=True); b.box((.17, .62, .06), (.14, 1.38, .34), CLOTH, r=(-.12, 0, -.1), bevel=.02); b.done(ground=False)
    b = Build("p_arm", 14); b.tube([(0, .02, 0), (.0, -.2, 0), (0, -.42, 0)], [.135, .12, .115], CLOTH, seg=11); b.sph(.135, (0, .03, 0), CLOTH, seg=11, rings=7); b.done(ground=False)
    b = Build("p_hand", 15); b.sph(.125, (0, -.54, 0), SKIN, seg=11, rings=8, scale=(.95, 1.15, 1)); b.sph(.05, (0, -.5, .11), SKIN, seg=7, rings=5); b.done(ground=False, ao=None)
    b = Build("p_leg", 16); b.tube([(0, .05, 0), (0, -.36, 0)], [.17, .145], CLOTH, seg=11); b.done(ground=False)
    b = Build("p_shin", 17); b.tube([(0, .02, 0), (0, -.3, 0)], [.145, .13], CLOTH, seg=11); b.done(ground=False)
    b = Build("p_shoe", 18); loft(b, [(-.16, -.32, .09, .07), (-.1, -.31, .14, .1), (.06, -.33, .155, .09), (.2, -.345, .13, .075), (.27, -.355, .07, .045)], Mt("gloss", "#ffffff"), 12); b.done(ground=False, ao=None)
    b = Build("p_head", 19); b.sph(.56, (0, 0, 0), SKIN, seg=24, rings=18, scale=(1, .96, .95)); [b.sph(.12, (s * .55, -.04, -.02), SKIN, seg=9, rings=7, scale=(.55, 1, .8)) for s in (-1, 1)]; b.sph(.055, (0, -.07, .55), SKIN, seg=8, rings=6); b.cyl(.15, .15, .22, (0, -.68, 0), SKIN, seg=12); b.done(ground=False, ao=None)
    b = Build("p_face", 20)
    for s in (-1, 1): b.sph(.082, (s * .2, .03, .485), EYE, seg=12, rings=8, scale=(.85, 1.2, .5)); b.sph(.026, (s * .2 + .03, .075, .53), Mt("glow", "#ffffff", emit=.6), seg=6, rings=4); b.sph(.075, (s * .33, -.12, .425), Mt("flat", "#f08a7e"), seg=9, rings=5, scale=(1, .55, .35)); b.tube([(s * .12, .2, .5), (s * .2, .225, .485), (s * .28, .2, .46)], .02, Mt("flat", "#3a2620"), seg=5)
    b.tube([(math.sin(a) * .13, -.13 - math.cos(a) * .06, .53) for a in np.linspace(-1.1, 1.1, 7)], .016, Mt("flat", "#7a3028"), seg=5); b.done(ground=False, ao=None)
    H = Mt("skin", "#ffffff"); r = random.Random(3)
    b = Build("hair1", 21); b.sph(.6, (0, .05, -.03), H, (-.4, 0, 0), seg=20, rings=8, y0=-.02); [b.tube([(x, .52, .16), (x * 1.3 + .03, .46, .42), (x * 1.6 + .08, .27, .56)], [.12, .125, .025], H, seg=8) for x in (-.28, -.1, .08, .25)]; b.done(ground=False, ao=None)                          # short, fringe
    b = Build("hair2", 22); b.sph(.61, (0, .04, -.04), H, (-.42, 0, 0), seg=20, rings=8, y0=-.05); [b.tube([(s * .04, .55, .25), (s * .3, .42, .42), (s * .53, .08, .26)], [.05, .1, .04], H, seg=8) for s in (-1, 1)]; b.sph(.27, (0, .63, -.22), H, seg=13, rings=9); b.tube([(math.cos(a) * .2, .5, -.2 + math.sin(a) * .2) for a in np.arange(10) / 10 * TAU], .05, Mt("flat", "#ff6f91"), seg=5, closed=True); b.done(ground=False, ao=None)      # bun
    b = Build("hair3", 23); b.sph(.62, (0, .04, -.05), H, (-.42, 0, 0), seg=20, rings=9, y0=-.1); [b.tube([(s * .02, .56, .28), (s * .3, .44, .42), (s * .54, .1, .24)], [.05, .11, .05], H, seg=8) for s in (-1, 1)]; b.tube([(0, .1, -.5), (.02, -.4, -.6), (.0, -.85, -.55), (.02, -1.25, -.5)], [.24, .18, .14, .05], H, seg=10, mod=lambda i, a: 1 + .12 * math.sin(i * 3)); b.tube([(math.cos(a) * .12, -1.02, -.53 + math.sin(a) * .12) for a in np.arange(9) / 9 * TAU], .045, Mt("flat", "#ffd34d"), seg=5, closed=True); b.done(ground=False, ao=None)  # braid
    b = Build("hair4", 24); [b.sph(r.uniform(.16, .23), (math.cos(a) * math.cos(e) * .5, .12 + math.sin(e) * .5, math.sin(a) * math.cos(e) * .48 - .04), H, seg=8, rings=6) for e, n in ((.12, 11), (.62, 9), (1.15, 5)) for a in [i / n * TAU + e for i in range(n)] if not (e < .3 and .7 < a % TAU < 2.4)]; b.done(ground=False, ao=None)                                  # curls
    b = Build("hair5", 25); b.sph(.615, (0, .03, -.05), H, (-.42, 0, 0), seg=20, rings=9, y0=-.1); b.tube([(-.36, .44, .3), (-.05, .46, .48), (.32, .3, .5), (.5, .08, .32)], [.06, .13, .12, .05], H, seg=8); [b.tube([(s * .42, .12, -.18), (s * .6, -.3, -.16), (s * .52, -.72, -.1), (s * .46, -.95, -.02)], [.2, .19, .15, .04], H, seg=9) for s in (-1, 1)]; b.tube([(-.35, -.2, -.42), (0, -.5, -.52), (.35, -.2, -.42)], .24, H, seg=9); b.done(ground=False, ao=None)   # long
    b = Build("hat1", 26); T = Mt("thatch", "#ffe7a8", tile=1.); b.push((0, .1, -.04), (-.16, 0, 0)); b.lathe([(1.02, .12), (.98, .17), (.6, .24), (.54, .5), (.4, .62), (.001, .65)], mt=T, seg=24); b.lathe([(.4, .2), (1.02, .12)], mt=T, seg=24); b.lathe([(.61, .23), (.585, .34)], mt=Mt("fabric", "#e0485a"), seg=24); b.pop(); b.done(ground=False, ao=None)                              # straw hat
    b = Build("hat2", 27); b.push((0, .02, 0), (-.3, 0, 0)); b.sph(.63, (0, .08, -.02), CLOTH, seg=20, rings=8, y0=.02); b.sph(.15, (0, .74, -.02), WHT, seg=10, rings=7); b.lathe([(.64, .06), (.69, .1), (.69, .22), (.63, .26)], mt=WHT, seg=22); b.pop(); b.done(ground=False, ao=None)                                                     # woolly hat
    b = Build("hat3", 28); b.sph(.62, (0, .06, -.03), CLOTH, (-.3, 0, 0), seg=20, rings=7, y0=.02); b.push((0, .27, .44), (.05, 0, 0)); b.lathe([(.001, .03), (.4, .02), (.42, 0), (.4, -.02), (.001, -.01)], mt=CLOTH, seg=18, squash=1.0); b.pop(); b.done(ground=False, ao=None)                                    # cap


def animals():
    W, BLK, PNK, HRN = Mt("flat", "#fbf6ee"), Mt("flat", "#3a302e"), Mt("flat", "#f3aca8"), Mt("flat", "#ead9b8")
    def eyes(b, x, y, z, r=.07): [(b.sph(r, (s * x, y, z), EYE, seg=9, rings=7), b.sph(r * .35, (s * x + r * .4 * s, y + r * .5, z + r * .6), Mt("glow", "#ffffff", emit=.5), seg=5, rings=4)) for s in (-1, 1)]
    b = Build("cow_body", 31); loft(b, [(-1.35, 1.55, .25, .3), (-1.2, 1.52, .58, .58), (-.6, 1.48, .72, .7), (.2, 1.5, .72, .68), (.85, 1.6, .58, .6), (1.15, 1.75, .36, .42)], W, 22); r = random.Random(2)
    for x, y, z, k in ((.6, 1.75, .3, .42), (-.62, 1.5, -.5, .5), (.55, 1.35, -.9, .36), (-.5, 1.85, .6, .3), (.1, 2.12, -.3, .4)): b.sph(k, (x, y, z), BLK, seg=12, rings=8, scale=(.42 if abs(x) > .3 else 1, .9 if abs(x) > .3 else .25, 1.1))
    b.sph(.3, (0, .95, -.65), PNK, seg=12, rings=8, scale=(1, .7, 1)); b.done(ground=False)
    b = Build("cow_head", 32); loft(b, [(-.35, .0, .28, .3), (0, .05, .4, .4), (.4, 0, .36, .34), (.62, -.08, .3, .26)], W, 18); loft(b, [(.52, -.1, .3, .25), (.72, -.13, .33, .25), (.86, -.13, .25, .18)], PNK, 16); [b.sph(.045, (s * .13, -.08, .88), BLK, seg=6, rings=5) for s in (-1, 1)]; b.sph(.32, (.2, .22, .18), BLK, seg=12, rings=8, scale=(.8, .7, .9)); eyes(b, .3, .16, .42)
    for s in (-1, 1): b.sph(.2, (s * .5, .15, -.02), W, seg=10, rings=6, scale=(1.25, .55, .5)); b.tube([(s * .2, .36, 0), (s * .34, .56, .02), (s * .3, .74, .08)], [.08, .06, .015], HRN, seg=7)
    b.lathe([(.05, .1), (.13, 0), (.15, -.14), (.001, -.14)], (0, -.42, .1), BR, seg=10); b.done(ground=False)
    b = Build("cow_leg", 33); b.tube([(0, .1, 0), (0, -.45, 0), (0, -.85, 0)], [.23, .16, .15], W, seg=10); b.cyl(.17, .16, .16, (0, -.98, 0), BLK, seg=10); b.done(ground=False)
    b = Build("cow_tail", 34); b.tube([(0, 0, 0), (0, -.3, -.18), (0, -.8, -.16)], [.06, .045, .035], W, seg=6); b.sph(.12, (0, -.92, -.14), BLK, seg=8, rings=6, scale=(.8, 1.4, .8)); b.done(ground=False, ao=None)
    # rabbit, deer, duck, penguin: single meshes
    F, F2 = hexc("#c9a27c"), hexc("#fff3e2")
    b = Build("rabbit", 35); m = Mt("flat", "#ffffff"); loft(b, [(-.42, .3, .12, .14), (-.3, .34, .26, .28), (0, .34, .27, .29), (.24, .36, .2, .22), (.34, .4, .1, .12)], m, 14, belly=(F, F2)); b.sph(.22, (0, .68, .34), Mt("flat", "#c9a27c"), seg=14, rings=10, scale=(.95, .95, 1.05)); b.sph(.1, (0, .62, .52), Mt("flat", "#fff3e2"), seg=9, rings=6); b.sph(.03, (0, .665, .615), PNK, seg=6, rings=4); eyes(b, .16, .73, .46, .042); b.sph(.12, (0, .38, -.48), Mt("flat", "#fff8ee"), seg=9, rings=7)
    for s in (-1, 1): b.tube([(s * .08, .82, .28), (s * .12, 1.05, .2), (s * .14, 1.28, .16)], [.06, .075, .02], Mt("flat", "#c9a27c"), seg=7); b.sph(.1, (s * .13, .1, .24), Mt("flat", "#e9d3b8"), seg=8, rings=5, scale=(.8, .7, 1.4)); b.sph(.13, (s * .2, .12, -.2), Mt("flat", "#c9a27c"), seg=8, rings=5, scale=(.8, .8, 1.6))
    b.done()
    D1, D2 = hexc("#c98a55"), hexc("#fbe8cf"); DM = Mt("flat", "#c98a55")
    b = Build("deer", 36); loft(b, [(-.95, 1.75, .16, .2), (-.8, 1.72, .38, .4), (-.2, 1.65, .42, .42), (.45, 1.68, .4, .44), (.8, 1.8, .26, .32)], m, 18, belly=(D1, D2)); b.tube([(0, 1.85, .7), (0, 2.3, 1.0), (0, 2.75, 1.15)], [.26, .19, .16], DM, seg=11); loft(b, [(.95, 2.86, .14, .16), (1.15, 2.9, .22, .23), (1.4, 2.82, .17, .17), (1.6, 2.76, .11, .1)], DM, 14); b.sph(.06, (0, 2.8, 1.7), EYE, seg=8, rings=5); eyes(b, .19, 2.94, 1.26, .055)
    for s in (-1, 1):
        for z in (.55, -.68): b.tube([(s * .22, 1.6, z), (s * .22, .85, z - .04), (s * .22, .12, z)], [.14, .075, .06], DM, seg=8); b.cyl(.08, .07, .13, (s * .22, 0, z), BLK, seg=8)
        b.sph(.15, (s * .32, 3.02, 1.02), DM, seg=9, rings=6, scale=(1.3, .55, .5)); A = Mt("grain", "#e6cfa8"); b.tube([(s * .1, 3.06, 1.08), (s * .3, 3.45, .98), (s * .55, 3.7, .95), (s * .6, 4.05, 1.1)], [.05, .045, .035, .012], A, seg=6); b.tube([(s * .3, 3.45, .98), (s * .28, 3.75, 1.15)], [.035, .01], A, seg=5); b.tube([(s * .55, 3.7, .95), (s * .8, 3.92, .85)], [.03, .01], A, seg=5)
    r = random.Random(4); [b.sph(.05, (s * (.4 - .02 * abs(i)), 1.85 + r.uniform(-.1, .12), i * .24), Mt("flat", "#fff3df"), seg=6, rings=4, scale=(.5, 1, 1)) for s in (-1, 1) for i in range(-3, 3)]; b.sph(.12, (0, 1.88, -.98), Mt("flat", "#fff6ea"), seg=8, rings=6, scale=(.8, 1.3, .7)); b.done()
    b = Build("duck", 37); loft(b, [(-.62, .34, .05, .04), (-.42, .2, .22, .16), (0, .12, .33, .24), (.3, .16, .26, .24), (.44, .24, .12, .14)], Mt("flat", "#ffffff"), 16); b.sph(.2, (0, .58, .4), Mt("gloss", "#2f8f62"), seg=13, rings=9); b.lathe([(.12, 0), (.14, .05), (.12, .1)], (0, .34, .36), Mt("flat", "#ffffff"), seg=12); b.sph(.1, (0, .54, .62), Mt("gloss", "#f2a52e"), seg=9, rings=6, scale=(.9, .42, 1.3)); eyes(b, .14, .64, .5, .034); [b.sph(.2, (s * .27, .2, -.04), Mt("flat", "#cdbfae"), seg=10, rings=7, scale=(.4, .8, 1.5)) for s in (-1, 1)]; b.done(ground=False)
    b = Build("penguin", 38); P1, P2 = hexc("#39435c"), hexc("#ffffff"); b.lathe([tuple(q) for q in cr([(.02, 0), (.34, .02), (.42, .3), (.38, .7), (.3, 1.0), (.27, 1.2), (.19, 1.38), (.004, 1.46)], 2)], (0, .06, 0), Mt("flat", "#39435c"), seg=22); b.sph(.36, (0, .52, .14), Mt("flat", "#ffffff"), seg=18, rings=12, scale=(.98, 1.25, .95)); b.sph(.2, (0, 1.2, .1), Mt("flat", "#ffffff"), seg=12, rings=9, scale=(1, .85, .9)); b.cyl(.07, .01, .2, (0, 1.17, .27), Mt("gloss", "#ffab3d"), (math.pi / 2, 0, 0), seg=9); eyes(b, .11, 1.28, .25, .038); [(b.sph(.2, (s * .42, .66, 0), Mt("flat", "#39435c"), rr=(0, 0, s * .25), seg=10, rings=7, scale=(.3, 1.5, .8)), b.sph(.14, (s * .16, .05, .14), Mt("gloss", "#ffab3d"), seg=9, rings=5, scale=(.9, .35, 1.4))) for s in (-1, 1)]; b.done()
    b = Build("crab", 39); R = Mt("gloss", "#f26a4b"); b.sph(.34, (0, .28, 0), R, seg=14, rings=9, scale=(1.25, .62, .95)); [(b.tube([(s * .14, .42, .18), (s * .15, .6, .22)], .03, R, seg=6), b.sph(.06, (s * .15, .63, .23), EYE, seg=8, rings=6), b.tube([(s * .38, .3, .16), (s * .62, .3, .36), (s * .6, .36, .52)], [.06, .06, .05], R, seg=6), b.sph(.14, (s * .54, .4, .64), R, seg=10, rings=7, scale=(.8, .7, 1.2)), [b.tube([(s * .36, .24, z), (s * .62, .3, z * 1.4), (s * .72, .02, z * 1.6)], [.04, .035, .015], R, seg=5) for z in (-.2, 0, .14)]) for s in (-1, 1)]; b.done()
    # flying and swimming things: the "wind" value marks how far a point flaps or bends
    b = Build("bird", 41); m = Mt("flat", "#ffffff"); loft(b, [(-.5, .02, .06, .02), (-.3, 0, .08, .06), (0, 0, .13, .12), (.26, .03, .09, .09), (.36, .04, .04, .04)], m, 9); b.cyl(.03, .004, .12, (0, .03, .36), Mt("flat", "#f2a52e"), (math.pi / 2, 0, 0), seg=5)
    for s in (-1, 1): V = [(s * .08, .04, .2), (s * .08, .04, -.14), (s * .55, .06, .2), (s * .55, .05, -.12), (s * 1.05, .04, -.06), (s * 1.02, .04, -.16)]; f = [[0, 2, 3, 1], [2, 4, 5, 3]]; w = [0, 0, .5, .5, 1, 1]; b.raw(V, [q if s > 0 else q[::-1] for q in f], m, wind=w); b.raw(V, [q[::-1] if s > 0 else q for q in f], m, wind=w)
    b.done(ao=None)
    for n, c in (("butter1", "wingA"), ("butter2", "wingB"), ("butter3", "wingC")):
        b = Build(n, 42); [b.card(c, (s * .24, 0, 0), (s, 0, 0), (0, 0, 1), .46, .52, nrm=(0, 1, 0), wind=(0, 1, 1, 0), flip=False) for s in (1, -1)]; b.done(ao=None)
    for n, c1, c2 in (("koi1", "#ff7a3c", "#ffffff"), ("koi2", "#fff6ea", "#ff5a4a")):
        b = Build(n, 43); Z = [-.55, -.35, -.05, .3, .5, .62]; loft(b, [(-.55, 0, .02, .05), (-.35, 0, .05, .08), (-.05, 0, .12, .13), (.3, 0, .13, .13), (.5, 0, .09, .09), (.62, 0, .03, .03)], Mt("gloss", c1), 10, belly=(hexc(c1), hexc(c2)), wind=np.repeat([.8, .5, .2, 0, 0, 0], 10)); [b.sph(.09, (x, .1, z), Mt("gloss", c2), seg=7, rings=4, scale=(.8, .35, 1.2)) for x, z in ((.03, .1), (-.03, -.12))]
        V = [(0, .0, -.5), (0, .16, -.85), (0, -.12, -.82), (0, .1, .1), (0, .22, -.02), (0, .1, -.2)]; f = [[0, 1, 2], [3, 4, 5]]; b.raw(V, f + [q[::-1] for q in f], Mt("gloss", c2), wind=[.8, 1, 1, .1, .15, .3]); [b.raw([(s * .1, -.04, .22), (s * .32, -.08, .06), (s * .12, -.05, .04)], [[0, 1, 2], [2, 1, 0]], Mt("gloss", c2)) for s in (-1, 1)]; b.done(ao=None)
    # sky whale: swims slowly between the islands
    b = Build("whale", 51); C1, C2 = hexc("#5d86c9"), hexc("#eaf3ff"); S = [(-8.6, .5, .22, .12), (-7.4, .4, .5, .42), (-5.4, .2, 1.05, .95), (-2.6, 0, 1.9, 1.75), (.6, 0, 2.45, 2.2), (3.4, .05, 2.4, 2.1), (5.6, .1, 1.85, 1.5), (6.8, .1, 1.1, .85), (7.25, .1, .35, .3)]; loft(b, S, Mt("flat", "#ffffff"), 30, belly=(C1, C2), pw=2.3, wind=np.repeat([1, .85, .6, .3, .1, 0, 0, 0, 0], 30)); bl = Mt("flat", "#6d95d6")
    for s in (-1, 1):
        T = cr([(s * 1.2, -.75, 3.0), (s * 2.6, -1.1, 2.3), (s * 4.3, -1.45, .9), (s * 5.7, -1.6, -.7), (s * 6.4, -1.6, -1.7)], 2); n = len(T); R = np.interp(np.linspace(0, 1, n), [0, .25, .55, .85, 1], [.8, 1.0, .78, .42, .05]); b.tube(T, list(R), bl, seg=12, sq=(.2, 1.), wind=[.05 + .4 * i / n for i in range(n)])
        T = cr([(s * -.1, .5, -7.9), (s * .9, .56, -8.6), (s * 2.1, .64, -9.4), (s * 3.2, .74, -10.4)], 2); n = len(T); b.tube(T, list(np.interp(np.linspace(0, 1, n), [0, .3, .65, 1], [.55, .78, .6, .05])), bl, seg=12, sq=(.16, 1.), wind=[1.] * n); b.sph(.17, (s * 2.05, .0, 5.0), EYE, seg=14, rings=10); b.sph(.06, (s * 2.16, .09, 5.08), Mt("glow", "#ffffff", emit=1.), seg=6, rings=5)
    r = random.Random(9)
    for i in range(46): t, a = r.uniform(-6, 5.6), r.uniform(.35, math.pi - .35); k = int(np.searchsorted([q[0] for q in S], t)); u = (t - S[k - 1][0]) / (S[k][0] - S[k - 1][0]); rx, ry, y = [lerp(S[k - 1][j], S[k][j], u) for j in (2, 3, 1)]; b.sph(r.uniform(.05, .13), (math.cos(a) * rx * .99, y + math.sin(a) * ry * .99, t), Mt("glow", "#dff4ff", emit=.9), seg=6, rings=4, wind=None) if False else b.sph(r.uniform(.05, .13), (math.cos(a) * rx * .97, y + math.sin(a) * ry * .97, t), Mt("glow", "#dff4ff", emit=.9), seg=6, rings=4)
    b.done(ground=False, ao=(12, 3), ao_min=.6)


BR = Mt("gold", "#d9a441")


def life():
    group("Vehicles"); car(); bike(); group("Villagers"); people(); group("Animals"); animals()


if __name__ == "__main__":
    life(); export("/home/claude/wip/life.pack")
