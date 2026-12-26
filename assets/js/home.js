/* The portfolio page. Texts come from data/content.js, pictures from the world (assets/media/scenes), the moving pictures from living.js. */
import { Living, calm } from "./living.js";
const { C, A, $, $$, esc } = Jack, P = C.profile, tall = matchMedia("(max-aspect-ratio: 3/5)"), hover = matchMedia("(hover:hover)").matches, clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const NEAT = { top: "velvet", pants: "beige", shoes: "brown", hat: "none", glasses: "none", neck: "none", hand: "none" }, LOOK = (() => { try { return { ...NEAT, ...JSON.parse(localStorage.getItem("jack.look") || "{}") }; } catch (e) { return NEAT; } })();      // the outfit chosen here is worn in the 3D world too
/* run f once, shortly before the element scrolls into view */
const soon = (el, f, m = "700px") => { const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { o.disconnect(); f(); } }, { rootMargin: m }); o.observe(el); };

const DEV = location.search.includes("debug"); if (DEV) window.__home = { get scene() { return scene; }, get jack() { return jack; } };

/* ---------- top bar and small menu ---------- */
const bar = $("#bar"), hero = $("#top"), menu = v => { document.body.classList.toggle("menu", v); $("#menu").setAttribute("aria-expanded", v); };
new IntersectionObserver(e => { const past = !e[0].isIntersecting; bar.classList.toggle("solid", past); document.body.classList.toggle("past", past); }, { rootMargin: "-68px 0px 0px" }).observe(hero);
$("#menu").onclick = () => menu(!document.body.classList.contains("menu")); $("#sheet").addEventListener("click", () => menu(false)); addEventListener("keydown", e => { if (e.key === "Escape") menu(false); });
{ const L = Object.fromEntries($$("nav a[href^='#']", bar).map(a => [a.hash.slice(1), a])), o = new IntersectionObserver(es => es.forEach(e => { if (!e.isIntersecting) return; for (const k in L) L[k].removeAttribute("aria-current"); L[e.target.id]?.setAttribute("aria-current", "true"); }), { rootMargin: "-45% 0px -54%" }); ["top", ...Object.keys(L)].forEach(i => o.observe(document.getElementById(i))); const near = new Set(), q = new IntersectionObserver(es => { for (const e of es) e.isIntersecting ? near.add(e.target) : near.delete(e.target); document.body.classList.toggle("quiet", near.size > 0); }, { rootMargin: "-72% 0px 0px" }); q.observe($("#world")); q.observe($("#models")); }      // the question button stays out of the way of these two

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
  eb.onclick = () => { jack.emote(); A.sfx("pop"); }; addEventListener("jack:say", e => jack.say(e.detail));
}).catch(e => { console.warn("the 3D figure could not start", e); me.innerHTML = `<img src="assets/media/me/velvet.webp" alt="Jagadeesan" style="height:100%;margin:0 auto">`; me.classList.add("is-3d"); });

/* ---------- projects ---------- */
const ORDER = ["kaatru", "heap", "big-temple", "chroma-crate-clear", "my-gecko", "apple-verse", "dealloc", "magzzele"], WIDE = "kaatru", by = id => C.projects.find(p => p.id === id), shown = [...ORDER.map(by).filter(p => p?.image), ...C.projects.filter(p => p.image && !ORDER.includes(p.id))], rest = C.projects.filter(p => !p.image), engine = p => [[/unity/i, "Unity"], [/unreal/i, "Unreal Engine 5"], [/html5/i, "Web"], [/roblox/i, "Roblox"]].find(e => e[0].test(p.engine))?.[1] || p.status;
const film = p => p.video ? `<video muted loop playsinline preload="none" data-src="${esc(p.video)}" aria-hidden="true" tabindex="-1"></video>` : "";
$("#grid").innerHTML = shown.map(p => `<article class="tile${p.id === WIDE ? " wide" : p.portrait ? " tall" : ""}" data-id="${esc(p.id)}" data-cat="${esc(p.category)}" style="--c:${esc(p.color)}">
  <button class="frame" aria-label="${esc(p.title)}: open the details" tabindex="-1"><span class="slab"><span class="drop"></span>${p.portrait ? `<span class="phone"><span><img src="${esc(p.poster)}" alt="" loading="lazy" decoding="async">${film(p)}</span></span>` : `<img src="${esc(p.image)}" alt="" loading="lazy" decoding="async">${film(p)}`}</span></button>
  <div class="cap"><h3><button>${esc(p.title)}</button></h3><span class="by">${esc(p.year)}, ${esc(engine(p))}</span><p>${esc(p.summary)}</p></div></article>`).join("");
$("#rows").innerHTML = rest.map(p => `<button data-id="${esc(p.id)}" data-cat="${esc(p.category)}"><b>${esc(p.title)}</b><span>${esc(p.summary)}</span><span>${esc(engine(p))}</span><span>${esc(p.year)}</span></button>`).join("");
const cats = ["All", ...["Unity", "Unreal", "Game Jam", "Mobile", "Web", "Other"].filter(c => C.projects.some(p => p.category === c))];
$("#tabs").innerHTML = cats.map((c, i) => `<button data-cat="${esc(c)}" aria-pressed="${!i}">${c === "Game Jam" ? "Game jams" : esc(c)}</button>`).join("");
$("#tabs").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return; A.sfx("click"); const c = b.dataset.cat, all = c === "All"; $$("#tabs button").forEach(x => x.setAttribute("aria-pressed", x === b));
  const go = () => { $$("#grid .tile, #rows button").forEach(x => { x.hidden = !all && x.dataset.cat !== c; }); $("#grid").classList.toggle("few", !all); $("#more").classList.toggle("none", !$$("#rows button").some(x => !x.hidden)); $("#more h3").hidden = !all; };
  document.startViewTransition && !calm() ? document.startViewTransition(go) : go();
});
/* a tile turns towards the pointer and plays its clip while you are on it; on phones the one in the middle of the screen plays */
const play = (t, on) => { const v = $("video", t); if (!v) return; if (on) { if (!v.src) v.src = v.dataset.src; v.onplaying = () => v.classList.add("on"); v.play().catch(() => { }); } else { v.classList.remove("on"); v.pause(); } };
if (hover) $$("#grid .frame").forEach(f => {
  const s = f.firstElementChild, t = f.closest(".tile"); let q = 0; const wide = t.classList.contains("wide") ? .55 : 1;
  f.addEventListener("pointerenter", () => { play(t, true); s.style.setProperty("--gl", 1); clearTimeout(q); q = setTimeout(() => f.classList.add("live-tilt"), 260); });
  f.addEventListener("pointermove", e => { if (calm()) return; const r = f.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height; s.style.setProperty("--ry", ((x - .5) * 15 * wide).toFixed(2) + "deg"); s.style.setProperty("--rx", ((.5 - y) * 11 * wide).toFixed(2) + "deg"); s.style.setProperty("--z", 1.012); s.style.setProperty("--mx", (x * 100).toFixed(1) + "%"); s.style.setProperty("--my", (y * 100).toFixed(1) + "%"); });
  f.addEventListener("pointerleave", () => { play(t, false); clearTimeout(q); f.classList.remove("live-tilt"); for (const k of ["--rx", "--ry", "--z", "--gl"]) s.style.removeProperty(k); });
}); else { const o = new IntersectionObserver(es => es.forEach(e => play(e.target, e.isIntersecting && !calm())), { rootMargin: "-38% 0px -38%" }); $$("#grid .tile").forEach(t => o.observe(t)); }
/* phones: tiles lean a little with the scroll position */
if (!hover) { const lean = () => { if (!calm()) for (const s of $$("#grid .slab")) { const r = s.getBoundingClientRect(); if (r.bottom > 0 && r.top < innerHeight) s.style.setProperty("--rx", (clamp((r.top + r.height / 2) / innerHeight - .5, -.6, .6) * 13).toFixed(2) + "deg"); } }; addEventListener("scroll", () => requestAnimationFrame(lean), { passive: true }); }

const dlg = $("#dlg"), clip = p => `<video src="${esc(p.video)}" poster="${esc(p.poster || p.image)}" autoplay muted loop playsinline controls></video>`;
function details(id) {
  const p = by(id); if (!p) return; const G = p.gallery || [];
  $("#dlg-in").innerHTML = `${p.image ? `<div class="shot" id="shot">${p.video ? clip(p) : `<img src="${esc(p.image)}" alt="">`}</div>${G.length ? `<div class="thumbs">${p.video ? `<button data-v aria-pressed="true" aria-label="Gameplay clip"><img src="${esc(p.poster || p.image)}" alt=""></button>` : ""}${G.map((g, i) => `<button data-s="${esc(g)}" aria-pressed="false" aria-label="Screenshot ${i + 1}"><img src="${esc(g)}" alt="" loading="lazy"></button>`).join("")}</div>` : ""}` : ""}
    <div class="d-body"><h2 id="dlg-title">${esc(p.title)}</h2><div>${p.details.split("\n").map(t => `<p>${esc(t)}</p>`).join("")}${p.highlights?.length ? `<ul>${p.highlights.map(h => `<li>${esc(h)}</li>`).join("")}</ul>` : ""}</div>
    <dl>${[["Year", p.year], ["Built with", p.engine.replace(/ · /g, ", ")], ["Role", p.role], ["Status", p.status], ["Topics", p.tags.join(", ")]].map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>${p.links?.length ? `<div class="acts">${p.links.map((l, i) => `<a class="btn${i ? " line" : ""}" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a>`).join("")}</div>` : ""}</div>`;
  A.sfx("open"); dlg.showModal(); dlg.scrollTop = 0;
  $(".thumbs")?.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; $$(".thumbs button").forEach(x => x.setAttribute("aria-pressed", x === b)); A.sfx("click"); $("#shot").innerHTML = "v" in b.dataset ? clip(p) : `<a href="${esc(b.dataset.s)}" target="_blank" rel="noopener"><img src="${esc(b.dataset.s)}" alt=""></a>`; });
}
$("#projects").addEventListener("click", e => { const t = e.target.closest(".tile, #rows button"); if (t && !e.target.closest("#tabs") && (e.target.closest("button"))) details(t.dataset.id); });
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

/* ---------- models ---------- */
{
  const st = $("#stage"), list = $("#m-list"), info = $("#m-info"), num = n => n.toLocaleString("en-US");
  soon($("#models"), async () => {
    try {
      const { mountViewer, MODELS } = await import("./viewer.js"); list.innerHTML = MODELS.map((m, i) => `<li><button data-id="${m.id}"${i ? "" : ` aria-current="true"`}><b>${esc(m.name)}</b><span>${m.kind}</span></button></li>`).join("");
      const v = await mountViewer($("#stage-cv"), { wardrobe: C.wardrobe, look: LOOK, onInfo: x => { st.classList.toggle("ok", !x.loading); if (x.tris) info.innerHTML = `<div><b>${num(x.tris)}</b>triangles</div><div><b>${x.bones}</b>bones</div><div><b>${x.levels}</b>levels of detail</div>`; } }); v.show(MODELS[0].id);
      list.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; $$("button", list).forEach(x => x === b ? x.setAttribute("aria-current", "true") : x.removeAttribute("aria-current")); A.sfx("click"); v.show(b.dataset.id); });
      const w = $("#wire"); w.onclick = () => { const on = w.getAttribute("aria-pressed") !== "true"; w.setAttribute("aria-pressed", on); v.wire(on); A.sfx("click"); }; $("#nearer").onclick = () => v.zoom(.8); $("#farther").onclick = () => v.zoom(1.25); if (DEV) window.__home.viewer = v;
    } catch (e) { console.warn("models", e); $("#stage-wait").textContent = "The models need WebGL, which this browser has switched off."; }
  }, "900px");
}

/* ---------- about, contact ---------- */
$("#about-text").innerHTML = P.about.map(t => `<p>${esc(t)}</p>`).join("");
$("#facts").innerHTML = [["Based in", P.location], ["Studying", "B.Sc Game Design & Development"], ["Team", "Singleton Games, team lead"]].map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("");
$("#skills").innerHTML = C.skills.map(s => `<div><dt>${esc(s.group)}</dt><dd>${esc(s.items.join(", "))}</dd></div>`).join("");
$("#path").innerHTML = C.journey.map(j => `<li><span class="when">${esc(j.when)}</span><h3>${esc(j.title)}</h3><span class="org">${esc(j.org)}</span><p>${esc(j.text)}</p></li>`).join("");
$("#off").insertAdjacentHTML("beforeend", C.hobbies.map(h => `<div><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></div>`).join(""));
$("#status").textContent = P.status; const mail = $("#mail"); mail.textContent = P.email; mail.href = "mailto:" + P.email;
$("#links").innerHTML = `<a href="tel:${esc(P.phone.replace(/\s/g, ""))}">${esc(P.phone)}</a>` + P.socials.map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.label)}</a>`).join("") + `<a href="resume.html">Resume</a>`;
soon($("#me-live"), () => new Living($("#me-live"), { shift: .06, focus: .5 })); soon($("#close-live"), () => new Living($("#close-live"), { shift: .05, focus: .3, dolly: .1 }));
