"""What can the player do in this project? Run in the Unreal editor; reads only, changes nothing.

  runpy.run_path(r"<skill>/scripts/ue_player.py")["player"]()

Returns the character Blueprints with speed, jump, eye height and camera, and the signs of special moves
(wall-run, slide, grapple ...) with the place each sign was found. No sign means: build maps for walking.
A sign is a hint, not proof: open the place it names, since a word can belong to an unused or unfinished feature.
"""
import glob
import os
import re

import unreal

MOVES = {"wallrun": r"wall_?-?run", "slide": r"slid(e|ing)(?!r)", "grapple": r"grappl|grapnel", "doublejump": r"double_?jump|air_?jump|multi_?jump", "mantle": r"mantl|vault|ledge_?grab|climb",
         "dash": r"dash|dodge", "jetpack": r"jet_?pack|hover|glid(e|ing)", "zipline": r"zip_?line", "teleport": r"teleport|blink", "swim": r"swim", "vehicle": r"vehicle|chaoswheeled"}
QUIET = {"teleport", "swim", "slide", "vehicle", "mantle", "dash"}        # common words in code that have nothing to do with a move


def _signs(text, where, out, strict=False):
    for m, rx in MOVES.items():
        if strict and m in QUIET:                                       # in code, only names like StartSlide, bIsDashing, IA_Dash, DashAction
            rx = rf"(?:Start|Stop|Can|Is|Do|Try|Begin|End|IA)_?(?i:{rx})|(?i:{rx})(?:Action|Ability|Montage|Speed|Distance|Cooldown|Duration|Impulse)"
            hit = re.search(rx, text)
        else:
            hit = re.search(rx, text, re.I)
        if hit:
            out.setdefault(m, set()).add(where)


def player(limit=12):
    reg = unreal.AssetRegistryHelpers.get_asset_registry(); found, signs = [], {}
    for a in reg.get_assets_by_path("/Game", recursive=True):
        cls, name = str(a.asset_class_path.asset_name), str(a.asset_name)
        if cls in ("InputAction", "AnimMontage", "BlendSpace", "GameplayAbilityBlueprint"):
            _signs(name, f"{cls} {a.package_name}", signs)
        if cls != "Blueprint" or "Character" not in str(a.get_tag_value("NativeParentClass") or ""):
            continue
        g = unreal.load_object(None, f"{a.package_name}.{name}_C")
        d = unreal.get_default_object(g) if g else None
        if not isinstance(d, unreal.Character):
            continue
        m, c = d.character_movement, d.capsule_component
        jump = m.get_editor_property("jump_z_velocity"); grav = 980.0 * m.get_editor_property("gravity_scale")
        cams = d.get_components_by_class(unreal.CameraComponent)
        arms = d.get_components_by_class(unreal.SpringArmComponent)
        found.append({"blueprint": str(a.package_name), "native": str(a.get_tag_value("NativeParentClass")).split(".")[-1].strip("'"),
                      "run_m_s": round(m.get_editor_property("max_walk_speed") / 100, 2), "crouch_m_s": round(m.get_editor_property("max_walk_speed_crouched") / 100, 2),
                      "jump_height_m": round(jump * jump / (2 * grav) / 100, 2) if grav > 0 else None, "jumps": d.get_editor_property("jump_max_count"),
                      "step_cm": round(m.get_editor_property("max_step_height")), "eye_height_m": round((c.get_unscaled_capsule_half_height() + d.get_editor_property("base_eye_height")) / 100, 2),
                      "width_m": round(c.get_unscaled_capsule_radius() / 50, 2), "camera": "third person" if arms else "first person" if cams else "set in code or missing"})
        if d.get_editor_property("jump_max_count") > 1:
            signs.setdefault("doublejump", set()).add(f"{a.package_name}: jump count")
    root = os.path.abspath(unreal.Paths.project_dir())
    for f in glob.glob(root + "/Source/**/*.h", recursive=True) + glob.glob(root + "/Plugins/**/Source/**/*.h", recursive=True):
        try:
            _signs(open(f, encoding="utf8", errors="ignore").read(), os.path.relpath(f, root), signs, strict=True)
        except OSError:
            pass
    found.sort(key=lambda x: ("npc" in x["blueprint"].lower() or "enemy" in x["blueprint"].lower(), x["blueprint"]))
    return {"characters": found[:limit], "signs_of_special_moves": {k: sorted(v)[:5] for k, v in signs.items()},
            "note": "No signs: design for walking, crouching and a plain jump." if not signs else "Check each place before you design for the move. Speeds set in code while playing (sprint) are not shown."}
