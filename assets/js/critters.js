/* The animals: sculpted in Blender (tools/people), one instanced mesh per kind. All movements are recorded once into a small
   texture (24 to 32 steps per movement, 3 texels per bone), so a whole herd walks, grazes and blinks on the graphics card. */
import { THREE, softMat } from "./people.js";
const TAU = Math.PI * 2, clamp = (v, a, b) => v < a ? a : v > b ? b : v, sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, sin = Math.sin, cos = Math.cos, bell = (x, c, w) => { let d = Math.abs(x - c); d = Math.min(d, TAU - d); return d > w ? 0 : .5 + .5 * cos(d / w * Math.PI); };
const STEPS = 32;

/* ---------- movements: b(name, x, y, z) turns a bone, b.at(name, x, y, z) moves it; p runs 0 .. 2 pi ---------- */
const lids = (b, v) => { b.lid("lidL", v); b.lid("lidR", v); };
/* four legs. f = front, h = hind; S = side; o = where in the cycle this leg is */
function leg(b, S, front, p, amp, bend, k = 1) { const u = (front ? "fa" : "ha") + S, l = (front ? "fb" : "hb") + S, sw = Math.max(0, cos(p)), a = -sin(p) * amp; b(u, (a - .08 * sw) * k); b(l, (front ? sw * bend : -sw * bend * .55 + a * -.10) * k + (front ? 0 : 0)); }
function quad(o) {
  return {
    walk(b, p) { const A = o.amp, B = o.bend; leg(b, "L", 0, p, A, B); leg(b, "L", 1, p - 1.35, A, B); leg(b, "R", 0, p - Math.PI, A, B); leg(b, "R", 1, p - Math.PI - 1.35, A, B); b.at("root", 0, Math.abs(sin(p)) * o.bob - o.bob * .4, 0); b("root", 0, 0, sin(p) * .018); b("chest", 0, sin(p) * .03, 0); b("neck", .02 + sin(p * 2) * .035, 0, 0); b("head", .04 - sin(p * 2) * .05, 0, 0); b("tailA", .10, 0, sin(p) * .16); b("tailB", 0, 0, sin(p - .7) * .24); b("earL", 0, 0, sin(p * 2) * .07); b("earR", 0, 0, -sin(p * 2) * .07); },
    idle(b, p) { const br = sin(p * 3); b.at("root", 0, br * .003, 0); b("chest", br * .006, 0, 0); b("neck", sin(p) * .05, sin(p + .6) * .16, 0); b("head", sin(p * 2 + 1) * .04, sin(p + .2) * .20, sin(p) * .05); const f = bell(p, 1.3, .28) - bell(p, 1.75, .22) * .6, g = bell(p, 4.1, .30); b("earL", 0, f * .35, f * .45 + g * .2); b("earR", 0, -g * .35, -g * .5 - f * .2); b("tailA", .04, 0, sin(p * 2) * .30); b("tailB", 0, 0, sin(p * 2 - .9) * .50); lids(b, Math.max(bell(p, 2.2, .22), bell(p, 5.1, .22), bell(p, 5.55, .2))); },
    graze(b, p) { const c = Math.max(0, sin(p * 6)); b("chest", o.gz[0], 0, 0); b("neck", o.gz[1] + sin(p) * .04, sin(p) * .10, 0); b("head", o.gz[2] + c * .03, sin(p + .5) * .08, 0); b("jaw", c * .22); for (const S of ["L", "R"]) { b("fa" + S, -o.gz[0] * .9 + (S === "L" ? -.18 : .10)); b("fb" + S, .05); } b("tailA", .04, 0, sin(p * 2) * .34); b("tailB", 0, 0, sin(p * 2 - .9) * .55); const f = bell(p, 1.8, .3); b("earL", 0, f * .3, f * .5); b("earR", 0, -bell(p, 4.6, .3) * .3, -bell(p, 4.6, .3) * .5); lids(b, .22 + .78 * bell(p, 3.3, .22)); }
  };
}
const both = (b, n, f) => { f("L", 1, n + "L"); f("R", -1, n + "R"); };
const deer = quad({ amp: .42, bend: .95, bob: .010, gz: [.16, 1.02, .30] });
/* bounding: hind legs push together, front legs land together */
deer.run = (b, p) => { b.at("root", 0, Math.max(0, sin(p)) * .16, 0); b("root", -cos(p) * .20); b("chest", cos(p) * .10); b("neck", cos(p) * .12 - .05); b("head", .05 - cos(p) * .06); for (const S of ["L", "R"]) { const o = S === "L" ? .25 : 0; b("fa" + S, -.75 * sin(p - 1.0 + o) - .15); b("fb" + S, Math.max(0, sin(p - .1 + o)) * 1.25); b("ha" + S, .85 * sin(p + .5 + o) * .9); b("hb" + S, -Math.max(0, -sin(p + 1.1 + o)) * .9 - .05); } b("tailA", -.9); b("earL", .3, 0, -.25); b("earR", .3, 0, .25); };
const rabbit = {
  hop(b, p) { const up = Math.max(0, sin(p)), land_ = Math.max(0, -sin(p)); b.at("root", 0, up * .115 - land_ * .018, 0); b("root", -cos(p) * .30 * (.35 + up)); b("chest", cos(p) * .16); b("head", cos(p) * .16 + .02); both(b, "ear", (S, s, n) => { b(n, .18 + cos(p + .8) * .30, 0, -s * .05); b("tip" + S, .10 + cos(p + .2) * .34); }); both(b, "fa", (S, s, n) => b(n, -.55 * sin(p - .3) - .15)); both(b, "ha", (S, s, n) => { b(n, .75 * sin(p + 1.0) * (.5 + up)); b("hb" + S, .55 * up * cos(p) + .1 * up); }); b("tailA", cos(p) * .2); },
  idle(b, p) { const n = Math.max(0, sin(p * 11)) * bell(p, 2.4, 1.6), f = bell(p, 1.2, .3), g = bell(p, 4.6, .34); b.at("root", 0, sin(p * 3) * .0015, 0); b("head", .03 * sin(p * 2) - n * .03, sin(p) * .26, sin(p + 1) * .05); b("earL", f * .32, 0, f * .20 + g * .1); b("earR", g * .36, 0, -g * .22); b("tipL", .12 + f * .5); b("tipR", .12 + g * .6); b("tailA", sin(p * 11) * .10 * bell(p, 4, .7)); lids(b, Math.max(bell(p, 3.1, .2), bell(p, 5.7, .2))); },
  graze(b, p) { const c = Math.max(0, sin(p * 9)); b("chest", .30); b("head", .34 + c * .05, sin(p) * .10, 0); both(b, "fa", (S, s, n) => b(n, -.38)); b("earL", -.10 + bell(p, 2, .3) * .4, 0, .1); b("earR", -.10 + bell(p, 4, .3) * .4, 0, -.1); b("tipL", .15); b("tipR", .15); lids(b, .15 + .85 * bell(p, 3.5, .2)); }
};
const duck = {
  swim(b, p) { const s = sin(p); b("root", sin(p * 2) * .012, 0, s * .025); b("neck", .05 + sin(p * 2) * .07); b("head", -.05 - sin(p * 2) * .07, s * .05, 0); b("tailA", 0, sin(p * 2) * .10, 0); both(b, "foot", (S, q, n) => b(n, (q > 0 ? s : -s) * .75)); lids(b, bell(p, 4, .3)); },
  idle(b, p) { duck.swim(b, p); b("head", -.02, sin(p) * .55, 0); b("tailA", 0, sin(p * 5) * .22 * bell(p, 2.2, .9), 0); b("wingL", 0, 0, bell(p, 4.6, .4) * .3); b("wingR", 0, 0, -bell(p, 4.6, .4) * .3); lids(b, Math.max(bell(p, 1, .25), bell(p, 5.6, .25))); },
  dive(b, p) { b.at("root", 0, .045, .02); b("root", 1.42 + sin(p * 3) * .04); b("neck", .35); b("head", .25 + sin(p * 6) * .10); b("tailA", -.15 + sin(p * 5) * .14, sin(p * 5) * .12, 0); both(b, "foot", (S, q, n) => b(n, -.6 + sin(p * 4 + (q > 0 ? 0 : Math.PI)) * .7)); }
};
const penguin = {
  walk(b, p) { const s = sin(p); b.at("root", s * .012, Math.abs(cos(p)) * .010, 0); b("root", .05, s * .10, -s * .17); b("chest", 0, -s * .06, s * .07); b("head", -.04, -s * .05, s * .08); both(b, "wing", (S, q, n) => b(n, sin(p + (q > 0 ? 0 : Math.PI)) * .25, 0, q * (.50 + .16 * s * q))); both(b, "foot", (S, q, n) => { const k = Math.max(0, q > 0 ? -cos(p) : cos(p)); b(n, (q > 0 ? -s : s) * .5 - k * .2, 0, s * .17); b.at(n, 0, k * .030, (q > 0 ? s : -s) * .028); }); b("tailA", 0, s * .2, 0); },
  idle(b, p) { const f = bell(p, 3.6, .9), k = f * (.5 + .5 * sin(p * 14)); b.at("root", 0, sin(p * 3) * .001, 0); b("root", 0, 0, sin(p) * .02); b("chest", -f * .10); b("head", -.05 + sin(p * 2) * .05 - f * .20, sin(p + .4) * .45 * (1 - f), sin(p * 2) * .06); both(b, "wing", (S, q, n) => b(n, 0, 0, q * (.06 + .04 * sin(p * 2) + k * 1.1))); b("tailA", 0, sin(p * 9) * .3 * bell(p, 1.2, .5), 0); lids(b, Math.max(bell(p, 1.9, .22), bell(p, 5.2, .22), f * .6)); }
};
const crab = {
  walk(b, p) { b.at("root", 0, Math.abs(sin(p)) * .012, 0); b("root", 0, 0, sin(p) * .05); both(b, "", (S, s) => { for (let i = 0; i < 3; i++) { const q = p + i * 2.1 + (s > 0 ? 0 : Math.PI); b(`leg${i}` + S, 0, sin(q) * .20, s * Math.max(0, cos(q)) * .42); } b("claw" + S, -.12, s * .1, s * .15 * sin(p * .5) ** 2); b("hand" + S, -.55 - .10 * sin(p + s), 0, 0); b("pinch" + S, 0, s * .12 * (1 + sin(p * 2 + s)), 0); b("eye" + S, .10 * sin(p), 0, s * .06); }); },
  idle(b, p) { const f = bell(p, 2, .9), g = bell(p, 4.6, .8); b.at("root", 0, sin(p * 2) * .003, 0); both(b, "", (S, s) => { const w = s > 0 ? f : g; b("claw" + S, -.10 - w * .5, s * .1, s * w * .45); b("hand" + S, -.35 - w * .75, 0, 0); b("pinch" + S, 0, s * (.10 + .30 * w * (.5 + .5 * sin(p * 9))), 0); b("eye" + S, sin(p * 2 + s) * .12, sin(p) * .5, sin(p + s) * .08); for (let i = 0; i < 3; i++) b(`leg${i}` + S, 0, 0, s * .06 * Math.max(0, sin(p * 2 + i * 2))); }); }
};
const bird = {
  fly(b, p) { const s = sin(p), l = sin(p - .9); b.at("root", 0, -s * .022, 0); b("root", -.05 + cos(p) * .03); b("head", .05 - cos(p) * .03); both(b, "wingA", (S, q, n) => { b(n, cos(p) * .12, 0, q * (.10 + s * .62)); b("wingB" + S, cos(p - .9) * .20, 0, q * (-.08 + l * .50)); }); b("tailA", .04 + s * .08); },
  glide(b, p) { both(b, "wingA", (S, q, n) => { b(n, 0, 0, q * (.20 + sin(p) * .04)); b("wingB" + S, 0, 0, q * (-.18 + sin(p + 1) * .05)); }); b("tailA", .03, sin(p) * .06, 0); b("root", 0, 0, sin(p) * .05); }
};
const koi = { swim(b, p) { const w = (o, k) => sin(p - o) * k; b("root", 0, w(-.4, .10), 0); b("head", 0, w(-1.1, .12), 0); b("s1", 0, w(.7, .17), 0); b("s2", 0, w(1.6, .26), 0); b("s3", 0, w(2.5, .42), 0); both(b, "fin", (S, q, n) => b(n, 0, q * .15 * sin(p + q), -q * (.25 + .25 * sin(p * 2)))); } };
const butter = { fly(b, p) { const s = sin(p); b.at("root", 0, -s * .012, 0); b("root", -.12 + cos(p) * .10); both(b, "wing", (S, q, n) => b(n, cos(p) * .10, 0, q * (.38 + s * .98))); }, idle(b, p) { both(b, "wing", (S, q, n) => b(n, 0, 0, q * (.9 + .45 * sin(p)))); } };
const whale = { swim(b, p) { const w = (o, k) => sin(p - o) * k; b.at("root", 0, w(.6, .012), 0); b("root", w(-.2, .035)); b("head", w(-1, .05)); b("s1", w(.8, .07)); b("s2", w(1.5, .11)); b("s3", w(2.2, .15)); b("s4", w(2.9, .28)); both(b, "fin", (S, q, n) => b(n, w(.4, .10), 0, q * (-.05 + w(1.2, .26)))); lids(b, Math.max(bell(p, 1.6, .3), .10)); } };
export const MOVES = { cow: quad({ amp: .34, bend: .55, bob: .012, gz: [.10, .62, .52] }), deer, doe: deer, rabbit, duck, duckling: duck, penguin, crab, bird, koi1: koi, koi2: koi, butter1: butter, butter2: butter, butter3: butter, whale };

/* ---------- the shader side ---------- */
const RIG = `uniform sampler2D uAnim; attribute vec4 iAnim; attribute vec4 skinIndex; attribute vec4 skinWeight;
mat4 aBone(float b, float r){ vec2 s = 1. / vec2(textureSize(uAnim, 0)); float y = (r + .5) * s.y, x = b * 3. + .5; vec4 a = textureLod(uAnim, vec2(x * s.x, y), 0.), c = textureLod(uAnim, vec2((x + 1.) * s.x, y), 0.), d = textureLod(uAnim, vec2((x + 2.) * s.x, y), 0.); return mat4(a.x, c.x, d.x, 0., a.y, c.y, d.y, 0., a.z, c.z, d.z, 0., a.w, c.w, d.w, 1.); }
mat4 aPose(float r){ return aBone(skinIndex.x, r) * skinWeight.x + aBone(skinIndex.y, r) * skinWeight.y + (skinWeight.z > .02 ? aBone(skinIndex.z, r) * skinWeight.z : mat4(0.)); }
mat4 aRig(){ mat4 m = aPose(iAnim.x); if (iAnim.z > .002) m = m * (1. - iAnim.z) + aPose(iAnim.y) * iAnim.z; return m / max(m[3][3], .01); }`;
/* o = what softMat takes (env, dim, glow ...). One material per kind, they all share one program */
export function critterMat(o) { return softMat({ ...o, critter: 1, parsV: "attribute vec3 iTint; uniform vec2 uTintAB; varying vec3 vTA; varying vec3 vTB;\n" + RIG + (o.parsV || ""), key: "critter" + (o.key || "") }); }

export class Zoo {
  constructor(pack, opt) { this.pack = pack; this.opt = opt; this.kinds = new Map(); }
  has(n) { return !!this.pack.head.animals[n]; }
  /* geometry in two levels of detail and the recorded movements */
  kind(name) {
    let k = this.kinds.get(name); if (k) return k; const H = this.pack.head.animals[name], n = H.bones.length, M = MOVES[H.like || name] || { idle() { } }, clips = Object.keys(M), rows = clips.length * (STEPS + 1), D = new Uint16Array(n * 3 * 4 * rows), half = THREE.DataUtils.toHalfFloat, B = H.bones.map((_, i) => { const b = new THREE.Bone(), p = H.parent[i], q = p < 0 ? [0, 0, 0] : H.joint[p]; b.position.set(H.joint[i][0] - q[0], H.joint[i][1] - q[1], H.joint[i][2] - q[2]); b.userData.p = b.position.clone(); return b; }), root = new THREE.Object3D(); H.parent.forEach((p, i) => (p < 0 ? root : B[p]).add(B[i])); const at = Object.fromEntries(H.bones.map((b, i) => [b, B[i]])), ax = new THREE.Vector3(), m = new THREE.Matrix4(), t = new THREE.Matrix4();
    const b = (q, x = 0, y = 0, z = 0) => { at[q]?.rotation.set(x, y, z); }; b.at = (q, x, y, z) => { const o = at[q]; if (o) o.position.set(o.userData.p.x + x, o.userData.p.y + y, o.userData.p.z + z); }; b.lid = (q, v) => { const o = at[q]; if (o) o.quaternion.setFromAxisAngle(ax.fromArray(H.axis[q]), v * 1.72); }; const start = {};
    clips.forEach((c, ci) => { start[c] = ci * (STEPS + 1); for (let s = 0; s <= STEPS; s++) { B.forEach(o => { o.rotation.set(0, 0, 0); o.position.copy(o.userData.p); }); M[c](b, s / STEPS * TAU); root.updateMatrixWorld(true); B.forEach((o, i) => { m.copy(o.matrixWorld).multiply(t.makeTranslation(-H.joint[i][0], -H.joint[i][1], -H.joint[i][2])); const e = m.elements, w = ((start[c] + s) * n * 3 + i * 3) * 4; for (let r = 0; r < 3; r++) for (let j = 0; j < 4; j++) D[w + r * 4 + j] = half(e[j * 4 + r]); }); } });
    const tex = new THREE.DataTexture(D, n * 3, rows, THREE.RGBAFormat, THREE.HalfFloatType); tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true;
    const geo = l => { if (k?.geo[l]) return k.geo[l]; const q = this.pack.pick(name, l); if (!this.pack.want(q)) return null; const d = this.pack.done.get(q); const g = new THREE.BufferGeometry(), A = (q, a, s, z) => g.setAttribute(q, new THREE.BufferAttribute(a, s, z)); const col = d.col.slice(); for (let i = 0; i < d.n; i++) col[i * 4 + 3] = d.slot[i]; A("position", d.pos, 3); A("normal", d.nrm, 4, true); A("aUv", d.uv, 2, true); A("aCol", col, 4, true); A("aMat", d.mat, 4, true); A("aTan", d.tan, 4, true); A("skinIndex", d.si, 4); A("skinWeight", d.sw, 4, true); g.setIndex(new THREE.BufferAttribute(d.n > 65535 ? d.ix : new Uint16Array(d.ix), 1)); return k.geo[l] = g; };
    k = { name, H, start, tex, geo: [], level: geo, size: H.size || 1 }; this.kinds.set(name, k); return k;
  }
  /* list: [{ tint }]. o: tint "a" colours the light fur, "b" the patches */
  herd(name, list, o = {}) {
    const k = this.kind(name), n = list.length, u = { uAnim: { value: k.tex }, uTintAB: { value: new THREE.Vector2(o.tint === "a" ? 1 : 0, o.tint === "b" ? 1 : 0) } }, mat = critterMat({ ...this.opt, uniforms: { ...(this.opt.uniforms || {}), ...u } }), an = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), tn = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); an.setUsage(THREE.DynamicDrawUsage); const c = new THREE.Color(); list.forEach((q, i) => { c.set(q.tint || "#ffffff").convertLinearToSRGB(); tn.setXYZ(i, c.r, c.g, c.b); });
    const G = [], level = l => { if (G[l]) return G[l]; const g = k.level(l); if (!g) return null; const q = new THREE.BufferGeometry(); for (const a in g.attributes) q.setAttribute(a, g.attributes[a]); q.setIndex(g.index); q.setAttribute("iAnim", an); q.setAttribute("iTint", tn); return G[l] = q; }, m = new THREE.InstancedMesh(level(1) || level(0), mat, n); m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); if (o.side) mat.side = THREE.DoubleSide;
    const dm = m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); dm.onBeforeCompile = s => { s.uniforms.uAnim = u.uAnim; s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\n" + RIG).replace("#include <begin_vertex>", "vec3 transformed = (aRig() * vec4(position, 1.)).xyz;"); }; dm.customProgramCacheKey = () => "critterdepth";
    return new Herd(k, list, m, level, an, o);
  }
}
const V = new THREE.Vector3(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), E = new THREE.Euler(), M4 = new THREE.Matrix4();
export class Herd {
  constructor(k, list, m, level, an, o) { Object.assign(this, { k, list, m, level, an, o, name: k.name, lod: 1 }); this.scale = (o.scale || 1) * k.size; list.forEach(a => { a.mv = a.mv || "idle"; a.old = a.mv; a.p = a.p0 = Math.random() * TAU; a.po = 0; a.bl = 0; }); }
  set(i, x, y, z, yaw, s = 1, pitch = 0, roll = 0) { E.set(pitch, yaw, roll, "YXZ"); s *= this.scale; M4.compose(V.set(x, y, z), Q.setFromEuler(E), S.set(s, s, s)); this.m.setMatrixAt(i, M4); }
  /* animal i does `mv`, moving on by dp of its cycle (2 pi = once round); changes blend softly */
  play(i, mv, dp, dt) { const a = this.list[i], st = this.k.start; if (st[mv] === undefined) mv = "idle"; if (a.mv !== mv) { a.old = a.mv; a.po = a.p; a.mv = mv; a.bl = 1; } a.p = (a.p + dp) % TAU; if (a.bl > 0) { a.bl = Math.max(0, a.bl - dt * 4); } const r = (c, p) => st[c] + ((p % TAU + TAU) % TAU) / TAU * STEPS; this.an.setXYZW(i, r(a.mv, a.p), r(a.old, a.po), a.bl * a.bl * (3 - 2 * a.bl), 0); }
  detail(near) { const l = near ? 0 : 1; if (l === this.lod) return; const g = this.level(l); if (g) { this.lod = l; this.m.geometry = g; } }
  done() { this.m.instanceMatrix.needsUpdate = true; this.an.needsUpdate = true; }
}
