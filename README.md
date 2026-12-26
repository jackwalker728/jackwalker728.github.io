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

## Jagadeesan's World (open world)
A fantasy landscape around Singleton HQ: Spring Vale, Emerald Falls, Coral Lagoon, Amber Desert, Maple Woods, Frost Peaks and Glow Hollow. One river, lakes, waterfalls, floating islands, and a new map every day.
- The 214 landscape models are made in Blender by the scripts in [`tools/world`](tools/world/README.md), the people, animals and vehicles by [`tools/people`](tools/people/README.md). Bark, moss, wood grain, rock and leaves are painted by code too.
- Real-time look: displaced ground and cliffs, soft shadows, ambient occlusion, water that mirrors the land and flows around rocks, mist under the falls, light shafts, glowing lanterns, day and night, aurora over the snow.
- Every project has its own plaza, and the missions lead from one to the next. Zones, texts and quips come from `content.js`, so a new project gets a place by itself.
- Things to do: ride bikes and drive cars, jump the ramps, glide down from the Cloud Garden, sit on a bench and listen, score a goal, join 7 hangouts, find tokens and bugs, play six 30-second mini-games at the arcade cabinets.
- Controls: WASD or arrows, Shift to run, Space to jump, E to talk, sit or use, F for vehicles, M map, T time of day, H honk, emotes on 1 to 9, 0, - and =. Drag to look around, wheel to zoom. Phones: left thumb walks, right thumb looks, pinch to zoom.
- Three quality levels are picked from the graphics chip; the resolution adapts while you play. Visitors can choose one under Settings.
- After changing a file in `assets/js` or `assets/css`, raise the number in every `?v=` in the four HTML files, so visitors get the new version right away.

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
- Sculpted in Blender ([`tools/people`](tools/people/README.md)) with a full wardrobe: 15 tops, 6 trousers, 6 pairs of shoes, hats, glasses, neck and hand items. Colours and names are in `content.js → wardrobe`.
- `assets/js/jack3d.js` shows him on the home page, `people.js` holds skeleton, material and facial expressions, `emotes.js` the twelve emotes and how villagers answer them.
- The rough models load first, the fine ones follow. Phones only load the rough ones in the world.
- A picture of him (`assets/media/me/`) shows instantly and the 3D one swaps in once loaded. Without WebGL the picture stays.
- Rendering pauses when the tab is hidden or Jagadeesan is scrolled off screen (saves battery).

## Test locally
Run `python -m http.server` in this folder, then open http://localhost:8000.
(Double-clicking `index.html` works too, but browsers block the 3D module from disk, so you'll see the 2D Jagadeesan.)

## Look & resume
- Storybook theme that matches the open world: wooden signs, lantern light, and one region of the world behind every section, from blossom morning to glowing night. The pictures in `assets/media/lands/` were taken inside the game. Fonts: Caprasimo, Alegreya Sans, Baloo Thambi 2 (Tamil). Colours are at the top of `assets/css/style.css`.
- `resume.html` is a one-page A4 resume driven by `CONTENT.resume` in `data/content.js`; the Download PDF button prints exactly one page. The QR code (`assets/img/qr-portfolio.svg`) opens the portfolio.
