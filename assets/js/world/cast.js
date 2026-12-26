/* The cast: villagers, vehicles and animals. Every villager or car is one mesh with a few rigid bones, so a crowd stays cheap. */
import { THREE, U, solidMat, leafMat, clamp, lerp, TAU, rng } from "./core.js";
import { LAY } from "./field.js";
import { softMat, AvatarKit, CrowdKit, blankFaces, somebody } from "../people.js";
import { Zoo, critterMat } from "../critters.js";
import { Garage } from "../vehicles.js";

const V = new THREE.Vector3(), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), E = new THREE.Euler(), UP = new THREE.Vector3(0, 1, 0);

/* the soft material of people.js, dimmed at night, lit by the street lamps and with a little light of its own so faces stay readable in the shade */
const LAMP = `uniform float uNight; uniform sampler2D uRegB; uniform sampler2D uHgt; varying vec3 vWPp;
vec3 lampLight(vec3 p, vec3 alb){ if (uNight < .03) return vec3(0.); vec2 q = p.xz + 321.; float l = textureLod(uRegB, q / 642., 0.).a, g = textureLod(uHgt, (p.xz + 320.5) / 641., 0.).r; return alb * vec3(1., .6, .26) * l * uNight * 1.15 * exp(-max(p.y - max(g, 0.) - 2.5, 0.) * .3); }`;
export const MS = 1.5;      // one metre of a person in world units
const soft = (W, face, inst) => ({ face, env: W.env, envI: .5, dim: U.uNight, uniforms: { uNight: U.uNight, uRegB: U.uRegB, uHgt: U.uHgt }, parsV: "varying vec3 vWPp;", endV: inst ? "vWPp = (modelMatrix * instanceMatrix * vec4(transformed, 1.)).xyz;" : "vec4 wq = vec4(transformed, 1.); vWPp = (modelMatrix * wq).xyz;", pars: LAMP, glow: "diffuseColor.rgb * mix(.13, step(11.5, gKind) * -.05 + .08, uNight) + lampLight(vWPp, diffuseColor.rgb) * (1. - .35 * step(11.5, gKind))", key: "world" });
export function peopleMat(W, face) { return softMat(soft(W, face)); }
/* one stand-in per shader (a person, an animal, something with thin wings), so the graphics driver can prepare them before anybody exists */
export function warmCast(W) { const g = new THREE.BufferGeometry(), f = blankFaces(2), a = soft(W, f, true), animal = side => { const m = critterMat({ ...a, uniforms: { ...a.uniforms, uAnim: { value: null }, uTintAB: { value: new THREE.Vector2() } } }); m.side = side; return new THREE.InstancedMesh(g, m, 1); }; return [new THREE.SkinnedMesh(g, peopleMat(W, f)), animal(THREE.FrontSide), animal(THREE.DoubleSide)]; }
export function makeCast(T, pack, W, people) {
  const { scene, land } = W;
  /* ---------- villagers: sculpted people (people.js), dressed for the region they live in ---------- */
  const folk = new CrowdKit(people.villagers, peopleMat(W, blankFaces(Object.keys(people.villagers.head.faces).length * 2))), CLIM = { 5: "cold", 3: "hot", 2: "sea" }, recent = [], LV = T.name === "low" ? [0, 13] : T.name === "medium" ? [11, 32] : [16, 44]; people.vfaces.then(t => folk.setFaces(t)).catch(e => console.warn("faces", e));
  function villager(R, name, reg = 0, o = {}) {
    const p = o.who || somebody(R, folk.faces, CLIM[reg] || "any", recent, o.kids, o.sex), f = folk.make(p); f.onFirst = () => show(f); f.g.scale.setScalar(MS * (.96 + R() * .09));
    return { g: f.g, fig: f, body: f.body, legs: f.legs, knees: f.knees, arms: f.arms, elbows: f.elbows, hands: f.hands, head: f.head, kid: folk.faces[p.face].sk === "k", name, x: 0, y: 0, z: 0, vy: 0, yaw: 0, kv: null, ph: R() * 10, wait: 0, see(d, t, dt) { let l = d < LV[0] ? 0 : d < LV[1] ? 1 : 2; while (!f.detail(l) && l < 2) l++; if (f.mesh) f.mesh.castShadow = d < 60; if (d < 55) f.live(t, dt); } };
  }
  /* ---------- vehicles: modelled in Blender (vehicles.js) ---------- */
  const garage = new Garage(people.vehicles, peopleMat(W, blankFaces(2)), new THREE.MeshStandardMaterial({ color: "#1d2c36", roughness: .05, metalness: .1, envMap: W.env, envMapIntensity: 1, transparent: true, opacity: .34, depthWrite: false, side: THREE.DoubleSide })), low = T.name === "low" ? 1 : 0, CARS = { suv: "electric SUV", hatch: "city car", roadster: "roadster" };
  function vehicle(model, color, o) { const v = garage.make(model, color, 1 + low, MS), m = v.mesh; m.castShadow = m.receiveShadow = true; m.layers.enable(LAY.shadow); m.layers.enable(LAY.mirror); v.near = d => v.detail(Math.min(2, (d < 17 ? 0 : d < 50 ? 1 : 2) + low)); return Object.assign(v, { x: 0, z: 0, y: 0, vy: 0, prevG: 0, yaw: 0, speed: 0 }, o); }
  const car = (color, model = "suv") => vehicle(model, color, { kind: "car", name: CARS[model], r: 1.95, maxS: model === "roadster" ? 29 : 25, turn: 2.4, lean: false, probes: [[-1.1, 1.25], [0, 1.3], [1.1, 1.25]] });
  const bike = color => vehicle("bike", color, { kind: "bike", name: "Minnal electric bike", r: 1.15, maxS: 30, turn: 3.2, lean: true, probes: [[-.55, .66], [.55, .66]] });
  /* a figure takes the seat: hips on the cushion, hands and feet find their places by themselves. holder = what is moved (its parent is v.body) */
  function sit(f, v, holder = f.g) { const b = v.kind === "bike", a = b ? .50 : -.16, s = f.g.scale.x, [, hy, hz] = f.hip, S = v.seat; f.body.rotation.set(a, 0, 0); f.body.position.set(0, 0, 0); holder.position.set(S[0], S[1] - (hy * Math.cos(a) - hz * Math.sin(a)) * s, S[2] - (hy * Math.sin(a) + hz * Math.cos(a)) * s); holder.rotation.set(0, 0, 0); f.autoElbow = false; f.holds = v.holds; f.head.rotation.set(b ? -.34 : .06, 0, 0); f.grip(0, .85); f.grip(1, .85); }
  function driver(v, R, reg) { const n = villager(R, "", reg); v.body.add(n.g); sit(n.fig, v); n.fig.g.scale.setScalar(MS * .97); sit(n.fig, v); v.driver = n; return n; }

  /* ---------- animals: sculpted in Blender, animated on the graphics card (critters.js) ---------- */
  const herds = [], zoo = new Zoo(people.animals, soft(W, blankFaces(2), true));
  function flock(name, list, o = {}) { if (!list.length) return null; const h = zoo.herd(name, list, o), m = h.m; m.receiveShadow = !!o.shadow; m.castShadow = !!o.shadow; if (o.shadow) m.layers.enable(LAY.shadow); if (o.mirror) m.layers.enable(LAY.mirror); scene.add(m); list.forEach((a, i) => { h.set(i, a.x || 0, a.y ?? -99, a.z || 0, a.yaw || 0, a.s || 1); h.play(i, o.mv || "idle", 0, 0); }); h.done(); herds.push(h); return h; }

  /* ---------- small things that only turn: one instanced mesh per kind ---------- */
  function herd(name, list, o = {}) {
    const s = pack[name], l = pack[name + ".leaf"], geo = s || l, n = list.length; if (!geo || !n) return null; const g = new THREE.BufferGeometry(); for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); g.setIndex(geo.index);
    const a = new Float32Array(n * 4), b = new Float32Array(n * 4); list.forEach((it, i) => { const c = it.tint ? new THREE.Color(it.tint) : { r: 1, g: 1, b: 1 }; a.set([c.r, c.g, c.b, 1], i * 4); b.set([12, 0, it.ph ?? i * 1.7 % 6, 0], i * 4); }); g.setAttribute("iA", new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute("iB", new THREE.InstancedBufferAttribute(b, 4));
    const m = new THREE.InstancedMesh(g, s ? solidMat(T, { env: W.env }) : leafMat(T, { wind: 0, flutter: 0 }), n); m.frustumCulled = false; m.receiveShadow = !!o.shadow; if (o.shadow) { m.castShadow = true; m.layers.enable(LAY.shadow); } if (o.mirror) m.layers.enable(LAY.mirror); scene.add(m); const h = { name, list, m, ...o, set(i, x, y, z, yaw, s = 1, pitch = 0, roll = 0) { E.set(pitch, yaw, roll, "YXZ"); M4.compose(V.set(x, y, z), Q.setFromEuler(E), S.set(s, s, s)); m.setMatrixAt(i, M4); } }; herds.push(h); list.forEach((it, i) => h.set(i, it.x, it.y ?? 0, it.z, it.yaw || 0, it.s || 1)); return h;
  }

  /* the avatar: yours and those of your friends */
  const kit = new AvatarKit(people.pack, peopleMat(W, people.face), people.wardrobe);
  function show(f, shadow = true) { const m = f.mesh; m.castShadow = shadow; m.receiveShadow = true; if (shadow) m.layers.enable(LAY.shadow); m.layers.enable(LAY.mirror); return f; }
  function avatar(look, lod) { const now = kit.has(look, lod) ? lod : 1, f = show(kit.make(look, now)); f.g.scale.setScalar(MS); if (now !== lod || !kit.has(look, now)) kit.ready(look, lod).then(() => f.look === look && f.wear(look, lod)).catch(() => { }); return f; }
  return { villager, car, bike, sit, driver, herd, flock, zoo, herds, avatar, kit, show };
}
