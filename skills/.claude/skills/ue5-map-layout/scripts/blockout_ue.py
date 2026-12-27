"""Build a plan.json as a greybox in the open Unreal level, ready to play-test. Metres become centimetres.

In the editor's Python tool:
  import runpy
  runpy.run_path(r"<skill>/scripts/blockout_ue.py")["blockout"](r"D:/Game/plan.json")

Every actor goes in the Outliner folder "Blockout/<name>" and carries the tag Blockout_<name>.
Running it again replaces only actors with that tag. Plan Y is flipped, as with any Blender or
map drawing, so the level seen from above in Unreal matches the plan.
Blocks given as pts become one box around their outline; model rocks and curves properly later.
"""
import json
import math

import unreal


def blockout(plan, ground=True):
    P = json.load(open(plan)); name = P.get("name", "map"); tag = "Blockout_" + name
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    old = [a for a in eas.get_all_level_actors() if unreal.Name(tag) in a.tags]
    for a in old:
        eas.destroy_actor(a)
    cube, n = unreal.load_asset("/Engine/BasicShapes/Cube"), 0
    grid = unreal.load_asset("/Engine/EngineMaterials/WorldGridMaterial")  # squares show the scale while play-testing

    def box(label, x, y, z, sx, sy, sz, yaw=0.0):
        nonlocal n
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * 100, -y * 100, z * 100), unreal.Rotator(roll=0, pitch=0, yaw=-yaw))
        a.static_mesh_component.set_static_mesh(cube); a.static_mesh_component.set_material(0, grid); a.set_actor_scale3d(unreal.Vector(sx, sy, sz)); done(a, label)

    def done(a, label):
        nonlocal n
        a.set_actor_label(label); a.tags = [unreal.Name(tag)]; a.set_folder_path("Blockout/" + name); n += 1

    if ground:
        xs, ys = [p[0] for p in P["bounds"]], [p[1] for p in P["bounds"]]
        box("BO_Ground", (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, -0.25, max(xs) - min(xs), max(ys) - min(ys), 0.5)
    for i, b in enumerate(P["blocks"]):
        h, label = b.get("h", 4), "BO_" + str(b.get("id") or f"{b.get('kind', 'block')}_{i}")
        if "rect" in b:
            cx, cy, w, d = b["rect"][:4]; yaw = b["rect"][4] if len(b["rect"]) > 4 else 0
        else:
            xs, ys = [p[0] for p in b["pts"]], [p[1] for p in b["pts"]]
            cx, cy, w, d, yaw = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys), 0
        if not b.get("doors"):
            box(label, cx, cy, h / 2, w, d, h, yaw); continue
        a = math.radians(yaw); t = 0.5                                 # hollow: four walls cut at the doors, and a roof
        world = lambda u, v: (cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
        local = [((x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a), k) for x, y, k in b["doors"]]
        for side, (along, off, horiz) in enumerate(((w, -d / 2 + t / 2, 1), (w, d / 2 - t / 2, 1), (d, -w / 2 + t / 2, 0), (d, w / 2 - t / 2, 0))):
            cuts = sorted((max(-along / 2, (u if horiz else v) - k / 2), min(along / 2, (u if horiz else v) + k / 2)) for u, v, k in local if abs((v if horiz else u) - off) < 1.0)
            pos = -along / 2
            for s, e in cuts + [(along / 2, None)]:
                if s - pos > 0.05:
                    m = (s + pos) / 2; x, y = world(m, off) if horiz else world(off, m)
                    box(f"{label}_wall{side}", x, y, h / 2, (s - pos) if horiz else t, t if horiz else (s - pos), h, yaw)
                if e is not None:                                       # lintel over the door
                    top = min(2.6, h - 0.3); m = (s + e) / 2; x, y = world(m, off) if horiz else world(off, m)
                    box(f"{label}_lintel{side}", x, y, (h + top) / 2, (e - s) if horiz else t, t if horiz else (e - s), h - top, yaw)
                    pos = e
        box(label + "_roof", cx, cy, h - 0.1, w, d, 0.2, yaw)
    for s in P["spawns"]:
        a = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(s["at"][0] * 100, -s["at"][1] * 100, 100)); done(a, "BO_Spawn_" + s["id"])
    for o in P.get("objectives", []):
        a = eas.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(o["at"][0] * 100, -o["at"][1] * 100, 50)); done(a, "BO_Objective_" + o["id"])
    return {"spawned": n, "replaced": len(old)}
