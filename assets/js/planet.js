/* The small planet of the ride: ground, sea, plants, props and billboards, all built from the world's own models (assets/ride, picked by tools/ride/pack.py).
   Everything stands still on the ball; the ball turns. Longitude runs along the road, one "slot" is a tenth of the way round. */
import { THREE } from "./people.js";
import { loadPack, makeNoise, rng } from "./world/core.js";
export const R = 62, SLOTS = 10, SLOT = Math.PI * 2 / SLOTS, ARC = R * SLOT;      // ARC = road between two stops
const TAU = Math.PI * 2, clamp = (v, a, b) => v < a ? a : v > b ? b : v, mix = (a, b, t) => a + (b - a) * t, sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const BASE = new URL("../ride/", import.meta.url).href, SEA = -1.15, V3 = THREE.Vector3;
const LAY = { flat: 0, planks: 1, moss: 12, cobble: 13, grass: 17, forest: 18, autumn: 19, snow: 20, sand: 21, glow: 22, dirt: 23 };
/* what each slot looks like: ground texture and tint, second ground on slopes, colour of the tufts, height of the hills */
export const REG = [
  { id: "spring", lay: "grass", tint: "#c4e88a", hill: 3.2, tuft: "#b6df6d" },
  { id: "lagoon", lay: "sand", tint: "#fff0cd", hill: 1.6, tuft: "#c9d77a" },
  { id: "falls", lay: "forest", tint: "#b9e0a0", hill: 5.2, tuft: "#7fc05c" },
  { id: "meadow", lay: "grass", tint: "#cdea84", hill: 3, tuft: "#c4e673" },
  { id: "desert", lay: "sand", tint: "#ffc98e", hill: 4, tuft: "#d9b765" },
  { id: "maple", lay: "autumn", tint: "#ffd19c", hill: 4.2, tuft: "#e0a24a" },
  { id: "glow", lay: "glow", tint: "#a9b0f5", hill: 4.4, tuft: "#5d7fd8" },
  { id: "glow", lay: "glow", tint: "#b7a4f7", hill: 5, tuft: "#7a6be0" },
  { id: "frost", lay: "snow", tint: "#f4faff", hill: 6, tuft: "#d9ecff" },
  { id: "spring", lay: "grass", tint: "#c4e88a", hill: 3, tuft: "#b6df6d" }
];
/* the road swings from side to side. a = longitude, result = distance from the equator */
export const roadX = a => Math.sin(a * 3 + .4) * 3.1 + Math.sin(a * 7 + 2) * 1.25 + Math.sin(a * 5) * .9;
export const heading = a => Math.atan((roadX(a + .004) - roadX(a - .004)) / (.008 * R));
/* ---------- soft noise on the ball ---------- */
const G = (() => { const r = rng(5), g = new Float32Array(4096); for (let i = 0; i < 4096; i++) g[i] = r(); return g; })(), at3 = (i, j, k) => G[(i & 15) * 256 + (j & 15) * 16 + (k & 15)];
function vn(x, y, z) { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = q => q * q * (3 - 2 * q), u = f(x - i), v = f(y - j), w = f(z - k), l = (a, b, t) => a + (b - a) * t; return l(l(l(at3(i, j, k), at3(i + 1, j, k), u), l(at3(i, j + 1, k), at3(i + 1, j + 1, k), u), v), l(l(at3(i, j, k + 1), at3(i + 1, j, k + 1), u), l(at3(i, j + 1, k + 1), at3(i + 1, j + 1, k + 1), u), v), w); }
const dirOf = (a, x, o = new V3()) => { const p = x / R, c = Math.cos(p); return o.set(Math.sin(p), c * Math.cos(a), c * Math.sin(a)); };
const slotVal = (a, k) => { const s = ((a / SLOT) % SLOTS + SLOTS) % SLOTS, i = Math.floor(s + .5) % SLOTS, f = s - Math.floor(s + .5), j = (i + (f > 0 ? 1 : -1) + SLOTS) % SLOTS, w = sst(.36, .64, Math.abs(f) + .14); return mix(REG[i][k], REG[j][k], w * .5); };
const _d = new V3();
/* height of the ground. x = distance from the equator (left = positive) */
export function height(a, x) {
  const u = x - roadX(a), d = Math.abs(u), q = dirOf(a, x, _d), n = vn(q.x * 7 + 3, q.y * 7 + 5, q.z * 7 + 1) * .65 + vn(q.x * 15 + 9, q.y * 15, q.z * 15 + 4) * .35, hill = slotVal(a, "hill"), s = ((a / SLOT) % SLOTS + SLOTS) % SLOTS;
  let h = sst(5.5, 26, d) * (n * 1.5 - .18) * hill + sst(4, 12, d) * (n - .45) * .7;
  const lag = sst(.42, .72, s) * (1 - sst(1.42, 1.66, s)), pond = Math.max(0, 1 - Math.hypot((s - 2.34) * ARC, u - 17) / 10);      // the sea comes close on the left of slot 1, a pond lies in the forest
  h = mix(h, u > 0 ? .1 - sst(7.5 + n * 5, 19 + n * 5, u) * 4.2 : h * .7, lag * (u > 0 ? 1 : .5)); h -= sst(0, .7, pond) * 2.6;
  return mix(h, -4.2, sst(58, 74, Math.abs(x) + (n - .5) * 22));      // both poles are sea
}
/* a place on the ball: right, up, forward and position, turned by ry around "up" */
export function frame(a, x, h, ry = 0, s = 1, out = new THREE.Matrix4(), tilt = 0) {
  const U = dirOf(a, x), c = Math.cos(x / R), sn = Math.sin(x / R), X = new V3(c, -sn * Math.cos(a), -sn * Math.sin(a)), Z = new V3(0, -Math.sin(a), Math.cos(a)), cy = Math.cos(ry), sy = Math.sin(ry), X2 = X.clone().multiplyScalar(cy).addScaledVector(Z, -sy), Z2 = X.clone().multiplyScalar(sy).addScaledVector(Z, cy);
  if (tilt) { const c2 = Math.cos(tilt), s2 = Math.sin(tilt), u2 = U.clone().multiplyScalar(c2).addScaledVector(Z2, s2), z3 = Z2.clone().multiplyScalar(c2).addScaledVector(U, -s2); out.makeBasis(X2.multiplyScalar(s), u2.multiplyScalar(s), z3.multiplyScalar(s)); } else out.makeBasis(X2.multiplyScalar(s), U.clone().multiplyScalar(s), Z2.multiplyScalar(s));
  return out.setPosition(U.multiplyScalar(R + h));
}
const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, byte = h => { const v = parseInt(h.slice(1), 16); return [(v >> 16) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; };

/* ---------- textures ---------- */
const image = url => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = url; });
async function sheet(url, cols, n, size) {
  const img = await image(url), cv = document.createElement("canvas"), D = new Uint8Array(size * size * 4 * n); cv.width = cv.height = size; const x = cv.getContext("2d", { willReadFrequently: true }), src = img.width / cols;
  for (let k = 0; k < n; k++) { x.drawImage(img, k % cols * src, Math.floor(k / cols) * src, src, src, 0, 0, size, size); const p = x.getImageData(0, 0, size, size).data, row = size * 4; for (let y = 0; y < size; y++) D.set(p.subarray((size - 1 - y) * row, (size - y) * row), k * size * row + y * row); }
  const t = new THREE.DataArrayTexture(D, size, size, n); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

/* ---------- materials ---------- */
export const U = { uTime: { value: 0 }, uNight: { value: 0 }, uTex: { value: null }, uAtlas: { value: null }, uNoise: { value: null }, uSunV: { value: new THREE.Color("#fff") }, uWarm: { value: new THREE.Color("#fff") }, uFar: { value: 0 } };
const share = sh => Object.assign(sh.uniforms, U), PV = "attribute vec4 aTint; attribute vec4 aMat; attribute vec4 aCov; varying vec4 vTint; varying vec4 vMat; varying vec4 vCov; varying vec3 vLP; varying vec3 vLN; varying vec2 vTU; uniform float uTime;\n", PF = "precision highp sampler2DArray; varying vec4 vTint; varying vec4 vMat; varying vec4 vCov; varying vec3 vLP; varying vec3 vLN; varying vec2 vTU; uniform sampler2DArray uTex; uniform sampler2D uAtlas; uniform sampler2D uNoise; uniform float uNight; uniform float uTime; uniform vec3 uSunV;\n";
const AO = "reflectedLight.indirectDiffuse *= aoV; reflectedLight.directDiffuse *= mix(1., aoV, .3);";
function solidMat() {
  const m = new THREE.MeshLambertMaterial({ color: "#fff" });
  m.onBeforeCompile = sh => {
    share(sh); sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\n" + PV).replace("#include <begin_vertex>", "#include <begin_vertex>\n vTint = aTint; vMat = aMat; vCov = aCov; vLP = position; vLN = normal; vTU = uv; if (aMat.w > .004) { vec3 w = normalize(position); transformed += cross(w, vec3(1., 0., 0.)) * sin(uTime * 1.3 + position.z * .2 + position.x * .3) * aMat.w * aMat.w * .22; }");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + PF).replace("#include <map_fragment>", `
      float L = floor(vMat.x * 255. + .5), virt = step(29.5, L), aoV = clamp(vTint.a, 0., 1.), em = vMat.y; vec3 N0 = normalize(vLN), up0 = normalize(vLP), alb, emi = vec3(0.);
      if (vCov.z > .5) { vec3 b = pow(abs(N0), vec3(6.)); b /= b.x + b.y + b.z; vec3 q = vLP * .2; alb = texture(uTex, vec3(q.zy, L)).rgb * b.x + texture(uTex, vec3(q.xz, L)).rgb * b.y + texture(uTex, vec3(q.xy, L)).rgb * b.z; } else alb = texture(uTex, vec3(vTU, L * (1. - virt))).rgb;
      alb *= pow(clamp(vTint.rgb, 0., 1.), vec3(2.2)); if (virt > .5 && em > 0.) { emi = alb * em * (L > 34.5 && L < 36.5 ? .3 + uNight * 4.5 : .4 + uNight * 2.); }
      if (vCov.y > .01) { float nz = texture2D(uNoise, vLP.xz * .09 + vLP.y * .07).r * .6 + texture2D(uNoise, vLP.xz * .41 + vLP.yy * .13).g * .4, am = vCov.y * mix(.55, 1., vMat.z), th = mix(1.18, .36, am), k = smoothstep(th, th + .16, dot(N0, up0) * .8 + (nz - .5) * 1.05); alb = mix(alb, texture(uTex, vec3(vLP.xz * .22 + vLP.y * .11, floor(vCov.x * 255. + .5))).rgb, k); emi *= 1. - k; }
      diffuseColor.rgb = alb;`).replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += emi;").replace("#include <aomap_fragment>", AO);
  }; m.customProgramCacheKey = () => "ride-solid"; return m;
}
const LEAF_V = `vTint = aTint; vMat = aMat; vCov = aCov; vLP = position; vLN = normal; vTU = uv; vec3 up0 = normalize(position); float ph = dot(position, vec3(.31, .17, .23));
  if (aMat.z > .004) { vec2 k = aMat.xy - .5; float r0 = fract(sin(dot(position, vec3(12.9898, 78.233, 37.719))) * 4375.85), r1 = r0 * 18.85, ca = cos(r1), sa = sin(r1); vec2 kk = mat2(ca, -sa, sa, ca) * k; vec3 vo = vec3(kk, dot(k, vec2(cos(r1 * 1.7), sin(r1 * 1.7))) * .8), w2 = vo * mat3(viewMatrix * modelMatrix); float grow = 1.;
    #ifndef DEPTH_PASS
      grow = smoothstep(r0 * .8, r0 * .8 + .2, smoothstep(1.6, 4.4, length((modelViewMatrix * vec4(position, 1.)).xyz)));
    #endif
    transformed += w2 * aMat.z * 16. * grow; vTint.a *= .86 + dot(w2, up0) * .34;
    #ifndef DEPTH_PASS
      vNormal = normalize(vNormal + vec3(kk, .12) * .95);
    #endif
  }
  transformed += cross(up0, vec3(1., 0., 0.)) * (sin(uTime * 1.5 + ph) * .6 + sin(uTime * 3.7 + ph * 2.3) * .25) * aMat.w * aMat.w * .5;`;
function leafMat() {
  const m = new THREE.MeshLambertMaterial({ color: "#fff", side: THREE.DoubleSide, alphaToCoverage: true });
  m.onBeforeCompile = sh => {
    share(sh); sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\n" + PV).replace("#include <begin_vertex>", "#include <begin_vertex>\n" + LEAF_V);
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + PF).replace("#include <lights_lambert_pars_fragment>", THREE.ShaderChunk.lights_lambert_pars_fragment.replace("float dotNL = saturate( dot( geometryNormal, directLight.direction ) );", "float ndl = dot( geometryNormal, directLight.direction ), dotNL = saturate(ndl * .6 + .4); dotNL *= dotNL * .5 + .5; reflectedLight.directDiffuse += directLight.color * (pow(saturate(dot(geometryViewDir, -directLight.direction)), 3.) * .8 + saturate(-ndl) * .2) * BRDF_Lambert(material.diffuseColor * vec3(1.35, 1.25, .75));"))
      .replace("#include <map_fragment>", `vec4 tx = texture2D(uAtlas, vTU); vec2 mx = dFdx(vTU) * 1024., my = dFdy(vTU) * 1024.; float mip = max(0., .5 * log2(max(dot(mx, mx), dot(my, my)))), al = tx.a * (1. + mip * .25); al = clamp((al - .42) / max(fwidth(al), .001) + .5, 0., 1.); if (al < .04) discard;
        float aoV = clamp(vTint.a, 0., 1.); diffuseColor.rgb = tx.rgb * pow(clamp(vTint.rgb, 0., 1.), vec3(2.2)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.86, .92, 1.), smoothstep(-.1, .55, dot(normalize(vLN), normalize(vLP))) * vCov.w * .9);`)
      .replace("#include <normal_fragment_maps>", "normal = normalize(vNormal);").replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * vCov.z * (.2 + uNight * 1.4);").replace("#include <aomap_fragment>", "reflectedLight.indirectDiffuse *= aoV * .92 + .2; reflectedLight.directDiffuse *= mix(.55, 1., aoV);").replace("#include <opaque_fragment>", "gl_FragColor = vec4(outgoingLight, al);");
  }; m.customProgramCacheKey = () => "ride-leaf"; return m;
}
function leafDepth() {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  m.onBeforeCompile = sh => { share(sh); sh.vertexShader = "#define DEPTH_PASS\n" + sh.vertexShader.replace("#include <common>", "#include <common>\n" + PV).replace("#include <begin_vertex>", "#include <begin_vertex>\n" + LEAF_V); sh.fragmentShader = "varying vec2 vTU; uniform sampler2D uAtlas;\n" + sh.fragmentShader.replace("#include <map_fragment>", "if (texture2D(uAtlas, vTU).a < .4) discard;"); }; m.customProgramCacheKey = () => "ride-leafdepth"; return m;
}
function groundMat() {
  const lay = REG.map(r => LAY[r.lay]), tint = REG.map(r => lin(r.tint)), m = new THREE.MeshLambertMaterial({ color: "#fff" }), f = v => v.toFixed(3);
  m.onBeforeCompile = sh => {
    share(sh); sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec4 aG; varying vec4 vG; varying vec3 vLP;").replace("#include <begin_vertex>", "#include <begin_vertex>\n vG = aG; vLP = position;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", `#include <common>
      precision highp sampler2DArray; varying vec4 vG; varying vec3 vLP; uniform sampler2DArray uTex; uniform sampler2D uNoise; uniform float uNight; uniform float uFar;
      const float LA[10] = float[10](${lay.map(v => v + ".").join(",")}); const vec3 TI[10] = vec3[10](${tint.map(t => `vec3(${t.map(f).join(",")})`).join(",")});`).replace("#include <map_fragment>", `
      float s = vG.x, u = vG.y, d = abs(u), S = s * ${ARC.toFixed(4)}; vec2 q = vec2(S, u); float n = texture2D(uNoise, q * .021).r, n2 = texture2D(uNoise, q * .11).g, n3 = texture2D(uNoise, q * .37).b, rs = s + (n - .5) * .5 + (n2 - .5) * .12;
      int i = int(mod(floor(rs + .5), 10.)); float fr = rs - floor(rs + .5), w = smoothstep(.40, .5, abs(fr)) * .5; int j = int(mod(float(i) + (fr > 0. ? 1. : 9.), 10.));
      vec3 a = texture(uTex, vec3(q * .16, LA[i])).rgb * TI[i], b = texture(uTex, vec3(q * .16, LA[j])).rgb * TI[j], alb = mix(a, b, w); alb *= .82 + n * .24 + n2 * .16;
      float wet = 1. - smoothstep(${(SEA + .1).toFixed(2)}, ${(SEA + 1.1).toFixed(2)}, vG.z + (n2 - .5) * .6); vec3 sand = texture(uTex, vec3(q * .16, 21.)).rgb * vec3(1., .93, .8); alb = mix(alb, sand, wet); alb *= mix(1., .72, 1. - smoothstep(${(SEA - .3).toFixed(2)}, ${(SEA + .35).toFixed(2)}, vG.z));
      float e = d + (n2 - .5) * 1.1 + (n3 - .5) * .5, sh = smoothstep(5.4, 4.1, e); alb = mix(alb, texture(uTex, vec3(q * .2, 23.)).rgb * mix(vec3(1.05, .98, .86), TI[i], .45), sh * .85);
      float rd = smoothstep(3.42, 3.36, d + (n3 - .5) * .1); vec3 tar = vec3(.055, .066, .088) * (.8 + n3 * .55 + n * .3); float ln = max(smoothstep(.115, .085, d) * step(fract(S / 4.4), .52), smoothstep(.10, .07, abs(d - 3.02))) * smoothstep(.12, .42, n3 + .25); tar = mix(tar, vec3(.86, .84, .76), ln * .92); tar = mix(tar, alb, smoothstep(.66, .84, n2) * .07);
      alb = mix(alb, tar, rd); diffuseColor.rgb = alb;`).replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += LA[i] > 21.5 && LA[i] < 22.5 ? alb * (1. - rd) * uNight * .22 : vec3(0.);");
  }; m.customProgramCacheKey = () => "ride-ground"; return m;
}
function seaMat() {
  return new THREE.ShaderMaterial({ transparent: true, uniforms: { ...U, uSky: { value: new THREE.Color("#8fd0ea") }, uSunD: { value: new V3(0, 1, 0) }, uLit: { value: 1 } }, vertexShader: "attribute float aD; varying float vD; varying vec3 vP; varying vec3 vW; varying vec3 vN; void main(){ vD = aD; vP = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }",
    fragmentShader: `uniform float uTime; uniform sampler2D uNoise; uniform vec3 uSky; uniform vec3 uSunV; uniform vec3 uSunD; uniform float uLit; varying float vD; varying vec3 vP; varying vec3 vW; varying vec3 vN;
      void main(){ vec2 q = abs(vP.x) > 46. ? vP.yz : vec2(vP.x, atan(vP.z, vP.y) * ${R}.); vec3 n1 = texture2D(uNoise, q * .035 + uTime * vec2(.006, .004)).rgb, n2 = texture2D(uNoise, q * .09 - uTime * vec2(.009, .003)).rgb; vec3 N = normalize(vN + vec3(n1.r - .5, 0., n1.g - .5) * .24 + vec3(n2.g - .5, 0., n2.r - .5) * .2), V = normalize(cameraPosition - vW);
        float d = max(vD, 0.), fr = pow(1. - max(dot(N, V), 0.), 4.); vec3 c = mix(vec3(.20, .78, .74), vec3(.02, .23, .42), smoothstep(.2, 3., d + (n1.r - .5) * .8)) * (uSky * .55 + uSunV * .22 * uLit); c = mix(c, uSky, fr * .6 + .1); c += uSunV * uLit * (pow(max(dot(reflect(-uSunD, N), V), 0.), 90.) * 1.1);
        float ed = d + sin(uTime * .9 + q.x * .3 + q.y * .22) * .10 + (n2.r - .5) * .5, fo = smoothstep(.36, .16, ed) + smoothstep(.10, .0, abs(ed - .72)) * .45 * smoothstep(.4, .6, n2.g); c = mix(c, vec3(1.) * (uSky * .4 + uSunV * .24 * uLit), clamp(fo, 0., 1.) * .85); gl_FragColor = vec4(c, clamp(smoothstep(-.02, .5, d) * .35 + .6 + fo, 0., 1.) * smoothstep(-.06, .02, vD));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
}

/* ---------- building ---------- */
export async function buildPlanet({ low = false, tall = false, onP, pause }) {
  const [pk, tex, fol] = await Promise.all([loadPack(BASE + "ride.pack", onP), sheet(BASE + "tex.webp", 4, 24, 256), image(BASE + "foliage.webp")]); const at = new THREE.Texture(fol); at.colorSpace = THREE.SRGBColorSpace; at.premultiplyAlpha = false; at.anisotropy = 2; at.needsUpdate = true; U.uTex.value = tex; U.uAtlas.value = at; U.uNoise.value = makeNoise(256);
  const g = new THREE.Group(), SEC = 20, bins = Array.from({ length: SEC }, () => ({ solid: [], leaf: [], tuft: [] })), M = { solid: solidMat(), leaf: leafMat(), ground: groundMat(), sea: seaMat() }, depth = leafDepth(), rnd = rng(2027), rr = (a, b) => a + rnd() * (b - a), rp = l => l[Math.floor(rnd() * l.length)], taken = [];
  const secOf = a => ((Math.floor(a / TAU * SEC) % SEC) + SEC) % SEC, regAt = a => REG[((Math.round(a / SLOT) % SLOTS) + SLOTS) % SLOTS];
  /* put a model on the ball. a = longitude, u = distance from the middle of the road (left = positive) */
  const put = (n, a, u, o = {}) => {
    const x = (o.abs ? 0 : roadX(a)) + u, h = o.h ?? height(a, x) - (o.sink || 0), m = frame(a, x, h, o.ry || 0, o.s || 1, new THREE.Matrix4(), o.tilt), t = o.tint ? byte(o.tint) : [1, 1, 1], cov = o.cov || (REG.indexOf(regAt(a)) === 8 ? [LAY.snow, .95] : null), B = bins[secOf(a)];
    for (const [k, to] of [[n, "solid"], [n.endsWith(".leaf") ? n : n + ".leaf", "leaf"]]) if (pk[k] && (to === "leaf" || !n.endsWith(".leaf"))) B[o.tuft ? "tuft" : to].push({ g: pk[k], m, t: to === "leaf" ? o.leaf ? byte(o.leaf) : [1, 1, 1] : t, cov: cov ? [cov[0], cov[1]] : [0, 0], s: o.s || 1, glow: o.glow || 0, snow: o.snow ?? (cov?.[0] === LAY.snow ? 1 : 0) }); if (n.endsWith(".leaf") && !pk[n]) throw new Error(n);
    if (o.keep) taken.push([a * R, x, o.keep]); return m;
  };
  const free = (a, x, r) => { for (const [s, y, q] of taken) { let d = Math.abs(a * R - s); d = Math.min(d, TAU * R - d); if (Math.hypot(d, x - y) < r + q) return false; } return true; };
  const S = (slot, ds = 0) => slot * SLOT + ds / R;      // longitude: slot number plus metres

  /* ----- the billboards: slots 1 to 8, on the right ----- */
  const boards = []; for (let k = 1; k <= 8; k++) {
    const a = S(k, tall ? 15 : 11.5), u = tall ? -9.3 : -10.2, s = tall ? 1.62 : 2.12, x = roadX(a) + u, h = Math.max(height(a, x), -.2) - .5, m = new THREE.Matrix4(), at = new V3().setFromMatrixPosition(frame(a, x, h)), eye = new V3().setFromMatrixPosition(frame(S(k, tall ? -15 : -8.6), roadX(S(k)) + (tall ? 3 : 1), tall ? 5 : 3.4)), up = dirOf(S(k, 3), roadX(S(k)) * .8).clone(), Z = eye.sub(at); Z.addScaledVector(up, -Z.dot(up)).normalize(); const X = new V3().crossVectors(up, Z), B = bins[secOf(a)];
    m.makeBasis(X.multiplyScalar(s), up.clone().multiplyScalar(s), Z.multiplyScalar(s)).setPosition(at); for (const [n, to] of [["frame", "solid"], ["frame.leaf", "leaf"]]) if (pk[n]) B[to].push({ g: pk[n], m, t: [1, 1, 1], cov: k === 8 ? [LAY.snow, .95] : [0, 0], s, glow: 0, snow: 0 }); boards.push({ k, a, u, m, w: 4.82 * s, s }); taken.push([a * R, x, 6.5]); for (let q = 1; q < 6; q++) taken.push([a * R - q * 4, x + q * 1.1, 6]);
  }
  /* ----- landmarks and little scenes ----- */
  put("hq", S(0, 21), -14.5, { ry: Math.PI + .75, keep: 9 }); put("lantern", S(0, 9), -5.2, { ry: .2, keep: 2 }); put("lantern", S(0, 17), 5.2, { ry: Math.PI, keep: 2 }); put("planter", S(0, 11.5), -5.6, { ry: 1.4, keep: 1.5 }); put("bench", S(0, 15), 6, { ry: -Math.PI / 2, keep: 2 });
  put("stall", S(.62), 8.4, { ry: -2.1, keep: 5 });
  put("pier", S(1, 22), 13, { ry: -Math.PI / 2, h: -.75, keep: 7 }); put("sailboat", S(1, -3), 27, { ry: .7, h: SEA - .35, keep: 6, s: 1.15 }); put("sailboat", S(1, 18), 34, { ry: 2.4, h: SEA - .35, keep: 6 }); put("rowboat", S(1, 9), 19, { ry: 1.2, h: SEA - .1, keep: 4 }); put("barrel", S(1, 5), 6.6, { keep: 1 }); put("crate", S(1, 6.4), 7, { ry: .5, keep: 1 });
  put("shrine", S(2, 14), 9.5, { ry: 2.2, keep: 5 }); put("arch_rock", S(2, 24), 15, { ry: .5, keep: 9, cov: [LAY.moss, .8] });
  put("windmill", S(3, 13), 13.5, { ry: -2.3, keep: 6 }); for (const [d, u] of [[4, 9], [6.4, 11], [2.6, 12.4], [16, -12]]) put("hay", S(3, d), u, { ry: d, keep: 1.4 });
  put("mesa1", S(4, 20), 30, { ry: 1, keep: 12 }); put("mesa2", S(4, 9), -32, { ry: 2, keep: 9 }); put("mesa2", S(4, -12), 24, { ry: 4, keep: 8, s: .9 }); put("arch_sand", S(4, 34), 22, { ry: 2.5, keep: 9 }); put("ruin1", S(4, 6), 8.4, { keep: 2, cov: [LAY.sand, .5] }); put("ruin2", S(4, 9.5), 9.2, { ry: 1, keep: 2, cov: [LAY.sand, .5] }); put("ruin1", S(4, 14), 8, { keep: 2, s: 1.1, cov: [LAY.sand, .5] });
  put("campfire", S(5, 5), 8.5, { keep: 2 }); put("bench", S(5, 7.6), 9.6, { ry: 2.6, keep: 2 }); for (const [d, u] of [[2, 7.4], [3.4, 6.8], [12, 7], [13, 8.4], [15, -7]]) put("pumpkin", S(5, d), u, { ry: d * 2, s: rr(.7, 1.1), keep: 1 });
  put("arcade", S(6, 7), 7.4, { ry: -Math.PI / 2 - .7, keep: 2, tint: "#ff8fb0" }); put("arcade", S(6, 9.6), 7.7, { ry: -Math.PI / 2 - .7, keep: 2, tint: "#8fd8ff" }); put("tower", S(7, 22), -20, { ry: 1, keep: 7 });
  put("snowman", S(8, 6), 7.6, { ry: -2.4, keep: 2 }); put("lantern_stone", S(8, 10), 6.4, { keep: 1.4 }); put("pavilion", S(8, 21), 15, { ry: 1, keep: 7 }); put("crag1", S(8, 12), 30, { ry: 2, keep: 8, s: 1.2 }); put("crag2", S(8, 28), -26, { ry: 1, keep: 8, s: 1.2 }); put("crag2", S(8, -6), -30, { keep: 8, s: 1.3 });
  put("em_trophy", S(9, 25), -7.4, { ry: Math.PI + .5, keep: 3, s: 1.4 }); put("lantern", S(9, 14), -5.2, { ry: 0, keep: 2 }); put("lantern", S(9, 14), 5.2, { ry: Math.PI, keep: 2 });
  for (const k of [1, 3, 5, 8]) for (const d of [19, 27]) put("lantern", S(k, d), k % 2 ? 5.2 : -5.2, { ry: k % 2 ? Math.PI : 0, keep: 2 }); for (const k of [2.5, 3.4, 4.6, 5.45]) for (let i = 0; i < 4; i++) put("fence", S(k, i * 3.5), 5.6 + i * .1, { ry: Math.PI / 2, keep: 1.2 });
  onP?.(1); await pause?.();
  /* ----- plants: [model, how many, nearest, farthest, smallest, largest, options] ----- */
  const T = low ? .62 : 1, tree = (l, n, a = 9, b = 52, s0 = .75, s1 = 1.15, o) => [l, Math.round(n * T), a, b, s0, s1, { r: 2.6, ...o }], small = (l, n, a = 5.6, b = 24, s0 = .8, s1 = 1.3, o) => [l, Math.round(n * T), a, b, s0, s1, { r: .7, ...o }], fl = (l, n) => [l.map(q => "fl_" + q + ".leaf"), Math.round(n * T), 4.7, 19, .75, 1.15, { r: .1, tuft: 1 }];
  const PLANTS = {
    spring: [tree(["cherry1_1", "cherry2_1", "cherry3_1"], 15), tree(["oak1_1", "birch1_1"], 7, 18), small(["bush1.leaf", "bush_pink.leaf", "bush2.leaf"], 12), small(["rock1", "rock3", "pebble"], 8, 5.4, 30, .6, 1.2, { cov: [LAY.moss, .6] }), fl(["daisy", "poppy", "tulip", "cosmos"], 130)],
    lagoon: [tree(["palm1_1", "palm2_1"], 19, 6.6, 40, .8, 1.1, { r: 2 }), small(["tropic1", "fern1.leaf"], 12), small(["rock2", "sandrock1", "pebble"], 9, 5.4, 26, .6, 1.2), fl(["cosmos"], 30)],
    falls: [tree(["oak1_1", "oak2_1", "oak3_1", "willow1_1"], 20), tree(["pine1_1", "pine2_1"], 12, 11), small(["fern1.leaf", "fern3.leaf", "bush2.leaf"], 34), small(["rock1", "rock2", "boulder1"], 9, 6.4, 30, .6, 1.1, { cov: [LAY.moss, .95] }), fl(["bluebell", "lavender"], 80)],
    meadow: [tree(["cherry2_1", "cherry3_1", "birch1_1", "oak2_1"], 13, 13), small(["bush1.leaf", "bush_pink.leaf"], 10), fl(["daisy", "poppy", "buttercup", "lavender", "tulip"], 230), small(["rock3", "pebble"], 5)],
    desert: [small(["cactus1", "cactus2", "cactus3"], 17, 6.4, 40, .8, 1.35, { r: 1.6 }), small(["sandrock1", "sandrock2"], 9, 7, 42, .7, 1.4, { r: 2 }), small(["bush_dry.leaf"], 16), tree(["palm2_1"], 4, 12)],
    maple: [tree(["maple1_1", "maple2_1"], 27, 8), tree(["birch1_1"], 5, 14, 52, .75, 1.1, { leaf: "#ffd27a" }), small(["bush_maple.leaf"], 16), small(["rock1", "rock2"], 7, 5.6, 26, .6, 1.1, { cov: [LAY.autumn, .5] }), fl(["buttercup"], 40)],
    glow: [tree(["glowtree1", "glowtree2", "glowtree3"], 10, 10, 52, .6, .9), small(["glow1", "glow2"], 14, 6, 30, .7, 1.4, { r: 1.2 }), small(["crystal1", "crystal2"], 9, 6.4, 34, .7, 1.3), small(["bush_glow.leaf"], 14, 5.6, 24, .8, 1.3, { glow: .5 }), [["fl_glowbell.leaf"], Math.round(80 * T), 4.7, 19, .75, 1.15, { r: .1, tuft: 1, glow: .7 }]],
    frost: [tree(["snowpine1_1", "snowpine2_1"], 29, 8.5), small(["icerock1", "icecrystal", "rock2"], 12, 6, 34, .7, 1.4), small(["bush_snow.leaf"], 12)]
  };
  for (let k = 0; k < SLOTS; k++) {
    for (const [list, n, a0, a1, s0, s1, o] of PLANTS[REG[k].id]) for (let i = 0; i < n; i++) for (let t = 0; t < 9; t++) {
      const a = S(k + rr(-.5, .5)), sd = rnd() < .5 ? -1 : 1, u = sd * mix(a0, a1, Math.pow(rnd(), 1.5)), x = roadX(a) + u, h = height(a, x), n1 = rp(list); if (h < (o.wade ? -9 : SEA + .45) || !free(a, x, o.r)) continue;
      put(n1, a, u, { ry: rnd() * TAU, s: rr(s0, s1), sink: o.r > 1 ? .15 : .04, keep: o.r > .5 ? o.r * .72 : 0, ...o, r: 0 }); break;
    }
    /* tufts of grass along the road */
    const c = byte(REG[k].tuft), D = { desert: .10, frost: .10, lagoon: .16, glow: .42 }[REG[k].id] ?? 1, N = Math.round((low ? 420 : 1150) * D);
    for (let i = 0; i < N; i++) { const a = S(k + rr(-.5, .5)), sd = rnd() < .5 ? -1 : 1, u = sd * (4.3 + Math.pow(rnd(), 1.7) * 17), x = roadX(a) + u, h = height(a, x); if (h < SEA + .7) continue; const v = rr(.8, 1.12), hx = "#" + c.map(q => Math.round(clamp(q * v, 0, 1) * 255).toString(16).padStart(2, "0")).join(""); put(REG[k].id === "desert" ? "wheat1.leaf" : "grassA.leaf", a, u, { ry: rnd() * TAU, s: rr(.55, 1.05) * (Math.abs(u) < 5.4 ? .7 : 1), leaf: hx, tuft: 1, snow: REG[k].id === "frost" ? 1.1 : 0, glow: REG[k].id === "glow" ? .22 : 0 }); }
    await pause?.();
  }
  /* ----- floating islands ----- */
  for (const [s, u, h, n, z] of [[.35, 30, 17, "island2", .8], [.9, -34, 15, "island4", 1.1], [2.1, -33, 21, "island2", .9], [2.9, 32, 19, "island4", 1.2], [3.6, -26, 22, "island4", 1], [5.3, 33, 22, "island2", .8], [6.4, 27, 17, "island4", 1.2], [7.3, 34, 21, "island2", .9], [8.7, 30, 20, "island4", 1.2], [9.5, -30, 19, "island2", .8]]) put(n, S(s), u, { h, ry: s * 3, s: z, cov: REG[Math.round(s) % 10].id === "frost" ? [LAY.snow, .9] : [LAY.grass, .9] });
  /* ----- melt everything into a few meshes per sector ----- */
  const nm = new THREE.Matrix3(), secs = [];
  const melt = list => {
    let n = 0, m = 0; for (const { g } of list) { n += g.attributes.position.count; m += g.index.count; } if (!n) return null; const P = new Float32Array(n * 3), N = new Int8Array(n * 4), W = new Float32Array(n * 2), T = new Uint8Array(n * 4), A = new Uint8Array(n * 4), C = new Uint8Array(n * 4), I = n > 65535 ? new Uint32Array(m) : new Uint16Array(m); let b = 0, q = 0;
    for (const o of list) {
      const { g } = o, p = g.attributes.position.array, nn = g.attributes.normal.array, uv = g.attributes.uv.array, ti = g.attributes.aTint.array, ma = g.attributes.aMat.array, ix = g.index.array, c = g.attributes.position.count, e = o.m.elements, leaf = g.name.endsWith(".leaf"), rock = g.userData.rock && !leaf ? 255 : 0;
      for (let i = 0; i < c; i++) {
        const x = p[i * 3], y = p[i * 3 + 1], z = p[i * 3 + 2], j = b + i; P[j * 3] = e[0] * x + e[4] * y + e[8] * z + e[12]; P[j * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; P[j * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
        const a = nn[i * 4], d = nn[i * 4 + 1], f = nn[i * 4 + 2], s = 1 / o.s; N[j * 4] = (e[0] * a + e[4] * d + e[8] * f) * s; N[j * 4 + 1] = (e[1] * a + e[5] * d + e[9] * f) * s; N[j * 4 + 2] = (e[2] * a + e[6] * d + e[10] * f) * s;
        W[j * 2] = uv[i * 2]; W[j * 2 + 1] = uv[i * 2 + 1]; for (let k = 0; k < 3; k++) T[j * 4 + k] = ti[i * 4 + k] * o.t[k]; T[j * 4 + 3] = ti[i * 4 + 3]; A[j * 4] = ma[i * 4]; A[j * 4 + 1] = ma[i * 4 + 1]; A[j * 4 + 2] = leaf ? Math.min(255, ma[i * 4 + 2] * o.s * .5) : ma[i * 4 + 2]; A[j * 4 + 3] = Math.min(255, ma[i * 4 + 3] * o.s); C[j * 4] = o.cov[0]; C[j * 4 + 1] = o.cov[1] * 255; C[j * 4 + 2] = leaf ? o.glow * 255 : rock; C[j * 4 + 3] = leaf ? Math.min(255, o.snow * 255) : 0;
      }
      for (let i = 0; i < ix.length; i++) I[q + i] = ix[i] + b; b += c; q += ix.length;
    }
    const G = new THREE.BufferGeometry(), S = (k, a, s, z) => G.setAttribute(k, new THREE.BufferAttribute(a, s, z)); S("position", P, 3); S("normal", N, 4, true); S("uv", W, 2); S("aTint", T, 4, true); S("aMat", A, 4, true); S("aCov", C, 4, true); G.setIndex(new THREE.BufferAttribute(I, 1)); G.computeBoundingSphere(); G.boundingSphere.radius += 3; return G;
  };
  for (let i = 0; i < SEC; i++) { const o = new THREE.Group(), B = bins[i], z = { g: o, a: (i + .5) / SEC * TAU, cast: [], tuft: null }; for (const k of ["solid", "leaf", "tuft"]) { const q = melt(B[k]); if (!q) continue; const m = new THREE.Mesh(q, k === "solid" ? M.solid : M.leaf); m.receiveShadow = true; if (k !== "tuft") { m.castShadow = true; if (k === "leaf") m.customDepthMaterial = depth; z.cast.push(m); } else z.tuft = m; o.add(m); } g.add(o); secs.push(z); if (i % 4 === 3) await pause?.(); }

  /* ----- ground and sea ----- */
  const side = [0, 1.3, 2.6, 3.4, 4.3, 5.4, 6.8, 8.4, 10.3, 12.6, 15.2, 18.2, 21.6, 25.4, 29.6, 34.2, 39.2, 44.6, 50.4, 56.6, 63.2, 70.2, 77.6, 85.4, 92], cols = [...side.slice(1).reverse().map(v => -v), ...side], NC = cols.length, NT = 20 * (low ? 18 : 24), Hh = new Float32Array((NT + 1) * NC), P = new Float32Array((NT + 1) * NC * 3), Gd = new Float32Array((NT + 1) * NC * 4), d = new V3();
  const xOf = (a, u) => clamp(roadX(a) * (1 - sst(18, 62, Math.abs(u))) + u, -96, 96);
  for (let i = 0; i <= NT; i++) { const a = i / NT * TAU; for (let j = 0; j < NC; j++) { const k = i * NC + j, x = xOf(a, cols[j]), h = height(a, x); Hh[k] = h; dirOf(a, x, d).multiplyScalar(R + h).toArray(P, k * 3); Gd[k * 4] = i / NT * SLOTS; Gd[k * 4 + 1] = x - roadX(a); Gd[k * 4 + 2] = h; } } await pause?.();
  const nor = (pos, w) => { const N = new Float32Array(pos.length), a = new V3(), b = new V3(), c = new V3(), g3 = (i, j, o) => o.fromArray(pos, (((i + NT) % NT) * NC + clamp(j, 0, NC - 1)) * 3); for (let i = 0; i <= NT; i++) for (let j = 0; j < NC; j++) { g3(i + 1, j, a); g3(i - 1, j, b); a.sub(b); g3(i, j + 1, b); g3(i, j - 1, c); b.sub(c); a.cross(b).normalize(); c.fromArray(pos, (i * NC + j) * 3); if (a.dot(c) < 0) a.negate(); a.toArray(N, (i * NC + j) * 3); } return N; };
  const N = nor(P), seaP = new Float32Array(P.length), seaN = new Float32Array(P.length), seaD = new Float32Array(Hh.length); for (let k = 0; k < Hh.length; k++) { d.fromArray(P, k * 3).normalize(); d.toArray(seaN, k * 3); d.multiplyScalar(R + SEA).toArray(seaP, k * 3); seaD[k] = SEA - Hh[k]; }
  const slice = (i0, i1, attrs, keep) => { const n = i1 - i0 + 1, G = new THREE.BufferGeometry(), I = []; for (const [k, a, s] of attrs) G.setAttribute(k, new THREE.BufferAttribute(a.slice(i0 * NC * s, (i1 + 1) * NC * s), s)); for (let i = 0; i < n - 1; i++) for (let j = 0; j < NC - 1; j++) { const a = i * NC + j, b = a + NC; if (keep && !keep((i0 + i) * NC + j)) continue; I.push(a, b, a + 1, b, b + 1, a + 1); } if (!I.length) return null; G.setIndex(I); G.computeBoundingSphere(); return G; };
  const per = NT / SEC; for (let i = 0; i < SEC; i++) {
    const G = slice(i * per, (i + 1) * per, [["position", P, 3], ["normal", N, 3], ["aG", Gd, 4]]), m = new THREE.Mesh(G, M.ground); m.receiveShadow = true; secs[i].g.add(m);
    const W = slice(i * per, (i + 1) * per, [["position", seaP, 3], ["normal", seaN, 3], ["aD", seaD, 1]], k => seaD[k] > -.2 || seaD[k + 1] > -.2 || seaD[k + NC] > -.2 || seaD[k + NC + 1] > -.2); if (W) { const w = new THREE.Mesh(W, M.sea); w.renderOrder = 1; secs[i].g.add(w); }
  }
  for (const s of [-1, 1]) { const c = new THREE.Mesh(new THREE.CircleGeometry(12, 40), new THREE.MeshBasicMaterial({ color: "#0d4a72" })); c.position.x = s * (R - 2.6); c.rotation.y = s * Math.PI / 2; g.add(c); }

  /* ----- toy clouds ----- */
  const puff = new THREE.IcosahedronGeometry(1, 3), cl = [], cg = new THREE.Group(); { const L = []; for (let i = 0; i < 26; i++) { const a = rnd() * TAU, x = (rnd() < .5 ? -1 : 1) * rr(6, 40), h = rr(18, 27), s = rr(1.5, 2.7), m = frame(a, x, h, rr(-.5, .5), s); for (let k = 0; k < 6; k++) { const q = new THREE.Matrix4().makeTranslation((k - 2.5) * 1.12, [0, .22, .5, .34, .12, -.02][k], Math.cos(k * 3.1) * .4), z = [.66, 1, 1.32, 1.16, .92, .6][k]; q.scale(new V3(z * 1.15, z * .74, z)); L.push(m.clone().multiply(q)); } } const im = new THREE.InstancedMesh(puff, new THREE.MeshLambertMaterial({ color: "#fff", emissive: "#fff", emissiveIntensity: .18 }), L.length); L.forEach((m, i) => im.setMatrixAt(i, m)); im.frustumCulled = false; cg.add(im); cl.push(im); } g.add(cg);
  return { g, pk, M, secs, boards, clouds: cg, cloudMat: cl[0].material, S, at, put,
    /* show only what can be seen from longitude a; wide = everything (seen from far away) */
    cull(a, wide, eye = 0, shade = .34) { const E = Math.atan2(Math.sin(eye), Math.cos(eye)) + a; for (const s of secs) { let d = s.a - a; d = Math.atan2(Math.sin(d), Math.cos(d)); let e = s.a - E; e = Math.abs(Math.atan2(Math.sin(e), Math.cos(e))); s.g.visible = wide ? e < 1.62 || d > -.52 && d < 1.12 : d > -.52 && d < 1.12; const c = !wide && d > -shade * .9 && d < shade * 1.6; for (const m of s.cast) m.castShadow = c; if (s.tuft) s.tuft.visible = !wide && d < .8; } } };
}
