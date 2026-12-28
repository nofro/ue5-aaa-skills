"""Worked example: a small courtyard kit that shows the texture sets on real shapes.

  blender -b --factory-startup --python-exit-code 1 --python stone_court_kit.py -- <skills folder> <out folder>

The stone wall is made of real blocks that stand out by different amounts. A flat texture can't cast those shadows.
Slots are named after the texture sets (M_Slate -> MI_Slate); M_Metal, M_Glow and the plants come from a style file.
Walls are 4 m wide, face -Y, and are at least 10 cm thick so that no light leaks through. Dress with stone_court_level.py.
"""
import json, math, os, runpy, sys, time
A = sys.argv[sys.argv.index("--") + 1:]; K, OUT = A[:2]; sys.path.insert(0, K + "/ue5-hero-modeling/scripts")
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
from hardsurface import *
import nature
F = runpy.run_path(K + "/ue5-hero-modeling/scripts/finish.py"); prep = runpy.run_path(K + "/ue5-blender-pipeline/scripts/prep_for_ue5.py")["prep"]
os.makedirs(OUT, exist_ok=True); KIT = {}; t0 = time.time(); H = 3.6
def done(b, ao=.5, col="box"): KIT[b.name] = (b.build(), ao, col)


def stone_wall(name, seed, cols=10, rows=6, joint=.007, deep=(0, 0, .055, .055, .11)):
    b = Builder(name, seed, .004); w, h = 4 / cols, H / rows; r = b.rng
    b.box((0, .1, H / 2), (4, .2, H), "Concrete_Plain", .004); d = [[r.choice(deep) for _ in range(cols)] for _ in range(rows)]
    for j in range(rows):
        for i in range(cols):
            if r.random() < .38: d[j][i] = d[j][i - 1] if r.random() < .5 or not j else d[j - 1][i]      # neighbours often share a depth: calm areas between the steps
            b.plate(rect(w - joint, h - joint, 0, cx=-2 + w * (i + .5), cy=h * (j + .5)), .012 + d[j][i] + r.uniform(0, .003), "Slate", .0035)
    done(b, .35)


stone_wall("SM_StoneWall_A", 4); stone_wall("SM_StoneWall_B", 23)
for name, mat in (("SM_BrickWall", "Brick_Red"), ("SM_PlasterWall", "Plaster_Brick")):
    b = Builder(name, 5, .008); b.box((0, .1, H / 2 + .15), (4, .2, H - .3), mat, .006); b.box((0, .09, .15), (4, .26, .3), "Concrete_Cast", .012); done(b)
b = Builder("SM_Pier", 6, .012)
b.box((0, .06, H / 2), (.5, .5, H), "Concrete_Cast", .015); b.box((0, .06, H + .06), (.6, .6, .12), "Concrete_Cast", .015); done(b)
b = Builder("SM_Coping", 7, .012)
b.box((0, .09, .055), (4, .44, .11), "Concrete_Cast", .014); done(b, .3)
b = Builder("SM_ShedWall", 8, .008)                                     # corrugated cladding on a steel frame, one door
b.box((0, .12, H / 2), (4, .1, H), "Steel", .006)
for x, w in ((-1.35, 1.3), (1.35, 1.3)): b.plate(rect(w, H - .24, cx=x, cy=H / 2), .05, "Metal_Corrugated", .004, y=-.07)
b.plate(rect(1.4, 1.1, cy=H - .67), .05, "Metal_Corrugated", .004, y=-.07)
for x in (-.76, .76): b.plate(rect(.12, 2.42, cx=x, cy=1.21), .15, "Metal_Painted", .008, y=-.07)
b.plate(rect(1.64, .14, cy=2.36), .16, "Metal_Painted", .008, y=-.07); b.plate(rect(1.38, 2.27, .01, cy=1.145), .075, "Metal_Painted", .01, y=-.07)
b.plate(rect(1.1, .85, .05, cy=1.7), .02, "Metal_Painted", .008, y=.007); b.plate(rect(1.1, .85, .05, cy=.65), .02, "Metal_Painted", .008, y=.007); b.pipe([(.5, 0, 1.0), (.5, -.09, 1.0), (.5, -.09, 1.35), (.5, 0, 1.35)], .013, "Steel", .03)
for z in (.12, H - .06): b.plate(rect(4 if z > 1 else 1.2, .12, cx=0 if z > 1 else -1.4, cy=z), .16, "Steel", .008, y=-.07)
b.plate(rect(1.2, .12, cx=1.4, cy=.12), .16, "Steel", .008, y=-.07); done(b)
b = Builder("SM_Planter", 9, .015)
for y in (-.6, .6): b.box((0, y, .275), (4, .14, .55), "Concrete_Cast", .015)
for x in (-1.93, 1.93): b.box((x, 0, .272), (.14, 1.05, .544), "Concrete_Cast", .015)
b.box((0, 0, .22), (3.8, 1.1, .42), "Soil_Dry", .01); done(b)
b = Builder("SM_Bench", 10, .008)
for x in (-.85, .85): b.box((x, 0, .2), (.22, .46, .4), "Concrete_Cast", .015)
for i in range(4): b.box((0, -.195 + i * .13, .432), (2.3, .118, .05), "Planks_Old", .006)
done(b, .4)
b = Builder("SM_Drain", 11, .004); b.box((0, 0, .006), (4, .46, .03), "Tread_Plate", .003); done(b, 0)
b = Builder("SM_Bollard", 12, .008)
b.lathe([(0, 0), (.09, 0), (.09, .03), (.062, .035), (.062, .72), (.05, .725), (.05, .84), (.068, .845), (.068, .9), (0, .91)], "Metal", 28); b.lathe([(.0505, .735), (.056, .737), (.056, .83), (.0505, .833)], "Glow", 28); done(b, .2)
KIT["SM_CourtFloor"] = (nature.ground("SM_CourtFloor", 24, 18, None, 1.0, "Pavers"), 0, "none")
KIT["SM_Boulder"] = (nature.rock("SM_Boulder", (1.3, 1.0, .7), 14, .25, 14, 6, "Rock_Rough"), .3, "hull")
KIT["SM_CourtTree"] = (nature.gnarled("SM_CourtTree", 4.6, 5, "Bark_Pine", "Leaf", .9, 1.0, .07), 0, "auto")
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.2, depth=2.6, location=(0, 0, 1.3)); bpy.context.object.name = "UCX_SM_CourtTree_01"      # walk into the trunk, not the leaves
KIT["SM_CourtGrass"] = (nature.grass("SM_CourtGrass", 1.0, 1500, (.12, .38), 3, "Grass"), 0, "none")
for n, (o, ao, col) in KIT.items():
    if ao: F["bake_ao"]([o], ao, 32)
for n, (o, ao, col) in KIT.items():
    r = prep(name=n, out=OUT, objects=[n], pivot="world", collision=col); print("KIT", n, r.get("triangles"), json.dumps(r["errors"]), json.dumps(r["warnings"]))
print("KIT_TOTAL", len(KIT), round(time.time() - t0, 1))
