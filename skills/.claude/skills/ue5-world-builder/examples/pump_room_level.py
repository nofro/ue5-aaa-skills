"""Worked example, indoors: build and light the pump room from pump_room_kit.py, inside the open Unreal editor.

  import runpy
  runpy.run_path(r"<skill>/examples/pump_room_level.py", {"CFG": {
      "LEVEL": "/Game/Maps/L_PumpRoom", "MESHES": "/Game/PumpRoom", "STYLE": r"<skill>/assets/style_plant_room.json"}})["result"]

It EMPTIES the level it is given before building, so only ever point it at a level made for it.
CAM = hero | wide | close picks the camera that is live when the level is played. Metres, Y as in Blender.
The recipe: one strong cold key from above, small warm lamps, a weak fill, and haze to make the shaft visible.
"""
import json, math
import unreal
D = dict(CAM="hero"); D.update(json.load(open(CFG["STYLE"], encoding="utf-8"))["light"]); D.update(CFG); globals().update(D)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); U = unreal.LightUnits.LUMENS
if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    if not LES.load_level(LEVEL): raise RuntimeError("could not open " + LEVEL)
    EAS.destroy_actors([a for a in EAS.get_all_level_actors() if type(a) not in (unreal.WorldSettings, unreal.Brush)])      # volumes are brushes too and must go
else: LES.new_level(LEVEL)
def V(x, y, z): return unreal.Vector(x * 100, -y * 100, z * 100)
def put(n, x, y, z=0, yaw=0):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=-yaw)); a.static_mesh_component.set_static_mesh(unreal.load_asset(MESHES + "/SM_" + n)); a.set_actor_label(n); return a
def light(cls, x, y, z, pitch=0, yaw=0, temp=None, **k):
    a = EAS.spawn_actor_from_class(cls, V(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw)); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", U)
    if temp: c.set_editor_property("use_temperature", True); c.set_editor_property("temperature", temp)
    for q, v in k.items(): c.set_editor_property(q, v)
# shell: 12 x 8 m
for x, n in ((-4, "Wall_A"), (0, "Wall_B"), (4, "Wall_A")): put(n, x, 4); put("Wall_A", x, -4, yaw=180)
# Pieces that cross at a corner sit a few millimetres apart in height: level tops in one place would flicker.
for y, z in ((-2, -.006), (2, -.009)): put("Wall_B" if y < 0 else "Wall_A", -6, y, z, 90); put("Wall_A", 6, y, z, -90)
for x in (-4, 0, 4):
    put("Floor_A", x, 2); put("Floor_B", x, -2); put("Grate", x, -.505, -.03); put("Ceiling", x, -2, 4)
    if x: put("Ceiling", x, 2, 4)
put("Skylight", 0, 2, 4)
for i in range(4): put("Grate", 0, .72 + i * .855, 4.068)
for x in (-5.66, -2, 2, 5.66): put("Pillar", x, 3.6, -.015)
for x in (-5.66, 5.66): put("Pillar", x, -3.6, -.015)
for x in (-4, 0, 4): put("Pipes", x, 3.2, 3.05)
# the subject and its supporting props: clusters, never an even spread
put("Pump", 1.3, 1.9); put("Riser", 2.25, 1.9, 2.53)
for x, y, z, w in ((-4.4, 2.7, 0, 8), (-4.32, 2.66, .815, -9), (-3.0, 2.85, 0, 84), (4.75, 2.2, 0, -62)): put("Crate", x, y, z, w)
for x, y, w in ((4.0, 3.0, 0), (4.72, 3.08, 70), (-5.2, 1.7, 30), (-5.15, 1.0, 200)): put("Drum", x, y, 0, w)
for x, y in ((-3.3, .9), (4.0, .9), (-.4, -2.15)):
    put("Lamp", x, y, 3.3)
    light(unreal.RectLight, x, y, 3.24, -90, 0, LAMPK, intensity=LAMP, source_width=22.0, source_height=140.0, attenuation_radius=1100.0, volumetric_scattering_intensity=.35)
light(unreal.SpotLight, -.4, 3.3, 10, -68, -(-79), SHAFTK, intensity=SHAFT, inner_cone_angle=9.0, outer_cone_angle=17.0, source_radius=9.0, attenuation_radius=1500.0, volumetric_scattering_intensity=1.5)
light(unreal.PointLight, .32, .95, 1.6, intensity=40.0, light_color=unreal.Color(r=60, g=255, b=190), attenuation_radius=200.0, cast_shadows=False)
light(unreal.RectLight, 0, -3.4, 3.2, -25, -90, 5200, intensity=LAMP * FILL, source_width=300.0, source_height=100.0, attenuation_radius=1400.0, cast_shadows=False, volumetric_scattering_intensity=0.0, specular_scale=.2)
f = EAS.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0)).component
for k, v in dict(fog_density=FOG, fog_height_falloff=.05, enable_volumetric_fog=True, volumetric_fog_distance=2200.0, volumetric_fog_scattering_distribution=.45, volumetric_fog_extinction_scale=1.6).items(): f.set_editor_property(k, v)
p = EAS.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)); p.set_editor_property("unbound", True); s = p.get_editor_property("settings")
for k, v in dict(auto_exposure_min_brightness=EV, auto_exposure_max_brightness=EV, bloom_intensity=.4, vignette_intensity=.35, motion_blur_amount=.2).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
p.set_editor_property("settings", s)
for n, (x, y, z, pi, yw, fov) in {"hero": (-4.6, -3.2, 1.65, -2, -48, 80), "wide": (0, -3.55, 1.7, 0, -90, 90), "close": (-.75, -.2, 1.7, -7, -49, 70)}.items():
    a = EAS.spawn_actor_from_class(unreal.CameraActor, V(x, y, z), unreal.Rotator(roll=0, pitch=pi, yaw=yw)); a.set_actor_label("CAM_" + n); a.camera_component.set_field_of_view(fov); a.camera_component.set_editor_property("constrain_aspect_ratio", False)
    if n == CAM: a.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
EAS.spawn_actor_from_class(unreal.PlayerStart, V(-5.1, -3.3, 1)); LES.save_current_level(); result = len(EAS.get_all_level_actors())
