/* Thousands of trees, plants and stones. Close ones are full Blender models, further ones a lighter copy, far ones flat cards that were
   photographed from eight sides when the world loaded. All swaps are dithered so nothing pops. */
import { THREE, U, solidMat, leafMat, leafDepth, solidDepth, clamp, sstep, TAU } from "./core.js";

export const LAY = { main: 0, mirror: 1, shadow: 5, sun: 6, shot: 7 };
const V = new THREE.Vector3(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), M4 = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0), QN = new THREE.Quaternion();

/* how each kind behaves: draw distance, shadow distance, mirror, wind */
const FAR = { lantern: 175, lantern_stone: 120, bench: 125, fence: 130, signpost: 130, planter: 110, hay: 130, fl_daisy: 90, fl_tulip: 90, fl_cosmos: 90, fl_lavender: 90, fl_buttercup: 90, grassA: 80, mesa1: 800, mesa2: 800, arch_sand: 700, arch_rock: 700, crag1: 640, crag2: 640, windmill: 700, ruin1: 300, ruin2: 240, boulder1: 170, boulder2: 210, sandrock2: 170, cactus1: 130, cactus3: 150, cactus2: 110, crystal2: 170, pear1: 100, lotus1: 95, reed1: 85, bush1: 95, bush2: 110, bush_pink: 100, bush_maple: 100, bush_snow: 95, bush_glow: 100, bush_dry: 80, bush_berry: 85, glow1: 105, glow2: 105, crystal1: 120, tropic1: 95, tropic2: 85, icerock1: 105, vine1: 130, vine2: 150, vine3: 120, rock1: 78, rock2: 82, rock3: 88, sandrock1: 90, icecrystal: 110, pumpkin: 80, fern3: 74 };
const NOSH = /^(clover1|grassA|pebble|lotus1|shroom|fl_|fern2|reed1|wheat)/;

export function makeField(T, pack, land, ctx) {
  const { scene, renderer } = ctx, mats = {
    bark: solidMat(T, { wind: .55, see: true }), solid: solidMat(T, { env: ctx.env, see: true }), rock: solidMat(T, { tri: 1, see: true }), leaf: leafMat(T, { see: true }), plant: leafMat(T, { wind: .3, push: true, flutter: .02 }), sway: solidMat(T, { wind: .18, see: true })
  }, deps = { leaf: leafDepth(), bark: solidDepth({ wind: .55 }), solid: solidDepth(), plant: leafDepth({ wind: .3, flutter: .02 }), sway: solidDepth({ wind: .18 }) };
  const types = [], group = new THREE.Group(); scene.add(group); group.matrixAutoUpdate = false;

  function part(geo, mat, cap, buf, o = {}) {
    const g = new THREE.BufferGeometry(); for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); g.setIndex(geo.index); g.setAttribute("iA", buf.a); g.setAttribute("iB", buf.b);
    const m = new THREE.InstancedMesh(g, mat, 1); m.instanceMatrix = buf.m; m.count = 0; m.frustumCulled = false; m.matrixAutoUpdate = false; m.receiveShadow = !o.shadow; m.castShadow = !!o.shadow; if (o.depth) m.customDepthMaterial = o.depth;
    if (o.shadow) { m.layers.set(LAY.shadow); m.frustumCulled = true; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 10, 0), 80); m.computeBoundingSphere = () => {}; } else if (o.mirror === 2) m.layers.set(LAY.mirror); else if (o.mirror) m.layers.enable(LAY.mirror);
    group.add(m); return m;
  }
  const mkBuf = cap => { const f = (n, d) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * d), d); a.setUsage(THREE.DynamicDrawUsage); return a; }; return { cap, m: f(cap, 16), a: f(cap, 4), b: f(cap, 4), n: 0 }; };

  function addType(name, list) {
    const s0 = pack[name], l0 = pack[name + ".leaf"]; if (!s0 && !l0) { console.warn("no model", name); return; }
    const tree = !!(pack[name + "_1"] || pack[name + "_1.leaf"]) || /^glowtree/.test(name), rock = (s0 || l0).userData.rock, n = list.length, D = new Float32Array(n * 24), R = new Float32Array(n * 4), bb = new THREE.Box3(); [s0, l0].forEach(g => g && bb.union(g.boundingBox));
    const rad = Math.max(bb.max.x, -bb.min.x, bb.max.z, -bb.min.z, .5) + (tree ? 1.4 : .5), top = bb.max.y + (tree ? 1.2 : .4);
    list.forEach((it, i) => {
      Q.setFromAxisAngle(UP, it.ry || 0); if (it.n) { QN.setFromUnitVectors(UP, V.set(it.n[0], it.n[1], it.n[2])).slerp(new THREE.Quaternion(), .25); Q.premultiply(QN); } if (it.q) Q.copy(it.q);
      M4.compose(V.set(it.x, it.y, it.z), Q, S.set(it.s, it.sy ?? it.s, it.s)); D.set(M4.elements, i * 24); const o = i * 24 + 16, t = it.t || [1, 1, 1]; D[o] = t[0]; D[o + 1] = t[1]; D[o + 2] = t[2]; D[o + 3] = 1; D[o + 4] = it.top ?? 12; D[o + 5] = it.ta ?? 1; D[o + 6] = it.ph ?? (i * 2.399) % TAU; D[o + 7] = it.sn || 0; R[i * 4] = it.x; R[i * 4 + 1] = it.y; R[i * 4 + 2] = it.z; R[i * 4 + 3] = it.s;
    });
    const t = { name, tree, n, D, R, now: new Uint8Array(n).fill(9), was: new Uint8Array(n), fd: new Float32Array(n), seen: new Int32Array(n).fill(-9), rad, top, far: tree ? 9e9 : (FAR[name] || 62) * (FAR[name] > 250 ? 1 : T.plant / 72), lods: [], cy: (bb.min.y + top) / 2, bb };
    const ms = rock ? mats.rock : tree ? mats.bark : /^(glow|shroom|cactus|tropic)/.test(name) ? mats.sway : mats.solid, ds = rock ? deps.solid : tree ? deps.bark : ms === mats.sway ? deps.sway : deps.solid, ml = tree ? mats.leaf : mats.plant, dl = tree ? deps.leaf : deps.plant, mir = tree || t.far > 160;
    const lod = (s, l, near, far, s1, l1) => { const b = mkBuf(Math.min(n, 4096)), lite = !!(s1 || l1), m = lite ? 0 : mir; t.lods.push({ b, near, far, parts: [s && part(s, ms, n, b, { mirror: m }), l && part(l, ml, n, b, { mirror: m }), lite && T.refl && s1 && part(s1, ms, n, b, { mirror: 2 }), lite && T.refl && l1 && part(l1, ml, n, b, { mirror: 2 })].filter(Boolean) }); };
    if (tree) { const g1 = /^glowtree/.test(name), a = (g1 ? 118 : 34) * T.lod, b = 112 * T.lod; lod(s0, l0, 0, a, pack[name + "_1"], pack[name + "_1.leaf"]); if (!g1) lod(pack[name + "_1"], pack[name + "_1.leaf"], a, b); t.imp = g1 ? a : b; } else lod(s0, l0, 0, t.far);
    if (!NOSH.test(name)) { const b = mkBuf(Math.min(n, 512)); t.sh = { b, parts: [(pack[name + "_1"] || s0) && part(pack[name + "_1"] || s0, ms, n, b, { shadow: 1, depth: ds }), (pack[name + "_1.leaf"] || l0) && part(pack[name + "_1.leaf"] || l0, ml, n, b, { shadow: 1, depth: dl })].filter(Boolean), small: !tree && t.far < 200 }; }
    types.push(t);
  }

  /* ---------- far trees: photographed once, then drawn as single quads ---------- */
  let imp = null;
  function shoot() {
    const L = types.filter(t => t.imp), CW = 128, COLS = 16, ROWS = Math.ceil(L.length / 2), W = COLS * CW, H = Math.max(1, ROWS) * CW; if (!L.length) return;
    const rt = n => { const r = new THREE.WebGLRenderTarget(W, H, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, colorSpace: THREE.NoColorSpace }); r.texture.anisotropy = 2; r.texture.generateMipmaps = false; return r; }, rc = rt(), rn = rt();
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 200); cam.layers.set(LAY.shot); const ac = renderer.autoClear, cc = new THREE.Color(), ca = renderer.getClearAlpha(); renderer.getClearColor(cc); renderer.setClearColor(0, 0); renderer.autoClear = false; const bg = scene.background, fog = scene.fog, sm = renderer.shadowMap.autoUpdate; scene.background = null; renderer.shadowMap.autoUpdate = false;
    const tm = U.uTime.value, wz = U.uWind.value.z; U.uWind.value.z = 0; const one = mkBuf(1); M4.identity(); one.m.array.set(M4.elements); one.a.array.set([1, 1, 1, 1]); one.b.array.set([12, 1, 0, 0]);
    L.forEach((t, i) => { const s = pack[t.name], l = pack[t.name + ".leaf"], P = [s && part(s, mats.bark, 1, one, {}), l && part(l, mats.leaf, 1, one, {})].filter(Boolean); P.forEach(p => { p.count = 1; p.layers.set(LAY.shot); }); const y0 = t.bb.min.y, h = Math.max(t.rad, (t.top - y0) / 2) * 1.02, cy = (t.top + y0) / 2; t.ih = h; t.icy = cy; t.irow = i;
      cam.left = cam.bottom = -h; cam.right = cam.top = h; cam.updateProjectionMatrix();
      for (let v = 0; v < 8; v++) { const a = v / 8 * TAU, x = (Math.floor(i / ROWS) * 8 + v) * CW, y = (i % ROWS) * CW; cam.position.set(Math.sin(a) * 60, cy + 6, Math.cos(a) * 60); cam.lookAt(0, cy, 0); for (const [k, r] of [[1, rc], [2, rn]]) { U.uCapture.value = k; if (i === L.length - 1 && v === 7) r.texture.generateMipmaps = true; r.viewport.set(x, y, CW, CW); r.scissor.set(x + 1, y + 1, CW - 2, CW - 2); r.scissorTest = true; renderer.setRenderTarget(r); if (!i && !v) { r.scissorTest = false; renderer.setRenderTarget(r); renderer.clear(); r.scissorTest = true; renderer.setRenderTarget(r); } renderer.render(scene, cam); } }
      P.forEach(p => { group.remove(p); p.dispose(); }); });
    U.uCapture.value = 0; U.uWind.value.z = wz; U.uTime.value = tm; renderer.setRenderTarget(null); renderer.setClearColor(cc, ca); renderer.autoClear = ac; scene.background = bg; renderer.shadowMap.autoUpdate = sm;
    const cap = L.reduce((s, t) => s + t.n, 0), g = new THREE.InstancedBufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0], 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); g.setIndex([0, 1, 2, 1, 3, 2]);
    const at = (k, d) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * d), d); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; }, p = at("iP", 4), q = at("iQ", 4), c = at("iC", 4);
    const mat = new THREE.MeshLambertMaterial({ color: "#fff" }); mat.alphaToCoverage = T.msaa > 0; const uT = { value: rc.texture }, uN = { value: rn.texture };
    mat.onBeforeCompile = sh => {
      for (const k in U) sh.uniforms[k] = U[k]; sh.uniforms.uImp = uT; sh.uniforms.uImpN = uN;
      sh.vertexShader = "#define SHADOW_LITE\n" + sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec4 iP; attribute vec4 iQ; attribute vec4 iC; varying vec2 vQ; varying float vView; varying vec4 vCol; varying vec2 vRow; varying float vRy; varying float vFd; varying float vSn;")
        .replace("#include <beginnormal_vertex>", "vec3 objectNormal = vec3(0., 1., 0.);").replace("#include <begin_vertex>", `vec3 dc = cameraPosition - iP.xyz; vec2 dh = normalize(dc.xz + 1e-4); vec3 rt = vec3(dh.y, 0., -dh.x), up = normalize(vec3(-dh.x * dc.y, length(dc.xz), -dh.y * dc.y) / max(length(dc), .1)); up = normalize(mix(vec3(0., 1., 0.), up, .7)); float hs = floor(iQ.w) * .01;
          vec3 transformed = iP.xyz + vec3(0., iC.w * iP.w, 0.) + (rt * position.x + up * position.y) * hs * iP.w; vQ = position.xy * .5 + .5; vView = mod((atan(dh.x, dh.y) - iQ.x) / 6.2831853 * 8. + 16., 8.); vRow = vec2(floor(iQ.y / ${ROWS}.), mod(iQ.y, ${ROWS}.)); vRy = iQ.x; vFd = iQ.z; vCol = vec4(iC.rgb, 1.); vSn = fract(iQ.w) * 2.;`);
      sh.fragmentShader = "#define SHADOW_LITE\n" + sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec2 vQ; varying float vView; varying vec4 vCol; varying vec2 vRow; varying float vRy; varying float vFd; varying float vSn; uniform sampler2D uImp; uniform sampler2D uImpN; uniform float uNight;\nfloat ign2(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }")
        .replace("#include <map_fragment>", `float dz = ign2(gl_FragCoord.xy); if (vFd < 0. ? dz < 1. + vFd : dz >= vFd && vFd < .999) discard; float vw = mod(floor(vView + ign2(gl_FragCoord.yx + 9.3)), 8.); vec2 iu = (vec2(vRow.x * 8. + vw, vRow.y) + mix(vec2(.012), vec2(.988), vQ)) / vec2(${COLS}., ${ROWS}.); vec2 dx = dFdx(vQ) / vec2(${COLS}., ${ROWS}.), dy = dFdy(vQ) / vec2(${COLS}., ${ROWS}.); vec4 tx = textureGrad(uImp, iu, dx * .7, dy * .7); if (tx.a < .04) discard; vec3 nw = textureGrad(uImpN, iu, dx, dy).rgb / tx.a * 2. - 1.; float cr = cos(vRy), sr = sin(vRy); nw.xz = vec2(nw.x * cr + nw.z * sr, -nw.x * sr + nw.z * cr); vec3 ic = tx.rgb / tx.a; float ia = clamp((tx.a - .38) / max(fwidth(tx.a), .06) + .5, 0., 1.); if (ia < .1) discard;
          diffuseColor.rgb = ic * ic * vCol.rgb; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.86, .92, 1.), smoothstep(.2, .7, nw.y) * vSn * .75);`)
        .replace("#include <normal_fragment_maps>", "normal = normalize((viewMatrix * vec4(nw, 0.)).xyz);").replace("#include <lights_lambert_pars_fragment>", THREE.ShaderChunk.lights_lambert_pars_fragment.replace("float dotNL = saturate( dot( geometryNormal, directLight.direction ) );", "float dotNL = saturate(dot(geometryNormal, directLight.direction) * .68 + .32); reflectedLight.directDiffuse += directLight.color * pow(saturate(dot(geometryViewDir, -directLight.direction)), 3.) * .6 * BRDF_Lambert(material.diffuseColor * vec3(1.35, 1.25, .75));"))
        .replace("#include <opaque_fragment>", "gl_FragColor = vec4(outgoingLight, " + (T.msaa > 0 ? "ia" : "1.") + ");");
    };
    mat.customProgramCacheKey = () => "impostor" + T.name + ROWS; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.matrixAutoUpdate = false; m.receiveShadow = false; m.layers.enable(LAY.mirror); group.add(m); g.instanceCount = 0; imp = { m, p, q, c, cap, rc, rn, L };
  }

  /* ---------- choose what to draw this frame ---------- */
  const lp = new THREE.Vector3(1e9, 0, 0); let ly = 1e9, lpt = 0, lf = 99, wasWide = 0; const push = (b, D, o, f) => { if (b.n >= b.cap) return; const k = b.n++; b.m.array.set(D.subarray(o, o + 16), k * 16); const a = k * 4; b.a.array[a] = D[o + 16]; b.a.array[a + 1] = D[o + 17]; b.a.array[a + 2] = D[o + 18]; b.a.array[a + 3] = f; b.b.array[a] = D[o + 20]; b.b.array[a + 1] = D[o + 21]; b.b.array[a + 2] = D[o + 22]; b.b.array[a + 3] = D[o + 23]; };
  const flush = (l, extra) => { const b = l.b; if (b.n) for (const [a, d] of [[b.m, 16], [b.a, 4], [b.b, 4]]) { a.clearUpdateRanges(); a.addUpdateRange(0, b.n * d); a.needsUpdate = true; } for (const p of l.parts) { p.count = b.n; p.visible = b.n > 0; if (extra) p.boundingSphere.center.copy(extra); } };
  const dir = new THREE.Vector3(); let fading = 0, tick = 0, lastT = 0;
  const pushK = (b, D, o, k) => { push(b, D, o, 1); if (k < 1 && b.n) { const q = (b.n - 1) * 16, m = b.m.array; for (const j of [0, 1, 2, 4, 5, 6, 8, 9, 10]) m[q + j] *= k; } };
  /* cam: the view, shC / shR: what the shadow map covers. Trees that change their level of detail blend over a third of a second; small plants grow out of the ground at the edge of sight. */
  function update(cam, shC, shR, force) {
    const T1 = performance.now(), dt = Math.min(.1, (T1 - lastT) / 1000); lastT = T1;
    cam.getWorldDirection(dir); const yaw = Math.atan2(dir.x, dir.z), px = cam.position.x, py = cam.position.y, pz = cam.position.z, dy = Math.abs(((yaw - ly + Math.PI) % TAU + TAU) % TAU - Math.PI); lf++;
    if (!force && !fading && lf < 20 && Math.hypot(px - lp.x, pz - lp.z, (py - lp.y) * .5) < .8 && dy < .05 && Math.abs(dir.y - lpt) < .05) return false; lp.copy(cam.position); ly = yaw; lpt = dir.y; lf = 0; fading = 0; tick++;
    const hf = Math.atan(Math.tan(cam.fov * Math.PI / 360) * cam.aspect) + .13, steep = Math.abs(dir.y) > .62, cw = Math.cos(hf), sw = Math.sin(hf), hx = dir.x, hz = dir.z, hl = Math.hypot(hx, hz) || 1, fx = hx / hl, fz = hz / hl, step = dt / .34; let ic = 0;
    for (const t of types) {
      const { R, D, n, rad, far, lods, tree } = t; for (const l of lods) l.b.n = 0; if (t.sh) t.sh.b.n = 0; const far2 = far * far, NL = lods.length;
      for (let i = 0; i < n; i++) {
        const o = i * 4, dx = R[o] - px, dz = R[o + 2] - pz, d2 = dx * dx + dz * dz, s = R[o + 3], r = rad * s;
        if (t.sh) { const sx = R[o] - shC.x, sz = R[o + 2] - shC.z, sr = (t.sh.small ? Math.min(shR, 34) : shR) + r; if (sx * sx + sz * sz < sr * sr) push(t.sh.b, D, i * 24, 1); }
        if (d2 > far2) continue; const d = Math.sqrt(d2);
        if (d > r * 1.3 + 1 && !steep) { const f = dx * fx + dz * fz, q = Math.abs(dx * fz - dz * fx); if (f * sw - q * cw < -r || f < -r) continue; }        // outside the view wedge
        const D3 = Math.hypot(d, (R[o + 1] - py) * .6);
        if (!tree) { const e = far * (.84 + i * .618034 % 1 * .13), w = far * .03; if (D3 < e) push(lods[0].b, D, i * 24, 1); else if (D3 < e + w) pushK(lods[0].b, D, i * 24, (e + w - D3) / w); continue; }      // small things end at slightly different distances, so few of them are half there at a time
        const dd = D3 / Math.max(.75, Math.min(1.25, s)), cur = t.now[i], fresh = t.seen[i] < tick - 2 || cur === 9; let k = 0; for (; k < NL; k++) if (dd < lods[k].far * (k === cur ? 1.05 : k < cur ? .97 : 1)) break; t.seen[i] = tick;
        if (k !== cur) { if (fresh) t.fd[i] = 0; else { t.was[i] = cur; t.fd[i] = 1; } t.now[i] = k; } else if (fresh) t.fd[i] = 0;
        if (t.fd[i] > 0) { const f = t.fd[i] = Math.max(0, t.fd[i] - step); if (f > 0) { fading++; const w = t.was[i]; if (w < NL) push(lods[w].b, D, i * 24, Math.max(.001, f)); else ic = card(t, i, f, ic); if (k < NL) push(lods[k].b, D, i * 24, Math.min(-.001, f - 1)); else ic = card(t, i, Math.min(-.001, f - 1), ic); continue; } }
        if (k < NL) push(lods[k].b, D, i * 24, 1); else ic = card(t, i, 1, ic);
      }
      for (const l of lods) flush(l); if (t.sh) flush(t.sh, shC);
    }
    if (imp) { imp.m.geometry.instanceCount = ic; imp.m.visible = ic > 0; for (const a of [imp.p, imp.q, imp.c]) { a.clearUpdateRanges(); a.addUpdateRange(0, ic * 4); a.needsUpdate = true; } }
    return true;
  }
  function card(t, i, f, ic) { if (!imp || ic >= imp.cap) return ic; const o = ic * 4, k = i * 4, d = i * 24, P = imp.p.array, q = imp.q.array, C = imp.c.array; P[o] = t.R[k]; P[o + 1] = t.R[k + 1]; P[o + 2] = t.R[k + 2]; P[o + 3] = t.R[k + 3]; q[o] = Math.atan2(t.D[d + 8], t.D[d + 10]); q[o + 1] = t.irow; q[o + 2] = f; q[o + 3] = Math.floor(t.ih * 100) + clamp(t.D[d + 23], 0, 1) * .49; C[o] = t.D[d + 16]; C[o + 1] = t.D[d + 17]; C[o + 2] = t.D[d + 18]; C[o + 3] = t.icy; return ic + 1; }

  for (const k in land.veg) addType(k, land.veg[k]);
  return { mats, deps, types, addType, shoot, update, group, snap() { for (const t of types) { t.fd.fill(0); } fading = 0; }, stats: () => types.map(t => [t.name, t.lods.map(l => l.b.n), t.sh?.b.n]), get imp() { return imp; } };
}
