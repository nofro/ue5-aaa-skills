"""Rig and animate voxel characters: one bone per part, no blended weights, clips keyed in code, FBX for Unreal.

  blender -b --factory-startup --python-exit-code 1 --python voxrig.py -- example_characters.py Exports [SK_Ranger,...] [--sheet heroes.png]
Writes SK_<name>.fbx, Anim_<name>_Idle / _Run / _Attack / _Jump.fbx and reports through prep_for_ue5.py (ue5-blender-pipeline),
plus a .blend. Every part turns as a stiff block around its joint. Bones: root > body > head, hand_l, hand_r, ...; feet hang on root.
"""
import importlib.util
import json
import math
import os
import runpy
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from voxkit import floating, lattice, mesh, pictures, uv0, uv0y  # noqa: E402

C = 20.0                                            # centre of the shared part space, in cubes


def build(name, ch, mat):
    """dict from a character function -> (armature, mesh object, report)"""
    cube = ch["cube"]; at = lambda p: Vector(((p[0] - C) * cube, (p[1] - C) * cube, p[2] * cube)); parts = ch["parts"]; notes = []
    arm = bpy.data.armatures.new(name); rig = bpy.data.objects.new(name + "_Rig", arm); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    r = arm.edit_bones.new("root"); r.head = (0, 0, 0); r.tail = (0, 0, 4 * cube)
    for n, (v, j, up) in parts.items(): b = arm.edit_bones.new(n); b.head = at(j); b.tail = at(j) + Vector((0, 0, 4 * cube))           # all bones point up: x, y, z of a pose mean the same for each
    for n, (v, j, up) in parts.items(): arm.edit_bones[n].parent = arm.edit_bones[up or "root"]
    bpy.ops.object.mode_set(mode="OBJECT"); V, U0, U1, U2, own = [], [], [], [], []
    for i, (n, (v, j, up)) in enumerate(parts.items()):
        q, nn, c, s = mesh(v.a); lost = floating(np.pad(v.a > 0, ((0, 0), (0, 0), (1, 0))))
        if lost and lost < (v.a > 0).sum(): notes.append(f"{n}: {lost} loose cubes")
        V.append((q + i * .015 - [C, C, 0]) * cube); U0.append(np.stack([np.repeat(uv0(c), 4), np.repeat(uv0y(c), 4)], 1)); U1.append(np.stack([s.reshape(-1), np.full(len(c) * 4, cube)], 1)); U2.append(lattice(q, nn).reshape(-1, 2)); own += [i] * len(c) * 4      # faces sit on whole cubes: an own fraction per part means no two parts share a plane
    V = np.concatenate(V).reshape(-1, 3); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], np.arange(len(V)).reshape(-1, 4).tolist())
    for n, u in (("UVMap", U0), ("UVMap.001", U1), ("UVMap.002", U2)): u = np.concatenate(u).astype("f4") * [1, -1] + [0, 1]; me.uv_layers.new(name=n).data.foreach_set("uv", u.reshape(-1))      # Unreal turns v over when it reads FBX (not glTF)
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); own = np.array(own)
    for i, n in enumerate(parts): ob.vertex_groups.new(name=n).add(np.flatnonzero(own == i).tolist(), 1.0, "REPLACE")
    ob.parent = rig; ob.modifiers.new("Armature", "ARMATURE").object = rig
    return rig, ob, {"triangles": len(me.polygons) * 2, "bones": len(parts) + 1, "height_m": round(float(V[:, 2].max()), 3), "notes": notes}


def clips(ch):
    """name -> (frames, loop, pose(t 0..1) -> {part: (move in cubes, turn in degrees)}). Turn: x + = nod forward, y + = lean to its left, z + = turn to its left."""
    P, kind = ch["parts"], ch["kind"]; s, c, pi = math.sin, math.cos, math.pi; w = lambda t, k=1, o=0: s(2 * pi * (t * k + o)); heavy = kind == "heavy"; amp = .7 if heavy else 1
    hold = {"weapon_r": (0, 0, 0, 22, 0, 0), "weapon_l": (0, 0, 0, 6, 0, 0)}
    def ease(t, keys):
        for (a, x), (b, y) in zip(keys, keys[1:]):
            if t <= b: k = (t - a) / (b - a); k = k * k * (3 - 2 * k); return [p + (q - p) * k for p, q in zip(x, y)]
        return keys[-1][1]
    def feet(run, t):
        o = {}
        for n in P:
            if n.startswith("foot"):
                ph = (0 if "_l" in n else .5) + ((.5 if n.endswith("_b") else 0) if kind == "quad" else 0); a = w(t, 1, ph); lift = max(0, w(t, 1, ph + .25)); o[n] = (0, -a * 5 * run * amp, lift * 4 * run, a * 0 + lift * 30 * run - max(0, a) * 15 * run, 0, 0)
        return o
    def idle(t):
        b = w(t); o = {"body": (0, 0, b * .35, 0, 0, 0), "head": (0, 0, b * .25, 0, 0, w(t, 1, .1) * 4), "hand_l": (0, 0, w(t, 1, -.12) * .6, 0, 0, 0), "hand_r": (0, 0, w(t, 1, -.12) * .6, 0, 0, 0), "tail": (0, 0, 0, 0, 0, w(t, 2) * 14), "back": (0, 0, 0, -3 + 2 * w(t, 1, .2), 0, 0), "hat": (0, 0, 0, w(t, 1, -.2) * 1.5, 0, 0), **hold}; return o
    def run(t):
        a = w(t); up = abs(w(t, 1, .25)); q = kind == "quad"; o = {"body": (0, 0, up * 1.7 - .4, 8 if not q else a * 5, a * 3, a * -7), "head": (0, 0, w(t, 2, .1) * .5, -5 if not q else a * -5, a * -2, a * 6), "back": (0, 0, 0, -28 + 7 * w(t, 2), 0, 0), "tail": (0, 0, 0, -12, 0, w(t, 1, .2) * 22), "hat": (0, 0, up * .5, -4 + 3 * w(t, 2), 0, 0), "scarf": (0, 0, 0, -6 + 3 * w(t, 2), 0, 0), **hold}
        o["hand_l"] = (0, a * 5 * amp, 1.5 + abs(a), a * -30, 0, 0); o["hand_r"] = (0, -a * 5 * amp, 1.5 + abs(a), a * 30, 0, 0); o.update(feet(1, t)); return o
    def attack(t):
        z = [0] * 6; q = kind == "quad"; two = "weapon_r" not in P and not q
        r = ease(t, [(0, z), (.3, [0, 4, 9, -75, 0, 0]), (.48, [3, -8, 1, 80, 0, 25]), (.62, [3, -8, 0, 88, 0, 28]), (1, z)]); b = ease(t, [(0, z), (.3, [0, 1, .6, -8, 0, -22]), (.48, [0, -2.5, -.8, 14, 0, 26]), (.62, [0, -2.5, -.8, 14, 0, 28]), (1, z)])
        l = ease(t, [(0, z), (.3, [0, -3, 3, -25, 0, 0]), (.48, [0, 3, 1, 20, 0, 0]), (.62, [0, 3, 1, 20, 0, 0]), (1, z)]); o = {"body": b, "head": [0, 0, 0, -b[3] * .5, 0, -b[5] * .7], "hand_r": r, "hand_l": [r[0] * -1, r[1], r[2], r[3], 0, 0] if two and heavy else l, "tail": (0, 0, 0, 0, 0, -b[5]), "back": (0, 0, 0, -b[3] - 6, 0, 0), **hold}
        if q: g = ease(t, [(0, z), (.35, [0, 3, -1.5, 16, 0, 0]), (.5, [0, -7, 2.5, -20, 0, 0]), (.65, [0, -6, 1, -8, 0, 0]), (1, z)]); o = {"body": [0, g[1], abs(g[2]) * .3, -g[3] * .3, 0, 0], "head": [0, 0, 0, g[3] * 1.2, 0, 0]}
        o["foot_r"] = [0, b[1] * -1.2, 0, 0, 0, 0]; o["foot_l"] = [0, b[1] * 1.6, 0, 0, 0, 0]; return o
    def jump(t):                                                                    # stays in place: the movement code lifts the character
        z = [0] * 6; b = ease(t, [(0, z), (.15, [0, 0, -2, 8, 0, 0]), (.35, [0, 0, 1.2, -6, 0, 0]), (.75, [0, 0, .5, 4, 0, 0]), (.88, [0, 0, -2, 8, 0, 0]), (1, z)]); u = ease(t, [(0, z), (.15, z), (.35, [0, 0, 5, -20, 0, 0]), (.75, [0, 0, 6, -10, 0, 0]), (.88, z), (1, z)])
        o = {"body": b, "head": [0, 0, 0, -b[3], 0, 0], "hand_l": [1, 0, u[2], u[3], 0, 0], "hand_r": [-1, 0, u[2], u[3], 0, 0], "back": [0, 0, 0, -b[3] * 2, 0, 0], "tail": [0, 0, 0, u[3], 0, 0], "hat": [0, 0, u[2] * .15, 0, 0, 0], **hold}
        for n in P:
            if n.startswith("foot"): o[n] = [0, (1 if "_l" in n else -1) * u[2] * .4, u[2] * .5, -u[3] * .8, 0, 0]
        return o
    f = 1.5 if heavy else 1
    return {"Idle": (int(60 * f), idle), "Run": (int((20 if kind != "quad" else 16) * f), run), "Attack": (int(22 * f), attack), "Jump": (int(26 * f), jump)}


def animate(name, rig, ch, fps=30):
    bpy.context.scene.render.fps = fps; rig.animation_data_create(); cube = ch["cube"]
    for cn, (n, pose) in clips(ch).items():
        act = bpy.data.actions.new(cn); act.use_fake_user = True; rig.animation_data.action = act
        for f in range(n + 1):
            p = pose(f / n)
            for pb in rig.pose.bones:
                m = p.get(pb.name, (0,) * 6) if pb.name in ch["parts"] else (0,) * 6; R = pb.bone.matrix_local.to_3x3(); pb.rotation_mode = "QUATERNION"
                q = Euler([math.radians(a) for a in (m[3], m[4], m[5])], "XYZ").to_matrix(); pb.location = R.inverted() @ (Vector(m[:3]) * cube); pb.rotation_quaternion = (R.inverted() @ q @ R).to_quaternion()
                pb.keyframe_insert("location", frame=f + 1); pb.keyframe_insert("rotation_quaternion", frame=f + 1)
    rig.animation_data.action = bpy.data.actions["Idle"]


def pose(rig, clip, t):
    a = next(x for x in bpy.data.actions if x.name.split(".")[0] == clip and x.get("owner") == rig.name); rig.animation_data.action = a
    if hasattr(rig.animation_data, "action_slot") and a.slots: rig.animation_data.action_slot = a.slots[0]
    f = 1 + t * (a.frame_range[1] - 1); bpy.context.scene.frame_set(int(f), subframe=f % 1)


def frozen(ob):
    """A plain mesh copy of the current pose, for pictures."""
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = bpy.data.meshes.new_from_object(e); o = bpy.data.objects.new(ob.name + "_still", m); bpy.context.scene.collection.objects.link(o); return o


def main(module, out, only=None, picture=None):
    spec = importlib.util.spec_from_file_location("chars", os.path.abspath(module)); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); os.makedirs(out, exist_ok=True); out = os.path.abspath(out); pictures(out)
    prep = runpy.run_path(os.path.join(HERE, "..", "..", "ue5-blender-pipeline", "scripts", "prep_for_ue5.py"))["prep"]; sys.path.insert(0, HERE); import voxsheet; res, stills = {}, []
    for name, fn in mod.CHARACTERS.items():
        if only and name not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); mat = voxsheet.material(out + "/T_VoxelPalette.png"); ch = fn(); rig, ob, info = build(name, ch, mat); animate(name, rig, ch); bpy.context.scene.frame_set(1)
        r = prep(name=name, out=out, objects=[ob.name], pivot="origin", collision="none", anims=True); info["errors"], info["warnings"], info["clips"] = r["errors"], r["warnings"], [a["file"] for a in r.get("animations", [])]; res[name] = info; bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{name}.blend")
        for a in ("Idle", "Run", "Attack", "Jump"):
            rig.animation_data.action = bpy.data.actions[a]; n = clips(ch)[a][0]; bpy.context.scene.frame_set(int(1 + n * {"Idle": 0, "Run": .22, "Attack": .5, "Jump": .5}[a])); o = frozen(ob); u = [l.name for l in o.data.uv_layers]
            v = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); q = [np.zeros(len(o.data.loops) * 2) for _ in u]; [o.data.uv_layers[k].data.foreach_get("uv", q[i]) for i, k in enumerate(u)]; stills.append((name, a, v.reshape(-1, 3), q))
    if picture:
        bpy.ops.wm.read_factory_settings(use_empty=True); mat = voxsheet.material(out + "/T_VoxelPalette.png"); items = []
        for name, a, v, q in stills:
            me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 4).tolist())
            for i, u in enumerate(q): me.uv_layers.new(name=("UVMap", "UVMap.001", "UVMap.002")[i]).data.foreach_set("uv", u.astype("f4"))
            me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); items.append([o])
        voxsheet.sheet(items, picture, cols=8, yaw=28)
    print("VOXRIG " + json.dumps(res)); return res


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; pic = a[a.index("--sheet") + 1] if "--sheet" in a else None; main(a[0], a[1], a[2].split(",") if len(a) > 2 and not a[2].startswith("--") else None, pic)
