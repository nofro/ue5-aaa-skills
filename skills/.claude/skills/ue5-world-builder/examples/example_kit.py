"""Worked example: a 32-piece kit for a relay station built into a crashed ship. Copy it, rename it, change the shapes.

  blender -b --factory-startup --python-exit-code 1 --python example_kit.py -- <skills folder> <out folder> A
  blender -b --factory-startup --python-exit-code 1 --python example_kit.py -- <skills folder> <out folder> B

A = machines and buildings, B = terrain, rock, trees, grass. They don't depend on each other, so run both at once.
Each piece is built, gets its AO baked, and is exported with a report by prep_for_ue5.py.
"""
import sys, time, runpy, json, math, os, random
K, OUT, part = sys.argv[sys.argv.index("--") + 1:][:3]
D, PREP = K + "/ue5-hero-modeling/scripts", K + "/ue5-blender-pipeline/scripts/prep_for_ue5.py"; sys.path.insert(0, D)
import bpy
from mathutils import Vector,noise
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
from hardsurface import *; import nature
F=runpy.run_path(D+"/finish.py"); prep=runpy.run_path(PREP)["prep"]
os.makedirs(OUT,exist_ok=True)
AS={}
def reg(ob,ao=.8,col="none"): AS[ob.name]=(ob,ao,col); return ob
# --- terrain function shared by both parts
def path(x,y):
    c=-1.5+4*math.sin(y*.06)+(y-8)*.05; return max(0,min(1,1.5-abs(x-c)/3.2))
def hgt(x,y):
    z=nature.lumps(x,y,3,.05)*1.1+nature.lumps(x,y,9,.35,3)*.12
    z*=1-.75*path(x,y)
    z+=max(0,-x-17)**1.25*.16+max(0,y-60)*.10+max(0,-y-6)*.0
    flat=max(0,min(1,(x-3)/4))*max(0,min(1,(y-4)/4)); return z*(1-flat)-.05*flat
if part=="A":
    # hull bays: 12 m wide, 19 m tall, curved outwards
    def prof(p):
        z=p.z; y=-2.6*math.sin(min(1,z/13)*math.pi*.5)+max(0,z-11)**1.75*.16
        return Vector((p.x,p.y+y,p.z))
    for k,(nm,seed) in enumerate((("SM_Hull_A",11),("SM_Hull_B",23),("SM_Hull_C",37))):
        b=Builder(nm,seed,.016)
        with b.warped(prof):
            for z0,h,m,sp,dt in ((0,3.4,["Metal","PaintGrey","PaintGrey"],1.5,.9),(3.4,2.2,["PaintRed","PaintRed","PaintGrey"],2.2,.7),(5.6,1.5,["PaintGrey"],1.1,.8),(7.1,3.6,["PaintGrey"],3.0,.45),(10.7,1.0,["PaintRed"],2.4,.3),(11.7,3.2,["PaintGrey","PaintGrey","PaintWhite"],2.2,.7),(14.9,4.0,["PaintGrey"],3.2,.5)):
                with b.at(T(0,0,z0)): b.panels(12,h,m,sp,.03,(.04,.13),dt,max_edge=.5)
            for z in (3.4,7.1,10.7,14.9):                       # long lips between bands
                b._grid(rect(12,.16,cy=z),.3,"Metal",.5)
            for z in (5.55,12.6):
                for i in range(9): b.box((-5.3+i*1.32,-.2,z),(.5,.18,.1),"Metal",.01)
            # ribs
            for x in ((-6,-2) if k!=1 else (-6,)):
                b.sweep([(-.32,-.55),(.32,-.55),(.42,.2),(.42,.4),(-.42,.4),(-.42,.2)][::1],[(x,-.35,z*.5) for z in range(0,39)],"Metal",up=(0,1,0))
                for z in range(1,19,2): b.box((x,-1.0,z),(.5,.16,.5),"Metal",.02)
            # recess lamps and hoods
            for x in ((2.2,) if k!=2 else (1.2,4.6)):
                with b.at(T(x,-.16,5.0)): b.lamp(size=.6)
                b.box((x,-.55,5.45),(1.6,.8,.07),"Metal",.01)
            if k==1:
                with b.at(T(1.5,-.12,.0)):
                    b.plate(rect(3.6,3.1,.5,"cd",cy=1.55),.32,"Metal",.03); b.plate(rect(2.9,2.75,.45,"cd",cy=1.4),.05,"Dark",.01,y=.32)
                    for s in (-1,1): b.plate(rect(1.36,2.65,.35,"cd" ,cx=s*.72,cy=1.36),.06,"PaintRed",.02,y=.33); b.plate(rect(.8,1.0,.15,cx=s*.72,cy=1.7),.04,"Metal",.015,y=.39)
                    for i in range(6): b.plate(rect(.3,.12,0,cx=-1.5+i*.6,cy=2.98),.02,"Hazard",.004,y=.32)
            if k==2:
                for i in range(3): b.pipe([(-1.4+i*.35,-.35,0),(-1.4+i*.35,-.35,6.4+i*.3),(5.9,-.35,6.4+i*.3)],.09-.015*i,"Metal",.4,flange=2.2)
            if k==0:
                for z in (1.0,1.9): 
                    with b.at(T(3.6,-.1,z)): b.vent(2.2,.7,"Metal",.14)
        reg(b.build(),1.2,"box")
    b=Builder("SM_HullText",1); 
    with b.warped(prof):
        with b.at(T(0,-.2,8.0)): b.text("HALCYON",2.7,"Decal",.02)
    reg(b.build(),.2)
    # deck module 6 x 6, top at z=0 (stands on legs)
    b=Builder("SM_Deck",4,.014)
    b.box((0,0,-.14),(6,6,.16),"Metal")
    for i in range(3):
        for j in range(3):
            c=("PaintGrey","PaintGrey","Hazard","Grate")[b.rng.choice((0,1,1,3,0,3))]; b.box((-2+i*2,-2+j*2,-.03),(1.95,1.95,.07),c,.012)
            if b.rng.random()<.5: b.box((-2+i*2,-2+j*2,.007),(1.1,1.1,.02),"Metal",.006)
    for s in(-1,1):
        b.ibeam((s*2.9,-3,-.42),(s*2.9,3,-.42),.24,.4); b.ibeam((-3,s*2.8,-.42),(3,s*2.8,-.42),.2,.36)
        for t_ in(-1,1): b.box((s*2.75,t_*2.7,-2.1),(.3,.3,3.2),"Metal",.03); b.box((s*2.75,t_*2.7,-1.2),(.44,.44,.14),"Hazard",.02)
    reg(b.build(),.8)
    b=Builder("SM_DeckEdge",9,.014)                             # 6 m bumper with stripes
    b.plate(rect(6,.34,.0,cy=-.12),.22,"Metal")
    for i in range(10): b.plate([(-2.95+i*.6,-.24),(-2.65+i*.6,-.24),(-2.45+i*.6,.0),(-2.75+i*.6,.0)],.02,"Hazard",.004,y=.22)
    for x in(-2.4,0,2.4): b.box((x,-.2,.12),(.7,.3,.26),"Hazard",.03); b.box((x,-.2,.27),(.45,.18,.05),"Metal",.01)
    b.truss((-3,-.05,-.75),(3,-.05,-.75),.5,.03); reg(b.build(),.5)
    # small buildings
    def house(nm,seed,w,d,h,mats,shed=False):
        b=Builder(nm,seed,.014); b.box((0,0,h/2),(w-.1,d-.1,h-.05),"Dark",.01)
        for yaw,ln,off in((0,w,d/2),(180,w,d/2),(90,d,w/2),(270,d,w/2)):
            with b.at(T(yaw=yaw)@T(0,-off+.05,0)):
                b.panels(ln,h,mats,1.1,.02,(.04,.12),.85)
                b.plate(rect(ln+.24,.24,cy=.12),.2,"Metal"); b.plate(rect(ln+.24,.2,cy=h-.05),.24,"Metal")
        for sx in(-1,1):
            for sy in(-1,1): b.box((sx*w/2,sy*d/2,h/2),(.28,.28,h+.1),"Metal",.03)
        b.box((0,0,h+.03),(w+.3,d+.3,.1),"PaintGrey",.02)
        with b.at(T(-w*.22,-d/2-.05,0)):                       # door
            b.plate(rect(1.5,2.4,.25,"cd",cy=1.2),.16,"Metal",.02); b.plate(rect(1.16,2.1,.2,"cd",cy=1.08),.05,"Hazard",.01,y=.16); b.plate(rect(.6,.5,.1,cy=1.55),.03,"Glow",.01,y=.2)
        with b.at(T(w*.2,-d/2-.12,h*.56)):                     # window
            b.plate(rect(w*.36,h*.3,.12,cy=h*.14),.1,"Metal"); b.plate(rect(w*.32,h*.24,.09,cy=h*.14),.02,"Glow",.005,y=.1)
            for i in range(1,4): b.box((-w*.16+w*.08*i,-.14,h*.14),(.05,.06,h*.24),"Metal",.008)
        b.box((-w*.22,-d/2-.6,2.65),(2.1,1.1,.06),"PaintRed",.012)
        for s in(-1,1): b.sweep(ngon(.025,8),[(-w*.22+s*.95,-d/2-.05,3.1),(-w*.22+s*.95,-d/2-1.1,2.7)],"Metal")
        with b.at(T(w*.2,-d/2-.15,h*.93)): b.lamp(size=.5)
        for i in range(3): b.pipe([(w/2+.2,-d*.3+i*.22,0),(w/2+.2,-d*.3+i*.22,h+.35),(w*.2,-d*.3+i*.22,h+.35)],.05,flange=1.2)
        b.railing([(-w/2,-d/2,h+.08),(w/2,-d/2,h+.08),(w/2,d/2,h+.08)],1.0,"Metal")
        return reg(b.build(),1.0,"box")
    house("SM_House_A",5,7,5,3.6,["PaintGrey","PaintGrey","PaintWhite"]); house("SM_House_B",8,5,4.5,3.2,["PaintGrey","PaintRed","PaintRed"])
    b=Builder("SM_Container_A",5); b.container(mat="PaintRed"); reg(b.build(),.5,"box"); b=Builder("SM_Container_B",6); b.container(mat="PaintWhite"); reg(b.build(),.5,"box")
    b=Builder("SM_Hvac",2); b.hvac(1.3,1.0,1.1,"PaintWhite"); reg(b.build(),.4,"box")
    b=Builder("SM_Stairs",3); b.stairs(1.6,3.2); reg(b.build(),.4)
    b=Builder("SM_Crate",3,.014); b.box((0,0,.5),(1.16,.86,.96),"Dark",.01)
    for yaw,ln,off in((0,1.2,.45),(180,1.2,.45),(90,.9,.6),(270,.9,.6)):
        with b.at(T(yaw=yaw)@T(0,-off+.06,.04)): b.plate(rect(ln-.1,.9,.1,cy=.46),.05,"PaintGrey"); b.plate(rect(ln*.6,.5,.08,cy=.46),.025,"PaintGrey",y=.05); b.plate(rect(ln*.4,.1,.0,cy=.46),.012,"Hazard",y=.075)
    for x in(-.56,.56):
        for y in(-.41,.41): b.box((x,y,.5),(.12,.12,1.0),"Metal",.02)
    b.box((0,0,.98),(1.14,.84,.06),"PaintGrey"); reg(b.build(),.4,"box")
    b=Builder("SM_Pole",3); b.lathe([(.22,-.4),(.22,.25),(.12,.3),(.09,7.6),(.13,7.65),(.13,7.9),(0,7.9)],"Metal",16)
    b.box((0,-.9,7.7),(.12,2.0,.12),"Metal"); b.box((0,-1.8,7.6),(.34,.6,.14),"PaintGrey",.02); b.box((0,-1.8,7.52),(.26,.5,.03),"Glow",.005)
    for z in(5.6,6.6): b.box((0,0,z),(1.4,.1,.1),"Metal"); [b.lathe([(.05,0),(.09,.04),(.05,.08),(.09,.12),(.05,.16),(0,.17)],"PaintWhite",12,T(x,0,z+.05)) for x in(-.6,-.2,.2,.6)]
    b.box((0,-.2,1.6),(.4,.22,.6),"Hazard",.02); reg(b.build(),.4)
    # hanging cargo panel and lattice mast
    b=Builder("SM_HangingLoad",14)
    b.box((0,0,1.2),(5.4,.5,2.4),"Metal",.03)
    for yaw in(0,180):
        with b.at(T(yaw=yaw)@T(0,-.25,0)): b.panels(5.4,2.4,["PaintGrey","Hazard","PaintGrey"],1.3,.03,(.05,.12),.9)
    for x in(-2.4,2.4): b.pipe([(x,0,2.3),(0,0,5.2)],.03,"Rubber"); b.box((x,0,2.5),(.3,.6,.3),"Hazard",.03)
    b.box((0,0,5.4),(.5,.4,.7),"Hazard",.04); b.pipe([(0,0,5.6),(0,0,16)],.035,"Rubber"); reg(b.build(),.5)
    b=Builder("SM_Mast",7); b.truss((0,0,0),(0,0,24),1.5,.07,"Hazard",16); b.truss((-9,0,22),(5,0,22),1.0,.05,"Hazard",14); b.box((4.6,0,21.4),(1.6,1.4,1.6),"Metal",.05); b.box((0,0,23),(2,2,1.6),"PaintWhite",.05); reg(b.build(),.6)
    b=Builder("SM_Cables",3)
    for a_,c_,sg,r_ in (((13,14,13.5),(-9.2,24,7.7),1.9,.05),((13,15,12.8),(-9.2,24,7.5),2.3,.035),((-9.2,24,7.7),(-13,47,21),2.2,.04),((13.2,26,14),(-13,47,22),2.5,.06),((13.4,31,5.5),(9.5,29,4.8),.5,.03),((13.4,33,5.6),(9.5,31,4.8),.6,.025),((13.2,8,12),(1,-9,12),1.6,.07),((13.2,9,12.4),(-2,-9,13.5),1.7,.04),((13,40,12),(-13,47,22),2.0,.05),((-9.2,24,7.6),(-18,2,9),1.4,.03)): b.cable(a_,c_,sg,r_,"Rubber",30)
    reg(b.build(),0)
    # skyline: broken ring segment with fins, 50 m
    b=Builder("SM_Wreck",31,.06); R=21
    for i in range(20):
        a=math.radians(-35+i*12.5)
        with b.at(T(0,0,17,pitch=-math.degrees(a))@T(0,0,R)):
            b.box((0,0,0),(4.5,7,3.4),"PaintGrey",.12); b.box((0,0,1.9),(3.6,5.6,.7),"Metal",.08); b.box((0,-3.6,0),(3.0,.5,2.0),"PaintRed" if i%4==0 else "Metal",.08)
            if i%2: b.box((0,0,-2.0),(1.2,5,1.4),"Metal",.08)
            for k in range(3): b.box((-1.3+k*1.3,-3.9,.3),(.5,.4,.9),"Dark",.03)
    for i in range(5): b.ibeam((-6+i*3,1,-6),(-3+i*4,2,46+4*math.sin(i*2.1)),1.4,1.8,.25,"PaintGrey")
    b.lathe([(8,-2),(8.5,0),(8.5,3),(7.4,3.6),(7.4,5),(5,6),(0,6)],"Metal",48,T(0,-1,17,roll=90)); reg(b.build(),4)
else:
    g=nature.ground("SM_Ground",90,110,hgt,.4,"Ground",path,(-8,38)); reg(g,1.5,"none")
    reg(nature.rock("SM_Rock_A",(5,3.6,2.6),2,.7,detail=6),1); reg(nature.rock("SM_Rock_B",(2.2,1.8,1.1),7,.0,detail=6),.5); reg(nature.rock("SM_Rock_C",(3.4,2.2,1.2),12,.35,detail=6),.6)
    reg(nature.rock("SM_Cliff_A",(34,20,26),21,.9,cuts=22,detail=7),6); reg(nature.rock("SM_Cliff_B",(24,16,34),44,.7,cuts=20,detail=7),6)
    for i,(s,h) in enumerate(((1,12),(5,15),(9,9))): reg(nature.conifer("SM_Pine_"+"ABC"[i],h,s),1.2)
    reg(nature.gnarled("SM_Tree_A",6,4),1)
    for i in range(3): nature.grass("SM_Grass_"+"ABC"[i],2.4,3000,(.22,.55) if i<2 else (.35,.85),i); reg(bpy.data.objects["SM_Grass_"+"ABC"[i]],0)
    # small gravel patch
    vs=Builder("SM_Debris",3,.006)
    for i in range(60):
        x,y=vs.rng.gauss(0,.9),vs.rng.gauss(0,.9); s=vs.rng.uniform(.03,.16)
        with vs.at(T(x,y,s*.2,yaw=vs.rng.uniform(0,360),roll=vs.rng.uniform(-30,30))): vs.box((0,0,0),(s*2,s*1.3,s*.5),vs.rng.choice(("Rock","Rock","Metal","PaintRed")),.006)
    reg(vs.build(),.15)
    json.dump({"%.1f,%.1f"%(x*.5,y*.5):round(hgt(x*.5,y*.5),3) for x in range(-104,74) for y in range(-34,186)},open(OUT+"/height.json","w"))
t=time.time(); rep={}
for n,(o,ao,col) in AS.items():
    if ao: F["bake_ao"]([o],ao,32)
print("AO",round(time.time()-t,1))
for n,(o,ao,col) in AS.items():
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    r=prep(name=n,out=OUT,objects=[n],pivot="world",collision=col); rep[n]={"tris":r.get("triangles"),"err":r.get("errors"),"warn":r.get("warnings"),"cm":r.get("size_cm")}; print("EXP",n,json.dumps(rep[n]))
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/kit_"+part+".blend")
print("TOTAL",round(time.time()-t,1))
