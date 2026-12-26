"""quick look: python studio.py out.jpg -- renders the meshes given by a scene function"""
import bpy, numpy as np, math
def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, c, rough=.6, sss=0, metal=0, coat=0, sheen=0, emit=0, vcol=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; lin = [((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c]
    b.inputs["Base Color"].default_value = (*lin, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.02, .008, .004); b.inputs["Subsurface Scale"].default_value = 1.
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .06
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    if emit: b.inputs["Emission Color"].default_value = (*lin, 1); b.inputs["Emission Strength"].default_value = emit
    if vcol: a = m.node_tree.nodes.new("ShaderNodeVertexColor"); a.layer_name = vcol; m.node_tree.links.new(a.outputs[0], b.inputs["Base Color"])
    return m
def hexc(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def mesh(name, V, F, material=None, smooth=True, off=(0, 0, 0), col=None, sub=0):
    P = np.asarray(V, float) + np.asarray(off); P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], [list(map(int, f)) for f in F]); me.update()
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if material: me.materials.append(material)
    if col is not None: a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([np.asarray(col, float), np.ones((len(V), 1))], 1).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if sub: s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    return o
def stage(bg=(.78, .84, .9), key=3.2):
    sc = bpy.context.scene; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*bg, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    def area(p, t, e, s, c=(1, 1, 1)):
        l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new("a", l); o.location = p; d = np.array(t, float) - np.array(p, float); from mathutils import Vector; o.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    area((-2.2, -3., 3.2), (0, 0, 1.2), 150 * key / 3, 1.6, (1, .96, .9)); area((3., -1.5, 1.6), (0, 0, 1.2), 34 * key / 3, 2.5, (.85, .92, 1)); area((1.2, 3., 2.8), (0, 0, 1.4), 130 * key / 3, 1.2, (1, .93, .85))
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat("floor", (.86, .87, .88), .9))
def shoot(out, views, size=(420, 560), spp=20):
    """views: list of (target xyz in game axes, yaw degrees, pitch, distance, lens)"""
    from PIL import Image; from mathutils import Vector
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.threads_mode = "AUTO"; sc.cycles.use_adaptive_sampling = True; sc.render.use_persistent_data = True
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; ims = []
    for i, (t, yaw, pitch, dist, lens) in enumerate(views):
        a, p = math.radians(yaw), math.radians(pitch); T = Vector((t[0], -t[2], t[1])); d = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p))); co.location = T + d * dist; co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.lens = lens; cam.clip_start = .01; sc.render.filepath = f"/tmp/_v{i}.png"; bpy.ops.render.render(write_still=True); ims.append(Image.open(f"/tmp/_v{i}.png").convert("RGB"))
    W = Image.new("RGB", (size[0] * len(ims), size[1])); [W.paste(m, (k * size[0], 0)) for k, m in enumerate(ims)]; W.save(out, quality=90)
