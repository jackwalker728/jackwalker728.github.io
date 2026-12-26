/* World engine core: shared uniforms, shader patches (soft PCSS shadows, atmosphere, colour), materials and the Blender model pack.
   One "solid" material draws every wood, stone, bark, roof and metal surface from a texture array; one "leaf" material draws every alpha-masked plant card. */
import * as THREE from "../../vendor/three.module.min.js";
export { THREE };
const V3 = THREE.Vector3, V4 = THREE.Vector4;

/* ---------- quality levels ---------- */
export const TIERS = {
  high: { name: "high", shadow: 3072, shadowR: 60, blk: 10, pcf: 18, normals: 1, post: 1, ao: 1, rays: 18, refl: .5, reflEvery: 1, msaa: 4, pr: 1.5, grass: 5.6, grassR: 60, flowers: 5200, lod: 1, plant: 72, shEvery: 1, tex: 512 },
  medium: { name: "medium", shadow: 2048, shadowR: 50, blk: 0, pcf: 9, normals: 1, post: 1, ao: 1, rays: 11, refl: .36, reflEvery: 2, msaa: 2, pr: 1.15, grass: 4.2, grassR: 46, flowers: 2600, lod: .78, plant: 54, shEvery: 1, tex: 512 },
  low: { name: "low", shadow: 1024, shadowR: 34, blk: 0, pcf: 4, normals: 0, post: 0, ao: 0, rays: 0, refl: 0, reflEvery: 0, msaa: 0, pr: 1.1, grass: 2.6, grassR: 32, flowers: 900, lod: .56, plant: 38, shEvery: 2, tex: 256 }
};

/* ---------- uniforms shared by every material (same object everywhere, so one write updates all) ---------- */
export const U = {
  uTime: { value: 0 }, uWind: { value: new V4(.8, .6, 1, 0) }, uSun: { value: new V3(.5, .7, .3) }, uNight: { value: 0 },
  uPlayer: { value: new V4(0, -99, 0, 1) }, uEye: { value: new V3(0, 0, -99) }, uTexC: { value: null }, uTexN: { value: null }, uNoise: { value: null }, uAtlas: { value: null },
  uCapture: { value: 0 }, uSunCol: { value: new THREE.Color(1, 1, 1) }, uSkyCol: { value: new THREE.Color(1, 1, 1) }
};
// plain objects (not THREE.Vector4) survive UniformsUtils.clone by reference, so even three's built-in materials share them
export const FOG = { a: { x: 0, y: 1, z: 0, w: .5 }, b: { x: 1, y: .8, z: .6, w: .03 }, c: { x: .0045, y: 0, z: 0, w: 0 } };
export const SHAD = { x: .012, y: 6, z: .0009, w: .02 };   // search radius (uv), penumbra growth, min radius, max radius
export const EXPO = { value: 1 };

const NOISE_GLSL = `
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }`;

export const GRADE_GLSL = `
vec3 filmic(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
vec3 gradeCol(vec3 c){
  c = max(c, 0.);
  float l = dot(c, vec3(.2126, .7152, .0722)), k = filmic(vec3(l)).x / max(l, 1e-4);
  vec3 o = mix(filmic(c), min(c * k, vec3(1.)), .42);               // keep hues clean while rolling off highlights
  float g = dot(o, vec3(.2126, .7152, .0722));
  o = mix(vec3(g), o, 1.1);
  o = mix(o, o * o * (3. - 2. * o), .16);
  return clamp(o + vec3(.004, .006, .014) * (1. - g), 0., 1.);
}`;

let patched = false;
export function patchShaders(T) {
  if (patched) return; patched = true;
  const C = THREE.ShaderChunk;
  /* atmosphere: height fog with a warm glow towards the sun */
  C.fog_pars_vertex = `#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vFogW;\n#endif`;
  C.fog_vertex = `#ifdef USE_FOG\n vFogDepth = -mvPosition.z; vFogW = (vec4(mvPosition.xyz, 0.) * viewMatrix).xyz;\n#endif`;
  C.fog_pars_fragment = `#ifdef USE_FOG
  uniform vec3 fogColor; uniform float fogNear; uniform float fogFar; varying float vFogDepth; varying vec3 vFogW;
  uniform vec4 uFogA; uniform vec4 uFogB; uniform vec4 uFogC;
  vec3 airColor(vec3 d){ float s = max(dot(d, uFogA.xyz), 0.); return mix(fogColor, uFogB.rgb, clamp((pow(s, 5.) * .55 + pow(s, 40.) * .35) * uFogA.w, 0., 1.)); }
  float airDepth(vec3 v){ float d = length(v), k = uFogB.w * v.y; return uFogC.x * exp(-uFogB.w * max(uFogC.y, 0.)) * d * (abs(k) < 1e-3 ? 1. : (1. - exp(-k)) / k); }
#endif`;
  C.fog_fragment = `#ifdef USE_FOG
  { float af = 1. - exp(-pow(max(airDepth(vFogW), 0.), 1.25)); gl_FragColor.rgb = mix(gl_FragColor.rgb, airColor(normalize(vFogW)), min(af, .985)); }
#endif`;
  const add = { uFogA: { value: FOG.a }, uFogB: { value: FOG.b }, uFogC: { value: FOG.c }, uSh: { value: SHAD } };
  for (const k in THREE.ShaderLib) if (THREE.ShaderLib[k].uniforms) Object.assign(THREE.ShaderLib[k].uniforms, add);

  /* shadows: PCSS on the high tier (blocker search, then a filter that widens with distance), rotated Vogel PCF elsewhere */
  const i0 = C.shadowmap_pars_fragment.indexOf("float getShadow("), i1 = C.shadowmap_pars_fragment.indexOf("vec2 cubeToUV(");
  C.shadowmap_pars_fragment = C.shadowmap_pars_fragment.slice(0, i0).replace("#ifdef USE_SHADOWMAP", `#ifdef USE_SHADOWMAP\n uniform vec4 uSh;\n float shIgn(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }`) + `
  float shD(sampler2D m, vec2 uv){ return unpackRGBAToDepth(textureLod(m, uv, 0.)); }
  float getShadow(sampler2D shadowMap, vec2 shadowMapSize, float shadowBias, float shadowRadius, vec4 shadowCoord){
    vec3 p = shadowCoord.xyz / shadowCoord.w; p.z += shadowBias;
    vec2 q = abs(p.xy - .5); float edge = max(q.x, q.y);
    if (edge > .5 || p.z > 1.) return 1.;
    float phi = shIgn(gl_FragCoord.xy) * 6.2831853, lit = 0., R = uSh.z * 1.6;
    #if ${T.blk} > 0 && !defined(SHADOW_LITE)
      float b = 0., n = 0.;
      for (int i = 0; i < ${Math.max(1, T.blk)}; i++) { float a = float(i) * 2.39996 + phi; float d = shD(shadowMap, p.xy + vec2(cos(a), sin(a)) * sqrt((float(i) + .5) / ${Math.max(1, T.blk)}.) * uSh.x); if (d < p.z - .0006) { b += d; n += 1.; } }
      if (n < .5) return 1.;
      R = clamp((p.z - b / n) * uSh.y, uSh.z, uSh.w);
    #endif
    #ifdef SHADOW_LITE
      #define SH_N 4
    #else
      #define SH_N ${T.pcf}
    #endif
    float z = p.z - R * .018;
    for (int i = 0; i < SH_N; i++) { float a = float(i) * 2.39996 + phi; lit += step(z, shD(shadowMap, p.xy + vec2(cos(a), sin(a)) * sqrt((float(i) + .5) / float(SH_N)) * R)); }
    #undef SH_N
    return mix(lit / float(${"SH_K"}), 1., smoothstep(.43, .5, edge));
  }
  `.replace("float(SH_K)", "\n#ifdef SHADOW_LITE\n 4.\n#else\n " + T.pcf + ".\n#endif\n") + C.shadowmap_pars_fragment.slice(i1);

  C.tonemapping_pars_fragment = C.tonemapping_pars_fragment.replace("vec3 CustomToneMapping( vec3 color ) { return color; }", GRADE_GLSL + `\nvec3 CustomToneMapping(vec3 color){ return gradeCol(color * toneMappingExposure); }`);
}

/* ---------- small helpers ---------- */
export const TAU = Math.PI * 2, clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t, sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export function hash(s) { let h = 1779033703 ^ s.length; for (let i = 0; i < s.length; i++) { h = Math.imul(h ^ s.charCodeAt(i), 3432918353); h = h << 13 | h >>> 19; } return h >>> 0; }
export function rng(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

/* tileable noise texture made on the fly: r, g = soft clouds, b = fine grain, a = cells */
export function makeNoise(S = 256) {
  const d = new Uint8Array(S * S * 4), R = rng(77);
  const lat = (n) => Float32Array.from({ length: n * n }, () => R());
  const val = (L, n, x, y) => { const X = x * n, Y = y * n, i = Math.floor(X), j = Math.floor(Y), u = X - i, v = Y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), g = (p, q) => L[(q % n) * n + (p % n)]; return lerp(lerp(g(i, j), g(i + 1, j), a), lerp(g(i, j + 1), g(i + 1, j + 1), a), b); };
  const oct = n0 => { const Ls = [0, 1, 2, 3, 4].map(k => [lat(n0 << k), n0 << k]); return (x, y) => { let s = 0, w = 0, a = 1; for (const [L, n] of Ls) { s += a * val(L, n, x, y); w += a; a *= .55; } return s / w; }; };
  const A = oct(4), B = oct(5), F = oct(24), P = Array.from({ length: 64 }, (_, k) => [(k % 8 + R()) / 8, (Math.floor(k / 8) + R()) / 8]);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const u = x / S, v = y / S, o = (y * S + x) * 4; let m = 9;
    for (const [px, py] of P) { let dx = Math.abs(px - u), dy = Math.abs(py - v); if (dx > .5) dx = 1 - dx; if (dy > .5) dy = 1 - dy; const q = dx * dx + dy * dy; if (q < m) m = q; }
    d[o] = clamp((A(u, v) - .5) * 2.1 + .5, 0, 1) * 255; d[o + 1] = clamp((B(u, v) - .5) * 2.1 + .5, 0, 1) * 255; d[o + 2] = clamp((F(u, v) - .5) * 1.8 + .5, 0, 1) * 255; d[o + 3] = Math.min(1, Math.sqrt(m) * 9) * 255;
  }
  const t = new THREE.DataTexture(d, S, S, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; t.userData = { d, S };
  return t;
}

/* ---------- loading ---------- */
export async function fetchBytes(url, onP) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status);
  const total = +r.headers.get("content-length") || 0; if (!r.body || !total) { const b = new Uint8Array(await r.arrayBuffer()); onP?.(1); return b; }
  const rd = r.body.getReader(), parts = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onP?.(Math.min(1, n / total)); }
  const out = new Uint8Array(n); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; } return out;
}
const loadImg = (url, onP) => fetchBytes(url, onP).then(b => new Promise((ok, no) => { const u = URL.createObjectURL(new Blob([b], { type: "image/webp" })), i = new Image(); i.onload = () => { URL.revokeObjectURL(u); ok(i); }; i.onerror = no; i.src = u; }));

/* sheet of tiles -> texture array (rows flipped so v points up) */
async function loadArray(url, meta, size, srgb, aniso, onP) {
  const img = await loadImg(url, onP), n = meta.layers.length, data = new Uint8Array(size * size * 4 * n);
  const cv = document.createElement("canvas"); cv.width = cv.height = size; const x = cv.getContext("2d", { willReadFrequently: true }); x.imageSmoothingQuality = "high";
  for (let k = 0; k < n; k++) {
    x.drawImage(img, k % meta.cols * meta.size, Math.floor(k / meta.cols) * meta.size, meta.size, meta.size, 0, 0, size, size);
    const p = x.getImageData(0, 0, size, size).data, row = size * 4; for (let y = 0; y < size; y++) data.set(p.subarray((size - 1 - y) * row, (size - y) * row), k * size * row + y * row);
  }
  const t = new THREE.DataArrayTexture(data, size, size, n); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; return t;
}

const flatArray = (n, onP) => { const t = new THREE.DataArrayTexture(new Uint8Array(n * 4).map((_, i) => [128, 128, 200, 255][i & 3]), 1, 1, n); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.needsUpdate = true; onP?.(1); return t; };      // phones skip the 2 MB of surface detail
export const LAYER = {}, ATLAS = {};
export async function loadAssets(renderer, T, base, onP) {
  const prog = {}, W = { c: .2, n: .28, f: .16, p: .36 }, up = k => v => { prog[k] = v; onP?.(Object.keys(W).reduce((s, q) => s + W[q] * (prog[q] || 0), 0)); };
  const an = Math.min(T.name === "low" ? 2 : 6, renderer.capabilities.getMaxAnisotropy());
  const [meta, atl] = await Promise.all(["tex.json", "foliage.json"].map(f => fetch(base + f).then(r => r.json())));
  meta.layers.forEach((n, i) => LAYER[n] = i); Object.assign(ATLAS, atl);
  const [tc, tn, fi, pk] = await Promise.all([loadArray(base + "tex_color.webp", meta, T.tex, true, an, up("c")), T.normals ? loadArray(base + "tex_normal.webp", meta, T.tex, false, an, up("n")) : flatArray(meta.layers.length, up("n")), loadImg(base + "foliage.webp", up("f")), loadPack(base + "world.pack", up("p"))]);
  const at = new THREE.Texture(fi); at.colorSpace = THREE.SRGBColorSpace; at.premultiplyAlpha = false; at.anisotropy = Math.min(4, an); at.needsUpdate = true;
  U.uTexC.value = tc; U.uTexN.value = tn; U.uAtlas.value = at; U.uNoise.value = makeNoise();
  return pk;
}

/* the Blender pack: deflated, delta-coded byte planes */
export async function loadPack(url, onP) {
  const z = await fetchBytes(url, onP);
  const raw = new Uint8Array(await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
  const hl = new DataView(raw.buffer).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(raw.subarray(4, 4 + hl))), b0 = 4 + hl, out = {};
  for (const [name, h] of Object.entries(head)) {
    let o = b0 + h.o; const n = h.v;
    const planes = (cnt, comp, bytes) => { const a = bytes === 2 ? new Uint16Array(cnt * comp) : new Uint8Array(cnt * comp); for (let k = 0; k < comp; k++) { let v = 0; for (let i = 0; i < cnt; i++) { v = bytes === 2 ? (v + raw[o + i] + (raw[o + cnt + i] << 8)) & 65535 : (v + raw[o + i]) & 255; a[i * comp + k] = v; } o += cnt * bytes; } return a; };
    const q = planes(n, 3, 2), nr = planes(n, 3, 1), uv = planes(n, 2, 2), c = planes(n, 4, 1), m = planes(n, 4, 1), ix = planes(h.i, 1, 2);
    const pos = new Float32Array(n * 3), nn = new Int8Array(n * 4), tu = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) { pos[i * 3 + k] = h.p[k] + q[i * 3 + k] / 65535 * h.p[3 + k]; nn[i * 4 + k] = nr[i * 3 + k] << 24 >> 24; } tu[i * 2] = h.u[0] + uv[i * 2] / 65535 * h.u[2]; tu[i * 2 + 1] = h.u[1] + uv[i * 2 + 1] / 65535 * h.u[3]; }
    const g = new THREE.BufferGeometry(); g.name = name;
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.BufferAttribute(nn, 4, true)); g.setAttribute("uv", new THREE.BufferAttribute(tu, 2));
    g.setAttribute("aTint", new THREE.BufferAttribute(c, 4, true)); g.setAttribute("aMat", new THREE.BufferAttribute(m, 4, true)); g.setIndex(new THREE.BufferAttribute(ix, 1));
    g.computeBoundingSphere(); g.computeBoundingBox(); g.userData = h.m || {}; out[name] = g;
  }
  return out;
}

/* ---------- shader pieces ---------- */
export const WIND_GLSL = `
uniform float uTime; uniform vec4 uWind; uniform vec4 uPlayer;
vec3 windAt(vec3 p, float w, float ph){
  float g = .55 + .45 * sin(uTime * .33 + dot(p.xz, uWind.xy) * .035);
  float s = sin(uTime * 1.05 + ph + dot(p.xz, uWind.xy) * .09) * .55 + sin(uTime * 2.3 + ph * 1.7 + p.y * .4) * .2 + .35;
  return vec3(uWind.x, -.12, uWind.y) * s * g * w * w * uWind.z;
}`;

const VERT_PARS = `
attribute vec4 aTint; attribute vec4 aMat;
varying vec4 vTint; varying vec4 vMatl; varying vec3 vWP; varying vec3 vWN; varying vec4 vInst; varying vec4 vTop; varying vec2 vTUv;
#ifdef USE_INSTANCING
attribute vec4 iA; attribute vec4 iB;
#endif
#ifdef SEE
uniform float uCapture; uniform vec3 uEye;
#endif
${WIND_GLSL}`;
const vertBody = (kind) => `#include <begin_vertex>
  mat4 iw = modelMatrix; vInst = vec4(1.); vTop = vec4(12., 1., 0., 0.);
  #ifdef USE_INSTANCING
    iw = modelMatrix * instanceMatrix; vInst = iA; vTop = iB;
  #endif
  vTint = aTint; vMatl = aMat; vTUv = uv;
  #ifdef MOVE
    MOVE
  #endif
  vec3 wp0 = (iw * vec4(transformed, 1.)).xyz, wo = vec3(0.);
  float s2 = dot(iw[0].xyz, iw[0].xyz), wph = dot(iw[3].xz, vec2(.37, .51)) + vTop.z;
  ${kind === "solid" ? `#ifdef WIND
    wo = windAt(iw[3].xyz, aMat.w, wph) * WIND_AMP * sqrt(s2);
  #endif` : `
    wo = windAt(iw[3].xyz, aMat.w, wph) * WIND_AMP * sqrt(s2);
    if (aMat.z > .004) {                                    // leaf clusters turn towards the camera, each with its own roll and tilt
      vec2 k = aMat.xy - .5; float r0 = fract(sin(dot(position, vec3(12.9898, 78.233, 37.719))) * 4375.85), r1 = r0 * 6.2831 * 3., ca = cos(r1), sa = sin(r1);
      vec2 kk = mat2(ca, -sa, sa, ca) * k; vec3 vo = vec3(kk, dot(k, vec2(cos(r1 * 1.7), sin(r1 * 1.7))) * .8);
      vec3 w2 = vo * mat3(viewMatrix);
      #ifdef SEE      // near the camera, and in front of the player, clusters shrink away one after the other
        if (uCapture < .5) { vec3 vc = (viewMatrix * vec4(wp0, 1.)).xyz; float kp = smoothstep(1.5, 3.8, length(vc)); if (-vc.z < -uEye.z - 1.2) kp *= mix(.12, 1., smoothstep(.12, .3, length(vc.xy / min(vc.z, -.1) - uEye.xy / min(uEye.z, -.1)))); w2 *= smoothstep(r0 * .8, r0 * .8 + .2, kp); }
      #endif
      wo += w2 * aMat.z * 8. * sqrt(s2); vTint.a *= .86 + w2.y * .34;
      #ifdef PUFF_N
        vNormal = normalize(vNormal + vec3(kk, .12) * .95);
      #endif
    }
    float fl = sin(uTime * 3.1 + dot(wp0, vec3(1.3, 1.9, 1.1)) * 1.4 + wph) + .5 * sin(uTime * 5.7 + dot(wp0, vec3(2.1, .7, 1.7)));
    wo += vec3(.6, .5, -.6) * fl * FLUTTER * uWind.z;
    #ifdef PUSH
      vec2 pd = wp0.xz - uPlayer.xz; float pl = length(pd), pk = max(0., 1. - pl / uPlayer.w) * step(abs(wp0.y - uPlayer.y), 4.) * smoothstep(0., 1., transformed.y);
      wo.xz += pd / max(pl, .05) * pk * .75; wo.y -= pk * .35;
    #endif`}
  transformed += (wo * mat3(iw)) / s2;
  vWP = wp0 + wo; vWN = normalize(mat3(iw) * objectNormal);`;

const FRAG_PARS = `
precision highp sampler2DArray; uniform float uNight; uniform sampler2D uRegB; uniform sampler2D uHgt;
vec3 lampLight(vec3 p, vec3 alb){ if (uNight < .03) return vec3(0.); vec2 q = p.xz + 321.; float l = textureLod(uRegB, q / 642., 0.).a, g = textureLod(uHgt, (p.xz + 320.5) / 641., 0.).r; return alb * vec3(1., .6, .26) * l * uNight * 1.15 * exp(-max(p.y - max(g, 0.) - 2.5, 0.) * .3); }
varying vec4 vTint; varying vec4 vMatl; varying vec3 vWP; varying vec3 vWN; varying vec4 vInst; varying vec4 vTop; varying vec2 vTUv;
uniform sampler2DArray uTexC; uniform sampler2DArray uTexN; uniform sampler2D uNoise; uniform sampler2D uAtlas; uniform float uCapture; uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uEye; uniform vec4 uPlayer;
${NOISE_GLSL}
void lodFade(float f, vec2 fc){ if (f < .999) { float d = ign(fc); if (f >= 0. ? d >= f : d < 1. + f) discard; } }
vec3 bumpN(vec3 N, vec2 xy, vec3 p, vec2 uv){ vec3 q0 = dFdx(p), q1 = dFdy(p); vec2 a = dFdx(uv), b = dFdy(uv); vec3 u = cross(q1, N), v = cross(N, q0), T = u * a.x + v * b.x, B = u * a.y + v * b.y; float d = max(dot(T, T), dot(B, B)); float s = d == 0. ? 0. : inversesqrt(d); return normalize(T * s * xy.x + B * s * xy.y + N); }`;

const SOLID_MAP = `
  lodFade(vInst.a, gl_FragCoord.xy);
  #ifdef SEE
    if (uCapture < .5 && vViewPosition.z < -uEye.z - 1.2 && vWP.y > uPlayer.y + .7) { vec2 sp = vViewPosition.xy / vViewPosition.z + uEye.xy / uEye.z; if (ign(gl_FragCoord.xy + 3.7) > smoothstep(1.8, 2.7, length(vViewPosition)) * mix(.1, 1., smoothstep(.12, .28, length(sp)))) discard; }      // trunks, posts and walls fade when they would hide the player; floors never do
  #endif
  float Lr = floor(vMatl.x * 255. + .5), virt = step(29.5, Lr), Ls = Lr * (1. - virt); vec3 Nw = normalize(vWN), alb, nt; float rgh, mtl = 0., aoV = clamp(vTint.a, 0., 1.); vec3 emi = vec3(0.);
  vec3 tintL = pow(clamp(vTint.rgb, 0., 1.), vec3(2.2));
  #ifdef TRIPLANAR
    vec3 bw = pow(abs(Nw), vec3(7.)); bw /= bw.x + bw.y + bw.z; vec3 tp = vWP * TRI_SCALE;
    #ifdef TRI_LOCAL
      tp = vec3(vTUv, vTUv.x) ;
    #endif
    alb = texture(uTexC, vec3(tp.zy, Ls)).rgb * bw.x + texture(uTexC, vec3(tp.xz, Ls)).rgb * bw.y + texture(uTexC, vec3(tp.xy, Ls)).rgb * bw.z;
    vec3 nX = texture(uTexN, vec3(tp.zy, Ls)).rgb, nY = texture(uTexN, vec3(tp.xz, Ls)).rgb, nZ = texture(uTexN, vec3(tp.xy, Ls)).rgb;
    rgh = nX.b * bw.x + nY.b * bw.y + nZ.b * bw.z;
  #else
    alb = texture(uTexC, vec3(vTUv, Ls)).rgb; nt = texture(uTexN, vec3(vTUv, Ls)).rgb; rgh = nt.b;
  #endif
  alb *= tintL * (vTop.w > 1.5 && Lr != 30. && Lr < 38.5 ? vec3(1.) : vInst.rgb);
  float em = vMatl.y;
  if (virt > .5) {
    if (Lr < 30.5) rgh = .3; else if (Lr < 31.5) { mtl = 1.; rgh = .24; } else if (Lr < 32.5) { mtl = .85; rgh = .3; }
    else if (Lr < 33.5) { rgh = .12; float fr = pow(1. - abs(dot(normalize(vViewPosition), normalize(vNormal))), 2.); emi = alb * em * (.35 + fr * 1.6) * (1. + uNight * 2.2); }
    else if (Lr < 34.5) rgh = .95; else if (Lr < 35.5) { emi = alb * em * (.55 + uNight * 7.); alb *= .6; } else if (Lr < 36.5) { emi = alb * em * (.12 + uNight * 3.2); rgh = .12; }
    else if (Lr < 37.5) rgh = .62; else if (Lr < 38.5) rgh = .08; else { emi = alb * em * (.5 + uNight * 2.4); }
  }
  // moss, snow or sand gathers on whatever faces up
  { float nz = texture2D(uNoise, vWP.xz * .083 + vWP.y * .03).r * .62 + texture2D(uNoise, vWP.xz * .39 + vWP.yy * .11).g * .38, am = vMatl.z * vTop.y;
    float th = mix(1.18, .36, am), mk = smoothstep(th, th + .16, Nw.y * .8 + (nz - .5) * 1.05) * step(.02, am);
    vec3 tc = texture(uTexC, vec3(vWP.xz * .4, vTop.x)).rgb * mix(vec3(1.), vec3(.8, .84, .78), step(vTop.x, 12.5)); alb = mix(alb, tc, mk); rgh = mix(rgh, .95, mk); emi *= 1. - mk; mtl *= 1. - mk;
    #ifndef TRIPLANAR
      nt.xy = mix(nt.xy, vec2(.5), mk * .6);
    #endif
  }
  diffuseColor.rgb = alb;`;

const TAIL = `
  if (uCapture > .5) { gl_FragColor = uCapture > 1.5 ? vec4(normalize(CAPN) * .5 + .5, 1.) : vec4(sqrt(max(diffuseColor.rgb * CAPAO, 0.)), 1.); return; }`;

const share = (sh, extra) => { for (const k in U) sh.uniforms[k] = U[k]; if (extra) Object.assign(sh.uniforms, extra); };
const defs = o => Object.entries(o).map(([k, v]) => `#define ${k} ${v === true ? "" : v}`).join("\n") + "\n";

/* the solid material. opt: tri (triplanar rock), wind (amplitude), cheap */
export const ENVM = [];      // materials that mirror the sky; the night dims them
export function solidMat(T, opt = {}) {
  const std = T.name !== "low", m = std ? new THREE.MeshStandardMaterial({ color: "#fff", roughness: 1, metalness: 1, envMap: opt.env || null, envMapIntensity: .9 }) : new THREE.MeshLambertMaterial({ color: "#fff" });
  if (opt.side) m.side = opt.side; if (std && opt.env) ENVM.push(m);
  const D = { WIND_AMP: (opt.wind || 0).toFixed(3) }; if (opt.wind) D.WIND = true; if (opt.tri) { D.TRIPLANAR = true; D.TRI_SCALE = (opt.scale || .2).toFixed(4); } if (opt.move) D.MOVE = opt.move; if (opt.see) D.SEE = true;
  m.onBeforeCompile = sh => {
    share(sh, opt.uniforms); const d = defs(D);
    sh.vertexShader = d + sh.vertexShader.replace("#include <common>", "#include <common>\n" + VERT_PARS).replace("#include <begin_vertex>", vertBody("solid"));
    let f = d + sh.fragmentShader.replace("#include <common>", "#include <common>\n" + FRAG_PARS).replace("#include <map_fragment>", SOLID_MAP + (opt.frag || ""))
      .replace("#include <normal_fragment_maps>", T.normals ? (opt.tri ? `{ vec3 a = vec3(0., (nX.yx - .5) * 2.), b = vec3((nY.x - .5) * 2., 0., (nY.y - .5) * 2.), c = vec3((nZ.xy - .5) * 2., 0.); a.yz = a.yz; vec3 wn = normalize(Nw + a * bw.x * .9 + b * bw.y * .9 + c * bw.z * .9); normal = normalize((viewMatrix * vec4(wn, 0.)).xyz); }` : `normal = bumpN(normal, (nt.xy - .5) * 1.7 * (1. - virt), -vViewPosition, vTUv);`) : "")
      .replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += emi + lampLight(vWP, diffuseColor.rgb);")
      .replace("#include <aomap_fragment>", `reflectedLight.indirectDiffuse *= aoV; reflectedLight.directDiffuse *= mix(1., aoV, .38); ${std ? "reflectedLight.indirectSpecular *= aoV * aoV;" : ""}`)
      .replace("#include <opaque_fragment>", TAIL.replace("CAPN", "Nw").replace("CAPAO", "mix(.55, 1., aoV)") + "\n#include <opaque_fragment>");
    f = f.replace("#include <lights_fragment_maps>", THREE.ShaderChunk.lights_fragment_maps.replace("iblIrradiance += getIBLIrradiance( geometryNormal );", ""));      // the sky dome already lights the matte parts
    if (std) f = f.replace("#include <roughnessmap_fragment>", "float roughnessFactor = clamp(rgh, .05, 1.);").replace("#include <metalnessmap_fragment>", "float metalnessFactor = mtl;");
    sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => "solid" + JSON.stringify(D) + T.name + (opt.frag ? hash(opt.frag) : ""); return m;
}

/* the leaf material: alpha-masked cards, wrapped + translucent light, wind flutter, fades when it would hide the player */
export function leafMat(T, opt = {}) {
  const m = new THREE.MeshLambertMaterial({ color: "#fff", side: THREE.DoubleSide }); const a2c = T.msaa > 0; m.alphaToCoverage = a2c;
  const D = { WIND_AMP: (opt.wind ?? .55).toFixed(3), FLUTTER: (opt.flutter ?? .035).toFixed(3), SHADOW_LITE: true, PUFF_N: true, GLOW: (opt.glow || 0).toFixed(2), TRANS: (opt.trans ?? .9).toFixed(2) }; if (opt.push) D.PUSH = true; if (opt.move) D.MOVE = opt.move; if (a2c) D.A2C = true; if (opt.see) D.SEE = true;
  m.onBeforeCompile = sh => {
    share(sh, opt.uniforms); const d = defs(D);
    sh.vertexShader = d + sh.vertexShader.replace("#include <common>", "#include <common>\n" + VERT_PARS).replace("#include <begin_vertex>", vertBody("leaf"));
    sh.fragmentShader = d + sh.fragmentShader.replace("#include <common>", "#include <common>\n" + FRAG_PARS)
      .replace("#include <lights_lambert_pars_fragment>", THREE.ShaderChunk.lights_lambert_pars_fragment.replace("float dotNL = saturate( dot( geometryNormal, directLight.direction ) );", `float ndl = dot( geometryNormal, directLight.direction ), dotNL = saturate(ndl * .62 + .38); dotNL *= dotNL * .55 + .45;
        float back = pow(saturate(dot(geometryViewDir, -directLight.direction)), 3.) * TRANS + saturate(-ndl) * .22 * TRANS; reflectedLight.directDiffuse += directLight.color * back * BRDF_Lambert(material.diffuseColor * vec3(1.35, 1.25, .75));`))
      .replace("#include <map_fragment>", `
        vec4 tx = texture2D(uAtlas, vTUv); vec2 mx = dFdx(vTUv) * 2048., my = dFdy(vTUv) * 2048.; float mip = max(0., .5 * log2(max(dot(mx, mx), dot(my, my))));
        float al = tx.a * (1. + mip * .24), fd = vInst.a, vd = length(vViewPosition);
        al *= smoothstep(.06, .3, abs(dot(normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition))), vViewPosition / vd)));   // cards seen edge-on melt away instead of showing as streaks
        #ifdef SEE
          float nearK = smoothstep(2., 3.4, vd); vec2 sp = vViewPosition.xy / vViewPosition.z + uEye.xy / uEye.z; if (vViewPosition.z < -uEye.z - 1.2) nearK *= mix(.16, 1., smoothstep(.1, .26, length(sp)));
          if (uCapture < .5 && vMatl.z < .004 && ign(gl_FragCoord.xy + 3.7) > nearK) discard;
        #endif
        #ifdef A2C
          al = clamp((al - .42) / max(fwidth(al), .001) + .5, 0., 1.); if (al < .03) discard; if (uCapture > .5 && al < .5) discard;
        #else
          if (al < .42) discard; al = 1.;
        #endif
        lodFade(fd, gl_FragCoord.xy);
        diffuseColor.rgb = tx.rgb * pow(clamp(vTint.rgb, 0., 1.), vec3(2.2)) * vInst.rgb; float aoV = clamp(vTint.a, 0., 1.); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.86, .92, 1.), smoothstep(-.1, .55, normalize(vWN).y + (texture2D(uNoise, vWP.xz * .31 + vWP.y * .2).r - .5) * .9) * vTop.w * .92);`)
      .replace("#include <normal_fragment_maps>", "normal = normalize(vNormal);")
      .replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * GLOW * (.35 + uNight * 1.6) + lampLight(vWP, diffuseColor.rgb);")
      .replace("#include <aomap_fragment>", "reflectedLight.indirectDiffuse *= aoV * .92 + .22; reflectedLight.indirectDiffuse += diffuseColor.rgb * diffuseColor.rgb * uSunCol * .16; reflectedLight.directDiffuse *= mix(.5, 1., aoV);")
      .replace("#include <opaque_fragment>", TAIL.replace("CAPN", "normalize(vWN)").replace("CAPAO", "mix(.5, 1., aoV)") + "\ngl_FragColor = vec4(outgoingLight, al);");
  };
  m.customProgramCacheKey = () => "leaf" + JSON.stringify(D) + T.name; return m;
}
/* shadow-only material for leaf cards: same wind, same cut-out */
export function leafDepth(opt = {}) {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  const D = { WIND_AMP: (opt.wind ?? .55).toFixed(3), FLUTTER: (opt.flutter ?? .035).toFixed(3) };
  m.onBeforeCompile = sh => { share(sh); const d = defs(D);
    sh.vertexShader = d + sh.vertexShader.replace("#include <common>", "#include <common>\n" + VERT_PARS).replace("#include <begin_vertex>", "vec3 objectNormal = vec3(normal);\n" + vertBody("leaf"));
    sh.fragmentShader = "varying vec2 vTUv; uniform sampler2D uAtlas;\n" + sh.fragmentShader.replace("#include <map_fragment>", "if (texture2D(uAtlas, vTUv).a < .4) discard;"); };
  m.customProgramCacheKey = () => "leafDepth" + JSON.stringify(D); return m;
}
export function solidDepth(opt = {}) {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); if (!opt.wind) return m;
  const D = { WIND_AMP: opt.wind.toFixed(3), WIND: true };
  m.onBeforeCompile = sh => { share(sh); sh.vertexShader = defs(D) + sh.vertexShader.replace("#include <common>", "#include <common>\n" + VERT_PARS).replace("#include <begin_vertex>", "vec3 objectNormal = vec3(normal);\n" + vertBody("solid")); };
  m.customProgramCacheKey = () => "solidDepth" + JSON.stringify(D); return m;
}
