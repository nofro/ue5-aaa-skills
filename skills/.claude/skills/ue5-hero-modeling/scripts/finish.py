"""Last step before export: bake ambient occlusion into the Masks attribute, then render a review sheet.

  import runpy; F = runpy.run_path(r"<skill>/scripts/finish.py")
  F["bake_ao"]([ob, ...], distance=0.6)              # fills Masks.G. About a second per 100k vertices
  F["review"]([ob, ...], r"D:/review/SM_Crate.png")  # 6 pictures in one sheet, plus numbers

The sheet shows: front, side, back three-quarter, main three-quarter, black silhouette, wireframe.
A 1.8 m grey figure stands next to assets between 0.5 and 60 m, to judge size.
Neither function changes shapes, modifiers or materials on your objects.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector


def _cycles(samples):
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples
    p = bpy.context.preferences.addons.get("cycles")
    if p:
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                p.preferences.compute_device_type = kind; p.preferences.get_devices()
                if any(d.type == kind for d in p.preferences.devices):
                    for d in p.preferences.devices:
                        d.use = d.type == kind
                    s.cycles.device = "GPU"; return
            except TypeError:
                continue
    s.cycles.device = "CPU"


def bake_ao(obs, distance=0.6, samples=48, alone=True):
    """alone=True bakes each object by itself, so that placed copies stay reusable."""
    s = bpy.context.scene; old = s.render.engine; _cycles(samples)
    w = s.world or bpy.data.worlds.new("World"); s.world = w; w.light_settings.distance = distance
    hidden = {o: o.hide_render for o in s.objects}
    for ob in obs:
        me = ob.data
        if me.users > 1 and any(o is not ob and o.data is me and o in obs[:obs.index(ob)] for o in s.objects):
            continue
        if alone:
            for o in s.objects:
                o.hide_render = o is not ob
        if not me.materials:
            me.materials.append(bpy.data.materials.new("M_Default"))
        t = me.color_attributes.new("_ao", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = t
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
        a = np.zeros(len(me.loops) * 4, np.float32); me.color_attributes["_ao"].data.foreach_get("color", a)
        m = me.color_attributes["Masks"]; b = np.zeros_like(a); m.data.foreach_get("color", b)
        ao = np.clip(a[0::4], 0, 1); st = np.zeros(len(me.polygons), np.int64); n = st.copy(); me.polygons.foreach_get("loop_start", st); me.polygons.foreach_get("loop_total", n)
        ao = np.maximum(ao, np.repeat(np.maximum.reduceat(ao, st), n) * .6)       # a corner buried in a neighbour must not blacken the whole face
        b[1::4] *= ao; m.data.foreach_set("color", b)
        me.color_attributes.remove(me.color_attributes["_ao"]); me.color_attributes.active_color = me.color_attributes["Masks"]
    for o, h in hidden.items():
        o.hide_render = h
    s.render.engine = old


def window_masks(obs, slots=("M_Window", "M_WindowDark")):
    """For M_Window of ue5-world-builder: writes into each pane's Masks where a point lies on it (R across from the left, G up)
    and how big the pane is (B width / 4 m, A height / 4 m). Panes stand upright and face -Y. Call it after bake_ao."""
    for ob in obs:
        me = ob.data; ids = {i for i, m in enumerate(me.materials) if m and m.name in slots}; m = me.color_attributes["Masks"]
        todo = {p.index for p in me.polygons if p.material_index in ids}; by = {}
        for i in todo:
            for v in me.polygons[i].vertices: by.setdefault(v, []).append(i)
        while todo:                                                      # one connected part at a time
            part, stack = set(), [todo.pop()]
            while stack:
                i = stack.pop(); part.add(i)
                for v in me.polygons[i].vertices:
                    for j in by[v]:
                        if j in todo: todo.discard(j); stack.append(j)
            c = [me.vertices[v].co for i in part for v in me.polygons[i].vertices]; x0, x1, z0, z1 = min(p.x for p in c), max(p.x for p in c), min(p.z for p in c), max(p.z for p in c)
            for i in part:
                for l in me.polygons[i].loop_indices:
                    p = me.vertices[me.loops[l].vertex_index].co; m.data[l].color = ((p.x - x0) / (x1 - x0), (p.z - z0) / (z1 - z0), (x1 - x0) / 4, (z1 - z0) / 4)


def preview_material(m, base=(.35, .35, .35), metal=0.0, rough=.55, worn=(.55, .54, .52), wear=.6, dirt=.7, emit=0.0):
    """A Blender stand-in for the Unreal master material, driven by the same masks."""
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out, bs = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    at, sep = N("ShaderNodeAttribute"), N("ShaderNodeSeparateColor"); at.attribute_name = "Masks"; L(at.outputs["Color"], sep.inputs[0])
    tc, nz, nb = N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise"), N("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 9; nb.inputs["Scale"].default_value = .8; nb.inputs["Detail"].default_value = 4
    L(tc.outputs["Object"], nz.inputs["Vector"]); L(tc.outputs["Object"], nb.inputs["Vector"])
    def math_(op, a, b, clamp=True):
        n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, b):
        n = N("ShaderNodeMix"); n.data_type = "RGBA"; L(f, n.inputs["Factor"])
        for k, v in ((6, a), (7, b)):
            if isinstance(v, tuple): n.inputs[k].default_value = (*v, 1)
            else: L(v, n.inputs[k])
        return n.outputs[2]
    chip = math_("MULTIPLY", math_("SUBTRACT", math_("ADD", math_("MULTIPLY", sep.outputs[0], .5), nz.outputs[0], False), 1.12 - .32 * wear, False), 14)
    var = math_("ADD", math_("MULTIPLY", sep.outputs[2], .35), math_("MULTIPLY", nb.outputs[0], .55), False)
    c = mix(math_("MULTIPLY", var, .8), tuple(x * 1.25 for x in base), tuple(x * .62 for x in base))
    c = mix(chip, c, worn) if wear else c
    gr = math_("MULTIPLY", math_("SUBTRACT", 1, sep.outputs[1]), dirt * 1.3)
    c = mix(gr, c, (.05, .043, .035)); L(c, bs.inputs["Base Color"])
    L(math_("ADD", math_("MULTIPLY", chip, 1.0 if wear else 0), metal), bs.inputs["Metallic"])
    L(math_("ADD", math_("MULTIPLY", nz.outputs[0], .5), rough - .25), bs.inputs["Roughness"])
    if emit:
        bs.inputs["Emission Color"].default_value = (*base, 1); bs.inputs["Emission Strength"].default_value = emit


def review(obs, path, size=760, samples=32, person=True, clay=False, views=None):
    """Render a contact sheet on a grey stage in a temporary scene. Returns measured facts."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    dg = bpy.context.evaluated_depsgraph_get(); pts, tris = [], 0
    for o in obs:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles); e.to_mesh_clear()
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    dim, mid = hi - lo, (lo + hi) / 2; rad = dim.length / 2
    main = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    sc = bpy.data.scenes.new("_review"); made = []
    def add(name, data):
        o = bpy.data.objects.new(name, data); sc.collection.objects.link(o); made.append(o); return o
    for o in obs:
        sc.collection.objects.link(o)
    mats = {}
    def flat(n, col, emit=False):
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = .8; mats[n] = m; return m
    import bmesh
    def prim(name, fn, mat):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); fn(bm); bm.to_mesh(me); bm.free(); me.materials.append(mat); return add(name, me)
    floor = prim("_floor", lambda b: bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=rad * 30), flat("_f", (.18, .18, .19))); floor.location = (mid.x, mid.y, lo.z)
    man = None
    if person and .5 < dim.length < 60:
        g = flat("_man", (.45, .45, .47))
        def body(b):
            bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=14, radius=.11); bmesh.ops.translate(b, verts=b.verts, vec=(0, 0, 1.69)); n = len(b.verts)
            for x, z, r, h in ((0, 1.18, .19, .72), (-.1, .44, .085, .9), (.1, .44, .085, .9), (-.26, 1.15, .055, .72), (.26, 1.15, .055, .72)):
                v = bmesh.ops.create_cone(b, cap_ends=True, segments=20, radius1=r * .85, radius2=r, depth=h)["verts"]; bmesh.ops.translate(b, verts=v, vec=(x, 0, z))
        man = prim("_person", body, g); man.location = (lo.x - .55, lo.y + dim.y * .3, lo.z)
    for n, loc, e, sz in (("_k", (-1.6, -2.2, 2.6), 5.0, 1.2), ("_r", (2.2, 1.6, 1.8), 4.0, 1.0), ("_l", (2.6, -1.8, .6), 1.0, 2.0)):
        l = bpy.data.lights.new(n, "AREA"); l.energy = e * 26 * rad * rad; l.size = sz * rad; o = add(n, l); o.location = mid + Vector(loc) * rad; o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.world = bpy.data.worlds.new("_w"); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.35, .4, .48, 1); bg.inputs[1].default_value = .35
    cam = add("_cam", bpy.data.cameras.new("_cam")); cam.data.lens = 60; cam.data.clip_end = rad * 100; sc.camera = cam
    if bpy.context.window: bpy.context.window.scene = sc
    old = None
    sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"; tmp = os.path.splitext(path)[0] + "_tmp.png"; sc.render.filepath = tmp
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = "GPU"
    clay_m = flat("_clay", (.5, .49, .47)); black = bpy.data.materials.new("_black"); black.use_nodes = True; nt = black.node_tree; nt.nodes.clear(); a, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission"); b.inputs[0].default_value = (0, 0, 0, 1); nt.links.new(b.outputs[0], a.inputs[0])
    vl = sc.view_layers[0]; tiles = []
    if clay: vl.material_override = clay_m
    def shot(d, zoom=1.0, target=mid):
        d = Vector(d).normalized(); q = d.to_track_quat("Z", "Y"); x, y = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
        box = [Vector((a, b, c)) - mid for a in (lo.x, hi.x) for b in (lo.y, hi.y) for c in (lo.z, hi.z)]
        dist = max(max(abs(p.dot(x)), abs(p.dot(y))) * 1.12 / .3 + p.dot(d) for p in box)              # .3 = half width at distance 1 for a 60 mm lens
        cam.location = target + d * dist / zoom; cam.rotation_euler = q.to_euler()
        bpy.ops.render.render(write_still=True, scene=sc.name)
        im = bpy.data.images.load(tmp); a = np.zeros(size * size * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); tiles.append(a.reshape(size, size, 4))
    for v in views or ((0, -1, .12), (1, -.05, .12), (.8, 1, .45), (-.8, -1, .42)):
        shot(v)
    old = vl.material_override; vl.material_override = black; floor.hide_render = True; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1; sc.cycles.samples = 8
    shot((-.8, -1, .42)); vl.material_override = clay_m; bg.inputs[0].default_value = (.5, .55, .6, 1); bg.inputs[1].default_value = .6; sc.cycles.samples = samples
    wire = []
    for o in obs:                                                       # wire tubes as thin geometry, on copies
        c = o.copy(); sc.collection.objects.link(c); made.append(c); w = c.modifiers.new("w", "WIREFRAME"); w.thickness = rad * .003; w.use_replace = False; w.material_offset = 0; wire.append(c)
        sc.collection.objects.unlink(o)
    if tris < 400000: shot((-.8, -1, .42), 1.5)
    else: tiles.append(np.ones((size, size, 4), np.float32) * .5)
    top = np.concatenate(tiles[3:6], 1); low = np.concatenate(tiles[0:3], 1); sheet = np.concatenate([low, top], 0)
    im = bpy.data.images.new("_sheet", size * 3, size * 2); im.pixels.foreach_set(sheet.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
    os.remove(tmp)
    if bpy.context.window: bpy.context.window.scene = main
    for o in made:
        d = o.data; own = not any(o2.data is d for o2 in obs); bpy.data.objects.remove(o)
        if own and hasattr(d, "users") and d.users == 0 and isinstance(d, bpy.types.Mesh): bpy.data.meshes.remove(d)
    w = sc.world; bpy.data.scenes.remove(sc); bpy.data.worlds.remove(w)
    for m in list(mats.values()) + [black]: bpy.data.materials.remove(m)
    return {"size_m": [round(x, 3) for x in dim], "triangles": tris, "materials": len({m.name for o in obs for m in o.data.materials if m}), "sheet": path}
