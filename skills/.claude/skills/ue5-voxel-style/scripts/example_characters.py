"""Finished sample characters and creatures: four heroes, four creatures. voxrig.py turns them into rigged, animated FBX.

A character is a dict of parts. Each part is its own small grid, so it can turn freely against the others: that is
what makes this style animate well with no arms or legs at all. All parts share one space of 40 x 40 x 56 cubes,
centre x = y = 20, ground z = 0, front = -y.
  parts: name -> (Vox, joint (x, y, z), parent part or None)
Copy a function, change colours and shapes. Keep: head about half the height, hands and feet free, eyes 2 x 3 cubes.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voxkit import Vox  # noqa: E402

G = (40, 40, 56)


def new(seed=0): return Vox(G, seed)


def eyes(v, z, iris, w=2, gap=6, white="white.4", c=20, h=3, brow=None):
    """Two tall eyes with a light outer edge. Big, simple, wide apart: readable at 20 m."""
    for s in (-1, 1):
        x = c + (gap // 2 if s > 0 else -gap // 2 - w); v.paint(x, z, w, h, iris); v.paint(x + (w - 1 if s > 0 else 0), z, 1, h, white)
        if brow: v.paint(x - (s < 0), z + h, w + 1, 1, brow)
    return v


def base(skin="skin_a", top="teal", belt="leather", legs="cloth", boots="leather", wide=0.0, glove=None):
    """Head, body, hands and feet of a biped, about 1.45 m at 1/16 m cubes."""
    head = new().ball((20, 20, 19.5), (7.4, 6.5, 6.6), skin + ".3", power=4)
    body = new().ball((20, 20, 8.5), (5.2 + wide, 3.7 + wide * .6, 5.6), top + ".2", power=4); body.put((body.a > 0) & (body.g[2] < 5), legs + ".2").put((body.a > 0) & (body.g[2] > 5) & (body.g[2] < 6), belt + ".1"); body.paint(19, 5, 2, 1, "gold.3")
    P = {"body": (body, (20, 20, 6), None), "head": (head, (20, 20, 13), "body")}
    for s, n in ((-1, "r"), (1, "l")):                                                 # the front is -y, so the right hand has low x
        x = 20 + s * (8 + wide); P["hand_" + n] = (new().box((x - 2, 17, 6), (4, 4, 4), (glove + ".2") if glove else skin + ".3").box((x - 2, 17, 10), (4, 4, 1), top + ".3"), (x, 19, 8), "body")
        f = 20 + s * 3; P["foot_" + n] = (new().box((f - 2, 15, 0), (4, 7, 3), boots + ".2").box((f - 2, 15, 0), (4, 7, 1), boots + ".0"), (f, 19, 3), None)
    return P


def ranger():
    P = base("skin_a", "green", "leather", "cloth", "leather"); h = P["head"][0]; eyes(h, 17, "teal.1", brow="hair.1")
    h.paint(15, 15, 2, 1, "pink.4"); h.paint(23, 15, 2, 1, "pink.4"); h.paint(19, 14, 2, 1, "red.1")
    hood = new().ball((20, 21, 20.5), (8.8, 7.8, 8), "green.2", power=3.2); x, y, z = hood.g
    hood.put((np.abs(x - 20) < 6) & (y < 16.5) & (z < 24), None); hood.put((z < 13.5), None); hood.put((hood.a > 0) & (y < 16.5), "green.3"); hood.tube((20, 26, 25), (20, 33, 22), 3.2, 1, "green.2", only="empty"); hood.put((hood.a > 0) & (z < 15), "green.1")
    for i, c in enumerate(("red.2", "red.3", "orange.3", "orange.4", "yellow.4")): hood.box((28, 19 + i, 23 + i), (1, 3, 2), c)
    h.paste(hood.crop()[0], hood.crop()[1]); h.box((16, 13.4, 21), (3, 1, 3), "hair.3"); h.box((19, 13, 22), (5, 1.6, 2), "hair.3"); h.box((23, 13.4, 21), (3, 1, 2), "hair.2")
    b = P["body"][0]; b.paint(16, 9, 8, 1, "leather.1"); b.box((19, 15, 10), (2, 1, 2), "gold.3")
    cape = new(); [cape.box((15 - k // 5, 24 + k // 4, 12 - k), (10 + 2 * (k // 5), 1, 1), f"green.{1 + (k % 3 == 0)}") for k in range(11)]; cape.box((15, 24, 8), (10, 1, 5), "green.1"); cape.box((14, 25, 4), (12, 1, 5), "green.1"); P["back"] = (cape, (20, 24, 12), "body")
    q = new().tube((13, 28, 6), (24, 28, 18), 2.4, 2.4, "leather.2"); [q.box((23 + a, 27 + b, 18 + c), (1, 1, 4), "white.4" if a else "red.3") for a, b, c in ((0, 0, 0), (2, 1, 0), (1, 2, 1))]; P["quiver"] = (q, (20, 26, 12), "body")
    w = new(); hx = 28                                                                 # a bow, held upright in the left hand
    for i in range(-13, 14): yy = 14 - round(6 * (1 - (i / 13) ** 2)); w.box((hx - 1, yy, 8 + i + 5), (2, 2, 1), "wood.3" if abs(i) > 2 else "leather.1"); w.box((hx - 1, 15, 8 + i + 5), (1, 1, 1), "white.3") if abs(i) < 13 else None
    P["weapon_l"] = (w, (28, 9, 13), "hand_l"); return {"parts": P, "cube": 1 / 16, "kind": "biped"}


def smith():
    P = base("skin_b", "red", "gold", "leather", "metal", wide=2.0, glove="leather"); h = P["head"][0]; eyes(h, 18, "black.0", brow="orange.1", gap=6); h.box((18.5, 12, 15.5), (3, 2, 3), "skin_b.4")
    x, y, z = h.g; beard = new().ball((20, 15.5, 12.5), (7.4, 4.2, 6), "orange.2", power=3); beard.put((z > 17), None); beard.put((beard.a > 0) & (np.floor(x) % 4 == 1), "orange.1"); beard.put((beard.a > 0) & (z < 8), "orange.3"); beard.box((18, 11, 15), (5, 1, 1), None); c, at = beard.crop(); h.paste(c, at); h.box((18, 11, 6), (4, 3, 1), "gold.3")
    h.box((14, 11, 15), (12, 2, 2), "orange.3"); h.box((19, 10.5, 15), (2, 2, 1), None); hel = new().ball((20, 20, 23), (8.3, 7.4, 6), "metal.2", power=3, flat=22); hel.put((hel.a > 0) & (z < 23), "gold.2"); hel.put((hel.a > 0) & (np.abs(x - 20) < 1.1) & (z > 23), "gold.3")
    for s in (-1, 1): hel.tube((20 + s * 8, 20, 24), (20 + s * 12, 20, 25), 1.7, 1.5, "cloth.3"); hel.tube((20 + s * 12, 20, 25), (20 + s * 13, 20, 30), 1.5, .7, "cloth.4")
    c, at = hel.crop(); h.paste(c, at); b = P["body"][0]; b.paint(15, 4, 10, 6, "leather.2"); b.paint(18, 7, 4, 2, "leather.1")
    for n, sx in (("shoulder_r", -1), ("shoulder_l", 1)): P[n] = (new().ball((20 + sx * 7.5, 20, 12.5), (3, 3.4, 2.4), "metal.2", power=3).put((new().g[2] > 13.9) & (np.abs(new().g[0] - 20 - sx * 7.5) < 1) & (np.abs(new().g[1] - 20) < 1), "gold.3", only="solid"), (20 + sx * 7, 20, 12), "body")
    w = new(); hx = 10; w.box((hx - 1, 18, 2), (2, 2, 22), "wood.2"); w.box((hx - 1, 18, 5), (2, 2, 6), "leather.0"); w.box((hx - 4, 13, 22), (8, 12, 8), "metal.2"); w.box((hx - 4, 13, 22), (8, 2, 8), "metal.4"); w.box((hx - 4, 23, 22), (8, 2, 8), "metal.4"); w.box((hx - 4, 17, 22), (8, 4, 8), "gold.2"); w.box((hx - 2, 18, 30), (4, 2, 1), "gold.4"); w.box((hx - 4, 12.4, 25), (8, 1, 2), "lava.2")
    P["weapon_r"] = (w, (10, 19, 8), "hand_r"); return {"parts": P, "cube": 1 / 16, "kind": "biped"}


def mage():
    P = base("skin_c", "purple", "gold", "purple", "black"); h = P["head"][0]; eyes(h, 17, "magic.2", brow="white.2"); x, y, z = h.g; h.paint(18, 14, 4, 1, "skin_c.1")
    hair = new().ball((20, 21.5, 19), (8.2, 6.6, 7.2), "white.2", power=3.2); hair.put((y < 17.5) & (np.abs(x - 20) < 6.4), None); hair.put((hair.a > 0) & (np.floor(x) % 3 == 0), "white.3"); hair.box((13, 23, 7), (14, 4, 8), "white.2"); hair.put((hair.a > 0) & (z < 9), "white.1"); c, at = hair.crop(); t = h.a.copy(); h.paste(c, at)
    hat = new(); hat.ball((20, 20, 25), (12, 11, 1.2), "purple.1", power=2.4)
    for k in range(18): q = 7.4 * (1 - k / 19) ** .8; ox = 0 if k < 9 else (k - 9) * .55; hat.put((np.abs((x - 20 - ox) / max(q, .8)) ** 2.6 + np.abs((y - 20 - ox * .7) / max(q * .95, .8)) ** 2.6 < 1) & (z > 25 + k) & (z < 26 + k), "gold.3" if k in (1, 2) else f"purple.{2 + (k > 9)}")
    for a, b in ((17, 30), (22, 33), (19, 36)): hat.paint(a, b, 1, 1, "yellow.4")
    hat.box((18, 12.4, 26), (4, 1.6, 3), "gold.4"); hat.box((19, 12.4, 27), (2, 1, 1), "teal.4"); P["hat"] = (hat, (20, 20, 25), "head")
    b = P["body"][0]; robe = new().ball((20, 20, 3), (7.4, 5.6, 7), "purple.2", power=3, flat=1); robe.put(robe.g[2] > 7, None); robe.put((robe.a > 0) & (robe.g[2] < 2), "gold.2"); c, at = robe.crop(); b.paste(c, at); b.paint(19, 2, 2, 8, "purple.4"); b.paint(18, 9, 4, 1, "gold.3")
    P["hand_l"][0].box((26, 17, 10), (4, 4, 2), "purple.3"); P["hand_r"][0].box((10, 17, 10), (4, 4, 2), "purple.3")
    w = new(); hx = 12; w.box((hx - 1, 18, 0), (2, 2, 27), "bark.3"); w.box((hx - 1, 18, 8), (2, 2, 3), "gold.2"); w.ball((hx, 19, 32), (3.2, 3.2, 3.6), "magic.2"); [w.tube((hx, 19, 26), (hx + a, 19 + c, 31), .9, .9, "gold.2") for a, c in ((-4.3, 0), (4.3, 0), (0, 4.3), (0, -4.3))]; [w.box((hx + a - 1, 18 + c, 31), (2, 2, 4), "gold.3") for a, c in ((-4.5, 0), (4.5, 0), (0, 4.5), (0, -4.5))]
    P["weapon_r"] = (w, (12, 19, 8), "hand_r"); return {"parts": P, "cube": 1 / 16, "kind": "biped"}


def fox():
    P = base("orange", "blue", "leather", "black", "black", glove="orange"); h = P["head"][0]; h.put(h.a > 0, "orange.2"); x, y, z = h.g; h.put((h.a > 0) & (z < 17) & (y < 19), "white.4"); h.put((h.a > 0) & (z < 18) & (y < 19) & (np.abs(x - 20) < 2), "white.4")
    h.box((17, 10, 14), (6, 5, 3), "white.4"); h.box((18, 10, 17), (4, 5, 1), "orange.3"); h.box((19, 9, 16), (2, 1, 1), "black.0"); eyes(h, 18, "black.0", gap=8, white="yellow.4")
    for s in (-1, 1):
        for k in range(7): w = 5 - k * .7; h.box((20 + s * 5 - w / 2, 19, 25 + k), (w, 3, 1), "black.1" if k > 4 else "orange.2"); h.box((20 + s * 5 - w / 2 + 1, 18, 25 + k), (max(w - 2, 0), 1, 1), "pink.3") if k < 4 else None
        h.box((20 + s * 7.5 - 1.5, 18, 15), (3, 4, 4), "white.3")
    b = P["body"][0]; b.paint(17, 7, 6, 5, "white.4"); sc = new().ball((20, 19.5, 12.6), (6.2, 4.9, 1.8), "red.2", power=3.4).box((23, 24, 5), (3, 1, 8), "red.2").box((23, 24, 5), (3, 1, 1), "yellow.3"); P["scarf"] = (sc, (20, 20, 12), "body")
    t = new(); [t.ball((20, 25 + k * 1.05, 6 + 5 * np.sin(k / 9)), (1.7 + 2.6 * np.sin(min(k, 11) / 11 * 2.7),) * 3, "white.4" if k > 10 else "orange.2") for k in range(14)]; P["tail"] = (t, (20, 24, 6), "body")
    for n, hx in (("r", 12), ("l", 28)): w = new(); w.box((hx - 1, 18, 5), (2, 2, 5), "leather.1"); w.box((hx - 1, 16, 10), (2, 6, 1), "gold.3"); w.box((hx - 1, 17, 11), (1, 4, 10), "metal.3"); w.box((hx - 1, 17, 11), (1, 1, 10), "metal.4"); w.box((hx - 1, 18, 21), (1, 2, 2), "metal.4"); P["weapon_" + n] = (w, (hx, 19, 8), "hand_" + n)
    return {"parts": P, "cube": 1 / 16, "kind": "biped"}


def _feet(P, xs, ys, size, c, z=3, sole=None):
    for s, n in ((-1, "r"), (1, "l")):
        for y, m in zip(ys, ("_f", "_b")): w, d, h = size; P[f"foot_{n}{m}"] = (new().box((20 + s * xs - w / 2, y - d / 2, 0), (w, d, h), c).box((20 + s * xs - w / 2, y - d / 2, 0), (w, d, 1), sole or c), (20 + s * xs, y, z), None)


def boar():
    b = new(3).ball((20, 22, 11), (7.6, 10.5, 7.6), "bark.3", power=2.8); x, y, z = b.g; b.put((b.a > 0) & (z < 6), "bark.4"); [b.box((19, q, 17 + (q % 3 > 0)), (2, 2, 3), "black.1") for q in range(15, 31, 2)]; b.speckle("bark", .12)
    h = new().ball((20, 12, 12), (6.4, 6, 6), "bark.3", power=3.4); h.box((17, 3, 8), (6, 5, 5), "pink.2"); h.box((18, 2.4, 10), (1, 1, 2), "black.0"); h.box((21, 2.4, 10), (1, 1, 2), "black.0"); eyes(h, 13, "black.0", gap=6, brow="black.1", h=2)
    for s in (-1, 1): h.box((20 + s * 4 - 1, 5, 8), (2, 3, 3), "cloth.4"); h.box((20 + s * 4 - 1, 4, 9), (2, 2, 4), "white.3"); h.box((20 + s * 5 - 1.5, 11, 16), (3, 2, 5), "bark.1")
    h.box((19, 10, 17), (2, 6, 2), "black.1"); P = {"body": (b, (20, 22, 11), None), "head": (h, (20, 15, 12), "body")}; _feet(P, 4.5, (15, 29), (4, 5, 6), "bark.1", 6, "black.0")
    P["tail"] = (new().tube((20, 32, 13), (20, 35, 15), .9, .9, "pink.2").box((19, 34, 15), (2, 1, 3), "black.1"), (20, 32, 13), "body"); return {"parts": P, "cube": 1 / 16, "kind": "quad"}


def shroomling():
    b = new().ball((20, 20, 9), (5.4, 5, 7), "bark_pale.3", power=3, flat=3); eyes(b, 8, "black.0", gap=4, brow=None); b.paint(18, 6, 4, 1, "red.1"); b.paint(14, 6, 2, 1, "pink.4"); b.paint(24, 6, 2, 1, "pink.4")
    cap = new().ball((20, 20, 14), (11, 11, 9), "teal.2", power=2.3, flat=14); x, y, z = cap.g; cap.put((cap.a > 0) & (z < 15), "teal.1"); cap.put((cap.a > 0) & (z > 20), "teal.3"); cap.put((np.hypot(x - 20, y - 20) < 9) & (z > 13) & (z < 14), "bark_pale.4")
    for (a, k, side) in ((14, 17, "front"), (23, 19, "front"), (19, 16, "left"), (14, 18, "back"), (24, 16, "right"), (22, 16, "back")): cap.paint(a, k, 3, 2, "lamp.4", side)
    P = {"body": (b, (20, 20, 6), None), "head": (cap, (20, 20, 14), "body")}
    for s, n in ((-1, "r"), (1, "l")): P["hand_" + n] = (new().box((20 + s * 7.5 - 1.5, 17, 6), (3, 3, 3), "bark_pale.4"), (20 + s * 7.5, 18.5, 7.5), "body"); P["foot_" + n] = (new().box((20 + s * 3 - 1.5, 16, 0), (3, 6, 3), "bark_pale.1"), (20 + s * 3, 19, 3), None)
    return {"parts": P, "cube": 1 / 16, "kind": "biped"}


def golem():
    b = new(2).ball((20, 20, 21), (10, 7, 9), "rock.2", power=4.5); x, y, z = b.g; b.ball((20, 20, 11), (6, 5, 4), "rock.1", power=4); b.speckle("rock", .14); b.put((b.a > 0) & (z > 26) & (np.pad(b.a, ((0, 0), (0, 0), (0, 1)))[:, :, 1:] == 0), "moss.3"); b.ball((14, 21, 29), (4, 5, 2), "moss.3", only="empty"); b.box((18, 12.4, 19), (4, 1, 6), "magic.2"); b.box((17, 12.4, 21), (6, 1, 2), "magic.2")
    for a, k in ((13, 24), (24, 17), (26, 25)): b.paint(a, k, 1, 3, "rock.0")
    h = new(1).ball((20, 17, 32), (5.4, 5, 5), "rock.3", power=5); h.speckle("rock", .14); h.paint(16, 31, 3, 2, "magic.3"); h.paint(21, 31, 3, 2, "magic.3"); h.box((15, 11.4, 33), (10, 1.6, 2), "rock.1"); h.box((16, 13, 36.5), (8, 8, 1.5), "moss.2"); h.box((21, 16, 38), (1, 1, 3), "green.1"); h.box((20, 15, 41), (3, 3, 1), "pink.3"); h.box((21, 16, 42), (1, 1, 1), "yellow.4"); P = {"body": (b, (20, 20, 12), None), "head": (h, (20, 18, 28), "body")}
    for s, n in ((-1, "r"), (1, "l")):
        a = new(4 + s).ball((20 + s * 14, 18, 14), (4.8, 5.4, 7), "rock.2", power=4.5); a.speckle("rock", .14); a.box((20 + s * 14 - 5, 14, 17), (10, 8, 1), "rock.0", only="solid"); a.box((20 + s * 14 - 4, 14, 20), (8, 8, 1), "moss.2", only="empty"); P["hand_" + n] = (a, (20 + s * 13, 19, 20), "body"); f = new(6).box((20 + s * 5 - 3.5, 14, 0), (7, 10, 6), "rock.1"); P["foot_" + n] = (f.speckle("rock", .14), (20 + s * 5, 19, 6), None)
    return {"parts": P, "cube": 1 / 8, "kind": "heavy"}


def puffbird():
    b = new().ball((20, 20, 12), (8.6, 8.4, 8.4), "yellow.3", power=2.5); x, y, z = b.g; b.ball((20, 16.5, 9.5), (6, 5.4, 5.6), "white.4", only="solid"); eyes(b, 13, "black.0", gap=6); b.box((18, 9, 11), (4, 4, 2), "orange.3"); b.box((18, 9.4, 10), (4, 3, 1), "orange.1"); b.paint(13, 11, 2, 1, "pink.4"); b.paint(25, 11, 2, 1, "pink.4")
    for i, (a, k) in enumerate(((0, 4), (-1, 3), (1, 3), (0, 2))): b.box((19.5 + a - .5, 19 + i, 20), (1, 1, k), "orange.3")
    P = {"body": (b, (20, 20, 8), None)}
    for s, n in ((-1, "r"), (1, "l")): P["hand_" + n] = (new().ball((20 + s * 9, 21, 11.5), (1.7, 5, 4.4), "yellow.2", power=2.6).put((new().g[2] < 9) & (new().g[0] > 0), "yellow.1", only="solid"), (20 + s * 8, 20, 15), "body"); P["foot_" + n] = (new().box((20 + s * 3.5 - 2, 15, 0), (4, 6, 1), "orange.2").box((20 + s * 3.5 - .5, 19, 1), (1, 1, 4), "orange.1"), (20 + s * 3.5, 19, 4), None)
    t = new(); [t.box((17 + k % 2, 27 + k, 11 + k), (6 - 2 * (k % 2), 2, 2), "orange.3" if k > 1 else "yellow.2") for k in range(4)]; P["tail"] = (t, (20, 27, 11), "body"); return {"parts": P, "cube": 1 / 8, "kind": "biped"}


CHARACTERS = {"SK_Ranger": ranger, "SK_Smith": smith, "SK_Mage": mage, "SK_Fox": fox, "SK_Boar": boar, "SK_Shroomling": shroomling, "SK_Golem": golem, "SK_Puffbird": puffbird}
