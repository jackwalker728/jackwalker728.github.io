/* Ground: height-mapped chunks with levels of detail, one shader that blends region grounds, cobbled roads, beaches and rock, plus GPU grass and flowers. */
import { THREE, U, FOG, WIND_GLSL, LAYER, ATLAS, clamp, lerp, sstep, TAU, rng } from "./core.js";
import { HS, HN, WR, REG } from "./land.js";

const dt = (d, w, h, fmt, type, f = THREE.LinearFilter) => { const t = new THREE.DataTexture(d, w, h, fmt, type); t.magFilter = t.minFilter = f; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; return t; };

/* height, site and region maps every ground-hugging shader reads */
export function makeMaps(land) {
  const n = HN * HN, H = new Uint16Array(n), S = new Uint8Array(n * 4), shade = new Float32Array(n), RN = 321, A = new Uint8Array(RN * RN * 4), B = new Uint8Array(RN * RN * 4), F = new Uint8Array(RN * RN * 4);
  for (let i = 0; i < n; i++) H[i] = THREE.DataUtils.toHalfFloat(land.H[i]);
  for (const t of land.trees) { const r = t.r * 1.15, ci = t.x + HS, cj = t.z + HS; for (let j = Math.max(0, Math.ceil(cj - r)); j <= Math.min(HN - 1, cj + r); j++) for (let i = Math.max(0, Math.ceil(ci - r)); i <= Math.min(HN - 1, ci + r); i++) { const q = 1 - ((i - ci) ** 2 + (j - cj) ** 2) / (r * r); if (q > 0) shade[j * HN + i] += q * .55; } }
  { const r = 17, ci = land.heart.x + HS, cj = land.heart.z + HS; for (let j = Math.ceil(cj - r); j < cj + r; j++) for (let i = Math.ceil(ci - r); i < ci + r; i++) { const q = 1 - ((i - ci) ** 2 + (j - cj) ** 2) / (r * r); if (q > 0) shade[j * HN + i] += q * .5; } }
  for (let j = 0; j < HN; j++) for (let i = 0; i < HN; i++) {      // r road distance, g plaza distance, b shore distance, a soft occlusion (trees above, hollows)
    const k = j * HN + i, o = k * 4, x0 = Math.max(0, i - 4), x1 = Math.min(HN - 1, i + 4), y0 = Math.max(0, j - 4), y1 = Math.min(HN - 1, j + 4), av = (land.H[j * HN + x0] + land.H[j * HN + x1] + land.H[y0 * HN + i] + land.H[y1 * HN + i]) / 4;
    S[o] = clamp(land.RD[k] / 16, 0, 1) * 255; S[o + 1] = clamp((land.ZD[k] + 4) / 16, 0, 1) * 255; S[o + 2] = clamp((land.WD[k] + 6) / 18, 0, 1) * 255; S[o + 3] = 255 * clamp(1 - Math.min(.55, shade[k]) - clamp((av - land.H[k] - .1) * .16, -.05, .4), 0, 1);
  }
  const W = new Float32Array(7);
  for (let j = 0; j < RN; j++) for (let i = 0; i < RN; i++) { const x = i * 2 - HS, z = j * 2 - HS, o = (j * RN + i) * 4, k = (j * 2) * HN + i * 2; land.reg(x, z, W); for (let q = 0; q < 4; q++) A[o + q] = W[q] * 255; for (let q = 0; q < 3; q++) B[o + q] = W[q + 4] * 255; B[o + 3] = 0; F[o] = clamp(land.flowV[k * 2] * .5 + .5, 0, 1) * 255; F[o + 1] = clamp(land.flowV[k * 2 + 1] * .5 + .5, 0, 1) * 255; F[o + 2] = clamp(land.foam[k], 0, 1) * 255; F[o + 3] = 0; }
  const fz = land.lakes.find(l => l.id === "frozen"); for (let j = 0; j < RN; j++) for (let i = 0; i < RN; i++) if (Math.hypot(i * 2 - HS - fz.x, j * 2 - HS - fz.z) < fz.R * 1.35) F[(j * RN + i) * 4 + 3] = 255;
  U.uHgt = { value: dt(H, HN, HN, THREE.RedFormat, THREE.HalfFloatType) }; U.uSite = { value: dt(S, HN, HN, THREE.RGBAFormat, THREE.UnsignedByteType) };
  U.uRegA = { value: dt(A, RN, RN, THREE.RGBAFormat, THREE.UnsignedByteType) }; U.uRegB = { value: dt(B, RN, RN, THREE.RGBAFormat, THREE.UnsignedByteType) }; U.uFlow = { value: dt(F, RN, RN, THREE.RGBAFormat, THREE.UnsignedByteType) };
}
/* lanterns light the ground and whatever stands on it: baked into the region map, switched on by the night */
export function bakeLamps(list) { const t = U.uRegB.value, d = t.image.data, N = 321; for (const l of list) { const r = l.r || 11, ci = (l.x + HS) / 2, cj = (l.z + HS) / 2, q = r / 2; for (let j = Math.max(0, Math.ceil(cj - q)); j <= Math.min(N - 1, cj + q); j++) for (let i = Math.max(0, Math.ceil(ci - q)); i <= Math.min(N - 1, ci + q); i++) { const k = 1 - Math.hypot(i - ci, j - cj) / q, o = (j * N + i) * 4 + 3; if (k > 0) d[o] = Math.min(255, d[o] + k * k * (l.k || 1) * 235); } } t.needsUpdate = true; }
export const MAPS_GLSL = `
uniform sampler2D uHgt; uniform sampler2D uSite; uniform sampler2D uRegA; uniform sampler2D uRegB; uniform sampler2D uFlow;
vec2 mapUv(vec2 p){ return (p + ${(HS + .5).toFixed(1)}) / ${HN.toFixed(1)}; }
vec2 regUv(vec2 p){ return (p + ${(HS + 1).toFixed(1)}) / 642.; }
float hgt(vec2 p){ return textureLod(uHgt, mapUv(p), 0.).r; }`;

const TERR_FRAG = `
  vec4 st = texture2D(uSite, mapUv(vWP.xz)), ra = texture2D(uRegA, regUv(vWP.xz)), rb = texture2D(uRegB, regUv(vWP.xz)); vec3 Nw = normalize(vWN);
  vec4 n1 = texture2D(uNoise, vWP.xz * .021), n2 = texture2D(uNoise, vWP.xz * .17 + .3); float rd = st.r * 16., pd = st.g * 16. - 4., sd = st.b * 18. - 6., y = vWP.y;
  // pick the two strongest grounds here; noise makes the borders wander
  float g0 = ra.r, g1 = ra.g, g2 = ra.b * smoothstep(1.7, 3., y + n1.r * 1.6 - .5), sL = ra.b - g2, g3 = ra.a + sL, g4 = rb.r, g5 = rb.g, g6 = rb.b; g0 += g2;
  vec2 uv = vWP.xz * .31; float wv[6]; wv[0] = g0; wv[1] = g1; wv[2] = g3; wv[3] = g4; wv[4] = g5; wv[5] = g6;
  float L6[6]; L6[0] = ${"$grass"}; L6[1] = ${"$forest"}; L6[2] = ${"$sand"}; L6[3] = ${"$autumn"}; L6[4] = ${"$snow"}; L6[5] = ${"$glow"};
  float m1 = -1., m2 = -1.; int i1 = 0, i2 = 0; for (int i = 0; i < 6; i++) { float w = wv[i] * (.7 + .6 * (i % 2 == 0 ? n2.g : n2.r) + .35 * (i < 3 ? n1.g : n1.b)); if (w > m1) { m2 = m1; i2 = i1; m1 = w; i1 = i; } else if (w > m2) { m2 = w; i2 = i; } }
  vec3 cA = texture(uTexC, vec3(uv, L6[i1])).rgb, cB = texture(uTexC, vec3(uv, L6[i2])).rgb; vec3 nA = texture(uTexN, vec3(uv, L6[i1])).rgb, nB = texture(uTexN, vec3(uv, L6[i2])).rgb;
  float kb = smoothstep(-.12, .12, m2 - m1 + .1 + (dot(cB - cA, vec3(.33))) * .35) * step(.02, m2); kb = min(kb, .5 + .5 * smoothstep(-.05, 0., m2 - m1));
  vec3 alb = mix(cA, cB, kb), nt = mix(nA, nB, kb); float rgh = nt.b;
  // region colour moods
  float ds = ra.a; alb *= mix(vec3(1.), vec3(1.1, .84, .6), ds) ; alb *= mix(vec3(1.), vec3(1.08, 1.2, 1.55), sL); alb *= mix(vec3(1.), vec3(.96, 1.02, .92), g0 * .8); alb = mix(alb, vec3(dot(alb, vec3(.3, .59, .11))), .13 * (g0 + g1));
  float mac = n1.r * .7 + n1.b * .3; alb *= mix(.8, 1.16, mac); alb = mix(alb, alb * vec3(1.18, 1.08, .72), (g0 + g1) * smoothstep(.5, .8, n1.g) * .5);
  // overlays: shore, slope rock, path edge, cobbles. The strongest one wins, so only one extra lookup is needed
  float wob = (n2.r - .5) * 2.2 + (n1.b - .5) * 1.4, road = 1. - smoothstep(2.9, 3.9, rd + wob * .55), edge = 1. - smoothstep(3.6, 6.2, rd + wob), plz = 1. - smoothstep(-.4, .5, pd + wob * .5), plE = 1. - smoothstep(.2, 2.6, pd + wob);
  float cob = max(road, plz), dirt = max(edge, plE) * .85, shore = (1. - smoothstep(.12, .95, y + (n2.g - .5) * .7)) * step(sd, 9.) * (1. - g5 * .92), slope = smoothstep(mix(.74, .84, max(max(ra.a, ra.b), rb.g)), mix(.58, .69, max(max(ra.a, ra.b), rb.g)), Nw.y + (n2.g - .5) * .2);
  cob *= 1. - slope; float snowy = g5, sandy = max(ds, sL);
  float oL = ${"$cobble"}, oM = cob; vec2 ouv = vWP.xz * .235, gx = dFdx(vWP.xz), gy = dFdy(vWP.xz); vec3 oT = mix(vec3(1.02, .98, .92), vec3(1.12, .92, .7), sandy); oT = mix(oT, vec3(.92, .97, 1.08), snowy); oT = mix(oT, vec3(.8, .78, 1.02), g6);
  if (dirt > oM) { oM = dirt * (1. - sandy * .75) * (1. - snowy * .45); oL = ${"$dirt"}; oT = mix(vec3(1.), vec3(.75, .72, .95), g6); ouv = vWP.xz * .28; }
  if (shore > oM) { oM = shore; oL = sandy > .3 || g0 > .4 ? ${"$sand"} : ${"$dirt"}; oT = mix(vec3(1.04, 1.12, 1.35), vec3(1.1, .84, .6), ds); ouv = vWP.xz * .3; }
  if (slope > oM) { oM = slope; oL = sandy > .5 ? ${"$sandstone"} : ${"$rock"}; oT = mix(vec3(.76, .74, .7), vec3(.85, .92, 1.05), snowy); vec2 sp = abs(Nw.x) > abs(Nw.z) ? vWP.zy : vWP.xy; ouv = sp * .2; gx = dFdx(vWP.xz + vWP.y); gy = dFdy(vWP.xz + vWP.y); }
  if (oM > .01) { vec3 oc = textureGrad(uTexC, vec3(ouv, oL), gx * .24, gy * .24).rgb * oT, on = textureGrad(uTexN, vec3(ouv, oL), gx * .24, gy * .24).rgb; float hb = smoothstep(.0, 1., clamp(oM * 1.7 - .35 + (dot(oc, vec3(.33)) - .35) * .8 * (1. - oM), 0., 1.));
    // grass and moss creep between the stones, sand and snow drift over them
    if (oL == ${"$cobble"}) { float gap = smoothstep(.3, .12, dot(oc, vec3(.33))) * smoothstep(1.2, 3.4, rd) * (1. - plz); hb *= 1. - gap * .7; hb *= 1. - max(sandy, snowy) * smoothstep(.45, .8, n2.r * .6 + n1.r * .5) * .8; }
    alb = mix(alb, oc, hb); nt = mix(nt, on, hb); rgh = mix(rgh, on.b, hb); }
  float wet = 1. - smoothstep(-.05, .42, y - n2.r * .16); wet *= step(sd, 8.) * (1. - g5 * .8); alb *= mix(1., .58, wet); rgh = mix(rgh, .32, wet);
  // light dancing on the bed
  if (y < .05) { vec2 cu = vWP.xz * .16; float ca = texture2D(uNoise, cu + uTime * vec2(.013, .009)).a, cb = texture2D(uNoise, cu * 1.31 - uTime * vec2(.011, .014)).a; alb *= 1. + pow(1. - min(ca, cb), 5.) * 2.4 * smoothstep(-.1, -.6, y) * exp(y * .3); alb *= mix(vec3(1.), vec3(.5, .82, .86), smoothstep(-.1, -2.4, y)); }
  float aoV = st.a;
  diffuseColor.rgb = alb;`;

export function terrainMat(T) {
  const std = T.name !== "low", m = std ? new THREE.MeshStandardMaterial({ color: "#fff", roughness: 1, metalness: 0 }) : new THREE.MeshLambertMaterial({ color: "#fff" });
  const fr = TERR_FRAG.replace(/\$(\w+)/g, (_, n) => { const k = { glow: "glowsoil" }[n] || n; return LAYER[k].toFixed(1); });
  m.onBeforeCompile = sh => {
    for (const k in U) sh.uniforms[k] = U[k];
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWP; varying vec3 vWN;").replace("#include <begin_vertex>", "#include <begin_vertex>\n vWP = (modelMatrix * vec4(position, 1.)).xyz; vWN = normal;");
    let f = sh.fragmentShader.replace("#include <common>", `#include <common>\nprecision highp sampler2DArray; varying vec3 vWP; varying vec3 vWN; uniform sampler2DArray uTexC; uniform sampler2DArray uTexN; uniform sampler2D uNoise; uniform float uTime; uniform float uNight;\n${MAPS_GLSL}`).replace("#include <map_fragment>", fr)
      .replace("#include <normal_fragment_maps>", T.normals ? "{ vec2 q = (nt.xy - .5) * 1.5; vec3 wn = normalize(Nw + vec3(q.x, 0., -q.y)); normal = normalize((viewMatrix * vec4(wn, 0.)).xyz); }" : "")
      .replace("#include <aomap_fragment>", "reflectedLight.indirectDiffuse *= aoV * aoV; reflectedLight.directDiffuse *= mix(1., aoV, .35);").replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * vec3(1., .6, .26) * rb.a * uNight * 1.25;");
    if (std) f = f.replace("#include <roughnessmap_fragment>", "float roughnessFactor = clamp(rgh * 1.08, .2, 1.);");
    sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => "terrain" + T.name; return m;
}

/* 10 x 10 chunks of 64 m; distant ones use every 2nd, 4th or 8th point. Skirts hide the seams. */
export function makeTerrain(T, land) {
  const g = new THREE.Group(), mat = terrainMat(T), Q = 64, N1 = Q + 1, idx = [1, 2, 4, 8].map(s => {
    const I = [], e = (a, b, A, B) => I.push(a, A, b, b, A, B); for (let j = 0; j < Q; j += s) for (let i = 0; i < Q; i += s) { const a = j * N1 + i, b = a + s, c = a + s * N1, d = c + s; ((i / s + j / s) & 1) ? I.push(a, c, b, b, c, d) : I.push(a, c, d, a, d, b); }
    const k0 = N1 * N1; for (let i = 0; i < Q; i += s) { e(i, i + s, k0 + i, k0 + i + s); e(Q * N1 + i + s, Q * N1 + i, k0 + N1 + i + s, k0 + N1 + i); e((i + s) * N1, i * N1, k0 + 2 * N1 + i + s, k0 + 2 * N1 + i); e(i * N1 + Q, (i + s) * N1 + Q, k0 + 3 * N1 + i, k0 + 3 * N1 + i + s); }
    return new THREE.BufferAttribute(new Uint16Array(I), 1);
  });
  const chunks = [], H = land.H, hAt = (i, j) => H[clamp(j, 0, HN - 1) * HN + clamp(i, 0, HN - 1)];
  for (let cj = 0; cj < 10; cj++) for (let ci = 0; ci < 10; ci++) {
    const nv = N1 * N1 + 4 * N1, P = new Float32Array(nv * 3), Nn = new Int8Array(nv * 4); let k = 0, lo = 1e9, hi = -1e9;
    const v = (i, j, drop) => { const gi = ci * Q + i, gj = cj * Q + j, h = hAt(gi, gj), nx = hAt(gi - 1, gj) - hAt(gi + 1, gj), nz = hAt(gi, gj - 1) - hAt(gi, gj + 1), l = Math.hypot(nx, 2, nz); P[k * 3] = gi - HS; P[k * 3 + 1] = h - drop; P[k * 3 + 2] = gj - HS; Nn[k * 4] = nx / l * 127; Nn[k * 4 + 1] = 2 / l * 127; Nn[k * 4 + 2] = nz / l * 127; k++; lo = Math.min(lo, h); hi = Math.max(hi, h); };
    for (let j = 0; j <= Q; j++) for (let i = 0; i <= Q; i++) v(i, j, 0); for (let i = 0; i <= Q; i++) v(i, 0, 3); for (let i = 0; i <= Q; i++) v(i, Q, 3); for (let i = 0; i <= Q; i++) v(0, i, 3); for (let i = 0; i <= Q; i++) v(Q, i, 3);
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(P, 3)); geo.setAttribute("normal", new THREE.BufferAttribute(Nn, 4, true)); geo.setIndex(idx[2]); const cx = ci * Q + Q / 2 - HS, cz = cj * Q + Q / 2 - HS, cy = (lo + hi) / 2;
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, cy, cz), Math.hypot(Q / 2, Q / 2, (hi - lo) / 2 + 3)); const m = new THREE.Mesh(geo, mat); m.receiveShadow = true; m.matrixAutoUpdate = false; m.userData = { cx, cz, l: 2 }; g.add(m); chunks.push(m);
  }
  /* far mountains and sea bed, coarse, tinted per region */
  { const NA = 180, NR = 15, P = [], C = [], I = [], W = new Float32Array(7), c = new THREE.Color(), RC = ["#7fae5a", "#4c8a46", "#d9cda2", "#d9a567", "#b8703a", "#e9f1f8", "#6a5d92"].map(q => new THREE.Color(q)), rk = new THREE.Color("#8d8f8c"), sn = new THREE.Color("#f2f7fc");
    for (let j = 0; j <= NR; j++) for (let i = 0; i <= NA; i++) { const t = j / NR, r = 300 + 660 * t ** 1.5, a = i / NA * TAU, x = Math.cos(a) * r, z = Math.sin(a) * r, ins = Math.abs(x) < HS - 3 && Math.abs(z) < HS - 3; const y = land.baseH(x, z) - (ins ? 5 : 0); P.push(x, y, z); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + 1, d = a + NA + 1, e = d + 1; I.push(a, b, d, b, e, d); } geo.setIndex(I); geo.computeVertexNormals();
    const nn = geo.attributes.normal; for (let i = 0; i < P.length / 3; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; land.reg(x, z, W); c.setRGB(0, 0, 0); for (let q = 0; q < 7; q++) { c.r += RC[q].r * W[q]; c.g += RC[q].g * W[q]; c.b += RC[q].b * W[q]; } c.lerp(rk, sstep(.86, .66, nn.getY(i)) * .8 * (1 - W[3] * .8)); c.lerp(sn, sstep(38, 58, y + nn.getY(i) * 10) * (1 - W[3])); if (y < .4) c.setRGB(.3, .55, .6); C.push(c.r, c.g, c.b); }
    geo.setAttribute("color", new THREE.Float32BufferAttribute(C, 3)); const far = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true })); far.frustumCulled = false; far.matrixAutoUpdate = false; g.add(far); }
  const near = [70, 135, 230].map(d => d * (T.lod * .5 + .5));
  return { group: g, mat, update(cx, cz) { for (const m of chunks) { const d = Math.max(0, Math.hypot(m.userData.cx - cx, m.userData.cz - cz) - 40), l = d < near[0] ? 0 : d < near[1] ? 1 : d < near[2] ? 2 : 3; if (l !== m.userData.l) { m.userData.l = l; m.geometry.setIndex(idx[l]); } } } };
}

/* ---------- grass: 8 m tiles around the camera, only those in view. Every blade is placed by a hash of its tile, so nothing is stored and nothing moves when tiles come and go. ---------- */
const WRAP = `vec2 wrapPos(vec2 seed, vec2 c, float S){ return c + mod(seed * S - c + S * .5, S) - S * .5; }`;
export function makeGrass(T) {
  const TS = 8, RAD = T.grassR, NEAR = RAD * .42, PER = Math.round(TS * TS * T.grass), group = new THREE.Group(), uC = { value: new THREE.Vector4() };
  const blade = (B, rows, wide) => { const P = [], UV = [], I = []; for (let b = 0; b < B; b++) { const a = b / B * TAU + .6, c = Math.cos(a), s = Math.sin(a), ox = Math.cos(a * 2.3) * .14, oz = Math.sin(a * 1.7) * .14, h = .75 + .35 * ((b * 7 % 4) / 3), ln = .16 + .1 * (b % 3), k = P.length / 3, w = .038 * wide; for (const [t, ww] of rows) { const lx = c * ln * t * t, lz = s * ln * t * t; if (ww) { P.push(ox + lx - s * w * ww, h * t, oz + lz + c * w * ww, ox + lx + s * w * ww, h * t, oz + lz - c * w * ww); UV.push(0, t, 1, t); } else { P.push(ox + lx, h * t, oz + lz); UV.push(.5, t); } } if (rows.length > 2) I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2, k + 2, k + 3, k + 4); else I.push(k, k + 1, k + 2); } return { P, UV, I }; };
  const mat = new THREE.MeshLambertMaterial({ color: "#fff", side: THREE.DoubleSide });
  mat.onBeforeCompile = sh => {
    for (const k in U) sh.uniforms[k] = U[k]; sh.uniforms.uCen = uC;
    sh.vertexShader = "#define SHADOW_LITE\n" + sh.vertexShader.replace("#include <common>", `#include <common>\n${MAPS_GLSL}\n${WIND_GLSL}\nattribute vec2 aTile; uniform vec4 uCen; uniform sampler2D uNoise; varying vec3 vGC; varying float vGT; varying float vGE; varying float vGL;
      vec4 h4(vec3 p){ vec4 q = fract(p.xyxz * vec4(.1031, .1030, .0973, .1099)); q += dot(q, q.wzxy + 33.33); return fract((q.xxyz + q.yzzw) * q.zywx); }`)
      .replace("#include <beginnormal_vertex>", `
        vec4 sd = h4(vec3(aTile + 700., float(gl_InstanceID % ${PER}))); vec2 gp = (aTile + sd.xy) * ${TS.toFixed(1)}; vec4 gs = textureLod(uSite, mapUv(gp), 0.), ga = textureLod(uRegA, regUv(gp), 0.), gb = textureLod(uRegB, regUv(gp), 0.), gn = textureLod(uNoise, gp * .043, 0.); float gy = hgt(gp);
        vec3 tn = normalize(vec3(hgt(gp - vec2(1., 0.)) - hgt(gp + vec2(1., 0.)), 2., hgt(gp - vec2(0., 1.)) - hgt(gp + vec2(0., 1.)))); vec3 objectNormal = tn;
        float lagG = ga.b * smoothstep(1.7, 3., gy + textureLod(uNoise, gp * .021, 0.).r * 1.6 - .5), dn = ga.r + ga.g * .85 + lagG * .8 + ga.a * .03 + gb.r * .55 + gb.g * .05 + gb.b * .75, clump = smoothstep(.22, .62, gn.r * .6 + gn.g * .4);
        float far = length(gp - uCen.xy) / ${RAD.toFixed(1)}, gsc = step(sd.z, dn * mix(.55, 1., clump) * (1. - .45 * smoothstep(.4, 1., far))) * smoothstep(3.6, 5., gs.r * 16. + (sd.w - .5) * 1.6) * smoothstep(-.1, 1.4, gs.g * 16. - 4. + (sd.w - .5)) * smoothstep(.42, .8, gy) * smoothstep(.7, .8, tn.y) * (1. - smoothstep(.72, 1., far + (sd.w - .5) * .12));
        gsc *= mix(.55, 1.25, sd.w) * mix(.75, 1.2, clump) * (1. - .35 * gb.r) * (.8 + .35 * ga.g);`)
      .replace("#include <begin_vertex>", `
        float ga1 = sd.w * 40., cs = cos(ga1), sn = sin(ga1); vec3 q = position; q.xz *= 1. + far * far * 1.6; q.xz = mat2(cs, -sn, sn, cs) * q.xz; q *= gsc * 1.02; q.y *= .92;
        vec3 gw = vec3(gp.x, gy - .03, gp.y); vec3 wv = windAt(gw, 1., sd.w * 6.) * .34; float bt = position.y * position.y * gsc; q += wv * bt; q.y -= abs(wv.x) * bt * .3;
        vec2 pd = gp - uPlayer.xz; float pl = length(pd), pk = max(0., 1. - pl / uPlayer.w) * step(abs(gy - uPlayer.y), 2.5); q.xz += pd / max(pl, .05) * pk * .7 * position.y; q.y *= 1. - pk * .6;
        vec3 transformed = gw + q; vGT = uv.y;
        vec3 lo = (ga.b - lagG) * vec3(.34, .33, .12) + ga.r * vec3(.105, .235, .038) + ga.g * vec3(.05, .16, .035) + lagG * vec3(.13, .27, .05) + ga.a * vec3(.42, .3, .1) + gb.r * vec3(.3, .16, .04) + gb.g * vec3(.36, .45, .52) + gb.b * vec3(.05, .14, .2);
        vec3 hi = (ga.b - lagG) * vec3(.66, .66, .3) + ga.r * vec3(.42, .62, .13) + ga.g * vec3(.2, .46, .1) + lagG * vec3(.46, .64, .17) + ga.a * vec3(.82, .62, .26) + gb.r * vec3(.92, .52, .12) + gb.g * vec3(.85, .93, 1.) + gb.b * vec3(.22, .62, .68);
        hi = mix(hi, hi * vec3(1.35, 1.1, .7), smoothstep(.45, .8, gn.b) * .7); vGC = mix(lo, hi, uv.y * uv.y * .55 + uv.y * .45) * (.82 + sd.z / max(dn, .1) * .3) * mix(.6, 1., gs.a); vGE = gb.b * uv.y * uv.y; vGL = gb.a;`);
    sh.fragmentShader = "#define SHADOW_LITE\n" + sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vGC; varying float vGT; varying float vGE; varying float vGL; uniform float uNight;").replace("#include <map_fragment>", "diffuseColor.rgb = vGC;").replace("#include <normal_fragment_maps>", "normal = normalize(vNormal);")
      .replace("#include <lights_lambert_pars_fragment>", THREE.ShaderChunk.lights_lambert_pars_fragment.replace("float dotNL = saturate( dot( geometryNormal, directLight.direction ) );", "float dotNL = saturate(dot(geometryNormal, directLight.direction) * .75 + .25); reflectedLight.directDiffuse += directLight.color * pow(saturate(dot(geometryViewDir, -directLight.direction)), 3.) * vGT * .55 * BRDF_Lambert(material.diffuseColor * vec3(1.3, 1.2, .7));"))
      .replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += vec3(.15, .75, .85) * vGE * (.06 + uNight * .5) + vGC * vec3(1., .6, .26) * vGL * uNight * 1.2;").replace("#include <aomap_fragment>", "reflectedLight.indirectDiffuse *= .4 + .6 * vGT;");
  };
  mat.customProgramCacheKey = () => "grass" + T.name;
  const mk = ({ P, UV, I }, cap) => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(UV, 2)); g.setAttribute("normal", new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setIndex(I); const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2, false, PER); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute("aTile", a); g._maxInstanceCount = 1e9; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.receiveShadow = true; m.matrixAutoUpdate = false; group.add(m); return { g, a, m, n: 0, cap }; };
  const near = mk(blade(T.name === "low" ? 3 : 4, [[0, 1], [.5, .8], [1, 0]], 1), 160), far = mk(blade(3, [[0, 1], [1, 0]], 1.7), 320), fr = new THREE.Frustum(), M = new THREE.Matrix4(), sp = new THREE.Sphere(new THREE.Vector3(), TS * .75 + 1);
  return { mesh: group, update(x, z, cam, land) {
    uC.value.set(x, z, 0, 0); fr.setFromProjectionMatrix(M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); near.n = far.n = 0; const i0 = Math.floor((x - RAD) / TS), i1 = Math.floor((x + RAD) / TS), j0 = Math.floor((z - RAD) / TS), j1 = Math.floor((z + RAD) / TS);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const cx = (i + .5) * TS, cz = (j + .5) * TS, d = Math.hypot(cx - x, cz - z); if (d > RAD + TS * .6) continue; sp.center.set(cx, land.h(cx, cz) + .4, cz); if (sp.center.y < -.6 || !fr.intersectsSphere(sp)) continue; const b = Math.hypot(cx - cam.position.x, cz - cam.position.z, (sp.center.y - cam.position.y) * .7) < NEAR ? near : far; if (b.n < b.cap) { b.a.array[b.n * 2] = i; b.a.array[b.n * 2 + 1] = j; b.n++; } }
    for (const b of [near, far]) { b.g.instanceCount = b.n * PER; b.m.visible = b.n > 0; b.a.needsUpdate = true; }
  }, get tiles() { return [near.n, far.n, PER]; } };
}

/* flowers: the same trick with cut-out cards; noise decides what blooms where */
export function makeFlowers(T) {
  const n = T.flowers, S = T.name === "high" ? 96 : T.name === "medium" ? 78 : 58, R = rng(9), P = [], UV = [], I = []; for (let b = 0; b < 2; b++) { const a = b * 1.57 + .3, c = Math.cos(a) * .27, s = Math.sin(a) * .27, k = P.length / 3; P.push(-c, 0, -s, c, 0, s, -c, 1, -s, c, 1, s); UV.push(0, 0, 1, 0, 0, 1, 1, 1); I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  const geo = new THREE.InstancedBufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute("uv", new THREE.Float32BufferAttribute(UV, 2)); geo.setAttribute("normal", new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); geo.setIndex(I);
  const sd = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) sd[i] = R(); geo.setAttribute("aSeed", new THREE.InstancedBufferAttribute(sd, 4)); geo.instanceCount = n;
  const uC = { value: new THREE.Vector4() }, K = ["daisy", "poppy", "tulip", "lavender", "bluebell", "buttercup", "cosmos", "glowbell"], uK = { value: K.map(k => new THREE.Vector4(...ATLAS[k])) }, mat = new THREE.MeshLambertMaterial({ color: "#fff", side: THREE.DoubleSide, alphaTest: .4 });
  mat.onBeforeCompile = sh => {
    for (const k in U) sh.uniforms[k] = U[k]; sh.uniforms.uCen = uC; sh.uniforms.uK = uK;
    sh.vertexShader = "#define SHADOW_LITE\n" + sh.vertexShader.replace("#include <common>", `#include <common>\n${MAPS_GLSL}\n${WIND_GLSL}\n${WRAP}\nattribute vec4 aSeed; uniform vec4 uCen; uniform vec4 uK[8]; uniform sampler2D uNoise; varying vec2 vFU; varying float vFG; varying float vFT;`)
      .replace("#include <beginnormal_vertex>", "vec3 objectNormal = vec3(0., 1., 0.);").replace("#include <begin_vertex>", `
        vec2 gp = wrapPos(aSeed.xy, uCen.xy, ${S.toFixed(1)}); vec4 gs = textureLod(uSite, mapUv(gp), 0.), ga = textureLod(uRegA, regUv(gp), 0.), gb = textureLod(uRegB, regUv(gp), 0.), gn = textureLod(uNoise, gp * .037 + .37, 0.); float gy = hgt(gp), far = length(gp - uCen.xy) / ${(S / 2).toFixed(1)};
        float patchy = smoothstep(.5, .68, gn.g * .7 + gn.b * .3), dn = ga.r * 1. + ga.g * .3 + ga.b * .16 * smoothstep(1.8, 3., gy) + gb.r * .07 + gb.b * .8 + ga.a * .012;
        float kf = gb.b > .5 ? 7. : ga.g > .5 ? (gn.r > .5 ? 4. : 0.) : floor(clamp(gn.r * 1.5 - .25, 0., .999) * 7.); if (aSeed.w < .16 && kf < 6.5) kf = floor(aSeed.w / .16 * 6.99);
        float s = step(aSeed.z, dn * mix(.05, 1., patchy)) * smoothstep(3.9, 5.2, gs.r * 16.) * smoothstep(.2, 1.6, gs.g * 16. - 4.) * smoothstep(.6, .95, gy) * (1. - smoothstep(.8, 1., far)) * mix(.75, 1.25, aSeed.w);
        float a = aSeed.w * 50., cs = cos(a), sn = sin(a); vec3 q = position; q.xz = mat2(cs, -sn, sn, cs) * q.xz; q *= s; vec3 gw = vec3(gp.x, gy - .04, gp.y); q += windAt(gw, 1., aSeed.w * 6.) * .22 * position.y * s; vec2 pd = gp - uPlayer.xz; float pl = length(pd), pk = max(0., 1. - pl / uPlayer.w) * step(abs(gy - uPlayer.y), 2.5); q.xz += pd / max(pl, .05) * pk * .6 * position.y; q.y *= 1. - pk * .5;
        vec3 transformed = gw + q; vec4 kc = uK[int(kf)]; vFU = kc.xy + uv * kc.zw; vFG = step(6.5, kf); vFT = uv.y;`);
    sh.fragmentShader = "#define SHADOW_LITE\n" + sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec2 vFU; varying float vFG; varying float vFT; uniform sampler2D uAtlas; uniform float uNight;").replace("#include <map_fragment>", "vec4 tx = texture2D(uAtlas, vFU); diffuseColor = vec4(tx.rgb * mix(.7, 1.08, vFT), tx.a * 1.2);").replace("#include <normal_fragment_maps>", "normal = normalize(vNormal);").replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * vFG * (.15 + uNight * 1.3) * smoothstep(.45, .8, vFT);");
  };
  mat.customProgramCacheKey = () => "flowers" + T.name; const m = new THREE.Mesh(geo, mat); m.frustumCulled = false; m.receiveShadow = true; m.matrixAutoUpdate = false; return { mesh: m, update(x, z) { uC.value.set(x, z, 0, 0); } };
}
