"""Import prep_for_ue5.py exports into Unreal and prove they arrived intact.

Run inside the open editor (Python console, or the MCP server's Python tool):
  import runpy
  mod = runpy.run_path(r"<skill>/scripts/import_to_ue5.py")
  result = mod["import_asset"](r"D:/Game/Exports/SM_Crate.fbx", "/Game/Art/Props", nanite=True)

Headless, only while the project is NOT open in an editor:
  UnrealEditor-Cmd.exe Game.uproject -run=pythonscript -nullrhi -unattended -stdout
    -script="<skill>/scripts/import_to_ue5.py D:/Game/Exports/SM_Crate.fbx /Game/Art/Props --nanite"

Needs the Python Editor Script Plugin; the root-bone check also needs Skeletal Mesh Modeling Tools.
Headless runs write the result to <name>.import.json beside the FBX.
Refuses to replace an existing asset unless replace=True (--replace).
Reads <name>.report.json beside the file, when there is one, to compare size and collision count.
"""
import json
import os
import sys

import unreal


def _import(path, folder, skeleton=None, replace=False, anim_only=True):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = path, folder
    t.automated, t.save, t.replace_existing = True, False, replace
    if skeleton:
        pipe = unreal.InterchangeGenericAssetsPipeline()
        common = pipe.get_editor_property("common_skeletal_meshes_and_animations_properties")
        common.set_editor_property("skeleton", skeleton)
        common.set_editor_property("import_only_animations", anim_only)
        over = unreal.InterchangePipelineStackOverride()
        over.add_pipeline(pipe)
        t.options = over
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return [unreal.load_asset(str(p).split(".")[0]) for p in t.get_editor_property("imported_object_paths")]


def _cls(assets, cls):
    return next((a for a in assets if isinstance(a, cls)), None)


def import_asset(path, folder, nanite=False, replace=False, save=True, walk_on_mesh=False, skeleton=None, lods=0):
    """walk_on_mesh=True collides with the visible triangles: for terrain, cliffs and stairs only.
    skeleton: path of an existing Skeleton asset, so that a character shares its animations.
    lods: total LOD count to generate for a skeletal mesh (4 is a good start; each has half the triangles).
    Prefer it to nanite for characters: in 5.9 Nanite drops the vertex colours of skeletal meshes."""
    path = os.path.abspath(path).replace("\\", "/")
    name = os.path.splitext(os.path.basename(path))[0]
    out = {"asset": f"{folder}/{name}", "problems": []}
    if not os.path.isfile(path):
        raise RuntimeError(f"no such file: {path}")
    if unreal.EditorAssetLibrary.does_asset_exist(out["asset"]) and not replace:
        raise RuntimeError(f"{out['asset']} already exists; pass replace=True to overwrite it")
    want = {}
    rp = os.path.splitext(path)[0] + ".report.json"
    if os.path.isfile(rp):
        with open(rp, encoding="utf-8") as fh:
            want = json.load(fh)

    assets = _import(path, folder, replace=replace, skeleton=unreal.load_asset(skeleton) if skeleton else None, anim_only=False)
    sm, sk = _cls(assets, unreal.StaticMesh), _cls(assets, unreal.SkeletalMesh)
    mesh = sm or sk
    if not mesh:
        raise RuntimeError(f"nothing usable was imported from {path}; see the Output Log")
    if mesh.get_name() != name:
        out["problems"].append(f"imported as {mesh.get_name()}, expected {name}")
    if sm:
        b = sm.get_bounding_box()
        size = [b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z]
        if want and not want.get("collision"):  # Unreal adds a hull of its own when the file has none
            unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(sm)
        if walk_on_mesh:
            sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        g = sm.get_editor_property("body_setup").get_editor_property("agg_geom")
        n = sum(len(g.get_editor_property(k)) for k in ("convex_elems", "box_elems", "sphere_elems", "sphyl_elems"))
        out["collision_shapes"] = n
        if want and n != len(want.get("collision", [])):
            out["problems"].append(f"{n} collision shapes arrived, {len(want['collision'])} were exported")
    else:
        old = sk.get_editor_property("nanite_settings")  # a replaced asset keeps its old settings and LODs
        if old.get_editor_property("enabled") and not nanite:
            old.set_editor_property("enabled", False)
            sk.set_editor_property("nanite_settings", old)
        ses = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        if ses.get_lod_count(sk) > 1:
            ses.regenerate_lod(sk, 1, True, False)
        e = sk.get_imported_bounds().box_extent  # get_bounds() grows with LODs
        size = [e.x * 2, e.y * 2, e.z * 2]
        if hasattr(unreal, "SkeletonModifier"):
            m = unreal.SkeletonModifier()
            m.set_skeletal_mesh(sk)
            root = m.get_all_bone_names()[0]
            s = m.get_bone_transform(root, False).scale3d
            out["root_bone"], out["root_scale"] = str(root), round(s.x, 3)
            if abs(s.x - 1) > 0.01:
                out["problems"].append(f"root bone scale is {s.x:.1f}, not 1: sockets and physics will break")
            if want.get("root_bone") and str(root) != want["root_bone"]:
                out["problems"].append(f"extra root bone '{root}' above '{want['root_bone']}'")
        else:
            out["root_scale"] = "not checked: enable the Skeletal Mesh Modeling Tools plugin"
    if nanite:  # skeletal meshes too, from 5.5 on
        if not sm:
            out["problems"].append("Nanite on a skeletal mesh drops its vertex colours (seen in 5.9): use lods=4 if the material reads masks from them")
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        mesh.set_editor_property("nanite_settings", ns)  # also rebuilds the mesh
        out["nanite"] = mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
    out["size_cm"] = [round(v, 1) for v in size]
    if want.get("size_cm") and any(abs(a - b) > max(1.0, b * 0.02) for a, b in zip(size, want["size_cm"])):
        out["problems"].append(f"size {out['size_cm']} differs from Blender's {want['size_cm']}")

    if sk and not sm and lods > 1:
        ses.regenerate_lod(sk, lods, True, False)
        out["lod_vertices"] = [ses.get_num_verts(sk, i) for i in range(ses.get_lod_count(sk))]
        if len(out["lod_vertices"]) != lods:
            out["problems"].append(f"{len(out['lod_vertices'])} LODs exist, {lods} were asked for")
    out["animations"] = []
    for an in want.get("animations", []):
        n = os.path.splitext(os.path.basename(an["file"]))[0]
        target = f"{folder}/{n}"
        if unreal.EditorAssetLibrary.does_asset_exist(target) and not replace:
            out["problems"].append(f"{target} already exists, skipped")
            continue
        src = os.path.join(os.path.dirname(path), os.path.basename(an["file"])).replace("\\", "/")
        seq = _cls(_import(src, folder, skeleton=sk.get_editor_property("skeleton"), replace=replace), unreal.AnimSequence)
        if not seq:
            out["problems"].append(f"{n}: no animation was imported")
            continue
        if seq.get_name() != n:  # Interchange may name it after the take inside the file
            unreal.EditorAssetLibrary.rename_loaded_asset(seq, target)
        length = unreal.AnimationLibrary.get_sequence_length(seq)
        out["animations"].append({"asset": target, "seconds": round(length, 3)})
        expect = (an["frames"][1] - an["frames"][0]) / an["fps"]
        if abs(length - expect) > 1.5 / an["fps"]:
            out["problems"].append(f"{n}: {length:.2f}s long, expected {expect:.2f}s")
    if save:
        unreal.EditorAssetLibrary.save_directory(folder, only_if_is_dirty=True, recursive=False)
    return out


if __name__ == "__main__" and len(sys.argv) >= 3:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    try:
        res = import_asset(args[0], args[1], nanite="--nanite" in sys.argv, replace="--replace" in sys.argv)
    except Exception as e:
        res = {"asset": None, "problems": [str(e)]}
    # unreal.log reaches Saved/Logs but not the terminal, so leave the result in a file as well.
    with open(os.path.splitext(args[0])[0] + ".import.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    unreal.log("IMPORT_RESULT " + json.dumps(res))
    if res["problems"]:
        unreal.log_error("IMPORT_PROBLEMS " + "; ".join(res["problems"]))
