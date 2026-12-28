"""Finished sample props for a voxel world: trees, plants, rocks, houses, village pieces, clouds.

  python example_models.py Exports [--detail]   or   blender -b --factory-startup --python example_models.py -- Exports
Copy a function and change it; keep the cube sizes on the ladder: 0.5 / 0.25 / 0.125 / 0.0625 m.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voxkit import Vox, save  # noqa: E402

BIG, MID, SMALL, FINE = .5, .25, .125, .0625


def tree(seed, ramp="leaf", bark="bark", h=15, spread=1.0):
    """Broad tree: a thick trunk, three to five flat crowns, light tops."""
    v = Vox((30, 30, 30), seed); r = v.rng; c = np.array([15.0, 15.0]); top = h * .62
    v.tube((15, 15, 0), (15, 15, top), 1.9, 1.35, bark)
    for a in range(4): v.tube((15, 15, 1), (15 + 3 * np.cos(a * 1.57 + .4), 15 + 3 * np.sin(a * 1.57 + .4), -.5), 1.1, .8, bark + ".1")
    n = r.integers(4, 6); a0 = r.random() * 6.28; crowns = [(c[0], c[1], h - 1.5, 6.2 * spread)]
    for i in range(n):
        a = a0 + i * 6.283 / n + r.uniform(-.25, .25); d = r.uniform(5, 6.6) * spread; crowns.append((c[0] + d * np.cos(a), c[1] + d * np.sin(a), top + r.uniform(0, 2.4), r.uniform(4.2, 5.4) * spread))
    for x, y, z, q in crowns[1:]: v.tube((15, 15, top - 3), (x, y, z), 1.0, .7, bark + ".1")
    for x, y, z, q in sorted(crowns, key=lambda k: k[2]): v.leaves((x, y, z), (q, q, q * .58), ramp)
    return v


def pine(seed, h=24, snow=False, ramp="pine"):
    """Stacked skirts, each wider at the bottom; every other cube of the rim hangs one lower."""
    v = Vox((19, 19, h + 3), seed); x, y, z = v.g; v.tube((9.5, 9.5, 0), (9.5, 9.5, h * .5), 1.3, .9, "bark.1")
    d = np.hypot(x - 9.5, y - 9.5); a = np.arctan2(y - 9.5, x - 9.5); n = max(4, h // 4)
    for i in range(n):
        t = i / n; lo = 3 + (h - 4) * t; tall = (h - 2) / n * 1.45; R = 8.6 * (1 - t) ** .8 + 1
        wave = .8 * np.sin(a * (7 + i % 3) + i * 2)
        for k in range(int(np.ceil(tall))):
            rr = R * (1 - k / tall) + (wave if k < 2 else 0); lay = (z > lo + k) & (z < lo + k + 1)
            v.put(lay & (d <= np.maximum(rr, .8)), "snow." + str(min(4, 2 + k)) if snow and k > 0 else f"{ramp}.{min(4, k + (1 if t > .5 else 0))}")
    v.put((d < .8) & (z > h - 4) & (z < h + 2), "snow.4" if snow else ramp + ".4"); return v


def palm(seed, h=22):
    v = Vox((44, 44, 34), seed); r = v.rng; p = np.array([19.0, 22, 0]); s = r.uniform(.15, .3)
    for i in range(h):
        q = np.array([19 + s * i * i / h * 1.6, 22.0, i]); v.box((np.floor(q[0]) - 1, 21, i), (3 if i % 4 else 4, 3, 1), "bark_pale." + ("1" if i % 4 == 0 else "2")); p = q
    for a in np.arange(8) * .785 + .2:
        for t in np.linspace(0, 1, 40):
            x, y = p[0] + np.cos(a) * t * 15, p[1] + np.sin(a) * t * 15; z = p[2] + 2 + 3.2 * np.sin(t * 2.2) - 9 * t ** 3; w = 1 + 1.8 * np.sin(t * 3.0)
            v.ball((x, y, z), (w, w, .8), f"leaf_lime.{3 if t < .5 else 2 if t < .8 else 1}")
    v.ball((p[0], p[1], p[2] + .6), (2.2, 2.2, 1.6), "orange.2", only="empty"); return v


def cactus(seed):
    v = Vox((20, 12, 22), seed)
    v.ball((10, 6, 9), (2.6, 2.6, 10.5), "moss.3", power=3, flat=0)
    for x, z0, z1 in ((4, 8, 15), (16, 5, 12)): v.tube((10, 6, z0), (x, 6, z0), 1.5, 1.5, "moss.3"); v.tube((x, 6, z0), (x, 6, z1), 1.5, 1.4, "moss.3")
    x = v.g[0]; v.put((np.floor(x) % 3 == 1) & (v.a > 0), "moss.1"); v.ball((10, 6, 20), (1.6, 1.6, 1.2), "pink.3"); return v


def bush(seed, ramp="leaf"):
    v = Vox((16, 16, 10), seed)
    for x, y, q in ((6, 7, 4.4), (10, 8.5, 4), (8, 5.5, 3.4)): v.leaves((x, y, 3), (q, q, q * .95), ramp)
    if seed % 2:
        for x, y, z in np.argwhere((v.a > 0) & ~np.roll(v.a > 0, -1, 2))[:: 9]: v.a[x, y, z] = 1 + 0; v.put((np.abs(v.g[0] - x - .5) < .1) & (np.abs(v.g[1] - y - .5) < .1) & (np.abs(v.g[2] - z - .5) < .1), "red.3")
    return v


def flower(seed, petal="blue", eye="yellow"):
    """A small patch; petals are flat crosses, big enough to read at 20 m."""
    v = Vox((18, 18, 11), seed); r = v.rng
    for x, y in ((4, 4), (12, 5), (7, 12), (14, 13)):
        h = r.integers(4, 8); v.box((x, y, 0), (1, 1, h), "green.1"); v.box((x + 1, y, h // 2), (1, 1, 1), "green.2")
        v.box((x - 1, y, h), (3, 1, 1), petal + ".3"); v.box((x, y - 1, h), (1, 3, 1), petal + ".3"); v.box((x, y, h), (1, 1, 2), eye + ".3")
    return v


def tuft(seed, ramp="grass"):
    v = Vox((12, 12, 9), seed); r = v.rng
    for i in range(13):
        x, y = np.clip(r.normal(6, 2.1, 2), 0, 11).astype(int); h = r.integers(2, 8)
        for z in range(h): v.a[x, y, z] = 0; v.box((x, y, z), (1, 1, 1), f"{ramp}.{min(4, 1 + z * 4 // h)}")
    return v


def mushroom(seed, ramp="red", big=False):
    v = Vox((14, 14, 14), seed); v.tube((7, 7, 0), (7, 7, 7), 1.9, 1.4, "bark_pale.3"); v.ball((7, 7, 6), (6, 6, 5.5), ramp + ".2", flat=6)
    v.ball((7, 7, 9), (4.6, 4.6, 3), ramp + ".3", only="solid", flat=9)
    for x, z in ((3, 8), (9, 9)): v.paint(x, z, 2, 1, "white.4"); v.paint(x - 1, z, 2, 1, "white.4", "back"); v.paint(x, z - 1, 1, 2, "white.4", "left"); v.paint(x, z - 1, 2, 1, "white.4", "right")
    return v


def rock(seed, ramp="rock", size=(8, 7, 7), top=None):
    """Blocky boulder: a few big flat slabs, never a round ball."""
    v = Vox((24, 24, 16), seed); r = v.rng
    for i in range(5):
        s = np.array(size) * r.uniform((.45, .45, .7), (.85, .85, 1.5)); c = np.array([12, 12, 0]) + np.array([*r.uniform(-.35, .35, 2) * np.array(size[:2]), 0]); v.ball(c, s, f"{ramp}.{r.integers(1, 4)}", power=6, flat=0)
    if top: v.put((v.a > 0) & (np.pad(v.a, ((0, 0), (0, 0), (0, 1)))[:, :, 1:] == 0) & (v.g[2] > 3), top)
    return v


def house(w=26, d=34, h=13, roof="roof_red", wall="plaster", seed=0, chimney=True):
    """Timber-frame house, 0.25 m cubes, hollow, with a real door opening (5 x 10 cubes). The gable faces -y."""
    o = 5; W, D = w + 2 * o, d + 2 * o; rh = w // 2 + 4; v = Vox((W, D, h + rh + 10), seed); x, y, z = v.g; X0, Y0 = o, o
    v.box((X0 - 1, Y0 - 1, 0), (w + 2, d + 2, 2), "cobble.1").speckle("cobble", .3); v.box((X0, Y0, 2), (w, d, h), wall + ".3")
    apex = W / 2; slope = np.abs(x - apex)
    v.put((y > Y0) & (y < Y0 + d) & (z > 2 + h) & (z < 2 + h + (w / 2 - slope) * 1.15) & (slope < w / 2), wall + ".3")
    for q in (X0, X0 + w - 2): v.box((q, Y0, 2), (2, d, h), "timber.2")                                        # posts and beams
    for q in (Y0, Y0 + d - 2): v.box((X0, q, 2), (2, 2, h), "timber.2"); v.box((X0 + w - 2, q, 2), (2, 2, h), "timber.2")
    v.box((X0, Y0 + 2, 2), (1, d - 4, h), wall + ".3"); v.box((X0 + w - 1, Y0 + 2, 2), (1, d - 4, h), wall + ".3")
    v.box((X0 + 1, Y0 + 1, 2), (w - 2, d - 2, h), None)
    v.box((X0, Y0, 2 + h - 1), (w, d, 1), "timber.2"); v.box((X0 + 1, Y0 + 1, 2 + h - 1), (w - 2, d - 2, 1), "plank.1")
    n = max(2, round(d / 11))
    for i in range(1, n): v.box((X0, Y0 + d * i // n - 1, 2), (1, 2, h), "timber.2"); v.box((X0 + w - 1, Y0 + d * i // n - 1, 2), (1, 2, h), "timber.2")
    v.box((W // 2 - 1, Y0, 2 + h), (2, 1, rh - 4), "timber.2"); v.box((W // 2 - 1, Y0 + d - 1, 2 + h), (2, 1, rh - 4), "timber.2"); v.box((X0 + 3, Y0, 2 + h + 5), (w - 6, 1, 1), "timber.2", only="solid")
    v.box((X0 + 1, Y0 + 1, 1), (w - 2, d - 2, 1), "plank.2"); v.put((np.floor(y) % 3 == 0) & (z > 1) & (z < 2) & (v.a > 0) & (x > X0 + 1) & (x < X0 + w - 1) & (y > Y0 + 1) & (y < Y0 + d - 1), "plank.1")

    def window(at, side):                                                                                     # 4 wide, 5 high, frame, cross bar, sill
        q, k = at
        def b(i, zz, ww, hh, c, dep=0, t=1):
            if side in "fb": v.box((q + i, (Y0 - dep) if side == "f" else (Y0 + d - 1 + dep), zz), (ww, t, hh), c)
            else: v.box(((X0 - dep) if side == "l" else (X0 + w - 1 + dep), q + i, zz), (t, ww, hh), c)
        b(-1, k - 1, 6, 7, "timber.3"); b(0, k, 4, 5, "window.2"); b(0, k + 2, 4, 1, "timber.3"); b(-1, k - 1, 6, 1, "plank.3", 1)
        if side != "b": b(-1, k - 2, 6, 1, "wood.2", 1); b(-1, k - 1, 6, 1, "leaf.3", 1); [b(j, k, 1, 1, c, 1) for j, c in ((-1, "red.3"), (1, "yellow.3"), (3, "pink.3"))]
    for i in range(n):
        q = Y0 + round(d * (i + .5) / n) - 2; window((q, 6), "l"); window((q, 6), "r")
    window((X0 + w - 9, 6), "f"); window((W // 2 - 2, 2 + h + 1 + 1), "f") if w > 20 else None; window((W // 2 - 2, 6), "b")
    dx = X0 + 5; v.box((dx - 1, Y0, 2), (7, 1, 11), "timber.1"); v.box((dx, Y0 - 1, 2), (5, 3, 10), None); v.box((dx - 1, Y0 - 1, 12), (7, 1, 1), "timber.3")
    v.box((dx + 5, Y0 - 5, 2), (1, 5, 10), "wood.2"); v.box((dx + 5, Y0 - 5, 4), (1, 4, 1), "metal.1"); v.box((dx + 5, Y0 - 5, 9), (1, 4, 1), "metal.1"); v.box((dx - 1, Y0 - 3, 0), (7, 2, 1), "cobble.3")
    for i in range(w // 2 + o + 1):                                                                           # steep stepped roof, rows alternate shade
        t = i * 1.15; zz = 2 + h + round(t) - 3 + 0; c = f"{roof}.{(2, 3, 2, 1)[i % 4]}"
        for q in (X0 - o + i, X0 + w + o - 1 - i): v.box((q, Y0 - 3, zz - 1), (1, d + 6, 3), c); v.box((q, Y0 - 4, zz - 1), (1, 1, 3), "timber.3"); v.box((q, Y0 + d + 3, zz - 1), (1, 1, 3), "timber.3")
    zz = 2 + h + round((w // 2 + o) * 1.15) - 2; v.box((W // 2 - 1, Y0 - 4, zz), (2, d + 8, 1), "timber.2")
    if chimney: v.box((X0 + w - 8, Y0 + d - 10, 2 + h), (4, 4, rh + 4), "brick.2").speckle("brick", .35); v.box((X0 + w - 9, Y0 + d - 11, 5 + h + rh), (6, 6, 1), "cobble.2"); v.box((X0 + w - 7, Y0 + d - 9, 5 + h + rh), (2, 2, 1), "black.1")
    return v


def tower(r=11, h=64, roof="roof_blue", seed=0):
    """Round stone tower with battlements and a pointed roof: the landmark you steer by."""
    n = r * 2 + 16; v = Vox((n, n, h + 34), seed); x, y, z = v.g; c = n / 2; d = np.hypot(x - c, y - c)
    v.put((d < r) & (z < h) & (d > r - 2), "rock.3"); v.put((d < r + 1.2) & (z < 4), "rock.1"); v.put((d <= r - 2) & (z < 1), "cobble.2"); v.speckle("rock", .16)
    for k in (22, 42): v.put((d < r + 1) & (d > r - 2) & (z > k) & (z < k + 1), "rock.1")
    v.put((d < r + 3) & (z > h - 3) & (z < h), "rock.2"); a = np.arctan2(y - c, x - c)
    v.put((d < r + 3) & (d > r + 1) & (z > h) & (z < h + 3) & (np.floor(a / 6.2832 * 24) % 2 == 0), "rock.3")
    v.put((d < r - 1) & (z > h) & (z < h + 8), "plaster.3"); v.put((d < r - 1) & (z > h) & (z < h + 8) & (np.floor(a / 6.2832 * 8 + .06) != np.floor(a / 6.2832 * 8 - .06)), "timber.2")
    k = np.floor(z - h - 7); v.put((k >= 0) & (d < (r + 2) * (1 - np.clip(k, 0, 25) / 25) ** 1.15), f"{roof}.2")
    for s in (1, 3): v.put((v.a >= 0) & (k >= 0) & (np.floor(k) % 4 == s) & (d < (r + 2) * (1 - np.clip(k, 0, 24.9) / 25) ** 1.15), f"{roof}.{s}")
    v.box((c - .5, c - .5, h + 30), (1, 1, 4), "gold.3"); m = int(c)
    v.box((m - 3, 0, 1), (6, m, 10), None, only="solid"); v.put((d < r + .5) & (d > r - 2.6) & (y < c) & (z < 13) & (z > 1) & (np.abs(x - c) < 5) & ~((np.abs(x - c) < 3) & (z < 11)), "rock.1")
    for zz in (28, 48):
        for side in ("front", "back", "left", "right"): v.paint(m - 1, zz, 2, 5, "window.2", side); v.paint(m - 2, zz - 1, 4, 1, "rock.1", side); v.paint(m - 2, zz + 5, 4, 1, "rock.1", side)
    return v


def well():
    v = Vox((16, 16, 24)); x, y, z = v.g; d = np.maximum(np.abs(x - 8), np.abs(y - 8)); v.put((d < 5) & (z < 5), "rock.3").speckle("rock", .4); v.put((d < 3) & (z > 1), None); v.put((d < 3) & (z < 3), "water.3"); v.put((d < 5.5) & (d > 3) & (z > 4) & (z < 5), "rock.4")
    v.box((3, 7, 5), (1, 2, 11), "wood.1"); v.box((12, 7, 5), (1, 2, 11), "wood.1"); v.box((3, 7.4, 12), (10, 1, 1), "wood.3"); v.box((8, 7.4, 9), (.9, .9, 3), "cloth.3"); v.box((7, 7, 7), (2, 2, 2), "metal.2")
    for i in range(7): v.box((1, 2 + i, 14 + i), (14, 1, 2), f"roof_red.{2 + i % 2}"); v.box((1, 13 - i, 14 + i), (14, 1, 2), f"roof_red.{2 + i % 2}")
    v.box((1, 7, 21), (14, 2, 1), "timber.2"); v.box((3, 7, 16), (1, 2, 5), "wood.1"); v.box((12, 7, 16), (1, 2, 5), "wood.1"); return v


def stall(ramp="red", goods=("red", "leaf_lime", "orange")):
    v = Vox((28, 20, 26))
    for x in (2, 24):
        for y in (3, 15): v.box((x, y, 0), (2, 2, 18 if y > 9 else 15), "wood.1")
    v.box((2, 4, 6), (24, 8, 1), "plank.3"); v.box((2, 3, 1), (24, 1, 6), "wood.2"); v.put((np.floor(v.g[0]) % 4 == 1) & (v.a > 0) & (v.g[1] < 4) & (v.g[2] > 1) & (v.g[2] < 6), "wood.1")
    for i, g in enumerate(goods):
        x = 3 + i * 8; v.box((x, 5, 7), (6, 6, 2), "wood.3"); v.box((x + 1, 6, 8), (4, 4, 1), g + ".1")
        for k, (a, b) in enumerate(((1, 1), (3, 1), (2, 3), (4, 3), (1, 4))): v.box((x + a, 5 + b, 9), (1, 1, 1), f"{g}.{3 + k % 2}")
    for y in range(20): zz = 16 + round((y - 0) * .22); [v.box((x, y, zz - 1), (4, 1, 2), f"{ramp}.3" if (x // 4) % 2 else "white.3") for x in range(0, 28, 4)]
    for x in range(0, 28, 4): v.box((x + (0 if (x // 4) % 2 else 0), 0, 14), (4, 1, 2), f"{ramp}.2" if (x // 4) % 2 else "white.2")
    v.box((2, 15, 17), (2, 2, 3), "wood.1", only="empty"); v.box((24, 15, 17), (2, 2, 3), "wood.1", only="empty"); return v


def lamp():
    v = Vox((14, 10, 34)); v.box((3, 3, 0), (4, 4, 2), "rock.1"); v.box((4, 4, 2), (2, 2, 28), "timber.3"); v.box((4, 4, 28), (8, 2, 1), "timber.3"); v.box((6, 4, 26), (1, 2, 2), "timber.2")
    v.box((9, 4, 27), (2, 2, 1), "metal.0"); v.box((8, 3, 26), (4, 4, 1), "metal.1"); v.box((8, 3, 22), (4, 4, 4), "lamp.2"); [v.box((x, y, 22), (1, 1, 4), "metal.0") for x in (8, 11) for y in (3, 6)]; v.box((8, 3, 21), (4, 4, 1), "metal.1"); return v


def fence():
    v = Vox((16, 4, 11)); [v.box((x, 1, 0), (2, 2, 10), "wood.2") for x in (1, 9)]; [v.box((x, 1, 10), (2, 2, 1), "wood.3") for x in (1, 9)]; v.box((0, 0, 3), (16, 1, 2), "wood.3"); v.box((0, 0, 7), (16, 1, 2), "wood.3"); return v


def barrel():
    v = Vox((14, 14, 16)); x, y, z = v.g; d = np.hypot(x - 7, y - 7); r = 5.6 + 1.0 * np.sin(np.clip(z / 16, 0, 1) * 3.14); v.put(d < r, "wood.2"); a = np.arctan2(y - 7, x - 7); v.put((v.a > 0) & (np.floor(a * 2.6) % 2 == 0), "wood.3")
    for k in (3, 12): v.put((d < r + .8) & (z > k) & (z < k + 1), "metal.1")
    v.put((d < 4.6) & (z > 15), "wood.1"); return v


def crate():
    v = Vox((14, 14, 14)); v.box((0, 0, 0), (14, 14, 14), "wood.1"); x, y, z = v.g; m = np.floor
    v.put((v.a > 0) & (((m(z) % 4) != 3)), "wood.3"); e = lambda q: (q < 2) | (q > 12); n = e(x).astype(int) + e(y) + e(z); v.put((n >= 2) & (v.a > 0), "wood.2"); return v


def chest():
    v = Vox((18, 13, 15)); v.box((1, 1, 0), (16, 11, 8), "wood.2"); y, z = v.g[1], v.g[2]; v.put((v.g[0] > 1) & (v.g[0] < 17) & (z > 8) & (((y - 6.5) / 5.6) ** 2 + ((z - 8) / 5.5) ** 2 < 1), "wood.3")
    for x in (1, 8, 15): v.put((v.g[0] > x) & (v.g[0] < x + 2) & (v.a > 0), "gold.2")
    v.box((0, 0, 7), (18, 13, 1), "gold.1", only="solid"); v.box((7, 0, 5), (4, 1, 4), "gold.4"); v.box((8, 0, 6), (2, 1, 1), "black.0"); return v


def signpost():
    v = Vox((22, 5, 24)); v.box((10, 2, 0), (2, 2, 22), "wood.1"); v.box((4, 1, 15), (15, 1, 4), "plank.3"); v.box((19, 1, 16), (1, 1, 2), "plank.3"); v.box((2, 1, 9), (14, 1, 4), "plank.2"); v.box((1, 1, 10), (1, 1, 2), "plank.2")
    for x, z in ((6, 16), (9, 17), (12, 16), (15, 17), (5, 10), (8, 11), (12, 10)): v.box((x, 1, z), (2, 1, 1), "timber.1")
    return v


def campfire():
    v = Vox((18, 18, 12)); x, y, z = v.g; a = np.arctan2(y - 9, x - 9); d = np.hypot(x - 9, y - 9); v.put((d < 8) & (d > 5.6) & (z < 2) & (np.floor(a * 2.6) % 3 != 0), "rock.2"); v.put((d < 5.6) & (z < 1), "black.1")
    v.tube((4, 5, 1), (13, 12, 3), 1.1, 1, "bark.2"); v.tube((13, 5, 1), (5, 13, 3), 1.1, 1, "bark.3"); v.ball((9, 9, 3), (3, 3, 4), "lava.3", flat=2); v.ball((9, 9, 5), (1.8, 1.8, 5), "lamp.3", flat=3); return v


def bridge(n=40):
    v = Vox((14, n, 14)); x, y, z = v.g; arch = np.floor(4.5 * np.sin(np.clip(y / n, 0, 1) * 3.1416))
    v.put((z > arch) & (z < arch + 2) & (x > 1) & (x < 13), "plank.2"); v.put((z > arch + 1) & (z < arch + 2) & (np.floor(y) % 2 == 0) & (x > 1) & (x < 13), "plank.3")
    for q in (0, 13): v.box((q, 0, 0), (1, n, 14), None); v.put((x > q) & (x < q + 1) & (z > arch) & (z < arch + 2), "wood.1"); v.put((x > q) & (x < q + 1) & (z > arch + 5) & (z < arch + 6), "wood.3"); v.put((x > q) & (x < q + 1) & (z > arch) & (z < arch + 6) & (np.floor(y) % 6 < 1), "wood.2")
    return v


def cloud(seed):
    v = Vox((44, 26, 14), seed); r = v.rng
    for i in range(9): q = r.uniform(4, 8) * (1 - abs(i - 4) / 7); v.ball((6 + i * 4, 13 + r.uniform(-4, 4), 3), (q + 2, q + 1.5, q), "white.4", flat=2)
    z = v.g[2]
    for k, s in ((2, "snow.1"), (3, "snow.2"), (4, "white.3")): v.put((v.a > 0) & (z > k) & (z < k + 1), s)
    return v


def grass(seed, ramp="grass"):
    """A clump of thin blades, dark at the foot like the ground and light at the tip. Thousands of them make a lawn."""
    v = Vox((12, 12, 8), seed); r = v.rng
    for x, y in r.permutation([(i, j) for i in range(0, 12, 2) for j in range(0, 12, 2)])[:17]:
        h = int(r.integers(2, 7)); x, y = x + r.integers(2), y + r.integers(2)
        for z in range(h): v.box((x, y, z), (1, 1, 1), f"{ramp}.{min(4, 1 + round(z * 3 / 5))}")
    return v


def detailed(m):
    """The same models for the detailed look: plants and stones in cubes half the size with a loose surface, plus grass."""
    o = {}
    for n, (v, cube, *opt) in m.items():
        opt = dict(opt[0]) if opt else {}
        if any(k in n for k in ("Oak", "Tree", "Pine", "Bush", "Rock", "Palm")):
            v, cube = v.refine(), cube / 2
            if isinstance(opt.get("pivot"), tuple): opt["pivot"] = tuple(q * 2 + 1 for q in opt["pivot"])
            if isinstance(opt.get("collision"), list): opt["collision"] = [(tuple(q * 2 + 1 for q in a), tuple(q * 2 for q in b)) for a, b in opt["collision"]]
        o[n] = (v, cube, opt)
    for n, ramp in (("Green", "grass"), ("Lime", "leaf_lime"), ("Dry", "grass_dry")):
        for i in range(3): o[f"SM_Grass_{n}{'ABC'[i]}"] = (grass(i + 1, ramp), FINE, {"collision": "none", "pivot": (6, 6, 0)})
    o["SM_Cube"] = (Vox((1, 1, 1)).box((0, 0, 0), (1, 1, 1), "white.4"), FINE, {"collision": "none", "pivot": (.5, .5, .5)})
    return o


def models():
    trunk = lambda n, h, w=4: {"pivot": (n / 2, n / 2, 0), "collision": [((n / 2 - w / 2, n / 2 - w / 2, 0), (w, w, h))]}; no = {"collision": "none"}; solid = {"collision": "mesh"}; m = {}
    for i, s in enumerate((3, 8, 21)): m[f"SM_Oak_{'ABC'[i]}"] = (tree(s, h=(18, 21, 15)[i], spread=(1, 1.1, .9)[i]), BIG, trunk(30, 9))
    for n, s, r in (("Red", 5, "leaf_red"), ("Gold", 11, "leaf_gold"), ("Pink", 14, "leaf_pink"), ("Lime", 17, "leaf_lime")): m[f"SM_Tree_{n}"] = (tree(s, r, h=17), BIG, trunk(30, 9))
    for n, s, h, w in (("A", 1, 24, False), ("B", 2, 30, False), ("C", 3, 18, False), ("SnowA", 4, 26, True), ("SnowB", 5, 19, True)): m[f"SM_Pine_{n}"] = (pine(s, h, w), BIG, trunk(19, 10, 3))
    m["SM_Palm_A"], m["SM_Palm_B"] = [(palm(s, h), MID, {"pivot": (20.5, 22.5, 0), "collision": [((19, 21, 0), (3, 3, 14))]}) for s, h in ((1, 22), (6, 18))]
    m["SM_Cactus"] = (cactus(1), MID); m["SM_Bush_A"], m["SM_Bush_B"], m["SM_Bush_Gold"] = (bush(2), MID, no), (bush(5), MID, no), (bush(4, "leaf_gold"), MID, no)
    for n, p, e in (("Blue", "blue", "yellow"), ("Pink", "pink", "red"), ("White", "white", "yellow"), ("Red", "red", "black")): m[f"SM_Flower_{n}"] = (flower(len(n), p, e), SMALL, no)
    m["SM_Tuft_A"], m["SM_Tuft_B"], m["SM_Tuft_Dry"] = (tuft(1), SMALL, no), (tuft(2, "leaf_lime"), SMALL, no), (tuft(3, "grass_dry"), SMALL, no)
    m["SM_Mushroom_Red"], m["SM_Mushroom_Teal"] = (mushroom(1), SMALL, no), (mushroom(2, "teal"), SMALL, no)
    m["SM_Rock_A"], m["SM_Rock_B"], m["SM_Rock_Moss"], m["SM_Rock_Red"], m["SM_Rock_Snow"] = (rock(1), MID, solid), (rock(2, size=(6, 8, 9)), MID, solid), (rock(3, top="moss.3"), MID, solid), (rock(4, "cliff", (8, 8, 8)), MID, solid), (rock(5, top="snow.4"), MID, solid)
    m["SM_House_A"] = (house(), MID, solid); m["SM_House_B"] = (house(20, 24, 13, "roof_blue", seed=1), MID, solid); m["SM_House_C"] = (house(24, 28, 13, "roof_straw", "plaster", 2), MID, solid); m["SM_House_Snow"] = (house(22, 28, 13, "snow", "wood", 3), MID, solid)
    m["SM_Tower"] = (tower(), MID, solid); m["SM_Well"] = (well(), MID, solid); m["SM_Bridge"] = (bridge(), MID, solid)
    m["SM_Stall_Red"], m["SM_Stall_Blue"] = (stall(), SMALL, solid), (stall("blue", ("yellow", "purple", "leaf_red")), SMALL, solid)
    m["SM_Lamp"] = (lamp(), SMALL, {"pivot": (5, 5, 0), "collision": [((4, 4, 0), (2, 2, 30))]}); m["SM_Fence"] = (fence(), SMALL); m["SM_Signpost"] = (signpost(), SMALL)
    m["SM_Barrel"], m["SM_Crate"], m["SM_Chest"], m["SM_Campfire"] = (barrel(), FINE), (crate(), FINE), (chest(), FINE), (campfire(), SMALL, no)
    for i in range(3): m[f"SM_Cloud_{'ABC'[i]}"] = (cloud(i + 1), 4.0, no)
    return m


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    more = "--detail" in args; args = [a for a in args if a != "--detail"]; M = detailed(models()) if more else models()          # --detail: into a folder of its own
    for n, r in save(M, args[0] if args else "Exports").items():
        print(f"{n:18} {r['size_m']} m  {r['cubes']:6} cubes {r['triangles']:6} tris" + (f"   {r['floating_cubes']} cubes float" if r["floating_cubes"] else ""))
