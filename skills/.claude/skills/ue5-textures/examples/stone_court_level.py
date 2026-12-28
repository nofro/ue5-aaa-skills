"""Worked example: build and light the stone courtyard from stone_court_kit.py, inside the open Unreal editor.

  runpy.run_path(r"<skill>/examples/stone_court_level.py", {"CFG": {"LEVEL": "/Game/Maps/L_Court", "MESHES": "/Game/Court"}})["result"]

It EMPTIES the level it is given before building, so only ever point it at a level made for it.
CAM = hero | wall | close picks the live camera. Metres, Y as in Blender.
The light is the point: a low sun that grazes the stone, so that every raised block throws a shadow.
"""
import math, random
import unreal
D = dict(CAM="hero", EV=12.3, SUN=60000.0, SUNK=5400, SUN_PITCH=-44, SUN_YAW=-34, SKY=1.0, FOG=.012, GRASS=230); D.update(CFG); globals().update(D)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    if not LES.load_level(LEVEL): raise RuntimeError("could not open " + LEVEL)
    EAS.destroy_actors([a for a in EAS.get_all_level_actors() if type(a) not in (unreal.WorldSettings, unreal.Brush)])      # volumes are brushes too and must go
else: LES.new_level(LEVEL)
def V(x, y, z): return unreal.Vector(x * 100, -y * 100, z * 100)
def put(n, x, y, z=0, yaw=0, s=1):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=-yaw)); a.static_mesh_component.set_static_mesh(unreal.load_asset(MESHES + "/SM_" + n)); a.set_actor_label(n); a.set_actor_scale3d(unreal.Vector(s, s, s)); return a
def actor(cls, x=0, y=0, z=0, pitch=0, yaw=0): return EAS.spawn_actor_from_class(cls, V(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
put("CourtFloor", 0, 0)
for x, n in ((-6, "StoneWall_B"), (-2, "StoneWall_A"), (2, "StoneWall_B"), (6, "StoneWall_A")): put(n, x, 5); put("Coping", x, 5, 3.602)
for y, n in ((2.72, "BrickWall"), (-1.28, "PlasterWall")): put(n, -8.0, y, 0, 90); put("Coping", -8.0, y, 3.605, 90)
for y, n in ((2.72, "ShedWall"), (-1.28, "BrickWall")): put(n, 8.0, y, 0, -90); put("Coping", 8.0, y, 3.605, -90)
for x, y, w in ((-8.02, 4.96, 0), (8.02, 4.96, 0), (-8.05, -3.45, 90), (8.05, -3.45, -90)): put("Pier", x, y, .001, w)
put("Planter", -2.6, 3.75, .002); put("Bench", 2.6, 3.6, .002); put("CourtTree", -3.3, 3.75, .42, 40); put("Boulder", -1.55, 3.72, .36, 25, .8); put("Boulder", 5.9, 3.7, -.02, 140, 1.15); put("Boulder", 6.9, 3.15, -.03, 60, .55)
for x in (-6, -2, 2, 6): put("Drain", x, 1.7)
for x in (-5.4, .35, 5.0): put("Bollard", x, 2.6, .002); l = actor(unreal.PointLight, x, 2.6, 1.02).light_component; [l.set_editor_property(k, v) for k, v in dict(mobility=unreal.ComponentMobility.MOVABLE, intensity_units=unreal.LightUnits.LUMENS, intensity=900.0, use_temperature=True, temperature=2900, attenuation_radius=450.0, cast_shadows=False).items()]
r = random.Random(4); g = actor(unreal.Actor); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); h = sub.k2_gather_subobject_data_for_instance(g)[0]
hnd, _ = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=h, new_class=unreal.HierarchicalInstancedStaticMeshComponent)); c = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(hnd)); c.set_static_mesh(unreal.load_asset(MESHES + "/SM_CourtGrass"))
c.set_editor_property("world_position_offset_disable_distance", 2500); g.set_actor_label("Grass"); T = []
for _ in range(GRASS):
    x, y = r.uniform(-4.0, -1.2), r.uniform(3.42, 4.08); T.append(unreal.Transform(V(x, y, .425), unreal.Rotator(roll=0, pitch=0, yaw=r.uniform(0, 360)), unreal.Vector(.35, .35, r.uniform(.5, .95))))
for _ in range(60):                                             # weeds where paving meets the walls
    x = r.uniform(-7.4, 7.4); T.append(unreal.Transform(V(x, 4.72 - r.random() ** 2 * .25, -.01), unreal.Rotator(roll=0, pitch=0, yaw=r.uniform(0, 360)), unreal.Vector(.12, .12, r.uniform(.25, .6))))
c.add_instances(T, False, True)
s = actor(unreal.DirectionalLight, 0, 0, 9, SUN_PITCH, SUN_YAW).light_component
for k, v in dict(mobility=unreal.ComponentMobility.MOVABLE, intensity=SUN, use_temperature=True, temperature=SUNK, atmosphere_sun_light=True, light_source_angle=.4).items(): s.set_editor_property(k, v)
actor(unreal.SkyAtmosphere); k = actor(unreal.SkyLight).light_component; k.set_mobility(unreal.ComponentMobility.MOVABLE); k.set_editor_property("real_time_capture", True); k.set_editor_property("intensity", SKY)
f = actor(unreal.ExponentialHeightFog).component; f.set_editor_property("fog_density", FOG)
p = actor(unreal.PostProcessVolume); p.set_editor_property("unbound", True); q = p.get_editor_property("settings")
for a, v in dict(auto_exposure_min_brightness=EV, auto_exposure_max_brightness=EV, bloom_intensity=.35, vignette_intensity=.3, motion_blur_amount=.2).items(): q.set_editor_property("override_" + a, True); q.set_editor_property(a, v)
p.set_editor_property("settings", q)
for n, (x, y, z, pi, yw, fov) in {"hero": (4.6, -4.2, 1.7, -1, -118, 78), "wall": (3.9, 1.5, 1.6, 2, -90, 70), "close": (-5.3, 2.6, 1.55, -3, -103, 55)}.items():
    a = actor(unreal.CameraActor, x, y, z, pi, yw); a.set_actor_label("CAM_" + n); a.camera_component.set_field_of_view(fov); a.camera_component.set_editor_property("constrain_aspect_ratio", False)
    if n == CAM: a.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
actor(unreal.PlayerStart, -6.5, -7.5, 1); LES.save_current_level(); result = len(EAS.get_all_level_actors())
