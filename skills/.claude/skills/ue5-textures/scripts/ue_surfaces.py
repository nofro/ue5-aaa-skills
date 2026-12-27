"""Import texture sets and use them in the open Unreal project (tested on 5.9).

  import runpy
  X = runpy.run_path(r"<skill>/scripts/ue_surfaces.py")
  X["setup"](folder=r"D:/Game/RawAssets/Surfaces", root="/Game/Materials", names=["Slate", "Pavers"])     # names=None: every set
  X["skin"]({"Rock": {"surface": "Rock_Rough", "TopAmount": .4}, "Ground": {"surface": "Ground_Rubble", "WorldXY": 1}}, root="/Game/Materials")

setup() reads surfaces.json, imports T_<Name>_D/_N/_ORM/_H with the right compression, makes the master M_Surface and one
instance MI_<Name> per set at its real size. A mesh slot called M_Slate gets MI_Slate through assign() of ue5-world-builder.
skin() gives a role that exists in a style file (Rock, Ground, Bark ...) a scanned surface instead of the plain M_Kit look.

M_Surface needs UV0 in metres and understands the Masks vertex colour of the kits: R edge wear, G occlusion, B random per part.
A few parameters do most of the work: Brightness, Tint, MacroStrength (hides repetition), PartShift (each block gets another piece
of the texture; 0 for bricks and tiles), WorldXY (1 on floors, so that pieces join), EdgeWear, Wet.
"""
import json
import os
import runpy

import unreal

_here = os.path.dirname(os.path.abspath(__file__)); _wb = os.path.normpath(os.path.join(_here, "..", "..", "ue5-world-builder", "scripts", "ue_materials.py"))
if not os.path.exists(_wb):
    raise RuntimeError("ue5-world-builder must be installed beside this skill: " + _wb)
M = runpy.run_path(_wb); Graph = M["Graph"]; assign = M["assign"]
EAL, MEL, MP, TC, ST = M["EAL"], M["MEL"], M["MP"], M["TC"], M["ST"]
SET = {"D": (TC.TC_DEFAULT, True, unreal.TextureGroup.TEXTUREGROUP_WORLD), "N": (TC.TC_NORMALMAP, False, unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP),
       "ORM": (TC.TC_MASKS, False, unreal.TextureGroup.TEXTUREGROUP_WORLD_SPECULAR), "H": (TC.TC_ALPHA, False, unreal.TextureGroup.TEXTUREGROUP_WORLD_SPECULAR)}


def import_sets(folder, dest, names, replace=False):
    tasks = []
    for n in names:
        for k in SET:
            f = next((p for p in (f"{folder}/T_{n}_{k}{e}" for e in (".png", ".jpg", ".tga")) if os.path.exists(p)), None)
            if not f:
                raise RuntimeError(f"T_{n}_{k} is missing in {folder}")
            if replace or not EAL.does_asset_exist(f"{dest}/T_{n}_{k}"):
                t = unreal.AssetImportTask(); t.filename, t.destination_path = f.replace("\\", "/"), dest; t.automated, t.replace_existing, t.save = True, True, False; tasks.append((t, f"{dest}/T_{n}_{k}", k))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t[0] for t in tasks])
    for _, p, k in tasks:
        x = unreal.load_asset(p); c, srgb, grp = SET[k]
        if not x:
            raise RuntimeError("not imported: " + p)
        for a, b in (("compression_settings", c), ("srgb", srgb), ("lod_group", grp)): x.set_editor_property(a, b)
        EAL.save_loaded_asset(x)
    return len(tasks)


def make_surface(path, tex, first, displace=False):
    g = Graph(path); m = g.m; vc = g.e("VertexColor"); R, G, B = (vc, "R"), (vc, "G"), (vc, "B"); S, V = g.S, g.V
    wp = g.mul(g.mask(g.e("WorldPosition"), "rg"), .01); metres = g.lerp(g.e("TextureCoordinate"), wp, S("WorldXY", 0))
    size = g.mask(V("SizeM", (2, 2, 0)), "rg"); uv = g.add(g.op("Divide", metres, size), g.mul(B, S("PartShift", 0)))
    d = g.tex("BaseColor", f"{tex}/T_{first}_D", uv, ST.SAMPLERTYPE_COLOR); o = g.tex("ORM", f"{tex}/T_{first}_ORM", uv); n = g.tex("Normal", f"{tex}/T_{first}_N", uv, ST.SAMPLERTYPE_NORMAL); h = g.tex("Height", f"{tex}/T_{first}_H", uv, ST.SAMPLERTYPE_ALPHA)
    # the same picture again, about 6 times larger: its soft light and dark areas breaks up the repetition
    mac = g.tex("Macro", f"{tex}/T_{first}_ORM", g.mul(uv, .171)); big = (mac, "G")
    k = g.op("Max", .4, g.add(1, g.add(g.mul(g.sub(B, .5), S("ColorVariation", .25)), g.mul(g.sub(big, S("MacroMean", .8)), g.mul(S("MacroStrength", .5), 4)))))
    col = g.mul(g.mul((d, "RGB"), V("Tint", (1, 1, 1))), g.mul(S("Brightness", 1), k))
    edge = g.sat(g.mul(g.sub(g.add(g.mul(R, S("EdgeWear", 0)), g.mul((h, "R"), .5)), .78), 6)); col = g.lerp(col, V("EdgeColor", (.35, .35, .34)), edge)
    up = g.mask(g.e("VertexNormalWS"), "b"); top = g.sat(g.mul(g.sub(g.add(g.mul(up, .75), g.mul((h, "R"), .55)), g.sub(1.3, S("TopAmount", 0))), 5)); col = g.lerp(col, g.mul(V("TopColor", (.05, .065, .02)), g.add(.5, (o, "G"))), top)
    dirt = g.sat(g.mul(g.sub(1, G), S("Dirt", .6))); col = g.lerp(col, V("DirtColor", (.028, .024, .019)), dirt)
    ro = g.sat(g.add((o, "G"), S("RoughnessAdd", 0))); ro = g.lerp(ro, .9, g.sat(g.add(top, dirt)))
    wn = g.e("Noise", scale=.004, levels=3, output_min=0.0, output_max=1.0, quality=1); g.link(g.e("WorldPosition"), wn, "")      # puddles fill the low parts first
    w = S("Wet", 0); damp = g.mul(g.sat(g.mul(w, 2)), g.sat(g.mul(g.sub(g.add(wn, g.mul(w, .5)), .55), 4))); pool = g.mul(g.sat(g.mul(g.sub(g.sub(g.mul(damp, 1.25), (h, "R")), .1), 8)), g.sat(g.mul(up, 2)))
    col = g.mul(col, g.lerp(1, .5, damp)); ro = g.lerp(g.lerp(ro, .32, g.mul(damp, .75)), .05, pool); met = g.mul((o, "B"), g.sub(1, g.sat(g.add(top, dirt))))
    xy = g.mul(g.mask(n, "rg"), g.mul(S("NormalStrength", 1), g.sub(1, pool))); nn = g.e("AppendVector"); g.link(xy, nn, "A"); g.link(g.mask(n, "b"), nn, "B")
    for x, p in ((col, MP.MP_BASE_COLOR), (ro, MP.MP_ROUGHNESS), (met, MP.MP_METALLIC), (nn, MP.MP_NORMAL), (g.mul(G, (o, "R")), MP.MP_AMBIENT_OCCLUSION)): g.out(x, p)
    if displace:
        m.set_editor_property("enable_tessellation", True); g.out((h, "R"), MP.MP_DISPLACEMENT)
    return g.done(unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)


def instance(slot, surface, info, root, params, master="M_Surface"):
    v = info[surface]; path = f"{root}/Instances/MI_{slot}"; T = f"{root}/Surfaces/T_{surface}_"
    i = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_" + slot, root + "/Instances", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m = unreal.load_asset(f"{root}/Master/{master}"); MEL.clear_all_material_instance_parameters(i); MEL.set_material_instance_parent(i, m)
    p = {"SizeM": [v["size_m"], v["size_m"] / v.get("aspect", 1), 0], "PartShift": 0 if v.get("pattern") else 7.31, "ColorVariation": .08 if v.get("pattern") else .25}
    mean, spread = v.get("rough", (.8, .06)); p.update(MacroMean=mean, MacroStrength=min(.5, .5 * .08 / max(spread, .01))); p.update(params)      # centred on this set, or a glossy one turns black
    for n, k in (("BaseColor", "D"), ("Normal", "N"), ("ORM", "ORM"), ("Height", "H"), ("Macro", "ORM")): MEL.set_material_instance_texture_parameter_value(i, n, unreal.load_asset(T + k))
    ok = {str(x) for x in list(MEL.get_scalar_parameter_names(m)) + list(MEL.get_vector_parameter_names(m))}
    for n, q in p.items():
        if n not in ok:
            raise RuntimeError(f"{slot}: M_Surface has no parameter called {n}")
        if isinstance(q, (list, tuple)): MEL.set_material_instance_vector_parameter_value(i, n, unreal.LinearColor(*q, 1))
        else: MEL.set_material_instance_scalar_parameter_value(i, n, float(q))
    MEL.update_material_instance(i); EAL.save_loaded_asset(i); return path


def _info(root, folder=None):
    f = os.path.join(unreal.SystemLibrary.get_project_saved_directory(), "surfaces_" + root.strip("/").replace("/", "_") + ".json")
    old = json.load(open(f)) if os.path.exists(f) else {}
    if folder:
        old.update(json.load(open(folder + "/surfaces.json", encoding="utf-8"))); json.dump(old, open(f, "w"))
    return old


def setup(folder, root="/Game/Materials", names=None, params=None, replace=False, displace=False):
    folder = folder.replace("\\", "/"); info = _info(root, folder); names = names or [n for n in info if any(os.path.exists(f"{folder}/T_{n}_D{e}") for e in (".png", ".jpg", ".tga"))]
    out = {"textures": import_sets(folder, root + "/Surfaces", names, replace)}
    for n, dis in (("M_Surface", False),) + ((("M_SurfaceDisplaced", True),) if displace else ()):
        p = f"{root}/Master/{n}"
        if replace and EAL.does_asset_exist(p):
            EAL.delete_asset(p)
        if not EAL.does_asset_exist(p):
            make_surface(p, root + "/Surfaces", names[0], dis); out.setdefault("masters", []).append(n)
    out["instances"] = [instance(n, n, info, root, (params or {}).get(n, {})) for n in names]; return out


def skin(roles, root="/Game/Materials"):
    info = _info(root); done = []
    for slot, p in roles.items():
        p = dict(p); s = p.pop("surface"); done.append(instance(slot, s, info, root, p, p.pop("master", "M_Surface")))
    return done
