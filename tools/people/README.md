# How the people, animals and vehicles are made

Everything here is sculpted by Python scripts in Blender. The bodies start from MakeHuman's free CC0 base human (via MPFB2); heads, faces, hair, clothes, animals and vehicles are original.

Needs `pip install bpy numpy scipy scikit-image opencv-python`, a full Blender as `/usr/bin/blender` for the sculpt brushes (`clay_ui.py`), and the data folder of [MPFB2](https://github.com/makehumancommunity/mpfb2) (set `MPFB=/path/to/mpfb/data/`).

| Script | Makes |
|---|---|
| `export_avatar.py` | Jagadeesan with his whole wardrobe → `assets/people/avatar.pack` |
| `export_villagers.py` | 18 invented faces and their outfits → `villagers.pack`, `villagers_face.webp` |
| `animals.py` | cow, deer, rabbit, ducks, penguin, crab, birds, koi, butterflies, sky whale → `animals.pack` |
| `veh.py` | the Minnal electric bike and three cars → `vehicles.pack` |
| `make_blend.py` | all of it as one Blender file with working skeletons |

- `clay.py` builds a head as soft clay, `strokes.py` and `clay_ui.py` go over it with Blender's sculpt brushes, `heads.py` describes each villager.
- `rig.py` holds the skeleton (with eyes, lids, brows, jaw and mouth corners), the skin weights and the file format. `X.pack` has the rough versions, `X.fine.pack` the fine ones, `index.json` says where every piece is.
- In the browser: `people.js` (figures, faces), `emotes.js`, `critters.js` (animals), `vehicles.js`.
