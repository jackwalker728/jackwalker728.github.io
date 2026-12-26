/* Living pictures: a picture from the world plus its depth, so the view shifts like a real space when the pointer, the phone or the page moves.
   <div class="live" data-depth="x-d.webp"><img …></div>   The <img> stays as it is; a canvas with the same picture fades in over it once it is ready.
   g = nearness: 1 is right in front of the camera, 0 is the sky. Everything moves by (g - focus). */
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, ease = t => t * t * (3 - 2 * t), touch = matchMedia("(hover:none)").matches;
export const calm = () => document.documentElement.classList.contains("no-motion") || matchMedia("(prefers-reduced-motion:reduce)").matches;

/* one shared pointer: -1..1 over the window, eased by every picture on its own */
export const pointer = { x: 0, y: 0, at: -1e9, px: 0, py: 0 };
addEventListener("pointermove", e => { if (e.pointerType === "touch") return; pointer.x = e.clientX / innerWidth * 2 - 1; pointer.y = e.clientY / innerHeight * 2 - 1; pointer.px = e.clientX; pointer.py = e.clientY; pointer.at = performance.now(); wake(); }, { passive: true });
/* phones: tilting looks around (where the browser gives the sensor without asking) */
if (touch && window.DeviceOrientationEvent && typeof DeviceOrientationEvent.requestPermission !== "function") { let b0 = null, g0 = null; addEventListener("deviceorientation", e => { if (e.beta == null) return; if (b0 === null) { b0 = e.beta; g0 = e.gamma; } b0 += (e.beta - b0) * .004; g0 += (e.gamma - g0) * .004; pointer.x = clamp((e.gamma - g0) / 16, -1, 1); pointer.y = clamp((e.beta - b0) / 16, -1, 1); pointer.at = performance.now(); wake(); }, { passive: true }); }

/* one frame loop for all of them; it stops when nothing moves */
const all = new Set(); let raf = 0, last = 0;
function wake() { if (!raf && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); } }
function loop(t) { raf = 0; const dt = Math.min(.05, (t - last) / 1000) || .016; last = t; let busy = false; for (const l of all) if (l.on) busy = l.frame(t / 1000, dt) || busy; if (busy && !document.hidden) raf = requestAnimationFrame(loop); }
document.addEventListener("visibilitychange", wake); addEventListener("scroll", wake, { passive: true });

const VS = `#version 300 es
in vec2 a; out vec2 v; void main(){ v = a * .5 + .5; gl_Position = vec4(a, 0., 1.); }`;
/* Walk along the view ray from near to far until it meets the depth of the picture. Where the ray slips in behind the edge of something, the
   picture has no colour for what is hidden there: then the background right next to that edge is used, so edges stay clean instead of smearing. */
const FS = (steps) => `#version 300 es
precision highp float; precision highp sampler2D; in vec2 v; out vec4 o;
uniform sampler2D uA, uAd, uB, uBd, uT; uniform vec4 uFa, uFb, uTr; uniform vec2 uShift; uniform float uZoom, uZoomB, uFocus, uMix, uTg, uTa, uShade; uniform vec3 uTc;
vec2 at(vec2 p, float g, float z){ return (p - .5 - uShift * (g - uFocus)) / (1. + z * (.25 + g)) + .5; }
vec3 hit(sampler2D c, sampler2D d, vec4 f, float z, out float G){
  const float s = 1. / float(${steps}); vec2 px = 1. / vec2(textureSize(c, 0)), q = vec2(0.), free = at(v, 0., z) * f.xy + f.zw, away = vec2(0.); float g = 1.; bool behind = false, found = false;
  for (int i = 0; i <= ${steps}; i++) {
    q = at(v, g, z) * f.xy + f.zw; float D = textureLod(d, q, 0.).r;
    if (D >= g) { if (!behind) { float a = min(1., g + s), b = g; for (int k = 0; k < 6; k++) { float m = (a + b) * .5; vec2 r = at(v, m, z) * f.xy + f.zw; if (textureLod(d, r, 0.).r >= m) b = m; else a = m; }
        vec2 r = at(v, b, z) * f.xy + f.zw; float E = textureLod(d, r, 0.).r; if (E - b < .02) { q = r; G = E; found = true; break; }
        free = at(v, a, z) * f.xy + f.zw; away = free - r; behind = true; }
      else if (D - g < .02 + s * .2) { G = D; found = true; break; } }
    else behind = false;
    g -= s; }
  if (!found) { if (behind) { float l = length(away / px); q = free + (l > 1e-4 ? away / l * 3.5 : vec2(0.)); } else q = at(v, 0., z) * f.xy + f.zw; G = textureLod(d, q, 0.).r; }
  return textureLod(c, q, max(0., log2(fwidth(v.x) * f.x / px.x) - .3)).rgb; }      // one level of detail for the whole picture: neighbours can look at far apart places
void main(){
  float Ga, Gb; vec3 k = hit(uA, uAd, uFa, uZoom, Ga);
  if (uMix > 0.) { vec3 b = hit(uB, uBd, uFb, uZoomB, Gb); float e = uMix * 1.5, w = smoothstep(e - .5, e, 1. - max(Ga, Gb) * .999); k = mix(b, k, w * step(uMix, .9999)); }      // the new place arrives from close by to far away
  if (uTa > 0.) { vec2 t = (at(v, uTg, uZoom * 1.15) - uTr.xy) / uTr.zw; if (t.x > 0. && t.x < 1. && t.y > 0. && t.y < 1.) { float a = texture(uT, t).a * (1. - smoothstep(uTg - .012, uTg + .012, Ga)) * uTa; k = mix(k, mix(uTc, k, .07), a); } }
  o = vec4(k * (1. - uShade), 1.); }`;
const PV = `#version 300 es
in vec2 a; in vec4 i; in vec4 j; uniform vec2 uAsp, uShift; uniform float uFocus, uFly; out vec2 u; out vec3 s; out float h;
void main(){ if (uFly > .5) { vec2 p = i.xy + uShift * (i.z - uFocus) + a * i.w * 3.4 * uAsp; u = a; h = j.z; s = vec3(p, i.z); gl_Position = vec4(p * 2. - 1., 0., 1.); return; } float c = cos(j.x), n = sin(j.x), f = cos(j.y); vec2 q = a * i.w * vec2(1., .72); q = vec2(q.x * c - q.y * n, q.x * n + q.y * c); q.y *= .35 + .65 * abs(f); vec2 p = i.xy + uShift * (i.z - uFocus) + q * uAsp; u = a; h = .94 + .06 * f; s = vec3(p, i.z); gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
const PF = `#version 300 es
precision highp float; in vec2 u; in vec3 s; in float h; uniform sampler2D uAd; uniform vec4 uFa; uniform vec2 uShift; uniform float uFocus, uFade, uFly; uniform vec3 uCol; out vec4 o;
void main(){ if (uFly > .5) { float r = length(u), D = texture(uAd, (s.xy - uShift * (s.z - uFocus)) * uFa.xy + uFa.zw).r; if (r > 1. || D > s.z + .02) discard; o = vec4(vec3(1., .85, .45) * (exp(-r * r * 46.) * 1.3 + exp(-r * r * 6.) * .22 * (1. - r)) * h * uFade, 0.); return; } float r = length(u * vec2(1., 1. + .35 * u.x)); if (r > 1.) discard; float D = texture(uAd, (s.xy - uShift * (s.z - uFocus)) * uFa.xy + uFa.zw).r; if (D > s.z + .02) discard; float a = smoothstep(1., .72, r) * uFade; o = vec4(uCol * h * a, a); }`;

const shader = (gl, t, s) => { const q = gl.createShader(t); gl.shaderSource(q, s); gl.compileShader(q); return q; };
const program = (gl, v, f) => { const p = gl.createProgram(), a = shader(gl, gl.VERTEX_SHADER, v), b = shader(gl, gl.FRAGMENT_SHADER, f); gl.attachShader(p, a); gl.attachShader(p, b); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error("living picture: " + (gl.getShaderInfoLog(a) || gl.getShaderInfoLog(b) || gl.getProgramInfoLog(p))); const U = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const u = gl.getActiveUniform(p, i); U[u.name] = gl.getUniformLocation(p, u.name); } return { p, U }; };
const load = src => new Promise((ok, no) => { const i = new Image(); i.decoding = "async"; i.onload = () => ok(i); i.onerror = () => no(new Error(src)); i.src = src; });
const decoded = async img => { if (!img.complete || !img.naturalWidth) await new Promise((ok, no) => { img.addEventListener("load", ok, { once: true }); img.addEventListener("error", no, { once: true }); }); await img.decode?.().catch(() => { }); return img; };

export class Living {
  /* el: the .live element. o: { shift: how far things move (share of the width), focus, drift, petals, title: element whose text stands in the scene, titleG, dolly: scroll moves into the picture } */
  constructor(el, o = {}) { this.el = el; this.o = { shift: .024, focus: .28, drift: .22, petals: 0, dolly: .16, ...o }; this.x = this.y = 0; this.zoom = 0; this.on = false; this.mix = 0; this.shade = 0; this.dirty = true; this.over = 1 + 2.3 * this.o.shift; this.frameImg(); this.ready = this.start().catch(e => { console.warn(e.message || e); this.stop(); }); }
  /* the still picture gets exactly the crop of the moving one, so nothing jumps when the canvas takes over */
  frameImg() { const i = this.el.querySelector("img"); i.style.transformOrigin = getComputedStyle(i).objectPosition; i.style.transform = `scale(${this.over})`; }
  depthURL(img) { const s = img.currentSrc || img.src; return this.o.depth?.(s) || s.replace(/(-\d+)?\.webp(\?.*)?$/, "-d.webp$2"); }
  async start() {
    const img = this.el.querySelector("img"); await decoded(img); const c = this.cv = document.createElement("canvas"); c.setAttribute("aria-hidden", "true"); const gl = this.gl = c.getContext("webgl2", { antialias: false, alpha: false, depth: false, powerPreference: "high-performance" }); if (!gl) throw new Error("no WebGL2, pictures stay still");
    const dep = await load(this.depthURL(img)); this.steps = touch ? 20 : 32; this.main = program(gl, VS, FS(this.steps)); this.quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    this.vao = gl.createVertexArray(); gl.bindVertexArray(this.vao); gl.enableVertexAttribArray(gl.getAttribLocation(this.main.p, "a")); gl.vertexAttribPointer(gl.getAttribLocation(this.main.p, "a"), 2, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null);
    this.A = this.B = this.upload(img, dep); if (this.o.petals && !calm()) this.makePetals(this.o.petals);
    c.addEventListener("webglcontextlost", e => { e.preventDefault(); this.stop(); });
    this.size(); if (this.o.title) await this.titleTexture(); this.el.append(c); this.draw(); requestAnimationFrame(() => this.el.classList.add("is-live"));
    new ResizeObserver(() => { this.size(); if (this.o.title) this.titleTexture(); this.dirty = true; wake(); }).observe(this.el);
    new IntersectionObserver(e => { this.on = e[0].isIntersecting; this.dirty = true; wake(); }, { rootMargin: "80px" }).observe(this.el); all.add(this); wake();
  }
  stop() { all.delete(this); this.cv?.remove(); this.el.classList.remove("is-live"); this.dead = true; }
  tex(src, mip, hard) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : hard ? gl.NEAREST : gl.LINEAR], [gl.TEXTURE_MAG_FILTER, hard ? gl.NEAREST : gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b); if (mip) gl.generateMipmap(gl.TEXTURE_2D); return t; }
  upload(img, dep) { const [px, py] = (getComputedStyle(img.isConnected ? img : this.el.querySelector("img")).objectPosition || "50% 50%").split(" ").map(parseFloat); return { c: this.tex(img, true), d: this.tex(dep, false, true), w: img.naturalWidth, h: img.naturalHeight, px: px / 100, py: py / 100 }; }
  /* same cropping as object-fit: cover, a little closer so the edges never show */
  fit(p) { const over = this.over, a = this.w / this.h, b = p.w / p.h, sx = (a > b ? 1 : a / b) / over, sy = (a > b ? b / a : 1) / over; return [sx, sy, (1 - sx) * p.px, (1 - sy) * (1 - p.py)]; }
  size() { this.frameImg(); const r = this.box = this.el.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, touch ? 1.6 : 1.5, 2300 / Math.max(r.width, 1)); this.w = Math.max(2, Math.round(r.width * d)); this.h = Math.max(2, Math.round(r.height * d)); this.dpr = d; if (this.cv.width !== this.w || this.cv.height !== this.h) { this.cv.width = this.w; this.cv.height = this.h; } }
  /* the title is real text on the page; the same letters, same place, are drawn into the scene */
  async titleTexture() {
    const t = this.o.title, gl = this.gl, words = getComputedStyle(t).textTransform === "uppercase" ? t.textContent.trim().toUpperCase() : t.textContent.trim(), box = this.el.getBoundingClientRect(), r = t.getBoundingClientRect(), s = getComputedStyle(t); await document.fonts.load(`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`, t.textContent).catch(() => { }); if (!r.width) return;
    const d = Math.min(2, devicePixelRatio || 1), pad = .12 * r.height, c = document.createElement("canvas"); c.width = Math.ceil((r.width + 2 * pad) * d); c.height = Math.ceil((r.height + 2 * pad) * d); const x = c.getContext("2d"); x.scale(d, d); x.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; if ("letterSpacing" in x) x.letterSpacing = s.letterSpacing === "normal" ? "0px" : s.letterSpacing; x.fillStyle = "#fff"; x.textBaseline = "alphabetic"; const m = x.measureText(words), fs = parseFloat(s.fontSize), base = pad + r.height / 2 + (m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2; x.fillText(words, pad, base);
    if (this.T) gl.deleteTexture(this.T.t); this.T = { t: this.tex(c, true), r: [(r.left - box.left - pad) / box.width, 1 - (r.bottom - box.top + pad) / box.height, (r.width + 2 * pad) / box.width, (r.height + 2 * pad) / box.height] }; this.dirty = true;
  }
  makePetals(n) {
    const gl = this.gl; this.pet = program(gl, PV, PF); this.pd = Array.from({ length: n }, () => ({ x: Math.random(), y: Math.random(), g: .12 + Math.random() ** 1.6 * .9, r: Math.random() * 6.3, f: Math.random() * 6.3, vr: (Math.random() - .5) * 1.6, vf: 1 + Math.random() * 2.6, vx: 0, vy: 0, s: .7 + Math.random() * .6 })); this.pb = new Float32Array(n * 8);
    this.pvao = gl.createVertexArray(); gl.bindVertexArray(this.pvao); const q = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, q); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); const a = gl.getAttribLocation(this.pet.p, "a"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    this.pi = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.pi); gl.bufferData(gl.ARRAY_BUFFER, this.pb.byteLength, gl.DYNAMIC_DRAW); ["i", "j"].forEach((k, z) => { const l = gl.getAttribLocation(this.pet.p, k); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 4, gl.FLOAT, false, 32, z * 16); gl.vertexAttribDivisor(l, 1); }); gl.bindVertexArray(null);
  }
  /* what drifts through the air: "petals" by day, "fireflies" at night */
  air(kind) { this.airTo = kind; if (!this.airNow) { this.airNow = kind; this.airK = 1; } wake(); }
  petals(t, dt) {
    if (this.airTo && this.airTo !== this.airNow) { this.airK -= dt * 1.6; if (this.airK <= 0) { this.airK = 0; this.airNow = this.airTo; } } else this.airK = Math.min(1, (this.airK ?? 1) + dt * 1.6); const fly = this.airNow === "fireflies";
    const b = this.pb, box = this.el.getBoundingClientRect(), mx = (pointer.px - box.left) / box.width, my = 1 - (pointer.py - box.top) / box.height, gust = performance.now() - pointer.at < 200 ? 1 : 0, dx = (pointer.px - (this.lx ?? pointer.px)) / box.width / Math.max(dt, .008), dy = -(pointer.py - (this.ly ?? pointer.py)) / box.height / Math.max(dt, .008); this.lx = pointer.px; this.ly = pointer.py; const asp = this.w / this.h;
    this.pd.forEach((p, i) => { if (gust) { const ex = (p.x - mx) * asp, ey = p.y - my, w = Math.exp(-(ex * ex + ey * ey) * 26) * dt * 7; p.vx += clamp(dx, -3, 3) * w; p.vy += clamp(dy, -3, 3) * w; } p.vx *= Math.exp(-dt * 1.5); p.vy *= Math.exp(-dt * 1.5); if (fly) { p.x += (Math.sin(t * .5 + p.f) * .012 + p.vx * .6) * dt; p.y += (Math.cos(t * .43 + p.r) * .011 + p.vy * .6 + (p.y > .62 ? -.03 : p.y < .05 ? .03 : 0)) * dt; p.x = p.x < -.05 ? 1.04 : p.x > 1.05 ? -.04 : p.x; b.set([p.x, p.y, p.g, (.0035 + .0065 * p.g) * p.s, 0, 0, Math.max(0, Math.sin(t * (.5 + p.s * .5) + p.f * 3)) ** 2, 0], i * 8); return; } const k = .35 + p.g; p.x += (-.030 * k + Math.sin(t * .7 + p.f) * .006 + p.vx) * dt; p.y += (-.052 * k + Math.sin(t * 1.1 + p.r) * .010 + p.vy) * dt; p.r += (p.vr + p.vx * 6) * dt; p.f += p.vf * dt; if (p.y < -.06) { p.y = 1.05; p.x = Math.random() * 1.2; } if (p.y > 1.12) p.y = -.04; if (p.x < -.06) p.x = 1.05; if (p.x > 1.24) p.x = -.04; b.set([p.x, p.y, p.g, (.0030 + .0085 * p.g * p.g) * p.s, p.r, p.f, 0, 0], i * 8); });
  }
  /* css transform for a page element that stands at nearness g; its transform-origin must be the middle of the picture */
  place(g) { const r = this.box || this.el.getBoundingClientRect(), k = g - this.o.focus, s = 1 + (this.zoom || 0) * (.25 + g); return `translate3d(${((this.sx || 0) * k * r.width).toFixed(2)}px,${(-(this.sy || 0) * k * r.height).toFixed(2)}px,0) scale(${s.toFixed(4)})`; }
  /* go to another picture: near things change first. fly = how far the camera moves (0: same place, other light) */
  async go(img, fly = 1) { this.fly = fly; const id = this.goId = (this.goId || 0) + 1; await decoded(img); const dep = await load(this.depthURL(img)); if (id !== this.goId || this.dead) return; if (this.mix) this.land(); this.B = this.upload(img, dep); this.mix = calm() ? 1 : 1e-4; if (this.mix === 1) this.land(); this.dirty = true; wake(); }
  land() { const gl = this.gl; if (this.B === this.A) return; gl.deleteTexture(this.A.c); gl.deleteTexture(this.A.d); this.A = this.B; this.mix = 0; }
  frame(t, dt) {
    const quiet = calm(), idle = performance.now() - pointer.at > 2600, r = this.el.getBoundingClientRect(), d = this.o.drift; let tx = quiet ? 0 : idle ? Math.sin(t * .42) * d : clamp(pointer.x, -1, 1), ty = quiet ? 0 : idle ? Math.sin(t * .33 + 1.2) * d * .6 : clamp(pointer.y, -1, 1); if (!quiet && !this.o.drift && idle && touch) tx = ty = 0;
    const k = 1 - Math.exp(-dt * (idle ? 1.6 : 5)), ox = this.x, oy = this.y; this.x += (tx - this.x) * k; this.y += (ty - this.y) * k; const passed = clamp(-r.top / Math.max(r.height, 1), -1, 1), z = quiet ? 0 : this.o.scroll === "through" ? passed * this.o.dolly : Math.max(0, passed) * this.o.dolly; let busy = Math.abs(this.x - ox) + Math.abs(this.y - oy) > 2e-5 || Math.abs(z - this.zoom) > 1e-4; this.zoom = z; this.scrollY = quiet ? 0 : clamp((r.top + r.height / 2 - innerHeight / 2) / innerHeight, -1, 1);
    if (this.mix > 0) { this.mix = Math.min(1, this.mix + dt / 1.5); busy = true; } if (this.pd && !quiet) { this.petals(t, dt); busy = true; } if (!quiet && idle && d) busy = true;
    if (busy || this.dirty) { this.draw(); this.dirty = false; } if (this.mix >= 1) { this.land(); this.dirty = true; busy = true; } this.o.moved?.(this.x, this.y, this.zoom); return busy;
  }
  draw() {
    const gl = this.gl, { p, U } = this.main, sh = this.o.shift, sx = -this.x * sh, sy = this.y * sh * .62 + (this.o.scroll === "through" ? (this.scrollY || 0) * sh * 1.3 : 0) * (this.w / this.h), m = this.mix, e = ease(m); this.sx = sx; this.sy = sy; gl.viewport(0, 0, this.w, this.h); gl.disable(gl.BLEND); gl.useProgram(p); gl.bindVertexArray(this.vao);
    [[this.A.c, "uA"], [this.A.d, "uAd"], [this.B.c, "uB"], [this.B.d, "uBd"], [this.T?.t || this.A.c, "uT"]].forEach(([t, n], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(U[n], i); });
    gl.uniform4fv(U.uFa, this.fit(this.A)); gl.uniform4fv(U.uFb, this.fit(this.B)); gl.uniform2f(U.uShift, sx, sy); gl.uniform1f(U.uFocus, this.o.focus); gl.uniform1f(U.uZoom, this.zoom + e * .34 * (this.fly ?? 1)); gl.uniform1f(U.uZoomB, m ? this.zoom - (1 - e) * .16 * (this.fly ?? 1) : 0); gl.uniform1f(U.uMix, m); gl.uniform1f(U.uShade, this.shade); gl.uniform1f(U.uTa, this.T ? 1 : 0); gl.uniform1f(U.uTg, this.o.titleG || .16); if (this.T) gl.uniform4fv(U.uTr, this.T.r); gl.uniform3f(U.uTc, 1, 1, 1); gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (this.pd && !calm()) { const { p, U } = this.pet; gl.useProgram(p); gl.bindVertexArray(this.pvao); gl.bindBuffer(gl.ARRAY_BUFFER, this.pi); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.pb); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.A.d); gl.uniform1i(U.uAd, 0); gl.uniform4fv(U.uFa, this.fit(this.A)); gl.uniform2f(U.uShift, sx, sy); gl.uniform1f(U.uFocus, this.o.focus); gl.uniform2f(U.uAsp, 1, this.w / this.h); gl.uniform1f(U.uFly, this.airNow === "fireflies" ? 1 : 0); gl.uniform1f(U.uFade, .92 * (this.airK ?? 1) * (1 - this.shade)); gl.uniform3f(U.uCol, 1, .83, .90); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, this.pd.length); }
    gl.bindVertexArray(null);
  }
}
