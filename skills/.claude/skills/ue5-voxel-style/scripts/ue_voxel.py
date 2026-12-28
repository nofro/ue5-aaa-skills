"""Import voxel meshes and build a finished voxel level in the open Unreal project (tested on 5.9).

  import runpy
  V = runpy.run_path(r"<skill>/scripts/ue_voxel.py")
  V["setup"]()                                                        # materials and sky, once
  V["import_folder"](r"D:/Game/Exports/Props", "/Game/Voxel/Props")   # .glb files, with collision from models.json
  V["import_folder"](r"D:/Game/Exports/Meadow", "/Game/Voxel/Meadow")
  V["build"]("/Game/Maps/L_Meadow", r"D:/Game/Exports/Meadow", "/Game/Voxel/Meadow", "/Game/Voxel/Props", look="noon")
  V["set_look"]("dusk")                                               # change light, sky and haze of the open level

A world is 100 to 200 meshes: import takes a minute or two. Existing assets are kept unless replace=True;
build() empties and refills only a level that it made itself. Import only GLB files you made or trust.
"""
import json
import math
import os

import unreal

EAL, MEL, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
ROOT, TAG, V3 = "/Game/Voxel/Common", "VoxelStyle", unreal.Vector

# Colours are linear RGB. Exposure is fixed at 1, so a light value means the same on every screen: sun about 3.5, sky about 1.
LOOKS = {
    "noon": dict(sun=4.6, sun_color=(1, .90, .72), pitch=-42, yaw=-52, sky=2.6, sky_tint=(1, .86, .68), top=(.010, .085, .62), mid=(.035, .30, .95), low=(.30, .72, 1.0), haze=(.10, .36, .86), start=70, end=900, haze_max=.90, night=0),
    "golden": dict(sun=5.2, sun_color=(1, .62, .30), pitch=-20, yaw=-60, sky=.80, sky_tint=(.80, .82, 1), top=(.045, .10, .46), mid=(.42, .32, .50), low=(1.0, .56, .26), haze=(.72, .40, .30), start=60, end=800, haze_max=.88, night=0),
    "winter": dict(sun=4.0, sun_color=(1, .86, .74), pitch=-28, yaw=-48, sky=1.0, sky_tint=(.72, .84, 1), top=(.03, .14, .60), mid=(.12, .42, .92), low=(.62, .86, 1.0), haze=(.26, .52, .90), start=50, end=700, haze_max=.92, night=0),
    "dusk": dict(sun=1.5, sun_color=(1, .42, .34), pitch=-9, yaw=-65, sky=.50, sky_tint=(.60, .60, 1), top=(.018, .016, .12), mid=(.16, .055, .26), low=(.80, .19, .20), haze=(.24, .085, .27), start=45, end=650, haze_max=.92, night=.6),
    "night": dict(sun=1.0, sun_color=(.50, .68, 1), pitch=-38, yaw=-50, sky=.7, sky_tint=(.55, .70, 1), top=(.003, .008, .055), mid=(.008, .030, .130), low=(.030, .110, .270), haze=(.012, .045, .120), start=35, end=520, haze_max=.94, night=1),
}


# What the detailed look changes in the light: softer sun, more of the film curve, haze that the sun lights up, cloud shadows
DETAILED = {"noon": dict(sun=7.2, sun_color=(1, .88, .68), pitch=-38, sky=4.2, sky_tint=(1, .74, .46), tone=.65, saturation=1.02, soft=1.2, shafts=.4, clouds=.4, bloom=.6, vignette=.3, ao=.7, haze=(.14, .42, .88), top=(.010, .10, .66), mid=(.04, .36, 1.05), low=(.40, .80, 1.1))}
DETAILED |= {"golden": dict(sun=6.4, sky=1.9, mid=(.40, .30, .58), low=(1.1, .58, .24), tone=.75, soft=1.2, shafts=1.0, clouds=.5, bloom=.8, vignette=.3, ao=.7), "winter": dict(sky=2.0, tone=.75, soft=1.2, shafts=.5, clouds=.5, bloom=.6, vignette=.3, ao=.7), "dusk": dict(sun=2.2, sky=1.1, tone=.7, shafts=.8, bloom=.9, vignette=.35, ao=.7), "night": dict(sun=1.5, sky=1.8, tone=.7, shafts=.5, bloom=1.0, vignette=.35, ao=.7)}
CHIMNEY = dict.fromkeys(("SM_House_A", "SM_House_B", "SM_House_C", "SM_House_Snow"), "find")      # smoke: "find" = the highest point of the model, or (x, y) in cm


# The detailed look: grain, every cube its own tint; a rim (EdgeRound, EdgeLine) only where a cube ends in the open (UV0.y). Works from UV2 (place on the cube grid) and UV1.y (cube size).
DETAIL_HLSL = """
float3 n = normalize(N), X = normalize(AX), Y = normalize(AY), Z = normalize(AZ), T, B; float2 at = float2(UV.x, Row);
if (abs(dot(n, Z)) > .6) { T = X; B = -Y; } else if (abs(dot(n, X)) > .6) { T = -Y; B = Z; } else { T = X; B = Z; }
float4 c = Pal.SampleLevel(PalSampler, at, 0), w = Surf.SampleLevel(SurfSampler, float2(UV.x, .25), 0), q = Surf.SampleLevel(SurfSampler, float2(UV.x, .75), 0);
float size = max(AO.y, .01); float2 fw = max(abs(DDX(L)) + abs(DDY(L)), 1e-5); float px = max(fw.x, fw.y);          // cubes per pixel: everything small fades out before it can shimmer
float bw = clamp(Edge / size, .03, .16), near = saturate(bw / px - .4); float2 f = frac(L), lo = saturate(1 - f / bw), hi = saturate((f - 1 + bw) / bw); uint open = (uint)floor(saturate(UV.y) * 15.999);          // which sides end in the open: no rim where cubes touch
float2 s = hi * float2((open >> 1) & 1, (open >> 3) & 1) - lo * float2(open & 1, (open >> 2) & 1); s *= abs(s);
float2 d = L * size * .5; float t = 1.0 / 1024, lod = max(0, log2(px * size * 512)); float h = dot(Det.SampleLevel(DetSampler, d, lod) - .5, w), hx = dot(Det.SampleLevel(DetSampler, d + float2(t, 0), lod) - .5, w), hy = dot(Det.SampleLevel(DetSampler, d + float2(0, t), lod) - .5, w);
float fine = saturate(1.5 - px * size * 60); float3 id = float3(floor(L), dot(n, float3(3, 5, 7))); float a = frac(sin(dot(id, float3(12.99, 78.23, 37.7))) * 43758.5), b = frac(a * 91.7 + .37);
float tint = saturate(1.2 - px * 3); c.rgb *= 1 + (a - .5) * CubeTint * tint; c.rgb *= lerp(1, lerp(float3(1.06, 1, .90), float3(.94, 1, 1.08), b), CubeTint * 1.6 * tint);
c.rgb *= max(.2, 1 + h * Grain); c.rgb *= (1 - Line * max(abs(s.x), abs(s.y)) * near) * lerp(1 - Side, 1, abs(n.z)); float k = saturate(lerp(1, AO.x, Shade)); c.rgb = lerp(c.rgb * lerp(c.rgb, 1, .35) * float3(.90, .90, 1), c.rgb, k);
Normal = normalize(n + (T * s.x + B * s.y) * Bevel * near - (T * (hx - h) + B * (hy - h)) * Relief * fine); Rough = clamp(q.r - h * .35, .06, 1); Metal = q.g; Leaf = c.rgb * w.b; Glow = c.rgb * c.a * 8; return c.rgb;
"""


class G:
    """Small material builder."""
    def __init__(s, name, **props):
        p = f"{ROOT}/{name}"; old = EAL.does_asset_exist(p)                                    # an existing one is redrawn in place, so levels keep their links
        s.m = unreal.load_asset(p) if old else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
        if old: MEL.delete_all_material_expressions(s.m)
        [s.m.set_editor_property(k, v) for k, v in props.items()]
    def e(s, cls, *links, **k):
        x = MEL.create_material_expression(s.m, getattr(unreal, "MaterialExpression" + cls), 0, 0); [x.set_editor_property(a, b) for a, b in k.items()]
        for pin, a in links:
            a, o = a if isinstance(a, tuple) else (a, "")
            if isinstance(a, (int, float)): a = s.e("Constant", r=float(a))
            if not MEL.connect_material_expressions(a, o, x, pin): raise RuntimeError(f"{cls}.{pin}")
        return x
    def S(s, n, v): return s.e("ScalarParameter", parameter_name=n, default_value=float(v))
    def C(s, n, c): return s.e("VectorParameter", parameter_name=n, default_value=unreal.LinearColor(*c, 1))
    def mul(s, a, b): return s.e("Multiply", ("A", a), ("B", b))
    def lerp(s, a, b, t): return s.e("LinearInterpolate", ("A", a), ("B", b), ("Alpha", t))
    def out(s, a, p):
        a, o = a if isinstance(a, tuple) else (a, "")
        if not MEL.connect_material_property(a, o, p): raise RuntimeError(str(p))
    def done(s, *use): [MEL.set_material_usage(s.m, u) for u in use]; MEL.layout_material_expressions(s.m); MEL.recompile_material(s.m); EAL.save_loaded_asset(s.m); return s.m


def _import(files, dest, replace=False):
    T = []
    for f in files:
        t = unreal.AssetImportTask(); t.filename, t.destination_path = f, dest; t.automated, t.save, t.replace_existing = True, False, replace; T.append(t)
    if T: unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(T)
    return {t.filename: [str(p).split(".")[0] for p in t.get_editor_property("imported_object_paths")] for t in T}


def _hlsl(g, code, out, extra=(), **ins):
    """Custom node: ins = inputs by name, extra = further outputs (name, number of channels)."""
    kind = {1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 2: unreal.CustomMaterialOutputType.CMOT_FLOAT2, 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3}; x = g.e("Custom"); L = []
    for n in ins: i = unreal.CustomInput(); i.set_editor_property("input_name", n); L.append(i)
    x.set_editor_property("inputs", L); L = []
    for n, k in extra: o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", kind[k]); L.append(o)
    x.set_editor_property("additional_outputs", L); x.set_editor_property("output_type", kind[out]); x.set_editor_property("code", code)
    for n, a in ins.items():
        a, o = a if isinstance(a, tuple) else (a, "")
        if isinstance(a, (int, float)): a = g.e("Constant", r=float(a))
        if not MEL.connect_material_expressions(a, o, x, n): raise RuntimeError("Custom." + n)
    return x


def _detailed(name, plant):
    """M_VoxelDetail for everything solid; the plant version lets light through leaves and moves in the wind."""
    U = unreal.MaterialUsage; props = dict(tangent_space_normal=False)
    if plant: props.update(shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, max_world_position_offset_displacement=60.0)
    g = G(name, **props); ST = unreal.MaterialSamplerType; tex = lambda n, a, t: g.e("TextureObjectParameter", parameter_name=n, texture=unreal.load_asset(f"{ROOT}/{a}"), sampler_type=t)
    axis = lambda *v: g.e("Transform", ("", g.e("Constant3Vector", constant=unreal.LinearColor(*v, 0))), transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    x = _hlsl(g, DETAIL_HLSL, 3, (("Normal", 3), ("Rough", 1), ("Metal", 1), ("Leaf", 3), ("Glow", 3)), UV=g.e("TextureCoordinate"), AO=g.e("TextureCoordinate", coordinate_index=1), L=g.e("TextureCoordinate", coordinate_index=2), N=g.e("VertexNormalWS"), AX=axis(1, 0, 0), AY=axis(0, 1, 0), AZ=axis(0, 0, 1),
              Pal=tex("Palette", "T_VoxelPalette", ST.SAMPLERTYPE_COLOR), Surf=tex("Surface", "T_VoxelSurface", ST.SAMPLERTYPE_LINEAR_COLOR), Det=tex("Detail", "T_VoxelDetail", ST.SAMPLERTYPE_LINEAR_COLOR), Row=g.S("PaletteRow", .5),
              Edge=g.S("EdgeWidth", .022), Bevel=g.S("EdgeRound", .75), Line=g.S("EdgeLine", .13), Side=g.S("SideShade", .12), CubeTint=g.S("CubeTint", .16), Grain=g.S("Grain", .9), Relief=g.S("Relief", 2.2), Shade=g.S("CornerShade", .6))
    g.out((x, "return"), MP.MP_BASE_COLOR); g.out((x, "Normal"), MP.MP_NORMAL); g.out((x, "Rough"), MP.MP_ROUGHNESS); g.out((x, "Metal"), MP.MP_METALLIC); g.out(g.S("Specular", .35), MP.MP_SPECULAR)
    g.out(g.e("Add", ("A", (x, "Glow")), ("B", g.mul((x, "return"), g.S("SelfLight", 0)))), MP.MP_EMISSIVE_COLOR)
    if plant:
        g.out(g.mul((x, "Leaf"), g.S("LeafLight", 1.6)), MP.MP_SUBSURFACE_COLOR); w = g.e("WorldPosition")
        base = g.e("TransformPosition", ("", g.e("Constant3Vector", constant=unreal.LinearColor(0, 0, 0, 0))), transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
        m = _hlsl(g, "float3 r = P - O; float k = saturate(r.z / Tall); k *= k; float g = .55 + .45 * sin(t * .5 - dot(O.xy, float2(.0011, .0007))); float a = sin(t * 1.5 + dot(O.xy, float2(.013, .017))), b = sin(t * 2.7 + dot(P, float3(.021, .017, .024)));\nreturn float3(g * k * Sway * (.6 + .5 * a) + b * Flutter * k, b * Flutter * k + a * k * Sway * .25, b * Flutter * .4 * k);", 3, P=w, O=base, t=g.e("Time"), Tall=g.S("Tall", 900), Sway=g.S("Sway", 14), Flutter=g.S("Flutter", 2.2)); g.out(m, MP.MP_WORLD_POSITION_OFFSET)
    g.done(U.MATUSAGE_NANITE, U.MATUSAGE_SKELETAL_MESH, U.MATUSAGE_INSTANCED_STATIC_MESHES)


def _drift():
    """Cubes that move by themselves: smoke, pollen, fireflies, falling leaves. All movement in the material, nothing to simulate."""
    g = G("M_VoxelDrift", shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT); c = g.C("Color", (.8, .8, .85)); g.out(c, MP.MP_BASE_COLOR); g.out(g.mul(c, g.S("Glow", 0)), MP.MP_EMISSIVE_COLOR);
    base = g.e("TransformPosition", ("", g.e("Constant3Vector", constant=unreal.LinearColor(0, 0, 0, 0))), transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    m = _hlsl(g, "float q = frac(t * Speed + R), s = sin(q * 3.14159); float3 r = P - O; float grow = lerp(1, .35 + 1.5 * q, Smoke) * min(1, s * 3); float w = t * .7 + R * 40;\nreturn r * (grow - 1) + float3(q * Move.x + sin(w) * Wander, q * Move.y + cos(w * .8) * Wander, q * Move.z + sin(w * 1.3) * Wander * .4);", 3, P=g.e("WorldPosition"), O=base, t=g.e("Time"), R=g.e("PerInstanceRandom"), Speed=g.S("Speed", .1), Smoke=g.S("Smoke", 0), Wander=g.S("Wander", 30), Move=g.C("Move", (0, 0, 0)))
    g.out(m, MP.MP_WORLD_POSITION_OFFSET); g.done(unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)


def _cloud_shade():
    g = G("M_VoxelCloudShade", material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION); m = _hlsl(g, "float2 p = P.xy * .00011 + t * float2(.006, .003); float v = sin(p.x * 3.1 + sin(p.y * 2.3)) + sin(p.y * 2.7 + 1.3 + sin(p.x * 1.9)) + .5 * sin(p.x * 7 + p.y * 5); return lerp(1, .38, smoothstep(.55, 1.5, v) * Amount);", 1, P=g.e("WorldPosition"), t=g.e("Time"), Amount=g.S("Amount", 1)); g.out(m, MP.MP_EMISSIVE_COLOR); g.done()


def _water():
    """Moving waves, glints, and foam in small squares where the water is shallow."""
    g = G("M_VoxelWaterDetail", shading_model=unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER, tangent_space_normal=False)
    x = _hlsl(g, """float2 p = P.xy * .01, c = floor(p * 4) / 4; float2 s = 0; float a = 1, f = .55; float px = max(abs(DDX(p.x)) + abs(DDY(p.x)), abs(DDX(p.y)) + abs(DDY(p.y)));
[unroll] for (int i = 0; i < 6; i++) { float2 d = float2(cos(i * 2.4 + .6), sin(i * 2.4 + .6)); float fade = saturate(1.4 - px * f * 1.2); s += d * cos(dot(p, d) * f + t * (.7 + .35 * i) * sqrt(f)) * a * f * fade; a *= .62; f *= 1.75; }
Normal = normalize(float3(-s * Waves, 1)); float r = frac(sin(dot(c, float2(12.99, 78.23))) * 43758.5); float deep = max(0, Under - Here) * .01; float edge = .55 + .35 * sin(t * .9 + r * 2 + dot(c, float2(.35, .22)));
Foam = saturate((edge * (.6 + r * .8) - deep) * 6) * step(.18, r) * Shore; return lerp(Color, float3(.85, .95, 1), Foam);""", 3, (("Normal", 3), ("Foam", 1)), P=g.e("WorldPosition"), t=g.e("Time"), Under=g.e("SceneDepthWithoutWater"), Here=g.e("PixelDepth"), Waves=g.S("Waves", .10), Shore=g.S("Shore", 1), Color=g.C("Color", (0, .02, .05)))
    g.out((x, "return"), MP.MP_BASE_COLOR); g.out((x, "Normal"), MP.MP_NORMAL); g.out(g.lerp(g.S("Roughness", .07), .8, (x, "Foam")), MP.MP_ROUGHNESS); g.out(g.S("Specular", .4), MP.MP_SPECULAR); g.out((x, "Foam"), MP.MP_OPACITY)
    g.e("SingleLayerWaterMaterialOutput", ("ScatteringCoefficients", g.mul(g.C("Scatter", (.03, .55, .80)), .0060)), ("AbsorptionCoefficients", g.mul(g.C("Absorb", (.9, .14, .04)), .0040)), ("PhaseG", 0.0)); g.done()


def setup_detail(folder, replace=False):
    """Materials for the detailed look. folder: where voxkit wrote T_VoxelSurface.png and T_VoxelDetail.png. Call setup() first."""
    f = folder.replace("\\", "/"); T = unreal.TextureCompressionSettings; names = {"M_VoxelDetail": lambda: _detailed("M_VoxelDetail", False), "M_VoxelPlant": lambda: _detailed("M_VoxelPlant", True), "M_VoxelDrift": _drift, "M_VoxelCloudShade": _cloud_shade, "M_VoxelWaterDetail": _water}
    for n, sharp in (("T_VoxelSurface", True), ("T_VoxelDetail", False)):
        if replace or not EAL.does_asset_exist(f"{ROOT}/{n}"):
            _import([f"{f}/{n}.png"], ROOT, True); t = unreal.load_asset(f"{ROOT}/{n}"); _set(t, srgb=False, compression_settings=T.TC_VECTOR_DISPLACEMENTMAP if sharp else T.TC_BC7)
            if sharp: _set(t, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, filter=unreal.TextureFilter.TF_NEAREST, never_stream=True, address_y=unreal.TextureAddress.TA_CLAMP)
            EAL.save_loaded_asset(t)
    kept = []
    for n, make in names.items():
        if EAL.does_asset_exist(f"{ROOT}/{n}"):
            if not replace: kept.append(n); continue
        make()
    for n, tall, sway, fl in (("Tree", 1100, 16, 2.0), ("Bush", 200, 4, 1.2), ("Grass", 40, 7, 1.0)): _mi("MI_Wind_" + n, "M_VoxelPlant", S={"Tall": tall, "Sway": sway, "Flutter": fl})
    _mi("MI_Smoke", "M_VoxelDrift", {"Color": (.62, .62, .68), "Move": (160, 60, 620)}, {"Speed": .11, "Smoke": 1, "Wander": 22}); _mi("MI_Pollen", "M_VoxelDrift", {"Color": (1, .85, .45), "Move": (260, 90, 60)}, {"Speed": .05, "Glow": 2.5, "Wander": 60})
    _mi("MI_CloudDetail", "M_Voxel", S={"SelfLight": .30}); return {"kept": kept}


def palette(png, name="T_VoxelPalette", replace=False):
    p = f"{ROOT}/{name}"
    if replace or not EAL.does_asset_exist(p):
        _import([png], ROOT, True); t = unreal.load_asset(p)
        for k, v in dict(compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, filter=unreal.TextureFilter.TF_NEAREST, srgb=True, never_stream=True, address_y=unreal.TextureAddress.TA_CLAMP).items(): t.set_editor_property(k, v)
        EAL.save_loaded_asset(t)
    return unreal.load_asset(p)


def setup(png=None, replace=False):
    """M_Voxel, M_VoxelWater, M_VoxelSky, M_VoxelGlow. png: a palette written by voxkit.palette_png (needed the first time)."""
    U = unreal.MaterialUsage; A = lambda n: f"{ROOT}/{n}"
    if png: palette(png, replace=replace)
    if not EAL.does_asset_exist(A("T_VoxelPalette")): raise RuntimeError("first call: setup(png=.../T_VoxelPalette.png)")
    old = [n for n in ("M_Voxel", "M_VoxelWater", "M_VoxelSky", "M_VoxelGlow") if EAL.does_asset_exist(A(n))]
    if replace: [EAL.delete_asset(A(n)) for n in old]; old = []
    if "M_Voxel" not in old:
        g = G("M_Voxel"); uv = g.e("TextureCoordinate"); u = g.e("ComponentMask", ("", uv), r=True, g=False, b=False, a=False); at = g.e("AppendVector", ("A", u), ("B", g.S("PaletteRow", .5)))
        t = g.e("TextureSampleParameter2D", ("UVs", at), parameter_name="Palette", texture=unreal.load_asset(A("T_VoxelPalette")), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        ao = g.e("ComponentMask", ("", g.e("TextureCoordinate", coordinate_index=1)), r=True, g=False, b=False, a=False); k = g.e("Saturate", ("", g.lerp(1.0, ao, g.S("CornerShade", .85))))
        c = (t, "RGB"); deep = g.mul(g.mul(c, c), g.C("ShadeTint", (.95, .88, 1.0))); g.out(g.lerp(deep, c, k), MP.MP_BASE_COLOR)       # corners get deeper and richer, not grey
        g.out(g.S("Roughness", .88), MP.MP_ROUGHNESS); g.out(g.S("Specular", .2), MP.MP_SPECULAR); g.out(g.mul(c, g.e("Add", ("A", g.mul((t, "A"), g.S("Glow", 8))), ("B", g.S("SelfLight", 0)))), MP.MP_EMISSIVE_COLOR)
        g.done(U.MATUSAGE_NANITE, U.MATUSAGE_SKELETAL_MESH, U.MATUSAGE_INSTANCED_STATIC_MESHES)
    if "M_VoxelWater" not in old:
        g = G("M_VoxelWater", shading_model=unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER); g.out(g.C("Color", (.0, .02, .05)), MP.MP_BASE_COLOR); g.out(g.S("Roughness", .12), MP.MP_ROUGHNESS); g.out(g.S("Specular", .35), MP.MP_SPECULAR); g.out(g.e("Constant", r=1.0), MP.MP_OPACITY)
        g.e("SingleLayerWaterMaterialOutput", ("ScatteringCoefficients", g.mul(g.C("Scatter", (.03, .55, .95)), .0120)), ("AbsorptionCoefficients", g.mul(g.C("Absorb", (.9, .10, .02)), .0040)), ("PhaseG", 0.0)); g.done()
    if "M_VoxelSky" not in old:
        g = G("M_VoxelSky", shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True); z = g.e("ComponentMask", ("", g.e("CameraVectorWS")), r=False, g=False, b=True, a=False); z = g.mul(z, -1.0)
        a = g.e("SmoothStep", ("Min", -.02), ("Max", .22), ("Value", z)); b = g.e("SmoothStep", ("Min", .12), ("Max", .75), ("Value", z)); g.out(g.lerp(g.lerp(g.C("Low", (.3, .7, 1)), g.C("Mid", (.04, .3, .95)), a), g.C("Top", (.01, .08, .6)), b), MP.MP_EMISSIVE_COLOR); g.done()
    if "M_VoxelGlow" not in old:
        g = G("M_VoxelGlow", shading_model=unreal.MaterialShadingModel.MSM_UNLIT); g.out(g.C("Color", (6, 5, 3)), MP.MP_EMISSIVE_COLOR); g.done()
    return {"kept": old}


def _finish(path, info, mat, nanite=True):
    sm = unreal.load_asset(path)
    if not isinstance(sm, unreal.StaticMesh): return f"{path}: no static mesh"
    sm.set_material(0, mat); body = sm.get_editor_property("body_setup"); kind = info.get("collision", "mesh"); bad = None
    SMS.remove_collisions(sm)
    if kind == "mesh": body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    elif kind != "none":
        geo = body.get_editor_property("agg_geom"); B = []
        for c in kind:
            e = unreal.KBoxElem(); (x, y, z), (w, d, h) = c["center"], c["size"]
            for k, v in dict(center=V3(x * 100, -y * 100, z * 100), x=w * 100, y=d * 100, z=h * 100).items(): e.set_editor_property(k, v)
            B.append(e)
        geo.set_editor_property("box_elems", B); body.set_editor_property("agg_geom", geo)
    n = sm.get_editor_property("nanite_settings"); on = n.get_editor_property("enabled")
    full = nanite and kind == "mesh" and n.get_editor_property("fallback_percent_triangles") < 1 or nanite and kind == "mesh" and n.get_editor_property("fallback_target") != unreal.NaniteFallbackTarget.PERCENT_TRIANGLES
    if full: _set(n, fallback_target=unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=1.0)          # collision comes from the fallback mesh: simplified, it has holes at tile borders
    if on != nanite or full: n.set_editor_property("enabled", nanite); SMS.set_nanite_settings(sm, n, True)
    if info.get("size_m"):
        b = sm.get_bounding_box(); s = [b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z]
        if any(abs(p - q * 100) > 1 for p, q in zip(s, info["size_m"])): bad = f"{path}: {[round(v) for v in s]} cm, made as {info['size_m']} m"
    EAL.save_loaded_asset(sm); return bad


def import_folder(folder, dest, replace=False, only=None, nanite=True, limit=0):
    """All .glb files of a folder. Far ground gets no collision. limit > 0 stops after that many new files: call again for the
    rest (with replace=True name the files in `only` instead)."""
    f = folder.replace("\\", "/"); info = json.load(open(f + "/models.json")) if os.path.isfile(f + "/models.json") else {}
    names = [n[:-4] for n in sorted(os.listdir(f)) if n.endswith(".glb") and (not only or n[:-4] in only)]; new = [n for n in names if replace or not EAL.does_asset_exist(f"{dest}/{n}")]; todo = new[:limit] if limit else new; mat = unreal.load_asset(ROOT + "/M_Voxel"); bad = []
    got = _import([f"{f}/{n}.glb" for n in todo], dest, replace)
    for n in todo:
        paths = got.get(f"{f}/{n}.glb", []); p = next((q for q in paths if isinstance(unreal.load_asset(q), unreal.StaticMesh)), None)
        if not p: bad.append(n + ": nothing imported"); continue
        if p != f"{dest}/{n}": EAL.rename_asset(p, f"{dest}/{n}")
        r = _finish(f"{dest}/{n}", info.get(n, {"collision": "none" if "_Far_" in n else "mesh"}), mat, nanite); bad += [r] if r else []
    return {"imported": len(todo), "left": len(new) - len(todo), "problems": bad}


def _spawn(cls, at=(0, 0, 0), rot=(0, 0, 0), label=None, folder="Voxel"):
    a = EAS.spawn_actor_from_class(cls, V3(*at), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1])); a.set_folder_path(folder); a.tags = [TAG]
    if label: a.set_actor_label(label)
    return a


def _many(label, mesh, tr, folder="Voxel/Props"):
    """One actor with an instanced component."""
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); F = unreal.SubobjectDataBlueprintFunctionLibrary; a = _spawn(unreal.Actor, label=label, folder=folder)
    h, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=sub.k2_gather_subobject_data_for_instance(a)[0], new_class=unreal.InstancedStaticMeshComponent)); c = F.get_object(sub.k2_find_subobject_data_from_handle(h)); c.set_static_mesh(mesh); c.add_instances(tr, False, True); return c


def _mat(n):
    if any(k in n for k in ("Oak", "Tree", "Pine", "Palm")): return "MI_Wind_Tree"
    if "Bush" in n: return "MI_Wind_Bush"
    return "MI_Wind_Grass" if any(k in n for k in ("Tuft", "Flower", "Grass")) else "M_VoxelDetail"


def _peak(m, keep={}):
    """Middle of the highest faces of a model: the chimney."""
    n = m.get_name()
    if n not in keep: v, *_ = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, 0); z = max(p.z for p in v); P = [p for p in v if p.z > z - 1]; keep[n] = (sum(p.x for p in P) / len(P), sum(p.y for p in P) / len(P))
    return keep[n]


def _life(d, props):
    """Lawn, chimney smoke, pollen: what makes the detailed look move."""
    import random
    R = random.Random(1); missing = set(); no = unreal.CollisionEnabled.NO_COLLISION; one = unreal.load_asset(props + "/SM_Cube")
    for n, P in d.get("lawn", {}).items():
        m = unreal.load_asset(f"{props}/{n}")
        if not m: missing.add(n); continue
        c = _many(n, m, [unreal.Transform(V3(x * 100, -y * 100, z * 100), unreal.Rotator(yaw=90 * q), V3(1, 1, 1)) for x, y, z, q in P], "Voxel/Life"); c.set_material(0, unreal.load_asset(ROOT + "/MI_Wind_Grass")); c.set_cull_distances(4500, 6500); c.set_collision_enabled(no); _set(c, cast_shadow=False, world_position_offset_disable_distance=3500)
    if not one: return missing | {"SM_Cube"}
    T = lambda x, y, z, s: unreal.Transform(V3(x, y, z), unreal.Rotator(0, 0, 0), V3(s, s, s)); smoke = []
    for p in d["place"]:
        if "SM_House" in p["mesh"]:
            b = unreal.load_asset(f"{props}/{p['mesh']}"); top = b.get_bounding_box().max.z; q = CHIMNEY.get(p["mesh"]); q = _peak(b) if q == "find" else q
            if q: t = unreal.Transform(V3(p["at"][0] * 100, -p["at"][1] * 100, p["at"][2] * 100), unreal.Rotator(yaw=-p["yaw"]), V3(1, 1, 1)).transform_location(V3(q[0], q[1], top - 10)); smoke += [T(t.x + R.uniform(-12, 12), t.y + R.uniform(-12, 12), t.z, R.uniform(3.5, 6)) for _ in range(16)]
    pollen = [T(R.uniform(-4500, 4500), R.uniform(-4500, 4500), d["village_z"] * 100 + R.uniform(60, 900), R.uniform(.3, .6)) for _ in range(500)]
    for n, t, m in (("Smoke", smoke, "MI_Smoke"), ("Pollen", pollen, "MI_Pollen")):
        if t: c = _many("Life_" + n, one, t, "Voxel/Life"); c.set_material(0, unreal.load_asset(f"{ROOT}/{m}")); c.set_collision_enabled(no); _set(c, cast_shadow=False, bounds_scale=3.0)
    return missing


def _mine(kind=None): return [a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags] and (kind is None or a.get_actor_label().startswith(kind))]


def build(level, world, ground, props, look="noon", replace=False, cull=True, detail=False):
    """Fill a level from placements.json: one instanced component per model, the sea, and a look. detail=True: the detailed look,
    with grass, wind, smoke and pollen (props from example_models.py --detail, setup_detail() done)."""
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if EAL.does_asset_exist(level):
        LES.load_level(level)
        if not _mine(): raise RuntimeError(f"{level} exists and was not made by this script")
        if not replace: raise RuntimeError(f"{level} exists: pass replace=True to rebuild it (your own actors stay)")
        EAS.destroy_actors(_mine())
    else: LES.new_level(level)
    d = json.load(open(world + "/placements.json")); by, missing = {}, set()
    for p in d["place"]: by.setdefault(p["mesh"], []).append(p)
    for n, P in by.items():
        g = n.startswith("SM_Ground"); m = unreal.load_asset(f"{ground if g else props}/{n}")
        if not m: missing.add(n); continue
        tr = [unreal.Transform(V3(p["at"][0] * 100, -p["at"][1] * 100, p["at"][2] * 100), unreal.Rotator(roll=0, pitch=0, yaw=-p["yaw"]), V3(*[p.get("scale", 1)] * 3)) for p in P]
        if len(P) == 1:
            a = _spawn(unreal.StaticMeshActor, label=n, folder="Voxel/Ground" if g else "Voxel/Props"); a.set_actor_transform(tr[0], False, True); c = a.static_mesh_component; c.set_static_mesh(m)
        else: c = _many(n, m, tr)
        c.set_material(0, unreal.load_asset(f"{ROOT}/{_mat(n) if detail else 'M_Voxel'}"))
        if "Cloud" in n: c.set_editor_property("cast_shadow", False); c.set_material(0, unreal.load_asset(ROOT + "/MI_CloudDetail") if detail else _mi("MI_VoxelCloud", "M_Voxel", S={"SelfLight": .55}))
        if "_Far_" in n or "Cloud" in n: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        small = any(k in n for k in ("Tuft", "Flower", "Mushroom")) and cull
        if small: c.set_cull_distances(7000, 9000)
    if detail: missing |= _life(d, props)
    if d["sea"]:
        a = _spawn(unreal.StaticMeshActor, (0, 0, -18), label="Sea"); a.set_actor_scale3d(V3(6800, 6800, 1)); c = a.static_mesh_component; c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane")); c.set_material(0, unreal.load_asset(ROOT + ("/M_VoxelWaterDetail" if detail else "/M_VoxelWater"))); c.set_editor_property("cast_shadow", False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    v = d["view"]["square"]; s = _spawn(unreal.PlayerStart, (v[0] * 100, -v[1] * 100, v[2] * 100 - 60), (0, -90, 0), "Start")
    set_look(look, save=False, detail=detail); LES.save_current_level(); return {"models": len(by), "actors": len(_mine()), "missing": sorted(missing)}


def _mi(name, parent, V=None, S=None):
    p = f"{ROOT}/{name}"; m = unreal.load_asset(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m, unreal.load_asset(f"{ROOT}/{parent}")); [MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1)) for k, v in (V or {}).items()]; [MEL.set_material_instance_scalar_parameter_value(m, k, v) for k, v in (S or {}).items()]
    MEL.update_material_instance(m); EAL.save_loaded_asset(m); return m


def _set(o, **k): [o.set_editor_property(a, b) for a, b in k.items()]


def set_look(name, save=True, lumen=True, detail=False, **change):
    """Sun, sky, haze, exposure. name from LOOKS; change single values: set_look("noon", sun=4, start=40)."""
    L = {**LOOKS[name], **(DETAILED.get(name, DETAILED["noon"]) if detail else {}), **change}; EAS.destroy_actors(_mine("Look")); lin = lambda c: unreal.LinearColor(*c, 1); rgb = lambda c: unreal.Color(**{k: int(round(255 * v ** (1 / 2.2))) for k, v in zip("rgb", c)}, a=255); mov = unreal.ComponentMobility.MOVABLE
    s = _spawn(unreal.DirectionalLight, (0, 0, 3000), (L["pitch"], L["yaw"], 0), "Look_Sun", "Voxel/Look"); c = s.light_component; c.set_mobility(mov); _set(c, intensity=L["sun"], light_color=rgb(L["sun_color"]), light_source_angle=L.get("soft", .6), dynamic_shadow_distance_movable_light=60000.0)
    a = _spawn(unreal.StaticMeshActor, label="Look_Sky", folder="Voxel/Look"); a.set_actor_scale3d(V3(8000, 8000, 8000)); q = a.static_mesh_component; q.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Sphere")); q.set_material(0, _mi("MI_Sky_" + name, "M_VoxelSky", {"Top": L["top"], "Mid": L["mid"], "Low": L["low"]})); q.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); _set(q, cast_shadow=False, affect_distance_field_lighting=False, affect_dynamic_indirect_lighting=False)
    f = s.get_actor_forward_vector(); b = _spawn(unreal.StaticMeshActor, tuple(-v * 300000 for v in (f.x, f.y, f.z)), (L["pitch"], L["yaw"], 0), "Look_SunCube", "Voxel/Look"); b.set_actor_scale3d(V3(130, 130, 130)); q = b.static_mesh_component; q.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube")); k = (3, 5)[L["night"] < 1]; q.set_material(0, _mi("MI_Sun_" + name, "M_VoxelGlow", {"Color": [v * k for v in L["sun_color"]]})); q.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); _set(q, cast_shadow=False, affect_distance_field_lighting=False, affect_dynamic_indirect_lighting=False)
    k = _spawn(unreal.SkyLight, (0, 0, 3000), label="Look_SkyLight", folder="Voxel/Look").light_component; k.set_mobility(mov); _set(k, real_time_capture=True, intensity=L["sky"], light_color=rgb(L["sky_tint"]), lower_hemisphere_is_black=False)
    h = _spawn(unreal.ExponentialHeightFog, (0, 0, 0), label="Look_Haze", folder="Voxel/Look").component; span = (L["end"] - L["start"]) * 100; _set(h, fog_cutoff_distance=350000.0, fog_density=min(.05, 4.0 / span * 1000), fog_height_falloff=.0001, fog_inscattering_luminance=lin(L["haze"]), start_distance=L["start"] * 100.0, fog_max_opacity=L["haze_max"], enable_volumetric_fog=bool(L.get("shafts")))
    if L.get("shafts"): _set(h, volumetric_fog_scattering_distribution=.75, volumetric_fog_extinction_scale=L["shafts"], volumetric_fog_distance=9000.0)
    if L.get("clouds"): c.set_light_function_material(_mi("MI_CloudShade", "M_VoxelCloudShade", S={"Amount": L["clouds"]})); c.set_editor_property("light_function_scale", V3(1024, 1024, 1024))
    p = _spawn(unreal.PostProcessVolume, label="Look_Post", folder="Voxel/Look"); p.set_editor_property("unbound", True); e = p.get_editor_property("settings")
    val = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=0.0, tone_curve_amount=L.get("tone", .35), expand_gamut=0.0, blue_correction=0.0, bloom_intensity=L.get("bloom", .35), vignette_intensity=L.get("vignette", .15), motion_blur_amount=0.0, lens_flare_intensity=0.0, color_saturation=unreal.Vector4(1, 1, 1, L.get("saturation", 1.0)), ambient_occlusion_intensity=L.get("ao", .4))
    if not lumen: val.update(dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.NONE, reflection_method=unreal.ReflectionMethod.SCREEN_SPACE)
    for n, v in val.items(): e.set_editor_property("override_" + n, True); e.set_editor_property(n, v)
    p.set_editor_property("settings", e)
    if L["night"]:                                                                         # real lights in the lanterns; small, no shadows, faded out far away
        sub = [a for a in _mine() if a.get_actor_label() == "SM_Lamp"]
        for a in sub:
            for c in a.get_components_by_class(unreal.StaticMeshComponent):
                T = [c.get_instance_transform(i, True) for i in range(c.get_instance_count())] if isinstance(c, unreal.InstancedStaticMeshComponent) else [c.get_world_transform()]
                for t in T: l = _spawn(unreal.PointLight, label="Look_Lamp", folder="Voxel/Look/Lamps"); l.set_actor_location(t.transform_location(V3(62, 0, 290)), False, True); q = l.light_component; q.set_mobility(mov); _set(q, intensity_units=unreal.LightUnits.CANDELAS, intensity=L["night"] * 34.0, light_color=unreal.Color(b=96, g=176, r=255), attenuation_radius=1100.0, cast_shadows=False, max_draw_distance=12000.0, max_distance_fade_range=2000.0)
    if save: unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return name


def check_ground(props, limit=2.0, per_model=60):
    """Does everything stand on the ground? Traces down at the middle and the corners of what each placed model stands on
    and measures the gap in cm. props: folder with models.json.
    Anything that hangs in the air by more than `limit` is listed with its place. Needs collision on the ground meshes."""
    A = EAS.get_all_level_actors(); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); ground = [a for a in A if a.get_actor_label().startswith("SM_Ground") and "_Far_" not in a.get_actor_label()]; rest = [a for a in A if a not in ground]
    if not ground: return {"error": "no near ground in this level"}
    half = max(abs(v) for a in ground for o, e in [a.get_actor_bounds(False)] for v in (o.x + e.x, o.x - e.x, o.y + e.y, o.y - e.y)) - 100
    def top(x, y): h = unreal.SystemLibrary.line_trace_single(w, V3(x, y, 20000), V3(x, y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, rest, unreal.DrawDebugTrace.NONE, True); h = h.to_tuple() if h else None; return h[4].z if h and h[0] else None
    n, off, info = 0, [], json.load(open(props + "/models.json"))
    for a in rest:
        l = a.get_actor_label()
        if TAG not in [str(t) for t in a.tags] or "Cloud" in l or "Ground" in l or not l.startswith(("SM_", "SK_")): continue
        if isinstance(a, unreal.SkeletalMeshActor): T = [a.get_actor_transform()]
        else: T = [t for c in a.get_components_by_class(unreal.StaticMeshComponent) for t in ([c.get_instance_transform(i, True) for i in range(c.get_instance_count())] if isinstance(c, unreal.InstancedStaticMeshComponent) else [c.get_world_transform()])]
        T = [t for t in T if max(abs(t.translation.x), abs(t.translation.y)) < half]
        for t in T[::max(1, len(T) // per_model)]:
            f = [v * 85 for v in info.get(l, {}).get("foot_m", (0, 0, 0, 0))]; spots = [t.transform_location(V3(x, -y, 0)) for x, y in ((0, 0), (f[0], f[1]), (f[2], f[1]), (f[0], f[3]), (f[2], f[3]))] if info.get(l) else [t.translation]; Z = []; n += 1
            for q in spots: H = [h for h in (top(q.x + i, q.y + j) for i, j in ((3, 4), (-7, 5))) if h is not None]; Z.append(max(H) if H else -9e9)                   # two rays: one can slip through a seam
            z = min(Z); z = None if z < -8e9 else z
            if z is None or t.translation.z - z > limit: off.append([l, [round(v / 100, 1) for v in (t.translation.x, t.translation.y, t.translation.z)], None if z is None else round(t.translation.z - z, 1)])
    return {"checked": n, "in_the_air": off}


def look_from(at, to, fov=70):
    """Camera for pictures and frame times; metres, in the world's own axes (x, y as in placements.json)."""
    EAS.destroy_actors(_mine("Shot")); d = [b - a for a, b in zip(at, to)]; a = _spawn(unreal.CameraActor, (at[0] * 100, -at[1] * 100, at[2] * 100), (math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), -math.degrees(math.atan2(d[1], d[0])), 0), "Shot"); a.camera_component.set_field_of_view(fov); a.camera_component.set_editor_property("constrain_aspect_ratio", False); a.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0); return a


def character(path, at, yaw=0, clip="Idle", label=None, detail=False):
    """Put a skeletal voxel character into the level, playing one of its clips."""
    m = unreal.load_asset(path); a = _spawn(unreal.SkeletalMeshActor, (at[0] * 100, -at[1] * 100, at[2] * 100), (0, -yaw, 0), label or path.rsplit("/", 1)[1], "Voxel/Characters"); c = a.skeletal_mesh_component; c.set_skinned_asset_and_update(m); c.set_material(0, unreal.load_asset(ROOT + ("/M_VoxelDetail" if detail else "/M_Voxel")))
    seq = unreal.load_asset(path.replace("SK_", "Anim_") + "_" + clip)
    if seq: c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE); d = c.get_editor_property("animation_data"); d.set_editor_property("anim_to_play", seq); d.set_editor_property("saved_looping", True); d.set_editor_property("saved_playing", True); c.set_editor_property("animation_data", d)
    return a
