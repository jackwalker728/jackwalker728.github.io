/* The model viewer: people, animals and vehicles from the world on a turntable. Drag to turn, use the buttons to come closer.
   const v = await mountViewer(el, { wardrobe, look, onInfo }); v.show("bike"); v.wire(true); */
import { THREE, Pack, AvatarKit, softMat, loadFaces, blankFaces } from "./people.js";
import { Garage } from "./vehicles.js";
import { Zoo } from "./critters.js";
import { getEnv } from "./jack3d.js";
const BASE = new URL("../people/", import.meta.url).href, TAU = Math.PI * 2, clamp = (v, a, b) => v < a ? a : v > b ? b : v;

/* at = height the camera looks at, r = how much space it needs (metres), yaw = first view */
export const MODELS = [
  { id: "me", name: "Jagadeesan", kind: "Character", at: .92, r: 1.02, yaw: .35 },
  { id: "bike", name: "Electric bike", kind: "Vehicle", color: "#d6101f", at: .74, r: 1.12, yaw: .95 },
  { id: "roadster", name: "Roadster", kind: "Vehicle", color: "#2f7fd8", at: .62, r: 2.05, yaw: .7 },
  { id: "suv", name: "Electric SUV", kind: "Vehicle", color: "#6f7f86", at: .82, r: 2.2, yaw: .7 },
  { id: "cow", name: "Cow", kind: "Animal", at: .78, r: 1.12, yaw: .8, mv: "idle", tint: "b", color: "#8a5230", speed: .55 },
  { id: "deer", name: "Deer", kind: "Animal", at: .72, r: .92, yaw: .8, mv: "idle", speed: .55 },
  { id: "penguin", name: "Penguin", kind: "Animal", at: .30, r: .40, yaw: .5, mv: "idle", speed: .7 },
  { id: "whale", name: "Sky whale", kind: "Animal", at: 0, r: .58, yaw: .9, mv: "swim", speed: .9, air: 1 }
];

export async function mountViewer(el, { wardrobe: W, look, onInfo } = {}) {
  const phone = matchMedia("(max-width:760px)").matches, renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" }); renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const env = getEnv(renderer), cv = renderer.domElement; cv.style.cssText = "width:100%;height:100%;display:block;touch-action:pan-y;cursor:grab"; el.append(cv);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(26, 1, .05, 60); scene.add(new THREE.HemisphereLight("#eaf3ff", "#b9c9bd", 1.35)); const sun = new THREE.DirectionalLight("#fff3e0", 2.7); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 6; sun.shadow.normalBias = .01; sun.shadow.bias = -.0006; scene.add(sun, sun.target); const fill = new THREE.DirectionalLight("#ffe9da", .8), rim = new THREE.DirectionalLight("#dfeaff", 1.7); fill.position.set(1.5, 1.2, 5); rim.position.set(3, 2.6, -3.6); scene.add(fill, rim);
  const stand = new THREE.Group(), floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ color: "#14302b", opacity: .24 })), ring = new THREE.Mesh(new THREE.RingGeometry(.995, 1, 160), new THREE.MeshBasicMaterial({ color: "#14302b", transparent: true, opacity: .3 })); floor.rotation.x = ring.rotation.x = -Math.PI / 2; floor.receiveShadow = true; ring.position.y = .002; scene.add(stand, floor, ring);
  const ready = new Map(), solid = [], mk = o => { const m = softMat({ env, envI: .55, ...o }); solid.push(m); return m; }; let packs = {};
  const pack = n => packs[n] ||= Pack.load(BASE + n + ".pack"), LV = phone ? 1 : 0;

  /* ---------- building the models: each has { g, tick(t, dt), wire(on), info } ---------- */
  const tris = o => { let n = 0; o.traverse(m => { if (m.isMesh) n += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; }); return Math.round(n); };
  async function avatar() { const p = await pack("avatar"), face = await loadFaces(BASE + "avatar_face.webp", phone ? 512 : 1024, 8), kit = new AvatarKit(p, mk({ face }), W); await kit.ready(look, LV); return kit; }
  const kit = () => ready.get("kit") || (ready.set("kit", avatar()), ready.get("kit")), person = async () => { const k = await kit(), f = k.make(look, LV); f.mesh.castShadow = f.mesh.receiveShadow = true; return f; };
  const make = {
    async me() { const k0 = await kit(), f = await person(); let hello = 0; return { g: f.g, bones: f.bones.length, levels: 2, async lod(l) { await k0.ready(look, l); f.wear(look, l); }, tick(t, dt) { f.rest(t, 1); f.head.rotation.set(Math.sin(t * .8) * .03, Math.sin(t * .5) * .2, 0); hello += dt; const w = hello % 9; if (w < 2.4) f.wave(0, t, Math.min(1, w * 3, (2.4 - w) * 3)); f.live(t, dt); } }; },
    async car(m) {
      const p = await pack("vehicles"), names = [m.id + (LV ? "~1" : ""), m.id + ".glass"].map(n => p.index.has(n) ? n : null); await p.need(names); const mat = mk({ face: blankFaces(2) }), glass = new THREE.MeshStandardMaterial({ color: "#1d2c36", roughness: .05, metalness: .1, envMap: env, transparent: true, opacity: .34, depthWrite: false, side: THREE.DoubleSide }), v = new Garage(p, mat, glass).make(m.id, m.color, LV, 1); v.mesh.castShadow = v.mesh.receiveShadow = true; let rider = null;
      if (m.id === "bike") { rider = await person(); const f = rider, a = .5, [, hy, hz] = f.hip, S = v.seat; v.body.add(f.g); f.body.rotation.set(a, 0, 0); f.g.position.set(S[0], S[1] - (hy * Math.cos(a) - hz * Math.sin(a)), S[2] - (hy * Math.sin(a) + hz * Math.cos(a))); f.autoElbow = false; f.holds = v.holds; f.head.rotation.set(-.34, 0, 0); f.grip(0, .85); f.grip(1, .85); }
      return { g: v.g, bones: v.info.bones.length + (rider ? rider.bones.length : 0), levels: 3, async lod(l) { await p.need([p.pick(m.id, l)]); v.detail(l); if (rider) { const k = await kit(); await k.ready(look, Math.min(l, 1)); rider.wear(look, Math.min(l, 1)); } }, tick(t, dt) { const s = Math.sin(t * .6) * .22; v.steer(s); for (const w of v.wheels) w.rotation.x += dt * 2.2; if (rider) { rider.head.rotation.set(-.34, s * .8, 0); rider.live(t, dt); } } };
    },
    async animal(m) { const p = await pack("animals"), n = LV ? m.id + "~1" : m.id; await p.need([n, m.id + "~1"]); const z = new Zoo(p, { env, envI: .55, face: blankFaces(2) }), h = z.herd(m.id, [{ tint: m.color }], { tint: m.tint, mv: m.mv }); h.detail(!LV); const g = new THREE.Group(); h.m.castShadow = h.m.receiveShadow = true; g.add(h.m); h.set(0, 0, 0, 0, 0, 1); solid.push(h.m.material); return { g, bones: h.k.H.bones.length, levels: 2, async lod(l) { await p.need([p.pick(m.id, l)]); h.detail(!l); }, tick(t, dt) { h.set(0, 0, m.air ? Math.sin(t * .8) * .03 : 0, 0, 0, 1); h.play(0, m.mv, dt * m.speed, dt); h.done(); } }; }
  };
  const get = m => { if (!ready.has(m.id)) ready.set(m.id, (m.id === "me" ? make.me() : m.kind === "Animal" ? make.animal(m) : make.car(m)).then(x => { x.m = m; x.g.visible = false; stand.add(x.g); x.tris = tris(x.g); x.at = LV; return x; })); return ready.get(m.id); };

  /* ---------- camera: turning, with a little swing after letting go ---------- */
  let yaw = .5, pitch = .16, vy = 0, near = 1, nearTo = 1, cur = null, want = null, grab = null, spin = 1, raf = 0, last = 0, clock = 0, on = true, wired = false, pop = 1; const at = new THREE.Vector3(0, .9, 0), size = { v: 1 };
  const start = () => { if (!raf && on && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(frame); } }, still = () => document.documentElement.classList.contains("no-motion") || matchMedia("(prefers-reduced-motion:reduce)").matches;
  function frame(now) {
    raf = 0; if (!on || document.hidden) return; const dt = Math.min(.05, (now - last) / 1000); last = now; clock += dt; if (!grab) { yaw += vy * dt; vy *= Math.exp(-dt * 2.6); if (!still()) yaw += spin * .16 * dt; } near += (nearTo - near) * (1 - Math.exp(-dt * 7));
    if (cur) { const m = cur.m, k = 1 - Math.exp(-dt * 8); at.y += (m.at - at.y) * k; size.v += (m.r - size.v) * k; pop = Math.min(1, pop + dt * 2.6); const e = 1 - (1 - pop) ** 3; cur.g.scale.setScalar(.86 + .14 * e); cur.tick(clock, dt); ring.scale.setScalar(size.v * .98); ring.visible = floor.visible = !m.air; }
    const s = size.v * near, d = s / Math.tan(cam.fov * Math.PI / 360) / Math.min(1, cam.aspect * .94) * 1.08; cam.position.set(Math.sin(yaw) * Math.cos(pitch) * d, at.y + Math.sin(pitch) * d, Math.cos(yaw) * Math.cos(pitch) * d); cam.lookAt(at); const c = sun.shadow.camera, q = size.v * 1.5; if (c.right !== q) { c.left = c.bottom = -q; c.right = c.top = q; c.near = .1; c.far = q * 6; c.updateProjectionMatrix(); } sun.target.position.copy(at); sun.position.set(Math.sin(yaw - .75) * q * 1.6, at.y + q * 2.3, Math.cos(yaw - .75) * q * 1.6);      // the light travels with the camera, so every side is seen well lit
    renderer.render(scene, cam); raf = requestAnimationFrame(frame);
  }
  cv.addEventListener("pointerdown", e => { grab = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now() }; vy = 0; spin = 0; cv.setPointerCapture(e.pointerId); cv.style.cursor = "grabbing"; });
  cv.addEventListener("pointermove", e => { if (!grab || e.pointerId !== grab.id) return; const dx = e.clientX - grab.x, dy = e.clientY - grab.y, now = performance.now(); yaw -= dx * .0085; pitch = clamp(pitch + dy * .005, -.12, 1.1); vy = -dx * .0085 / Math.max(.008, (now - grab.t) / 1000); vy = clamp(vy, -7, 7); grab.x = e.clientX; grab.y = e.clientY; grab.t = now; });
  const drop = () => { if (grab && performance.now() - grab.t > 90) vy = 0; grab = null; cv.style.cursor = "grab"; }; cv.addEventListener("pointerup", drop); cv.addEventListener("pointercancel", drop);
  const fit = () => { const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); start(); }; new ResizeObserver(fit).observe(el); fit(); new IntersectionObserver(e => { on = e[0].isIntersecting; start(); }).observe(el); document.addEventListener("visibilitychange", start);

  const api = {
    async show(id) { const m = MODELS.find(x => x.id === id) || MODELS[0]; want = m.id; onInfo?.({ m, loading: !ready.has(m.id) }); const x = await get(m); if (want !== m.id) return; if (cur && cur !== x) cur.g.visible = false; cur = x; x.g.visible = true; pop = still() ? 1 : 0; yaw = m.yaw; pitch = .14; vy = 0; nearTo = 1; spin = 1; await api.wire(wired); start(); },
    /* lines instead of surfaces, with the lighter model, so the lines stay readable */
    async wire(v) { wired = v; for (const m of solid) if (m.wireframe !== v) { m.wireframe = v; m.needsUpdate = true; } floor.material.opacity = v ? .1 : .24; const x = cur; if (!x) return; const l = v ? 1 : LV; if (x.at !== l) { await x.lod(l); x.at = l; x.tris = tris(x.g); } if (cur === x) onInfo?.({ m: x.m, tris: x.tris, bones: x.bones, levels: x.levels }); start(); },
    zoom(k) { nearTo = clamp(nearTo * k, .42, 1.5); start(); }, turn(a) { vy = a; spin = 0; start(); }, get cur() { return cur; }
  };
  return api;
}
