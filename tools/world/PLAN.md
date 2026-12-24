# Fantasy world rebuild: design notes (working document)

Branch: `fantasy-world` (merge to main only when tested). Live site keeps old world until then.

## Pipeline
- `textures.py`  -> assets/world/tex_albedo.webp + tex_nrm.webp (vertical strips, 512px layers, tileable) + layers list
- `foliage.py`   -> assets/world/foliage.webp (2048 RGBA atlas) + foliage.json (rects)
- `models_*.py` (Blender 5.3 bpy, run with /home/claude/bvenv/bin/python) -> assets/world/world.pack (+ .blend source)
- three.js r160 (vendored). Runtime modules in assets/js/world/*.js, game logic in assets/js/world.js

## World
- 1 unit ~ chibi scale (Jack ~3.2 tall, car 3.9 long). WR=300. Water plane y=0 everywhere (one planar reflection).
- Regions: 0 spring (centre r<~80), ring of 6 sectors in order: forest, lagoon, desert, autumn, snow, glow. Rotated by seed.
- RNG streams separate per system: hash(seed+"name"), so quality tier never changes layout.
- Heightfield 641x641 @1m [-320,320]; roads + zones + river carve it. groundAt(x,z,y) = terrain | ramps | decks | island tops.
- Vista zones: falls, cloud garden lift, lagoon pier, oasis, big maple, frozen lake, mushroom ring.

## Rendering
- Uber material: texture array layer per vertex + tint + AO + moss topping. Foliage material: atlas, alpha test, wind, translucency.
- LOD0/LOD1/impostor instancing, separate shadow-only layer (5), reflection layer (1).
- HDR target (MSAA) + depth -> half-res AO + volumetric march -> bloom -> grade.
- Tiers: high / medium / low, picked by a GPU timing probe, plus dynamic resolution.
