"""runs inside the full Blender (with a screen): draws the strokes with the sculpt brushes, saves the new points and a clay picture"""
import bpy, json, sys, time, traceback, numpy as np
from mathutils import Vector, Matrix
from bpy_extras.view3d_utils import location_3d_to_region_2d as P2
def run():
    try:
        t0 = time.time(); D = np.load("/tmp/clay0.npz"); V, F = D["V"], D["F"]; W = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1); [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
        me = bpy.data.meshes.new("Clay head"); me.from_pydata(W.tolist(), [], F.tolist()); [setattr(p, "use_smooth", True) for p in me.polygons]; o = bpy.data.objects.new("Clay head", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
        w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == "VIEW_3D"); r = next(r for r in a.regions if r.type == "WINDOW"); sp = a.spaces.active; rv = sp.region_3d; ctx = lambda: bpy.context.temp_override(window=w, area=a, region=r); sp.shading.light = "MATCAP"; sp.shading.studio_light = "clay_brown.exr" if "clay_brown.exr" in [s.name for s in bpy.context.preferences.studio_lights] else sp.shading.studio_light; sp.shading.color_type = "SINGLE"; sp.shading.single_color = (1, 1, 1); sp.shading.show_cavity = True; sp.overlay.show_overlays = False; sp.show_gizmo = False; sp.show_region_header = False; sp.show_region_toolbar = False
        def look(n):
            q = Vector(n).to_track_quat("Z", "Y"); rv.view_rotation = q; rv.view_location = (0, 0, 0); rv.view_distance = .62; rv.view_perspective = "ORTHO"; rv.update()
        def shot(path, n): 
            look(n); bpy.context.scene.render.resolution_x = 900; bpy.context.scene.render.resolution_y = 900; bpy.context.scene.render.image_settings.file_format = "PNG"; bpy.context.scene.render.filepath = path; rv.view_distance = .24; rv.view_location = (0, 0, .015); rv.update(); me_ = bpy.data.objects["Clay head"].data; me_.update(); bpy.context.view_layer.update()
            with ctx(): bpy.ops.render.opengl(write_still=True, view_context=True)
        shot("/tmp/clay_before.png", (0, -1, .05))
        with ctx(): bpy.ops.object.mode_set(mode="SCULPT")
        sc = bpy.context.tool_settings.sculpt; sc.use_symmetry_x = True; me.use_mirror_x = True; ups = bpy.context.tool_settings.unified_paint_settings; ups.use_unified_size = False; ups.use_unified_strength = False; S = json.load(open("/tmp/strokes.json")); used = {}
        N = D["N"]; 
        from mathutils.kdtree import KDTree
        kd = KDTree(len(W)); [kd.insert(p, i) for i, p in enumerate(W)]; kd.balance()
        for k, s in enumerate(S):
            b = bpy.data.brushes[s["brush"]]; sc.brush = b; b.use_locked_size = "SCENE"; b.unprojected_radius = s["rad"]; b.strength = s["strength"]; b.use_pressure_strength = True; b.use_pressure_size = False; b.spacing = 8; P = [Vector((x, -z, y)) for x, y, z in s["P"]]; n = np.mean([N[kd.find(p)[1]] for p in P], 0); look((n[0], -n[2], n[1])); st = []
            for i, (p, pr) in enumerate(zip(P, s["pr"])): m = P2(r, rv, p) or (0, 0); st.append(dict(name="s", mouse=tuple(m), mouse_event=tuple(m), pen_flip=False, is_start=i == 0, location=tuple(p), pressure=pr, size=50., time=i * .02, x_tilt=0., y_tilt=0.))
            with ctx(): bpy.ops.sculpt.brush_stroke(stroke=st, mode="INVERT" if s["inv"] and s["brush"] != "Crease" else "NORMAL")
            used[s["brush"]] = used.get(s["brush"], 0) + 1
        with ctx(): bpy.ops.object.mode_set(mode="OBJECT")
        A = np.empty(len(W) * 3, np.float32); me.vertices.foreach_get("co", A); A = A.reshape(-1, 3); d = A - W; print("strokes", used, "moved", int((np.linalg.norm(d, axis=1) > 1e-6).sum()), "max mm", round(float(np.abs(np.linalg.norm(d, axis=1)).max() * 1000), 2), "time", round(time.time() - t0, 1), flush=True); np.save("/tmp/clay1.npy", np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1)); shot("/tmp/clay_after.png", (0, -1, .05)); shot("/tmp/clay_side.png", (.62, -.78, .08)); bpy.ops.wm.save_as_mainfile(filepath="/tmp/clay_head.blend")
    except Exception: traceback.print_exc()
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(run, first_interval=.5)
