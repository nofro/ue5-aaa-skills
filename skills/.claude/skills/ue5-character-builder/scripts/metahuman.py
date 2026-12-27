"""MetaHuman steps for the open Unreal editor (5.9). Needs the MetaHumanCharacter plugin enabled in the project.

  H = runpy.run_path(r"<skill>/scripts/metahuman.py")
  H["check"]()                                                              # what is installed, what is missing
  H["create"]("/Game/Characters/MetaHumans/Mara", height=172, feminine=.8, muscle=.6, fat=.3, skin=(.5, .45), eyes=(.8, .3))
  H["export_body"]("/Game/Characters/MetaHumans/Mara", r"D:/Game/Exports/mara_body.fbx")   # base for build_character.py
  H["own_skeleton"](result["skeleton"], "/Game/Art/Characters/SK_MetaHumanBody")   # plays the mannequin's animations
  H["status"]("/Game/Characters/MetaHumans/Mara")                            # rigged? textures? ready to assemble?
  H["finish"]("/Game/Characters/MetaHumans/Mara", user_agreed=True)          # ONLINE: Epic's service, the user's account
  H["wear"]("/Game/MetaHumans/Mara/BP_Mara", "/Game/Art/Characters/SK_Mara_Armor")

skin: (lightness 0 light .. 1 dark, redness 0..1). eyes: (warmth 0 blue/grey .. 1 brown, brightness 0..1). feminine, muscle, fat: 0..1.
"""
import os

import unreal

EAL = unreal.EditorAssetLibrary


def _sub():
    if not hasattr(unreal, "MetaHumanCharacterEditorSubsystem"):
        raise RuntimeError("The MetaHumanCharacter plugin is off. Enable 'MetaHuman Creator' in the project (ask first), then restart the editor")
    return unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)


class _Edit:
    """Opens the character for editing and always closes it again."""
    def __init__(self, path): self.c = unreal.load_asset(path); self.s = _sub()
    def __enter__(self):
        if not self.c: raise RuntimeError("no such MetaHuman character")
        self.mine = not self.s.is_object_added_for_editing(self.c)
        if self.mine and not self.s.try_add_object_to_edit(self.c): raise RuntimeError("cannot edit it; is it open in the MetaHuman editor?")
        return self.s, self.c
    def __exit__(self, *a):
        if self.mine and self.s.is_object_added_for_editing(self.c): self.s.remove_object_to_edit(self.c)


def check():
    r = {"plugin": hasattr(unreal, "MetaHumanCharacterEditorSubsystem")}
    r["core_data"] = EAL.does_directory_exist("/MetaHumanCharacter/Optional") and bool(EAL.list_assets("/MetaHumanCharacter/Optional", recursive=True))
    r["hair_and_clothes"] = [p.split(".")[0] for p in EAL.list_assets("/MetaHumanCharacter/Optional", recursive=True) if "/WI_" in p] if r["core_data"] else []
    if not r["core_data"]: r["to_do"] = "User: install 'MetaHuman Creator Core Data' in the Epic Games Launcher (Unreal Engine > Library > the engine's Options)"
    return r


def _body(s, c, want):
    L = {str(x.name): x for x in s.get_body_constraints(character=c, scale_measurement_ranges_with_height=False)}
    for n, v in want.items():
        if v is None: continue
        x = L[n]; lo, hi = x.min_measurement, x.max_measurement; x.is_active = True
        x.target_measurement = min(max(v, lo), hi) if n == "Height" else lo + (hi - lo) * min(max(v, 0), 1)
    s.set_body_constraints(character=c, body_constraints=list(L.values())); s.commit_body_state(character=c)


def create(path, height=None, feminine=None, muscle=None, fat=None, skin=None, eyes=None):
    """Make a character, or change one that exists. Works offline."""
    _sub(); d, n = path.rsplit("/", 1)
    if not EAL.does_asset_exist(path):
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(n, d, unreal.MetaHumanCharacter, unreal.new_object(type=unreal.MetaHumanCharacterFactoryNew))
    with _Edit(path) as (s, c):
        if any(v is not None for v in (height, feminine, muscle, fat)): _body(s, c, {"Height": height, "Masculine/Feminine": feminine, "Muscularity": muscle, "Fat": fat})
        if skin: k = c.skin_settings; k.skin.u, k.skin.v = skin; s.commit_skin_settings(c, k)
        if eyes:
            k = c.eyes_settings
            for e in (k.eye_left, k.eye_right): e.iris.primary_color_u, e.iris.primary_color_v = eyes; e.iris.secondary_color_u, e.iris.secondary_color_v = eyes
            s.commit_eyes_settings(c, k)
    EAL.save_asset(path); return path


def export_body(path, fbx, folder=None, full=False):
    """Body as a skeletal mesh asset and as FBX for Blender. Works offline and before rigging. full=True: head joined on."""
    folder = folder or path + "_Export"; n = path.rsplit("/", 1)[1]
    with _Edit(path) as (s, c):
        p = unreal.MetaHumanGeometryExportParams(); p.project_path = folder; p.head_skeletal_mesh, p.body_skeletal_mesh, p.full_body_skeletal_mesh = True, not full, full; p.overwrite_existing_assets = True
        unreal.MetaHumanCharacterExportBlueprintLibrary.export_geometry(c, p)
    made = [a.split(".")[0] for a in EAL.list_assets(folder)]; [EAL.save_asset(a, False) for a in made]; key = "fullbody" if full else "body"
    mesh = next((unreal.load_asset(a) for a in made if a.replace("_", "").lower().endswith(key) and isinstance(unreal.load_asset(a), unreal.SkeletalMesh)), None)
    if not mesh: raise RuntimeError(f"no body was exported, only {made}")
    os.makedirs(os.path.dirname(fbx), exist_ok=True); t = unreal.AssetExportTask(); o = unreal.FbxExportOption(); o.level_of_detail, o.collision = False, False
    t.object, t.filename, t.options, t.automated, t.prompt, t.replace_identical = mesh, fbx, o, True, False, True
    if not unreal.Exporter.run_asset_export_task(t): raise RuntimeError("FBX export failed")
    return {"mesh": mesh.get_path_name().split(".")[0], "skeleton": mesh.skeleton.get_path_name().split(".")[0], "fbx": fbx, "assets": made}


def own_skeleton(source, dest, animations_from="/Game/Characters/Mannequins/Meshes/SK_Mannequin"):
    """A copy of a MetaHuman skeleton in the project that also plays the mannequin's animations. Import armoured bodies on it."""
    d = unreal.load_asset(dest) if EAL.does_asset_exist(dest) else EAL.duplicate_asset(source, dest); m = unreal.load_asset(animations_from)
    if not d or not m: raise RuntimeError("skeleton not found")
    if not any(str(m.get_name()) in str(x) for x in d.get_editor_property("compatible_skeletons")): d.add_compatible_skeleton(m)
    EAL.save_loaded_asset(d)
    return dest


def status(path):
    with _Edit(path) as (s, c):
        return {"rig": str(s.get_rigging_state(c)) if hasattr(s, "get_rigging_state") else "unknown", "ready_to_assemble": s.can_build_meta_human(c, True), "log": "the reason is in the Output Log"}


def finish(path, user_agreed=False, quality="MEDIUM", out="/Game/MetaHumans"):
    """Rig the face, fetch the textures, assemble the game-ready Blueprint. The first two run on Epic's servers with the user's account:
    the editor may open a sign-in page, which only the user fills in."""
    if not user_agreed: raise RuntimeError("Ask the user first: this sends the character to Epic's MetaHuman service and needs their Epic sign-in")
    with _Edit(path) as (s, c):
        q = unreal.MetaHumanCharacterAutoRiggingRequestParams(); q.blocking, q.report_progress, q.rig_type = True, False, unreal.MetaHumanRigType.JOINTS_ONLY; s.request_auto_rigging(c, q)
        q = unreal.MetaHumanCharacterTextureRequestParams(); q.blocking, q.report_progress = True, False; s.request_texture_sources(c, q)
        if not s.can_build_meta_human(c, True): raise RuntimeError("rigging or textures did not arrive; read the Output Log")
        b = unreal.MetaHumanCharacterEditorBuildParameters(); b.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED; b.pipeline_quality = getattr(unreal.MetaHumanQualityLevel, quality)
        b.absolute_build_path, b.common_folder_path = out, out + "/Common"; s.build_meta_human(character=c, params=b)
    EAL.save_asset(path); return [a for a in EAL.list_assets(out) if "BP_" in a]


def wear(blueprint, mesh):
    """Give the assembled MetaHuman an armoured body made with build_character.py on its own exported body. Face and hair stay."""
    bp = unreal.load_asset(blueprint); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); L = unreal.SubobjectDataBlueprintFunctionLibrary; new = unreal.load_asset(mesh)
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        o = L.get_object(sub.k2_find_subobject_data_from_handle(h))
        if isinstance(o, unreal.SkeletalMeshComponent) and o.get_name().startswith("Body"):
            o.set_skeletal_mesh_asset(new); o.set_editor_property("override_materials", []); unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp); return o.get_name()
    raise RuntimeError("no Body component in " + blueprint)
