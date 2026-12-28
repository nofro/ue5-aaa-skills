"""Worked example: build and light the alley from old_town_kit.py, inside the open Unreal editor.

  runpy.run_path(r"<skill>/examples/old_town_level.py", {"CFG": {"LEVEL": "/Game/Maps/L_Town", "MESHES": "/Game/Town"}})["result"]

It EMPTIES the level it is given before building, so only ever point it at a level made for it.
MOOD = golden | day. CAM = hero | shop | ground picks the live camera. Metres, Y as in Blender; the alley runs along +Y towards the sun.
"""
import math, random
import unreal
MOODS = {"golden": dict(EV=10.6, SUN=26000.0, SUNK=4300, SUN_PITCH=-27, SUN_YAW=84, SKY=1.8, FOG=.020, SHAFTS=1.7, AHEAD=.5),      # low sun at the end of the alley, haze, lamps lit
         "day": dict(EV=10.9, SUN=42000.0, SUNK=5000, SUN_PITCH=-37, SUN_YAW=66, SKY=2.2, FOG=.012, SHAFTS=1.2, AHEAD=.3)}
D = dict(CAM="hero", MOOD="golden", VOL=1, HALF=2.35, LAMP=4200.0, SPILL=2600.0); D.update(MOODS[CFG.get("MOOD", "golden")]); D.update(CFG); globals().update(D)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    if not LES.load_level(LEVEL): raise RuntimeError("could not open " + LEVEL)
    EAS.destroy_actors([a for a in EAS.get_all_level_actors() if type(a) not in (unreal.WorldSettings, unreal.Brush)])      # volumes are brushes too and must go
else: LES.new_level(LEVEL)
def V(x, y, z): return unreal.Vector(x * 100, -y * 100, z * 100)
def put(n, x, y, z=0, yaw=0, s=1):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=-yaw)); a.static_mesh_component.set_static_mesh(unreal.load_asset(MESHES + "/SM_" + n)); a.set_actor_label(n); a.set_actor_scale3d(unreal.Vector(s, s, s)); return a
def actor(cls, x=0, y=0, z=0, pitch=0, yaw=0): return EAS.spawn_actor_from_class(cls, V(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
def local(x, y, yaw, lx, ly): c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return x + lx * c - ly * s, y + lx * s + ly * c


def house(x, y, yaw, ground, upper, lift=0.0, chimney=False, lamp=None):
    put("Ground_" + ground, x, y, lift, yaw); put("Upper_" + upper, x, y, 2.9 + lift + .002, yaw); put("Roof", x, y, 5.6 + lift + .004, yaw)
    if chimney: put("Chimney", *local(x, y, yaw, 1.0, 1.9), 6.9 + lift, yaw)
    if lamp is not None:
        put("Lantern", *local(x, y, yaw, lamp, 0), 2.62 + lift, yaw); l = actor(unreal.PointLight, *local(x, y, yaw, lamp, -.57), 2.1 + lift).light_component
        for k, v in dict(mobility=unreal.ComponentMobility.MOVABLE, intensity_units=unreal.LightUnits.LUMENS, intensity=LAMP, use_temperature=True, temperature=2300, attenuation_radius=600.0, source_radius=3.0, cast_shadows=True).items(): l.set_editor_property(k, v)
    for lx, w, h, z in {"Shop": ((0, 280, 130, 1.48),), "Door": ((1.0, 85, 95, 1.52),)}.get(ground, ()):      # lit windows throw light on the street
        l = actor(unreal.RectLight, *local(x, y, yaw, lx, -.02), z + lift, -18, 90 - yaw).light_component
        for k, v in dict(mobility=unreal.ComponentMobility.MOVABLE, intensity_units=unreal.LightUnits.LUMENS, intensity=SPILL * w / 150, use_temperature=True, temperature=2500, attenuation_radius=450.0, source_width=float(w), source_height=float(h), cast_shadows=False).items(): l.set_editor_property(k, v)


# lifts differ by a few centimetres, so that no two roofs or walls share a plane
for y, g, u, z, c, l in ((-12, "Plain", "A", -.03, 0, None), (-8, "Door", "B", 0, 0, .15), (-4, "Shop", "A", -.05, 1, None), (0, "Plain", "Stone", -.02, 0, -1.2), (4, "Door", "A", -.06, 0, None), (8, "Shop", "B", -.01, 1, 1.75)): house(-HALF, y, 90, g, u, z, c, l)
for y, g, u, z, c, l in ((-12, "Door", "B", -.04, 0, None), (-8, "Plain", "Stone", -.01, 1, None), (-4, "Door", "A", -.06, 0, .15), (0, "Shop", "B", -.02, 0, None), (4, "Plain", "A", -.05, 1, 1.2), (8, "Door", "Stone", 0, 0, None)): house(HALF, y, -90, g, u, z, c, l)
for i, (g, u) in enumerate((("Plain", "B"), ("Door", "A"), ("Shop", "Stone"), ("Door", "B"), ("Plain", "A"))): house(-8 + 4 * i, 23, 0, g, u, -.02 * (i % 3) - .01, i % 2, .15 if i == 1 else None)
put("Street", 0, 4); put("Arch", 0, 10.4, -.02); put("TownTree", 1.9, 16.5, -.05, 60); put("TownTree", -4.6, 18.5, -.05, 200, .85)
for x, y, w in ((1.98, -6.35, 10), (1.72, -5.72, 50), (-1.95, -1.65, 80)): put("Barrel", x, y, .003, w)
put("Crate", -1.8, -6.3, .003, 84); put("Crate", -1.86, -5.45, .005, 97); put("Crate", -1.84, -5.98, .61, 70, .85); put("Crate", 1.8, 2.2, .003, 95)
for x, y, s in ((1.95, -2.75, 1), (-2.0, -9.4, 1.1), (1.98, -5.05, .85), (-2.0, 5.5, 1), (2.0, 6.4, 1.1), (-2.0, 1.5, .9)): put("Pot", x, y, .003, y * 40, s); put("Shrub", x, y, .003 + .3 * s, y * 77, s)
r = random.Random(4); g = actor(unreal.Actor); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); h = sub.k2_gather_subobject_data_for_instance(g)[0]
hnd, _ = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=h, new_class=unreal.HierarchicalInstancedStaticMeshComponent)); c = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(hnd)); c.set_static_mesh(unreal.load_asset(MESHES + "/SM_TownGrass"))
c.set_editor_property("world_position_offset_disable_distance", 2000); g.set_actor_label("Grass"); T = []
for _ in range(170):                                            # weeds where the cobbles meet the walls
    s = r.choice((-1, 1)); T.append(unreal.Transform(V(s * (HALF - .03 - r.random() ** 2 * .22), r.uniform(-13, 10), -.01), unreal.Rotator(roll=0, pitch=0, yaw=r.uniform(0, 360)), unreal.Vector(.13, .13, r.uniform(.25, .75))))
for _ in range(120):
    a, d = r.uniform(0, 6.3), r.random() ** .6 * 1.5; T.append(unreal.Transform(V(1.9 + d * math.cos(a), 16.5 + d * math.sin(a), 0), unreal.Rotator(roll=0, pitch=0, yaw=r.uniform(0, 360)), unreal.Vector(.4, .4, r.uniform(.5, 1))))
c.add_instances(T, False, True)
s = actor(unreal.DirectionalLight, 0, 0, 12, SUN_PITCH, SUN_YAW).light_component
for k, v in dict(mobility=unreal.ComponentMobility.MOVABLE, intensity=SUN, use_temperature=True, temperature=SUNK, atmosphere_sun_light=True, light_source_angle=.6, volumetric_scattering_intensity=SHAFTS).items(): s.set_editor_property(k, v)
actor(unreal.SkyAtmosphere); k = actor(unreal.SkyLight).light_component; k.set_mobility(unreal.ComponentMobility.MOVABLE); k.set_editor_property("real_time_capture", True); k.set_editor_property("intensity", SKY)
f = actor(unreal.ExponentialHeightFog).component; f.set_editor_property("fog_density", FOG); f.set_editor_property("fog_height_falloff", .12); f.set_editor_property("enable_volumetric_fog", bool(VOL)); f.set_editor_property("volumetric_fog_distance", 5000.0); f.set_editor_property("volumetric_fog_scattering_distribution", AHEAD)
p = actor(unreal.PostProcessVolume); p.set_editor_property("unbound", True); q = p.get_editor_property("settings")
for a, v in dict(auto_exposure_min_brightness=EV, auto_exposure_max_brightness=EV, bloom_intensity=.5, vignette_intensity=.35, motion_blur_amount=.2).items(): q.set_editor_property("override_" + a, True); q.set_editor_property(a, v)
p.set_editor_property("settings", q)
for n, (x, y, z, pi, yw, fov) in {"hero": (-.55, -10.6, 1.65, 3, -86, 76), "shop": (1.2, -7.6, 1.6, 4, -128, 72), "ground": (.9, -5.4, .55, 4, -98, 70)}.items():
    a = actor(unreal.CameraActor, x, y, z, pi, yw); a.set_actor_label("CAM_" + n); a.camera_component.set_field_of_view(fov); a.camera_component.set_editor_property("constrain_aspect_ratio", False)
    if n == CAM: a.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
actor(unreal.PlayerStart, 0, -13, 1); LES.save_current_level(); result = len(EAS.get_all_level_actors())
