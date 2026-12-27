"""Worked example, indoors: a 14-piece pump room kit. Copy it, rename it, change the shapes.

  blender -b --factory-startup --python-exit-code 1 --python pump_room_kit.py -- <skills folder> <out folder> [picture.png]

Wall pieces are 4 m wide, face -Y and have their back on y = 0. Floors have their top at z = 0.
Dress the room with pump_room_level.py.
"""
import json, math, os, runpy, sys, time
A = sys.argv[sys.argv.index("--") + 1:]; K, OUT = A[:2]; PIC = A[2] if len(A) > 2 else None
sys.path.insert(0, K + "/ue5-hero-modeling/scripts")
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
from hardsurface import *
F = runpy.run_path(K + "/ue5-hero-modeling/scripts/finish.py"); prep = runpy.run_path(K + "/ue5-blender-pipeline/scripts/prep_for_ue5.py")["prep"]
os.makedirs(OUT, exist_ok=True); KIT = {}; t0 = time.time()
MAIN = ["PaintGrey"] * 5 + ["PaintWhite"]


def done(b, ao=.5, col="box"): KIT[b.name] = (b.build(), ao, col)
def alongx(x, y, z): return T(x, y, z, pitch=90)                       # lathe axis along +X
def circle(r, n, z=0): return [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z) for i in range(n)]
def bulge(z0, z1, r0, r1, n=14):
    """Smooth belly for lathe(): short steps, so it gets no hard edges and no wear lines."""
    return [(r0 + (r1 - r0) * math.sin(math.pi * i / n) ** .6, z0 + (z1 - z0) * i / n) for i in range(n + 1)]
def ring_bolts(b, r, n, size=.018, mat="Metal", z=0.0):
    for i in range(n):
        a = math.tau * (i + .5) / n; b.prism([(p[0] + r * math.cos(a), p[1] + r * math.sin(a)) for p in ngon(size, 6)], size * .9, mat, .003, z=z)
def flange(b, r, t=.045, mat="Metal", n=8):
    """Two bolted rings around z = 0 of the current frame."""
    for z in (-t - .004, .004): b.lathe([(r * .9, z), (r, z), (r, z + t), (r * .9, z + t)], mat, 28)
    ring_bolts(b, r * .87 if r > .12 else r * .84, n, max(.009, r * .075), mat, t + .003)
def wheel(b, r, mat="Hazard"):
    """Valve hand wheel in the XY plane."""
    b.sweep(ngon(r * .1, 10), circle(r, 28), mat, closed=True)
    for i in range(5):
        a = math.tau * i / 5; b.sweep(ngon(r * .065, 8), [(0, 0, -.02), (r * .5 * math.cos(a), r * .5 * math.sin(a), -.012), (r * math.cos(a), r * math.sin(a), 0)], mat)
    b.lathe([(0, -.05), (r * .2, -.05), (r * .2, .025), (0, .025)], "Metal", 16)
def gauge(b, r=.07):
    """Dial facing -Y."""
    with b.at(T(roll=90)):
        b.lathe([(r * .8, -.02), (r, -.02), (r, .04), (r * .86, .045), (r * .84, .03), (0, .03)], "Metal", 24); b.prism(ngon(r * .8, 24), .004, "Decal", .001, z=.031)
    with b.at(T(0, -.037, 0, pitch=35)): b.box((0, 0, r * .25), (.006, .004, r * .85), "Hazard", .001)


# --- walls: a heavy frame holds uneven panels; services run across them -----------------------
for name, seed in (("SM_Wall_A", 3), ("SM_Wall_B", 11)):
    b = Builder(name, seed, .012)
    b.box((0, .06, 2), (4, .12, 4), "Dark", .004)
    with b.at(T(0, 0, .36)): b.panels(4, 1.92, MAIN, 1.05, .022, (.05, .1), .9)
    with b.at(T(0, 0, 2.58)): b.panels(4, 1.2, MAIN, 1.0, .022, (.04, .08), .85)
    b.plate(rect(4, .3, cy=.15), .16, "Concrete", .02); b.plate(rect(4, .07, cy=.335), .13, "Metal", .01)
    b.plate(rect(4, .3, cy=2.43), .09, "Metal", .012)                  # service rail with cables behind clips
    for i, (z, r, m) in enumerate(((2.35, .022, "Rubber"), (2.41, .016, "Hazard"), (2.46, .022, "Rubber"), (2.52, .016, "Rubber"))): b.sweep(ngon(r, 10), [(-1.997, -.115, z), (1.997, -.115, z)], m)
    for x in (-1.5, -.5, .5, 1.5):
        b.plate(rect(.07, .28, .01, cx=x, cy=2.435), .06, "Metal", .008, y=.088)
        for z in (2.32, 2.55): b.bolt(x, z, .013, .146)
    b.plate(rect(4, .22, cy=3.89), .16, "Metal", .016)
    for x in (-1.96, 1.96): b.plate(rect(.08, 3.2, cx=x, cy=2.0), .115, "Metal", .01)
    if name.endswith("B"):                                             # electrical cabinet with conduits
        with b.at(T(-.75, -.1, 1.0)):
            b.plate(rect(1.1, 1.25, .04, cy=.62), .24, "PaintWhite", .02)
            for s in (-1, 1):
                b.plate(rect(.5, 1.14, .03, cx=s * .265, cy=.62), .025, "PaintWhite", .008, y=.238)
                b.box((s * .06, -.285, .62), (.025, .03, .2), "Metal", .006)
                for z in (.2, 1.04): b.box((s * .51, -.262, z), (.03, .035, .1), "Metal", .005)
            with b.at(T(.27, -.262, .14)): b.vent(.34, .24, "Metal", .025)
            b.plate(rect(.2, .2, cx=-.27, cy=.95), .006, "Hazard", .001, y=.262)
            for x in (-.4, -.25, .3): b.pipe([(x, -.1, 1.2), (x, -.1, 1.36)], .028, "Metal")
        with b.at(T(1.0, -.13, 1.15)):                                 # valve station
            b.pipe([(-.3, -.1, 0), (-.3, -.1, .75), (.45, -.1, .75), (.45, -.1, -.9)], .045, "Metal", .1, 14, 1.0)
            with b.at(T(-.3, -.2, .3, roll=90)): wheel(b, .11)
            b.lathe([(.045, 0), (.075, .03), (.075, .12), (.045, .15)], "PaintRed", 18, T(-.3, -.1, .22))
            with b.at(T(.1, -.17, .83)): gauge(b, .075)
            b.pipe([(.1, -.1, .75), (.1, -.1, .85)], .014, "Metal")
    done(b, .4)

# --- floors, ceiling, skylight ---------------------------------------------------------------
def slabs(b, y0, y1, xs=(-1, 1)):
    n = max(1, round((y1 - y0) / 2)); d = (y1 - y0) / n
    for x in xs:
        for i in range(n): b.box((x, y0 + d * (i + .5), -.07), (1.985, d - .015, .14), "Ground", .012)
b = Builder("SM_Floor_A", 5); b.box((0, 0, -.18), (4, 4, .14), "Dark", .004); slabs(b, -2, 2); done(b, .3)
b = Builder("SM_Floor_B", 6)                                           # a sunken drain along its +Y edge
b.box((0, 0, -.3), (4, 4, .1), "Ground", .004); b.box((0, -.5, -.18), (4, 3, .15), "Dark", .004); slabs(b, -2, 1.0)
b.plate(rect(4, .12, cy=-.19), .02, "Metal", .004, y=-1.02)
b.box((0, 1.025, -.05), (4, .05, .1), "Metal", .006); b.box((0, 1.965, -.12), (4, .07, .26), "Metal", .006); b.box((0, 1.065, -.075), (4, .05, .03), "Metal", .004); b.box((0, 1.92, -.075), (4, .05, .03), "Metal", .004); done(b, .3)
b = Builder("SM_Grate", 2, .004)                                       # fits the drain; also used overhead
for y in (-.42, .42): b.box((0, y, 0), (3.99, .02, .05), "Grate", .003)
for x in (-1.98, 0, 1.98): b.box((x, 0, 0), (.02, .83, .052), "Grate", .003)
for i in range(66): b.box((-1.95 + i * .06, 0, .002), (.008, .83, .04), "Grate", .002)
for y in (-.21, 0, .21): b.sweep(ngon(.006, 6), [(-1.98, y, .016), (1.98, y, .016)], "Grate")
done(b, 0)
b = Builder("SM_Ceiling", 8)
b.box((0, 0, .1), (4, 4, .16), "Dark", .004)
with b.at(T(0, 2, .021, roll=90)): b.panels(4, 4, ["PaintGrey", "Dark", "PaintGrey"], 1.6, .03, (.04, .09), .6)
for x in (-1, 1): b.ibeam((x, -2, -.16), (x, 2, -.16), .2, .28, .025)
b.pipe([(-.35, -2, -.24), (-.35, 2, -.24)], .07, "PaintWhite"); b.pipe([(-.12, -2, -.2), (-.12, 2, -.2)], .03, "Metal"); b.pipe([(.35, -2, -.2), (.35, 2, -.2)], .035, "Hazard")
for y in (-1.2, 1.2): b.box((0, y, -.115), (1.9, .06, .03), "Metal", .005); b.box((0, y, -.32), (1.9, .06, .02), "Metal", .005)
done(b, .5)
b = Builder("SM_Skylight", 4)
for yaw in (0, 90, 180, 270):
    with b.at(T(yaw=yaw)):
        with b.at(T(0, 1.99, -.12)): b.panels(3.96, 1.9, ["PaintGrey", "PaintWhite"], 1.4, .03, (.04, .06), .5)
        q = yaw % 180 / 180 * .024; b.ibeam((-1.98 + q, 1.9, -.14 + q), (1.98 - q, 1.9, -.14 + q), .18, .3, .025, "Hazard" if yaw % 180 else "Metal"); b.box((0, 1.83, .03), (3.7, .1, .03), "Metal", .005)
for x in (-.66, .66): b.ibeam((x, -1.9, -.1), (x, 1.9, -.1), .1, .2, .015)
done(b, .5, "none")

# --- column ------------------------------------------------------------------------------------
b = Builder("SM_Pillar", 7, .014)
b.box((0, 0, .22), (.62, .62, .44), "Concrete", .03, .04); b.box((0, 0, .455), (.52, .52, .04), "Metal", .006)
b.ibeam((0, 0, .47), (0, 0, 3.98), .36, .4, .035, "PaintGrey", (0, 1, 0))
for a in (0, 180):
    with b.at(T(yaw=a)):
        for z in (.95, 2.0, 3.05): b.box((.09, 0, z), (.16, .33, .02), "PaintGrey", .004)
        b.prism([(0, 0), (.09, 0), (0, .22)], .02, "PaintGrey", .003, T(.0, -.2, .475, yaw=90) @ T(0, 0, 0, roll=90), True)
        b.plate(rect(.3, .62, .03, cy=1.4), .022, "Hazard", .005, y=.199)
        for x in (-.12, .12):
            for z in (1.13, 1.67): b.bolt(x, z, .014, .22)
        for x in (-.21, .21): b.bolt(x, 0, .02, 0) if False else b.prism([(p[0] + x, p[1] - .21) for p in ngon(.022, 6)], .03, "Metal", .004, z=.474)
b.box((0, 0, 3.9), (.56, .56, .1), "Metal", .012); done(b, .4)

# --- pipe run: 4 m, hangs from the ceiling (z = .92) and from the wall (y = .5) -----------------
b = Builder("SM_Pipes", 9)
b.sweep(ngon(.13, 28), [(-2, 0, .16), (2, 0, .16)], "PaintGrey"); b.sweep(ngon(.075, 22), [(-2, .02, .47), (2, .02, .47)], "Hazard"); b.sweep(ngon(.03, 14), [(-2, .24, .12), (2, .24, .12)], "Metal")
for x, r, z, y in ((-1.2, .2, .16, 0), (.75, .2, .16, 0), (-.55, .125, .47, .02)):
    with b.at(alongx(x, y, z)): flange(b, r, .04, "Metal", 10)
for x in (-1.75, 1.35):
    for s in (-.175, .175): b.sweep(ngon(.011, 8), [(x, s, 0), (x, s, .92)], "Metal")
    b.box((x, 0, 0), (.06, .46, .04), "Metal", .006); b.box((x, .01, .365), (.06, .44, .035), "Metal", .006); b.box((x, .26, .06), (.05, .5, .03), "Metal", .005)
    for r, z, y in ((.135, .16, 0), (.08, .47, .02)): b.lathe([(r, -.03), (r + .014, -.03), (r + .014, .03), (r, .03)], "Metal", 28, alongx(x, y, z))
    b.box((x, .495, .12), (.14, .02, .26), "Metal", .004)
b.lathe(bulge(-.13, .13, .075, .125), "PaintRed", 24, alongx(.1, .02, .47)); b.lathe([(.05, .1), (.05, .17), (.02, .18), (.02, .26)], "Metal", 18, T(.1, .02, .47, roll=90))
with b.at(T(.1, -.245, .47, roll=90)): wheel(b, .12, "PaintRed")
done(b, .3)
b = Builder("SM_Riser", 3)                                             # from the pump outlet through the ceiling, z = 0 at the outlet
b.sweep(ngon(.15, 30), [(0, 0, 0), (0, 0, 2.6)], "PaintGrey")
for z in (.05, 1.25):
    with b.at(T(0, 0, z)): flange(b, .225, .045, "Metal", 12)
b.lathe([(.152, .55), (.158, .55), (.158, .8), (.152, .8)], "Hazard", 30); done(b, .3)

# --- lamp: hangs on two rods; the light surface is at z = 0 --------------------------------------
b = Builder("SM_Lamp", 2, .008)
b.sweep([(-.13, .0), (-.105, .0), (-.06, .06), (.06, .06), (.105, .0), (.13, .0), (.075, .1), (-.075, .1)], [(-.74, 0, 0), (.74, 0, 0)], "PaintWhite")
for x in (-.75, .75): b.box((x, 0, .05), (.03, .28, .13), "Metal", .008)
for y in (-.04, .04): b.sweep(ngon(.016, 12), [(-.72, y, .03), (.72, y, .03)], "Glow")
for i in range(7): x = -.66 + i * .22; b.sweep(ngon(.0045, 6), [(x, -.125, .0), (x, -.1, -.035), (x, .1, -.035), (x, .125, .0)], "Metal")
for y in (-.09, 0, .09): b.sweep(ngon(.004, 6), [(-.75, y, -.036), (.75, y, -.036)], "Metal")
b.box((0, 0, .13), (.4, .12, .07), "Metal", .01)
for x in (-.5, .5): b.sweep(ngon(.008, 8), [(x, 0, .09), (x, 0, .7)], "Metal"); b.box((x, 0, .105), (.05, .05, .03), "Metal", .005)
b.pipe([(.12, 0, .15), (.12, 0, .7)], .012, "Rubber"); done(b, .15, "none")

# --- crate and drum -------------------------------------------------------------------------------
b = Builder("SM_Crate", 5, .01)
W, D, H = 1.1, .74, .7
b.box((0, 0, .06 + H / 2), (W, D, H - .02), "PaintGrey", .02)
for yaw, w, off in ((0, W, D / 2), (180, W, D / 2), (90, D, W / 2), (270, D, W / 2)):
    with b.at(T(yaw=yaw) @ T(0, -off + .004, .06)):
        n = 5 if w > 1 else 3
        for i in range(n): b.plate(rect((w - .24) / n - .035, .36, .02, cx=(i - (n - 1) / 2) * (w - .24) / n, cy=.27), .014, "PaintGrey", .006)
        b.plate(rect(w - .16, .045, cy=.505), .03, "Metal", .006)
        if w > 1:
            for x in (-.3, .3): b.plate(rect(.09, .16, .012, cx=x, cy=.52), .042, "Metal", .007); b.box((x, -.052, .47), (.05, .025, .07), "Hazard", .006)
            b.plate(rect(.34, .2, .02, cy=.28), .022, "Hazard", .005)
            with b.at(T(0, -.0215, .22)): b.text("P-07", .13, "Decal", .003)
        else:
            b.plate(rect(.3, .12, .02, cy=.33), .02, "Dark", .004); b.pipe([(-.11, -.015, .34), (-.11, -.06, .34), (.11, -.06, .34), (.11, -.015, .34)], .012, "Rubber", .025)
for x in (-1, 1):
    for y in (-1, 1): b.box((x * W / 2, y * D / 2, .06 + H / 2), (.075, .075, H + .02), "Metal", .012, .016); b.box((x * (W / 2 - .02), y * (D / 2 - .02), .03), (.12, .12, .06), "Rubber", .012)
b.box((0, 0, .06 + H), (W - .12, D - .12, .05), "PaintGrey", .014)
for x in (-.3, 0, .3): b.box((x, 0, .06 + H + .02), (.06, D - .2, .03), "PaintGrey", .008)
done(b, .35)
b = Builder("SM_Drum", 6, .008)
b.lathe([(0, .012), (.27, .012), (.285, 0), (.3, .012), (.3, .28), (.315, .3), (.3, .32), (.3, .57), (.315, .59), (.3, .61), (.3, .868), (.29, .88), (.275, .87), (.27, .85), (0, .85)], "PaintRed", 40)
b.lathe([(.045, .84), (.045, .872), (0, .872)], "Metal", 14, T(.16, .05, 0)); b.lathe([(.025, .84), (.025, .866), (0, .866)], "Metal", 12, T(-.17, -.04, 0))
b.lathe([(.3015, .37), (.3035, .37), (.3035, .52), (.3015, .52)], "Decal", 40); done(b, .3)

# --- the pump: motor -> coupling -> volute -> valve, the outlet is at x = .95 -----------------------
b = Builder("SM_Pump", 1, .012); Z = .98
b.box((0, 0, .09), (2.7, 1.5, .18), "Concrete", .03)
for y in (-.4, .4): b.ibeam((-1.25, y, .27), (1.25, y, .27), .16, .18, .02, "PaintGrey")
for x in (-1.2, -.35, .45, 1.2): b.box((x, 0, .27), (.09, .66, .13), "PaintGrey", .01)
for x in (-1.0, 0, 1.0):
    for y in (-.515, .515):
        b.box((x, y, .19), (.14, .12, .02), "Metal", .004); b.lathe([(.024, .2), (.024, .225), (.013, .226), (.013, .26), (0, .262)], "Metal", 6, T(x, y, 0))
b.box((-.55, 0, .385), (1.35, .8, .05), "PaintGrey", .01)
with b.at(alongx(0, 0, Z)):                                           # motor along X; local z = world x
    b.lathe([(0, -1.2), (.3, -1.2), *[(.3 + .13 * math.sin(math.radians(a)), -1.07 - .13 * math.cos(math.radians(a))) for a in range(10, 91, 10)], (.43, -.92), (.37, -.915), (.37, -.0), (.44, .005), (.44, .1), (.33, .12), (.2, .2), (.15, .2), (.15, .24), (0, .24)], "PaintGrey", 48)
    for r in (.08, .14, .2, .26): b.sweep(ngon(.007, 6), circle(r, 28, -1.215), "Metal", closed=True)
    for i in range(6): a = math.tau * i / 6; b.sweep(ngon(.007, 6), [(.05 * math.cos(a), .05 * math.sin(a), -1.215), (.3 * math.cos(a), .3 * math.sin(a), -1.205)], "Metal")
    b.lathe([(0, -1.23), (.05, -1.23), (.06, -1.2)], "Hazard", 20)
    ring_bolts(b, .405, 12, .017, "Metal", .099)
    b.lathe([(.06, .2), (.06, .72)], "Metal", 20)                       # shaft
for i in range(40):                                                    # cooling fins, left out where the box and feet sit
    a = 360 * i / 40
    if 70 < a < 110 or 245 < a < 295: continue
    with b.at(T(-.46, 0, Z, roll=a)): b.box((0, .4, 0), (.88, .09, .012), "PaintGrey", .003)
for x in (-.8, -.15):
    for s in (-1, 1): b.prism([(-.16, 0), (.16, 0), (.1, .4), (-.02, .4)][::s] if s > 0 else [(-.16, 0), (.16, 0), (.02, .4), (-.1, .4)], .09, "PaintGrey", .008, T(x + .045, s * .22, .405, yaw=90) @ T(0, 0, 0, roll=90), True)
    b.box((x, 0, .42), (.14, .8, .035), "PaintGrey", .006)
b.box((-.5, 0, Z + .47), (.42, .34, .24), "PaintGrey", .018); b.box((-.5, 0, Z + .6), (.46, .38, .03), "Metal", .008)
for x in (-.68, -.32):
    for y in (-.15, .15): b.prism([(p[0] + x, p[1] + y) for p in ngon(.014, 6)], .012, "Metal", .003, z=Z + .614)
for y in (-.08, .06): b.pipe([(-.7, y, Z + .47), (-.95, y, Z + .47), (-1.28, y, Z + .1), (-1.28, y, .15)], .026, "Rubber", .16)
b.lathe([(.07, .3), (.17, .3), (.17, .4), (.1, .405), (.1, .435), (.17, .44), (.17, .54), (.07, .54)], "Metal", 32, alongx(0, 0, Z))
for i in range(9): a = math.radians(-20 + i * 27.5); b.box((.42, .25 * math.cos(a), Z + .25 * math.sin(a)), (.34, .016, .016), "Hazard", .003)      # coupling guard: bars on hoops
for x in (.26, .42, .58): b.sweep(ngon(.01, 8), [(x, .25 * math.cos(math.radians(k)), Z + .25 * math.sin(math.radians(k))) for k in range(-30, 211, 12)], "Hazard", (1, 0, 0))
b.box((.42, 0, .62), (.36, .4, .46), "PaintGrey", .014)
with b.at(alongx(.95, 0, Z)):                                         # volute
    b.lathe([(.12, -.34), (.2, -.33), (.24, -.22), (.43, -.215), *bulge(-.2, .2, .46, .6, 18), (.43, .215), (.26, .22), (.22, .3), (.0, .3)], "Hazard", 56)
    ring_bolts(b, .4, 14, .02, "Metal", .195)
    b.lathe([(.44, .195), (.44, .215), (.36, .215), (.36, .195)], "Metal", 48)
with b.at(alongx(1.3, 0, Z)): flange(b, .25, .045, "Metal", 12)
b.pipe([(1.3, 0, Z), (1.62, 0, Z), (1.62, 0, -.02)], .15, "PaintGrey", .2, 26); b.lathe([(.15, 0), (.24, 0), (.24, .04), (.15, .05)], "Metal", 28, T(1.62, 0, 0))
for s in (-1, 1): b.prism([(-.3, 0), (.3, 0), (.2, .42), (-.2, .42)], .05, "Hazard", .01, T(.95 + s * .13 + .025, 0, .355, yaw=90) @ T(0, 0, 0, roll=90), True)
b.box((.95, 0, .375), (.5, .72, .04), "PaintGrey", .008)
with b.at(T(.95, 0, 0)):                                               # outlet, gate valve
    b.lathe([(.27, 1.36), (.235, 1.45), (.205, 1.54), (.185, 1.63), (.172, 1.72)], "Hazard", 32)
    with b.at(T(0, 0, 1.76)): flange(b, .245, .045, "Metal", 12)
    b.lathe(bulge(1.8, 2.26, .16, .255), "PaintRed", 32)
    with b.at(T(0, 0, 2.31)): flange(b, .245, .045, "Metal", 12)
    b.sweep(ngon(.15, 30), [(0, 0, 2.3), (0, 0, 2.53)], "PaintGrey")
    b.lathe([(.14, .2), (.14, .3), (.1, .31), (.08, .42), (.03, .43), (.03, .56), (0, .56)], "PaintRed", 24, T(0, 0, 2.02, roll=90))
    with b.at(T(0, -.55, 2.02, roll=90)): wheel(b, .2)
with b.at(T(.66, -.2, 1.78)): gauge(b, .085)
b.pipe([(.66, -.18, 1.71), (.66, -.18, 1.5), (.85, -.1, 1.45)], .014, "Metal", .04)
b.pipe([(.2, -.46, .4), (.2, -.46, .72), (.66, -.46, .72), (.72, -.3, .85)], .018, "Metal", .05); b.pipe([(.26, -.5, .4), (.26, -.5, .66), (.7, -.5, .66), (.8, -.3, .78)], .014, "Metal", .05)
with b.at(T(-.98, -.62, .18)):                                          # control desk
    b.box((0, 0, .02), (.34, .26, .03), "Metal", .006); b.box((0, 0, .45), (.12, .1, .86), "PaintGrey", .014); b.pipe([(.0, .04, .5), (.0, .2, .3), (.0, .3, .25)], .02, "Rubber", .08)
    with b.at(T(0, -.02, 1.02, roll=-22)):
        b.box((0, 0, 0), (.58, .13, .42), "PaintWhite", .022, .03); b.plate(rect(.4, .24, .014, cx=-.05, cy=.055), .012, "Metal", .004, y=.064); b.plate(rect(.36, .2, cx=-.05, cy=.055), .004, "Screen", .001, y=.075)
        for i in range(4): b.lathe([(.017, 0), (.017, .014), (.012, .02), (0, .02)], ("Hazard", "PaintRed", "Metal", "Metal")[i], 16, T(-.2 + i * .1, -.064, -.13, roll=90))
        for z in (.13, .05, -.03): b.prism(ngon(.015, 14), .008, "GlowCool" if z > .1 else "Metal", .002, T(.22, -.064, z, roll=90))
        for x in (-.32, .32): b.box((x, -.03, 0), (.03, .16, .3), "Metal", .008)
with b.at(T(-.5, -.171, Z + .42)): b.text("P-01", .12, "Decal", .003)
done(b, .5)

# --- bake, export, save -------------------------------------------------------------------------
rep = {}
for n, (o, ao, col) in KIT.items():
    if ao: F["bake_ao"]([o], ao, 32)
for n, (o, ao, col) in KIT.items():
    r = prep(name=n, out=OUT, objects=[n], pivot="world", collision=col); rep[n] = {"tris": r.get("triangles"), "errors": r["errors"], "warnings": r["warnings"], "cm": r.get("size_cm")}; print("KIT", n, json.dumps(rep[n]))
PLACE = {"SM_Wall_A": (-2, 3), "SM_Wall_B": (2, 3), "SM_Pillar": (0, 2.6), "SM_Pipes": (2, 2.4, 3.05), "SM_Floor_B": (0, 9), "SM_Floor_A": (4.6, 9), "SM_Ceiling": (9.2, 9, 2), "SM_Skylight": (13.8, 9, 1), "SM_Pump": (1.7, .9), "SM_Crate": (-3.1, 1.6), "SM_Drum": (-2.0, 1.9), "SM_Lamp": (-2.2, 1.4, 3.25), "SM_Grate": (-2.2, -.35, .1), "SM_Riser": (2.65, .9, 2.53)}
for n, p in PLACE.items(): KIT[n][0].location = (*p, 0)[:3]
LOOK = {"PaintGrey": ((.075, .135, .115), 0, .5), "PaintWhite": ((.42, .41, .36), 0, .5), "PaintRed": ((.24, .045, .025), 0, .5), "Hazard": ((.62, .2, .015), 0, .45), "Metal": ((.3, .29, .28), 1, .42), "Grate": ((.16, .155, .15), 1, .5), "Dark": ((.02, .02, .022), 0, .8), "Rubber": ((.02, .02, .02), 0, .65), "Concrete": ((.27, .26, .24), 0, .85), "Ground": ((.2, .19, .175), 0, .8), "Decal": ((.6, .59, .53), 0, .6), "Glow": ((1, .75, .45), 0, .4), "GlowCool": ((.3, .8, 1), 0, .4), "Screen": ((.15, .7, .8), 0, .3)}
for m in bpy.data.materials:
    k = m.name[2:]
    if k in LOOK: c, me, ro = LOOK[k]; F["preview_material"](m, c, me, ro, emit=8 if k == "Glow" else 3 if k in ("Screen", "GlowCool") else 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/PumpRoomKit.blend"); print("KIT_TOTAL", round(time.time() - t0, 1))
if PIC:
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -.005)); fl = bpy.context.object; fm = bpy.data.materials.new("Stage"); fl.data.materials.append(fm); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.12, .12, .125, 1)
    for loc, e, s, c in (((-4, -5, 5.5), 700, 2.5, (1, .93, .84)), ((6, -2, 4), 350, 2, (.7, .85, 1)), ((0, 0, 7), 350, 5, (.9, .95, 1))):
        l = bpy.data.lights.new("L", "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new("L", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 2, 1.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    for n in ("SM_Floor_A", "SM_Floor_B", "SM_Ceiling", "SM_Skylight"): KIT[n][0].hide_render = True
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.2, .23, .27, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .5
    cam = bpy.data.cameras.new("C"); cam.lens = 34; co = bpy.data.objects.new("C", cam); sc.collection.objects.link(co); co.location = (-.6, -6.1, 2.15); co.rotation_euler = (Vector((0, 2, 1.72)) - co.location).to_track_quat("-Z", "Y").to_euler(); sc.camera = co
    F["_cycles"](96) if "_cycles" in F else None
    sc.render.engine = "CYCLES"; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.view_settings.view_transform = "AgX"; sc.render.image_settings.file_format = "PNG"; sc.render.filepath = PIC; bpy.ops.render.render(write_still=True)
print("ALL_TOTAL", round(time.time() - t0, 1))
