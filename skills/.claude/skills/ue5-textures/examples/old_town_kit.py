"""Worked example: an old-town alley whose textures were all found with get_ambientcg.py.

  blender -b --factory-startup --python-exit-code 1 --python old_town_kit.py -- <skills folder> <out folder>

Houses are stacked from storeys 4 m wide that face -Y: a ground floor (2.9 m), an upper floor that juts out (2.7 m) and a roof.
Slots: Old_Stone, Plaster_Ochre, Roof_Clay, Planks_Dark, Shutter (Planks_Dark, tinted), Cobbles, M_Window, M_WindowDark and M_LampGlass from ue_lights.py, and M_Metal, M_Leaf, M_Grass from a style file.
Dress with old_town_level.py.
"""
import json, math, os, runpy, sys, time
A = sys.argv[sys.argv.index("--") + 1:]; K, OUT = A[:2]; sys.path.insert(0, K + "/ue5-hero-modeling/scripts")
import bpy
from mathutils import Matrix
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
from hardsurface import *
import nature
F = runpy.run_path(K + "/ue5-hero-modeling/scripts/finish.py"); prep = runpy.run_path(K + "/ue5-blender-pipeline/scripts/prep_for_ue5.py")["prep"]
os.makedirs(OUT, exist_ok=True); KIT = {}; t0 = time.time(); G, U, D, J = 2.9, 2.7, 3.2, .35      # ground and upper height, depth, how far the upper floor juts out
WOOD, STONE = "Planks_Dark", "Old_Stone"
def done(b, ao=.5, col="box", grid=None): KIT[b.name] = (b.build(grid=grid), ao, col)
def turned(x, y, z, angle, axis="Y"): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(angle), 4, axis)


def wall(b, h, holes, mat, y=0.0, t=.32):
    """A 4 m wall with rectangular holes (x0, x1, z0, z1), left to right. Plates with square corners, so the joints don't show."""
    def piece(x0, x1, z0, z1): b.plate(rect(x1 - x0, z1 - z0, 0, cx=(x0 + x1) / 2, cy=(z0 + z1) / 2), t, mat, .001, y=-(y + t))
    x = -2.0
    for x0, x1, z0, z1 in list(holes) + [(2.0, 2.0, 0, 0)]:
        if x0 - x > .001: piece(x, x0, 0, h)
        if x1 > x0:
            if z0 > .01: piece(x0, x1, 0, z0)
            piece(x0, x1, z1, h)
        x = x1
    b.box((0, y + t + (D - t) / 2, h / 2), (3.98, D - t, h - .01), mat, .004)


def window(b, x0, x1, z0, z1, y=0.0, lit=True, shutters=True, sill=True):
    w, h, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    b.box((cx, y + .27, cz), (w + .02, .03, h + .02), "Window" if lit else "WindowDark", .001)
    for x in (x0 + .035, x1 - .035): b.box((x, y + .2, cz), (.07, .1, h), WOOD, .006)
    for z in (z0 + .035, z1 - .035): b.box((cx, y + .2, z), (w - .14, .09, .07), WOOD, .006)
    b.box((cx, y + .215, cz), (.045, .06, h - .14), WOOD, .005)
    for i in (1, 2): b.box((cx, y + .222, z0 + h * i / 3), (w - .14, .04, .03), WOOD, .004)
    if sill: b.box((cx, y + .02, z0 - .045), (w + .3, .34, .09), STONE, .014)
    if shutters:
        for s, x in ((-1, x0), (1, x1)):
            with b.at(turned(x + s * .01, y - .012, cz, s * b.rng.uniform(4, 16), "Z")):
                for i in range(3): b.box((s * (w / 12 + i * w / 6), -.025, 0), (w / 6 - .008, .03, h + .04), "Shutter", .005)
                for z in (-h * .32, h * .32): b.box((s * w / 4, -.052, z), (w / 2 - .06, .025, .09), "Shutter", .005); b.box((s * w / 8, -.07, z), (w / 4, .012, .035), "Metal", .003)


def beams(b, y, posts, z0, z1, braces=()):
    for x in posts: b.box((x, y - .02, (z0 + z1) / 2), (.17, .12, z1 - z0), WOOD, .014)
    for z in (z0 + .08, z1 - .08): b.box((0, y - .034, z), (3.99, .13, .16), WOOD, .014)
    for x0, x1 in braces:
        L = math.hypot(x1 - x0, z1 - z0 - .3)
        with b.at(turned((x0 + x1) / 2, y - .006, (z0 + z1) / 2, math.degrees(math.atan2(x1 - x0, z1 - z0 - .3)))): b.box((0, 0, 0), (.13, .1, L), WOOD, .012)


def quoins(b, h, side):
    for i in range(int(h / .42)): b.box((side * (1.86 - .05 * (i % 2)), .1, .21 + i * .42), (.3 + .1 * (i % 2), .3, .4), STONE, .02)


# --- ground floors: field stone
b = Builder("SM_Ground_Door", 1, .008); wall(b, G, [(-1.35, -.25, 0, 2.15), (.55, 1.45, 1.0, 2.05)], STONE); window(b, .55, 1.45, 1.0, 2.05)
b.box((-.8, .25, 1.07), (1.1, .05, 2.14), "Metal", .002)
for i in range(6): b.box((-1.26 + i * .184, .2, 1.05), (.176, .05, 2.08), "Shutter", .008)
for z in (.4, 1.7): b.box((-.86, .168, z), (.9, .014, .06), "Metal", .004)
b.lathe([(0, 0), (.03, .004), (.034, .03), (0, .045)], "Metal", 16, frame=turned(-.4, .17, 1.05, 90, "X"))
b.box((-.8, .08, 2.26), (1.6, .36, .22), WOOD, .02); b.box((-.8, -.16, .06), (1.5, .5, .15), STONE, .03); done(b)
b = Builder("SM_Ground_Shop", 2, .008); wall(b, G, [(-1.5, 1.5, .75, 2.2)], STONE); window(b, -1.5, 1.5, .75, 2.2, shutters=False, sill=False)
for x in (-.75, .75): b.box((x, .2, 1.475), (.07, .11, 1.32), WOOD, .006)
b.box((0, -.06, .69), (3.3, .5, .1), WOOD, .014); b.box((0, .06, 2.33), (3.4, .4, .24), WOOD, .02)
for x in (-1.4, 1.4): b.sweep(rect(.08, .08), [(x, .02, .2), (x, -.24, .64)], WOOD)
with b.at(turned(0, -.52, 2.34, 24, "X")):
    for i in range(11): b.box((-1.55 + i * .31, 0, 0), (.3, 1.2, .025), "Shutter", .004)
for x in (-1.5, 1.5): b.pipe([(x, .02, 1.75), (x, -.95, 2.1)], .018, "Metal")
done(b)
b = Builder("SM_Ground_Plain", 3, .008); wall(b, G, [(-.5, .5, 1.05, 2.05)], STONE); window(b, -.5, .5, 1.05, 2.05, lit=False); quoins(b, G, 1); done(b)
# --- upper floors: timber and plaster, on beam ends
def upper(name, seed, holes, posts, braces, lit):
    b = Builder(name, seed, .008); wall(b, U, holes, "Plaster_Ochre", -J)
    for (x0, x1, z0, z1), l in zip(holes, lit): window(b, x0, x1, z0, z1, -J, l, sill=False); b.box(((x0 + x1) / 2, -J - .01, z0 - .06), (x1 - x0 + .2, .2, .12), WOOD, .012)
    beams(b, -J, posts, 0, U, braces)
    for i in range(6): b.box((-1.75 + i * .7, -.2, -.1), (.16, .56, .2), WOOD, .02)
    done(b)
upper("SM_Upper_A", 4, [(-1.25, -.35, .95, 2.05), (.35, 1.25, .95, 2.05)], (-1.9, 0, 1.9), (), (True, False)); upper("SM_Upper_B", 5, [(-.5, .5, .9, 2.1)], (-1.9, -1.12, 1.12, 1.9), ((-1.72, -1.3), (1.72, 1.3)), (True,))
b = Builder("SM_Upper_Stone", 6, .008); wall(b, U, [(-1.3, -.4, .8, 1.95), (.5, 1.4, .8, 1.95)], STONE)
window(b, -1.3, -.4, .8, 1.95, lit=False); window(b, .5, 1.4, .8, 1.95); quoins(b, U, -1); done(b)
# --- roof: clay tiles, ridge along X
b = Builder("SM_Roof", 7, .01); y0, y1, up = -J - .5, D + .3, 36; mid = (y0 + y1) / 2; run = (y1 - y0) / 2; L = run / math.cos(math.radians(up)); top = run * math.tan(math.radians(up))
for s in (1, -1):
    with b.at(turned(0, mid - s * run / 2, top / 2 - .1, s * up, "X")): b.box((0, 0, 0), (4.0, L, .09), "Roof_Clay", .004)
for i in range(16): b.lathe([(.0, -.5), (.075, -.5), (.075, 0), (0, 0)], "Roof_Clay", 12, frame=turned(-1.875 + i * .25, y0 + .0, -.065, 90 + up, "X"))
b.sweep(ngon(.13, 10), [(-1.999, mid, top - .07), (1.999, mid, top - .07)], "Roof_Clay")
for i in range(7):
    with b.at(turned(-1.8 + i * .6, y0 + .42, .12, up, "X")): b.box((0, 0, 0), (.09, .9, .12), WOOD, .01)
slope = math.tan(math.radians(up)); b.prism([(y0 + .55, -.1), (D - .02, -.1), (D - .02, .32 * slope - .18), (mid, top - .18), (y0 + .55, .55 * slope - .18)], 3.9, "Plaster_Ochre", .004, frame=Matrix.Translation((-1.95, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); done(b)
b = Builder("SM_Chimney", 8, .012); b.box((0, 0, .7), (.7, .55, 1.4), STONE, .02); b.box((0, 0, 1.45), (.84, .69, .12), STONE, .02)
for x in (-.17, .17): b.lathe([(0, 1.5), (.11, 1.5), (.09, 1.82), (.11, 1.85), (.08, 1.85), (.075, 1.6), (0, 1.6)], "Roof_Clay", 20, frame=Matrix.Translation((x, 0, 0)))
done(b)
# --- the end of the alley: an arch of separate stones
b = Builder("SM_Arch", 9, .012); r, z, t = 1.35, 1.75, .55
for s in (-1, 1): b.box((s * 2.35, 0, 2.1), (1.96, t - .06, 4.2), STONE, .01)
b.box((0, 0, 3.75), (2.76, t - .06, .9), STONE, .01)
for i in range(13):
    a = math.pi * (i + .5) / 13; w = math.pi / 26 * .96
    b.prism([(math.cos(a + q) * k, z + math.sin(a + q) * k) for k, q in ((r, -w), (r + .42, -w), (r + .42, w), (r, w))], t + .08 + .04 * (i % 2), STONE, .018, frame=Matrix(((1, 0, 0, 0), (0, 0, -1, t / 2 + .04), (0, 1, 0, 0), (0, 0, 0, 1))))
for i in range(9):                                                      # fill between the ring and the wall above it
    x = -1.2 + i * .3; q = z + math.sqrt(max((r + .3) ** 2 - x * x, 0)); b.box((x, 0, (q + 3.34) / 2), (.302, t - .1, max(3.34 - q, .02)), STONE, .001)
for s in (-1, 1):
    for i in range(4): b.box((s * (r + .2), 0, .22 + i * .437), (.44 + .1 * (i % 2), t + .1, .425), STONE, .02)
b.box((0, 0, 4.26), (6.7, t + .16, .13), STONE, .02); done(b, .3, "auto", .16)
for i, (x, w, z0) in enumerate(((-(r + 3.35) / 2, 3.35 - r, 0), ((r + 3.35) / 2, 3.35 - r, 0), (0, 2 * r, z + r))):      # walk through the opening, not the stone
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, (z0 + 4.3) / 2), scale=(w, t, 4.3 - z0)); bpy.context.object.name = f"UCX_SM_Arch_{i + 1:02d}"
# --- street furniture
b = Builder("SM_Lantern", 10, .004)
b.pipe([(0, 0, 0), (0, -.32, .06), (0, -.55, .02), (0, -.55, -.1)], .014, "Metal", .08); b.box((0, .0, -.02), (.09, .03, .3), "Metal", .004)
with b.at(Matrix.Translation((0, -.55, -.48))):
    b.lathe([(0, .38), (.03, .37), (.16, .28), (.165, .26), (0, .26)], "Metal", 6); b.lathe([(0, .02), (.075, .02), (.115, .255), (0, .255)], "LampGlass", 6); b.lathe([(0, -.03), (.05, -.02), (.09, 0), (.09, .018), (0, .018)], "Metal", 6)
    for i in range(6): a = i * math.pi / 3; b.sweep(rect(.014, .014), [(.08 * math.cos(a), .08 * math.sin(a), .01), (.13 * math.cos(a), .13 * math.sin(a), .265)], "Metal")
done(b, 0, "none")
b = Builder("SM_Barrel", 11, .006); b.lathe([(0, .02), (.25, .02), (.25, 0), (.27, 0), (.31, .22), (.325, .45), (.31, .68), (.27, .9), (.25, .9), (.25, .87), (0, .87)], WOOD, 28)
for z, q in ((.1, .296), (.27, .322), (.63, .322), (.8, .296)): b.lathe([(q - .02, z - .025), (q + .003, z - .025), (q + .003, z + .025), (q - .02, z + .025)], "Metal", 28)
done(b, .3)
b = Builder("SM_Crate", 12, .006); b.box((0, 0, .3), (.72, .52, .5), WOOD, .004)
for z in (.12, .3, .48):
    for y in (-.275, .275): b.box((0, y, z), (.8, .03, .15), WOOD, .008)
    for x in (-.375, .375): b.box((x, 0, z), (.03, .515, .15), WOOD, .008)
for x in (-.36, .36):
    for y in (-.3, .3): b.box((x, y, .3), (.07, .022, .58), WOOD, .006)
done(b, .3)
b = Builder("SM_Pot", 13, .006); b.lathe([(0, 0), (.17, 0), (.25, .3), (.28, .31), (.28, .38), (.24, .38), (.23, .33), (0, .33)], "Roof_Clay", 28); done(b, .3)
KIT["SM_Shrub"] = (nature.gnarled("SM_Shrub", .9, 3, WOOD, "Leaf", 1.0, 1.0, .05), 0, "none")
KIT["SM_TownTree"] = (nature.gnarled("SM_TownTree", 6.5, 8, WOOD, "Leaf", 1.0, 1.0, .08), 0, "auto")
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.24, depth=2.6, location=(0, 0, 1.3)); bpy.context.object.name = "UCX_SM_TownTree_01"      # walk into the trunk, not the leaves
KIT["SM_TownGrass"] = (nature.grass("SM_TownGrass", 1.0, 900, (.12, .34), 3, "Grass"), 0, "none")
KIT["SM_Street"] = (nature.ground("SM_Street", 26, 44, None, 1.0, "Cobbles"), 0, "none")
for n, (o, ao, col) in KIT.items():
    if ao: F["bake_ao"]([o], ao, 32)
F["window_masks"]([o for o, _, _ in KIT.values()])
for n, (o, ao, col) in KIT.items():
    r = prep(name=n, out=OUT, objects=[n], pivot="world", collision=col); print("KIT", n, r.get("triangles"), json.dumps(r["errors"]), json.dumps(r["warnings"])[:600])
if len(A) > 2:                                                           # optional review picture of one house
    import itertools
    for o in bpy.data.objects: o.hide_render = True
    s = [bpy.data.objects[n] for n in ("SM_Ground_Door", "SM_Upper_B", "SM_Roof")]
    for o, z in zip(s, (0, G, G + U)): o.location.z = z; o.hide_render = False
    F["review"](s, A[2])
print("KIT_TOTAL", len(KIT), round(time.time() - t0, 1))
