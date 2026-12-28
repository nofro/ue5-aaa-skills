"""Worked example: dress and light a small level from the example kit, inside the open Unreal editor.

  import runpy
  runpy.run_path(r"<skill>/examples/example_level.py", {"CFG": {
      "LEVEL": "/Game/Maps/L_Relay", "MESHES": "/Game/Relay", "EXPORTS": r"D:/Game/Exports",
      "STYLE": r"<skill>/assets/style_scifi_industrial.json",
      "FIXES": r"<skills>/ue5-polish-pass/scripts/ue_fix.py"}})["result"]      FIXES gives the kit its collision

It EMPTIES the level it is given before building, so only ever point it at a level made for it.
CAM = hero | deck | port | lane | back | high picks the camera that is live when the level is played.
Coordinates are metres with Y as in Blender; V() converts. Light values come from the style file.
"""
import json, math, random, runpy
import unreal
D=dict(CAM="hero",CHARACTER=None,WEAPON=None,CROWD=0,ANIMS="/Game/Characters/Mannequins/Anims/Rifle/",GUNR=(0,0,90),GUNL=(0,5,3.5))
D.update(json.load(open(CFG["STYLE"],encoding="utf-8"))["light"]); D.update(CFG); globals().update(D)
H=json.load(open(EXPORTS+"/height.json"))
LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem); EAL=unreal.EditorAssetLibrary
P=LEVEL
if EAL.does_asset_exist(P):
    if not LES.load_level(P): raise RuntimeError('could not open '+P)
    EAS.destroy_actors([a for a in EAS.get_all_level_actors() if type(a) not in (unreal.WorldSettings,unreal.Brush)])      # volumes are brushes too and must go
else: LES.new_level(P)
Vv=unreal.Vector
# collision: solid things use their triangles, pines and trees get a trunk, small and soft things none
FIX=runpy.run_path(FIXES) if (FIXES:=CFG.get("FIXES")) else None
if FIX:
    kit=[p.split(".")[0] for p in EAL.list_assets(MESHES,recursive=False) if p.split("/")[-1].startswith("SM_")]; soft=("Grass","Debris","Cable","Text","Rifle","Weeds")
    kit=[p for p in kit if isinstance(unreal.load_asset(p),unreal.StaticMesh)]; tree=[p for p in kit if "Pine" in p or "Tree" in p]
    FIX["trunk"](tree,radius=28,height=300,go=True); FIX["solid"]([p for p in kit if p not in tree and not any(w in p for w in soft) and not unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_simple_collision_count(unreal.load_asset(p))+unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_convex_collision_count(unreal.load_asset(p))],go=True)
def hz(x,y): return H.get("%.1f,%.1f"%(round(x*2)/2,round(y*2)/2),0.0)
def V(x,y,z): return Vv(x*100,-y*100,z*100)
def put(n,x,y,z=0,yaw=0,s=1,roll=0,pitch=0,shadow=True):
    a=EAS.spawn_actor_from_class(unreal.StaticMeshActor,V(x,y,z),unreal.Rotator(roll=roll,pitch=pitch,yaw=-yaw)); c=a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(MESHES+"/SM_"+n)); a.set_actor_scale3d(Vv(s,s,s) if not isinstance(s,tuple) else Vv(*s)); a.set_actor_label(n)
    if not shadow: c.set_cast_shadow(False)
    return a
R=random.Random(4)
put("Ground",0,0)
for i,k in enumerate("CABACB"):
    y=8+i*12; put("Hull_"+k,16,y,-.15,-90)
    for lx in ([2.2] if k!="C" else [1.2,4.6]):
        a=EAS.spawn_actor_from_class(unreal.SpotLight,V(16-2.35,y-lx,5.25),unreal.Rotator(roll=0,pitch=-72,yaw=180)); c=a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for q,v in dict(intensity_units=unreal.LightUnits.LUMENS,intensity=LAMP,use_temperature=True,temperature=LAMPK,outer_cone_angle=62,inner_cone_angle=15,attenuation_radius=1300,source_radius=6,volumetric_scattering_intensity=1.6,cast_shadows=(i<4)).items(): c.set_editor_property(q,v)
put("HullText",15.85,33.0,1.4,-90,(.72,1,.8),shadow=False)
# deck
for ix in range(1):
    for iy in range(3): put("Deck",7.6,13+iy*6,1.35)
for iy in range(3): put("DeckEdge",4.592,13+iy*6,1.342,-90)
put("DeckEdge",7.592,10,1.332,0)                                      # 1 cm lower than its neighbours, so their tops do not fight
put("Stairs",6.6,4.62,-1.872,0)
put("House_A",8.24,25.6,1.316,-14); put("Container_A",9.0,18.2,1.35,82); put("Hvac",6.9,25.6,5.05,8); put("Hvac",9.2,26.2,5.05,97)
for x,y,z,w in ((5.6,15.4,1.35,12),(5.7,16.6,1.35,-8),(5.65,15.9,2.35,25),(9.9,11.4,1.35,40),(8.9,12.0,1.35,5)): put("Crate",x,y,z,w)
# left bank
put("House_B",-9.8,29,hz(-9.8,29)-.25,38); put("Container_B",-9.2,15.5,hz(-9.2,15.5)-.15,64); put("Container_A",-10.6,19.6,hz(-10.6,19.6)-.12,78); put("Container_A",-9.7,16.2,hz(-9.2,15.5)+2.45,58)
put("Hvac",-9.8,29.3,3.0+hz(-9.8,29),38); 
for x,y,w in ((-6.4,17.8,20),(-6.7,19.2,70),(-6.1,12.6,15)): put("Crate",x,y,hz(x,y)-.05,w)
put("Pole",-9.2,24,hz(-9.2,24),-70); put("Pole",-13,52,hz(-13,52),-90); put("Mast",-13,47,hz(-13,47)-.5,28); put("HangingLoad",-3.6,34,5.6,18)
put("Cables",0,0); put("Wreck",-9,88,1,12)
# rock, cliffs
for n,x,y,w,s,dz in (("Rock_A",-7.2,5.4,20,1,0),("Rock_B",-4.6,2.6,60,.9,0),("Rock_C",-4.9,8.6,200,1,0),("Rock_B",3.6,6.6,100,.8,-.12),("Rock_C",2.9,38,10,1.3,0),("Rock_A",-14,12,140,1.3,0),("Rock_A",-15,36,70,1.7,0),("Rock_B",-6.6,22.5,10,1.2,0),("Rock_B",2.4,1.6,300,.5,-.1)): put(n,x,y,hz(x,y)+dz,w,s)
for n,x,y,z,w,s in (("Cliff_A",-46,38,-2,70,1.1),("Cliff_B",-44,70,-4,20,1.3),("Cliff_A",-34,104,-4,160,1.5),("Cliff_B",40,108,-6,200,1.8),("Cliff_A",10,140,-8,30,2.2),("Cliff_B",-50,10,-4,120,1.1)): put(n,x,y,z,w,s)
for i in range(16): x=R.uniform(-3.5,3); y=R.uniform(3,40); put("Debris",x,y,hz(x,y)+.01,R.uniform(0,360),R.uniform(.6,1.1),shadow=True)
# pines
for i in range(70):
    x=R.uniform(-40,-14) if i<55 else R.uniform(-30,18); y=R.uniform(16,72) if i<55 else R.uniform(74,90)
    put("Pine_"+R.choice("ABC"),x,y,hz(x,y)-.15,R.uniform(0,360),R.uniform(.7,1.25))
put("Tree_A",-5.4,11.2,hz(-5.4,11.2)-.1,30,1.0); put("Tree_A",-12,33,hz(-12,33)-.1,130,1.3)
# grass through one instanced actor per type: 3 draw groups instead of hundreds of actors
sub=unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
def field(n,pts):
    a=EAS.spawn_actor_from_class(unreal.Actor,Vv(0,0,0)); a.set_actor_label("Field_"+n)
    h=sub.k2_gather_subobject_data_for_instance(a)[0]
    nh,_=sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=h,new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    c=unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(nh))
    c.set_static_mesh(unreal.load_asset(MESHES+"/SM_"+n)); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property("world_position_offset_disable_distance",4000)
    c.set_editor_property("cast_shadow",True); c.set_editor_property("shadow_cache_invalidation_behavior",unreal.ShadowCacheInvalidationBehavior.RIGID)
    c.add_instances([unreal.Transform(V(x,y,z),unreal.Rotator(roll=0,pitch=0,yaw=w),Vv(s,s,s*q)) for x,y,z,w,s,q in pts],False,True); return len(pts)
def pth(x,y): c=-1.5+4*math.sin(y*.06)+(y-8)*.05; return max(0,min(1,1.5-abs(x-c)/3.2))
G={"Grass_A":[],"Grass_B":[],"Grass_C":[]}
for i in range(2600):
    y=R.uniform(-3,66); x=R.uniform(-30,5 if y<9 or y>30 else 3.6)
    if pth(x,y)>.55+R.uniform(-.25,.2): continue
    if x<-14 and R.random()<.45: continue
    G[R.choice(("Grass_A","Grass_B","Grass_B","Grass_C") if pth(x,y)<.1 else ("Grass_A",))].append((x,y,hz(x,y)-.05,R.uniform(0,360),R.uniform(.75,1.15),R.uniform(.7,1.15) if pth(x,y)<.1 else .55))
cnt={k:field(k,v) for k,v in G.items()}
# light
def L(cls,x,y,z,p,w,**k):
    a=EAS.spawn_actor_from_class(cls,V(x,y,z),unreal.Rotator(roll=0,pitch=p,yaw=w)); c=a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for q,v in k.items(): c.set_editor_property(q,v)
    return a
L(unreal.DirectionalLight,0,0,30,SUNP,SUNW,intensity=SUN,light_source_angle=3.0,use_temperature=True,temperature=SUNK,atmosphere_sun_light=True,volumetric_scattering_intensity=SVOL)
sa=EAS.spawn_actor_from_class(unreal.SkyAtmosphere,Vv(0,0,0)); sac=sa.get_component_by_class(unreal.SkyAtmosphereComponent); sac.set_editor_property("mie_scattering_scale",.03)
sk=L(unreal.SkyLight,0,0,20,0,0,real_time_capture=True,intensity=SKY,lower_hemisphere_is_black=False,lower_hemisphere_color=unreal.LinearColor(.05,.06,.06))
f=EAS.spawn_actor_from_class(unreal.ExponentialHeightFog,V(0,0,0)); fc=f.component
for q,v in dict(fog_density=FOG,fog_height_falloff=.035,fog_inscattering_luminance=unreal.LinearColor(*FOGC),fog_max_opacity=.96,start_distance=0,enable_volumetric_fog=True,volumetric_fog_scattering_distribution=.35,volumetric_fog_albedo=unreal.Color(r=HAZE[0],g=HAZE[1],b=HAZE[2]),volumetric_fog_extinction_scale=1.0,volumetric_fog_distance=6000).items(): fc.set_editor_property(q,v)
# warm practicals: house window, house lamp, left house, pole
for x,y,z,p,w,i,t,r in ((7.6,21.6,4.4,-60,90,LAMP*.8,2800,900),(9.6,21.9,3.3,-25,75,LAMP*.5,2600,900),(-8.3,26.2,3.2,-45,60,LAMP*.7,2700,1100),(-7.6,23.4,7.3,-88,0,LAMP*1.6,3000,1400)):
    L(unreal.SpotLight,x,y,z,p,w,intensity_units=unreal.LightUnits.LUMENS,intensity=i,use_temperature=True,temperature=t,outer_cone_angle=65,inner_cone_angle=20,attenuation_radius=r,source_radius=10,volumetric_scattering_intensity=1.5)
pp=EAS.spawn_actor_from_class(unreal.PostProcessVolume,Vv(0,0,0)); pp.set_editor_property("unbound",True); s=pp.get_editor_property("settings")
def O(k,v): s.set_editor_property("override_"+k,True); s.set_editor_property(k,v)
O("auto_exposure_min_brightness",EV); O("auto_exposure_max_brightness",EV); O("bloom_intensity",.45); O("vignette_intensity",.35); O("motion_blur_amount",.2)
O("color_contrast",unreal.Vector4(1.0,1.0,1.0,1.08)); O("color_saturation",unreal.Vector4(1,1,1,1.04)); O("color_gain_shadows",unreal.Vector4(.94,1.0,1.06,1)); O("color_gain_highlights",unreal.Vector4(1.03,1.0,.96,1)); O("local_exposure_highlight_contrast_scale",.85); O("local_exposure_shadow_contrast_scale",.9)
pp.set_editor_property("settings",s)
def LA(p,q,f): dx,dy,dz=[b-a for a,b in zip(p,q)]; return (p,math.degrees(math.atan2(dz,math.hypot(dx,dy))),math.degrees(math.atan2(dx,dy)),f)
CAMS={"hero":((-2.4,-3.2,hz(-2.4,-3.2)+1.72),4,24,72),"deck":((5.0,10.6,3.0),2,-4,75),"port":LA((5.75,8.2,3.05),(7.0,11.2,2.62),50),"face":LA((6.35,9.55,3.15),(7.12,11.2,2.9),45),"lane":LA((-1.2,.6,hz(-1.2,.6)+1.65),(-4.6,9.5,2.2),75),"high":LA((-20,-6,17),(2,30,3),70),"back":((-5.6,40,hz(-5.6,40)+1.7),5,-128,75)}
for n,((x,y,z),p,w,fov) in CAMS.items():
    a=EAS.spawn_actor_from_class(unreal.CameraActor,V(x,y,z),unreal.Rotator(roll=0,pitch=p,yaw=-90+w)); a.set_actor_label("CAM_"+n); a.camera_component.set_field_of_view(fov); a.camera_component.set_editor_property("constrain_aspect_ratio",False)
    if n==CAM: a.set_editor_property("auto_activate_for_player",unreal.AutoReceiveInput.PLAYER0)
def pilot(x,y,z,yaw,anim,pos=0.0,gun=True):
    a=EAS.spawn_actor_from_class(unreal.SkeletalMeshActor,V(x,y,z),unreal.Rotator(roll=0,pitch=0,yaw=-yaw)); c=a.skeletal_mesh_component; a.set_actor_label("Ranger")
    c.set_skeletal_mesh_asset(unreal.load_asset(CHARACTER)); c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    d=c.get_editor_property("animation_data"); d.set_editor_property("anim_to_play",unreal.load_asset(ANIMS+anim)); d.set_editor_property("saved_looping",True); d.set_editor_property("saved_playing",True); d.set_editor_property("saved_position",pos); c.set_editor_property("animation_data",d)
    if gun and WEAPON:
        g=EAS.spawn_actor_from_class(unreal.StaticMeshActor,V(x,y,z),unreal.Rotator(roll=0,pitch=0,yaw=0)); g.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); g.static_mesh_component.set_static_mesh(unreal.load_asset(WEAPON)); g.set_actor_label("Rifle"); g.attach_to_component(c,"HandGrip_R",unreal.AttachmentRule.SNAP_TO_TARGET,unreal.AttachmentRule.SNAP_TO_TARGET,unreal.AttachmentRule.KEEP_WORLD,False)
        g.set_actor_relative_rotation(unreal.Rotator(*GUNR),False,False); g.set_actor_relative_location(Vv(*GUNL),False,False)
    return a
if CHARACTER:
    pilot(-3.35,2.2,hz(-3.35,2.2)-.0,168,"MF_Rifle_Idle_ADS"); pilot(-1.6,17.5,5.9,150,"Jump/MM_Rifle_Jump_Start_Loop"); pilot(7.2,9.6+1.6,1.38,20,"MF_Rifle_Idle_ADS")
for i in range(CROWD if CHARACTER else 0):
    x,y=-1.6+(i%4)*1.1,8+(i//4)*2.6; pilot(x,y,hz(x,y),170+i*7,("Jog/MF_Rifle_Jog_Fwd","MF_Rifle_Idle_ADS")[i%2],i*.11)
EAS.spawn_actor_from_class(unreal.PlayerStart,V(-3,-12,2))
LES.save_current_level()
result=[cnt,len(EAS.get_all_level_actors())]
