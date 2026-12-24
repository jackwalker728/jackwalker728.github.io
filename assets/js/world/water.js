/* Water. All of it lies at y = 0, so a single mirrored picture of the world serves the falls pool, the river, every lake and the sea.
   A flow map pushes ripples and foam along the current. Waterfalls are ribbons fitted to the cliff, with mist and spray at the foot. */
import { THREE, U, FOG, SHAD, LAYER, ATLAS, clamp, lerp, sstep, TAU, rng } from "./core.js";
import { MAPS_GLSL } from "./terrain.js";
import { HS, HN } from "./land.js";
import { LAY } from "./field.js";

const fogU = () => ({ fogColor: { value: new THREE.Color() }, fogNear: { value: 1 }, fogFar: { value: 1000 }, uFogA: { value: FOG.a }, uFogB: { value: FOG.b }, uFogC: { value: FOG.c } });
/* a ShaderMaterial that shares our fog, shadows and light uniforms */
export function shaderMat(o) {
  const m = new THREE.ShaderMaterial({ ...o, fog: true, lights: !!o.lights, uniforms: { ...THREE.UniformsUtils.merge([o.lights ? THREE.UniformsLib.lights : {}]), ...fogU(), uSh: { value: SHAD }, ...o.uniforms } });
  for (const k in U) m.uniforms[k] = U[k]; return m;
}

/* tileable wave normals: xy slope, z height, w foam pattern */
function waveTex() {
  const S = 256, R = rng(31), H = new Float32Array(S * S), W = []; for (let i = 0; i < 34; i++) { const fx = Math.round((R() - .5) * 22), fy = Math.round((R() - .5) * 22), f = Math.hypot(fx, fy); if (f < 2) continue; W.push([fx, fy, R() * TAU, 1 / f ** 1.05]); }
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { let h = 0; for (const [a, b, p, k] of W) { const s = Math.sin((a * x + b * y) / S * TAU + p); h += (1 - Math.abs(s)) * k * .7 + s * k * .5; } H[y * S + x] = h; }
  const P = Array.from({ length: 90 }, () => [R(), R()]), d = new Uint8Array(S * S * 4); let lo = 1e9, hi = -1e9; for (const v of H) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const o = (y * S + x) * 4, g = (i, j) => H[((y + j + S) % S) * S + (x + i + S) % S]; let a = 9, b = 9; for (const [px, py] of P) { let dx = Math.abs(px - x / S), dy = Math.abs(py - y / S); if (dx > .5) dx = 1 - dx; if (dy > .5) dy = 1 - dy; const q = dx * dx + dy * dy; if (q < a) { b = a; a = q; } else if (q < b) b = q; } const e = Math.sqrt(b) - Math.sqrt(a); d[o] = clamp((g(-1, 0) - g(1, 0)) * .9 + .5, 0, 1) * 255; d[o + 1] = clamp((g(0, -1) - g(0, 1)) * .9 + .5, 0, 1) * 255; d[o + 2] = (H[y * S + x] - lo) / (hi - lo) * 255; d[o + 3] = clamp(1 - e * 34, 0, 1) * 255; }
  const t = new THREE.DataTexture(d, S, S, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

/* ---------- planar reflection ---------- */
export function makeMirror(T, renderer, scene) {
  if (!T.refl) return { rt: null, mat: new THREE.Matrix4(), render() { }, resize() { } };
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 0 }), cam = new THREE.PerspectiveCamera(), mat = new THREE.Matrix4(), pl = new THREE.Plane(), cp = new THREE.Vector4(), q = new THREE.Vector4(), p = new THREE.Vector3(), d = new THREE.Vector3(), up = new THREE.Vector3(); cam.layers.set(LAY.mirror);
  return { rt, mat, resize(w, h) { rt.setSize(Math.max(64, Math.round(w * T.refl)), Math.max(64, Math.round(h * T.refl))); }, render(main) {
    main.updateMatrixWorld(); p.setFromMatrixPosition(main.matrixWorld); if (p.y < .05) return; d.set(0, 0, -1).transformDirection(main.matrixWorld); up.set(0, 1, 0).transformDirection(main.matrixWorld);
    cam.position.set(p.x, -p.y, p.z); cam.up.set(-up.x, up.y, -up.z).normalize(); cam.up.set(up.x, -up.y, up.z).negate(); cam.lookAt(p.x + d.x, -p.y - d.y, p.z + d.z); cam.near = main.near; cam.far = main.far; cam.projectionMatrix.copy(main.projectionMatrix); cam.updateMatrixWorld();
    mat.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
    // slanted near plane: nothing below the surface shows up in the mirror
    pl.set(p.set(0, 1, 0), .06).applyMatrix4(cam.matrixWorldInverse); cp.set(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant); const e = cam.projectionMatrix.elements; q.x = (Math.sign(cp.x) + e[8]) / e[0]; q.y = (Math.sign(cp.y) + e[9]) / e[5]; q.z = -1; q.w = (1 + e[10]) / e[14]; cp.multiplyScalar(2 / cp.dot(q)); e[2] = cp.x; e[6] = cp.y; e[10] = cp.z + 1; e[14] = cp.w; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    const fy = FOG.c.y, ez = U.uEye.value.z, au = renderer.shadowMap.autoUpdate; FOG.c.y = cam.position.y; U.uEye.value.z = 0; renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(rt); renderer.clear(); renderer.render(scene, cam); renderer.setRenderTarget(null); FOG.c.y = fy; U.uEye.value.z = ez; renderer.shadowMap.autoUpdate = au;
  } };
}

const LIGHT_PARS = `
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <fog_pars_fragment>
float sunShadow(){
  #if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
    DirectionalLightShadow s = directionalLightShadows[0]; return getShadow(directionalShadowMap[0], s.shadowMapSize, s.shadowBias, s.shadowRadius, vDirectionalShadowCoord[0]);
  #else
    return 1.;
  #endif
}`;
const LIT_VERT = `
#include <common>
#include <fog_pars_vertex>
#include <shadowmap_pars_vertex>`;

/* ---------- the surface ---------- */
export function makeWater(T, land, mirror, tint) {
  const wav = { value: waveTex() }, hasM = !!mirror.rt, group = new THREE.Group(); U.uWav = wav;
  const mat = shaderMat({
    lights: true, transparent: true, depthWrite: true, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uMir: { value: hasM ? mirror.rt.texture : null }, uMirM: { value: mirror.mat }, uTint: { value: tint } },
    defines: { ...(hasM ? { MIRROR: "" } : {}), SHADOW_LITE: "" },
    vertexShader: `${LIT_VERT}\nuniform mat4 uMirM; varying vec3 vWP; varying vec4 vMir;\nvoid main(){ vec3 transformed = position, objectNormal = vec3(0., 1., 0.); vec3 transformedNormal = normalMatrix * objectNormal; vec4 worldPosition = modelMatrix * vec4(position, 1.); vWP = worldPosition.xyz; vMir = uMirM * worldPosition; vec4 mvPosition = viewMatrix * worldPosition; gl_Position = projectionMatrix * mvPosition;\n#include <shadowmap_vertex>\n#include <fog_vertex>\n}`,
    fragmentShader: `precision highp sampler2DArray;\n${LIGHT_PARS}\n${MAPS_GLSL}
uniform sampler2D uWav; uniform sampler2D uNoise; uniform sampler2D uMir; uniform sampler2DArray uTexC; uniform sampler2DArray uTexN; uniform float uTime; uniform float uNight; uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uSkyCol; uniform vec3 uTint; varying vec3 vWP; varying vec4 vMir;
void main(){
  vec2 p = vWP.xz; vec3 V = normalize(cameraPosition - vWP); float dist = length(cameraPosition - vWP), inM = step(max(abs(p.x), abs(p.y)), 319.), dep = mix(6., max(0., -hgt(p)), inM); vec4 fl = texture2D(uFlow, regUv(p)); vec2 flow = (fl.xy * 2. - 1.) * step(.02, length(fl.xy * 2. - 1.)) * inM; float turb = fl.z * inM, ice = smoothstep(.4, .6, fl.w) * inM; float sea = max(1. - inM, texture2D(uRegA, regUv(p)).b);
  float t = uTime * .42, a0 = fract(t), a1 = fract(t + .5), w = abs(1. - 2. * a0); vec2 fv = flow * 2.6 + vec2(.13, .09); float sp = length(flow);
  vec2 u0 = p * .085, u1 = p * .23 + .37; vec4 A = texture2D(uWav, u0 - fv * a0 * .085), B = texture2D(uWav, u0 + .5 - fv * a1 * .085), C = texture2D(uWav, u1 - fv * a0 * .23), D = texture2D(uWav, u1 + .21 - fv * a1 * .23);
  vec4 big = mix(A, B, w), fin = mix(C, D, w); float calm = mix(.16, 1., clamp(sp * 1.6 + turb * 2., 0., 1.)); calm = mix(calm, .75, sea * .7); float fadeN = 1. / (1. + dist * .018);
  vec2 nxy = ((big.xy - .5) * 1.1 + (fin.xy - .5) * .8 * fadeN) * calm * .62; vec2 sw = vec2(sin(p.x * .21 + uTime * .9) + sin(p.y * .33 + uTime * .7), cos(p.y * .24 + uTime * .8)) * .012; vec3 N = normalize(vec3(nxy.x + sw.x, 1., nxy.y + sw.y));
  float sh = sunShadow(), fr = pow(1. - max(dot(N, V), 0.), 4.2) * .94 + .055; vec3 R = reflect(-V, N); R.y = abs(R.y);
  // body colour: clear at the edge, deeper teal with depth
  vec3 abso = exp(-dep * mix(vec3(1.15, .42, .36), vec3(.85, .26, .2), sea)); float al = 1. - dot(abso, vec3(.3, .4, .3)); vec3 light = uSunCol * max(uSun.y, .05) * mix(.35, 1., sh) + uSkyCol * .9; vec3 body = uTint * light * mix(vec3(.5, .95, .9), vec3(.35, 1.05, 1.1), sea) * (.55 + .5 * big.z) * .5;
  #ifdef MIRROR
    vec2 mu = vMir.xy / vMir.w; vec2 off = N.xz * vec2(.055, .1) * smoothstep(0., .5, dep + ice); vec3 refl = texture2D(uMir, clamp(mu + off, .002, .998)).rgb;
  #else
    vec3 refl = mix(uSkyCol * vec3(.17, .25, .2) + uSunCol * vec3(.025, .035, .02), mix(airColor(R), uSkyCol * .8, smoothstep(0., .7, R.y)), max(sea, smoothstep(.2, .62, R.y + (big.z - .5) * .5))) * mix(vec3(1.), vec3(.5, .74, .88), sea); fr *= .85;      // no mirror here: the banks' trees are only suggested
  #endif
  vec3 H = normalize(V + uSun); float gl = pow(max(dot(N, H), 0.), 620.) * 9. + pow(max(dot(N, H), 0.), 90.) * .22; vec3 spec = uSunCol * gl * sh * (1. - ice * .6);
  // foam: lace along the banks, streaks in the current, boiling at the falls
  float lace = mix(texture2D(uWav, p * .16 - fv * a0 * .16).a, texture2D(uWav, p * .16 + .4 - fv * a1 * .16).a, w), lace2 = mix(texture2D(uWav, p * .37 - fv * a0 * .37).a, texture2D(uWav, p * .37 + .7 - fv * a1 * .37).a, w), n = texture2D(uNoise, p * .06 + uTime * .01).r;
  float swash = sin(uTime * .9 + n * 5. + p.x * .05) * .5 + .5, edge = smoothstep(.34 + .24 * swash * sea, .02, dep) * inM, fo = edge * (.25 + lace * .9) * (.45 + .55 * sea + sp * .5); float nb = texture2D(uNoise, p * .11 - flow * uTime * .05).g; fo += smoothstep(.72, 1.15, lace2 * .55 + sp * .42 + nb * .5) * .34 * smoothstep(.25, .6, sp); fo += turb * (.35 + lace * .75 + lace2 * .5); fo = clamp(fo, 0., 1.) * (1. - ice);
  vec3 foamC = light * .8;
  vec3 col = body * al * (1. - fr) + refl * fr + spec; float alpha = 1. - (1. - al) * (1. - fr); col = mix(col, foamC, fo * .85); alpha = max(alpha, fo * .85);
  if (ice > .01) { vec3 ic = texture(uTexC, vec3(p * .16, ${LAYER.ice.toFixed(1)})).rgb, sn = texture(uTexC, vec3(p * .2, ${LAYER.snow.toFixed(1)})).rgb; float drift = smoothstep(.52, .7, texture2D(uNoise, p * .035).r * .7 + texture2D(uNoise, p * .15).g * .3); vec3 id = mix(ic, sn, drift) * light * .42; float f2 = mix(.1 + .75 * pow(1. - max(V.y, 0.), 3.), .06, drift); vec3 ir = refl; col = mix(col, mix(id, ir, f2) + uSunCol * pow(max(H.y, 0.), 260.) * .5 * sh, ice); alpha = mix(alpha, 1., ice); }
  gl_FragColor = vec4(col, alpha);
  { float af = 1. - exp(-pow(max(airDepth(vFogW), 0.), 1.25)); af = min(af, .985); gl_FragColor.rgb = mix(gl_FragColor.rgb, airColor(normalize(vFogW)) * alpha, af); }
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`
  });
  const H = land.H, C = 4, chunks = [];
  for (let cj = 0; cj < 5; cj++) for (let ci = 0; ci < 5; ci++) { const P = []; for (let j = cj * 128; j < cj * 128 + 128; j += C) for (let i = ci * 128; i < ci * 128 + 128; i += C) { let lo = 9; for (let b = 0; b <= C; b++) for (let a = 0; a <= C; a++) lo = Math.min(lo, H[Math.min(HN - 1, j + b) * HN + Math.min(HN - 1, i + a)]); if (lo > .1) continue; const x = i - HS, z = j - HS; P.push(x, 0, z, x, 0, z + C, x + C, 0, z, x + C, 0, z, x, 0, z + C, x + C, 0, z + C); }
    if (!P.length) continue; const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.computeBoundingSphere(); const m = new THREE.Mesh(g, mat); m.receiveShadow = true; m.matrixAutoUpdate = false; m.renderOrder = 2; group.add(m); chunks.push(m); }
  { const P = [], q = (x0, z0, x1, z1) => { const n = 5; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = lerp(x0, x1, i / n), b = lerp(x0, x1, (i + 1) / n), c = lerp(z0, z1, j / n), d = lerp(z0, z1, (j + 1) / n); P.push(a, 0, c, a, 0, d, b, 0, c, b, 0, c, a, 0, d, b, 0, d); } }, E = 1000; q(-E, -E, E, -HS); q(-E, HS, E, E); q(-E, -HS, -HS, HS); q(HS, -HS, E, HS); const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.receiveShadow = true; m.matrixAutoUpdate = false; m.renderOrder = 2; group.add(m); }
  const fr = new THREE.Frustum(), M = new THREE.Matrix4();
  return { group, mat, chunks, visible(cam) { fr.setFromProjectionMatrix(M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); return chunks.some(c => c.geometry.boundingSphere.center.distanceTo(cam.position) - c.geometry.boundingSphere.radius < 240 && fr.intersectsSphere(c.geometry.boundingSphere)); } };
}

/* ---------- waterfalls ---------- */
const fallMat = () => shaderMat({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uSoft: { value: 1 } },
  vertexShader: `#include <common>\n#include <fog_pars_vertex>\nattribute vec4 aF; uniform float uTime; varying vec2 vU; varying vec4 vF; varying vec3 vWP;\nvoid main(){ vU = uv; vF = aF; vec3 p = position; float fr = clamp(aF.x, 0., 1.); p.x += sin(uTime * 2.1 + position.y * .7 + aF.w * 7.) * .06 * fr; p.z += cos(uTime * 1.7 + position.y * .5 + aF.w * 4.) * .06 * fr; vec4 mvPosition = modelViewMatrix * vec4(p, 1.); vWP = (modelMatrix * vec4(p, 1.)).xyz; gl_Position = projectionMatrix * mvPosition;\n#include <fog_vertex>\n}`,
  fragmentShader: `#include <common>\n#include <fog_pars_fragment>\nuniform sampler2D uWav; uniform sampler2D uNoise; uniform float uTime; uniform vec3 uSunCol; uniform vec3 uSkyCol; uniform vec3 uSun; varying vec2 vU; varying vec4 vF; varying vec3 vWP;
void main(){ float v = vU.y, u = vU.x, sp = 1.; vec2 a = vec2(u * vF.z * .16 + vF.w, v * .055 - uTime * .62), b = vec2(u * vF.z * .37 + vF.w * 2., v * .1 - uTime * .95); float s1 = texture2D(uNoise, vec2(a.x * 2.2, a.y * .5)).r, s2 = texture2D(uNoise, vec2(b.x * 2.6, b.y * .45)).b, s3 = texture2D(uWav, vec2(b.x * 1.3, v * .05 - uTime * .7)).a;
  float st = s1 * .5 + s2 * .5, ed = smoothstep(0., .16, u) * smoothstep(1., .84, u), hole = smoothstep(.16, .5, st + ed * .35), fall = vF.x, al = hole * mix(.72, 1., st) * ed * vF.y; al = max(al, s3 * .5 * ed * vF.y * fall);
  vec3 light = uSunCol * (.35 + .5 * max(uSun.y, 0.)) + uSkyCol * .85; vec3 c = mix(vec3(.2, .56, .62), vec3(1.12), smoothstep(.3, .66, st + s3 * .2 + fall * .1)) * light * .74; gl_FragColor = vec4(c, al * .94);
  { float af = 1. - exp(-pow(max(airDepth(vFogW), 0.), 1.25)); gl_FragColor.rgb = mix(gl_FragColor.rgb, airColor(normalize(vFogW)), min(af, .985)); }
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`
});
/* path: [{x, y, z}], side: unit vector across. fade: share of the length at the end that dissolves */
function ribbon(path, side, w0, w1, seed, o = {}) {
  const P = [], UV = [], F = [], I = [], nx = 6; let len = 0; path.forEach((p, i) => { if (i) len += Math.hypot(p.x - path[i - 1].x, p.y - path[i - 1].y, p.z - path[i - 1].z); p.l = len; });
  path.forEach((p, i) => { const t = p.l / len, w = lerp(w0, w1, Math.pow(t, .8)), a = (o.top === false ? 1 : sstep(0, .02, t)) * (o.fade ? 1 - sstep(1 - o.fade, 1, t) : 1); for (let k = 0; k <= nx; k++) { const q = k / nx - .5, bul = (1 - 4 * q * q) * (o.bulge || .25); P.push(p.x + side.x * q * w + (o.fx || 0) * bul, p.y, p.z + side.z * q * w + (o.fz || 0) * bul); UV.push(k / nx, p.l); F.push(sstep(.05, .5, t), a * (o.a || 1), w, seed); } if (i) for (let k = 0; k < nx; k++) { const a0 = (i - 1) * (nx + 1) + k, b = a0 + 1, c = a0 + nx + 1, d = c + 1; I.push(a0, c, b, b, c, d); } });
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(UV, 2)); g.setAttribute("aF", new THREE.Float32BufferAttribute(F, 4)); g.setIndex(I); g.computeBoundingSphere(); return g;
}

export function makeFalls(T, land, cliffGeo, edgeOf) {
  const group = new THREE.Group(), mat = fallMat(), feet = [], add = (g, wp) => { const m = new THREE.Mesh(g, mat); m.renderOrder = 3; m.layers.enable(LAY.mirror); m.matrixAutoUpdate = false; group.add(m); return m; };
  /* follow the real cliff: at each height find how far the rock sticks out, water never moves back in */
  const pos = cliffGeo.attributes.position, wall = (ang, half) => { const s = Math.sin(ang), c = -Math.cos(ang), prof = new Float32Array(64).fill(1e9); let top = 0; for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i), r = x * s + z * c, q = x * -c + z * s; if (r < 4 || Math.abs(q) > half) continue; const k = Math.floor((y + 3) * 2); if (k >= 0 && k < 64) prof[k] = Math.min(prof[k], r); } for (let k = 0; k < 64; k++) if (prof[k] < 1e8) top = k; return { prof, top }; };
  const cliffFall = (ang, w0, w1, seed, o = {}) => {
    const { prof, top } = wall(ang, w0 * .45), s = Math.sin(ang), c = -Math.cos(ang), k1 = o.from ?? top, path = []; let r = 1e9; const lip = Math.min(...prof.slice(Math.max(0, k1 - 2), k1 + 1)); if (lip > 1e8) return;
    for (let k = 0; k < 5; k++) path.push({ r: lip + 2.6 - k * .52, y: k1 / 2 - 3 + .5 - k * k * .012 }); r = lip - .12; for (let k = k1; k >= 0; k--) { const y = k / 2 - 3; if (prof[k] < 1e8) r = Math.min(r, prof[k] - .3); r -= .012 * (k1 - k) * .12; if (y < -.1) break; path.push({ r, y: y + .25 }); } path.push({ r: r - .1, y: -.1 });
    // soften the corners
    for (let it = 0; it < 3; it++) for (let i = 1; i < path.length - 1; i++) path[i].r = Math.min(path[i].r, (path[i - 1].r + path[i + 1].r) / 2);
    const W = path.map(p => { const q = land.fromFalls(s * p.r, c * p.r); return { x: q.x, y: p.y, z: q.z }; }), a = land.fromFalls(-c, s), b = land.fromFalls(0, 0), side = { x: a.x - b.x, z: a.z - b.z }, e = land.fromFalls(-s, -c), out = { fx: e.x - b.x, fz: e.z - b.z };
    add(ribbon(W, side, w0, w1, seed, { ...out, bulge: .5 })); if (o.two !== false) add(ribbon(W.map(p => ({ x: p.x + out.fx * .5, y: p.y, z: p.z + out.fz * .5 })), side, w0 * .72, w1 * .8, seed + .37, { ...out, bulge: .7, a: .75 }));
    const f = W[W.length - 1]; feet.push({ x: f.x + out.fx * .8, z: f.z + out.fz * .8, y: 0, w: w1, big: o.big || .5, ox: out.fx, oz: out.fz });
  };
  cliffFall(0, 5.4, 7.6, .1, { big: 1 }); cliffFall(-.62, 1.5, 2.4, .5, { two: false, big: .35 }); cliffFall(.74, 1.2, 2.1, .8, { two: false, big: .3 }); cliffFall(-1.18, 1., 1.8, .3, { two: false, big: .25 });
  // floating islands
  for (const i of land.isles) {
    if (!i.fall) continue; let a, y1, ex, ez; const s = i.s; const R = { island1: 9, island2: 6, island3: 13 }[i.model]; if (typeof i.fall === "object") { a = Math.atan2(i.fall.z - i.z, i.fall.x - i.x); y1 = 0; } else { a = i.bob * 3; y1 = i.y - 24; }
    const rad = edgeOf(i, a) * s * 1.0; ex = Math.cos(a); ez = Math.sin(a); const x0 = i.x + ex * rad, z0 = i.z + ez * rad, path = [], n = 26, y0 = i.y + .1, dist = typeof i.fall === "object" ? Math.max(.6, Math.min(2.4, Math.hypot(i.fall.x - x0, i.fall.z - z0))) : 1.6; for (let k = 0; k < 4; k++) path.push({ x: x0 - ex * (1.8 - k * .5), y: y0 + .12 - k * .03, z: z0 - ez * (1.8 - k * .5) }); for (let k = 0; k <= n; k++) { const t = k / n; path.push({ x: x0 + ex * (.3 + dist * Math.sqrt(t)), y: lerp(y0 - .05, y1, t), z: z0 + ez * (.3 + dist * Math.sqrt(t)) }); }
    const side = { x: -ez, z: ex }, w = R * .16 * s; add(ribbon(path, side, w, w * 2.2, i.bob, { fade: y1 === 0 ? 0 : .72, fx: ex, fz: ez, bulge: .3 })); if (y1 === 0) { add(ribbon(path.map(p => ({ x: p.x + ex * .25, y: p.y, z: p.z + ez * .25 })), side, w * .6, w * 1.7, i.bob + .4, { fx: ex, fz: ez, bulge: .4, a: .7 })); const f = path[path.length - 1]; feet.push({ x: f.x, z: f.z, y: 0, w: w * 2, big: .4, ox: ex, oz: ez }); }
  }
  /* spots where a ledge sticks out: vines hang there */
  const ledges = []; { const R = rng(71); for (let i = 0; i < 70 && ledges.length < 34; i++) { const a = (R() - .5) * 3.9; if (Math.abs(a) < .22 || Math.abs(a + .62) < .1 || Math.abs(a - .74) < .1 || Math.abs(a + 1.18) < .08) continue; const { prof, top } = wall(a, .7), c = []; for (let k = 12; k <= top; k++) if (prof[k] < 1e8 && (k === top || prof[k + 1] - prof[k] > .35)) c.push(k); if (!c.length) continue; const k = c[Math.floor(R() * c.length)], q = land.fromFalls(Math.sin(a) * (prof[k] - .22), -Math.cos(a) * (prof[k] - .22)), e = land.fromFalls(0, 0), f = land.fromFalls(-Math.sin(a), Math.cos(a)); ledges.push({ x: q.x, y: k / 2 - 3 + .4, z: q.z, ry: Math.atan2(f.x - e.x, f.z - e.z), s: 1 + R() * .7, m: ['vine1', 'vine2', 'vine2', 'vine3'][Math.floor(R() * 4)] }); } }
  return { group, feet, mat, ledges };
}

/* ---------- mist, spray, rainbow ---------- */
const spriteVert = (body) => `#include <common>\n#include <fog_pars_vertex>\nattribute vec4 aA; attribute vec4 aB; uniform float uTime; uniform vec4 uWind; varying vec2 vU; varying float vA; varying float vK; varying vec3 vWP;\nvoid main(){ vec3 c; float size, rot = 0.; vA = 1.; vK = 0.; ${body} vec4 mvPosition = viewMatrix * vec4(c, 1.); float cs = cos(rot), sn = sin(rot); mvPosition.xy += mat2(cs, -sn, sn, cs) * position.xy * size; vU = position.xy + .5; vWP = c; gl_Position = projectionMatrix * mvPosition;\n#include <fog_vertex>\n}`;
export function makeSpray(T, feet) {
  const group = new THREE.Group(), R = rng(12), quad = g => { g.setAttribute("position", new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, -.5, .5, 0, .5, .5, 0], 3)); g.setIndex([0, 1, 2, 1, 3, 2]); return g; }, k = T.name === "low" ? .5 : 1;
  const inst = (n, fill, mat, order) => { const a = new Float32Array(n * 4), b = new Float32Array(n * 4); for (let i = 0; i < n; i++) fill(i, a, b, i * 4); const g = quad(new THREE.InstancedBufferGeometry()); g.setAttribute("aA", new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute("aB", new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = n; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.renderOrder = order; m.matrixAutoUpdate = false; group.add(m); return m; };
  const pick = () => { const S = feet.reduce((s, f) => s + f.big, 0); let q = R() * S; for (const f of feet) if ((q -= f.big) <= 0) return f; return feet[0]; };
  if (!feet.length) return { group };
  const mistM = shaderMat({ transparent: true, depthWrite: false, uniforms: {}, vertexShader: spriteVert(`float l = fract(uTime * aB.y + aB.x); c = aA.xyz + vec3(aB.z, 0., aB.w) * l * 5. + vec3(uWind.x, 0., uWind.y) * l * 1.6; c.y += l * aA.w * 1.5 - .2; size = aA.w * (.55 + l * 1.25); rot = aB.x * 6.28 + l * .7; vA = smoothstep(0., .18, l) * pow(1. - l, 1.3); vK = aA.w;`),
    fragmentShader: `#include <common>\n#include <fog_pars_fragment>\nuniform sampler2D uNoise; uniform vec3 uSunCol; uniform vec3 uSkyCol; uniform vec3 uSun; uniform float uTime; varying vec2 vU; varying float vA; varying float vK; varying vec3 vWP;\nvoid main(){ vec2 q = vU * 2. - 1.; float r = dot(q, q); if (r > 1.) discard; float n = texture2D(uNoise, vU * .5 + vWP.xz * .03).r, a = (1. - r) * (1. - r) * smoothstep(.2, .75, n + .25) * vA * .46; a *= smoothstep(1., 5., -(viewMatrix * vec4(vWP, 1.)).z) * smoothstep(-.6, .9, vWP.y + (q.y * vK * .5)); vec3 V = normalize(vWP - cameraPosition); vec3 c = uSunCol * (.22 + .75 * pow(max(dot(V, uSun), 0.), 5.)) + uSkyCol * .62; gl_FragColor = vec4(c, a);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
  inst(Math.round(96 * k), (i, a, b, o) => { const f = pick(), s = (R() - .5) * f.w * 1.2; a[o] = f.x - f.oz * s + f.ox * R() * 2.4; a[o + 1] = 0; a[o + 2] = f.z + f.ox * s + f.oz * R() * 2.4; a[o + 3] = (2 + R() * 4) * (.55 + f.big * .75); b[o] = R(); b[o + 1] = .07 + R() * .07; b[o + 2] = f.ox * (.4 + R() * .8) + (R() - .5) * .5; b[o + 3] = f.oz * (.4 + R() * .8) + (R() - .5) * .5; }, mistM, 5);
  const dropM = shaderMat({ transparent: true, depthWrite: false, vertexShader: spriteVert(`float l = fract(uTime * aB.w + aB.x); vec3 v = vec3(aB.y, aA.w, aB.z); float s = l * 1.15; c = aA.xyz + v * s - vec3(0., 4.9 * s * s, 0.); size = .035 + .05 * fract(aB.x * 17.); vA = step(0., c.y) * (1. - l * .6);`), fragmentShader: `#include <common>\n#include <fog_pars_fragment>\nuniform vec3 uSunCol; uniform vec3 uSkyCol; varying vec2 vU; varying float vA;\nvoid main(){ vec2 q = vU * 2. - 1.; float r = dot(q, q); if (r > 1. || vA < .01) discard; gl_FragColor = vec4((uSunCol * .55 + uSkyCol * .8), (1. - r) * vA * .9);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
  inst(Math.round(260 * k), (i, a, b, o) => { const f = pick(), s = (R() - .5) * f.w * .95; a[o] = f.x - f.oz * s; a[o + 1] = 0; a[o + 2] = f.z + f.ox * s; a[o + 3] = 1.6 + R() * 3.4 * (.5 + f.big * .6); b[o] = R(); const g = .4 + R() * 1.9; b[o + 1] = f.ox * g + (R() - .5) * 1.6; b[o + 2] = f.oz * g + (R() - .5) * 1.6; b[o + 3] = .75 + R() * .4; }, dropM, 5);
  // rainbow in the spray: a 42 degree ring around the point opposite the sun
  const f = feet[0], rb = new THREE.Mesh(new THREE.PlaneGeometry(46, 26), shaderMat({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, vertexShader: "varying vec3 vWP; varying vec2 vU;\nvoid main(){ vU = uv; vWP = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWP, 1.); }", fragmentShader: `#include <common>\nuniform vec3 uSun; uniform vec3 uSunCol; uniform float uNight; varying vec3 vWP; varying vec2 vU;\nvoid main(){ vec3 V = normalize(vWP - cameraPosition); float a = acos(clamp(dot(V, -uSun), -1., 1.)) * 57.2958, t = (a - 39.6) / 3.6; if (t < 0. || t > 1.) discard; vec3 c = clamp(vec3(1.5 - abs(t * 4. - 3.6), 1.5 - abs(t * 4. - 2.2), 1.4 - abs(t * 4. - .9)), 0., 1.); vec2 e = smoothstep(vec2(0.), vec2(.2), vU) * smoothstep(vec2(1.), vec2(.75), vU); gl_FragColor = vec4(c * sin(t * 3.14159) * e.x * e.y * .11 * uSunCol * smoothstep(.03, .2, uSun.y) * (1. - uNight), 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` }));
  rb.position.set(f.x + f.ox * 5, 9, f.z + f.oz * 5); rb.rotation.y = Math.atan2(f.ox, f.oz); rb.renderOrder = 6; rb.updateMatrix(); rb.matrixAutoUpdate = false; group.add(rb);
  return { group };
}
