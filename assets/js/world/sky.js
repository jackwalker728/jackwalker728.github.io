/* Sky, sun, moon, clouds, aurora and everything that floats in the air. One clock (0 = midnight, .5 = noon) drives all colours. */
import { THREE, U, FOG, SHAD, ATLAS, clamp, lerp, sstep, TAU, rng } from "./core.js";
import { MAPS_GLSL } from "./terrain.js";
import { shaderMat } from "./water.js";
import { LAY } from "./field.js";

const col = h => new THREE.Color(h);
/* hour, sun colour, sun strength, sky light, ground light, sky light strength, zenith, horizon, glow at the sun, cloud lit, cloud shade, haze, night */
const KEYS = [
  [0, "#8fb0ff", 0.65, "#4a62a8", "#2a3350", 1.07, "#0b1236", "#2a3f78", "#5a78c8", "#5d74b4", "#28366c", 1.15, 1],
  [4.6, "#8fb0ff", 0.53, "#4f63a4", "#2f3550", 1.04, "#101a48", "#3d4f8c", "#8a86c8", "#6d7dba", "#303c74", 1.3, .95],
  [5.9, "#ffb48a", 0.88, "#8a8fc4", "#5a4f58", 1.49, "#38549c", "#f3b6a0", "#ffb27a", "#ffd0b8", "#8a86b8", 1.7, .42],
  [7.2, "#ffd2a0", 2.33, "#a9c0ea", "#968c74", 1.99, "#4f8ad8", "#ffdcb8", "#ffd49a", "#fff0dc", "#a9b4da", 1.55, .04],
  [9.5, "#ffeac6", 3.12, "#b9d6fa", "#a09a74", 2.2, "#3f8ee6", "#cfe9f6", "#fff0c8", "#ffffff", "#b6c8e6", 1.05, 0],
  [13, "#fff4dc", 3.35, "#bfdcff", "#a6a27a", 2.27, "#3585e4", "#c2e4f8", "#fff6da", "#ffffff", "#b9cce8", .95, 0],
  [16.2, "#ffe0ac", 3.16, "#bcd2f4", "#a8966e", 2.13, "#4a8cdc", "#f6e2c4", "#ffe0a4", "#fff6e6", "#b9bfdc", 1.2, 0],
  [18, "#ffb26c", 2.56, "#b7b2dc", "#a3836c", 1.85, "#4f74c4", "#ffc48c", "#ff9d52", "#ffd6b0", "#a68fb8", 1.6, .1],
  [19.1, "#ff9070", 0.98, "#8f8cc8", "#5e4c5c", 1.56, "#33468f", "#f08f82", "#ff7a4e", "#f5a894", "#6c649c", 1.7, .5],
  [20.3, "#8fa6f0", 0.58, "#5b6db2", "#333852", 1.14, "#152158", "#4b558f", "#7a78c0", "#7480bc", "#343f78", 1.35, .92],
  [24, "#8fb0ff", 0.65, "#4a62a8", "#2a3350", 1.07, "#0b1236", "#2a3f78", "#5a78c8", "#5d74b4", "#28366c", 1.15, 1]
].map(k => k.map((v, i) => typeof v === "string" ? col(v) : v));

export function makeSky(T, scene, sunYaw = 0) {
  const cy = Math.cos(sunYaw), sy = Math.sin(sunYaw), turn = v => v.set(v.x * cy + v.z * sy, v.y, -v.x * sy + v.z * cy);
  const sun = new THREE.DirectionalLight("#fff", 3), hemi = new THREE.HemisphereLight("#cfe6ff", "#7d8a5a", 1.5); sun.layers.enableAll(); hemi.layers.enableAll(); scene.add(sun, sun.target, hemi);
  sun.castShadow = true; sun.shadow.mapSize.set(T.shadow, T.shadow); const sc = sun.shadow.camera; sc.left = sc.bottom = -T.shadowR; sc.right = sc.top = T.shadowR; sc.near = 1; sc.far = 260; sun.shadow.bias = -.0006; sun.shadow.normalBias = .05;
  const C = { sun: col(), sky: col(), gnd: col(), zen: col(), hor: col(), glow: col(), cl: col(), cs: col() }, uS = { uZen: { value: C.zen }, uHor: { value: C.hor }, uGlowC: { value: C.glow }, uCl: { value: C.cl }, uCs: { value: C.cs }, uAur: { value: 0 }, uMoon: { value: new THREE.Vector3(0, 1, 0) }, uCloud: { value: .5 }, uSunD: { value: new THREE.Vector3(0, 1, 0) } };
  scene.fog = new THREE.Fog("#cfe9f6", 1, 1000);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false, uniforms: { ...uS, uTime: U.uTime, uNoise: U.uNoise, uNight: U.uNight }, defines: T.name === "low" ? { LITE: "" } : {},
    vertexShader: "varying vec3 vD; void main(){ vD = (modelMatrix * vec4(position, 0.)).xyz; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(vD, 1.); gl_Position = p.xyww; gl_Position.z = p.w * .999999; }",
    fragmentShader: `#include <common>\nuniform vec3 uZen; uniform vec3 uHor; uniform vec3 uGlowC; uniform vec3 uCl; uniform vec3 uCs; uniform float uAur; uniform vec3 uMoon; uniform vec3 uSunD; uniform float uCloud; uniform float uTime; uniform float uNight; uniform sampler2D uNoise; varying vec3 vD;
float h31(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
void main(){ vec3 d = normalize(vD); float y = max(d.y, 0.), s = max(dot(d, uSunD), 0.); vec3 c = mix(uHor, uZen, pow(smoothstep(0., .62, y), .72)); c = mix(c, uHor, exp(-y * 9.) * .55); c += uGlowC * (pow(s, 6.) * .22 + pow(s, 48.) * .55) * (1. - uNight * .8);
  float disc = smoothstep(.99955, .99975, s) * (1. - smoothstep(.3, .75, uNight)); c += uGlowC * disc * 14.;
  // moon and stars
  float mo = dot(d, uMoon); vec3 mc = vec3(.93, .95, 1.); if (mo > .9988 && uNight > .02) { vec3 q = (d - uMoon) * 34.; float cr = texture2D(uNoise, q.xy * .5 + .5).r; c = mix(c, mc * (.82 + .3 * cr) * 1.7, smoothstep(.99895, .99905, mo) * uNight); } c += mc * (pow(max(mo, 0.), 900.) * .5 + pow(max(mo, 0.), 60.) * .12) * uNight;
  if (uNight > .03) { vec3 g = d * 190., id = floor(g), f = fract(g) - .5; float r = h31(id), st = smoothstep(.09, .0, length(f)) * step(.985, r); c += st * uNight * (.55 + .45 * sin(uTime * (1. + r * 40.) + r * 90.)) * smoothstep(.02, .25, d.y) * (r > .996 ? 2.4 : 1.) * mix(vec3(1.), vec3(.7, .85, 1.3), fract(r * 99.)); float mw = pow(max(0., 1. - abs(dot(d, normalize(vec3(.5, .35, -.6)))) * 2.6), 3.); c += vec3(.16, .17, .3) * mw * texture2D(uNoise, d.xz * .9).r * uNight; }
  // aurora: folded curtains of light
  if (uAur > .01 && d.y > .03) { vec3 a = vec3(0.); for (int i = 0; i < 9; i++) { float fi = float(i) / 9., hh = .75 + fi * .7; vec2 p = d.xz / (d.y + .16) * hh; float n = texture2D(uNoise, p * .055 + vec2(uTime * .0025, uTime * .0014)).r, r = 1. - abs(n - .5) * 2., b = pow(max(0., r), 15.); b *= .4 + .6 * texture2D(uNoise, p * vec2(.6, .13) + uTime * .008).b; a += b * mix(vec3(.12, 1., .55), vec3(.62, .28, 1.), fi * fi) * (1. - fi * .72); } c += a * uAur * .17 * smoothstep(.03, .24, d.y); }
  // clouds: painted cumulus, lit from the sun's side
  if (d.y > .012) { vec2 p = d.xz / (d.y + .2) * .13 + vec2(uTime * .0011, uTime * .0005); float n = texture2D(uNoise, p).r * .56 + texture2D(uNoise, p * 2.3 + .3).g * .27 + texture2D(uNoise, p * 5.4 - uTime * .0006).r * .17, cov = mix(.66, .42, uCloud), dn = smoothstep(cov, cov + .16, n);
    #ifndef LITE
      vec2 sp = p + normalize(uSunD.xz + 1e-3) * .017; float n2 = texture2D(uNoise, sp).r * .56 + texture2D(uNoise, sp * 2.3 + .3).g * .27 + texture2D(uNoise, sp * 5.4).r * .17; float lit = clamp(.55 + (n - n2) * 5.5, 0., 1.);
    #else
      float lit = .7;
    #endif
    vec3 cc = mix(uCs, uCl, lit * (1. - smoothstep(cov + .1, cov + .42, n) * .45)); cc += uGlowC * pow(s, 9.) * (1. - dn) * .8; c = mix(c, cc, dn * smoothstep(.012, .16, d.y) * .94); }
  if (d.y < 0.) c = mix(c, uHor * .8, smoothstep(0., -.25, d.y)); gl_FragColor = vec4(c, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` }));
  dome.frustumCulled = false; dome.renderOrder = 1; dome.layers.enable(LAY.mirror); scene.add(dome);

  const st = { night: 0, hour: 9, dir: new THREE.Vector3(0, 1, 0), C, sun, hemi, dome, uS, mood: { glow: 0, snow: 0, desert: 0, forest: 0 }, expo: 1 };
  const sdir = new THREE.Vector3(), mdir = new THREE.Vector3(), violet = col("#6a55b8"), teal = col("#2b2560"), amber = col("#ffd9a0"), frost = col("#dcecff"), moss = col("#cfe6c4");
  /* hour 0..24, m: weights of the regions around the player (they tint the air) */
  st.set = (hour, m) => {
    hour = ((hour % 24) + 24) % 24; st.hour = hour; let i = 0; while (i < KEYS.length - 2 && KEYS[i + 1][0] <= hour) i++; const A = KEYS[i], B = KEYS[i + 1], t = sstep(0, 1, (hour - A[0]) / (B[0] - A[0])), c = (o, k) => o.copy(A[k]).lerp(B[k], t), n = k => lerp(A[k], B[k], t);
    c(C.sun, 1); c(C.sky, 3); c(C.gnd, 4); c(C.zen, 6); c(C.hor, 7); c(C.glow, 8); c(C.cl, 9); c(C.cs, 10); let si = n(2), hi = n(5), haze = n(11), night = n(12); Object.assign(st.mood, m || {}); const g = st.mood.glow, sn = st.mood.snow, de = st.mood.desert, fo = st.mood.forest;
    // Glow Hollow lives in permanent dusk; other regions only tint the haze
    if (g > .001) { const k = g * (1 - night) * .8; C.sky.lerp(violet, k * .75); C.gnd.lerp(teal, k * .7); C.hor.lerp(violet, k * .62); C.zen.lerp(teal, k * .66); C.cl.lerp(violet, k * .5); C.cs.lerp(teal, k * .5); C.sun.lerp(violet, k * .35); si *= 1 - k * .66; hi *= 1 - k * .38; haze = lerp(haze, 2.1, g); night = lerp(night, Math.max(night, .62), g); }
    C.hor.lerp(amber, de * .3 * (1 - night)); C.hor.lerp(frost, sn * .3 * (1 - night)); haze *= 1 + de * .25 + sn * .3 + fo * .35;
    const a = (hour - 6) / 12 * Math.PI, up = Math.sin(a), day = up > -.06; sdir.set(-Math.cos(a) * .86, Math.max(.0, up) * .92 + .1, .5).normalize(); turn(sdir); const b = a + Math.PI; mdir.set(-Math.cos(b) * .7, Math.max(.12, Math.sin(b)) * .9 + .1, .34).normalize(); turn(mdir); st.dir.copy(night > .72 ? mdir : sdir); const sw = sstep(0, .07, Math.abs(night - .72)); st.night = night;
    U.uSun.value.copy(st.dir); uS.uSunD.value.copy(sdir); uS.uMoon.value.copy(mdir); uS.uAur.value = clamp(night * (.35 + .9 * sn) + sn * .22 + g * .1, 0, 1); U.uNight.value = night; sun.color.copy(C.sun); sun.intensity = si * (.25 + .75 * sw); hemi.color.copy(C.sky); hemi.groundColor.copy(C.gnd); hemi.intensity = hi;
    U.uSunCol.value.copy(C.sun).multiplyScalar(sun.intensity / Math.PI); U.uSkyCol.value.copy(C.sky).multiplyScalar(hi / Math.PI); scene.fog.color.copy(C.hor); FOG.a.x = st.dir.x; FOG.a.y = st.dir.y; FOG.a.z = st.dir.z; FOG.a.w = night > .72 ? .18 : lerp(.8, .25, up > 0 ? up : 0); FOG.b.x = C.glow.r; FOG.b.y = C.glow.g; FOG.b.z = C.glow.b; FOG.b.w = .021; FOG.c.x = .0018 * haze; st.haze = haze; st.day = day;
    st.expo = lerp(1, 1.28, night) * (1 + g * (1 - night) * .1);
  };
  st.follow = (p, texel) => { const s = texel || T.shadowR * 2 / T.shadow * 4; const cx = Math.round(p.x / s) * s, cy = Math.round(p.y / s) * s, cz = Math.round(p.z / s) * s; sun.target.position.set(cx, cy, cz); sun.position.set(cx, cy, cz).addScaledVector(st.dir, 130); sun.target.updateMatrixWorld(); sun.updateMatrixWorld(); };
  // penumbra settings in shadow-map units
  const w = T.shadowR * 2; SHAD.x = 1.5 / w; SHAD.y = 259 * .028 / w; SHAD.z = 1.1 / T.shadow; SHAD.w = 1.9 / w;
  return st;
}

/* ---------- soft clouds that drift between the islands ---------- */
export function makePuffs(T, scene, isles) {
  const R = rng(44), L = []; const add = (x, y, z, s) => { for (let i = 0; i < 5; i++) L.push([x + (R() - .5) * s * 1.5, y + (R() - .5) * s * .3, z + (R() - .5) * s * 1.5, s * (.6 + R() * .7)]); };
  for (const i of isles) if (R() < .8 || i.sky) { const a = R() * TAU, d = (i.sky ? 21 : 9) * i.s; add(i.x + Math.cos(a) * d, i.y - 5 - R() * 5, i.z + Math.sin(a) * d, i.sky ? 11 : 7 + R() * 4); if (i.sky) { add(i.x - Math.cos(a) * d, i.y - 8, i.z - Math.sin(a) * d, 12); add(i.x + Math.sin(a) * d, i.y - 6, i.z - Math.cos(a) * d, 10); } }
  const n = T.name === "low" ? Math.min(L.length, 45) : L.length, a = new Float32Array(n * 4); for (let i = 0; i < n; i++) a.set(L[Math.floor(i * L.length / n)], i * 4); const g = new THREE.InstancedBufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, -.5, .5, 0, .5, .5, 0], 3)); g.setIndex([0, 1, 2, 1, 3, 2]); g.setAttribute("aA", new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = n;
  const m = new THREE.Mesh(g, shaderMat({ transparent: true, depthWrite: false, vertexShader: `#include <common>\n#include <fog_pars_vertex>\nattribute vec4 aA; uniform float uTime; varying vec2 vU; varying float vS; varying vec3 vC;\nvoid main(){ vec3 c = aA.xyz; float h = fract(aA.x * .37 + aA.z * .71); c.x += sin(uTime * .03 + h * 6.3) * 4.; c.z += cos(uTime * .025 + h * 5.) * 4.; vC = c; vec4 mvPosition = viewMatrix * vec4(c, 1.); mvPosition.xy += position.xy * aA.w * vec2(1.7, 1.); vU = position.xy + .5; vS = h; gl_Position = projectionMatrix * mvPosition;\n#include <fog_vertex>\n}`,
    fragmentShader: `#include <common>\n#include <fog_pars_fragment>\nuniform sampler2D uNoise; uniform vec3 uSunCol; uniform vec3 uSkyCol; uniform vec3 uSun; uniform float uTime; varying vec2 vU; varying float vS; varying vec3 vC;\nvoid main(){ vec2 q = vU * 2. - 1.; float r = dot(q, q), n = texture2D(uNoise, vU * .34 + vS * 3.1 + uTime * .002).r * .7 + texture2D(uNoise, vU * .9 + vS * 5.).g * .3, d = (1. - r) * 1.15 + (n - .5) * 1.5 - .12, a = smoothstep(0., .75, d) * step(r, 1.) * smoothstep(1., .8, r); if (a < .01) discard; float l = clamp(.5 + q.y * .42 + (n - .5) * .7, 0., 1.); vec3 V = normalize(vC - cameraPosition), c = uSkyCol * .95 + uSunCol * (.16 + .5 * l + pow(max(dot(V, uSun), 0.), 6.) * .9); gl_FragColor = vec4(c, a * .62 * smoothstep(4., 16., vFogDepth));\n { float af = 1. - exp(-pow(max(airDepth(vFogW), 0.), 1.25)); gl_FragColor.rgb = mix(gl_FragColor.rgb, airColor(normalize(vFogW)), min(af, .985) * .8); }\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` }));
  m.frustumCulled = false; m.renderOrder = 4; m.matrixAutoUpdate = false; scene.add(m); return m;
}

/* ---------- petals, leaves, snow, spores, dust, fireflies: a cloud of points around the camera; each one looks up the region it is in ---------- */
export function makeAir(T, scene) {
  const n = T.name === "high" ? 1500 : T.name === "medium" ? 850 : 380, B = T.name === "low" ? 34 : 46, BY = 18, R = rng(8), sd = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) sd[i] = R(); const g = new THREE.InstancedBufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, -.5, .5, 0, .5, .5, 0], 3)); g.setIndex([0, 1, 2, 1, 3, 2]); g.setAttribute("aA", new THREE.InstancedBufferAttribute(sd, 4)); g.instanceCount = n;
  const K = ["petal", "leaf", "mapleleaf", "flake", "spark", "soft"].map(k => new THREE.Vector4(...ATLAS[k])), uC = { value: new THREE.Vector3() };
  const m = new THREE.Mesh(g, shaderMat({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uCen: uC, uK: { value: K } },
    vertexShader: `#include <common>\n#include <fog_pars_vertex>\n${MAPS_GLSL}\nattribute vec4 aA; uniform vec3 uCen; uniform float uTime; uniform vec4 uWind; uniform float uNight; varying vec2 vU; varying vec4 vC; varying float vAdd;\nuniform vec4 uK[6];
vec3 wrp(vec3 p, vec3 c, vec3 s){ return c + mod(p - c + s * .5, s) - s * .5; }
void main(){ vec3 S = vec3(${B.toFixed(1)}, ${BY.toFixed(1)}, ${B.toFixed(1)}), b0 = wrp(aA.xyz * S, uCen, S); vec4 ra = textureLod(uRegA, regUv(b0.xz), 0.), rb = textureLod(uRegB, regUv(b0.xz), 0.);
  float q = aA.w, gh = hgt(b0.xz), snow = rb.g, aut = rb.r, glow = rb.b, spr = ra.r, fst = ra.g, des = ra.a + ra.b * .0; int k = 5; float sz = .1, fall = .5, add = 0., sway = 1., on = 0., spin = 1.; vec3 tint = vec3(1.);
  float pick = fract(q * 7.31), night = uNight; if (uCen.y > 32.) { snow = aut = glow = des = fst = 0.; spr = 1.; gh = -50.; }
  if (snow > .5) { k = 3; sz = .1 + .1 * pick; fall = 1.15 + pick * .7; on = 1.; }
  else if (aut > .5) { k = pick < .75 ? 2 : 1; sz = .2 + .12 * pick; fall = .75 + pick * .4; on = step(q, .5); }
  else if (glow > .5) { k = 4; sz = .1 + .16 * pick; fall = -.22 - pick * .25; add = 1.; tint = mix(vec3(.25, 1., .9), vec3(.8, .5, 1.), step(.5, fract(q * 31.))); on = step(q, .5); sway = 1.6; }
  else if (des > .5) { k = 5; sz = .5 + pick * .9; fall = .1; on = step(q, .14); tint = vec3(1., .82, .55) * .8; sway = 2.; add = .0; }
  else if (night > .4) { k = 4; sz = .11 + .07 * pick; fall = 0.; add = 1.; tint = vec3(1., .86, .3); on = step(q, .22 * (spr + fst + ra.b * .3)); sway = 2.2; }
  else if (spr > .5) { k = 0; sz = .13 + .07 * pick; fall = .62 + pick * .4; on = step(q, .6); }
  else if (fst > .5) { k = pick < .4 ? 1 : 4; sz = pick < .4 ? .16 : .045; fall = pick < .4 ? .5 : .08; add = pick < .4 ? 0. : .6; tint = pick < .4 ? vec3(.75, .95, .5) : vec3(1., .95, .7); on = step(q, .3); }
  else { k = 4; sz = .05; fall = .05; add = .7; tint = vec3(1., .95, .8) * .6; on = step(q, .1); }
  vec3 p = aA.xyz * S; p.y -= uTime * fall; p.xz += uWind.xy * uTime * (k == 5 ? 3.4 : fall > .3 ? .75 : .12); p = wrp(p, uCen, S); p.x += sin(uTime * (.6 + q) + q * 40.) * .5 * sway; p.z += cos(uTime * (.5 + pick) + q * 30.) * .5 * sway; p.y += sin(uTime * .8 + q * 50.) * .25 * sway;
  if (k == 4 && night > .4 && fall == 0.) { float g2 = uCen.y > 32. ? uCen.y - 3. : hgt(p.xz); p.y = max(g2, 0.) + .5 + 2.4 * aA.y + sin(uTime * .7 + q * 60.) * .5; tint *= pow(max(0., sin(uTime * (.9 + pick) + q * 90.)), 3.) * 1.6; } if (k == 5) p.y = hgt(p.xz) + .5 + aA.y * 1.4;
  vec3 e = abs(p - uCen) / (S * .5); float vis = on * smoothstep(1., .82, max(e.x, max(e.y, e.z))) * (uCen.y > 32. ? 1. : smoothstep(0., .25, p.y - max(hgt(p.xz), 0.))); vec4 mvPosition = viewMatrix * vec4(p, 1.); vis *= smoothstep(.8, 2.6, -mvPosition.z); float a = uTime * (.8 + pick * 1.6) * spin + q * 60., sq = (k < 3) ? .35 + .65 * abs(sin(uTime * (1.1 + pick) + q * 20.)) : 1.; if (k > 3) a = 0.; float cs = cos(a), sn = sin(a); vec2 o = vec2(position.x, position.y * sq); mvPosition.xy += mat2(cs, -sn, sn, cs) * o * sz * step(.01, vis) * (k == 4 ? 1.6 : 1.); vec4 kc = uK[k]; vU = kc.xy + (position.xy + .5) * kc.zw; vC = vec4(tint, vis * (k == 5 ? .1 : 1.)); vAdd = add; gl_Position = projectionMatrix * mvPosition;\n#include <fog_vertex>\n}`,
    fragmentShader: `#include <common>\n#include <fog_pars_fragment>\nuniform sampler2D uAtlas; uniform vec3 uSunCol; uniform vec3 uSkyCol; varying vec2 vU; varying vec4 vC; varying float vAdd;\nvoid main(){ vec4 t = texture2D(uAtlas, vU); float a = t.a * vC.a; if (a < .01) discard; vec3 lit = t.rgb * vC.rgb * (uSunCol * .75 + uSkyCol * 1.05); gl_FragColor = mix(vec4(lit * a, a), vec4(vC.rgb * a * 2.3, 0.), vAdd);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` }));
  m.frustumCulled = false; m.renderOrder = 7; m.matrixAutoUpdate = false; scene.add(m); return { mesh: m, update(p) { uC.value.set(p.x, p.y, p.z); } };
}
