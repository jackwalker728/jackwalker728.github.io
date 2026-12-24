/* The cast: villagers, vehicles and animals. Every villager or car is one mesh with a few rigid bones, so a crowd stays cheap. */
import { THREE, U, solidMat, leafMat, clamp, lerp, TAU, rng } from "./core.js";
import { LAY } from "./field.js";

const V = new THREE.Vector3(), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), E = new THREE.Euler(), UP = new THREE.Vector3(0, 1, 0);

export function makeCast(T, pack, W) {
  const { scene, land } = W, skinM = solidMat(T, { env: W.env }), hex = c => { const q = new THREE.Color(c).convertLinearToSRGB(); return [q.r, q.g, q.b]; };
  /* parts: [model, bone index, offset, tint]; bones: [parent index or -1, x, y, z] */
  const cache = new Map();
  function rig(parts, bones, o = {}) {
    const key = JSON.stringify(parts); let g = cache.get(key);
    if (!g) {
      const P = [], N = [], UV = [], C = [], A = [], SI = [], SW = [], I = []; const abs = bones.map(() => [0, 0, 0]); bones.forEach((b, i) => { const p = b[0] >= 0 ? abs[b[0]] : [0, 0, 0]; abs[i] = [p[0] + b[1], p[1] + b[2], p[2] + b[3]]; });
      for (const [name, bone, at, tint] of parts) { const q = pack[name]; if (!q) { console.warn("no part", name); continue; } const b0 = P.length / 3, p = q.attributes.position, n = q.attributes.normal, u = q.attributes.uv, c = q.attributes.aTint, m = q.attributes.aMat, t = tint ? hex(tint) : [1, 1, 1], a = abs[bone], f = at || [0, 0, 0];
        for (let i = 0; i < p.count; i++) { P.push(p.getX(i) + a[0] + f[0], p.getY(i) + a[1] + f[1], p.getZ(i) + a[2] + f[2]); N.push(n.getX(i) * 127, n.getY(i) * 127, n.getZ(i) * 127, 0); UV.push(u.getX(i), u.getY(i)); C.push(c.getX(i) * 255 * t[0], c.getY(i) * 255 * t[1], c.getZ(i) * 255 * t[2], c.getW(i) * 255); A.push(m.getX(i) * 255, m.getY(i) * 255, m.getZ(i) * 255, 0); SI.push(bone, 0, 0, 0); SW.push(1, 0, 0, 0); } const ix = q.index.array; for (let i = 0; i < ix.length; i++) I.push(ix[i] + b0); }
      g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("normal", new THREE.BufferAttribute(new Int8Array(N), 4, true)); g.setAttribute("uv", new THREE.Float32BufferAttribute(UV, 2)); g.setAttribute("aTint", new THREE.BufferAttribute(new Uint8Array(C), 4, true)); g.setAttribute("aMat", new THREE.BufferAttribute(new Uint8Array(A), 4, true)); g.setAttribute("skinIndex", new THREE.BufferAttribute(new Uint8Array(SI), 4)); g.setAttribute("skinWeight", new THREE.BufferAttribute(new Uint8Array(SW), 4)); g.setIndex(P.length / 3 > 65535 ? new THREE.BufferAttribute(new Uint32Array(I), 1) : new THREE.BufferAttribute(new Uint16Array(I), 1)); g.computeBoundingSphere(); cache.set(key, g);
    }
    const B = bones.map(b => { const k = new THREE.Bone(); k.position.set(b[1], b[2], b[3]); return k; }); bones.forEach((b, i) => { if (b[0] >= 0) B[b[0]].add(B[i]); });
    const root = new THREE.Group(), m = new THREE.SkinnedMesh(g, skinM); bones.forEach((b, i) => { if (b[0] < 0) root.add(B[i]); }); root.add(m); root.updateMatrixWorld(true); m.bind(new THREE.Skeleton(B)); m.boundingSphere = new THREE.Sphere(g.boundingSphere.center.clone(), g.boundingSphere.radius * 1.5 + .4); m.computeBoundingSphere = () => { }; m.castShadow = o.cast !== false; m.receiveShadow = true; if (m.castShadow) m.layers.enable(LAY.shadow); if (o.mirror) m.layers.enable(LAY.mirror); return { g: root, bones: B, mesh: m };
  }

  /* ---------- villagers ---------- */
  const SKIN = ["#e2b48c", "#c98f62", "#b57a50", "#9a6646", "#7d4f33"], HAIR = ["#1a1311", "#2a1c16", "#3d2618", "#5a3320", "#1c1a22"], CLO = ["#e8715f", "#f0b04c", "#4fa79a", "#6f7fd8", "#d8567a", "#8a62c9", "#f3efe2", "#5b9a5a", "#e08a4a", "#3f7fb8"], PAN = ["#3a4a7a", "#5a4632", "#2f2c3a", "#8a7a5e", "#4d5a52"];
  const PB = [[-1, 0, 0, 0], [0, -.2, .75, 0], [0, .2, .75, 0], [1, 0, -.35, 0], [2, 0, -.35, 0], [0, -.55, 1.55, 0], [0, .55, 1.55, 0], [0, 0, 2.25, 0]];
  function villager(R, name, reg = 0) {
    const pk = a => a[Math.floor(R() * a.length)], skin = pk(SKIN), top = pk(CLO), hair = pk(HAIR), pan = pk(PAN), fem = R() < .5, dress = fem && R() < .7, cold = reg === 5, sunny = reg === 3 || reg === 2, L = [["p_torso", 0, null, top], ["p_head", 7, null, skin], ["p_face", 7]];
    if (dress) L.push(["p_dress", 0, null, top]); if (cold || (!fem && R() < .3)) L.push(["p_scarf", 0, null, pk(CLO)]);
    for (const s of [0, 1]) L.push(["p_leg", 1 + s, null, dress ? skin : pan], ["p_shin", 3 + s, null, dress ? skin : pan], ["p_shoe", 3 + s, null, pk(["#f4f1ea", "#7a4a30", "#c0392b", "#2f2c3a"])], ["p_arm", 5 + s, null, top], ["p_hand", 5 + s, null, skin]);
    const h = cold ? ["hat2", top] : sunny && R() < .6 ? ["hat1", null] : R() < .16 ? ["hat3", pk(CLO)] : [fem ? pk(["hair2", "hair3", "hair5"]) : pk(["hair1", "hair1", "hair4"]), hair]; L.push([h[0], 7, null, h[1]]); if (h[0].startsWith("hat") && fem) L.push(["hair3", 7, null, hair]);
    const r = rig(L, PB, {}), b = r.bones; return { g: r.g, body: b[0], legs: [b[1], b[2]], knees: [b[3], b[4]], arms: [b[5], b[6]], head: b[7], name, x: 0, y: 0, z: 0, vy: 0, yaw: 0, kv: null, ph: R() * 10, wait: 0 };
  }

  /* ---------- vehicles ---------- */
  function car(color, driver) {
    const w = [[-1.12, 1.25], [1.12, 1.25], [-1.12, -1.25], [1.12, -1.25]], B = [[-1, 0, 0, 0], ...w.map(([x, z]) => [0, x, .48, z])], L = [["car_paint", 0, null, color], ["car_trim", 0], ["car_glass", 0], ...w.map((_, i) => ["car_wheel", i + 1])]; if (driver) L.push(["p_torso", 0, [-.5, .52, -.42], driver.top], ["p_head", 0, [-.5, 2.72, -.42], driver.skin], ["p_face", 0, [-.5, 2.72, -.42]], [driver.hat, 0, [-.5, 2.72, -.42], driver.hair]);
    const r = rig(L, B, { mirror: 1 }); return { kind: "car", name: "convertible", g: r.g, body: r.bones[0], wheels: r.bones.slice(1), wr: .48, x: 0, z: 0, y: 0, vy: 0, prevG: 0, yaw: 0, speed: 0, r: 1.9, maxS: 26, turn: 2.4, seat: [-.5, .75, -.35], legs: -1.45, knees: 0, lean: false, probes: [[-1.05, 1.15], [0, 1.15], [1.05, 1.15]] };
  }
  function bike(color) { const r = rig([["bike_paint", 0, null, color], ["bike_trim", 0], ["bike_wheel", 1], ["bike_wheel", 2]], [[-1, 0, 0, 0], [0, 0, .5, .95], [0, 0, .5, -.95]], { mirror: 1 }); return { kind: "bike", name: "electric bike", g: r.g, body: r.bones[0], wheels: r.bones.slice(1), wr: .5, x: 0, z: 0, y: 0, vy: 0, prevG: 0, yaw: 0, speed: 0, r: 1.1, maxS: 30, turn: 3.2, seat: [0, .88, -.35], legs: -1.15, knees: 0, lean: true, probes: [[-.55, .62], [.55, .62]] }; }
  function cow() { const lg = [[-.42, .72], [.42, .72], [-.42, -.82], [.42, -.82]], r = rig([["cow_body", 0], ["cow_head", 1], ...lg.map((_, i) => ["cow_leg", i + 2]), ["cow_tail", 6]], [[-1, 0, 0, 0], [0, 0, 2.02, 1.35], ...lg.map(([x, z]) => [0, x, 1.06, z]), [0, 0, 1.75, -1.32]]); return { g: r.g, body: r.bones[0], head: r.bones[1], legs: r.bones.slice(2, 6), tail: r.bones[6] }; }

  /* ---------- small animals: one instanced mesh per kind ---------- */
  const herds = [], move = { bird: "transformed.y += sin(uTime * 9. + vTop.z * 9.) * aMat.w * aMat.w * .55 + aMat.w * .12;", koi: "transformed.x += sin(uTime * 4.6 + vTop.z * 9. - position.z * 3.6) * aMat.w * .15;", whale: "transformed.y += sin(uTime * .55 - position.z * .22) * aMat.w * 1.5; transformed.x += sin(uTime * .3 - position.z * .12) * aMat.w * .5;", fly: "transformed.y += abs(position.x) * (sin(uTime * 13. + vTop.z * 20.) * .95 + .25); transformed.x *= .55 + .45 * abs(cos(uTime * 13. + vTop.z * 20.));" };
  function herd(name, list, o = {}) {
    const s = pack[name], l = pack[name + ".leaf"], geo = s || l, n = list.length; if (!geo || !n) return null; const g = new THREE.BufferGeometry(); for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); g.setIndex(geo.index);
    const a = new Float32Array(n * 4), b = new Float32Array(n * 4); list.forEach((it, i) => { const c = it.tint ? new THREE.Color(it.tint) : { r: 1, g: 1, b: 1 }; a.set([c.r, c.g, c.b, 1], i * 4); b.set([12, 0, it.ph ?? i * 1.7 % 6, 0], i * 4); }); g.setAttribute("iA", new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute("iB", new THREE.InstancedBufferAttribute(b, 4));
    const m = new THREE.InstancedMesh(g, s ? solidMat(T, { env: W.env, ...(o.move ? { move: move[o.move], side: o.move === "bird" ? THREE.DoubleSide : undefined } : {}) }) : leafMat(T, { wind: 0, flutter: 0, move: o.move ? move[o.move] : undefined }), n); m.frustumCulled = false; m.receiveShadow = !!o.shadow; if (o.shadow) { m.castShadow = true; m.layers.enable(LAY.shadow); } if (o.mirror) m.layers.enable(LAY.mirror); scene.add(m); const h = { name, list, m, ...o, set(i, x, y, z, yaw, s = 1, pitch = 0, roll = 0) { E.set(pitch, yaw, roll, "YXZ"); M4.compose(V.set(x, y, z), Q.setFromEuler(E), S.set(s, s, s)); m.setMatrixAt(i, M4); } }; herds.push(h); list.forEach((it, i) => h.set(i, it.x, it.y ?? 0, it.z, it.yaw || 0, it.s || 1)); return h;
  }

  /* ---------- the player and friends: 100 little meshes baked into a few per joint ---------- */
  const toonG = (() => { const t = new THREE.DataTexture(new Uint8Array([150, 208, 255]), 3, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })(), TOON = new THREE.MeshToonMaterial({ color: "#fff", vertexColors: true, gradientMap: toonG }), TOON2 = new THREE.MeshToonMaterial({ color: "#fff", vertexColors: true, gradientMap: toonG, side: THREE.DoubleSide }), INK = new THREE.MeshBasicMaterial({ color: "#1c1016", side: THREE.BackSide });
  for (const m of [TOON, TOON2]) { m.onBeforeCompile = sh => { sh.uniforms.uNight = U.uNight; sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uNight;").replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * (.3 - .1 * uNight);"); }; m.customProgramCacheKey = () => "toonfill"; }      // a little light of their own, so faces stay readable in the shade
  function bakeJack(root, P) {
    root.updateMatrixWorld(true); const stops = new Set([root, P.body, P.head, ...P.legs, ...P.arms, ...P.eyes, P.hair, ...P.knees, ...P.elbows]), inv = new THREE.Matrix4(), m = new THREE.Matrix4(), nm = new THREE.Matrix3();
    for (const s of stops) {
      if (s === P.hair) continue; const bins = new Map(), kill = []; inv.copy(s.matrixWorld).invert();
      const walk = o => { for (const c of [...o.children]) { if (stops.has(c)) continue; walk(c); if (!c.isMesh || c.isInstancedMesh) continue; const mt = c.material, ink = mt.side === THREE.BackSide && mt.isMeshBasicMaterial, toon = mt.isMeshToonMaterial && !mt.map, bas = mt.isMeshBasicMaterial && !mt.transparent && !ink; if (!ink && !toon && !bas) { continue; } const k = ink ? INK : mt.side === THREE.DoubleSide ? TOON2 : TOON; (bins.get(k) || bins.set(k, []).get(k)).push(c); } };
      walk(s);
      for (const [mat, L] of bins) { const P1 = [], N1 = [], C1 = [], I1 = []; for (const c of L) { m.multiplyMatrices(inv, c.matrixWorld); nm.getNormalMatrix(m); const g = c.geometry, p = g.attributes.position, n = g.attributes.normal, b = P1.length / 3, cl = c.material.color; for (let i = 0; i < p.count; i++) { V.fromBufferAttribute(p, i).applyMatrix4(m); P1.push(V.x, V.y, V.z); V.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); N1.push(V.x, V.y, V.z); C1.push(cl.r, cl.g, cl.b); } if (g.index) for (const i of g.index.array) I1.push(i + b); else for (let i = 0; i < p.count; i++) I1.push(i + b); kill.push(c); }
        const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P1, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(N1, 3)); if (mat !== INK) g.setAttribute("color", new THREE.Float32BufferAttribute(C1, 3)); g.setIndex(I1); const q = new THREE.Mesh(g, mat); q.receiveShadow = mat !== INK; if (mat !== INK) { q.castShadow = true; q.layers.enable(LAY.shadow); } q.layers.enable(LAY.mirror); s.add(q); }
      // keep what is left (transparent lenses, printed shirts), drop the originals
      kill.forEach(c => { const keep = c.children.filter(k => !kill.includes(k)); keep.forEach(k => c.parent.add(k)); c.removeFromParent(); });
    }
    P.hair.traverse(o => { if (o.isInstancedMesh) { o.layers.enable(LAY.mirror); if (o.material.side !== THREE.BackSide) { o.castShadow = true; o.layers.enable(LAY.shadow); } } }); root.traverse(o => { if (o.isMesh) o.frustumCulled = false; });
  }
  return { rig, villager, car, bike, cow, herd, herds, bakeJack, skinM, SKIN, HAIR, CLO };
}
