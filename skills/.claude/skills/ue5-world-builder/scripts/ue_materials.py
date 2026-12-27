"""Create the master materials and a style's instances in the open Unreal project (tested on 5.9).

  import runpy
  M = runpy.run_path(r"<skill>/scripts/ue_materials.py")
  M["setup"](textures=r"D:/Game/RawAssets/Textures", style=r"<skill>/assets/style_scifi_industrial.json",
             root="/Game/Materials")

M_Kit      opaque, for anything built with hardsurface.py or nature.rock(). Reads the "Masks" vertex
           colour: R edges -> wear, G occlusion -> dirt, B random -> colour shift per part.
           UV0 is in metres, so tiling values are real sizes. 6 texture reads, no static switches.
M_Foliage  two-sided leaves and grass. Vertex colour B random tint, A wind sway. Fully opaque.
Instances are named MI_<material slot>, so assign() can put them on meshes by slot name.
Existing assets are kept unless replace=True.
"""
import json
import os

import unreal

EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP, TC, ST = unreal.MaterialProperty, unreal.TextureCompressionSettings, unreal.MaterialSamplerType


def import_textures(folder, dest, replace=False):
    tasks = []
    for f in sorted(os.listdir(folder)):
        n = os.path.splitext(f)[0]
        if f.lower().endswith((".png", ".tga")) and (replace or not EAL.does_asset_exist(f"{dest}/{n}")):
            t = unreal.AssetImportTask(); t.filename = os.path.join(folder, f).replace("\\", "/"); t.destination_path = dest
            t.automated, t.replace_existing, t.save = True, True, False; tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        n = os.path.splitext(os.path.basename(t.filename))[0]; x = unreal.load_asset(f"{dest}/{n}")
        if n.endswith("_N"):
            x.set_editor_property("compression_settings", TC.TC_NORMALMAP); x.set_editor_property("srgb", False)
        elif n.endswith(("_M", "_ORM")):
            x.set_editor_property("compression_settings", TC.TC_MASKS); x.set_editor_property("srgb", False)
        EAL.save_loaded_asset(x)                                   # unsaved settings break the material in the next launch
    return [os.path.basename(t.filename) for t in tasks]


class Graph:
    def __init__(self, path):
        folder, name = path.rsplit("/", 1)
        self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())

    def e(self, cls, **k):
        x = MEL.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), 0, 0)
        for a, b in k.items():
            x.set_editor_property(a, b)
        return x

    def link(self, a, b, pin):
        a, out = a if isinstance(a, tuple) else (a, "")
        if isinstance(a, (int, float)):
            a = self.e("Constant", r=float(a))
        if not MEL.connect_material_expressions(a, out, b, pin):
            raise RuntimeError(f"cannot connect {a.get_name()}.{out} to {b.get_name()}.{pin}")

    def op(self, cls, a, b):
        x = self.e(cls); self.link(a, x, "A"); self.link(b, x, "B"); return x

    def add(self, a, b): return self.op("Add", a, b)
    def sub(self, a, b): return self.op("Subtract", a, b)
    def mul(self, a, b): return self.op("Multiply", a, b)
    def sat(self, a): x = self.e("Saturate"); self.link(a, x, ""); return x
    def lerp(self, a, b, t): x = self.e("LinearInterpolate"); self.link(a, x, "A"); self.link(b, x, "B"); self.link(t, x, "Alpha"); return x
    def mask(self, a, c): x = self.e("ComponentMask", r="r" in c, g="g" in c, b="b" in c, a="a" in c); self.link(a, x, ""); return x
    def S(self, n, v, g="Surface"): return self.e("ScalarParameter", parameter_name=n, default_value=float(v), group=g)
    def V(self, n, c, g="Surface"): return self.e("VectorParameter", parameter_name=n, default_value=unreal.LinearColor(*c, 1), group=g)

    def tex(self, n, asset, uv, kind=ST.SAMPLERTYPE_MASKS):
        x = self.e("TextureSampleParameter2D", parameter_name=n, texture=unreal.load_asset(asset), sampler_type=kind, group="Textures",
                   sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        self.link(uv, x, "UVs"); return x

    def out(self, a, p):
        a, o = a if isinstance(a, tuple) else (a, ""); MEL.connect_material_property(a, o, p)

    def done(self, *usage):
        for u in usage:
            MEL.set_material_usage(self.m, u)
        MEL.layout_material_expressions(self.m); MEL.recompile_material(self.m); EAL.save_loaded_asset(self.m); return self.m


def make_kit(path, tex):
    g = Graph(path); vc = g.e("VertexColor"); R, G, B = (vc, "R"), (vc, "G"), (vc, "B")
    uv = g.e("TextureCoordinate"); part = g.mul(B, g.S("PartShift", 7.31))      # shift each part, so neighbours never match; 0 on terrain and rock
    fine_uv, big_uv = g.add(g.mul(uv, g.S("GrungeTiling", .45)), part), g.add(g.mul(uv, g.S("PatchTiling", .09)), g.mul(part, .5))
    f, b = g.tex("Grunge", tex + "/T_Grunge_M", fine_uv), g.tex("Patches", tex + "/T_Grunge_M", big_uv)
    st = g.tex("Streaks", tex + "/T_Streak_M", g.add(g.mul(uv, .22), part))
    big, fine, chip = (b, "R"), (f, "G"), (f, "B")
    tint, var = g.V("Tint", (.2, .2, .2)), g.S("ColorVariation", .3)
    k = g.add(g.mul(g.sub(B, .5), var), g.mul(g.sub(big, .5), var)); col = g.mul(tint, g.add(1, k))
    # wear: edges first, then clustered patches, then rust around both
    wear = g.S("Wear", .4); edge = g.mul(R, g.S("EdgeWear", .5))
    w0 = g.add(g.add(chip, g.mul(edge, g.lerp(.45, 1, big))), g.mul(g.sub(big, .55), .55))
    amt = g.sub(1.32, g.mul(wear, .5))
    chipm = g.sat(g.mul(g.sub(w0, amt), 11)); rustm = g.mul(g.sat(g.mul(g.sub(w0, g.sub(amt, .13)), 5)), g.S("Rust", .5))
    streak = g.mul(g.mul(g.sat(g.mul(g.sub((st, "R"), .58), 3)), g.sat(g.mul(g.sub(big, .42), 3))), g.S("Streaks", .3))
    col = g.lerp(col, g.V("RustColor", (.105, .042, .016)), g.sat(g.add(rustm, g.mul(streak, .55))))
    col = g.lerp(col, g.V("WearColor", (.28, .27, .26)), chipm)
    ao = g.sub(1, G); dirt = g.sat(g.mul(g.add(g.mul(ao, 1.5), g.mul(streak, .5)), g.mul(g.S("Dirt", .6), g.lerp(.55, 1.2, fine))))
    col = g.lerp(col, g.V("DirtColor", (.028, .024, .019)), dirt)
    n = g.mask(g.e("VertexNormalWS"), "b"); top = g.sat(g.mul(g.sub(g.add(g.mul(n, .75), g.mul(big, .55)), g.sub(1.25, g.S("TopAmount", 0))), 5))
    col = g.lerp(col, g.mul(g.V("TopColor", (.05, .065, .02)), g.lerp(.6, 1.4, fine)), top)
    ro = g.lerp(g.S("RoughMin", .35), g.S("RoughMax", .7), g.lerp(fine, big, .5))
    ro = g.lerp(g.lerp(ro, .85, g.sat(g.add(rustm, dirt))), .38, chipm); ro = g.lerp(ro, .92, top); wet = g.mul(g.sat(g.mul(g.S("Wet", 0), 20)), g.sat(g.mul(g.sub(big, g.sub(1.02, g.mul(g.S("Wet", 0), .5))), 9)))
    ro = g.lerp(ro, .06, wet); col = g.mul(col, g.lerp(1, .4, wet))
    me = g.lerp(g.S("Metallic", 0), g.S("WearMetallic", 1), chipm); me = g.mul(me, g.sub(1, g.sat(g.add(g.add(rustm, dirt), top))))
    nt = g.tex("DetailNormal", tex + "/T_Metal_N", g.add(g.mul(uv, g.S("NormalTiling", .5)), part), ST.SAMPLERTYPE_NORMAL)
    xy = g.mul(g.mask(nt, "rg"), g.mul(g.S("NormalStrength", .25), g.sub(1, wet))); nn = g.e("AppendVector"); g.link(xy, nn, "A"); g.link(g.mask(nt, "b"), nn, "B")
    for x, p in ((col, MP.MP_BASE_COLOR), (ro, MP.MP_ROUGHNESS), (me, MP.MP_METALLIC), (nn, MP.MP_NORMAL), (G, MP.MP_AMBIENT_OCCLUSION),
                 (g.mul(g.V("GlowColor", (1, .6, .25)), g.S("GlowNits", 0)), MP.MP_EMISSIVE_COLOR)):
        g.out(x, p)
    return g.done(unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)


def make_foliage(path):
    g = Graph(path); g.m.set_editor_property("two_sided", True); g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    vc = g.e("VertexColor"); uv = g.mask(g.e("TextureCoordinate"), "g")
    c = g.lerp(g.V("TintA", (.10, .12, .025)), g.V("TintB", (.22, .19, .05)), (vc, "B"))
    c = g.mul(c, g.lerp(g.S("RootDark", .35), 1.0, g.sat(g.mul(uv, 1.4))))
    n = g.e("Noise", scale=.002, levels=2, output_min=.65, output_max=1.3, quality=1); g.link(g.e("WorldPosition"), n, "")
    c = g.mul(c, n)                    # large patches across a field
    # wind: one cheap sine per vertex, phase from position
    wp = g.e("WorldPosition"); ph = g.mul(g.add(g.mask(wp, "r"), g.mul(g.mask(wp, "g"), .7)), .0045)
    s = g.e("Sine", period=6.28318); g.link(g.add(g.add(g.mul(g.e("Time"), g.S("WindSpeed", 1.6)), ph), g.mul((vc, "B"), 2)), s, "")
    d = g.mul(g.mul(g.V("WindDirection", (1, .4, -.15)), g.add(s, .5)), g.mul((vc, "A"), g.S("WindCm", 4)))
    for x, p in ((c, MP.MP_BASE_COLOR), (g.mul(c, g.S("Translucency", .9)), MP.MP_SUBSURFACE_COLOR), (g.S("Roughness", .6), MP.MP_ROUGHNESS), (g.S("Specular", .25), MP.MP_SPECULAR), (d, MP.MP_WORLD_POSITION_OFFSET)):
        g.out(x, p)
    return g.done(unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)


def make_instances(style, root):
    S = json.load(open(style, encoding="utf-8")) if isinstance(style, str) else style; made = []
    for n, p in S["materials"].items():
        p = dict(p); parent = p.pop("master", "M_Kit"); path = f"{root}/Instances/MI_{n}"
        i = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_" + n, root + "/Instances", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        m = unreal.load_asset(f"{root}/Master/{parent}"); MEL.set_material_instance_parent(i, m)
        ok = {str(x) for x in list(MEL.get_scalar_parameter_names(m)) + list(MEL.get_vector_parameter_names(m)) + list(MEL.get_texture_parameter_names(m))}
        for k, v in p.items():
            if k not in ok:
                raise RuntimeError(f"{n}: {parent} has no parameter called {k}")
            if isinstance(v, list): MEL.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v, 1))
            elif isinstance(v, str): MEL.set_material_instance_texture_parameter_value(i, k, unreal.load_asset(f"{root}/Textures/{v}"))
            else: MEL.set_material_instance_scalar_parameter_value(i, k, float(v))
        MEL.update_material_instance(i); EAL.save_loaded_asset(i); made.append(n)
    return made


def assign(mesh, root="/Game/Materials"):
    """Give a static or skeletal mesh asset the instance that matches each slot name (M_Paint -> MI_Paint)."""
    missing = []; prop = "static_materials" if isinstance(mesh, unreal.StaticMesh) else "materials"; L = list(mesh.get_editor_property(prop))
    for k, s in enumerate(L):
        n = str(s.get_editor_property("material_slot_name")); n = n[2:] if n.startswith("M_") else n; p = f"{root}/Instances/MI_{n}"
        if EAL.does_asset_exist(p):
            s.set_editor_property("material_interface", unreal.load_asset(p)); L[k] = s
        else:
            missing.append(n)
    mesh.set_editor_property(prop, L); return missing


def voxelize(meshes, on=True):
    """Far trees and bushes turn into tiny voxels instead of thinning out (Nanite Foliage, experimental in 5.9).
    Needs r.Nanite.Foliage=True under [/Script/Engine.RendererSettings] in DefaultEngine.ini and an editor restart. It also switches on
    the Voxels usage of every material involved: without it Unreal draws the far AND near tree in its grey default material.
    Voxels overwrite vertex alpha, which holds the wind strength here, so keep world_position_offset_disable_distance set."""
    if on and not unreal.SystemLibrary.get_console_variable_int_value("r.Nanite.Foliage"):
        raise RuntimeError("r.Nanite.Foliage is off: add it to DefaultEngine.ini and restart the editor first")
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); bases = set()
    for path in meshes:
        m = unreal.load_asset(path); s = m.get_editor_property("nanite_settings"); s.set_editor_property("enabled", True)
        s.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.VOXELIZE if on else unreal.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(m, s, True); EAL.save_loaded_asset(m)
        bases |= {x.get_editor_property("material_interface").get_base_material().get_path_name() for x in m.get_editor_property("static_materials") if x.get_editor_property("material_interface")}
    for b in sorted(bases) if on else ():
        if not b.startswith("/Engine/"):
            x = unreal.load_asset(b); MEL.set_material_usage(x, unreal.MaterialUsage.MATUSAGE_VOXELS); MEL.recompile_material(x); EAL.save_loaded_asset(x)
    return sorted(bases)


def setup(textures, style, root="/Game/Materials", replace=False):
    out = {"textures": import_textures(textures, root + "/Textures", replace)}
    for n, fn in (("M_Kit", lambda p: make_kit(p, root + "/Textures")), ("M_Foliage", make_foliage)):
        p = f"{root}/Master/{n}"
        if EAL.does_asset_exist(p):
            if not replace:
                continue
            EAL.delete_asset(p)
        fn(p); out.setdefault("masters", []).append(n)
    out["instances"] = make_instances(style, root); return out
