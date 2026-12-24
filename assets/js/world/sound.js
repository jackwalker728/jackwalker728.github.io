/* All sound is synthesised: engine, tyres, footsteps, and a landscape you can hear. Water gets louder as you walk towards it, birds sing by day, crickets by night. */
export function makeSound(A) {
  let ctx = null, bus = null, nb = null, eng = null, amb = null, birdT = 2, crickT = 1, fireT = .3; const gain = v => { const g = ctx.createGain(); g.gain.value = v; return g; };
  function ready() {
    if (ctx) return ctx.state === "running"; if (!A.ctx || !A.bus) return false; ctx = A.ctx; bus = A.bus;
    nb = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate); const d = nb.getChannelData(0); let b = 0; for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; b = b * .72 + w * .28; d[i] = b * 1.8; }
    const mk = (type, f, q, v = 0) => { const n = loopNoise(type, f, q), g = gain(v); n.f.connect(g).connect(bus); return { f: n.f, g }; };
    amb = { wind: mk("lowpass", 320, .7, .015), fall: mk("lowpass", 900, .4), fallHi: mk("bandpass", 2600, .5), wave: mk("lowpass", 520, .5), brook: mk("bandpass", 1500, .9) }; return ctx.state === "running";
  }
  function loopNoise(type, fq, q) { const s = ctx.createBufferSource(); s.buffer = nb; s.loop = true; const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = fq; f.Q.value = q; s.connect(f); s.start(0, Math.random() * 2.5); return { s, f }; }
  const out = pan => { if (!ctx.createStereoPanner) return bus; const p = ctx.createStereoPanner(); p.pan.value = pan ?? Math.random() * 1.6 - .8; p.connect(bus); return p; };
  function engineOn(v) {
    if (!ready() || eng) return; const o1 = ctx.createOscillator(), o2 = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = gain(0); o1.type = "sawtooth"; o2.type = "sine"; f.type = "lowpass"; f.frequency.value = 300; f.Q.value = 1.5; o1.connect(f); o2.connect(f); f.connect(g).connect(bus); o1.start(); o2.start();
    const tyre = loopNoise("bandpass", 1300, 1.4), tg = gain(0); tyre.f.connect(tg).connect(bus); const road = loopNoise("lowpass", 200, .5), rg = gain(0); road.f.connect(rg).connect(bus); eng = { o1, o2, f, g, tyre, tg, road, rg, base: v.kind === "bike" ? 62 : 40, bike: v.kind === "bike" };
  }
  function engine(v) {
    if (!eng || !ctx) return; const t = ctx.currentTime, sp = Math.min(1.4, Math.abs(v.speed) / v.maxS), th = Math.max(0, v.thr || 0), fr = eng.base * (1 + sp * 2.1 + th * .2) * (1 + Math.sin(t * 7) * .004);
    eng.o1.frequency.setTargetAtTime(fr, t, .09); eng.o2.frequency.setTargetAtTime(fr * .5, t, .09); eng.f.frequency.setTargetAtTime(220 + sp * (eng.bike ? 1100 : 800) + th * 300, t, .12); eng.g.gain.setTargetAtTime((eng.bike ? .035 : .05) + sp * .045 + th * .03, t, .12); eng.tg.gain.setTargetAtTime(v.slip > 5 ? Math.min(.09, (v.slip - 5) * .015) : 0, t, .06); eng.rg.gain.setTargetAtTime(v.air ? 0 : sp * .08, t, .2);
  }
  function engineOff() { if (!eng) return; const e = eng, t = ctx.currentTime; eng = null; [e.g, e.tg, e.rg].forEach(g => g.gain.setTargetAtTime(0, t, .12)); setTimeout(() => [e.o1, e.o2, e.tyre.s, e.road.s].forEach(n => { try { n.stop(); } catch (_) { } }), 900); }
  const ST = { road: [1500, 1.6, .13, .06], stone: [1900, 1.6, .13, .06], wood: [620, 2.2, .17, .08], grass: [900, .7, .1, .1], sand: [1300, .5, .09, .13], snow: [2400, .6, .1, .12], water: [700, .8, .16, .2], ice: [2800, 2, .08, .05] };
  function step(surf, k) { if (!ready()) return; const [fq, q, vol, d] = ST[surf] || ST.grass, t = ctx.currentTime, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = gain(0); s.buffer = nb; s.playbackRate.value = .8 + Math.random() * .4; f.type = "bandpass"; f.frequency.value = fq * (.85 + Math.random() * .3); f.Q.value = q; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol * (.5 + k * .5), t + .006); g.gain.exponentialRampToValueAtTime(.0005, t + d); s.connect(f).connect(g).connect(bus); s.start(t, Math.random() * 2, d + .02); }
  const chirp = (o, s, d, f0, f1, v, type = "sine") => { const c = ctx.createOscillator(), g = gain(0); c.type = type; c.frequency.setValueAtTime(f0, s); c.frequency.exponentialRampToValueAtTime(f1, s + d); g.gain.setValueAtTime(0, s); g.gain.linearRampToValueAtTime(v, s + d * .25); g.gain.exponentialRampToValueAtTime(.0003, s + d); c.connect(g).connect(o); c.start(s); c.stop(s + d + .02); };
  function bird(kind) { const t = ctx.currentTime + .02, o = out(), v = .006 + Math.random() * .011; if (kind === 2) { for (let i = 0; i < 2; i++) chirp(o, t + i * .34, .28, 1250 + Math.random() * 80, 880, v * 1.3, "triangle"); return; } const n = 2 + Math.floor(Math.random() * 4), f = 2500 + Math.random() * 1700; for (let i = 0; i < n; i++) { const u = Math.random() < .5; chirp(o, t + i * (.09 + Math.random() * .05), .07 + Math.random() * .05, f * (u ? .85 : 1.15), f * (u ? 1.2 : .82), v); } }
  function cricket() { const t = ctx.currentTime, o = out(), f0 = 4200 + Math.random() * 600; for (let i = 0; i < 3; i++) chirp(o, t + i * .045, .035, f0, f0 * 1.01, .011); }
  /* e: { night, speed, falls (0..1), sea, brook, birds (0..1), reg, fire, sky } */
  function ambience(dt, e) {
    if (!ready()) return; const t = ctx.currentTime, w = (g, v, k = .5) => g.g.gain.setTargetAtTime(v, t, k); w(amb.wind, .014 + Math.min(.05, e.speed * .0018) + (e.sky ? .035 : 0) + (e.reg === 5 || e.reg === 3 ? .014 : 0)); amb.wind.f.frequency.setTargetAtTime(260 + e.speed * 14 + (e.sky ? 200 : 0) + Math.sin(t * .4) * 60, t, .6);
    w(amb.fall, e.falls * .2); w(amb.fallHi, e.falls * e.falls * .07); w(amb.wave, e.sea * (.045 + .035 * Math.sin(t * .75) * Math.sin(t * .31))); w(amb.brook, e.brook * .028);
    if ((birdT -= dt) <= 0) { birdT = 1.2 + Math.random() * 4.2 / Math.max(.25, e.birds); if (e.birds > .1 && e.night < .5 && Math.random() < e.birds + .2) bird(e.reg === 2 ? 2 : 1); }
    if ((crickT -= dt) <= 0) { crickT = .7 + Math.random() * .9; if (e.night > .5 && e.reg !== 5 && e.reg !== 3) cricket(); }
    if (e.fire > .05 && (fireT -= dt) <= 0) { fireT = .05 + Math.random() * .22; const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = gain(0); s.buffer = nb; f.type = "highpass"; f.frequency.value = 1800 + Math.random() * 2500; g.gain.setValueAtTime(e.fire * .09 * Math.random(), t); g.gain.exponentialRampToValueAtTime(.0004, t + .035); s.connect(f).connect(g).connect(bus); s.start(t, Math.random() * 2, .05); }
  }
  return { engineOn, engine, engineOff, step, ambience };
}
