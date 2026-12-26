/* Ties the world together: renderer, quality level, land, plants, water, sky and finishing passes. The game only talks to this. */
import { THREE, TIERS, ENVM, U, FOG, SHAD, patchShaders, loadAssets, solidMat, leafMat, leafDepth, solidDepth, clamp, lerp, sstep, TAU } from "./core.js";
import { makeLand, WR, HS, REG } from "./land.js";
import { makeMaps, makeTerrain, makeGrass, makeFlowers } from "./terrain.js";
import { makeField, LAY } from "./field.js";
import { makeMirror, makeWater, makeFalls, makeSpray } from "./water.js";
import { makeSky, makePuffs, makeAir } from "./sky.js";
import { makePost } from "./post.js";
export { THREE, WR, REG, LAY };

export async function createWorld({ host, tier, seed, items, pads, base, onStep, onWarm, onBuild, fov = 52, keep = false, dev = false }) {
  const T = TIERS[tier] || TIERS.medium; patchShaders(T); const mc = new MessageChannel(), queue = []; mc.port1.onmessage = () => queue.shift()?.();
  let crawl = false; const hop = () => new Promise(r => { queue.push(r); mc.port2.postMessage(0); });      // timers crawl in a background tab, messages do not
  const step = (p, t, ms = 0) => { onStep?.(p, t); if (document.hidden || crawl) return hop(); return new Promise(r => { const t0 = performance.now(); setTimeout(() => { if (performance.now() - t0 > ms + 400) crawl = true; r(); }, ms); }); };
  const renderer = new THREE.WebGLRenderer({ antialias: !T.post, powerPreference: "high-performance", preserveDrawingBuffer: keep, stencil: false }); renderer.toneMapping = THREE.CustomToneMapping; renderer.toneMappingExposure = 1; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.BasicShadowMap; renderer.shadowMap.autoUpdate = false; renderer.info.autoReset = false; host.appendChild(renderer.domElement);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(fov, 1, .3, 1400); scene.matrixWorldAutoUpdate = true;
  await step(.02, "Drawing the map"); const land = makeLand(seed, items, pads);
  await step(.08, "Painting textures"); const pack = await loadAssets(renderer, T, base, p => onStep?.(.08 + p * .6, "Unpacking the models"));
  await step(.7, "Growing the land"); makeMaps(land); const terr = makeTerrain(T, land); scene.add(terr.group); terr.group.traverse(o => o.layers.enable(LAY.mirror));
  const sky = makeSky(T, scene, land.sunYaw); await step(.78, "Planting trees");
  let env = null; if (T.name !== "low") { sky.set(10, {}); const es = new THREE.Scene(), d = sky.dome.clone(); d.layers.enableAll(); es.add(d); const gnd = new THREE.Mesh(new THREE.CircleGeometry(60, 24), new THREE.MeshBasicMaterial({ color: "#8f9a68" })); gnd.rotation.x = -Math.PI / 2; gnd.position.y = -6; es.add(gnd); const pm = new THREE.PMREMGenerator(renderer), tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping; env = pm.fromScene(es, .015, .1, 200).texture; pm.dispose(); renderer.toneMapping = tm; }
  // the shaders of people and animals take the longest to prepare: ask for them now, the graphics driver works on them while the land is being planted
  const early = onWarm ? onWarm({ T, env }) : []; if (early.length) { const s = new THREE.Scene(), rt = new THREE.WebGLRenderTarget(1, 1); s.add(...early); renderer.setRenderTarget(T.post ? rt : null); renderer.compile(s, cam, scene); renderer.setRenderTarget(null); rt.dispose(); }
  const edgeOf = (i, a) => { const m = pack[i.model].userData, p = m.ph, q = a + (i.yaw || 0); return m.R * (1 + .13 * Math.sin(q * 2 + p[0]) + .09 * Math.sin(q * 3 + p[1]) + .06 * Math.sin(q * 5 + p[2]) + .03 * Math.sin(q * 9 + p[3])); };
  for (const i of land.isles) if (!i.sky) { // what grows on the floating islands
    const r = pack[i.model].userData.R, L = [["cherry2", .1, .62], ["bush1", .5, .8], ["rock1", .62, .7], ["fern1", .4, .9]]; if (r > 5) L.push(["pine2", .45, .5], ["bush_pink", .7, .7]); if (r > 8) L.push(["cherry1", .4, .75], ["oak2", .55, .55], ["bush2", .72, .8]);
    L.forEach(([m, d, s], k) => { const a = i.bob + k * 2.4, e = edgeOf(i, a) * d * i.s; (land.veg[m] ||= []).push({ x: i.x + Math.cos(a) * e, y: i.y + .2 * i.s + (1 - d * d) * .7 * i.s - .2, z: i.z + Math.sin(a) * e, ry: k * 1.7, s: s * i.s, ta: .7 }); });
  }
  const field = makeField(T, pack, land, { scene, renderer, env }); const grass = makeGrass(T), flowers = makeFlowers(T); scene.add(grass.mesh, flowers.mesh);
  await step(.84, "Pouring the water"); const mirror = makeMirror(T, renderer, scene), water = makeWater(T, land, mirror, new THREE.Color(.42, .92, .9)); scene.add(water.group);
  const falls = makeFalls(T, land, pack.falls_cliff, edgeOf); scene.add(falls.group); for (const m of ["vine1", "vine2", "vine3"]) field.addType(m, falls.ledges.filter(l => l.m === m)); const spray = makeSpray(T, falls.feet); scene.add(spray.group); const puffs = makePuffs(T, scene, land.isles), air = makeAir(T, scene);

  /* ---------- placing single Blender models ---------- */
  const M = { ...field.mats, D: field.deps, plain: field.mats.solid }, WHITE = new Float32Array([1, 1, 1, 1]), PLAIN = new Float32Array([12, 1, 0, 0]);
  /* returns a Group; o: tint, top, ta (what gathers on it), cast, mirror, mat */
  function model(name, o = {}) {
    const g = new THREE.Group(), s = pack[name], l = pack[name + ".leaf"]; g.name = name; if (!s && !l) { console.warn("no model", name); return g; } const tree = o.tree, rock = !tree && (s || l).userData.rock, tc = o.tint ? new THREE.Color(o.tint) : null;
    const mk = (geo, mat, dep) => { const q = new THREE.BufferGeometry(); for (const k in geo.attributes) q.setAttribute(k, geo.attributes[k]); q.setIndex(geo.index); q.boundingSphere = geo.boundingSphere.clone(); q.boundingBox = geo.boundingBox; if (geo === l) q.boundingSphere.radius += 2; q.setAttribute("iA", new THREE.InstancedBufferAttribute(tc ? new Float32Array([tc.r, tc.g, tc.b, 1]) : WHITE.slice(), 4)); q.setAttribute("iB", new THREE.InstancedBufferAttribute(new Float32Array([o.top ?? 12, o.ta ?? .7, o.ph || 0, o.sn || 0]), 4)); const m = new THREE.InstancedMesh(q, mat, 1); m.setMatrixAt(0, new THREE.Matrix4()); m.boundingSphere = q.boundingSphere.clone(); m.computeBoundingSphere = () => { }; if (dep) m.customDepthMaterial = dep; m.receiveShadow = true; if (o.cast !== false) { m.castShadow = true; m.layers.enable(LAY.shadow); } if (o.mirror !== false) m.layers.enable(LAY.mirror); g.add(m); return m; };
    if (s) mk(s, o.mat || (rock ? M.rock : tree ? M.bark : M.solid), rock ? null : tree ? M.D.bark : null); if (l) mk(l, tree ? M.leaf : M.plant, tree ? M.D.leaf : M.D.plant); g.userData.tint = c => { const q = new THREE.Color(c); g.children.forEach(m => { const a = m.geometry.attributes.iA; a.setXYZW(0, q.r, q.g, q.b, 1); a.needsUpdate = true; }); }; return g;
  }
  /* props too small to matter from far away dissolve and are skipped */
  const props = [], melting = new Set(), last = new THREE.Vector3(1e9, 0, 0); let pi = 0, pt = 0; const near = p => Math.hypot(p.g.position.x - cam.position.x, p.g.position.y - cam.position.y, p.g.position.z - cam.position.z) < p.d * (p.v ? 1.06 : 1), melt = p => { for (const m of p.g.children) { const a = m.geometry?.attributes.iA; if (a) { a.setW(0, p.f); a.needsUpdate = true; } } p.g.visible = p.f > 0; };
  function thin(t) {
    const dt = clamp(t - pt, 0, .1); pt = t; if (last.distanceTo(cam.position) > 25) { for (const p of props) { const v = near(p); if (v !== p.v || p.f !== +v) { p.v = v; p.f = +v; melt(p); } } melting.clear(); } last.copy(cam.position);
    for (let k = Math.ceil(props.length / 12); k--;) { const p = props[pi = (pi + 1) % props.length], v = near(p); if (v !== p.v) { p.v = v; melting.add(p); } } for (const p of melting) { p.f = clamp(p.f + (p.v ? dt : -dt) / .4, 0, 1); melt(p); if (p.f === 0 || p.f === 1) melting.delete(p); }
  }
  const place = (name, x, y, z, ry = 0, s = 1, o = {}) => { const g = model(name, o); g.position.set(x, y, z); g.rotation.y = ry; if (typeof s === "number") g.scale.setScalar(s); else g.scale.set(...s); g.updateMatrixWorld(true); g.matrixAutoUpdate = false; g.children.forEach(m => m.matrixAutoUpdate = false); (o.parent || scene).add(g); if (!o.parent && !o.free) { let r = 0; for (const m of g.children) { const b = m.geometry.boundingSphere; r = Math.max(r, b.radius + b.center.length() * .4); } r *= typeof s === "number" ? s : Math.max(...s); if (r < 8) props.push({ g, d: Math.max(T.name === "low" ? 50 : 66, r * 80 * T.lod), f: 1, v: true }); } return g; };
  // the cliff, the giant cherry, islands and bridges
  const swap = []; { const F = land.falls, a = place("falls_cliff", F.x, 0, F.z, F.yaw, 1, { ta: 1 }), b = place("falls_cliff_1", F.x, 0, F.z, F.yaw, 1, { ta: 1, cast: false }); swap.push({ a, b, x: F.x, z: F.z, d: 120 * T.lod }); const h = land.heart, y = land.h(h.x, h.z) - .3, c = place("heart", h.x, y, h.z, 1.3, 1, { tree: 1, ta: 1 }), d = place("heart_1", h.x, y, h.z, 1.3, 1, { tree: 1, ta: 1, cast: false }); swap.push({ a: c, b: d, x: h.x, z: h.z, d: 88 * T.lod }); }
  const isles = land.isles.map(i => ({ ...i, g: place(i.model, i.x, i.y, i.z, i.yaw, i.s, { cast: !!i.sky, ta: 0 }) }));
  land.bridges.forEach(b => { place(b.m, b.x, b.y - .02, b.z, b.yaw, [1, 1, b.k], { ta: .5 }); });

  /* ---------- light and shadow ---------- */
  sky.set(9, {}); const shC = new THREE.Vector3(1e9, 0, 0), shCam = new THREE.PerspectiveCamera(1, 1, .1, .2), dummy = new THREE.WebGLRenderTarget(1, 1); shCam.position.set(0, -900, 0); shCam.rotation.x = -1.57; shCam.updateMatrixWorld(); let fr = 0;
  // three.js only draws shadows as part of a picture. This picture is empty: its camera sees nothing but the sun, and looks at the shadow layer only while the shadow map is being drawn
  const sun = sky.sun, aimSun = sun.shadow.updateMatrices; sun.shadow.updateMatrices = function (...a) { shCam.layers.set(LAY.shadow); return aimSun.apply(this, a); };
  const shadows = () => { shCam.layers.set(LAY.sun); renderer.shadowMap.needsUpdate = true; const rt = renderer.getRenderTarget(); renderer.setRenderTarget(dummy); renderer.render(scene, shCam); renderer.setRenderTarget(rt); };
  const S = { w: 1, h: 1, scale: 1 }, regW = new Float32Array(7);
  const W = { T, env, renderer, scene, cam, land, pack, field, sky, water, mirror, falls, grass, flowers, air, puffs, terr, isles, model, place, edgeOf, S, U, LAY, M, THREE, regions: (x, z) => land.reg(x, z, regW) };
  if (onBuild) { await step(.86, "Building villages"); await onBuild(W); }
  let post = null; if (T.post) post = makePost(T, renderer, sky);
  /* shader programs: ask for all of them at once, so the browser can prepare them side by side while the loading bar keeps moving.
     Runs twice: before the tree portraits are taken, and again when the characters are in, so the first frame has nothing left to build. */
  renderer.debug.checkShaderErrors = !!dev; const screen = post ? post.hdr : null, SIDE = { 0: THREE.BackSide, 1: THREE.FrontSide, 2: THREE.DoubleSide };
  const bag = mats => { const s = new THREE.Scene(); for (const m of mats) s.add(new THREE.InstancedMesh(new THREE.BufferGeometry(), m, 1)); return s; };
  const shadowBag = () => { // one stand-in for every kind of shadow in the scene
    const s = new THREE.Scene(), seen = new Set(), geo = new THREE.BufferGeometry(); scene.traverse(o => {
      if (!o.isMesh || !o.castShadow || !o.material || Array.isArray(o.material) || !o.layers.isEnabled(LAY.shadow)) return; const d = o.customDepthMaterial, side = o.material.shadowSide ?? SIDE[o.material.side], k = [d?.uuid, side, o.isSkinnedMesh, o.isInstancedMesh, !!o.instanceColor].join(); if (seen.has(k)) return; seen.add(k);
      const m = d || new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), q = o.isSkinnedMesh ? new THREE.SkinnedMesh(geo, m) : o.isInstancedMesh ? new THREE.InstancedMesh(geo, m, 1) : new THREE.Mesh(geo, m); m.side = side; if (o.instanceColor) q.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(3), 3); s.add(q);
    }); return s;
  };
  async function prepare(p0 = .985, p1 = .999, text = "Opening the gate", more = []) {
    const t0 = performance.now(), jobs = [[scene, null, screen], [shadowBag(), scene, dummy, true], ...more], left = new Set();
    for (const [s, lights, rt, noFog] of jobs) { const fog = scene.fog; if (noFog) scene.fog = null; renderer.setRenderTarget(rt); try { for (const m of renderer.compile(s, cam, lights)) left.add(m); } catch (e) { console.warn(e); } renderer.setRenderTarget(null); scene.fog = fog; }
    const busy = () => { for (const m of left) if (renderer.properties.get(m).currentProgram?.isReady() !== false) left.delete(m); return left.size > 0; };
    while (busy() && performance.now() - t0 < 60000) await step(p0 + (p1 - p0) * (1 - Math.exp(-(performance.now() - t0) / 6000)), text, 30);
  }
  for (const k in field.deps) field.deps[k].side = field.mats[k].shadowSide ?? SIDE[field.mats[k].side];
  await prepare(.88, .94, "Mixing the colours", [[bag(Object.values(field.deps)), scene, dummy, true], ...(post ? [[post.warm(false), null, screen], [post.warm(true), null, null]] : [[bag([field.mats.leaf, field.mats.bark]), scene, dummy]])]);
  await step(.95, "Taking tree portraits"); field.update(cam, shC, T.shadowR, true); sky.follow(new THREE.Vector3()); shadows(); field.shoot();

  const eye = new THREE.Vector3(), tmp = new THREE.Vector3();
  function resize(w = host.clientWidth || innerWidth, h = host.clientHeight || innerHeight) { S.w = w; S.h = h; const pr = Math.min(devicePixelRatio || 1, T.pr) * S.scale; renderer.setPixelRatio(pr); renderer.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); post?.setSize(Math.round(w * pr), Math.round(h * pr)); mirror.resize(w * pr, h * pr); field.update(cam, shC, T.shadowR, true); }
  /* one frame. focus: the player (shadow centre, grass centre); see: fade leaves that hide the player */
  function render(t, focus, o = {}) {
    U.uTime.value = t; fr++; for (const m of ENVM) m.envMapIntensity = .9 * (1 - sky.night * .82); cam.updateMatrixWorld(); FOG.c.y = cam.position.y; U.uPlayer.value.set(focus.x, focus.y, focus.z, o.push || 1.5); if (o.see !== false) { eye.set(focus.x, focus.y + 1.7, focus.z).applyMatrix4(cam.matrixWorldInverse); U.uEye.value.copy(eye); } else U.uEye.value.set(0, 0, 0);
    // shadows sit a little ahead of the camera so more of what you see is covered
    cam.getWorldDirection(tmp); const k = T.shadowR * .42; tmp.y = 0; tmp.normalize().multiplyScalar(k).add(focus); tmp.y = focus.y; const mv = Math.hypot(tmp.x - shC.x, tmp.z - shC.z, tmp.y - shC.y) > T.shadowR * .06; if (mv) shC.copy(tmp);
    sky.follow(shC); if (field.update(cam, shC, T.shadowR, mv) || fr % T.shEvery === 0) shadows(); terr.update(cam.position.x, cam.position.z); const gx = focus.x + (tmp.x - focus.x) * .5, gz = focus.z + (tmp.z - focus.z) * .5; grass.update(gx, gz, cam, land); flowers.update(gx, gz); air.update(tmp.set(lerp(cam.position.x, focus.x, .5), lerp(cam.position.y, focus.y, .6) + 1, lerp(cam.position.z, focus.z, .5)));
    thin(t); for (const s of swap) { const n = Math.hypot(s.x - cam.position.x, s.z - cam.position.z) < s.d; if (n !== s.n) { s.n = n; s.a.children.forEach(m => { if (n) m.layers.enable(0); else m.layers.disable(0); if (n) m.layers.enable(LAY.mirror); else m.layers.disable(LAY.mirror); }); s.b.visible = !n; } }
    if (mirror.rt && water.visible(cam) && fr % T.reflEvery === 0) { const g = grass.mesh.visible; mirror.render(cam); }
    if (post) { renderer.setRenderTarget(post.hdr); renderer.clear(); renderer.render(scene, cam); post.render(cam, (.8 + sky.mood.forest * .5 + sky.mood.glow * .8) * (sky.st?.haze || sky.haze)); } else { renderer.toneMappingExposure = sky.expo; renderer.setRenderTarget(null); renderer.render(scene, cam); }
  }
  await step(.98, "Opening the gate"); resize();
  const settled = () => { for (const m of early) m.material.dispose(); early.length = 0; };      // the stand-ins may go once the real characters use their shaders
  return Object.assign(W, { resize, settled, render, post, shadows, prepare, info: () => { const i = renderer.info.render, r = { calls: i.calls, tris: i.triangles, programs: renderer.info.programs.length }; renderer.info.reset(); return r; } });
}
