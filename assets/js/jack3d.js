/* Jagadeesan in 3D for the home page: sculpted in Blender, dressed from data/content.js → wardrobe.
   Usage: const j = await mountJack3D(el, { wardrobe, look, onPoke }); j.setLook(look); j.poke(); */
import { THREE, Pack, AvatarKit, softMat, loadFaces } from "./people.js";
import { EMOTES, LONG, act, toneOf } from "./emotes.js";
import { RoomEnvironment } from "../vendor/RoomEnvironment.js";
const TAU = Math.PI * 2, find = (list, id) => list.find(x => x.id === id) || list[0], BASE = new URL("../people/", import.meta.url).href;
/* light for the times of day in the opening picture: [sky, ground, strength], [sun colour, strength, from], fill, rim, environment, exposure, shadow */
const LIGHTS = {
  studio: { hemi: ["#e6eeff", "#c79a78", 1.35], sun: ["#fff0dc", 2.7, [-2.4, 3.6, 3.6]], fill: ["#ffeadb", .95], rim: ["#ff9f8a", 1.9, [3, 2.2, -3.5]], env: .5, exp: 1.12, sh: 0 },
  day: { hemi: ["#dcebff", "#86b06a", 1.45], sun: ["#fff4e0", 3.0, [1.7, 5.4, 2.3]], fill: ["#ffeadb", .7], rim: ["#eef6ff", 1.5, [-3, 2.6, -3.2]], env: .5, exp: 1.1, sh: .42 },
  evening: { hemi: ["#f0c4d2", "#6d7a45", 1.05], sun: ["#ffb877", 2.3, [-3.6, 2.3, -1.5]], fill: ["#ffd8c2", 1.55], rim: ["#ffac68", 3.2, [-3, 1.8, -3]], env: .42, exp: 1.08, sh: .4 },
  night: { hemi: ["#8ea4ff", "#22443a", 1.15], sun: ["#b9c8ff", 1.5, [-2.6, 3.8, 1.8]], fill: ["#d9dcff", .75], rim: ["#8fa6ff", 2.4, [3, 2.4, -3]], env: .3, exp: 1.06, sh: .34 }
};
let ENV = null;
export function getEnv(renderer) { if (!ENV) { const pm = new THREE.PMREMGenerator(renderer); ENV = pm.fromScene(new RoomEnvironment(), .04).texture; pm.dispose(); } return ENV; }
export { THREE };
export function lookName(W, L) {
  const w = [find(W.hats, L.hat).word, find(W.glasses, L.glasses).word, find(W.neck, L.neck).word].filter(Boolean);
  return [...w.slice(0, 2), find(W.tops, L.top).name].join(" ");
}
export function randomLook(W, rnd = Math.random) {
  const p = (a, none = 0) => (none && rnd() < none ? a[0] : a[1 + Math.floor(rnd() * (a.length - 1))] || a[0]).id;
  const any = a => a[Math.floor(rnd() * a.length)].id;
  return { top: any(W.tops), pants: any(W.pants), shoes: any(W.shoes), hat: p(W.hats, .5), glasses: p(W.glasses, .6), neck: p(W.neck, .65), hand: p(W.hand, .6) };
}

export async function mountJack3D(el, { wardrobe: W, look, onPoke, light = "studio", room = 0 } = {}) {
  const phone = matchMedia("(max-width:760px)").matches, [pack, face] = await Promise.all([Pack.load(BASE + "avatar.pack"), loadFaces(BASE + "avatar_face.webp", phone ? 512 : 1024, 8)]);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" }); renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.12;
  const mat = softMat({ face, env: getEnv(renderer), envI: .5 }), kit = new AvatarKit(pack, mat, W); let L = { ...(look || randomLook(W)) }; await kit.ready(L, 1);      // the rough version shows first, the fine one follows
  const cv = renderer.domElement; cv.style.cssText = `position:absolute;left:0;bottom:0;width:100%;height:${100 * (1 + room)}%;max-width:none;display:block;touch-action:manipulation`;      // room: extra height above him (share of the box), so a jump is not cut off
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, .1, 30); cam.position.set(0, 1.14, 4.95); cam.lookAt(0, .945, 0);
  scene.add(new THREE.HemisphereLight("#e6eeff", "#c79a78", 1.35)); const sun = new THREE.DirectionalLight("#fff0dc", 2.7); sun.position.set(-2.4, 3.6, 3.6); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 5; sun.shadow.bias = -.0008; sun.shadow.normalBias = .008; Object.assign(sun.shadow.camera, { left: -1.2, right: 1.2, top: 1.4, bottom: -1.2, near: .5, far: 12 }); sun.target.position.set(0, .9, 0); scene.add(sun, sun.target);
  const fill = new THREE.DirectionalLight("#ffeadb", .95); fill.position.set(.9, 1.1, 5); fill.target.position.set(0, 1.1, 0); scene.add(fill, fill.target); const rim = new THREE.DirectionalLight("#ff9f8a", 1.9); rim.position.set(3, 2.2, -3.5); scene.add(rim); const hemi = scene.children.find(o => o.isHemisphereLight), floor = new THREE.Mesh(new THREE.PlaneGeometry(6, 5), new THREE.ShadowMaterial({ color: "#0a1c18", opacity: 0 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  /* change the light, over about a second */
  let now = null, from = null, to = null, lt = 1, up = false; const nums = L => [L.hemi[2], L.sun[1], ...L.sun[2], L.fill[1], L.rim[1], ...L.rim[2], L.env, L.exp, L.sh], cols = L => [L.hemi[0], L.hemi[1], L.sun[0], L.fill[0], L.rim[0]].map(c => new THREE.Color(c)), read = L => ({ n: nums(L), c: cols(L) });
  const shine = () => { const [h, s, sx, sy, sz, f, r, rx, ry, rz, e, x, g] = now.n; hemi.intensity = h; hemi.color.copy(now.c[0]); hemi.groundColor.copy(now.c[1]); sun.intensity = s; sun.position.set(sx, sy, sz); sun.color.copy(now.c[2]); fill.intensity = f; fill.color.copy(now.c[3]); rim.intensity = r; rim.position.set(rx, ry, rz); rim.color.copy(now.c[4]); mat.envMapIntensity = e; renderer.toneMappingExposure = x; floor.material.opacity = g; floor.visible = g > 0; };
  const setLight = (k, fast) => { to = read(LIGHTS[k] || LIGHTS.studio); from = now || to; lt = fast || !now ? 1 : 0; if (lt) { now = to; shine(); } if (up) start(); };
  const lightTick = dt => { if (lt >= 1) return; lt = Math.min(1, lt + dt / 1.4); const k = lt * lt * (3 - 2 * lt); now = { n: from.n.map((v, i) => v + (to.n[i] - v) * k), c: from.c.map((v, i) => v.clone().lerp(to.c[i], k)) }; shine(); };
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const root = new THREE.Group(); scene.add(root); const sh = document.createElement("canvas"); sh.width = sh.height = 64; { const x = sh.getContext("2d"), g = x.createRadialGradient(32, 32, 2, 32, 32, 31); g.addColorStop(0, "rgba(20,10,16,.55)"); g.addColorStop(.6, "rgba(20,10,16,.28)"); g.addColorStop(1, "rgba(20,10,16,0)"); x.fillStyle = g; x.fillRect(0, 0, 64, 64); }
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(1.25, .85), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sh), transparent: true, depthWrite: false })); shadow.rotation.x = -Math.PI / 2; shadow.position.y = .004; scene.add(shadow);
  const fig = kit.make(L, 1), P = fig.P; fig.mesh.castShadow = fig.mesh.receiveShadow = true; root.add(fig.g); el.innerHTML = ""; el.appendChild(cv);
  let wish = 0; const apply = l => { L = { ...L, ...l }; const my = ++wish, want = { ...L }; return kit.ready(want).then(() => { if (my === wish) { fig.wear(want, 0); start(); } }); };

  apply({}); fig.feel("happy", 2.8);

  // look at the pointer
  let ty = 0, tp = 0, yaw = 0, pitch = 0, lastMove = -9;
  addEventListener("pointermove", e => { const r = el.getBoundingClientRect(); ty = Math.max(-.6, Math.min(.6, (e.clientX - (r.left + r.width / 2)) / innerWidth * 1.9)); tp = Math.max(-.28, Math.min(.28, (e.clientY - (r.top + r.height * .3)) / innerHeight * 1.0)); lastMove = clock; }, { passive: true });

  setLight(light, true); let clock = 0, last = performance.now(), wave = 2.6, jy = 0, jv = 0, squash = 0, spinT = 0, pending = null, raf = 0, visible = true;
  function poke(next) { if (spinT > 0) return; const n = next || randomLook(W); spinT = 1e-4; onPoke && onPoke(n); kit.ready({ ...L, ...n }).then(() => { jv = 3.1; spinT = .65; pending = n; start(); }); }
  cv.addEventListener("click", () => poke());
  /* emotes, talking and little habits while nobody does anything */
  let em = null, calm = 0, bag = []; const emote = kind => { if (!kind) { if (!bag.length) bag = EMOTES.map(e => e[1]).sort(() => Math.random() - .5); kind = bag.pop(); } const T = LONG[kind] || 2.6; em = { kind, T, t: T }; wave = 0; calm = 0; start(); return EMOTES.find(e => e[1] === kind); };
  const hold = () => { const h = find(W.hand, L.hand).id; return h && h !== "none"; };
  function frame(now) {
    raf = 0; if (!visible || document.hidden) return; const dt = Math.min(.05, (now - last) / 1000); last = now; clock += dt; const t = clock; lightTick(dt);
    if (jv || jy > 0) { jv -= 11 * dt; jy += jv * dt; if (jy <= 0) { jy = 0; jv = 0; squash = .22; } }
    squash = Math.max(0, squash - dt * 1.4); root.position.y = jy; const sq = squash * Math.sin(squash * 30); root.scale.set(1 + sq * .5, 1 - sq * .5, 1 + sq * .5); shadow.material.opacity = 1 - Math.min(.7, jy * 1.6); shadow.scale.setScalar(1 - Math.min(.4, jy * .8));
    if (pending) { spinT -= dt; root.rotation.y = (1 - Math.max(0, spinT) / .65) * TAU; if (spinT < .33 && !pending.done) { L = { ...L, ...pending }; wish++; fig.wear({ ...L }, 0); pending.done = true; fig.feel(["happy", "laugh", "wink", "wow", "cool"][Math.floor(Math.random() * 5)], 1.8); } if (spinT <= 0) { spinT = 0; pending = null; delete L.done; } } else root.rotation.y = 0;
    if (t - lastMove > 3) { ty = Math.sin(t * .5) * .35; tp = Math.sin(t * .37) * .06; }
    yaw += (ty - yaw) * Math.min(1, dt * 6); pitch += (tp - pitch) * Math.min(1, dt * 6);
    P.head.rotation.set(pitch + Math.sin(t * 1.3) * .015, yaw * .78, Math.sin(t * 1.1) * .035 - yaw * .06); P.body.rotation.y = yaw * .28; P.body.position.y = Math.sin(t * 2.2) * .004;
    // relaxed stance, one hand on the item, a wave to say hello
    const sway = Math.sin(t * 1.1); P.legs[0].rotation.set(0, 0, -.06); P.legs[1].rotation.set(-.05, 0, .10); P.knees[1].rotation.x = .10; P.arms[1].rotation.set(sway * .05 - .04, 0, .06); P.elbows[1].rotation.x = -.26 + sway * .03;
    const w = wave > 0 ? Math.min(1, wave * 3) * Math.min(1, (2.6 - wave) * 4 + .001) : 0; if (wave > 0) wave -= dt; const it = hold() ? 1 : 0, mix = (a, b, k) => a + (b - a) * k;
P.arms[0].rotation.set(mix(it ? -.42 : -sway * .05 - .02, -.10, w), 0, mix(it ? -.10 : -.05, -1.05, w)); P.elbows[0].rotation.set(mix(it ? -1.25 : -.24, 0, w), mix(0, -1.35, w), mix(it ? .25 : 0, -1.45 + Math.sin(t * 11) * .26, w)); P.hands[0].rotation.set(0, mix(it ? .2 : 0, 0, w), 0); fig.grip(0, it ? .75 : mix(.12, .02, w));
    if (em && !pending) { em.t -= dt; if (em.t <= 0) { em = null; calm = 0; root.rotation.y = 0; } else { const o = act(fig, em.kind, em.T - em.t, em.t, t); root.position.y += o.y; root.rotation.y = o.yaw; } } else if ((calm += dt) > 11 && wave <= 0) { calm = 4; const q = ["look", "chin", "cool", "yawn", "wave"][Math.floor(Math.random() * 5)]; em = { kind: q, T: 3, t: 3 }; }
    fig.browUp = Math.max(0, Math.sin(t * .7)) * .5 + (jy > 0 ? 1.6 : 0) + w * .8; fig.live(t, dt); renderer.render(scene, cam); raf = requestAnimationFrame(frame);
  }
  function start() { if (!raf && visible && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(frame); } }
  const size = () => { const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; renderer.setSize(w, h * (1 + room), false); cam.aspect = w / h; if (room) cam.setViewOffset(w, h, 0, -room * h, w, h * (1 + room)); cam.updateProjectionMatrix(); start(); };
  new ResizeObserver(size).observe(el); size(); new IntersectionObserver(es => { visible = es[0].isIntersecting; start(); }).observe(el); document.addEventListener("visibilitychange", start); up = true; start();
  (window.requestIdleCallback || setTimeout)(() => pack.all(n => !n.includes("~")).catch(() => { }), { timeout: 4000 });      // unpack the rest of the wardrobe quietly
  return { setLight, get look() { return { ...L }; }, setLook(l) { apply(l).then(() => { jv = Math.max(jv, 1.5); fig.feel(l.glasses && l.glasses !== "none" ? "cool" : l.hat && l.hat !== "none" ? "wink" : ["happy", "wow", "soft"][Math.floor(Math.random() * 3)], 1.6); }); }, poke, emote, say(text) { fig.feel(toneOf(text), 1.4 + text.length * .03); fig.talk = Math.min(4, text.length * .032); start(); }, wave() { wave = 2.6; em = null; fig.feel("happy", 2.4); }, fig, THREE };
}
