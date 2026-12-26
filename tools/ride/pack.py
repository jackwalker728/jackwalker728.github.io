"""Picks the models and pictures the home page ride needs out of the big world files, so visitors only load a small part.
Run from the repository root: python3 tools/ride/pack.py   (needs Pillow). Writes assets/ride/."""
import json, os, struct, zlib
from PIL import Image
W, O = "assets/world/", "assets/ride/"
TREES = "cherry1 cherry2 cherry3 oak1 oak2 oak3 maple1 maple2 birch1 pine1 pine2 snowpine1 snowpine2 palm1 palm2 willow1".split()
WANT = [t + "_1" + s for t in TREES for s in ("", ".leaf")] + """fern1.leaf fern3.leaf tropic1 tropic1.leaf grassA.leaf wheat1.leaf reed1.leaf clover1.leaf
fl_daisy.leaf fl_poppy.leaf fl_tulip.leaf fl_lavender.leaf fl_bluebell.leaf fl_buttercup.leaf fl_cosmos.leaf fl_glowbell.leaf bush1.leaf bush2.leaf bush_pink.leaf bush_dry.leaf bush_maple.leaf bush_snow.leaf bush_glow.leaf
cactus1 cactus2 cactus3 shroom1 glow1 glow2 glowtree1 glowtree2 glowtree3 crystal1 crystal2 icecrystal rock1 rock2 rock3 pebble boulder1 boulder2 sandrock1 sandrock2 icerock1 crag1 crag2 mesa1 mesa2 arch_sand arch_rock
island2 island2.leaf island4 island4.leaf hq hq.leaf frame gate gate.leaf arcade signpost ramp coin cone hay pumpkin snowman campfire lantern lantern_stone bench planter planter.leaf fence barrel crate windmill sails balloon sailboat rowboat pier ruin1 ruin2 milestone stall tower pavilion shrine em_trophy""".split()
raw = zlib.decompress(open(W + "world.pack", "rb").read()); n = struct.unpack("<I", raw[:4])[0]; head = json.loads(raw[4:4 + n]); body = raw[4 + n:]; out, blob = {}, b""
for k in WANT:
    h = dict(head[k]); size = h["v"] * 21 + h["i"] * 2; out[k] = {**h, "o": len(blob)}; blob += body[h["o"]:h["o"] + size]
os.makedirs(O, exist_ok=True); j = json.dumps(out, separators=(",", ":")).encode(); open(O + "ride.pack", "wb").write(zlib.compress(struct.pack("<I", len(j)) + j + blob, 9))
m = json.load(open(W + "tex.json")); c = Image.open(W + "tex_color.webp").convert("RGB"); s = 256; c.resize((c.width * s // m["size"], c.height * s // m["size"]), Image.LANCZOS).save(O + "tex.webp", quality=74, method=6)
f = Image.open(W + "foliage.webp").convert("RGBA"); f.resize((1024, 1024), Image.LANCZOS).save(O + "foliage.webp", quality=74, alpha_quality=80, method=6, exact=True)
print({k: os.path.getsize(O + k) for k in os.listdir(O)}, "triangles", sum(h["i"] for h in out.values()) // 3)
