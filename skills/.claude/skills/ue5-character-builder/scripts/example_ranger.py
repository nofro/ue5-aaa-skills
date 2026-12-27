"""Worked example: an original armoured scout. Copy it and change the design; don't ship it as it is.
Call design(a) with an Armor. Each block shows one idea: layered plates, webbing, hard parts, helmet."""
from charkit import T, ngon, rect


def design(a):
    A, B, C, M, R, W = "ArmorA", "ArmorB", "ArmorC", "Metal", "Rubber", "Webbing"   # B is the accent: use it in few places
    chest = a.limb("spine_01", "neck_01", "spine_04"); hips = a.limb((0, -.02, .84), (0, -.02, 1.06), "pelvis")
    # --- torso: vest, chest plates, collar, belt
    a.shell(chest, (-62, 62), (.24, [.80, .93, .86, .93, .80]), W, .010, .012, 8, 6)
    a.shell(chest, (118, 242), (.18, .95), W, .010, .012, 8, 6)
    a.shell(chest, (-9, 9), (.48, .86), C, .024, .010, 2, 3); a.shell(chest, (-5, 5), (.60, .74), B, .036, .005, 1, 1)
    a.shell(chest, (-52, 52), (.27, .32), C, .022, .009, 6, 1)
    for t in (.33, .42): a.band(chest, t, .026, W, .014, tilt=.01)
    a.band(hips, .35, .05, W, .008); a.band(hips, .35, .02, R, .013)
    with a.on("pelvis"), a.at(a.frame(hips, 0, .35, .014)): a.prism(rect(.07, .055, .012), .014, M, .003); a.prism(rect(.035, .03, .006), .006, B, .002, z=.013)
    for ang, s in ((-48, (.075, .1, .045)), (48, (.075, .1, .045)), (92, (.09, .12, .05)), (-92, (.09, .12, .05)), (140, (.08, .1, .05)), (-140, (.08, .1, .05))): a.pouch(hips, ang, .52, s, W)
    for i, x in enumerate((-30, -10, 10, 30)): a.pouch(chest, x, .37, (.052, .105, .032), W, off=.02)
    # radio and hose on the chest
    with a.on("spine_04"), a.at(a.frame(chest, 41, .66, .03)):
        a.prism(rect(.05, .085, .008), .03, R, .004); a.prism(rect(.036, .03, .004, cy=.018), .004, "Glow", .001, z=.03); a.sweep(ngon(.0035, 8), [(.018, .04, .015), (.02, .13, .012)], R)
    a.shell(chest, (138, 222), (.80, .97), C, .022, .014, 4, 2)
    for side in a.sides():
        # split chest plates, layered, with a seam and bolts
        a.shell(chest, ([9, 7, 7, 10], [40, 54, 52, 38]), ([.50, .47, .52], [.90, .93, .86]), A, .024, .013, 3, 3, ridge=.003)
        a.shell(chest, ([14, 13], [40, 44]), (.68, .84), C, .040, .007, 2, 1); a.disc(chest, 45, .60, .008, .004, M, .038); a.disc(chest, 16, .55, .008, .004, M, .038)
        a.shell(chest, (62, 92), (.26, .52), C, .014, .010, 2, 2); a.strap([(.10, -.13, 1.33), (.17, -.07, 1.24), (.17, .05, 1.20), (.10, .12, 1.22)], .03, W, .005, .010, bone="spine_03")
        # shoulders: strap over the top, big layered pad on the upper arm
        a.strap([(.085, -.14, 1.36), (.095, -.06, 1.52), (.095, .06, 1.52), (.085, .13, 1.38)], .045, W, .006, .012, bone="spine_05")
        cl = a.limb("clavicle_l", "upperarm_l", "clavicle_l"); up = a.limb("upperarm_l", "lowerarm_l"); lo = a.limb("lowerarm_l", "hand_l")
        a.shell(up, ([20, -8, 18], [150, 178, 150]), ([.02, -.06, -.06, .02], .46), A, .017, .012, 4, 3, ridge=.012)
        a.shell(up, (45, 125), (.02, .34), B if side == "l" else C, .036, .008, 2, 2, ridge=.006); a.shell(up, (22, 148), (.44, .64), C, .012, .009, 4, 1)
        a.band(up, .68, .03, W); a.disc(up, 85, .22, .013, .006, M, .047)
        a.shell(up, (110, 230), (.86, 1.0), R, .012, .012, 4, 1)
        with a.on("lowerarm_l"): a.shell(lo, (100, 250), ([.0, -.05, .0], .16), A, .014, .011, 4, 2, ridge=.008)
        # forearm guard with a small screen
        a.shell(lo, (0, 150), ([.24, .2, .24], .84), A, .012, .010, 4, 3, ridge=.005); a.shell(lo, (45, 105), (.34, .74), C, .026, .008, 1, 1)
        a.band(lo, .30, .022, W); a.band(lo, .80, .022, W); a.band(lo, .955, .04, R, .003, .007)
        if side == "l":
            with a.on("lowerarm_l"), a.at(a.frame(lo, 75, .55, .035)): a.prism(rect(.05, .075, .008), .010, R, .003); a.prism(rect(.04, .06, .004), .002, "Screen", .0005, z=.010)
        hand = a.limb("hand_l", "middle_01_l", "hand_l"); a.shell(hand, (55, 125), (.18, .92), A, .007, .007, 2, 2)
        # legs
        th = a.limb("thigh_l", "calf_l"); sh = a.limb("calf_l", "foot_l"); knee = a.limb((.123, -.03, .60), (.123, -.02, .40), "calf_l")
        a.shell(th, ([0, -28, -20], [96, 118, 92]), ([.25, .19, .25], .68), A, .010, .011, 5, 3); a.shell(th, ([20, 14], [76, 82]), (.30, .56), C, .024, .008, 3, 1); a.disc(th, 26, .34, .008, .004, M, .031); a.disc(th, 70, .34, .008, .004, M, .031)
        a.strap([(.13, -.13, .955), (.155, -.12, .86)], .028, W, .005, .008, bone="thigh_l"); a.strap([(.06, .12, .95), (.10, .11, .83)], .028, W, .005, .008, bone="thigh_l")
        a.band(th, .30, .036, W, .004); a.band(th, .60, .03, W, .004)
        if side == "l": a.pouch(th, 112, .38, (.1, .17, .045), W, off=.012)
        else:
            with a.on("thigh_l"), a.at(a.frame(th, 98, .36, .022, 4)):                  # holster and pistol
                a.prism(rect(.075, .19, .02), .035, R, .005); a.prism(rect(.05, .1, .008, cy=.1), .026, M, .003, z=.006); a.prism(rect(.04, .09, .008, cx=.03, cy=.15), .024, R, .004, z=.007)
        a.shell(knee, ([-32, -52, -40], [32, 52, 40]), (.18, .74), A, .024, .014, 4, 3, ridge=.012); a.shell(knee, (-20, 20), (.32, .60), R, .046, .008, 2, 1, ridge=.004)
        for x in (-70, 70): a.disc(knee, x, .46, .014, .007, M, .012)
        a.band(sh, .10, .024, W, .004)
        a.shell(sh, ([-62, -78, -62], [62, 78, 62]), ([.25, .19, .25], [.80, .85, .80]), A, .006, .011, 6, 3, ridge=.006); a.shell(sh, (118, 242), (.20, .56), C, .006, .009, 4, 2); a.shell(sh, (-24, 24), (.34, .70), C, .022, .007, 2, 1, ridge=.004)
        a.band(sh, .46, .022, W, .004); a.band(sh, .84, .05, R, .005, .009)
        # boots: tread, toe cap, ankle plate
        with a.spot("foot_l", T(.150, -.052, -.012, yaw=6)):
            sole = [(-.046, .118), (-.052, .02), (-.058, -.09), (-.04, -.165), (0, -.188), (.036, -.168), (.056, -.09), (.05, .02), (.044, .118), (.02, .134), (-.02, .134)]; a.prism(sole, .034, R, .006, back=True)
            for i in range(8): a.box((0, .10 - i * .036, .001), (.108 if 1 < i < 7 else .09, .02, .014), R, .003)
        foot = a.limb("foot_l", "ball_l", "foot_l", front=(0, 0, 1)); a.shell(foot, (-58, 58), (.52, 1.0), C, .003, .009, 4, 2)
        # jump unit: two thrusters on the lower back
        with a.spot("spine_01", T(.085, .155, 1.06, roll=-14)):
            a.lathe([(.030, -.10), (.047, -.10), (.052, -.075), (.040, -.045), (.050, -.02), (.052, .07), (.036, .10), (0, .104)], M, 28); a.lathe([(.0, -.055), (.030, -.06), (.032, -.10)], "Glow", 24); a.box((0, .045, .03), (.05, .03, .09), B, .006); a.lathe([(.056, 0), (.056, .018)], R, 28)
        a.tube([(.085, .165, 1.16), (.10, .19, 1.24), (.075, .185, 1.32), (.05, .19, 1.38)], .010, R, "spine_03", ribs=True)
    # --- back unit
    with a.spot("spine_03", T(0, .135, 1.10, yaw=180)):
        a.plate(rect(.15, .15, .03, cy=.0), .05, R, .008); a.plate(rect(.10, .10, .02, cy=.0), .02, A, .005, y=.05);
    with a.spot("spine_05", T(0, .14, 1.36, yaw=180)):
        a.plate(rect(.25, .22, .05, cy=.0), .055, R, .010); a.plate(rect(.21, .17, .04, cy=.0), .028, A, .007, y=.054); a.plate(rect(.07, .13, .015, cy=.0), .016, B, .004, y=.081)
        for x in (-.075, .075):
            for z in (-.04, 0, .04): a.plate(rect(.035, .014, 0, cx=x, cy=z), .006, "Dark", .001, y=.0815)
        for x in (-1, 1): a.sweep(ngon(.012, 12), [(x * .115, -.045, -.10), (x * .115, -.045, .10)], M)
    if not a.headless: helmet(a)


def helmet(a):
    A, B, C, M, R = "ArmorA", "ArmorB", "ArmorC", "Metal", "Rubber"
    h = a.dome((0, -.018, 1.700), (.108, .138, .142)); D = "Dark"
    a.shell(h, (-179.9, 179.9), (-46, 89.5), D, -.004, .012, 28, 12, .001)
    a.shell(h, (-64, 64), ([-14, -10, -12, -10, -14], [20, 25, 26, 25, 20]), "Visor", .010, .010, 12, 3, .002)
    a.shell(h, (-61, 61), ([27, 32, 32, 27], 82), A, .018, .013, 6, 5, .003, ridge=.003); a.shell(h, (-8, 8), (34, 80), B, .034, .009, 1, 3, .002)
    a.shell(h, ([128, 118, 122], [232, 242, 238]), (-34, 82), A, .016, .013, 6, 5, .003); a.shell(h, (168, 192), (-6, 66), M, .031, .008, 1, 3, .002)
    a.shell(h, ([-34, -48], [34, 48]), (-52, [-20, -17, -17, -20]), A, .020, .015, 4, 2, .003, ridge=.012)
    with a.spot("head", T(0, -.158, 1.622, roll=-12)):                       # breather
        a.plate(rect(.066, .05, .014, cy=0), .024, R, .004); [a.box((0, -.024, -.014 + i * .012), (.05, .008, .005), M, .001) for i in range(3)]
    for side in a.sides():
        a.shell(h, ([66, 64, 64], [112, 115, 115]), (-30, 82), A, .016, .013, 3, 3, .003)
        with a.spot("head", T(.114, -.012, 1.690, yaw=90) @ T(0, 0, 0)):
            a.plate(ngon(.040, 20), .022, M, .004); a.plate(ngon(.028, 6), .012, B, .003, y=.021)
        with a.spot("head", T(.066, -.150, 1.606, yaw=34, roll=0)): a.plate(ngon(.024, 18), .036, R, .004); a.plate(ngon(.019, 18), .008, M, .002, y=.035)
        a.tube([(.075, -.165, 1.60), (.10, -.13, 1.55), (.11, -.02, 1.53), (.085, .08, 1.50)], .008, R, "neck_02", ribs=True)
        a.shell(h, (30, 58), (-6, -2), "Glow", .021, .003, 2, 1, .0005)
    with a.spot("head"):
        a.sweep(ngon(.003, 8), [(-.122, .02, 1.72), (-.124, .03, 1.86)], R); a.box((.0, -.10, 1.835), (.030, .06, .022), M, .004)
    with a.spot("head", T(0, -.018, 1.846)): a.prism(ngon(.040, 12), .020, M, .005); a.prism(ngon(.026, 6), .006, C, .002, z=.019)    # crown cap
    # neck seal
    neck = a.limb("neck_01", "head", "neck_01")
    for t in (.1, .45, .8): a.band(neck, t, .026, R, .004, .008)
