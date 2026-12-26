/* The people: everyone was sculpted in Blender (tools/people), shares one skeleton and one soft cartoon material.
   Used by the home page (the avatar) and by the world (the avatar, friends and villagers). */
import * as THREE from "../vendor/three.module.min.js";
export { THREE };

/* ---------- the files: index.json knows every piece; X.pack holds the rough versions, X.fine.pack the fine ones. One piece = one deflated block of delta-coded byte planes ---------- */
const inflate = async u8 => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
function decode(raw, n, t, lo, hi) {
  let o = 0; const p16 = () => { const a = new Uint16Array(n); for (let i = 0, v = 0; i < n; i++) { v = (v + raw[o + i] + (raw[o + n + i] << 8)) & 65535; a[i] = v; } o += n * 2; return a; }, p8 = () => { const a = new Uint8Array(n); for (let i = 0, v = 0; i < n; i++) { v = (v + raw[o + i]) & 255; a[i] = v; } o += n; return a; };
  const weave = (T, k, f, m) => { const a = new T(n * k); for (let c = 0; c < f.length; c++) { const s = f[c]; for (let i = 0; i < n; i++) a[i * k + c] = m ? m(s[i]) : s[i]; } return a; }, many = (k, f) => Array.from({ length: k }, f), s = (hi - lo) / 65535, i8 = v => v << 24 >> 24;
  const pos = weave(Float32Array, 3, many(3, p16), v => lo + v * s), uv = weave(Int16Array, 2, many(2, p16), v => v << 16 >> 16), nrm = weave(Int8Array, 4, many(3, p8), i8), col = weave(Uint8Array, 4, many(3, p8)), slot = p8(), kind = p8(), ao = p8(), al = p8(), mat = weave(Uint8Array, 4, [kind, ao, al]), tan = weave(Int8Array, 4, many(3, p8), i8), si = weave(Uint8Array, 4, many(4, p8)), sw = weave(Uint8Array, 4, many(4, p8));
  const m = t * 3, ix = new Uint32Array(m); for (let i = 0, mx = 0; i < m; i++) { const v = mx - (raw[o + i] | raw[o + m + i] << 8 | raw[o + 2 * m + i] << 16); ix[i] = v; if (v === mx) mx++; }
  return { n, pos, uv, nrm, col, slot, mat, tan, si, sw, ix };
}
const pause = ms => new Promise(r => setTimeout(r, ms)), again = async f => { for (let k = 1; ; k++) try { return await f(); } catch (e) { if (k === 3) throw e; await pause(500 * k); } };
/* a file that streams in: a piece can be cut out as soon as its bytes are there */
class Stream {
  constructor(url, size, pieces) { this.buf = new Uint8Array(size); this.size = size; this.left = pieces; this.got = 0; this.wait = []; again(() => this.run(url)).catch(e => { console.warn("people:", e.message); this.dead = e; this.wait.forEach(w => w.no(e)); this.wait = []; }); }
  async run(url) {
    const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status); let n = 0;
    const add = c => { if (this.buf) this.buf.set(c, n); n += c.length; if (n > this.got) { this.got = n; this.wait = this.wait.filter(w => w.n > n || (w.ok(), false)); } };
    if (r.body) { const rd = r.body.getReader(); for (; ;) { const { done, value } = await rd.read(); if (done) break; add(value); } } else add(new Uint8Array(await r.arrayBuffer()));
    if (n < this.size) throw new Error(url + " is incomplete");
  }
  until(n) { return this.dead ? Promise.reject(this.dead) : this.got >= n ? Promise.resolve() : new Promise((ok, no) => this.wait.push({ n, ok, no })); }
  /* the raw bytes go away once every piece has been unpacked */
  used() { if (!--this.left) this.buf = null; }
}
const INDEX = new Map();
export class Pack {
  constructor(base, name, head) { Object.assign(this, { base, name, head, index: new Map(head.parts.map(q => [q[0], q])), done: new Map(), busy: new Map(), files: [] }); }
  static async load(url) {
    const i = url.lastIndexOf("/") + 1, base = url.slice(0, i), name = url.slice(i).split(".")[0];
    if (!INDEX.has(base)) INDEX.set(base, again(async () => { const r = await fetch(base + "index.json", { cache: "no-cache" }); if (!r.ok) throw new Error("index.json " + r.status); return r.json(); }));
    return new Pack(base, name, (await INDEX.get(base))[name]);
  }
  /* 0 = rough, 1 = fine. A file starts to load when its first piece is wanted, so phones never fetch the fine ones */
  file(k) { return this.files[k] ||= new Stream(`${this.base}${this.name}${k ? ".fine" : ""}.pack?h=${this.head.files[k][1]}`, this.head.files[k][0], this.head.parts.filter(q => q[3] === k).length); }
  /* the name of a piece in the wanted detail, or the next finer one that exists */
  pick(n, lod) { for (let l = lod; l > 0; l--) if (this.index.has(n + "~" + l)) return n + "~" + l; return this.index.has(n) ? n : null; }
  cut(n) { const e = this.index.get(n); if (!e) return null; const f = this.file(e[3]), p = f.until(e[4] + e[5]).then(() => inflate(f.buf.slice(e[4], e[4] + e[5]))).then(raw => { this.done.set(n, decode(raw, e[1], e[2], this.head.lo, this.head.hi)); f.used(); }).finally(() => this.busy.delete(n)); this.busy.set(n, p); return p; }
  need(names) { return Promise.all(names.filter(Boolean).map(n => this.done.has(n) ? null : this.busy.get(n) || this.cut(n))); }
  /* ask for it and carry on: true once it is there */
  want(n) { if (this.done.has(n)) return true; this.need([n]).catch(() => { }); return false; }
  all(f) { return this.need([...this.index.keys()].filter(f || (() => true))); }
  /* the roughest version of everything is enough to begin with, the next level follows (the index lists the roughest first) */
  async rough() { const first = new Map(); for (const n of this.index.keys()) { const k = n.split("~")[0]; if (!first.has(k)) first.set(k, n); } await this.need([...first.values()]); this.all(n => !this.index.get(n)[3]).catch(() => { }); return this; }
}
const rgb = h => { const v = parseInt(h.slice(1), 16); return [v >> 16 & 255, v >> 8 & 255, v & 255].map(x => x / 255); };
/* several pieces become one mesh. list: [{ d, tint: { slot name: "#rrggbb" }, layer }] */
export function weld(list, slots) {
  let n = 0, m = 0; for (const { d } of list) { n += d.n; m += d.ix.length; } const pos = new Float32Array(n * 3), uv = new Int16Array(n * 2), nrm = new Int8Array(n * 4), col = new Uint8Array(n * 4), mat = new Uint8Array(n * 4), tan = new Int8Array(n * 4), si = new Uint8Array(n * 4), sw = new Uint8Array(n * 4), ix = n > 65535 ? new Uint32Array(m) : new Uint16Array(m); let b = 0, q = 0;
  for (const { d, tint, layer = 0 } of list) { pos.set(d.pos, b * 3); uv.set(d.uv, b * 2); nrm.set(d.nrm, b * 4); mat.set(d.mat, b * 4); tan.set(d.tan, b * 4); si.set(d.si, b * 4); sw.set(d.sw, b * 4); const T = slots.map(s => tint && tint[s] ? rgb(tint[s]) : null); for (let i = 0; i < d.n; i++) { const k = T[d.slot[i]], o = (b + i) * 4, j = i * 4; for (let c = 0; c < 3; c++) col[o + c] = k ? d.col[j + c] * k[c] + .5 : d.col[j + c]; col[o + 3] = layer; } for (let i = 0; i < d.ix.length; i++) ix[q + i] = d.ix[i] + b; q += d.ix.length; b += d.n; }
  const g = new THREE.BufferGeometry(), A = (k, a, s, norm) => g.setAttribute(k, new THREE.BufferAttribute(a, s, norm)); A("position", pos, 3); A("normal", nrm, 4, true); A("aUv", uv, 2, true); A("aCol", col, 4, true); A("aMat", mat, 4, true); A("aTan", tan, 4, true); A("skinIndex", si, 4); A("skinWeight", sw, 4, true); g.setIndex(new THREE.BufferAttribute(ix, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .95, 0), 1.25); return g;
}

/* ---------- face pictures: a strip of square tiles (colour, relief, colour, relief ...) becomes an array texture ---------- */
export async function loadFaces(url, size, aniso = 4) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status); const bm = await createImageBitmap(await r.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" }), two = bm.height % (bm.width / 2) === 0 && bm.height / bm.width > 4 ? 2 : 1, S = bm.width / two, rows = Math.round(bm.height / S), n = rows * two, k = Math.min(size || S, S), D = new Uint8Array(k * k * 4 * n), c = document.createElement("canvas"); c.width = c.height = k; const x = c.getContext("2d", { willReadFrequently: true }); x.imageSmoothingQuality = "high";      // one column: colour, relief, colour, relief ...; two columns: colours left, relief right
  for (let i = 0; i < n; i++) { x.drawImage(bm, two === 2 ? (i & 1) * S : 0, (two === 2 ? i >> 1 : i) * S, S, S, 0, 0, k, k); D.set(x.getImageData(0, 0, k, k).data, i * k * k * 4); }
  bm.close?.(); const t = new THREE.DataArrayTexture(D, k, k, n); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; }; return t;
}

/* stands in until the real pictures have arrived */
export function blankFaces(n) { const D = new Uint8Array(n * 4); for (let i = 0; i < n; i++) D.set(i & 1 ? [128, 128, 255, 255] : [170, 115, 85, 255], i * 4); const t = new THREE.DataArrayTexture(D, 1, 1, n); t.needsUpdate = true; return t; }

/* ---------- the material: skin with warm light under it, hair with strands, cloth with a soft edge, painted eyes ---------- */
const PARS_V = `attribute vec4 aCol; attribute vec4 aMat; attribute vec4 aTan; attribute vec2 aUv; varying vec4 vCol; varying vec3 vM; varying vec3 vTan; varying vec2 vUvS; varying vec3 vP0; varying vec3 vAx; varying vec3 vAy;`;
const PARS_F = `
precision highp sampler2DArray; uniform sampler2DArray uFace; uniform float uDim; varying vec4 vCol; varying vec3 vM; varying vec3 vTan; varying vec2 vUvS; varying vec3 vP0; varying vec3 vAx; varying vec3 vAy;
float gWrap = .12, gKind = 0., gSheen = 0., gSpec = 1., gThin = 0.; vec3 gT = vec3(0., 1., 0.), gSss = vec3(0.);
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2(1., 0.)), f.x), mix(h21(i + vec2(0., 1.)), h21(i + 1.), f.x), f.y); }`;
const MAP = `
  float K = floor(vM.x * 255. + .5); gKind = K; vec3 alb = pow(clamp(vCol.rgb, 0., 1.), vec3(2.2)); float rgh = .8, mtl = 0., aoV = vM.y, hairD = 0.; vec3 emi = vec3(0.);
  if (K < .5) { rgh = .47; gWrap = .42; gSss = vec3(.50, .17, .09); gThin = vM.z * 1.2; gSheen = .35; if (vUvS.x > -.5) { alb = pow(texture(uFace, vec3(vUvS, floor(vCol.a * 255. + .5) * 2.)).rgb, vec3(2.2)); float gl = smoothstep(.012, .075, dot(alb, vec3(.3, .6, .1))); rgh = mix(.82, .52, gl); gSpec = .25 + gl * .55; } }
  else if (K < 1.5) { float a = vUvS.x, s = vUvS.y, v = vM.z * 2., w0 = vn2(vec2(a * 2.4 + s * 50., v * 1.8 + s * 9.)), p1 = (a * 3.6 + w0 * .9 + s * 5.) * 6.2832, p2 = (a * 9. + w0 * 1.8 + s * 9.) * 6.2832, n3 = vn2(vec2(a * 22. + s * 13., v * 2.2 + s * 5.)), hs = (.5 + .5 * sin(p1)) * .40 + (.5 + .5 * sin(p2)) * .30 + n3 * .30; hairD = cos(p1) * .5 + cos(p2) * .30; alb *= mix(.62, 1.38, hs); rgh = .7; gWrap = .34; gT = normalize(vTan); gSpec = (.25 + hs * .9) * .42; }
  else if (K < 2.5) { rgh = .93; gSheen = .55; gWrap = .16; alb *= .95 + .10 * vn2(vP0.xy * 900. + vP0.z * 300.); }
  else if (K < 3.5) rgh = .24; else if (K < 4.5) { rgh = .30; mtl = 1.; }
  else if (K < 5.5) {
    vec2 e = vUvS; float r = length(e), a = atan(e.y, e.x); vec3 I = alb; float fib = vn2(vec2(a * 7. + 3., r * 1.6)) * .55 + vn2(vec2(a * 19., r * 2.4 + 5.)) * .45, low = smoothstep(.75, -.95, e.y); vec3 c = I * mix(.24, 2., low * (.55 + .45 * smoothstep(.4, .9, r))) * (.55 + .95 * fib); c = mix(c, c * vec3(1.35, 1.05, .6) + I * .25, low * smoothstep(.35, .8, r) * .6);
    c *= mix(1., .10, smoothstep(.80, 1., r)); c = mix(vec3(.0035, .0025, .003), c, smoothstep(.47, .56, r)); vec3 w = vec3(.93, .895, .87) * mix(1., .93, smoothstep(1.2, 2., r)); alb = mix(c, w, smoothstep(.965, 1.05, r)); aoV = mix(aoV, 1., (1. - smoothstep(.9, 1.05, r)) * .35);
    float hl = smoothstep(.215, .165, length((e - vec2(.36, .40)) * vec2(1., .92))) + .75 * smoothstep(.10, .07, length(e - vec2(-.34, -.36))) + .30 * smoothstep(.34, .0, length((e - vec2(-.08, .62)) * vec2(.55, 1.3))); emi = vec3(1., .985, .96) * hl * (1. - .6 * uDim); rgh = .10; gWrap = .30; gSpec = .55;
  }
  else if (K < 6.5) { rgh = .75; gWrap = .2; } else if (K < 7.5) emi = alb * 1.1 * (1. - .4 * uDim);
  else if (K < 8.5) { rgh = .9; gSheen = 2.2; alb *= .82; } else if (K < 9.5) { rgh = .40; alb *= .92 + .16 * vn2(vP0.xy * 420. + vP0.zz * 200.); }
  else if (K < 10.5) { rgh = .88; gSheen = .4; alb *= .84 + .30 * vn2(vec2(vP0.x + vP0.y, vP0.y - vP0.x) * vec2(700., 260.) + vP0.z * 400.); } else if (K < 11.5) rgh = .06;
  else if (K > 16.5) {      // vehicles: paint, lamps, tyres, screens
    if (K < 17.5) { rgh = .22; gWrap = .10; gSpec = 2.1; alb *= .95 + .10 * vn2(vP0.xy * 900. + vP0.z * 700.); } else if (K < 18.5) { emi = alb * (.45 + 2.1 * uDim); rgh = .22; }
    else if (K < 19.5) { rgh = .80; gSpec = .55; alb *= .80 + .35 * vn2(vP0.yz * 260. + vP0.x * 90.); } else { emi = alb * (.35 + .25 * uDim) * (.55 + .45 * step(.35, vn2(floor(vP0.xy * 170.)))); rgh = .10; } }
  else { rgh = .85; gWrap = .25; gSpec = .25; alb *= .72 + .75 * vn2(vec2(vUvS.x * 26. + vUvS.y * 71., vM.z * 10.)); }
  diffuseColor.rgb = alb;`;
/* animals (critters.js): two colours that meet along a hairy edge, dots, scales, painted wings and a sky whale */
const FUR_F = `
float h31(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float vn3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec2 e = vec2(0., 1.); return mix(mix(mix(h31(i), h31(i + e.yxx), f.x), mix(h31(i + e.xyx), h31(i + e.yyx), f.x), f.y), mix(mix(h31(i + e.xxy), h31(i + e.yxy), f.x), mix(h31(i + e.xyy), h31(i + e.yyy), f.x), f.y), f.z); }`;
const FUR = `
  else if (K > 12.5 && K < 13.5) { float m = vM.z * 2., h1 = vn3(vP0 * vec3(150., 60., 85.)), h2 = vn3(vP0 * vec3(330., 120., 180.) + 7.); vec3 A = alb * pow(vTA, vec3(2.2)), B2 = pow(vTan, vec3(2.2)) * pow(vTB, vec3(2.2)); float w;
    if (vUvS.x > -3.5) { vec2 g = vUvS * 3., c = floor(g), f = fract(g) - .5, j = vec2(h21(c), h21(c + 17.)) - .5; w = smoothstep(.02, -.05, length(f - j * .45) - (.13 + .11 * h21(c + 5.)) * smoothstep(.15, .6, m)); } else w = smoothstep(.42, .58, m + (h1 - .5) * .34 + (h2 - .5) * .16);
    alb = mix(A, B2, w) * (.86 + .20 * h1 + .12 * h2); rgh = .88; gSheen = 1.1; gWrap = .32; gSpec = .35; gSss = vec3(.10, .06, .04); }
  else if (K > 13.5 && K < 14.5) { float m = vM.z * 2., h1 = vn3(vP0 * 40.), w = smoothstep(.44, .56, m + (h1 - .5) * .30); vec2 g = vec2(vUvS.x, vUvS.y) * 3.; g.x += .5 * mod(floor(g.y), 2.); vec2 f = fract(g) - vec2(.5, .1); float sc = smoothstep(.62, .40, length(f)); alb = mix(alb * pow(vTA, vec3(2.2)), pow(vTan, vec3(2.2)), w) * (.82 + .22 * sc); rgh = .30; gWrap = .25; gSpec = .8; }
  else if (K > 14.5 && K < 15.5) { vec2 u = vUvS; float r = u.y, a = u.x, e = vM.z * 2., vein = smoothstep(.10, .02, abs(fract(a * 6.) - .5) * (.35 + r)) * smoothstep(.05, .25, r) * smoothstep(1., .8, r), bd = smoothstep(.76, .84, r + .05 * sin(a * 37.)), dots = smoothstep(.17, .11, length(vec2((fract(a * 9.) - .5) * .9, (r - .92) * 6.))); vec3 A = alb, B2 = pow(vTan, vec3(2.2)); alb = mix(A, B2, smoothstep(.65, .15, r) * .8); alb = mix(alb, vec3(.012, .009, .014), max(bd, vein * .75)); alb = mix(alb, vec3(.92, .88, .78), dots * bd); float ey = length(vec2((a - .55) * 1.6, r - .52)); alb = mix(alb, vec3(.012, .009, .014), smoothstep(.15, .13, ey) * e); alb = mix(alb, B2 * 1.4 + .05, smoothstep(.10, .08, ey) * e); rgh = .75; gWrap = .8; gSheen = .5; gSpec = .4; }
  else if (K > 15.5 && K < 16.5) { float m = vM.z * 2., n1 = vn3(vP0 * 9.), n2 = vn3(vP0 * 26. + 3.), w = smoothstep(.36, .64, m + (n1 - .5) * .5 + (n2 - .5) * .18); vec3 A = alb, B2 = pow(vTan, vec3(2.2)); alb = mix(A, B2, w) * (.88 + .18 * n1); vec3 q = vP0 * 30., c = floor(q); float s = step(.965, h31(c)) * smoothstep(.34, .10, length(fract(q) - .5 - (vec3(h31(c + 3.), h31(c + 5.), h31(c + 7.)) - .5) * .4)) * w; alb = mix(alb, vec3(.80, .93, 1.), s * .8); emi = vec3(.45, .85, 1.) * s * (.25 + 1.5 * uDim) + alb * .10 * uDim; rgh = .52; gWrap = .35; gSheen = .8; gSpec = .55; gSss = vec3(.05, .10, .16); }
`;
const lights = () => THREE.ShaderChunk.lights_physical_pars_fragment.replace("float dotNL = saturate( dot( geometryNormal, directLight.direction ) );", "float ndl0 = dot( geometryNormal, directLight.direction ), dotNL = saturate( ndl0 ), wr = saturate( ( ndl0 + gWrap ) / ( 1. + gWrap ) ); vec3 wrapC = mix( vec3( wr * wr ), vec3( wr ), gSss * 1.2 + .25 );")
  .replace("reflectedLight.directSpecular += irradiance * BRDF_GGX(", "reflectedLight.directSpecular += gKind == 1. ? vec3(0.) : gSpec * irradiance * BRDF_GGX(")
  .replace("reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );", `reflectedLight.directDiffuse += directLight.color * wrapC * BRDF_Lambert( material.diffuseColor );
	if ( gThin > .01 ) reflectedLight.directDiffuse += directLight.color * gSss * material.diffuseColor * gThin * ( pow( saturate( dot( geometryViewDir, - directLight.direction ) ), 3. ) * .9 + saturate( - ndl0 ) * .35 );
	if ( gKind == 1. ) { vec3 H = normalize( directLight.direction + geometryViewDir ); float s1 = dot( normalize( gT + geometryNormal * .10 ), H ), s2 = dot( normalize( gT - geometryNormal * .16 ), H ), a1 = pow( max( 1. - s1 * s1, 0. ), 46. ), a2 = pow( max( 1. - s2 * s2, 0. ), 12. ), vis = smoothstep( -.25, .55, ndl0 ); reflectedLight.directSpecular += directLight.color * vis * gSpec * ( a1 * .050 + a2 * .055 * ( material.diffuseColor * 6. + .12 ) ); float rim = pow( saturate( dot( geometryViewDir, - directLight.direction ) ), 4. ) * pow( 1. - saturate( dot( geometryNormal, geometryViewDir ) ), 2. ); reflectedLight.directDiffuse += directLight.color * rim * material.diffuseColor * 1.6; }`);
/* o: face (array texture), env, envI, dim ({ value } 0 day .. 1 night), pars / uniforms / glow = extra shader code from the world */
export function softMat(o = {}) {
  const m = new THREE.MeshStandardMaterial({ color: "#fff", roughness: 1, metalness: 1, envMap: o.env || null, envMapIntensity: o.envI ?? .55 }), U = { uFace: { value: o.face }, uDim: o.dim || { value: 0 }, ...(o.uniforms || {}) }; m.userData.u = U;
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U); sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\n" + PARS_V + (o.parsV || "")).replace("#include <begin_vertex>", `#include <begin_vertex>
      vCol = aCol; vM = aMat.xyz; vUvS = aUv * 4.; vP0 = position;${o.critter ? `
      transformed = (aK * vec4(transformed, 1.)).xyz; vTan = max(aTan.xyz, 0.); vTA = mix(vec3(1.), iTint, max(uTintAB.x, aCol.a * 255.)); vTB = mix(vec3(1.), iTint, uTintAB.y); vAx = vAy = vec3(0.);` : `
      vec3 tn = aTan.xyz, ax = vec3(1., 0., 0.), ay = vec3(0., 1., 0.);
      #ifdef USE_SKINNING
        mat3 sk = mat3(skinMatrix); tn = sk * tn; ax = sk * ax; ay = sk * ay;
      #endif
      vTan = normalMatrix * tn; vAx = normalMatrix * ax; vAy = normalMatrix * ay;`}`).replace("#include <beginnormal_vertex>", o.critter ? "#include <beginnormal_vertex>\n mat4 aK = aRig(); objectNormal = mat3(aK) * objectNormal;" : "#include <beginnormal_vertex>").replace("#include <project_vertex>", "#include <project_vertex>\n" + (o.endV || ""));
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + PARS_F + (o.critter ? "varying vec3 vTA; varying vec3 vTB;" + FUR_F : "") + (o.pars || "")).replace("#include <map_fragment>", (o.start || "") + (o.critter ? MAP.replace("  else { rgh = .85; gWrap = .25;", FUR + "  else { rgh = .85; gWrap = .25;") : MAP)).replace("#include <lights_physical_pars_fragment>", lights())
      .replace("#include <normal_fragment_maps>", `if (K < .5 && vUvS.x > -.5) { vec3 no = texture(uFace, vec3(vUvS, floor(vCol.a * 255. + .5) * 2. + 1.)).rgb * 2. - 1.; vec3 A = normalize(vAx), B = normalize(vAy); normal = normalize(A * no.x + B * no.y + cross(A, B) * no.z); } else if (K > .5 && K < 1.5) normal = normalize(normal + cross(normal, gT) * hairD * .45);`)
      .replace("#include <roughnessmap_fragment>", "float roughnessFactor = rgh;").replace("#include <metalnessmap_fragment>", "float metalnessFactor = mtl;").replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += emi" + (o.glow ? " + " + o.glow : "") + ";")
      .replace("#include <aomap_fragment>", "float fr = pow(1. - saturate(dot(normal, normalize(vViewPosition))), 3.); reflectedLight.indirectDiffuse *= aoV * (1. + gSheen * fr * 1.5); reflectedLight.directDiffuse *= mix(1., aoV, .55) * (1. + gSheen * fr); reflectedLight.indirectSpecular *= aoV * aoV * gSpec;")
      .replace("#include <opaque_fragment>", "outgoingLight = min(outgoingLight, vec3(7.));\n" + (o.tail || "") + "\n#include <opaque_fragment>");
  };
  m.customProgramCacheKey = () => "soft2" + (o.key || ""); return m;
}

const IK = { m: new THREE.Matrix4(), b: new THREE.Matrix4(), t: new THREE.Vector3(), w: new THREE.Vector3(), p: new THREE.Vector3(), h: new THREE.Vector3(), y: new THREE.Vector3(), z: new THREE.Vector3(), q0: new THREE.Quaternion(), q1: new THREE.Quaternion(), q2: new THREE.Quaternion(), q3: new THREE.Quaternion(), q4: new THREE.Quaternion() };
/* ---------- faces: s smile (+) or frown (-), w mouth wide or narrow, o mouth open (- closed), b brows up, t brows tilted (+ angry, - worried), r one brow higher, l eyelids, x wink, u v where the eyes look, k shaking ---------- */
export const FACES = {
  calm: { s: .28, o: -1 }, soft: { s: .62, b: .15, o: -1 }, open: { s: .20, b: .1 }, happy: { s: .85, b: .55, l: .10 }, laugh: { s: 1.05, o: .95, w: .3, b: .9, l: .94, k: 1 }, love: { s: .95, o: .22, b: .9, t: -.45, l: .30 }, wink: { s: .85, r: .7, b: .4, x: 1 }, shock: { s: -.1, w: -.75, o: 1, b: 1.8 }, sad: { s: -.8, o: -1, b: .3, t: -1, l: .28, v: -.12 }, cry: { s: -1.05, o: .34, w: .2, b: .5, t: -1.2, l: .82, k: .7 },
  angry: { s: -.62, o: -1, w: .1, b: -1.1, t: 1.1, l: .16 }, shout: { s: -.35, w: .3, o: .7, b: -1, t: 1.1, l: .10 }, think: { s: -.18, o: -1, w: -.45, r: 1.1, b: .4, u: .30, v: .16 }, cool: { s: .55, o: -1, r: .8, b: -.2, l: .30 }, shy: { s: .62, o: -1, b: .5, t: -.6, l: .38, u: .22, v: -.16 }, yawn: { w: -.45, o: .95, b: 1.1, t: -.4, l: .90 }, grit: { s: .42, w: .7, o: .16, b: .8, t: -.7 }, calmly: { s: .35, o: -1, l: 1 }, wow: { s: .8, o: .5, b: 1.5 }
};
const FK = ["s", "w", "o", "b", "t", "r", "l", "x", "u", "v", "k"];
/* ---------- one person ---------- */
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export class Figure {
  /* sk = skeleton from a pack, mat = soft material. Feet stand at y = 0, the face looks to +Z, metres */
  constructor(sk, mat) {
    this.g = new THREE.Group(); this.body = new THREE.Group(); this.g.add(this.body); const B = this.bones = sk.bones.map((n, i) => { const b = new THREE.Bone(); b.name = n; const p = sk.parent[i], j = sk.joint[i], q = p < 0 ? [0, 0, 0] : sk.joint[p]; b.position.set(j[0] - q[0], j[1] - q[1], j[2] - q[2]); return b; }); sk.bones.forEach((n, i) => (sk.parent[i] < 0 ? this.body : B[sk.parent[i]]).add(B[i])); const b = this.b = Object.fromEntries(B.map(k => [k.name, k]));
    const inv = sk.bind.map(q => new THREE.Matrix4().set(q[0], q[1], q[2], q[9], q[3], q[4], q[5], q[10], q[6], q[7], q[8], q[11], 0, 0, 0, 1)); this.skeleton = new THREE.Skeleton(B, inv); this.mat = mat; this.mesh = null; this.home = B.map(k => k.position.clone()); this.hip = sk.joint[sk.bones.indexOf("thighL")]; this.holds = null;
    this.arms = [b.armR, b.armL]; this.elbows = [b.foreR, b.foreL]; this.hands = [b.handR, b.handL]; this.legs = [b.thighR, b.thighL]; this.knees = [b.shinR, b.shinL]; this.feet = [b.footR, b.footL]; this.head = b.head; this.elbows.forEach(e => e.rotation.order = "ZYX"); this.autoElbow = true; this.ph = Math.random() * 9; this.blinkAt = 1 + Math.random() * 3; this.lid = 0; this.hv = 0; this.hy = 0; this.ly = null; this.gripV = [.12, .12]; this.thumb = [null, null]; this.lastT = 0; this.fc = Object.fromEntries(FK.map(k => [k, 0])); this.mood = "calm"; this.shut = .05; this.idleAt = 0; this.idle = "calm"; this.feeling = null; this.feelT = 0; this.feelK = 1; this.aims = [null, null];
    const eye = { scale: { set y(v) { }, get y() { return 1; } } }; this.sleepy = 0; const self = this; this.P = { body: this.body, head: this.head, arms: this.arms, elbows: this.elbows, hands: this.hands, legs: this.legs, knees: this.knees, eyes: [eye, eye], hair: new THREE.Object3D(), hairBaseY: 1, fig: self }; this.arms.forEach(a => a.userData.base = 0);
  }
  setGeometry(geo) { if (this.mesh) { if (this.mesh.geometry === geo) return; this.mesh.geometry = geo; return; } const m = this.mesh = new THREE.SkinnedMesh(geo, this.mat); this.body.add(m); this.g.updateMatrixWorld(true); m.bind(this.skeleton, new THREE.Matrix4()); m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .95, 0), 1.35); m.computeBoundingSphere = () => { }; }
  grip(i, v) { this.gripV[i] = v; }
  /* show a feeling for some seconds, then the face goes back to its mood */
  feel(name, secs = 2, k = 1) { if (FACES[name]) { this.feeling = name; this.feelT = secs; this.feelK = k; } }
  /* bring a wrist to a point in front of the chest (metres, x = outwards, measured from the chest) until the next frame.
     k = how far, F = where the fingers point, N = where the palm looks (both x = outwards) */
  aim(i, x, y, z, k = 1, F = null, N = null) { const o = (this.aimO = this.aimO || [0, 1].map(() => { const q = new THREE.Object3D(); this.b.chest.add(q); return q; }))[i], s = i ? 1 : -1; o.position.set(s * x, y, z); if (F) { const Y = IK.y.set(-s * F[0], -F[1], -F[2]).normalize(), X = IK.h.set(-N[0], -s * N[1], -s * N[2]); X.addScaledVector(Y, -X.dot(Y)).normalize(); o.quaternion.setFromRotationMatrix(IK.b.makeBasis(X, Y, IK.z.crossVectors(X, Y))); } this.aims[i] = { o, k, turn: !!F }; }
  /* called once a frame after the pose was set: everything a body does by itself */
  live(t, dt = Math.min(.05, Math.max(0, t - this.lastT))) {
    this.lastT = t; const b = this.b, P = this, A = this.arms, L = this.legs, s2 = [-1, 1];
    for (let i = 0; i < 2; i++) {
      const s = s2[i], S = i ? "L" : "R", ax = A[i].rotation.x, az = s * A[i].rotation.z, up = sst(1.0, 2.7, Math.abs(ax)), side = sst(.7, 2.4, az); b["clav" + S].rotation.set(0, 0, s * (.115 + .20 * up + .26 * side + (this.lift || 0))); if (P.autoElbow && !(this.noAuto?.[i] > 0)) this.elbows[i].rotation.x = -(.20 + .42 * clamp(-ax, 0, 1) + (ax > 0 ? ax * .25 : 0));
      const g = this.gripV[i], f = b["fing" + S], f2 = b["fing2" + S], th = b["thumb" + S], t2 = b["thumb2" + S]; f.rotation.z = -s * (g * 1.25); f2.rotation.z = -s * (g * 1.45); if (this.thumb[i]) { th.quaternion.setFromUnitVectors(IK.w.set(s * -.768, -.551, .355).normalize(), IK.p.set(s * -.12, -.12, 1).normalize()); if (this.thumb[i] < 1) th.quaternion.slerp(IK.q0, 1 - this.thumb[i]); t2.rotation.z = 0; } else { th.rotation.set(0, -s * g * .5, -s * g * .45); t2.rotation.z = -s * g * .6; }      // thumb: 1 = stretched out to the side of the hand
      const lx = L[i].rotation.x + this.knees[i].rotation.x; b["foot" + S].rotation.x = clamp(-lx * .62, -.55, .7); b["toe" + S].rotation.x = -clamp(L[i].rotation.x * .7 - .1, 0, .5);
    }
    const tw = (A[0].rotation.x - A[1].rotation.x) * .5, lw = (L[1].rotation.x - L[0].rotation.x) * .5; const bz = this.bend ? b.chest.rotation.z : 0, sz = this.bend ? b.spine.rotation.z : 0; this.bend = 0; b.chest.rotation.set(-.02 + Math.sin(t * 1.7 + this.ph) * .013, clamp(tw * .16, -.22, .22), bz); b.hips.rotation.set(0, clamp(lw * .14, -.2, .2), clamp(lw * .05, -.06, .06)); b.spine.rotation.set(0, -b.hips.rotation.y * .5, sz - b.hips.rotation.z);
    this.lift = 0; this.thumb[0] = this.thumb[1] = null; if (this.noAuto) for (let i = 0; i < 2; i++) this.noAuto[i] -= dt;
    // hair swings after the head
    const y = this.g.position.y + this.body.position.y, vy = this.ly == null ? 0 : clamp((y - this.ly) / Math.max(dt, .004), -9, 9); this.ly = y; const ac = vy - (this.lvy || 0); this.lvy = vy; this.hv += (-ac * .055) + (-this.hy * 150 - this.hv * 9) * dt; this.hy = clamp(this.hy + this.hv * dt, -.022, .022); const hb = b.hair, h0 = this.home[this.bones.indexOf(hb)]; hb.position.set(h0.x, h0.y + this.hy, h0.z); hb.rotation.set(Math.sin(t * 1.9 + this.ph) * .010 + this.hy * 1.4, Math.sin(t * 1.3 + this.ph) * .012, Math.sin(t * 1.6 + this.ph) * .010);
    // eyes: blink and small looks around
    const bt = t - this.blinkAt; let c = bt > 0 && bt < .16 ? Math.sin(bt / .16 * Math.PI) : 0; if (bt >= .16) { this.blinkAt = t + 1.6 + Math.random() * 3.6; if (Math.random() < .5) { this.gx = (Math.random() - .5) * .34; this.gy = (Math.random() - .5) * .16; } else this.gx = this.gy = 0; } const F = this.fc, feels = this.feelT > 0, T = FACES[feels ? this.feeling : this.mood !== "calm" ? this.mood : this.idle] || FACES.calm, fk = 1 - Math.exp(-dt * 11); if (feels) this.feelT -= dt; if (t > this.idleAt || this.idleAt > t + 20) { this.idleAt = t + 2.5 + Math.random() * 4.5; const q = Math.random(); this.idle = q < .42 ? "calm" : q < .72 ? "soft" : q < .92 ? "open" : "happy"; }      // now and then another small face; the mouth is closed most of the time
    for (const q of FK) F[q] += ((T[q] || 0) * (feels ? this.feelK : 1) - F[q]) * fk;
    c = Math.max(c, this.sleepy, clamp(F.l, 0, 1)); b.lidR.rotation.x = c * 1.16; b.lidL.rotation.x = Math.max(c, F.x) * 1.16; const k = Math.min(1, dt * 16); this.ex = (this.ex || 0) + ((this.gx || 0) - (this.ex || 0)) * k; this.ey = (this.ey || 0) + ((this.gy || 0) - (this.ey || 0)) * k; { const u = this.ex + F.u, v = this.ey + F.v; b.eyeL.rotation.set(-v, u, 0); b.eyeR.rotation.set(-v, u, 0); }
    const tk = this.talk > 0 ? (this.talk -= dt, (.5 + .5 * Math.sin(t * 17 + this.ph)) * (.6 + .4 * Math.sin(t * 7.3))) : 0; const sk = F.k * Math.sin(t * 27 + this.ph); const op = Math.max(0, F.o); b.jaw.rotation.x = tk * (.085 + this.shut) * (1 - .5 * op) + op * (.17 + .018 * sk) + Math.min(0, F.o) * this.shut; const br = (this.browUp || 0) + tk * .3 + F.b, bi = this.home, idx = n => bi[this.bones.indexOf(b[n])];
    for (const S of ["L", "R"]) {
      const s = S === "L" ? 1 : -1, q = b["brow" + S], h = idx("brow" + S), m = b["mou" + S], hm = idx("mou" + S); q.position.set(h.x - s * Math.max(0, F.t) * .004, h.y + (br + (s < 0 ? F.r : 0)) * .009 - Math.max(0, F.t) * .002, h.z + Math.max(0, -br) * .004 + Math.abs(F.t) * .004); q.rotation.z = s * F.t * .26;
      m.position.set(hm.x + s * (F.w * .014 + Math.abs(F.s) * .0045 - tk * .002), hm.y + F.s * (F.s > 0 ? .0165 : .0165) - op * .007 + F.k * sk * .001, hm.z - Math.max(0, F.s) * .003 - Math.max(0, F.w) * .003);
    }
    for (let i = 0; i < 2; i++) {
      const a = this.aims[i], up = this.arms[i], lo = this.elbows[i], hd = this.hands[i]; if (!a) { if (hd.aimed) { hd.aimed *= Math.exp(-dt * 12); if (hd.aimed < .02) { hd.aimed = 0; hd.quaternion.identity(); } else hd.quaternion.slerp(IK.q0, 1 - Math.exp(-dt * 12)); } continue; }
      IK.q1.copy(up.quaternion); IK.q2.copy(lo.quaternion); this.reach("arm", i, a.o, a.turn ? 0 : .062); if (a.turn) { a.o.getWorldQuaternion(IK.q3); lo.updateWorldMatrix(true, false); lo.getWorldQuaternion(IK.q4).invert(); IK.q3.premultiply(IK.q4); hd.quaternion.identity().slerp(IK.q3, a.k); hd.aimed = 1; }
      IK.q3.copy(up.quaternion); IK.q4.copy(lo.quaternion); up.quaternion.slerpQuaternions(IK.q1, IK.q3, a.k); lo.quaternion.slerpQuaternions(IK.q2, IK.q4, a.k); this.aims[i] = null;
    }
    if (this.holds) for (let i = 0; i < 2; i++) { if (this.holds.hands) this.reach("arm", i, this.holds.hands[i]); if (this.holds.feet) { this.reach("leg", i, this.holds.feet[i]); this.feet[i].rotation.set(this.holds.foot ?? .1, 0, 0); this.b[i ? "toeL" : "toeR"].rotation.x = 0; } }
  }
  /* bends an arm ("arm") or a leg so that its end touches a point (world coordinates). i = 0 right, 1 left */
  reach(what, i, at, tip = .062) {
    const arm = what === "arm", up = (arm ? this.arms : this.legs)[i], lo = (arm ? this.elbows : this.knees)[i], end = (arm ? this.hands : this.feet)[i], P = up.parent; P.updateWorldMatrix(true, false); at.updateWorldMatrix?.(true, false); const L1 = lo.position.length(), L2 = end.position.length() + (arm ? tip : 0); IK.m.copy(P.matrixWorld).invert(); const t = IK.t.setFromMatrixPosition(at.matrixWorld).applyMatrix4(IK.m).sub(up.position), d = clamp(t.length(), .12, (L1 + L2) * .996), w = IK.w.copy(t).normalize(), s = i ? 1 : -1, pole = arm ? IK.p.set(s * .75, -.55, -.60) : IK.p.set(s * .22, .30, 1);
    const h = IK.h.crossVectors(arm ? w : pole, arm ? pole : w).normalize(), a = Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)), bend = Math.PI - Math.acos(clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1)), y = IK.y.copy(w).applyAxisAngle(h, arm ? a : -a).negate(), z = IK.z.crossVectors(h, y); up.quaternion.setFromRotationMatrix(IK.b.makeBasis(h, y, z)); lo.rotation.set(arm ? -bend : bend, 0, 0);
  }
  /* one step cycle. ph = phase, k = 0 standing .. 1 moving, run = 0 walk .. 1 run. returns how high the body bounces (metres) */
  walk(ph, k = 1, run = 0) {
    for (let i = 0; i < 2; i++) { const p = ph + i * Math.PI, sn = Math.sin(p), sw = Math.max(0, -Math.cos(p - .35)), a = -Math.sin(p) * (.48 + .32 * run); this.legs[i].rotation.x = (sn * (.50 + .30 * run) - .06 * run) * k; this.legs[i].rotation.z = 0; this.knees[i].rotation.x = (.10 + sw * Math.sqrt(sw) * (.85 + .55 * run)) * k; this.arms[i].rotation.x = (a - .10 * run) * k; this.arms[i].rotation.z = 0; if (!this.autoElbow) this.elbows[i].rotation.set(-(.22 + (.22 + .70 * run) * k + Math.max(0, -a) * .5 * k), 0, 0); }
    this.body.rotation.x = .11 * run * k; return (Math.abs(Math.sin(ph)) * (.030 + .035 * run) - .012) * k;
  }
  /* standing about: weight on one leg, arms loose. k = how quickly it settles */
  rest(t, k = 1) { const L = this.legs, A = this.arms, m = (o, x, z = 0) => { o.rotation.x += (x - o.rotation.x) * k; o.rotation.z += (z - o.rotation.z) * k; }, s = Math.sin(t * 1.1 + this.ph); m(L[0], 0, -.055); m(L[1], -.05, .085); m(this.knees[0], .02); m(this.knees[1], .09); m(A[0], -.02 - s * .04, -.03); m(A[1], -.04 + s * .04, .04); if (!this.autoElbow) for (const e of this.elbows) { e.rotation.x += (-.26 - e.rotation.x) * k; e.rotation.y *= 1 - k; e.rotation.z *= 1 - k; } this.body.rotation.x *= 1 - k; this.body.rotation.z *= 1 - k; }
  /* hello! i = 0 right hand, 1 left hand */
  wave(i, t, k = 1) { const s = i ? 1 : -1, A = this.arms[i].rotation, E = this.elbows[i].rotation; A.set(A.x + (-.12 - A.x) * k, 0, A.z + (s * 1.05 - A.z) * k); E.set(E.x * (1 - k), s * 1.35 * k, s * (1.70 + Math.sin(t * 11) * .26) * k); this.noAuto = this.noAuto || [0, 0]; this.noAuto[i] = k > .5 ? .1 : 0; this.gripV[i] = .02; }
  /* bend the knees until the thighs turn by a; the feet stay on the ground */
  crouch(a, lean = .3) { const b = this.b, T = -b["shinL"].position.y, S = -b["footL"].position.y, n = Math.min(2.3, a * 1.72); for (let i = 0; i < 2; i++) { this.legs[i].rotation.set(-a, 0, (i ? 1 : -1) * .16); this.knees[i].rotation.x = n; } this.body.position.y = -(T + S - T * Math.cos(a) - S * Math.cos(n - a)); this.body.rotation.x = lean; }
  /* back to the neutral pose */
  zero() { for (const k of ["arms", "elbows", "legs", "knees", "hands"]) for (const o of this[k]) o.rotation.set(0, 0, 0); this.head.rotation.set(0, 0, 0); this.body.rotation.set(0, 0, 0); this.body.position.set(0, 0, 0); this.gripV[0] = this.gripV[1] = .12; }
  /* aim one arm: upper arm (forwards, sideways), elbow bend and how far the forearm turns in front of the body */
  arm(i, fwd, side, bend, inw = 0, grip = .12) { const s = i ? 1 : -1; this.arms[i].rotation.set(-fwd, 0, s * side); this.elbows[i].rotation.set(-bend, 0, -s * inw); this.gripV[i] = grip; }
  dispose() { this.skeleton.dispose(); }
}

/* ---------- the avatar: a look from the wardrobe becomes one mesh ---------- */
const find = (l, id) => l.find(x => x.id === id) || l[0], COVER = ["cap", "beanie", "cowboy", "helmet", "santa"], SKIN = "#995f45";
export function lookParts(W, L) {
  const top = find(W.tops, L.top), pants = find(W.pants, L.pants), shoes = find(W.shoes, L.shoes), hat = find(W.hats, L.hat), gl = find(W.glasses, L.glasses), neck = find(W.neck, L.neck), hand = find(W.hand, L.hand), tint = { top: top.color, accent: top.accent, shirt: top.shirt, skin: W.skinTone || SKIN, pants: pants.color, shoe: shoes.color, sole: shoes.sole || "#ffffff", hat: hat.color, glasses: gl.color, neck: neck.color, hand: hand.color };
  return { tint, names: ["head", COVER.includes(hat.id) ? "hathair" : "hair", "top." + (top.style || top.id), "pants." + (top.style === "veshti" ? "veshti" : pants.style || "chinos"), "shoes." + (shoes.style || "sneakers"), "always", hat.id && hat.id !== "none" && "hat." + hat.id, gl.id && gl.id !== "none" && "glasses." + gl.id, neck.id && neck.id !== "none" && "neck." + neck.id, hand.id && hand.id !== "none" && "hand." + hand.id].filter(Boolean) };
}
export class AvatarKit {
  /* pack = avatar.pack, mat = soft material whose picture 0 (or `layer`) is the avatar's face */
  constructor(pack, mat, W, layer = 0) { this.pack = pack; this.mat = mat; this.W = W; this.layer = layer; }
  names(L, lod) { return lookParts(this.W, L).names.map(n => this.pack.pick(n, lod)).filter(Boolean); }
  ready(L, lod = 0) { return this.pack.need(this.names(L, lod)); }
  geometry(L, lod = 0) { const { tint } = lookParts(this.W, L), list = this.names(L, lod).map(n => this.pack.done.get(n)).filter(Boolean).map(d => ({ d, tint, layer: this.layer })); return weld(list, this.pack.head.slots); }
  has(L, lod) { return this.names(L, lod).every(n => this.pack.done.has(n)); }
  make(L, lod = 0) { const f = new Figure(this.pack.head.skeleton, this.mat); f.look = L; f.shut = .088; f.setGeometry(this.geometry(L, lod)); f.autoElbow = false; f.wear = (l, d = lod) => { f.look = l; const g = f.mesh.geometry; f.setGeometry(this.geometry(l, d)); g.dispose(); if (!f.holds) f.gripV[0] = find(this.W.hand, l.hand).id && find(this.W.hand, l.hand).id !== "none" ? .75 : .12; }; f.gripV[0] = find(this.W.hand, L.hand).id && find(this.W.hand, L.hand).id !== "none" ? .75 : .12; return f; }
}

/* ---------- the villagers: 16 faces, three builds, 20 outfits, any colours ---------- */
const shade = (h, k) => "#" + rgb(h).map(v => Math.round(clamp(v * k, 0, 1) * 255).toString(16).padStart(2, "0")).join("");
export class CrowdKit {
  constructor(pack, mat) { this.pack = pack; this.mat = mat; this.faces = pack.head.faces; this.cache = new Map(); this.sk = {}; for (const [n, f] of Object.entries(this.faces)) { const s = pack.head.skeletons[f.sk], k = { bones: s.bones, parent: s.parent, joint: s.joint.map(j => j), bind: s.bind.map(b => b) }; for (const [b, p] of Object.entries(f.over)) { const i = s.bones.indexOf(b); k.joint[i] = p; k.bind[i] = [1, 0, 0, 0, 1, 0, 0, 0, 1, -p[0], -p[1], -p[2]]; } this.sk[n] = k; } }
  setFaces(t) { this.mat.userData.u.uFace.value = t; this.ok = true; }
  names(p, l) { const k = this.faces[p.face].sk; return ["f." + p.face, "h." + p.face, k + "." + p.wear].map(n => this.pack.pick(n, l)); }
  geometry(p, l) { const key = p.face + p.wear + JSON.stringify(p.tint) + l; let e = this.cache.get(key); if (e) return e; const N = this.names(p, l); if (!N.every(n => this.pack.done.has(n))) { N.forEach(n => this.pack.want(n)); return null; } const F = this.faces[p.face], tint = { skin: shade(F.skin, .955), hat: F.hat, sole: "#f2ede4", ...p.tint }; e = weld(N.map(n => ({ d: this.pack.done.get(n), tint, layer: F.layer })), this.pack.head.slots); this.cache.set(key, e); return e; }
  /* p = { face, wear, tint }. The mesh appears as soon as its pieces are unpacked */
  make(p) { const f = new Figure(this.sk[p.face], this.mat); f.who = p; f.level = -1; f.detail = l => { if (f.level === l) return true; if (!this.ok) return false; const g = this.geometry(p, l); if (!g) return false; const first = !f.mesh; f.setGeometry(g); f.level = l; if (first) f.onFirst?.(f); return true; }; return f; }
}
const TOPS = ["#c8503c", "#e0a03a", "#2f8f86", "#4b66b8", "#b8476a", "#7a57b0", "#ece5d6", "#4f8a55", "#c9743a", "#2f6f9f", "#8a2f3f", "#d7b26a", "#e58a9a", "#3f4a6b"], ACC = ["#f2d28a", "#f4efe6", "#e2b04a", "#2f2f3c", "#d8566a", "#3f9f98"], PAN = ["#33415f", "#5a4632", "#2f2c3a", "#8a7a5e", "#4d5a52", "#c9b38c", "#ded6c6"], SHO = ["#6a4430", "#3a2c26", "#f0ebe0", "#8a5a3a", "#c0392b", "#33333c"];
const WEAR = { m: { cold: ["puffer", "puffer", "hoodie"], hot: ["robe", "kurta", "robe"], sea: ["beach", "polo", "tee", "beach"], any: ["shirt", "tee", "polo", "kurta", "veshti", "hoodie", "shirt"] }, f: { cold: ["coat"], hot: ["abaya", "kurti", "skirt"], sea: ["dress", "tee", "dress", "skirt"], any: ["saree", "kurti", "dress", "skirt", "tee", "saree", "kurti"] }, k: { cold: ["hoodie"], hot: ["tee", "frock"], sea: ["tee", "frock"], any: ["tee", "frock", "hoodie"] } };
const ONLY = { thatha: { any: ["elder", "veshti"], sea: ["elder"], hot: ["elder"] }, paati: { any: ["saree"], sea: ["saree"], hot: ["saree"] }, zoya: { any: ["abaya", "kurti", "abaya"], sea: ["abaya", "kurti"], hot: ["abaya"] }, omar: { any: ["kurta", "robe"], sea: ["kurta"], hot: ["robe"], cold: ["robe"] }, pinky: { any: ["frock"], sea: ["frock"], hot: ["frock"] }, chintu: { any: ["tee", "hoodie"], sea: ["tee"], hot: ["tee"] }, singh: { any: ["kurta", "shirt"] } };
/* invent somebody who fits the region. R = random function, used = recent faces, so neighbours look different */
const KID = { chintu: "m", pinky: "f" };
export function somebody(R, faces, climate = "any", used = [], kids = .14, sex = null) {      // sex: "m" or "f" if the name asks for it
  const pk = a => a[Math.floor(R() * a.length)]; const kid = R() < kids; let L = Object.keys(faces).filter(n => kid ? faces[n].sk === "k" && (!sex || KID[n] === sex) : sex ? faces[n].sk === sex : faces[n].sk !== "k"); if (!L.length) L = Object.keys(faces); const F = L.filter(n => !used.includes(n)), face = pk(F.length ? F : L), k = faces[face].sk, wear = pk(ONLY[face]?.[climate] || (climate !== "cold" && ONLY[face]?.any) || WEAR[k][climate] || WEAR[k].any); used.push(face); if (used.length > 9) used.shift();
  const top = pk(TOPS); let accent = pk(ACC), shirt = pk(TOPS); if (accent === top) accent = "#f4efe6"; if (shirt === top) shirt = "#f4efe6"; let pants = pk(PAN); if (wear === "kurti") pants = pk(["#f0ebe0", shirt, "#2f2c3a"]); if (wear === "skirt") pants = pk(TOPS.filter(c => c !== top)); if (wear === "hoodie") accent = "#f4efe6"; if (["veshti", "elder"].includes(wear)) return { face, wear, tint: { top: pk(["#f4f2ec", "#ece5d6", "#cfe0ea", "#f0d9b5"]), accent: pk(["#c0392b", "#2f6f4f", "#d9a23a"]), shirt, pants, shoe: "#6a4430" } };
  return { face, wear, tint: { top: wear === "robe" ? pk(["#f0e8d8", "#e6d3b0", "#d8c0a0", "#c9d6d8", "#b98a62"]) : wear === "abaya" ? pk(["#2f3b59", "#4a3a5e", "#3f5f5a", "#7a3f4f", "#8a7a6a"]) : top, accent: wear === "robe" ? pk(["#8a4a2a", "#a3283c", "#2f5f6f"]) : accent, shirt, pants, shoe: pk(SHO) } };
}
