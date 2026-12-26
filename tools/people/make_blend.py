"""every character, piece of clothing, animal and vehicle as one Blender file with working skeletons: python make_blend.py out.blend (after the exports)"""
import bpy, sys, json, pickle, math, numpy as np, os
sys.path.insert(0, "."); import rig; from rig import ORDER, PARENT, SLOT, KINDS
out = os.path.abspath(sys.argv[-1]); W = json.load(open("/tmp/ward.json")); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30
KN = {v: k for k, v in KINDS.items()}; KN.update({13: "fur", 14: "scale", 15: "wing", 16: "sky", 17: "paint", 18: "lamp", 19: "tyre", 20: "screen"})
ROUGH = dict(skin=.5, hair=.5, gloss=.24, metal=.3, eye=.08, glass=.05, leather=.45, paint=.22, tyre=.8, wing=.6, screen=.1); mats = {}; lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
yup = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
def image(name, a, data=False):
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=False, is_data=data); q = np.ones((h, w, 4), np.float32); q[..., :3] = a[..., :3] / 255.; i.pixels.foreach_set(q.ravel()); i.update(); i.pack(); return i
def eye_image(c):
    n = 384; y, x = np.mgrid[0:n, 0:n]; u, v = (x + .5) / n * 4 - 2, (y + .5) / n * 4 - 2; r = np.hypot(u, v); a = np.arctan2(v, u); st = lambda p, q, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - p) / (q - p), 0, 1)); fib = .5 + .25 * np.sin(a * 23) + .25 * np.sin(a * 57 + r * 9); low = st(.75, -.95, v)
    I = lin(c)[None, None]; col = I * (.24 + 1.76 * low * (.55 + .45 * st(.4, .9, r)))[..., None] * (.55 + .95 * fib)[..., None]; col = col * (1 - .9 * st(.8, 1., r))[..., None]; k = st(.47, .56, r)[..., None]; col = np.array([.0035, .0025, .003]) * (1 - k) + col * k; k = st(.965, 1.05, r)[..., None]; col = col * (1 - k) + np.array([.93, .895, .87]) * k; h = np.hypot(u - .36, v - .40) < .2; col[h] = 1; return np.clip(col, 0, 1) ** (1 / 2.2) * 255
def mat(kind, pic=None, key=""):
    n = kind.capitalize() + (" " + key if key else "")
    if n in mats: return mats[n]
    m = mats[n] = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = ROUGH.get(kind, .85); b.inputs["Metallic"].default_value = 1. if kind == "metal" else 0.
    if pic:
        uv = t.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"; x = t.nodes.new("ShaderNodeTexImage"); x.image = pic[0]; t.links.new(uv.outputs[0], x.inputs[0]); t.links.new(x.outputs[0], b.inputs["Base Color"])
        if len(pic) > 1 and pic[1]: y = t.nodes.new("ShaderNodeTexImage"); y.image = pic[1]; nm = t.nodes.new("ShaderNodeNormalMap"); nm.space = "OBJECT"; nm.inputs[0].default_value = .0; t.links.new(uv.outputs[0], y.inputs[0]); t.links.new(y.outputs[0], nm.inputs[1])
    else: v = t.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; t.links.new(v.outputs[0], b.inputs["Base Color"])
    if kind in ("lamp", "glow", "screen"): t.links.new(v.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.5
    if kind == "skin": b.inputs["Subsurface Weight"].default_value = .12; b.inputs["Subsurface Radius"].default_value = (.02, .007, .004)
    if kind == "glass": b.inputs["Alpha"].default_value = .25
    return m
def coll(name, parent=None): c = bpy.data.collections.new(name); (parent or S.collection).children.link(c); return c
def armature(name, bones, parent, J, C, at=(0, 0, 0)):
    a = bpy.data.armatures.new(name); o = bpy.data.objects.new(name, a); C.objects.link(o); o.location = at; bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); eb = []; P = yup(np.array(J, float))
    kids = {i: [k for k, p in enumerate(parent) if p == i] for i in range(len(bones))}; main = dict(hips="spine", chest="neck", neck="head")
    for i, n in enumerate(bones):
        e = a.edit_bones.new(n); e.head = P[i]; K = kids[i]; k = next((q for q in K if bones[q] == main.get(n)), K[0] if len(K) == 1 else None); t = P[k] if k is not None and np.linalg.norm(P[k] - P[i]) > .012 else None
        if t is None: p = parent[i]; d = P[i] - P[p] if p >= 0 and n not in ("head", "hair", "jaw") and not n.startswith(("eye", "lid", "brow", "mou")) else np.array([0, 0, .1]); d = np.array([0, -.05, 0]) if n.startswith(("eye", "lid", "brow", "mou", "jaw")) else d; t = P[i] + d / max(np.linalg.norm(d), 1e-6) * (.18 if n == "head" else .05)
        e.tail = t; eb.append(e)
    for i, p in enumerate(parent):
        if p >= 0: eb[i].parent = eb[p]
    bpy.ops.object.mode_set(mode="OBJECT"); a.display_type = "STICK"; o.show_in_front = True; return o
def mesh(name, A, F, bones, arm, C, tint=None, face=None, hide=False):
    F = np.asarray(F); me = bpy.data.meshes.new(name); me.from_pydata(yup(A[:, :3]).tolist(), [], F.tolist()); n = len(A); c = A[:, 6:9].copy(); sl = A[:, 9].round().astype(int); kd = A[:, 10].round().astype(int)
    for s in set(sl.tolist()):
        h = (tint or {}).get(SLOT[s] if s < len(SLOT) else "")
        if s and h: c[sl == s] *= rgb(h)
        elif s and tint and "*" in tint: c[sl == s] *= rgb(tint["*"])
    q = np.ones((n, 4), np.float32); q[:, :3] = lin(c); me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", q.ravel()); uv = A[:, 13:15].copy(); eye = kd == 5; uv[eye] = uv[eye] / 4 + .5; L = me.uv_layers.new(name="UVMap"); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); L.data.foreach_set("uv", uv[vi].astype(np.float32).ravel())
    fk = kd[F[:, 0]]; painted = face is not None and True; ids, slot = {}, np.zeros(len(F), np.int32)
    for i, (k, u) in enumerate(zip(fk, uv[F[:, 0], 0])):
        key = (KN.get(int(k), "cloth"), bool(painted and k == 0 and u > -.5))
        if key[0] == "eye": h = "#%02x%02x%02x" % tuple((np.clip(c[F[i, 0]], 0, 1) * 255).round().astype(int)); key = ("eye", h)
        if key not in ids: ids[key] = len(ids); me.materials.append(mat("skin", face[1], face[0]) if key[1] is True else mat("eye", (EYES(key[1]),), key[1]) if key[0] == "eye" else mat(key[0]))
        slot[i] = ids[key]
    me.polygons.foreach_set("material_index", slot); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(); me.validate(); me.normals_split_custom_set_from_vertices(yup(A[:, 3:6]).tolist()) if len(me.vertices) == n and len(me.polygons) == len(F) else None
    o = bpy.data.objects.new(name, me); C.objects.link(o); w = A[:, 18:]
    for b in np.flatnonzero(w.max(0) > .004):
        if b < len(bones): g = o.vertex_groups.new(name=bones[b]); I = np.flatnonzero(w[:, b] > .004); [g.add([int(i)], float(w[i, b]), "REPLACE") for i in I]
    if arm: o.parent = arm; m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm
    if hide: o.hide_set(True); o.hide_render = True
    return o
EY = {}
def EYES(h):
    if h not in EY: EY[h] = image("eye " + h, eye_image(rgb(h)))
    return EY[h]
par = [ORDER.index(PARENT[b]) if PARENT.get(b) else -1 for b in ORDER]; find = lambda l, i: next((x for x in l if i in (x.get("style"), x["id"])), l[0])
# ---- Jagadeesan with the whole wardrobe
C = coll("Jagadeesan"); items, J, G, BJ, H = pickle.load(open("avatar_items.pkl", "rb")); T = np.load("/tmp/jag_tex.npy"); fc = ("Jagadeesan", (image("face Jagadeesan", T[0]), None)); arm = armature("Jagadeesan rig", ORDER, par, [J[b] for b in ORDER], C); show = {"head", "hair", "top.bandhgala", "pants.chinos", "shoes.loafers", "always"}; sub = {}
NM = dict(top="Tops", pants="Trousers", shoes="Shoes", hat="Hats", glasses="Glasses", neck="Neck", hand="Hand items")
for n, A, F in items:
    if "~" in n: continue
    g, _, i = n.partition("."); t = {"skin": W["skinTone"]}
    if g == "top": e = find(W["tops"], i); t.update({k: v for k, v in dict(top=e["color"], accent=e.get("accent"), shirt=e.get("shirt")).items() if v})
    if g == "pants": t["pants"] = find(W["pants"], i)["color"]
    if g == "shoes": e = find(W["shoes"], i); t.update(shoe=e["color"], sole=e.get("sole", "#ffffff"))
    for q, l in (("hat", "hats"), ("glasses", "glasses"), ("neck", "neck"), ("hand", "hand")):
        if g == q: e = find(W[l], i); t[q] = e.get("color", "#ffffff"); t.update({k: v for k, v in dict(accent=e.get("accent")).items() if v})
    K = C if g not in NM else sub.setdefault(g, None) or sub.__setitem__(g, coll(NM[g], C)) or sub[g]; mesh("Jagadeesan " + n, A, F, ORDER, arm, K, t, fc, n not in show)
print("avatar done", flush=True)
# ---- villagers
V = coll("Villagers"); items, SK, faces, HP = pickle.load(open("villager_items.pkl", "rb")); I = {n: (A, F) for n, A, F in items}; TX = np.load("/tmp/vill_tex.npy"); N = 512; wears = dict(m=[], f=[], k=[]); [wears[n[0]].append(n) for n in I if n[1:2] == "." and n[0] in "mfk" and "~" not in n and n[2:] not in faces]
col_ = ["#c8503c", "#2f8f86", "#4b66b8", "#b8476a", "#7a57b0", "#4f8a55", "#e0a03a", "#2f6f9f"]; used = set()
for i, (n, q) in enumerate(faces.items()):
    J, G = SK[q["sk"]]; JJ = {b: J[b] for b in ORDER}; JJ.update({k: np.array(v) for k, v in q["over"].items()}); at = (((i % 9) - 4) * .95, 1.6 + 1.3 * (i // 9), 0); c = coll(n.capitalize(), V); a = armature(n.capitalize() + " rig", ORDER, par, [JJ[b] for b in ORDER], c, at); L = q["layer"]; f = (n, (image("face " + n, TX[2 * L * N:(2 * L + 1) * N]), None)); lst = wears[q["sk"]]; w = lst[i % len(lst)]; used.add(w)
    t = dict(skin=q["skin"], hat=q["hat"], sole="#f2ede4", top=col_[i % 8], accent="#f2d28a", shirt="#f4efe6", pants="#33415f", shoe="#6a4430"); [mesh(f"{n.capitalize()} {p}", *I[k], ORDER, a, c, t, f) for p, k in (("head", "f." + n), ("hair", "h." + n), (w[2:], w))]
rest = coll("More outfits", V)
for k in ("m", "f", "k"):
    for w in wears[k]:
        if w not in used: mesh("Outfit " + w, *I[w], ORDER, None, rest, dict(skin="#bd8258", top="#2f8f86", accent="#f2d28a", shirt="#f4efe6", pants="#33415f", shoe="#6a4430", sole="#f2ede4"), None, True)
print("villagers done", flush=True)
# ---- animals and vehicles
for title, f, y, dx in (("Animals", "animals_items.pkl", -2.2, 1.1), ("Vehicles", "veh_items.pkl", -5.2, 3.2)):
    c = coll(title); items, heads = pickle.load(open(f, "rb")); D = {n: (A, F) for n, A, F in items}; k = len(heads)
    for i, (n, h) in enumerate(heads.items()):
        at = ((i - (k - 1) / 2) * dx, y, 0); cc = coll(n.capitalize(), c); a = armature(n + " rig", h["bones"], h["parent"], h["joint"], cc, at); tint = {"*": dict(bike="#d8232f", suv="#3f7fd0", hatch="#3fb99a", roadster="#2f78d8").get(n, "#ffffff")}
        for p in (n, n + ".glass"):
            if p in D: mesh(("Electric bike" if p == "bike" else p), *D[p], h["bones"], a, cc, tint)
# ---- light, camera, view
w = bpy.data.worlds.new("Soft sky"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.72, .80, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .65; l = bpy.data.lights.new("Sun", "SUN"); l.energy = 3.2; l.angle = .15; o = bpy.data.objects.new("Sun", l); o.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-28)); S.collection.objects.link(o)
c = bpy.data.cameras.new("Camera"); c.lens = 70; o = bpy.data.objects.new("Camera", c); o.location = (0, -7.0, 1.25); o.rotation_euler = (math.radians(88), 0, 0); S.collection.objects.link(o); S.camera = o; S.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"; S.view_settings.view_transform = "Standard"
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print("saved", os.path.getsize(out) // 1024, "KB,", len(bpy.data.objects), "objects")
