"""Check a Blender asset, build its Unreal collision, and export an FBX for UE5.

Works on temporary copies: the open scene and the .blend file are left as they were.
Written for Blender 4.1+ (tested on 5.2 LTS).

Background:
  blender -b Crate.blend --python-exit-code 1 --python prep_for_ue5.py -- --name SM_Crate --out Exports
Live, through Blender MCP (execute_blender_code):
  import runpy
  result = runpy.run_path(r"<skill>/scripts/prep_for_ue5.py")["prep"](name="SM_Crate", out=r"D:/Game/Exports")

Options (same names for prep()):
  --name       SM_* for static, SK_* for skeletal. Becomes the file and asset name.
  --objects    comma-separated object names. Default: selected meshes, else all meshes.
  --pivot      bottom (centre of the base, default) | origin (keep the active object's origin)
               | world (keep world 0,0,0; use for modular kit pieces)
  --collision  auto (default) | box | hull | parts | none
               auto: use UCX_/UBX_/USP_/UCP_<name>* objects if present, otherwise one hull
               parts: one convex hull per loose part
  --smooth     angle in degrees: mark sharper edges sharp and add weighted normals
  --weld       merge vertices closer than this many metres (off by default)
  --fix-normals  recalculate normals outside
  --anims      skeletal only: also bake and export every action, one Anim_* file each
  --check      report only, do not export
  --force      export even if the check found errors

Writes <out>/<name>.fbx and <out>/<name>.report.json, and prints PREP_RESULT <json>.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

COLLISION = ("UCX_", "UBX_", "USP_", "UCP_", "MCDCX_")
MAX_PARTS = 32
SPLIT_CHECK_TRIS = 5000  # below this, hard edges on every face cost next to nothing
MAX_HULL_POINTS = 32  # denser hulls cost physics time and gain nothing
CM = 100.0  # centimetres per metre


def _is_collision(o):
    return o.name.startswith(COLLISION)


def _bounds(meshes):
    pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    if not pts:
        raise RuntimeError("the asset has no vertices")
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def _check_mesh(o, errors, warnings):
    """Look for the faults that import without an error and then look or behave wrong."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    loose = sum(1 for v in bm.verts if not v.link_faces)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    thin = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    closed = bool(bm.faces) and not nonman and not open_edges and not loose
    inside_out = closed and bm.calc_volume(signed=True) < 0
    bm.free()
    if not tris:
        errors.append(f"{o.name}: no faces")
    if o.matrix_world.determinant() < 0:
        warnings.append(f"{o.name}: mirrored (negative) scale; normals are flipped back on export")
    if inside_out:
        errors.append(f"{o.name}: normals point inwards; rerun with --fix-normals")
    if nonman:
        warnings.append(f"{o.name}: {nonman} edges shared by 3+ faces (usually hidden interior faces)")
    if loose:
        warnings.append(f"{o.name}: {loose} loose vertices")
    if thin:
        warnings.append(f"{o.name}: {thin} zero-area faces (cause black shading and bad tangents)")
    if not me.uv_layers:
        errors.append(f"{o.name}: no UV map")
    if not [m for m in me.materials if m]:
        warnings.append(f"{o.name}: no material; Unreal will assign the grid material")
    return {"object": o.name, "tris": tris, "open_edges": open_edges, "uv_maps": len(me.uv_layers)}


def _render_vertices(me):
    """Vertices Unreal really stores: one more for every hard edge, UV seam or material border at a point."""
    n = len(me.loops)
    if not n:
        return 0
    idx = np.empty(n, np.int32)
    me.loops.foreach_get("vertex_index", idx)
    nor = np.empty(n * 3, np.float32)
    me.corner_normals.foreach_get("vector", nor)
    size = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", size)
    mat = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mat)
    cols = [idx[:, None], np.round(nor.reshape(n, 3) * 100).astype(np.int32), np.repeat(mat, size)[:, None]]
    for layer in me.uv_layers:
        uv = np.empty(n * 2, np.float32)
        layer.uv.foreach_get("vector", uv)
        cols.append(np.round(uv.reshape(n, 2) * 16384).astype(np.int32))
    rows = np.ascontiguousarray(np.hstack(cols))
    return len(np.unique(rows.view(np.dtype((np.void, rows.dtype.itemsize * rows.shape[1])))))


def _evaluated_copy(o, name, coll):
    """Mesh copy with modifiers applied and world transform baked into the vertices."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0:
        me.flip_normals()
    c = bpy.data.objects.new(name, me)
    coll.objects.link(c)
    return c


def _select(objs, active=None):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def _edit_bmesh(o, fn):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    fn(bm)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def _thin_out(points):
    """Keep the points that stick out furthest in evenly spread directions."""
    if len(points) <= MAX_HULL_POINTS:
        return points
    dirs = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    n = MAX_HULL_POINTS - len(dirs)
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * math.pi * (3 - math.sqrt(5))
        dirs.append(Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)))
    return [points[i] for i in sorted({max(range(len(points)), key=lambda k: points[k].dot(d)) for d in dirs})]


def _hull(points, name, coll):
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bm.verts.ensure_lookup_table()
    ret = bmesh.ops.convex_hull(bm, input=bm.verts, use_existing_faces=False)
    junk = {g for g in ret["geom_interior"] + ret["geom_unused"] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(junk), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(5), verts=bm.verts, edges=bm.edges)
    # The dissolve can leave slightly bent n-gons, so hull the surviving corners once more.
    corners = _thin_out([v.co.copy() for v in bm.verts])
    bm.free()
    bm = bmesh.new()
    for p in corners:
        bm.verts.new(p)
    if len(corners) >= 4:
        bmesh.ops.convex_hull(bm, input=bm.verts, use_existing_faces=False)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"{name}: cannot build a hull from flat or empty geometry; use --collision none")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    h = bpy.data.objects.new(name, me)
    coll.objects.link(h)
    return h


def _box_points(points):
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    return [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def _loose_parts(me):
    parent = list(range(len(me.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[a] = b
    groups = {}
    for v in me.vertices:
        groups.setdefault(find(v.index), []).append(v.co.copy())
    return [g for g in groups.values() if len(g) >= 4]


def _concavity(o):
    """Largest distance (m) that a vertex sticks out in front of one of the faces."""
    return max(((v.co - p.center).dot(p.normal) for p in o.data.polygons for v in o.data.vertices), default=0.0)


def _smooth(o, angle):
    _select([o])
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle), keep_sharp_edges=True)
    m = o.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    m.keep_sharp = True
    m.weight = 50
    m.mode = "FACE_AREA_WITH_ANGLE"
    bpy.ops.object.modifier_apply(modifier=m.name)


def _export(path, objs, active, anims=False, scale=1.0):
    _select(objs, active)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "ARMATURE"},
        axis_forward="-Y", axis_up="Z",
        global_scale=scale, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        mesh_smooth_type="FACE", colors_type="LINEAR", use_tspace=False, use_triangles=False,
        add_leaf_bones=False, use_armature_deform_only=False,
        bake_anim=anims, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
        bake_anim_simplify_factor=0.0, path_mode="STRIP")


def _static(name, meshes, colliders, pivot, collision, smooth, weld, fix_normals, coll, rep):
    copies = [_evaluated_copy(o, f"{name}__{i}", coll) for i, o in enumerate(meshes)]
    active = bpy.context.view_layer.objects.active
    if pivot == "origin":
        src = active if active in meshes else meshes[0]
        rep["pivot_from"] = src.name
        origin = src.matrix_world.translation.copy()
    elif pivot == "world":
        origin = Vector((0, 0, 0))
    else:
        lo, hi = _bounds(copies)
        origin = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    if len(copies) > 1:
        _select(copies)
        bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active if len(copies) > 1 else copies[0]
    body.name = body.data.name = name
    shift = Matrix.Translation(-origin)
    body.data.transform(shift)
    if weld:
        before = len(body.data.vertices)
        _edit_bmesh(body, lambda bm: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld))
        rep["welded_vertices"] = before - len(body.data.vertices)
    if fix_normals:
        _edit_bmesh(body, lambda bm: bmesh.ops.recalc_face_normals(bm, faces=bm.faces))
    if smooth:
        _smooth(body, smooth)

    hulls = []
    if collision == "auto" and colliders:
        for c in sorted(colliders, key=lambda o: o.name):
            h = _evaluated_copy(c, c.name + "__copy", coll)
            h.data.transform(shift)
            prefix = c.name.split("_", 1)[0]
            h["ue_name"] = f"{prefix}_{name}_{len(hulls) + 1:02d}"
            hulls.append(h)
    elif collision != "none":
        pts = [v.co.copy() for v in body.data.vertices]
        if collision == "box":
            groups = [_box_points(pts)]
        elif collision == "parts":
            groups = _loose_parts(body.data)
            if len(groups) > MAX_PARTS:
                raise RuntimeError(f"{len(groups)} loose parts is too many hulls; model UCX_ shapes by hand")
        else:
            groups = [pts]
        for i, g in enumerate(groups, 1):
            h = _hull(g, f"{name}__hull{i}", coll)
            h["ue_name"] = f"UCX_{name}_{i:02d}"
            hulls.append(h)
    size = max(body.dimensions) or 1.0
    for h in hulls:
        h.name = h.data.name = h["ue_name"]
        if h.name.startswith("UCX_") and _concavity(h) > size * 0.005:
            rep["warnings"].append(f"{h.name}: not convex; Unreal will fill in the hollow. Split it into convex pieces")
    rep["collision"] = [{"name": h.name, "vertices": len(h.data.vertices)} for h in hulls]
    lo, hi = _bounds([body])
    rep["size_cm"] = [round((hi[i] - lo[i]) * 100, 1) for i in range(3)]
    rep["tris"] = sum(len(p.vertices) - 2 for p in body.data.polygons)
    return [body] + hulls, body


def _fcurves(action):
    """F-curves of an action in both the old layout and the layered one (Blender 4.4+)."""
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    yield from bag.fcurves
    else:
        yield from action.fcurves


def _rig_actions(rig):
    names = {b.name for b in rig.data.bones}
    for act in bpy.data.actions:
        for fc in _fcurves(act):
            if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in names:
                yield act
                break


def _skeletal(name, meshes, coll, rep):
    rigs = {m.object for o in meshes for m in o.modifiers if m.type == "ARMATURE" and m.object}
    if len(rigs) != 1:
        raise RuntimeError(f"expected meshes bound to exactly one armature, found {len(rigs)}")
    rig = rigs.pop()
    if any(abs(s - 1) > 1e-4 for s in rig.matrix_world.to_scale()):
        raise RuntimeError(f"armature '{rig.name}' has unapplied scale {tuple(rig.scale)}; apply it first")
    roots = [b.name for b in rig.data.bones if not b.parent]
    if len(roots) != 1:
        raise RuntimeError(f"Unreal needs one root bone, found {len(roots)}: {roots[:5]}")
    rep["root_bone"] = roots[0]
    rep["bones"] = len(rig.data.bones)
    bones = {b.name for b in rig.data.bones if b.use_deform}

    # Exported plainly, a metre-scale rig reaches Unreal with its root bone scaled by 100, which
    # breaks sockets, attachments and physics. So the copies hold centimetres (data x100) and the
    # file is written with global_scale 0.01.
    to_cm = Matrix.Scale(CM, 4)
    rig2 = bpy.data.objects.new("rig_copy", rig.data.copy())
    coll.objects.link(rig2)
    rig2.data.transform(to_cm @ rig.matrix_world)
    rig2.data.pose_position = "POSE"
    out = []
    for o in meshes:
        c = o.copy()
        c.data = o.data.copy()
        c.animation_data_clear()
        coll.objects.link(c)
        mw = o.matrix_world.copy()
        c.parent = None
        other = [m for m in c.modifiers if m.type != "ARMATURE" and m.show_viewport]
        if other and c.data.shape_keys:
            rep["errors"].append(f"{o.name}: has shape keys and unapplied modifiers "
                                 f"({', '.join(m.name for m in other)}); apply the modifiers first")
        elif other:
            for m in c.modifiers:
                if m.type == "ARMATURE":
                    m.show_viewport = False
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            c.data = bpy.data.meshes.new_from_object(c.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        c.modifiers.clear()
        c.data.transform(to_cm @ mw, shape_keys=True)
        c.matrix_world = Matrix.Identity(4)
        c.modifiers.new("Armature", "ARMATURE").object = rig2
        idx = {g.index for g in c.vertex_groups if g.name in bones}
        used = [sum(1 for g in v.groups if g.group in idx and g.weight > 0) for v in c.data.vertices]
        loose, many = sum(1 for n in used if n == 0), sum(1 for n in used if n > 8)
        if loose:
            rep["errors"].append(f"{o.name}: {loose} vertices have no bone weight and will stay behind")
        if many:
            rep["warnings"].append(f"{o.name}: {many} vertices use more than 8 bones")
        c["ue_name"] = name if len(meshes) == 1 else f"{name}_{o.name}"
        out.append(c)
    bpy.context.view_layer.update()
    lo, hi = _bounds(out)
    rep["size_cm"] = [round((hi[i] - lo[i]) * 100 / CM, 1) for i in range(3)]
    rep["tris"] = sum(len(p.vertices) - 2 for c in out for p in c.data.polygons)
    return [rig2] + out, rig2, rig


def _export_anims(name, rig, rig2, out, rep):
    """One FBX per action. Samples the final pose, so IK, constraints and drivers are baked in."""
    sc = bpy.context.scene
    keep = (sc.frame_start, sc.frame_end, sc.frame_current)
    ad = rig.animation_data
    old = (ad.action, getattr(ad, "action_slot", None)) if ad else None
    order = [rig2.data.bones[b.name] for b in rig.data.bones]  # parents always come first
    rep["animations"] = []
    try:
        for act in list(_rig_actions(rig)):
            rig.animation_data_create().action = act
            if getattr(rig.animation_data, "action_suitable_slots", None) and not rig.animation_data.action_slot:
                rig.animation_data.action_slot = rig.animation_data.action_suitable_slots[0]
            first, last = (int(round(x)) for x in act.frame_range)
            rig2.animation_data_clear()
            prev = {}
            for f in range(first, last + 1):
                sc.frame_set(f)
                src = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
                world = src.matrix_world
                pose = {}
                for b in order:
                    m = world @ src.pose.bones[b.name].matrix
                    m.translation *= CM
                    pose[b.name] = m
                    kw = {}
                    if b.parent:
                        kw = {"parent_matrix": pose[b.parent.name], "parent_matrix_local": b.parent.matrix_local}
                    loc, rot, scl = b.convert_local_to_pose(m, b.matrix_local, invert=True, **kw).decompose()
                    if b.name in prev:
                        rot.make_compatible(prev[b.name])
                    prev[b.name] = rot
                    pb = rig2.pose.bones[b.name]
                    pb.rotation_mode = "QUATERNION"
                    pb.location, pb.rotation_quaternion, pb.scale = loc, rot, scl
                    for path in ("location", "rotation_quaternion", "scale"):
                        pb.keyframe_insert(path, frame=f)
            sc.frame_start, sc.frame_end = first, max(last, first + 1)
            clean = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in act.name)
            path = os.path.join(out, f"Anim_{name[3:]}_{clean}.fbx")
            _export(path, [rig2], rig2, anims=True, scale=1 / CM)
            rep["animations"].append({"action": act.name, "file": path, "frames": [first, last],
                                      "fps": round(sc.render.fps / sc.render.fps_base, 3)})
    finally:
        if old:
            ad.action = old[0]
            if old[0] and old[1]:
                ad.action_slot = old[1]
        sc.frame_start, sc.frame_end = keep[:2]
        sc.frame_set(keep[2])


def prep(name, out="Exports", objects=None, pivot="bottom", collision="auto", smooth=None,
         weld=None, fix_normals=False, anims=False, check=False, force=False):
    if not name.startswith(("SM_", "SK_")):
        raise ValueError("name must start with SM_ (static) or SK_ (skeletal)")
    if pivot not in ("bottom", "origin", "world") or collision not in ("auto", "box", "hull", "parts", "none"):
        raise ValueError("unknown pivot or collision option")
    skeletal = name.startswith("SK_")
    rep = {"name": name, "type": "skeletal" if skeletal else "static", "blender": bpy.app.version_string,
           "errors": [], "warnings": [], "meshes": [], "exported": None}
    vl = bpy.context.view_layer
    if bpy.context.mode != "OBJECT":
        raise RuntimeError("switch Blender to Object Mode first")

    if isinstance(objects, str):
        objects = [s.strip() for s in objects.split(",") if s.strip()]
    if objects:
        missing = [n for n in objects if n not in bpy.data.objects]
        if missing:
            raise RuntimeError(f"no such objects: {missing}")
        pool = [bpy.data.objects[n] for n in objects]
    else:
        pool = [o for o in vl.objects if o.select_get() and o.type == "MESH" and not _is_collision(o)]
        pool = pool or [o for o in vl.objects if o.type == "MESH"]
    meshes = [o for o in pool if o.type == "MESH" and not _is_collision(o)]
    if not meshes:
        raise RuntimeError("no mesh objects to export")
    # Hand-made collision counts when it names this asset or one of its source objects.
    targets = {name} | {o.name for o in meshes}
    colliders = [o for o in vl.objects if o.type == "MESH" and _is_collision(o)
                 and any(o.name.split("_", 1)[1] == t or o.name.split("_", 1)[1].startswith(t + "_") for t in targets)]

    unit = bpy.context.scene.unit_settings
    if unit.system != "NONE" and abs(unit.scale_length - 1) > 1e-6:
        rep["warnings"].append(f"scene unit scale is {unit.scale_length}, not 1.0; check the size in Unreal")

    selected, active = [o for o in vl.objects if o.select_get()], vl.objects.active
    coll = bpy.data.collections.new("__ue5_prep")
    renamed = []
    before = {k: set(getattr(bpy.data, k)) for k in ("objects", "meshes", "armatures", "actions")}
    try:
        bpy.context.scene.collection.children.link(coll)
        for o in meshes:
            rep["meshes"].append(_check_mesh(o, rep["errors"], rep["warnings"]))
        if fix_normals:
            rep["errors"] = [e for e in rep["errors"] if "normals point inwards" not in e]
        # The copies need the exact Unreal names, so move anything already using them aside.
        for data in (bpy.data.objects, bpy.data.meshes):
            for d in list(data):
                if d.name == name or d.name == "Armature" or d.name.startswith(COLLISION):
                    renamed.append((d, d.name))
                    d.name = "__keep_" + d.name
        original = {d: n for d, n in renamed}
        for d in colliders:
            d["__src"] = original.get(d, d.name)
        if skeletal:
            exp, act, rig = _skeletal(name, meshes, coll, rep)
            act.name = "Armature"
            for c in exp[1:]:
                c.name = c.data.name = c["ue_name"]
        else:
            for c in colliders:  # give the exporter back the prefix it needs to read
                c.name = "__" + c["__src"]
            exp, act = _static(name, meshes, _Named.wrap(colliders), pivot, collision, smooth, weld,
                               fix_normals, coll, rep)
            tris = sum(p.loop_total - 2 for p in act.data.polygons)
            rep["render_vertices"] = _render_vertices(act.data)
            if tris > SPLIT_CHECK_TRIS and rep["render_vertices"] > tris:
                rep["warnings"].append(f"{rep['render_vertices']} stored vertices for {tris} triangles: nearly every face has "
                                       "hard edges or its own UV island. Smooth it or join UV islands (Epic: ideally fewer vertices than triangles, 2 to 1 is a problem)")
        wrong = [o.name for o in exp if "." in o.name]
        if wrong:
            raise RuntimeError(f"name clash, cannot export as {wrong}")
        if max(rep["size_cm"]) > 10000 or max(rep["size_cm"]) < 1:
            rep["warnings"].append(f"size is {rep['size_cm']} cm; is the model in metres?")
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import zfight
            rep["z_fighting"] = zfight.find(meshes)
            for z in rep["z_fighting"][:5]:
                rep["warnings"].append(f"z-fighting at {z['at']} m, {z['cm2']} cm2, materials {z['materials']}: separate or delete one surface")
        except ImportError:
            rep["warnings"].append("zfight.py is missing: overlapping surfaces were not checked")
        if not check and (force or not rep["errors"]):
            out = os.path.abspath(bpy.path.abspath(out))
            os.makedirs(out, exist_ok=True)
            path = os.path.join(out, name + ".fbx")
            _export(path, exp, act, scale=1 / CM if skeletal else 1.0)
            rep["exported"] = path
            if skeletal and anims:
                _export_anims(name, rig, act, out, rep)
            with open(os.path.join(out, name + ".report.json"), "w", encoding="utf-8") as fh:
                json.dump(rep, fh, indent=2)
    finally:
        for k in ("objects", "meshes", "armatures", "actions"):
            data = getattr(bpy.data, k)
            for d in [d for d in data if d not in before[k]]:
                data.remove(d)
        bpy.data.collections.remove(coll)
        for c in colliders:
            if "__src" in c:
                del c["__src"]
        for d, n in renamed:
            d.name = n
        vl.update()
        for o in vl.objects:
            if o:  # the list can hold empty slots right after a removal
                o.select_set(o in selected)
        vl.objects.active = active
    return rep


class _Named:
    """Collision object seen under its original name while the real one is moved aside."""

    def __init__(self, o):
        self._o, self.name = o, o["__src"]

    def __getattr__(self, k):
        return getattr(self._o, k)

    @staticmethod
    def wrap(objs):
        return [_Named(o) for o in objs]


def _main():
    import argparse
    ap = argparse.ArgumentParser(prog="prep_for_ue5.py")
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", default="Exports")
    ap.add_argument("--objects")
    ap.add_argument("--pivot", default="bottom", choices=["bottom", "origin", "world"])
    ap.add_argument("--collision", default="auto", choices=["auto", "box", "hull", "parts", "none"])
    ap.add_argument("--smooth", type=float)
    ap.add_argument("--weld", type=float)
    ap.add_argument("--fix-normals", action="store_true")
    ap.add_argument("--anims", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    rep = prep(**vars(a))
    print("PREP_RESULT " + json.dumps(rep))
    if rep["errors"] and not a.force:
        raise SystemExit(1)


if __name__ == "__main__":
    _main()
