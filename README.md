# Jagadeesan.dev — portfolio

Plain HTML/CSS/JS. No build step. The resume and portfolio pages are tiny; the 3D world loads its own assets (6 to 8 MB) only when you open it.

## Pages
- `index.html` — landing: 3 doors (Resume / Portfolio / World), poke-able cartoon Jagadeesan, settings (music, SFX, volumes, animations)
- `portfolio.html` — classic 2D portfolio (projects with filters + detail popups, skills, hobbies, journey, contact)
- `resume.html` — clean printable resume (Print → Save as PDF)
- `world.html` — Jagadeesan's World, a 3D open world with seven regions. How it is made: [`tools/world/README.md`](tools/world/README.md)

## Edit your info
Everything is in **`data/content.js`**: name, tagline, projects, skills, hobbies, journey, socials, outfit colours, and Jagadeesan's jokes.
- Project screenshots: put images in `assets/img/` and set `image: "assets/img/sector404.jpg"` (16:9 looks best).
- Resume PDF: drop it in `assets/` and set `resumePdf`.
The management portal (coming later) will edit this same file for you.

## Put it online (free, forever)
1. Create a GitHub repo named **`<your-username>.github.io`**.
2. Upload all of these files to it (keep the folder structure). Use **Add file → Upload files**, or `git push`.
3. Repo **Settings → Pages → Source: Deploy from a branch → `main` / root → Save**.
4. In about a minute it's live at `https://<your-username>.github.io`.

Every edit you commit goes live automatically.

## Jagadeesan's World (open world, beta)
- v2: ~140-unit-radius map with asphalt roads, lamp posts (glow at night), day/night cycle, ponds, forests.
- Ride bikes and drive cars (E/F to get in, WASD/joystick to drive, pull back to brake/reverse, Space to drift, Shift boost, H honk). Momentum + tyre-grip handling, the bike leans into turns; ramps for jumps.
- Emotes (keys 1–6 or the emote bar): wave, laugh, love, thumbs up, dance, huh. Other Jagadeesans in the same world see them; nearby NPCs wave back.
- Big, calm world: a few groves instead of a forest, hills on the horizon. No walls: walk or drive past the edge and you're whisked back to HQ.
- Natural sound: soft effects, footsteps that change on grass/road/stone, an engine that revs with speed, tyre squeal when drifting, wind and crickets at night. No crash sounds.
- Third-person camera: sits behind Jagadeesan and swings around as you walk away from it; drag the mouse to orbit and wheel to zoom; on phones the left thumb walks, the right thumb looks around and two fingers pinch to zoom; pulls in when a building is in the way. Driving is car-relative (W gas, S brake/reverse, A/D steer) with the camera chasing behind and widening with speed.
- Living world: traffic that drives on the left and honks if you stand in the road; 7 hangouts you can join with E (dance circle, gully cricket, chai gossip, group selfie, park yoga, street band, fender-bender argument), each with rotating funny banter bubbles; more wandering locals. Side quest: join 3 hangouts.
- Realistic look: physical sky with a moving sun (sunset colours, night), shadows that follow the sun, wind-swept grass around the player, smooth swaying trees.
- Graphics: drifting cloud shadows, soft bloom on lamps/windows/holograms at night (desktop), vignette, mouse-wheel zoom.
- NPCs with funny lines + hints, cows that always win, filter-coffee speed boost, signposts, football pitch with a goal, 60 tokens.
- Arcade cabinet at every project zone: a 30-second mini version of that game (MorphRush shape gates, Back-to-Back Arcade shooter, Sector404 copy/paste hacking, Circuit Smasher zombie shunting, REVERSE spot-what-changed, Wasteland Chorus swipe-to-swing). Best scores saved per browser. Code: assets/js/minigames.js.
- Simple HUD: missions in a dropdown, one emote button (or keys 1–6), player count only shows when someone else is here.
- Side quests: tokens, bugs, ride bike, drive car, play 3 mini-games, score a goal, airtime, coffee.
- `world.html` + `assets/js/world.js`: top-down 3D world, procedurally generated per visitor (`?seed=` in the URL = shareable map).
- Zones: Singleton HQ, one landmark per project, Skill Tower, Hobby Park, Memory Lane, Post Office (finale). Bugs to squash as a side quest.
- Text lives in `content.js → world` (intro, per-project quips, bug jokes). Projects/skills/hobbies are pulled from the same file automatically.
- Controls: WASD/arrows + Shift, E/Space to talk; on phones, drag to walk and tap 💬.
- If the AI worker is set up, each project gets a fresh AI-written intro line.

## Multiplayer (live world)
- `world.html` with no `?seed` = today's shared live world: everyone who opens it that day is on the same map and sees each other.
- `?solo=1` = private random world. `?seed=xyz` = a specific world (share the link to play together).
- Peer-to-peer over WebRTC (`assets/js/mp.js`, bundled PeerJS). Only the free PeerJS broker is used to introduce browsers; up to 8 players per world.
- When two Jagadeesans meet they have a short scripted chat (`content.js → world.duo`, {A}/{B} = outfit names). Vehicles they drive are synced.
- Some strict corporate/mobile networks block peer-to-peer connections; then the game just stays single-player.

## Ask Jagadeesan chat
- Floating **Ask Jagadeesan** button on the landing and portfolio pages.
- Works right away with built-in answers (FAQs in `content.js → chat.faqs`, plus answers generated from your projects, skills and hobbies).
- For real AI on any question, set up the free Cloudflare Worker: see `worker/README.md`, then paste its URL into `chat.workerUrl`.

## 3D Jagadeesan
- `assets/js/jack3d.js`: cute chibi Jagadeesan built from code (no model files), toon-shaded. The world around him uses PBR materials, soft shadows and textured props (grass, asphalt, tiles, wood, stone).
- The 2D Jagadeesan shows instantly and the 3D one swaps in once loaded. On very old devices without WebGL, the 2D one stays.
- Rendering pauses when the tab is hidden or Jagadeesan is scrolled off screen (saves battery).

## Test locally
Run `python -m http.server` in this folder, then open http://localhost:8000.
(Double-clicking `index.html` works too, but browsers block the 3D module from disk, so you'll see the 2D Jagadeesan.)

## Look & resume
- Manga / screentone theme across the landing page, portfolio and chat: ink-on-paper, halftone dots, panel borders, speed lines, Dela Gothic One + Zen Kaku Gothic New. The open world keeps its own dark HUD (`body.world-page`).
- `resume.html` is a one-page A4 resume driven by `CONTENT.resume` in `data/content.js`; the Download PDF button prints exactly one page. The QR code (`assets/img/qr-portfolio.svg`) opens the portfolio.
