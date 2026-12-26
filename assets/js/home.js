/* The portfolio page. Texts come from data/content.js, pictures from the world (assets/media/scenes), the moving pictures from living.js. */
import { Living, calm } from "./living.js";
const { C, A, $, $$, esc, toast } = Jack, P = C.profile, H = C.home, tall = matchMedia("(max-aspect-ratio: 3/5)"), hover = matchMedia("(hover:hover)").matches, clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const NEAT = { top: "velvet", pants: "beige", shoes: "brown", hat: "none", glasses: "none", neck: "none", hand: "none" }, LOOK = (() => { try { return { ...NEAT, ...JSON.parse(localStorage.getItem("jack.look") || "{}") }; } catch (e) { return NEAT; } })();      // the outfit chosen here is worn in the 3D world too
/* run f once, shortly before the element scrolls into view */
const soon = (el, f, m = "700px") => { const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { o.disconnect(); f(); } }, { rootMargin: m }); o.observe(el); };

const DEV = location.search.includes("debug"); if (DEV) window.__home = { get scene() { return scene; }, get jack() { return jack; } };

/* ---------- top bar and small menu ---------- */
const flat3 = () => document.documentElement.classList.contains("flat"), bar = $("#bar"), hero = $("#top"), flight = $("#flight"), menu = v => { document.body.classList.toggle("menu", v); $("#menu").setAttribute("aria-expanded", v); };
new IntersectionObserver(e => { const past = !e[0].isIntersecting; document.body.classList.toggle("past", past); if (past || flat3()) bar.classList.toggle("solid", past); }, { rootMargin: "-68px 0px 0px" }).observe(flight);
$("#menu").onclick = () => menu(!document.body.classList.contains("menu")); $("#sheet").addEventListener("click", () => menu(false)); addEventListener("keydown", e => { if (e.key === "Escape") menu(false); });
{ const L = Object.fromEntries($$("nav a[href^='#']", bar).map(a => [a.hash.slice(1), a])), o = new IntersectionObserver(es => es.forEach(e => { if (!e.isIntersecting) return; for (const k in L) L[k].removeAttribute("aria-current"); L[e.target.id === "levels" ? "projects" : e.target.id]?.setAttribute("aria-current", "true"); }), { rootMargin: "-45% 0px -54%" }); ["top", "levels", ...Object.keys(L)].forEach(i => { const e = document.getElementById(i); if (e && i !== "projects" && i !== "top") o.observe(e); }); const near = new Set(), q = new IntersectionObserver(es => { for (const e of es) e.isIntersecting ? near.add(e.target) : near.delete(e.target); document.body.classList.toggle("quiet", near.size > 0); }, { rootMargin: "-72% 0px 0px" }); q.observe($("#world")); q.observe($("#flight")); }      // the question button stays out of the way of these two

/* ---------- opening: the picture, his name inside it, and himself on the ledge ---------- */
$("#tagline").textContent = P.tagline;
const SHORT = { day: "day", evening: "eve", night: "night" }, me = $("#me"), tools = $("#tools"); let jack = null, time = hero.dataset.time;
const scene = new Living($("#hero-live"), { title: $("#name"), titleG: .105, focus: .3, shift: .05, petals: tall.matches ? 10 : 18, dolly: .2, depth: s => s.replace(/home-(day|eve|night)(-m)?(-\d+)?\.webp/, "home$2-d.webp"), moved: () => { me.style.transform = scene.place(tall.matches ? .5 : .56); } });
const centre = () => { const w = me.offsetWidth; me.style.transformOrigin = `${hero.offsetWidth / 2 - me.offsetLeft + w / 2}px ${hero.offsetHeight / 2 - me.offsetTop}px`; }; centre(); addEventListener("resize", centre);      // he moves with the ledge, around the middle of the picture
const setTimes = () => { $$("[data-time]", tools).forEach(b => b.setAttribute("aria-pressed", b.dataset.time === time)); scene.air(time === "night" ? "fireflies" : "petals"); }; setTimes();
tools.addEventListener("click", e => {
  const t = e.target.closest("[data-time]")?.dataset.time; if (!t || t === time) return; time = hero.dataset.time = t; setTimes(); A.sfx("click"); jack?.setLight(t);
  const i = new Image(), px = innerWidth * devicePixelRatio, w = tall.matches ? "-m" : px > 2000 ? "-2560" : px > 1300 ? "-1920" : "-1280"; i.src = `assets/media/scenes/home-${SHORT[t]}${w}.webp`; scene.dead ? ($("#hero-m").srcset = $("#hero-img").srcset = i.src) : scene.go(i, 0);
});
import("./jack3d.js").then(async m => {
  const W = C.wardrobe, closet = $("#closet"), cb = $("#closet-btn"), eb = $("#emote"); let later;
  jack = await m.mountJack3D(me, { wardrobe: W, look: LOOK, light: time, room: .3, onPoke: () => { A.sfx("boing"); clearTimeout(later); later = setTimeout(mark, 500); } }); me.classList.add("is-3d");
  const hit = document.createElement("button"); hit.className = "hit"; hit.setAttribute("aria-label", "Change Jagadeesan's outfit"); hit.onclick = () => jack.poke(); me.append(hit);
  const SLOTS = [["top", "Top", W.tops], ["pants", "Trousers", W.pants], ["shoes", "Shoes", W.shoes], ["hat", "Hat", W.hats], ["glasses", "Glasses", W.glasses], ["neck", "Neck", W.neck], ["hand", "Holding", W.hand]];
  closet.innerHTML = `<dl>${SLOTS.map(([k, t, l]) => `<dt>${t}</dt><dd>${l.map(i => `<button data-slot="${k}" data-id="${i.id}">${esc(i.name)}</button>`).join("")}</dd>`).join("")}</dl>`;
  const mark = () => { const l = jack.look; try { localStorage.setItem("jack.look", JSON.stringify(l)); } catch (e) { } $$("button", closet).forEach(b => b.setAttribute("aria-pressed", l[b.dataset.slot] === b.dataset.id)); }; mark();
  const open = v => { closet.hidden = !v; cb.setAttribute("aria-expanded", v); }; cb.hidden = eb.hidden = false; cb.onclick = () => { open(closet.hidden); A.sfx("click"); }; addEventListener("keydown", e => { if (e.key === "Escape") open(false); }); hero.addEventListener("pointerdown", e => { if (!closet.hidden && !e.target.closest("#closet, #closet-btn, .hit")) open(false); });
  closet.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; jack.setLook({ [b.dataset.slot]: b.dataset.id }); A.sfx("click"); mark(); });
  eb.onclick = () => { const e = jack.emote(); A.sfx("pop"); if (e) toast(e[2]); }; addEventListener("jack:say", e => jack.say(e.detail));
}).catch(e => { console.warn("the 3D figure could not start", e); me.innerHTML = `<img src="assets/media/me/velvet.webp" alt="Jagadeesan" style="height:100%;margin:0 auto">`; me.classList.add("is-3d"); });

/* ---------- quit: every title screen needs one ---------- */
{ const q = $("#quit"); let n = 0; q.onclick = () => { if (n < 2) { q.textContent = H.quit[n]; jack?.emote(["huh", "cry"][n]); A.sfx("deny"); } if (++n === 2) q.disabled = true; }; }

/* ---------- the ride: scrolling dives through the picture to the small planet and drives him past the billboards ---------- */
const by = id => C.projects.find(p => p.id === id), engine = p => [[/unity/i, "Unity"], [/unreal/i, "Unreal Engine 5"], [/html5/i, "Web"], [/roblox/i, "Roblox"]].find(e => e[0].test(p.engine))?.[1] || p.status, RIDE = H.ride.map(by);
let ride = null; {
  const dive = $("#dive"), intro = $("#intro"), box = $("#ride"), plate = $("#plate"), inn = $("#over-in"), out = $("#over-out"), hud = $("#hud"), kmh = $("#kmh"), kmhu = $("#kmhu"), coins = $("#coins"), track = $("#track"), say = $("#say"), wait = $("#loading"), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const flat = v => { document.documentElement.classList.toggle("flat", v); }, want3 = () => !calm() && !!document.createElement("canvas").getContext("webgl2"); let mod = null, len = 1, view = innerHeight; if (!want3()) flat(true);
  const measure = () => { view = box.offsetHeight; len = flight.offsetHeight - view; }; measure(); addEventListener("resize", measure);
  /* where the page stands, in screens (0 = top) */
  const pos = () => clamp(-flight.getBoundingClientRect().top / Math.max(1, len), 0, 1) * mod.SCREENS, to = (s, smooth = true) => scrollTo({ top: flight.offsetTop + s / mod.SCREENS * len, behavior: smooth && !calm() ? "smooth" : "auto" });
  track.innerHTML = RIDE.map((p, i) => `<li><button data-k="${i + 1}"><span>${esc(p.title)}</span></button></li>`).join("") + "<i></i>"; const T = $$("button", track), dot = $("i", track); let shown = 0, lastSay = "", sayT = 0, sayAt = 0, idleN = 0, said = new Set();
  const card = k => { if (k === shown) return; shown = k; const p = RIDE[k - 1]; plate.style.setProperty("--c", p.color); plate.innerHTML = `<p class="no">${k} of ${RIDE.length}</p><h3>${esc(p.title)}</h3><p class="sum">${esc(p.summary)}</p><dl><div><dt>${engine(p) === p.status ? "Type" : "Built with"}</dt><dd>${esc(engine(p) === p.status ? p.engine.replace(/ · /g, ", ") : engine(p))}</dd></div><div><dt>Role</dt><dd>${esc(p.role)}</dd></div><div><dt>Year</dt><dd>${esc(p.year)}</dd></div></dl><button class="btn" data-id="${esc(p.id)}">Open project</button><p class="tip"><b>Tip</b> ${esc(H.tips[p.id] || "")}</p>`; T.forEach((b, i) => i === k - 1 ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current")); };
  const speak = (t, secs = 2.6) => { if (t === lastSay && sayT > 0) return; lastSay = t; sayT = secs; say.textContent = t; };
  /* the opening picture: we fly past him, into the sky */
  const plunge = s => { bar.classList.toggle("solid", s > .8); const k = clamp(s / .72, 0, 1), e = k * k; hero.style.visibility = k >= 1 ? "hidden" : ""; hero.style.opacity = 1 - sst(.62, 1, k); dive.style.transform = `scale(${1 + e * 1.5})`; me.style.scale = 1 + e * 2.6; me.style.translate = `calc(-50% - ${e * 30}vw) ${e * 38}%`; intro.style.transform = `translate3d(${-e * 40}vw, ${e * 10}vh, 0)`; intro.style.opacity = tools.style.opacity = 1 - sst(.12, .55, k); };
  const frame = o => {
    const { u, stop, near, z, w, h } = o, zt = o.zT, start = u < 4.5; box.dataset.at = z > .5 ? start ? "in" : "out" : "road";
    const sp = pos(), a = start ? sst(.55, .9, sp) * sst(.55, .92, z) : 0, b = start ? 0 : sst(.72, .97, z); inn.style.opacity = a; inn.style.transform = `perspective(900px) translate3d(0, ${(1 - z) * -30}vh, ${(1 - z) * 500}px)`; inn.style.visibility = a > .02 ? "visible" : "hidden"; out.style.opacity = b; out.style.transform = `perspective(900px) translate3d(0, 0, ${(1 - b) * -500}px)`; out.style.visibility = b > .02 ? "visible" : "hidden";
    /* the sign stands up when he arrives and falls flat when he leaves */
    if (stop) card(stop); const n = sst(.1, .75, near); plate.style.opacity = sst(.02, .3, n); plate.style.transform = `perspective(1100px) rotateX(${((1 - n) * (u > shown ? -78 : 78)).toFixed(2)}deg) rotateY(${((1 - n) * 14 + 5).toFixed(2)}deg)`; plate.style.visibility = near > .06 && z < .3 ? "visible" : "hidden";
    const road = 1 - sst(.1, .5, z); hud.style.opacity = track.style.opacity = road; hud.style.visibility = track.style.visibility = road > .02 ? "" : "hidden"; const v = Math.round(o.kmh); if (kmh.textContent !== String(v)) kmh.textContent = v; kmhu.textContent = o.back ? "km/h, reverse" : "km/h"; dot.style.left = `${clamp((u - .5) / 8, 0, 1) * 100}%`; box.style.setProperty("--night", o.night.toFixed(2));
    /* a few words from the rider */
    const L = H.say; if (z < .2) { if (o.air) speak(L.jump, .6); else if (o.back && o.kmh > 14) speak(L.back, 1.6); else if (o.kmh > 170 && !said.has("fast")) { said.add("fast"); speak(L.fast, 2.4); } else if (Math.abs(u - 1.55) < .1) speak(L.cow, 1); else if (u < .12 && !said.has("start")) { speak(L.start, .4); } else if (o.idle > 9 && stop) { speak(L.idle[idleN % L.idle.length], 4); if (o.idle > 13) { o.idle = 0; idleN++; } } } if (u > .3) said.add("start");
    const nw = performance.now(); sayT -= Math.min(.25, (nw - sayAt) / 1000); sayAt = nw; const sh = sayT > 0 && z < .15 && o.head.z < 1; say.classList.toggle("on", sh); if (sh) say.style.transform = `translate(${(o.head.x * .5 + .5) * w}px, ${(-o.head.y * .5 + .5) * h}px)`;
  };
  const go = () => { if (!mod) return; const s = pos(); plunge(s); ride?.set(s); };
  addEventListener("scroll", go, { passive: true }); track.addEventListener("click", e => { const b = e.target.closest("button"); if (!b || !mod) return; A.sfx("click"); to(mod.at(+b.dataset.k)); });
  /* "Projects" in the menu leads to the first billboard */
  document.addEventListener("click", e => { const a = e.target.closest('a[href="#projects"]'); if (!a) return; if (document.documentElement.classList.contains("flat")) { e.preventDefault(); $("#levels").scrollIntoView(); } else if (mod) { e.preventDefault(); history.replaceState(null, "", "#projects"); to(mod.at(1)); } });
  if (want3()) import("./ride.js").then(async m => {
    mod = m; flight.style.setProperty("--n", m.SCREENS + 1); measure(); $("#projects").style.top = `${m.at(1) / m.SCREENS * len}px`; if (location.hash === "#projects") to(m.at(1), false); go(); const pct = $("b", wait);
    const run = async () => { ride = await m.mountRide($("#ride-cv"), { projects: RIDE, look: LOOK, wardrobe: C.wardrobe, onFrame: frame, onP: v => { pct.textContent = Math.round(v * 100) + "%"; }, onCoin: (n, all) => { coins.textContent = n; A.sfx("coin"); $("#score").textContent = `You collected ${n} of ${all} coins. ${H.say.coins}`; if (n === 1) speak(H.say.coins, 2.2); } }); box.classList.add("ok"); go(); if (DEV) window.__home.ride = ride; $("#ride-cv").addEventListener("click", e => { const b = ride.pick(e); if (b) details(b.p.id); }); };
    /* the opening comes first, the planet follows while the visitor looks at it */
    const idle = window.requestIdleCallback || (f => setTimeout(f, 300)); scrollY > innerHeight * .2 ? run() : idle(() => setTimeout(run, 500), { timeout: 2500 });
  }).catch(e => { console.warn("the ride could not start", e); flat(true); });
  $("#score").textContent = H.say.coins; plate.addEventListener("click", e => { const b = e.target.closest("[data-id]"); if (b) details(b.dataset.id); });
  addEventListener("change", e => { if (e.target.dataset?.k === "motion") { flat(!want3()); measure(); } });
}

/* ---------- level select: all projects as tiles ---------- */
const LV = [...RIDE, ...C.projects.filter(p => !RIDE.includes(p))], film = p => p.video ? `<video muted loop playsinline preload="none" data-src="${esc(p.video)}" aria-hidden="true" tabindex="-1"></video>` : "";
$("#grid").innerHTML = LV.map(p => `<article class="tile" data-id="${esc(p.id)}" data-cat="${esc(p.category)}" style="--c:${esc(p.color)}">
  <button class="frame" aria-label="${esc(p.title)}: open the details" tabindex="-1"><span class="slab">${p.image ? p.portrait ? `<span class="phone"><span><img src="${esc(p.poster)}" alt="" loading="lazy" decoding="async">${film(p)}</span></span>` : `<img src="${esc(p.image)}" alt="" loading="lazy" decoding="async">${film(p)}` : `<span class="none"><b>99%</b><i></i><small>Gameplay video still rendering</small></span>`}</span></button>
  <div class="cap"><h3><button>${esc(p.title)}</button></h3><span class="by">${esc(engine(p))}, ${esc(p.year)}</span><p>${esc(p.summary)}</p></div></article>`).join("");
const cats = ["All", ...["Unity", "Unreal", "Game Jam", "Mobile", "Web", "Other"].filter(c => C.projects.some(p => p.category === c))];
$("#tabs").innerHTML = cats.map((c, i) => `<button data-cat="${esc(c)}" aria-pressed="${!i}">${c === "Game Jam" ? "Game jams" : esc(c)}</button>`).join("");
$("#tabs").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return; A.sfx("click"); const c = b.dataset.cat, all = c === "All"; $$("#tabs button").forEach(x => x.setAttribute("aria-pressed", x === b));
  const go = () => $$("#grid .tile").forEach(x => { x.hidden = !all && x.dataset.cat !== c; }); document.startViewTransition && !calm() ? document.startViewTransition(go) : go();
});
/* a tile turns towards the pointer and plays its clip while you are on it; on phones the one in the middle of the screen plays */
const play = (t, on) => { const v = $("video", t); if (!v) return; if (on) { if (!v.src) v.src = v.dataset.src; v.onplaying = () => v.classList.add("on"); v.play().catch(() => { }); } else { v.classList.remove("on"); v.pause(); } };
if (hover) $$("#grid .frame").forEach(f => {
  const s = f.firstElementChild, t = f.closest(".tile"); let q = 0; const wide = 1.15;
  f.addEventListener("pointerenter", () => { play(t, true); s.style.setProperty("--gl", 1); clearTimeout(q); q = setTimeout(() => f.classList.add("live-tilt"), 260); });
  f.addEventListener("pointermove", e => { if (calm()) return; const r = f.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height; s.style.setProperty("--ry", ((x - .5) * 15 * wide).toFixed(2) + "deg"); s.style.setProperty("--rx", ((.5 - y) * 11 * wide).toFixed(2) + "deg"); s.style.setProperty("--z", 1.012); s.style.setProperty("--mx", (x * 100).toFixed(1) + "%"); s.style.setProperty("--my", (y * 100).toFixed(1) + "%"); });
  f.addEventListener("pointerleave", () => { play(t, false); clearTimeout(q); f.classList.remove("live-tilt"); for (const k of ["--rx", "--ry", "--z", "--gl"]) s.style.removeProperty(k); });
}); else { const o = new IntersectionObserver(es => es.forEach(e => play(e.target, e.isIntersecting && !calm())), { rootMargin: "-38% 0px -38%" }); $$("#grid .tile").forEach(t => o.observe(t)); }
/* rows come up over the edge like things on the planet, and titles stretch with the scroll speed */
{ const tiles = $$("#grid .tile"), root = document.documentElement; let ly = scrollY, vel = 0, on = false, t0 = 0;
  const roll = now => { const dt = Math.min(.05, (now - t0) / 1000 || .016); t0 = now; const v = (scrollY - ly) / dt / innerHeight; ly = scrollY; vel += (clamp(v / 5, -1, 1) - vel) * (1 - Math.exp(-dt * 10)); root.style.setProperty("--v", vel.toFixed(3)); if (!calm()) for (const e of tiles) { if (e.hidden) continue; const r = e.parentElement.getBoundingClientRect(), y = r.top + e.offsetTop, k = clamp((y - innerHeight * .62) / (innerHeight * .46), 0, 1); if (y < innerHeight * 1.4 && y > -e.offsetHeight) { e.style.setProperty("--roll", (k * -62).toFixed(2) + "deg"); e.style.setProperty("--deep", (k * -160).toFixed(1) + "px"); } } if (Math.abs(vel) > .002 || Math.abs(v) > .01) requestAnimationFrame(roll); else { root.style.setProperty("--v", 0); on = false; } };
  addEventListener("scroll", () => { if (!on) { on = true; t0 = performance.now(); requestAnimationFrame(roll); } }, { passive: true }); requestAnimationFrame(roll); }

const dlg = $("#dlg"), clip = p => `<video src="${esc(p.video)}" poster="${esc(p.poster || p.image)}" autoplay muted loop playsinline controls></video>`;
function details(id) {
  const p = by(id); if (!p) return; const G = p.gallery || [];
  $("#dlg-in").innerHTML = `${p.image ? `<div class="shot" id="shot">${p.video ? clip(p) : `<img src="${esc(p.image)}" alt="">`}</div>${G.length ? `<div class="thumbs">${p.video ? `<button data-v aria-pressed="true" aria-label="Gameplay clip"><img src="${esc(p.poster || p.image)}" alt=""></button>` : ""}${G.map((g, i) => `<button data-s="${esc(g)}" aria-pressed="false" aria-label="Screenshot ${i + 1}"><img src="${esc(g)}" alt="" loading="lazy"></button>`).join("")}</div>` : ""}` : ""}
    <div class="d-body"><h2 id="dlg-title">${esc(p.title)}</h2><div>${p.details.split("\n").map(t => `<p>${esc(t)}</p>`).join("")}${p.highlights?.length ? `<ul>${p.highlights.map(h => `<li>${esc(h)}</li>`).join("")}</ul>` : ""}</div>
    <dl>${[["Year", p.year], ["Built with", p.engine.replace(/ · /g, ", ")], ["Role", p.role], ["Status", p.status], ["Topics", p.tags.join(", ")]].map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>${p.links?.length ? `<div class="acts">${p.links.map((l, i) => `<a class="btn${i ? " line" : ""}" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a>`).join("")}</div>` : ""}</div>`;
  A.sfx("open"); dlg.showModal(); dlg.scrollTop = 0;
  $(".thumbs")?.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; $$(".thumbs button").forEach(x => x.setAttribute("aria-pressed", x === b)); A.sfx("click"); $("#shot").innerHTML = "v" in b.dataset ? clip(p) : `<a href="${esc(b.dataset.s)}" target="_blank" rel="noopener"><img src="${esc(b.dataset.s)}" alt=""></a>`; });
}
$("#grid").addEventListener("click", e => { const t = e.target.closest(".tile"); if (t && e.target.closest("button")) details(t.dataset.id); });
dlg.addEventListener("close", () => $("video", dlg)?.pause()); $("#dlg-x").onclick = () => dlg.close(); dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });

/* ---------- the world: scrolling flies through the seven regions ---------- */
{
  const R = C.world.regions, sec = $("#world"), box = $("#world-live"), list = $("#places"), pics = new Map(); $("#pitch").textContent = C.world.pitch; list.innerHTML = R.map(([k, n], i) => `<li><button data-i="${i}"${i ? "" : ` aria-current="true"`}>${esc(n)}</button></li>`).join(""); const B = $$("button", list), here = $("#here"); here.textContent = R[0][1];
  const src = k => `assets/media/scenes/${k}-${Math.max(innerWidth, innerHeight * 1.78) * Math.min(devicePixelRatio, 1.5) > 1400 && innerWidth > 760 ? 1920 : 1280}.webp`, pic = i => { const k = R[i][0]; if (!pics.has(k)) { const m = new Image(); m.src = src(k); pics.set(k, m); new Image().src = src(k).replace(/-\d+\.webp/, "-d.webp"); } return pics.get(k); };
  let live = null, now = 0, at = 0, wait = 0; const still = () => sec.offsetHeight < innerHeight * 1.5;
  const show = i => { if (i === now) return; now = i; B.forEach((b, k) => k === i ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current")); here.textContent = R[i][1]; clearTimeout(wait); wait = setTimeout(async () => { const m = pic(i); if (live && !live.dead) live.go(m); else { const im = $("img", box); im.removeAttribute("srcset"); im.src = m.src; } if (R[i + 1]) pic(i + 1); if (still()) B.forEach((b, k) => b.style.setProperty("--p", k <= i ? 1 : 0)); }, 90); };
  const read = () => { if (still()) return; const r = sec.getBoundingClientRect(), k = clamp(-r.top / (r.height - innerHeight), 0, 1) * R.length; if (r.bottom < 0 || r.top > innerHeight) return; B.forEach((b, i) => b.style.setProperty("--p", clamp(k - i, 0, 1).toFixed(3))); show(Math.min(R.length - 1, Math.floor(k * .9999))); };
  addEventListener("scroll", read, { passive: true }); read(); soon(sec, () => { live = new Living(box, { shift: .048, focus: .32, scroll: "stay", dolly: 0 }); pic(1); if (DEV) window.__home.world = live; });
  list.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; A.sfx("click"); const i = +b.dataset.i; if (still()) return show(i); const top = sec.getBoundingClientRect().top + scrollY; scrollTo({ top: top + (i + .5) / R.length * (sec.offsetHeight - innerHeight), behavior: calm() ? "auto" : "smooth" }); });
}

/* ---------- the sky behind the page: islands and clouds from the world, every one at its own distance ---------- */
{
  /* picture, left (% of the width), top (% of the height), width (% of the width), distance (above 0 = far away, lags behind; below 0 = close, hurries past), turned round, floats */
  const DAY = [["cloud3", 43, 0, 14, .22], ["day-small", 88, 21, 9, .30], ["day-isle", 64, .6, 25, .16], ["cloud1", 82, 10, 26, -.10], ["cloud2", -9, 20, 27, .10], ["day-balloon", 47, 30, 5.5, .26], ["cloud3", 40, 41, 30, -.12], ["day-small", 1, 45, 8, .24, 1], ["cloud1", 78, 55, 24, .12, 1], ["cloud2", 14, 64, 30, -.08], ["whale", 34, 87, 17, .20], ["day-mill", 70, 83, 20, .10], ["cloud3", 4, 88, 24, .05, 1]],
    NIGHT = [["night-small", 90, 2, 8, .30], ["night-cloud1", -10, 6, 30, .12], ["night-cloud2", 70, 17, 34, .08], ["whale", 73, 28.4, 18, .05], ["night-small", 2, 41, 7, .30, 1], ["night-cloud1", 60, 44, 30, -.08], ["night-isle", 68, 61, 25, .10], ["night-cloud2", -8, 70, 30, .10, 1], ["night-camp", 66, 82, 21, .14]], all = [];
  const stars = (n, r) => { const c = document.createElement("canvas"), x = c.getContext("2d"); c.width = c.height = 700; for (let i = 0; i < n; i++) { const s = Math.random(), q = (.5 + s * s * r); x.globalAlpha = .25 + Math.random() * .5; x.fillStyle = ["#fff", "#dfe6ff", "#ffeccb"][i % 3]; x.beginPath(); x.arc(4 + Math.random() * 692, 4 + Math.random() * 692, q, 0, 7); x.fill(); } return `url(${c.toDataURL()})`; };
  for (const [sec, L] of [["#levels", DAY], ["#about", NIGHT]]) { const el = $(sec), f = $(".float", el); if (L === NIGHT) for (const [n, r, z] of [[70, .9, .5], [26, 1.7, .32]]) { const i = document.createElement("i"); i.className = "stars"; i.style.backgroundImage = stars(n, r); f.append(i); all.push({ e: i, el, z, star: 1 }); }
    for (const [n, x, y, w, z, flip] of L) { const i = document.createElement("img"); i.alt = ""; i.loading = "lazy"; i.decoding = "async"; i.src = `assets/media/sky/${n}.webp`; i.className = n.includes("cloud") ? "cl" : "is"; i.style.cssText = `left:${x}%;top:${y}%;--w:${w};--f:${flip ? -1 : 1};--t:${(6 + Math.abs(x) % 5).toFixed(1)}s`; f.append(i); all.push({ e: i, el, x, y, z }); }
    const bank = document.createElement("div"); bank.className = "bank"; bank.setAttribute("aria-hidden", "true"); const q = L === NIGHT ? ["night-cloud1", "night-cloud2"] : ["cloud1", "cloud2", "cloud3"]; bank.innerHTML = Array.from({ length: 7 }, (_, i) => `<img alt="" loading="lazy" decoding="async" src="assets/media/sky/${q[i % q.length]}.webp" style="left:${i * 15 - 7}%;top:${[0, 22, 6, 28, 2, 18, 10][i]}%">`).join(""); el.prepend(bank); const low = bank.cloneNode(true); low.classList.add("low"); el.append(low); }
  let on = false, mx = 0, tx = 0; const move = () => { on = false; if (calm()) return; tx += (mx - tx) * .08; const R = new Map(); for (const o of all) { let r = R.get(o.el); if (!r) R.set(o.el, r = o.el.getBoundingClientRect()); if (r.bottom < -300 || r.top > innerHeight + 300) continue; if (o.star) o.e.style.transform = `translate3d(${(tx * o.z * 14).toFixed(1)}px, ${((innerHeight / 2 - r.top) % 700 * 0 + (innerHeight - r.top) * o.z % 700).toFixed(1)}px, 0)`; else { const c = r.top + r.height * o.y / 100, d = innerHeight * .5 - c; if (Math.abs(d) < innerHeight * 1.6) o.e.style.transform = `translate3d(${(tx * o.z * 60).toFixed(1)}px, ${(d * o.z).toFixed(1)}px, 0)`; } } if (Math.abs(mx - tx) > .004) ask(); }, ask = () => { if (!on) { on = true; requestAnimationFrame(move); } };
  addEventListener("scroll", ask, { passive: true }); addEventListener("resize", ask); if (hover) addEventListener("pointermove", e => { mx = (e.clientX / innerWidth - .5) * 2; ask(); }, { passive: true }); ask();
}

/* ---------- about, contact ---------- */
$("#about-text").innerHTML = P.about.map(t => `<p>${esc(t)}</p>`).join("");
$("#facts").innerHTML = [["Based in", P.location], ["Studying", "B.Sc Game Design & Development"], ["Team", "Singleton Games, team lead"], ["Respawn point", "The nearest filter coffee"]].map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("");
const ICON = { "Unity (URP)": "Un", "Unreal Engine 5": "UE", "HTML5 / Canvas": "H5", "C#": "C#", "Blueprints": "BP", "JavaScript": "JS", "Procedural generation": "PG", "Soft-body physics": "SB", "AR": "AR", "LLM-driven NPCs": "AI", "MetaHuman & Live Link": "MH", "Phone motion controllers": "PH", "Team lead": "TL", "Game jams": "GJ", "Rapid prototyping": "RP" };
$("#slots").innerHTML = C.skills.map((g, i) => g.items.map(n => `<li class="g${i}"><b>${esc(ICON[n] || n.slice(0, 2))}</b><span>${esc(n)}</span><small>${esc(g.group)}</small></li>`).join("")).join("") + `<li class="locked"><b><svg class="ic" viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/></svg></b><span>Healthy sleep schedule</span><small>Unlocks after launch</small></li>`;
$("#path").innerHTML = C.journey.map((j, i) => `<li><span class="when">${esc(j.when)}</span><div><h3>${esc(j.title)}</h3><span class="org">${esc(j.org)}</span><p>${esc(j.text)}</p><p class="known">${esc(H.notes[i] || "")}</p></div></li>`).join("");
$("#bugs").innerHTML = `<h3>Known issues</h3><ul>${H.bugs.map(b => `<li>${esc(b)}</li>`).join("")}</ul>`;
/* the arcade countdown, which nobody has to beat */
{ const c = $("#count"); let n = 9, t = 0; new IntersectionObserver(e => { clearInterval(t); if (!e[0].isIntersecting) return; n = 9; c.textContent = n; if (calm()) return; t = setInterval(() => { c.classList.remove("tick"); void c.offsetWidth; c.classList.add("tick"); if (--n < 0) { clearInterval(t); c.textContent = "No rush."; c.classList.add("end"); } else c.textContent = n; }, 1000); c.classList.remove("end"); }, { threshold: .5 }).observe($("#contact .cont")); }
$("#off").insertAdjacentHTML("beforeend", C.hobbies.map(h => `<div><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></div>`).join(""));
$("#status").textContent = P.status; const mail = $("#mail"); mail.textContent = P.email; mail.href = "mailto:" + P.email;
$("#links").innerHTML = `<a href="tel:${esc(P.phone.replace(/\s/g, ""))}">${esc(P.phone)}</a>` + P.socials.map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.label)}</a>`).join("") + `<a href="resume.html">Resume</a>`;
soon($("#me-live"), () => new Living($("#me-live"), { shift: .06, focus: .5 })); soon($("#close-live"), () => new Living($("#close-live"), { shift: .05, focus: .3, dolly: .1 }));
