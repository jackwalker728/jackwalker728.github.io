/* The land: seven regions around Singleton HQ, one river, lakes, a waterfall valley, curved roads with bridges, and everything that grows.
   Pure data, no drawing. The same seed always gives the same land, whatever the quality level. */
import { hash, rng, clamp, lerp, sstep, TAU } from "./core.js";

export const WR = 300, HS = 320, HN = 641;            // playable radius, half size of the height grid (1 m cells)
export const REG = [
  { id: "spring", name: "Spring Vale", sub: "cherry blossom and quiet water", color: "#f58fb6", icon: "🌸" },
  { id: "forest", name: "Emerald Falls", sub: "old trees, moss and falling water", color: "#3f9d5b", icon: "🌿" },
  { id: "lagoon", name: "Coral Lagoon", sub: "palms, white sand, warm sea", color: "#2fb7c9", icon: "🌴" },
  { id: "desert", name: "Amber Desert", sub: "dunes, stone arches and an oasis", color: "#e0a04a", icon: "🏜️" },
  { id: "autumn", name: "Maple Woods", sub: "a forest that is always October", color: "#e2742f", icon: "🍁" },
  { id: "snow", name: "Frost Peaks", sub: "snow pines and northern lights", color: "#8fc4ea", icon: "❄️" },
  { id: "glow", name: "Glow Hollow", sub: "giant mushrooms and fireflies", color: "#a47cf0", icon: "🍄" }
];
// where each project feels at home; anything new goes to the emptiest region
const HOME = { "my-gecko": 1, "retro-arcade": 1, "egg-celeration": 1, kaatru: 2, "chroma-crate-clear": 2, mailbox: 2, "wasteland-chorus": 3, "big-temple": 3, heap: 3, "apple-verse": 4, reverse: 4, pitch: 4, "get-up": 5, morphrush: 5, magzzele: 5, sector404: 6, dealloc: 6, "circuit-smasher": 6 };

function noise2(seed) {
  const R = rng(seed), P = new Uint8Array(512), G = new Float32Array(512); for (let i = 0; i < 256; i++) P[i] = i;
  for (let i = 255; i > 0; i--) { const j = Math.floor(R() * (i + 1)), t = P[i]; P[i] = P[j]; P[j] = t; } for (let i = 0; i < 256; i++) { P[i + 256] = P[i]; const a = R() * TAU; G[i * 2] = Math.cos(a); G[i * 2 + 1] = Math.sin(a); }
  const n = (x, y) => {
    const X = Math.floor(x), Y = Math.floor(y), u = x - X, v = y - Y, i = X & 255, j = Y & 255, a = P[P[i] + j] * 2, b = P[P[i + 1] + j] * 2, c = P[P[i] + j + 1] * 2, d = P[P[i + 1] + j + 1] * 2;
    const s = u * u * u * (u * (u * 6 - 15) + 10), t = v * v * v * (v * (v * 6 - 15) + 10), p = G[a] * u + G[a + 1] * v, q = G[b] * (u - 1) + G[b + 1] * v, r = G[c] * u + G[c + 1] * (v - 1), w = G[d] * (u - 1) + G[d + 1] * (v - 1);
    const e = p + (q - p) * s; return (e + (r + (w - r) * s - e) * t) * 1.5;
  };
  const f = (x, y, o = 3) => { let s = 0, a = .55, k = 1; for (let i = 0; i < o; i++) { s += n(x * k + i * 17.3, y * k - i * 9.1) * a; a *= .5; k *= 2.03; } return s; };
  return { n, f };
}

export function makeLand(seed, items, padList = []) {
  const S = k => rng(hash(seed + "|" + k)), R = S("plan"), rr = (a, b) => a + R() * (b - a);
  const N = noise2(hash(seed + "|noise")), phi = R() * TAU, SEC = TAU / 6, ang = i => phi + (i - 1) * SEC, pol = (a, d) => ({ x: Math.cos(a) * d, z: Math.sin(a) * d });

  const anchors = [];      // the sights keep their own region around them
  /* ---------- which region is this? ---------- */
  function reg(x, z, W) {
    const d = Math.hypot(x, z), n1 = N.f(x * .013, z * .013, 2), n2 = N.f(x * .011 + 40, z * .011 - 17, 3), ws = 1 - sstep(76, 100, d + n1 * 20), a = Math.atan2(z, x) + n2 * .34 * sstep(40, 130, d) * (1 - .5 * sstep(300, 500, d));
    const q = (((a - phi) / SEC) % 6 + 6) % 6, i = Math.floor(q), f = q - i, bw = Math.min(.45, 11 / (SEC * Math.max(d, 30))), t = sstep(.5 - bw, .5 + bw, f);
    W.fill(0); W[0] = ws; W[1 + i % 6] += (1 - ws) * (1 - t); W[1 + (i + 1) % 6] += (1 - ws) * t;
    for (const k of anchors) { const q = 1 - sstep(k.a, k.b, Math.hypot(x - k.x, z - k.z)); if (q > 0) for (let j = 0; j < 7; j++) W[j] = lerp(W[j], j === k.reg ? 1 : 0, q); } return W;
  }

  /* ---------- fixed sights ---------- */
  const lk = (id, rg, da, d, r, depth, beach, res) => ({ id, reg: rg, ...pol(ang(rg) + da, d), R: r, depth, beach, res: res || r + 8, p: R() * TAU, q: R() * TAU });
  const falls = { id: "falls", reg: 1, ...pol(ang(1), 196) }; falls.yaw = Math.atan2(-falls.x, -falls.z);
  const lakes = [lk("lagoon", 2, 0, 200, 43, 3.4, 17, 58), lk("oasis", 3, rr(-.1, .1), 196, 12, 1.7, 7), lk("maplepond", 4, rr(-.1, .1), 178, 15, 1.9, 7), lk("frozen", 5, rr(-.08, .08), 182, 23, 1.6, 7), lk("glowpond", 6, rr(-.08, .08), 180, 14, 1.8, 7), lk("lotus", 0, 0, 0, 10.5, 1.5, 5, 17), lk("mouth", 2, 0, 251, 25, 2.8, 13, 34)];
  Object.assign(lakes[5], pol(ang(1) + SEC * 2.45 + rr(-.25, .25), 43));
  anchors.push({ x: falls.x, z: falls.z, a: 58, b: 84, reg: 1 }); for (const l of lakes) if (l.id !== "mouth") anchors.push({ x: l.x, z: l.z, a: l.R + 9, b: l.R + 32, reg: l.reg });
  const lakeR = (l, a) => l.R * (1 + .11 * Math.sin(2 * a + l.p) + .07 * Math.sin(3 * a + l.q) + .035 * Math.sin(5 * a + l.p * 2));
  const toFalls = (x, z) => { const c = Math.cos(falls.yaw), s = Math.sin(falls.yaw), dx = x - falls.x, dz = z - falls.z; return [dx * c - dz * s, dx * s + dz * c]; }, fromFalls = (x, z) => { const c = Math.cos(falls.yaw), s = Math.sin(falls.yaw); return { x: falls.x + x * c + z * s, z: falls.z - x * s + z * c }; };

  /* the river: out of the falls pool, past the edge of Spring Vale, into the lagoon */
  const river = []; {
    const o = fromFalls(17, 13), o2 = fromFalls(30, 25), C = [o, o2, pol(ang(1) + .3, 134 + rr(-6, 6)), pol(ang(1) + .48, 115 + rr(-5, 5)), pol(ang(1) + .66, 121 + rr(-6, 6)), pol(ang(1) + .8, 137 + rr(-5, 5)), pol(ang(2) - .13, 150), pol(ang(2) - .06, 172)];
    const P = [{ x: 2 * C[0].x - C[1].x, z: 2 * C[0].z - C[1].z }, ...C, C[C.length - 1]];
    for (let i = 1; i < P.length - 2; i++) for (let k = 0; k < 16; k++) { const t = k / 16, [a, b, c, d] = [P[i - 1], P[i], P[i + 1], P[i + 2]], g = q => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t * t * t); river.push({ x: g("x"), z: g("z") }); }
    river.forEach((p, i) => { const a = river[Math.max(0, i - 1)], b = river[Math.min(river.length - 1, i + 1)], l = Math.hypot(b.x - a.x, b.z - a.z) || 1; p.dx = (b.x - a.x) / l; p.dz = (b.z - a.z) / l; p.w = 3.9 + 1.1 * Math.sin(i * .21 + phi) + 1.6 * sstep(river.length - 18, river.length, i); });
  }
  const riverD = (x, z) => { let m = 1e9, k = 0; for (let i = 0; i < river.length; i += 2) { const d = (river[i].x - x) ** 2 + (river[i].z - z) ** 2; if (d < m) { m = d; k = i; } } return [Math.sqrt(m), k]; };

  /* ---------- zones ---------- */
  const zones = [{ kind: "home", id: "home", title: "Singleton HQ", sub: "Start here", x: 0, z: 0, r: 8, color: "#d43c55", reg: 0 }];
  const V = (id, title, sub, icon, reg, p, r, extra) => { const z = { kind: "vista", id, title, sub, icon, reg, ...p, r, color: REG[reg].color, ...extra }; zones.push(z); return z; };
  const L = id => lakes.find(l => l.id === id), shore = (l, da, off) => { const a = Math.atan2(-l.z, -l.x) + da; const r = lakeR(l, a) + off; return { x: l.x + Math.cos(a) * r, z: l.z + Math.sin(a) * r }; };
  V("falls", "Whispering Falls", "Sit on the deck and breathe", "💦", 1, fromFalls(0, 34), 6);
  V("cloud", "Cloud Garden", "Ride the wind up to the island", "☁️", 6, pol(ang(1) - SEC * .5, 100), 6);
  V("pier", "Sunset Pier", "Boats, crabs and warm water", "⛵", 2, shore(L("lagoon"), -.62, 15), 6);
  V("oasis", "Palm Oasis", "Shade in the middle of the dunes", "🌴", 3, shore(L("oasis"), rr(-.4, .4), 9), 5.5);
  V("maplepond", "Mirror Pond", "Red leaves on still water", "🍁", 4, shore(L("maplepond"), rr(-.4, .4), 9), 5.5);
  V("frozen", "Frozen Lake", "Go on, slide", "⛸️", 5, shore(L("frozen"), rr(-.4, .4), 9), 5.5);
  V("ring", "Mushroom Ring", "Best seen at night", "✨", 6, shore(L("glowpond"), rr(-.4, .4), 9), 5.5);
  const cloud = zones.find(z => z.id === "cloud"), cd = Math.hypot(cloud.x, cloud.z), sky = { x: cloud.x * (1 + 27 / cd), z: cloud.z * (1 + 27 / cd), y: 44, R: 19, model: "skyisle" };
  {
    const RZ = S("zones"), rz = (a, b) => a + RZ() * (b - a), cnt = [0, 0, 0, 0, 0, 0, 0], list = items.map(o => ({ ...o, reg: ["skills", "hobbies", "journey"].includes(o.kind) ? 0 : HOME[o.p?.id || o.kind] ?? -1 }));
    list.forEach(o => o.reg >= 0 && cnt[o.reg]++); list.forEach(o => { if (o.reg < 0) { let b = 1; for (let i = 2; i < 7; i++) if (cnt[i] < cnt[b]) b = i; o.reg = b; cnt[b]++; } });
    const W = new Float32Array(7);
    for (const o of list.sort(() => RZ() - .5)) {
      let best = null, bs = -1e9;
      for (let t = 0; t < 420; t++) {
        const a = o.reg ? ang(o.reg) + rz(-.47, .47) : RZ() * TAU, d = o.reg ? Math.sqrt(rz(112 * 112, o.reg === 2 ? 238 * 238 : 272 * 272)) : rz(46, 66), x = Math.cos(a) * d, z = Math.sin(a) * d; if (reg(x, z, W)[o.reg] < .8) continue;
        let s = 1e9; for (const q of zones) s = Math.min(s, Math.hypot(q.x - x, q.z - z) - q.r - o.r - 24);
        for (const l of lakes) s = Math.min(s, (Math.hypot(l.x - x, l.z - z) - l.res - o.r - 5) * 2);
        const [fx, fz] = toFalls(x, z); if (o.p?.id === "kaatru") s -= Math.abs(Math.hypot(lakes[0].x - x, lakes[0].z - z) - lakes[0].R - 24) * .5; s = Math.min(s, (Math.hypot(fx, (fz + 12) * .95) - 66 - o.r) * 2, (riverD(x, z)[0] - o.r - 13) * 2, (Math.hypot(x - sky.x, z - sky.z) - 12) * 2);
        if (s > bs) { bs = s; best = { x, z }; } if (s > 26 && t > 60) break;
      }
      Object.assign(o, best || pol(ang(o.reg || 1), 150)); zones.push(o);
    }
  }

  /* ---------- roads: shortest network that avoids water and cliffs, then bent into gentle curves ---------- */
  const segs = []; { const W = new Float32Array(7);
    const bad = (P, a, b) => { let c = 0; for (let i = 0; i < P.length; i += 2) { const p = P[i];
      for (const l of lakes) { const d = Math.hypot(l.x - p.x, l.z - p.z) - l.R * 1.16 - 6; if (d < 0) c += 6 - d; } const [fx, fz] = toFalls(p.x, p.z), fd = Math.hypot(fx, fz); if (fz < 27 && fd < 62) c += 30; else if (fd < 26) c += 20;
      for (const z of zones) if (z !== a && z !== b) { const d = Math.hypot(z.x - p.x, z.z - p.z) - z.r - 9; if (d < 0) c += 4 - d; } const [rd, k] = riverD(p.x, p.z); if (rd < 13) { const dir = Math.abs((b.x - a.x) * river[k].dx + (b.z - a.z) * river[k].dz) / (Math.hypot(b.x - a.x, b.z - a.z) || 1); c += .8 + dir * dir * 5; } const pd = Math.hypot(p.x, p.z); if (pd > WR - 14) c += 10; if (pd > 238 && reg(p.x, p.z, W)[2] > .3) c += (pd - 236) * .7; } return c; };
    const curve = (a, b, k) => { const dx = b.x - a.x, dz = b.z - a.z, D = Math.hypot(dx, dz), mx = (a.x + b.x) / 2 - dz * k, mz = (a.z + b.z) / 2 + dx * k, n = Math.max(6, Math.round(D / 1.5)), P = []; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t; P.push({ x: u * u * a.x + 2 * u * t * mx + t * t * b.x, z: u * u * a.z + 2 * u * t * mz + t * t * b.z }); } return P; };
    const cost = new Map(), ck = (i, j) => i < j ? i * 100 + j : j * 100 + i, RC = S("roads");
    const cst = (i, j) => { if (i > j) [i, j] = [j, i]; const k = ck(i, j); if (!cost.has(k)) { const a = zones[i], b = zones[j], D = Math.hypot(a.x - b.x, a.z - b.z); let m = null; if (D > 250) m = { c: 1e6 + D, k: 0 }; else for (const s of [0, .1, -.1, .19, -.19, .29, -.29, .42, -.42, .6, -.6]) { const c = D * (1 + s * s * 1.6) + bad(curve(a, b, s), a, b) * 4 + (s === 0 ? D * .05 : 0) + RC() * 3; if (!m || c < m.c) m = { c, k: s }; } cost.set(k, m); } return cost.get(k); };
    const link = (i, j) => { const a = zones[i], b = zones[j], s = [a, b]; s.P = curve(i < j ? a : b, i < j ? b : a, cst(i, j).k); if (i > j) s.P.reverse(); let l = 0; s.P.forEach((p, q) => { if (q) l += Math.hypot(p.x - s.P[q - 1].x, p.z - s.P[q - 1].z); p.l = l; }); s.len = l; s.i = i; s.j = j; segs.push(s); };
    const inT = [0], rest = zones.map((_, i) => i).slice(1);
    while (rest.length) { let m = null; for (const i of inT) for (const j of rest) { const c = cst(i, j).c; if (!m || c < m.c) m = { i, j, c }; } link(m.i, m.j); inT.push(m.j); rest.splice(rest.indexOf(m.j), 1); }
    // a few extra links so there are loops to drive, only where they are easy
    const hop = (() => { const f = (i, j) => { const D = Array(zones.length).fill(1e9); D[i] = 0; for (let k = 0; k < zones.length; k++) for (const s of segs) { D[s.i] = Math.min(D[s.i], D[s.j] + s.len); D[s.j] = Math.min(D[s.j], D[s.i] + s.len); } return D[j]; }; return f; })();
    const cand = []; for (let i = 0; i < zones.length; i++) for (let j = i + 1; j < zones.length; j++) { const D = Math.hypot(zones[i].x - zones[j].x, zones[i].z - zones[j].z); if (D < 125 && cst(i, j).c < D * 1.5 && !segs.some(s => ck(s.i, s.j) === ck(i, j))) cand.push([i, j, D]); }
    for (let k = 0; k < 7; k++) { let b = null, bs = 2.2; for (const c of cand) { const P = curve(zones[c[0]], zones[c[1]], cst(c[0], c[1]).k); if (P.some((p, q) => q > 5 && q < P.length - 6 && segs.some(s => s.P.some((o, w) => w > 4 && w < s.P.length - 5 && Math.hypot(o.x - p.x, o.z - p.z) < 13)))) { c[2] = 1e9; continue; } const g = hop(c[0], c[1]) / c[2]; if (g > bs) { bs = g; b = c; } } if (!b) break; link(b[0], b[1]); b[2] = 1e9; }
  }
  const onRoad = (s, t, off = 0) => { const P = s.P, l = clamp(t, 0, 1) * s.len; let i = Math.min(P.length - 2, Math.floor(clamp(t, 0, 1) * (P.length - 1))); while (i > 0 && P[i].l > l) i--; while (i < P.length - 2 && P[i + 1].l < l) i++; const a = P[i], b = P[i + 1], f = (l - a.l) / (b.l - a.l || 1), dx = b.x - a.x, dz = b.z - a.z, D = Math.hypot(dx, dz) || 1; return { x: lerp(a.x, b.x, f) - dz / D * off, z: lerp(a.z, b.z, f) + dx / D * off, a: Math.atan2(dx, dz) }; };

  // HQ faces away from the widest gap between its roads; the giant cherry stands in that gap
  { const A = segs.filter(s => s.i === 0 || s.j === 0).map(s => { const p = onRoad(s, s.i === 0 ? Math.min(.9, 16 / s.len) : Math.max(.1, 1 - 16 / s.len)); return Math.atan2(p.x, p.z); }).sort((a, b) => a - b); const lo = Math.atan2(lakes[5].x, lakes[5].z); A.push(lo); A.sort((a, b) => a - b); let g = 0, m = 0; A.forEach((a, i) => { const n = i + 1 < A.length ? A[i + 1] : A[0] + TAU; if (n - a > g) { g = n - a; m = a + g / 2; } }); zones[0].yaw = m + Math.PI; }
  const f1 = { x: Math.sin(zones[0].yaw), z: Math.cos(zones[0].yaw) }, f2 = { x: -Math.cos(ang(1)), z: -Math.sin(ang(1)) }, sunYaw = Math.atan2(f1.x * 1.15 + f2.x, f1.z * 1.15 + f2.z);      // the sun travels on the side that both HQ and the falls face
  const heart = { x: -Math.sin(zones[0].yaw) * 17.5, z: -Math.cos(zones[0].yaw) * 17.5 };

  /* ---------- clearings beside the roads (hangouts, coffee stall) ---------- */
  const pads = []; {
    const RP = S("pads"), W = new Float32Array(7), rdist = (x, z) => { let m = 1e9; for (const s of segs) for (let i = 0; i < s.P.length; i += 2) m = Math.min(m, (s.P[i].x - x) ** 2 + (s.P[i].z - z) ** 2); return Math.sqrt(m); };
    for (const o of padList) { let best = null, bs = -1e9; for (let t = 0; t < 260; t++) { const s = segs[Math.floor(RP() * segs.length)], p = onRoad(s, .12 + RP() * .76), sd = RP() < .5 ? 1 : -1, off = o.r + 6.2 + RP() * 5, x = p.x + Math.cos(p.a) * off * sd, z = p.z - Math.sin(p.a) * off * sd, d = Math.hypot(x, z); if (d > WR - 26) continue; let q = 0; if (o.near) q -= Math.abs(d - o.near) * 1.2; else q += Math.min(0, reg(x, z, W)[o.reg] - .85) * 90;
        for (const n of zones) q += Math.min(0, Math.hypot(n.x - x, n.z - z) - n.r - o.r - 7) * 3; for (const n of pads) q += Math.min(0, Math.hypot(n.x - x, n.z - z) - n.r - o.r - 14) * 3; for (const l of lakes) q += Math.min(0, Math.hypot(l.x - x, l.z - z) - l.R * 1.18 - o.r - 5) * 5; q += Math.min(0, riverD(x, z)[0] - o.r - 9) * 5; const [fx, fz] = toFalls(x, z); q += Math.min(0, Math.hypot(fx, fz) - 62) * 3; q += Math.min(0, Math.hypot(heart.x - x, heart.z - z) - o.r - 13) * 4; q += Math.min(0, rdist(x, z) - o.r - 5) * 6;
        if (q > bs) { bs = q; best = { x, z, yaw: Math.atan2(p.x - x, p.z - z) }; } if (q > -.01) break; } pads.push({ ...o, ...best }); }
  }

  /* ---------- heights ---------- */
  const W = new Float32Array(7), dune = (x, z) => { const a = phi * 1.7, u = x * Math.cos(a) + z * Math.sin(a), v = -x * Math.sin(a) + z * Math.cos(a), w = u * .027 + N.n(v * .011, u * .009) * 1.5 + N.n(v * .03 + 7, u * .012) * .35, f = w - Math.floor(w), m = clamp(.5 + N.n(x * .013 + 9, z * .013) * 1.25, .06, 1.1); return (f < .68 ? sstep(0, .68, f) : 1 - sstep(.68, 1, f)) * m; };
  const ridge = (x, y, o = 3) => { let s = 0, a = .6, k = 1; for (let i = 0; i < o; i++) { s += (1 - Math.abs(N.n(x * k + i * 31, y * k)) * 1.6) * a; a *= .46; k *= 2.1; } return s; };
  const baseH = (x, z) => {
    reg(x, z, W); const d = Math.hypot(x, z); let h = 2.5 + N.f(x * .0135, z * .0135, 3) * 2.6 + N.n(x * .06, z * .06) * .35;
    if (W[0]) h += W[0] * (N.n(x * .022 + 5, z * .022) * .9 - .2); if (W[1]) h += W[1] * (1. + N.f(x * .02, z * .02, 2) * 4.2); if (W[2]) h -= W[2] * (.9 + h * .25);
    if (W[3]) h += W[3] * (.6 + dune(x, z) * 6.4); if (W[4]) h += W[4] * (.7 + N.f(x * .017 + 3, z * .017, 2) * 4.6); if (W[5]) h += W[5] * (3.4 + Math.max(0, ridge(x * .0105, z * .0105, 2) - .45) * 13); if (W[6]) h += W[6] * (.4 + N.f(x * .024 + 8, z * .024, 2) * 3.4);
    for (const l of lakes) { const q = 1 - sstep(l.R + 5, l.R + 48, Math.hypot(x - l.x, z - l.z)); if (q > 0) h = lerp(h, 1.55 + N.n(x * .05, z * .05) * .45, q * .9); }
    if (d > WR - 34) {        // the edge of the world: mountains all round, open sea at the lagoon
      const k = sstep(WR - 34, WR + 62, d), up = 30 * W[0] + 30 * W[1] + 20 * W[3] + 28 * W[4] + 62 * W[5] + 32 * W[6], m = ridge(x * .0085 + 60, z * .0085 - 20, 3); h += k * (up * (.35 + m * .85) - (d > WR + 90 ? sstep(WR + 90, 900, d) * up * .25 : 0)); h = lerp(h, -4.5 - 5 * sstep(WR, WR + 120, d), W[2] * sstep(WR - 62, WR - 18, d) * sstep(.25, .8, W[2]));
    }
    return h;
  };
  const rimA = a => { const e = Math.min(1, Math.abs(a) / 2.129), g = Math.exp(-((a / .2) ** 2)); return [24 - 14.5 * sstep(.5, 1, e) + 1.5 * Math.sin(a * 4.1 + 1) * (1 - e) - 1.7 * g, 16 + 1.3 * Math.sin(a * 5 + .6) + .7 * Math.sin(a * 11) - 1.6 * Math.exp(-((a / .27) ** 2)) + 5.5 * sstep(.62, 1, e)]; };
  const massif = (x, z, h) => { const [lx, lz] = toFalls(x, z), r = Math.hypot(lx, lz); if (r > 78) return h; const a = Math.atan2(lx, -lz), aa = Math.abs(a), [Ht, R0] = rimA(a), side = 1 - sstep(2.02, 2.55, aa); if (side <= 0) return h; const s0 = lerp(R0 + 4.6, R0 - 1.5, sstep(1.92, 2.12, aa)), n = N.f(x * .05, z * .05, 2) * 2.4, stream = Math.exp(-((lx / 3.2) ** 2)) * sstep(R0 + 9, R0 + 12, r) * (1 - sstep(R0 + 20, R0 + 28, r)) * .9; const top = (Ht - .25 + n * sstep(R0 + 11, R0 + 20, r) - stream) * (1 - sstep(R0 + 13, R0 + 54, r)); return lerp(h, Math.max(h, top), sstep(s0, s0 + 4.2, r) * side); };

  const H = new Float32Array(HN * HN), RD = new Float32Array(HN * HN).fill(99), ZD = new Float32Array(HN * HN).fill(99), at = (i, j) => j * HN + i;
  for (let j = 0; j < HN; j++) for (let i = 0; i < HN; i++) { const x = i - HS, z = j - HS; H[at(i, j)] = massif(x, z, baseH(x, z)); }
  const Hraw = (x, z) => { const u = clamp(x + HS, 0, HN - 1.001), v = clamp(z + HS, 0, HN - 1.001), i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, k = at(i, j); return (H[k] * (1 - f) + H[k + 1] * f) * (1 - g) + (H[k + HN] * (1 - f) + H[k + HN + 1] * f) * g; };
  for (const z of zones) { let s = 0; for (let k = 0; k < 9; k++) { const a = k / 8 * TAU, r = k === 8 ? 0 : z.r * .8; s += Hraw(z.x + Math.cos(a) * r, z.z + Math.sin(a) * r); } z.y = clamp(s / 9, z.id === "falls" || z.id === "pier" ? 1.05 : 1.5, 13); if (z.id === "falls" || z.id === "pier") z.y = 1.25; else if (z.kind === "vista" && z.id !== "cloud") z.y = Math.min(z.y, 1.7); }
  // bridges first: they fix the road height where the river is crossed
  const bridges = []; for (const s of segs) for (let i = 0; i < s.P.length - 1; i++) for (let k = 0; k < river.length - 1; k++) {
    const a = s.P[i], b = s.P[i + 1], c = river[k], e = river[k + 1], rx = b.x - a.x, rz = b.z - a.z, qx = e.x - c.x, qz = e.z - c.z, D = rx * qz - rz * qx; if (Math.abs(D) < 1e-6) continue; const t = ((c.x - a.x) * qz - (c.z - a.z) * qx) / D, u = ((c.x - a.x) * rz - (c.z - a.z) * rx) / D; if (t < 0 || t >= 1 || u < 0 || u >= 1) continue;
    const l = a.l + (b.l - a.l) * t, p = onRoad(s, l / s.len), sn = Math.max(.42, Math.abs(Math.sin(p.a) * c.dz - Math.cos(p.a) * c.dx)), need = (c.w + 2.6) / sn * 2, m = need <= 13.4 ? "bridge_s" : "bridge_l", L0 = m === "bridge_s" ? 13 : 20, k2 = clamp(need / L0, .95, 1.6); bridges.push({ x: p.x, z: p.z, yaw: p.a, m, L: L0 * k2, k: k2, h: m === "bridge_s" ? 1 : 1.5, W: 7, y: 1.45, s, l });
  }
  for (const s of segs) {
    const n = s.P.length, raw = s.P.map(p => Hraw(p.x, p.z)), T = Math.max(3, Math.round(11 / 1.5));
    s.P.forEach((p, i) => { let a = 0, c = 0; for (let k = -T; k <= T; k++) { const q = clamp(i + k, 0, n - 1); a += raw[q]; c++; } const t = p.l / s.len, m = Math.sqrt(Math.sin(Math.PI * t)); p.y = Math.max(1.25, lerp(lerp(s[0].y, s[1].y, sstep(0, 1, t)), a / c, m * .8)); });
    for (let it = 0; it < 24; it++) for (let i = 1; i < n - 1; i++) s.P[i].y = (s.P[i - 1].y + s.P[i].y * 2 + s.P[i + 1].y) / 4;
    for (const z of s) s.P.forEach(p => { const d = Math.hypot(p.x - z.x, p.z - z.z); p.y = lerp(z.y, p.y, sstep(z.r, z.r + 9, d)); });
    for (const b of bridges) if (b.s === s) s.P.forEach(p => { p.y = lerp(b.y, p.y, sstep(b.L / 2 + 1, b.L / 2 + 15, Math.abs(p.l - b.l))); });
  }
  { // roads and plazas press the ground flat
    const wS = new Float32Array(HN * HN), hS = new Float32Array(HN * HN), RR = 15;
    for (const s of segs) for (const p of s.P) { const ci = p.x + HS, cj = p.z + HS; for (let j = Math.max(0, Math.ceil(cj - RR)); j <= Math.min(HN - 1, cj + RR); j++) for (let i = Math.max(0, Math.ceil(ci - RR)); i <= Math.min(HN - 1, ci + RR); i++) { const d2 = (i - ci) ** 2 + (j - cj) ** 2; if (d2 > RR * RR) continue; const d = Math.sqrt(d2), k = at(i, j), w = Math.exp(-d2 / 9) + 1e-5; if (d < RD[k]) RD[k] = d; wS[k] += w; hS[k] += w * p.y; } }
    for (let k = 0; k < H.length; k++) if (wS[k]) H[k] = lerp(hS[k] / wS[k], H[k], sstep(4.4, 14.5, RD[k]));
    for (const z of zones) { const q = z.r + 18, ci = z.x + HS, cj = z.z + HS; for (let j = Math.max(0, Math.ceil(cj - q)); j <= Math.min(HN - 1, cj + q); j++) for (let i = Math.max(0, Math.ceil(ci - q)); i <= Math.min(HN - 1, ci + q); i++) { const d = Math.hypot(i - ci, j - cj) - z.r, k = at(i, j); if (d < ZD[k]) ZD[k] = d; if (d < 17) H[k] = lerp(z.y, H[k], sstep(3, 17, d) * (1 - .0 * (RD[k] < 5))); } }
    for (const z of pads) { const q = z.r + 11, ci = z.x + HS, cj = z.z + HS; let a = 0; for (let k = 0; k < 8; k++) a += Hraw(z.x + Math.cos(k * .785) * z.r * .7, z.z + Math.sin(k * .785) * z.r * .7); z.y = Math.max(1.4, a / 8); for (let j = Math.max(0, Math.ceil(cj - q)); j <= Math.min(HN - 1, cj + q); j++) for (let i = Math.max(0, Math.ceil(ci - q)); i <= Math.min(HN - 1, ci + q); i++) { const d = Math.hypot(i - ci, j - cj) - z.r, k = at(i, j); if (d < 10) H[k] = lerp(z.y, H[k], Math.max(sstep(.5, 10, d), 1 - sstep(4, 9, RD[k]))); } }
    { const q = 15, ci = heart.x + HS, cj = heart.z + HS, y = zones[0].y; for (let j = Math.ceil(cj - q); j <= cj + q; j++) for (let i = Math.ceil(ci - q); i <= ci + q; i++) { const d = Math.hypot(i - ci, j - cj), k = at(i, j); H[k] = lerp(y + .35 * (1 - sstep(3, 10, d)), H[k], sstep(7, 15, d)); } }
  }
  /* water carves last: river bed, lakes, falls pool */
  const flowV = new Float32Array(HN * HN * 2), foam = new Float32Array(HN * HN), WD = new Float32Array(HN * HN).fill(99);      // WD: distance to the nearest shore (negative = in the water)
  { const RR = 17; for (let q = 0; q < river.length - 1; q++) for (let t = 0; t < 2; t++) { const a = river[q], b = river[q + 1], x = lerp(a.x, b.x, t / 2), z = lerp(a.z, b.z, t / 2), w = lerp(a.w, b.w, t / 2), ci = x + HS, cj = z + HS; for (let j = Math.max(0, Math.ceil(cj - RR)); j <= Math.min(HN - 1, cj + RR); j++) for (let i = Math.max(0, Math.ceil(ci - RR)); i <= Math.min(HN - 1, ci + RR); i++) { const d = Math.hypot(i - ci, j - cj) - w, k = at(i, j); if (d < WD[k]) WD[k] = d; const g = Math.exp(-(Math.max(0, d + w) ** 2) / 30); flowV[k * 2] += a.dx * g; flowV[k * 2 + 1] += a.dz * g; } } }
  const bank = (h, d, w) => h > .35 ? lerp(.32, h, sstep(-.2, Math.max(w, Math.min(20, (h - .3) * 2.6)), d)) : h;
  for (let k = 0; k < H.length; k++) { const d = WD[k]; if (d < 12) { const w = lerp(9, 2.6, 1 - sstep(3, 6, RD[k])); H[k] = d < 0 ? Math.min(H[k], -.1 - 1.35 * Math.sqrt(Math.min(1, -d / 3.4))) : bank(H[k], d, w); } const f = k * 2, l = Math.hypot(flowV[f], flowV[f + 1]); if (l > .001) { const m = Math.min(1, l) / l; flowV[f] *= m; flowV[f + 1] *= m; } }
  const pool = (x, z) => { const [lx, lz] = toFalls(x, z), a = Math.atan2(lx, lz - 5); return Math.hypot(lx, lz - 5) - 21.4 * (1 + .05 * Math.sin(a * 3 + 1)); };
  const carve = (cx, cz, rad, fn) => { for (let j = Math.max(0, Math.ceil(cz + HS - rad)); j <= Math.min(HN - 1, cz + HS + rad); j++) for (let i = Math.max(0, Math.ceil(cx + HS - rad)); i <= Math.min(HN - 1, cx + HS + rad); i++) fn(i - HS, j - HS, at(i, j)); };
  for (const l of lakes) carve(l.x, l.z, l.R * 1.25 + 22, (x, z, k) => { const a = Math.atan2(z - l.z, x - l.x), d = Math.hypot(x - l.x, z - l.z) - lakeR(l, a); if (d < WD[k]) WD[k] = d; if (d < 0) { const q = Math.min(1, -d / (l.R * .55)); H[k] = Math.min(H[k], -.08 - l.depth * (q * (2 - q))); const s = .28 * Math.min(1, -d / 8); flowV[k * 2] += -(z - l.z) / l.R * s; flowV[k * 2 + 1] += (x - l.x) / l.R * s; } else if (d < 21) H[k] = bank(H[k], d, l.beach); });
  carve(falls.x, falls.z, 42, (x, z, k) => { const d = pool(x, z), [lx, lz] = toFalls(x, z), r = Math.hypot(lx, lz), a = Math.atan2(lx, -lz), wall = Math.abs(a) < 2.1 ? rimA(a)[1] + 4.6 : 99; if (r > wall) return; if (d < WD[k]) WD[k] = d; if (d < 0) { H[k] = Math.min(H[k], -.1 - 2.3 * Math.sqrt(Math.min(1, -d / 9))); const o = fromFalls(20, 14), tx = o.x - x, tz = o.z - z, tl = Math.hypot(tx, tz) || 1, fx = x - fromFalls(0, -12).x, fz = z - fromFalls(0, -12).z, fl = Math.hypot(fx, fz) || 1, m = Math.exp(-fl / 13); flowV[k * 2] = tx / tl * .45 + fx / fl * m; flowV[k * 2 + 1] = tz / tl * .45 + fz / fl * m; foam[k] = Math.max(foam[k], Math.exp(-((fl / 9.5) ** 2)) * 1.1); } else if (d < 9 && Math.abs(a) > 2.1) H[k] = bank(H[k], d, lerp(8, 3, 1 - sstep(3, 6, RD[k]))); });
  // the sea beyond the lagoon counts as water too
  for (let k = 0; k < H.length; k++) if (H[k] < 0 && WD[k] > 0) WD[k] = Math.max(-6, H[k] * 2);
  for (const b of bridges) for (const s of [-1, 1]) { const x = b.x - Math.cos(b.yaw) * 3 * s, z = b.z + Math.sin(b.yaw) * 3 * s; carve(x, z, 3, (i, j, k) => { foam[k] = Math.max(foam[k], .35 * Math.exp(-((i - x) ** 2 + (j - z) ** 2) / 3)); }); }

  const h = Hraw, grid = f => (x, z) => { const u = clamp(x + HS, 0, HN - 1.001), v = clamp(z + HS, 0, HN - 1.001), i = Math.floor(u), j = Math.floor(v), p = u - i, g = v - j, k = at(i, j); return (f[k] * (1 - p) + f[k + 1] * p) * (1 - g) + (f[k + HN] * (1 - p) + f[k + HN + 1] * p) * g; };
  const roadDist = grid(RD), zoneDist = grid(ZD), shoreDist = grid(WD), normal = (x, z, o = {}) => { const a = h(x - 1, z), b = h(x + 1, z), c = h(x, z - 1), d = h(x, z + 1), l = Math.hypot(a - b, 2, c - d); o.x = (a - b) / l; o.y = 2 / l; o.z = (c - d) / l; return o; };

  /* ---------- floating islands (decoration, some with waterfalls) ---------- */
  const isles = [{ ...sky, yaw: 0, s: 1, sky: true }]; {
    const RI = S("isles"), ri = (a, b) => a + RI() * (b - a), lot = lakes[5], la = Math.atan2(lot.z, lot.x), put = (x, z, y, m, s, fall) => { if (isles.every(q => Math.hypot(q.x - x, q.z - z, (q.y - y) * 1.3) > 26)) { isles.push({ x, z, y, model: m, s, yaw: RI() * TAU, fall, bob: RI() * TAU }); return true; } return false; };
    put(lot.x + Math.cos(la) * 7, lot.z + Math.sin(la) * 7, 27, "island2", 1.05, { x: lot.x + Math.cos(la) * 1.5, z: lot.z + Math.sin(la) * 1.5, y: 0 });
    const M = ["island1", "island2", "island3", "island4"], rad = { island1: 9, island2: 6, island3: 13, island4: 4 };
    for (let i = 0, n = 0; i < 90 && n < 17; i++) { const a = RI() * TAU, d = ri(48, 285), x = Math.cos(a) * d, z = Math.sin(a) * d, m = M[Math.floor(RI() * 4)]; if (Math.hypot(x - falls.x, z - falls.z) < 40) continue; if (put(x, z, ri(34, 74) + d * .06, m, ri(.8, 1.25), RI() < .55 && m !== "island4" ? "mist" : null)) n++; }
  }

  /* ---------- everything that grows or stands around ---------- */
  const veg = {}, cols = [], put = (type, x, z, o = {}) => { (veg[type] ||= []).push({ x, z, y: o.y ?? h(x, z) - (o.sink || 0), ry: o.ry ?? 0, s: o.s ?? 1, sy: o.sy, t: o.t, top: o.top, ta: o.ta, n: o.n, gl: o.gl, sn: o.sn }); }, col = (x, z, r, hgt) => cols.push({ x, z, r, h: hgt });
  const RV = S("veg"), rv = (a, b) => a + RV() * (b - a), pk = a => a[Math.floor(RV() * a.length)], nrm = {};
  const clear = (x, z, c) => roadDist(x, z) > 4.4 + c && zoneDist(x, z) > 1.6 + c && Math.hypot(x - heart.x, z - heart.z) > 11 + c && Math.hypot(x, z) > 13 && pads.every(p => Math.hypot(p.x - x, p.z - z) > p.r + c * .6 + .3);
  const TR = [["cherry1", "cherry2", "cherry3", "cherry1", "cherry3", "oak2", "birch1"], ["oak1", "oak2", "oak3", "pine1", "pine2", "oak1", "birch1", "oak3"], ["palm1", "palm2", "palm1"], ["gnarl1"], ["maple1", "maple2", "maple1", "maple2", "oakA", "birchA"], ["snowpine1", "snowpine2", "snowpine1", "bare1"], ["glowtree1", "glowtree2", "glowtree3", "willow1", "willow1", "glowtree3"]];
  const DEN = [.17, .62, .2, .075, .46, .42, .3], TRAD = { oak3: 1.15, oak1: .95, heart: 3, glowtree1: .8, glowtree2: 1.1, glowtree3: .55, palm1: .4, palm2: .4, birch1: .45, birchA: .45, bare1: .5, gnarl1: .55 }, trees = [];
  const inFalls = (x, z) => { const [lx, lz] = toFalls(x, z), r = Math.hypot(lx, lz), a = Math.abs(Math.atan2(lx, -lz)); return (r < 33 && a < 2.4) || r < 26 || (Math.abs(lx) < 13 && lz > 0 && lz < 50); };
  const CELL = 5.4, nC = Math.ceil(WR / CELL) + 3;
  for (let j = -nC; j <= nC; j++) for (let i = -nC; i <= nC; i++) {
    const x = (i + rv(.08, .92)) * CELL, z = (j + rv(.08, .92)) * CELL, d = Math.hypot(x, z), q1 = RV(), q2 = RV(), q3 = RV(), q4 = RV(); if (d > WR + 6) continue;
    reg(x, z, W); let g = 0, a = 0; for (; g < 6; g++) { a += W[g]; if (q1 < a) break; }
    const grove = N.f(x * .021 + 70, z * .021 - 30, 2), den = DEN[g] * clamp(.55 + grove * 2.3, g === 1 ? .35 : .05, 1.5) * (g === 2 ? 1 - sstep(8, 26, shoreDist(x, z)) + .15 : 1); if (q2 > den || inFalls(x, z)) continue;
    const y = h(x, z), big = q3; if (y < (g === 2 ? .45 : .75) || !clear(x, z, 1.4) || shoreDist(x, z) < 1.4) continue; normal(x, z, nrm); if (nrm.y < .8) continue;
    const T = TR[g][Math.floor(q4 * TR[g].length)], m = T === "oakA" ? "oak2" : T === "birchA" ? "birch1" : T, s = .82 + big * .45, r = (TRAD[T] || .6) * s; if (zoneDist(x, z) < ({ oak3: 7, glowtree2: 7, willow1: 9, cherry3: 5 }[m] || 3.5) || (m === "willow1" && roadDist(x, z) < 8.5)) continue;
    const v = rv(.88, 1.06), t = T === "oakA" ? pk([[1.5, .62, .2], [1.45, .85, .25], [1.4, .45, .22]]) : T === "birchA" ? [1.5, 1.05, .28] : g === 1 ? [v, v * rv(.95, 1.05), v * rv(.85, 1.1)] : [v, v, v];
    put(m, x, z, { s, ry: RV() * TAU, sink: .12 + (1 - nrm.y) * .8, t, top: g === 5 ? 20 : g === 6 ? 22 : 12, ta: g === 5 ? 1 : .8, sn: g === 5 ? .16 : 0 }); col(x, z, r, 20); trees.push({ x, z, r: { cherry1: 4.6, cherry2: 4, cherry3: 6, oak1: 4.4, oak2: 3.6, oak3: 7.6, palm1: 2.6, palm2: 2.6, glowtree1: 4, glowtree2: 5, glowtree3: 3, maple1: 4, maple2: 3.6, birch1: 2.4, willow1: 5.4, pine1: 2.6, pine2: 2.6, snowpine1: 2.6, snowpine2: 2.6 }[m] * s || 3 * s, g, y, lo: ({ cherry1: 2.4, cherry2: 2.2, cherry3: 2.6, oak1: 3, oak2: 2.6, oak3: 4, maple1: 2.4, maple2: 2.2, birch1: 2.4, willow1: .4, pine1: 1, pine2: 1, snowpine1: .6, snowpine2: .6 }[m] ?? 99) * s });
  }
  // small plants, stones, cacti, mushrooms, crystals
  const SM = [
    [["bush1", 3], ["bush_pink", 3], ["fern2", 3], ["rock1", 1], ["rock3", 1], ["bush2", 1], ["clover1", 4], ["bush_berry", 1]],
    [["fern1", 9], ["fern2", 5], ["fern3", 7], ["bush1", 3], ["bush2", 3], ["shroom1", 2], ["rock1", 2], ["rock2", 2], ["rock3", 2], ["boulder1", .7], ["boulder2", .4], ["tropic1", 2], ["clover1", 4], ["bush_berry", 1]],
    [["tropic1", 5], ["tropic2", 5], ["bush1", 2], ["rock1", 1], ["pebble", 3], ["fern3", 1]],
    [["cactus1", 2], ["cactus2", 2], ["cactus3", 1.2], ["pear1", 1.2], ["bush_dry", 5], ["sandrock1", 4], ["sandrock2", 1.2]],
    [["bush_maple", 5], ["shroom1", 1.6], ["shroom2", 2], ["rock1", 1], ["rock3", 1], ["fernA", 5], ["bush_dry", 2], ["pumpkin", .3], ["boulder1", .4]],
    [["icerock1", 2], ["bush_snow", 5], ["rock1", 2], ["rock3", 1.5], ["icecrystal", .7], ["boulder1", .8], ["boulder2", .4]],
    [["glow1", 4], ["glow2", 4], ["crystal1", 2], ["crystal2", .8], ["bush_glow", 5], ["fernG", 6], ["rock1", 1.2], ["boulder1", .5]]
  ].map(l => { const s = l.reduce((a, b) => a + b[1], 0); let c = 0; return l.map(([n, w]) => [n, c += w / s]); }), SD = [.13, .4, .13, .085, .22, .1, .3];
  const SCOL = { rock1: .7, rock2: .75, rock3: .9, boulder1: 2.1, boulder2: 2.7, cactus1: .5, cactus2: .42, cactus3: .55, pear1: .7, sandrock1: 1.05, sandrock2: 2, icerock1: .95, icecrystal: .8, crystal1: .6, crystal2: 1, pumpkin: .7 }, SH2 = { boulder1: 3, boulder2: 3.6, sandrock2: 3 };
  const C2 = 2.7, n2 = Math.ceil(WR / C2) + 1;
  for (let j = -n2; j <= n2; j++) for (let i = -n2; i <= n2; i++) {
    const x = (i + RV()) * C2, z = (j + RV()) * C2, q1 = RV(), q2 = RV(), q3 = RV(), q4 = RV(), q5 = RV(); if (x * x + z * z > (WR + 2) ** 2) continue;
    const pd = N.n(x * .05 - 20, z * .05 + 11); if (q2 > .4 * (.4 + clamp(.5 + pd * 1.3, 0, 1.2))) continue; reg(x, z, W); let g = 0, a = 0; for (; g < 6; g++) { a += W[g]; if (q1 < a) break; } if (q2 > SD[g] * (.4 + clamp(.5 + pd * 1.3, 0, 1.2))) continue;
    const y = h(x, z); if (y < .5 || !clear(x, z, .25)) continue; const row = SM[g].find(r => q3 <= r[1] + 1e-9), n = row[0], m = n === "fernA" ? "fern1" : n === "fernG" ? "fern2" : n, stone = /rock|boulder|pebble/.test(m), big = /boulder|sandrock2|cactus|crystal2/.test(m); if (big && (!clear(x, z, 3.2) || inFalls(x, z))) continue; if (m === "pumpkin" && !clear(x, z, 1)) continue;
    normal(x, z, nrm); if (nrm.y < .72 && !stone) continue; const s = (big ? .8 : .72) + q4 * .62, v = .85 + q5 * .3, t = n === "fernA" ? [1.5 * v, .95 * v, .4 * v] : n === "fernG" ? [.42 * v, .95 * v, 1.1 * v] : g === 2 && m === "tropic1" ? [v, v * 1.05, v * .9] : g === 5 && stone ? [v * .84, v * .93, v * 1.08] : g === 6 && stone ? [v * .72, v * .7, v * .95] : [v, v, v];
    put(m, x, z, { s, ry: RV() * TAU, sink: stone ? .12 * s : .03, t, top: g === 5 ? 20 : g === 3 ? 21 : g === 4 ? 19 : g === 6 ? 22 : 12, ta: g === 5 ? 1.1 : g === 3 ? .5 : g === 2 ? .35 : 1, n: stone ? [nrm.x, nrm.y, nrm.z] : null, sn: g === 5 ? 1 : 0 }); if (SCOL[m]) col(x, z, SCOL[m] * s, SH2[m] ? SH2[m] * s : 1.2);
  }
  // waterside: reeds, lilies, stones along the banks
  const calm = new Set(["lotus", "maplepond", "glowpond", "oasis"]);
  for (const l of lakes) { const n = Math.round(l.R * 5); for (let i = 0; i < n; i++) { const a = i / n * TAU + rv(-.05, .05), rad = lakeR(l, a), c = Math.cos(a), s = Math.sin(a); if (l.id !== "lagoon" && l.id !== "frozen" && N.n(a * 2.2 + l.p, 3) > -.12 && RV() < .75) { const o = rv(-.9, .5), x = l.x + c * (rad + o), z = l.z + s * (rad + o); if (roadDist(x, z) > 5 && zoneDist(x, z) > 3) put("reed1", x, z, { s: rv(.7, 1.2), ry: RV() * TAU, sink: .1 }); }
      if (RV() < .16) { const o = rv(-.3, 1.6), x = l.x + c * (rad + o), z = l.z + s * (rad + o), m = l.reg === 3 ? "sandrock1" : l.reg === 5 ? "icerock1" : pk(["rock1", "rock2", "rock3"]), k = rv(.5, 1.15); if (roadDist(x, z) > 5.5 && zoneDist(x, z) > 2) { put(m, x, z, { s: k, ry: RV() * TAU, sink: .15, top: l.reg === 5 ? 20 : l.reg === 3 ? 21 : 12, ta: .9 }); col(x, z, k * .8, 1.3); } } }
    if (calm.has(l.id)) for (let i = 0; i < l.R * 1.1; i++) { const a = RV() * TAU, d = Math.sqrt(RV()) * (l.R * .8); put("lotus1", l.x + Math.cos(a) * d, l.z + Math.sin(a) * d, { y: .03, s: rv(.5, .95), ry: RV() * TAU }); } }
  river.forEach((p, i) => { if (i < 5) return; for (const s of [-1, 1]) for (let k = 0; k < 2; k++) { const o = p.w + rv(-.5, 1.4), x = p.x - p.dz * o * s + rv(-.8, .8), z = p.z + p.dx * o * s + rv(-.8, .8); if (roadDist(x, z) < 6.5 || shoreDist(x, z) < -1 || Math.hypot(x - lakes[0].x, z - lakes[0].z) < lakes[0].R + 8) continue; const q = RV(); if (q < .3 && N.n(i * .2, s * 5) > -.1) put("reed1", x, z, { s: rv(.7, 1.15), ry: RV() * TAU, sink: .1 }); else if (q < .52) { const kk = rv(.5, 1.1); put(pk(["rock1", "rock2", "rock3"]), x, z, { s: kk, ry: RV() * TAU, sink: .2, top: 12, ta: 1.2 }); col(x, z, .75 * kk, 1.2); } else if (q < .62) put("fern1", x, z, { s: rv(.6, 1), ry: RV() * TAU }); } });
  // the falls valley: mossy boulders, big ferns, vines
  for (let i = 0; i < 46; i++) { const a = rv(-2.5, 2.5), [, R0] = rimA(a), r = R0 - rv(.2, 2.4) + (Math.abs(a) > 2 ? 2 : 0), p = fromFalls(Math.sin(a) * r, -Math.cos(a) * r); if (Math.abs(a) < .34) continue; const k = rv(.7, 1.6), m = pk(["rock1", "rock2", "rock3", "boulder1", "rock2"]); put(m, p.x, p.z, { s: m === "boulder1" ? k * .55 : k, y: Math.max(h(p.x, p.z), -.7) - .1, ry: RV() * TAU, top: 12, ta: 1.5 }); if (RV() < .8) { const q = fromFalls(Math.sin(a) * (r - .4), -Math.cos(a) * (r - .4)); put(pk(["fern1", "fern3", "fern3"]), q.x, q.z, { s: rv(.7, 1.1), y: Math.max(h(q.x, q.z), .1) + rv(0, .9), ry: RV() * TAU }); } }
  for (const s of [-1, 1]) for (let i = 0; i < 6; i++) { const a = s * (2.02 + i * .085), [, R0] = rimA(a), r = R0 + rv(-1.5, 3), p = fromFalls(Math.sin(a) * r, -Math.cos(a) * r), k = rv(.7, 1.15); if (roadDist(p.x, p.z) < 6 || zoneDist(p.x, p.z) < 2) continue; put(pk(["boulder1", "boulder2"]), p.x, p.z, { s: k, ry: RV() * TAU, sink: .4, top: 12, ta: 1.4 }); col(p.x, p.z, 2.2 * k, 3.2 * k); }
  // landmarks: mesas, arches, crags, ruins
  const big = (m, rg, n, rad, dmin, dmax, sMin, sMax, o = {}) => { for (let k = 0, t = 0; k < n && t < 300; t++) { const a = ang(rg) + rv(-.5, .5), d = rv(dmin, dmax), x = Math.cos(a) * d, z = Math.sin(a) * d, s = rv(sMin, sMax), r = rad * s; if (reg(x, z, W)[rg] < .7 || roadDist(x, z) < Math.min(14, r + 5) || zoneDist(x, z) < r + 4 || shoreDist(x, z) < r + (o.wet ? -4 : 3) || lands.some(q => Math.hypot(q.x - x, q.z - z) < q.r + r + 5) || inFalls(x, z)) continue; if (roadDist(x, z) > 14.9 && false) continue; let lo = 1e9; for (let i = 0; i < 6; i++) lo = Math.min(lo, h(x + Math.cos(i * 1.05) * r * .7, z + Math.sin(i * 1.05) * r * .7)); const ry = RV() * TAU; put(m, x, z, { s, ry, y: lo - .6, top: o.top ?? 12, ta: o.ta ?? 1 }); lands.push({ x, z, r }); if (o.arch) for (const e of [-1, 1]) col(x + Math.cos(ry) * 6.4 * s * e, z - Math.sin(ry) * 6.4 * s * e, 2.7 * s, 9); else col(x, z, r * .92, 12 * s); k++; } }, lands = [];
  big("mesa1", 3, 4, 7.6, 130, 288, .9, 1.6, { top: 21, ta: .5 }); big("mesa2", 3, 4, 4, 120, 290, .9, 1.5, { top: 21, ta: .5 }); big("arch_sand", 3, 2, 8.8, 125, 260, .9, 1.25, { top: 21, ta: .5, arch: 1 });
  big("crag1", 5, 6, 4.6, 130, 292, .9, 1.7, { top: 20, ta: 1.6 }); big("crag2", 5, 5, 3.2, 130, 292, .9, 1.6, { top: 20, ta: 1.6 }); big("crag1", 1, 4, 4.6, 120, 290, .7, 1.2, { ta: 1.3 }); big("crag2", 6, 3, 3.2, 120, 290, .7, 1.1, { top: 22, ta: 1 }); big("arch_rock", 1, 1, 8.8, 115, 180, .85, 1, { ta: 1.4, arch: 1 });
  big("ruin1", 3, 5, 1.3, 115, 270, .9, 1.2, { top: 21, ta: .4 }); big("ruin2", 3, 3, 1.6, 115, 270, .9, 1.2, { top: 21, ta: .4 }); big("ruin1", 1, 3, 1.3, 110, 180, .8, 1.1, { ta: 1.6 }); big("ruin2", 1, 2, 1.6, 110, 180, .8, 1.1, { ta: 1.6 }); big("windmill", 4, 1, 4, 120, 200, 1, 1, {}); big("glowtree2", 6, 4, 2, 120, 285, 1.25, 1.7, { top: 22 });
  { const l = lakes[0], a = Math.atan2(l.z, l.x); for (let i = 0; i < 3; i++) { const b = a + (i - 1) * .34, d = 262 + i % 2 * 16; put(i === 1 ? "arch_rock" : "crag2", Math.cos(b) * d, Math.sin(b) * d, { y: i === 1 ? -1.5 : -5, s: i === 1 ? 1.5 : 1.15, ry: -b + Math.PI / 2 + rv(-.3, .3), top: 12, ta: 1.2 }); } }

  /* ---------- colliders in a grid ---------- */
  const cg = new Map(), CC = 10, ckey = (a, b) => a * 1000 + b, addCell = (c, x0, x1, z0, z1) => { for (let a = Math.floor(x0 / CC); a <= Math.floor(x1 / CC); a++) for (let b = Math.floor(z0 / CC); b <= Math.floor(z1 / CC); b++) { const k = ckey(a, b); (cg.get(k) || cg.set(k, []).get(k)).push(c); } };
  const addCol = (x, z, r, hgt = 14, y) => addCell({ x, z, r, h: (y ?? h(x, z)) + hgt, lo: (y ?? h(x, z)) - 4 }, x - r, x + r, z - r, z + r), addBox = (x, z, hw, hd, yaw = 0, hgt = 14, y) => { const R1 = Math.hypot(hw, hd); addCell({ x, z, hw, hd, box: true, c: Math.cos(yaw), s: Math.sin(yaw), h: (y ?? h(x, z)) + hgt, lo: (y ?? h(x, z)) - 4 }, x - R1, x + R1, z - R1, z + R1); };
  cols.forEach(c => addCol(c.x, c.z, c.r, c.h));

  return { seed, phi, ang, reg, pads, regAt: (x, z) => { const w = reg(x, z, new Float32Array(7)); let b = 0; for (let i = 1; i < 7; i++) if (w[i] > w[b]) b = i; return b; }, zones, segs, onRoad, river, lakes, lakeR, sunYaw, falls, toFalls, fromFalls, pool, bridges, isles, sky, heart, trees, veg, H, RD, ZD, WD, flowV, foam, h, baseH: (x, z) => baseH(x, z), normal, roadDist, zoneDist, shoreDist, cg, addCol, addBox, noise: N, rimA, put };
}
