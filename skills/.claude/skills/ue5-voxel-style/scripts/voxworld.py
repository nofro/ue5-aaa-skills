"""Generate a voxel landscape: terraced hills, cliffs, sea, paths, a village, plants, far hills. Writes chunk meshes and placements.json.

  python voxworld.py Exports/Meadow --biome meadow --seed 7 --size 320        (or through blender -b --python)
Then ue_voxel.py builds the level. Same settings give the same world. Biomes are plain tables below: copy one and change it.
The near ground uses 0.5 m blocks with collision; out to --far it uses 2 m blocks, which look the same size from there.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voxkit import col, glb, lattice, mesh, pictures  # noqa: E402

B, F, TILE, TILE_FAR = .5, 2.0, 64, 512.0              # near and far block size, tile sizes, in metres
BIOMES = {
    # top: ground colour; side: cliffs; hills, mesa: heights in m; trees and plants: model -> share; per_ha: how many on 100 x 100 m
    "meadow": dict(grass="Green", top="grass", side="cliff", beach="sand", path="path", hills=15, mesa=13, trees={"SM_Oak_A": 4, "SM_Oak_B": 3, "SM_Oak_C": 3, "SM_Tree_Lime": 2, "SM_Pine_A": 1.5, "SM_Tree_Pink": .5}, trees_per_ha=75,
                   plants={"SM_Tuft_A": 9, "SM_Tuft_B": 6, "SM_Flower_Blue": 2, "SM_Flower_White": 2, "SM_Flower_Red": 1, "SM_Flower_Pink": 1, "SM_Bush_A": 2, "SM_Bush_B": 1}, plants_per_ha=420, rocks=["SM_Rock_A", "SM_Rock_Moss", "SM_Rock_B"], houses=["SM_House_A", "SM_House_B", "SM_House_C"]),
    "autumn": dict(grass="Dry", top="grass_dry", side="rock", beach="path", path="dirt", hills=20, mesa=11, trees={"SM_Tree_Red": 4, "SM_Tree_Gold": 4, "SM_Pine_B": 3, "SM_Pine_A": 2, "SM_Oak_C": .6}, trees_per_ha=120,
                   plants={"SM_Tuft_Dry": 9, "SM_Bush_Gold": 2, "SM_Mushroom_Red": 1.2, "SM_Mushroom_Teal": .6, "SM_Flower_Red": 1}, plants_per_ha=360, rocks=["SM_Rock_A", "SM_Rock_Moss", "SM_Rock_B"], houses=["SM_House_C", "SM_House_A", "SM_House_B"]),
    "canyon": dict(top="sand", side="cliff", beach="sand", path="path", hills=12, mesa=27, trees={"SM_Palm_A": 2, "SM_Palm_B": 2, "SM_Cactus": 5}, trees_per_ha=22,
                   plants={"SM_Tuft_Dry": 6, "SM_Bush_Gold": 1, "SM_Flower_Pink": .6}, plants_per_ha=70, rocks=["SM_Rock_Red"], houses=["SM_House_C", "SM_House_A"]),
    "snow": dict(top="snow", side="rock", beach="ice", path="path", hills=24, mesa=16, trees={"SM_Pine_SnowA": 5, "SM_Pine_SnowB": 5, "SM_Pine_C": 1}, trees_per_ha=95,
                 plants={"SM_Rock_Snow": 1}, plants_per_ha=6, rocks=["SM_Rock_Snow"], houses=["SM_House_Snow"]),
}


SIDE, DOWN = np.array([s * k * .003 for k in range(2, 11) for s in (1, -1)]), -np.arange(2, 20) * .003            # shifts to choose from, metres


def footprint(m):
    """Half width in metres of what touches the ground. Everything placed sinks to the lowest block under this square."""
    return next((r for k, r in (("Oak", 1.8), ("Tree", 1.8), ("Pine", .8), ("Palm", .65), ("Cactus", .5), ("Bush", 1.6), ("Rock", 2.3), ("Flower", .7), ("Tuft", .6), ("Mushroom", .3)) if k in m), 0)


class Land:
    """Heights as a function of x, y in metres, so near and far ground agree."""
    def __init__(s, biome, seed, village=True, sea=True):
        s.b, s.seed, s.sea, s.village = biome, seed, sea, village; s.paths = []; s.flat = []; s.level = 0.0
        if village:
            s.level = B * round(float(max(s.raw(np.zeros(1), np.zeros(1))[0], 3.0)) / B); s.flat = [(0, 0, 34, 62, s.level)]

    def noise(s, x, y, wave, k):
        x, y = x / wave, y / wave; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - i, y - j
        def g(a, b):
            h = (a * 374761393 + b * 668265263 + (s.seed * 31 + k) * 1442695041) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; t = ((h ^ (h >> 16)) & 0xffff) / 65536 * 6.28318
            return np.cos(t) * (x - a) + np.sin(t) * (y - b)
        u, v = (q * q * q * (q * (q * 6 - 15) + 10) for q in (fx, fy)); a = g(i, j) * (1 - u) + g(i + 1, j) * u; c = g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u
        return (a * (1 - v) + c * v) * 1.5                                                 # about -1 .. 1

    def raw(s, x, y):
        n = s.noise; b = s.b; wx, wy = x + 22 * n(x, y, 90, 1), y + 22 * n(x, y, 90, 2); far = np.clip((np.hypot(x, y) - 150) / 500, 0, 1)
        h = 7 + b["hills"] * (n(wx, wy, 170, 3) + .35 * n(wx, wy, 60, 4) + .1 * n(wx, wy, 24, 5)) + far * (30 + 45 * n(x, y, 300, 6))
        m = np.clip((n(wx, wy, 120, 7) - .12) / .10, 0, 1); m2 = np.clip((n(wx, wy, 85, 8) - .3) / .08, 0, 1); h = h + (b["mesa"] * .62 * m * m * (3 - 2 * m) + b["mesa"] * .38 * m * m2)
        if s.sea: d = (-(x * .55 + y * .84) - 88 + 26 * n(x, y, 110, 9)); h = h * (1 - np.clip(d / 34, 0, 1)) - 5 * np.clip(d / 40, 0, 1)
        return h

    def height(s, x, y):
        h = s.raw(x, y)
        for cx, cy, r0, r1, lv in s.flat: t = np.clip((np.hypot(x - cx, y - cy) - r0) / (r1 - r0), 0, 1); t = t * t * (3 - 2 * t); h = lv * (1 - t) + h * t
        for P, H, w in s.paths:
            d, k = s.near(P, x, y); t = np.clip((d - w) / 7, 0, 1); t = t * t * (3 - 2 * t); hp = np.interp(k, np.arange(len(H)), H); h = hp * (1 - t) + h * t
        for cx, cy, r0, r1, lv in s.flat: t = np.clip((np.hypot(x - cx, y - cy) - r0 + 4) / 4, 0, 1); h = lv * (1 - t) + h * t   # squares and building sites stay level
        return h

    def top(s, x, y):
        """Ground level in metres of the block that holds x, y: what a placed thing stands on."""
        x, y = np.atleast_1d(x), np.atleast_1d(y); return blocks(s.height((np.floor(x / B) + .5) * B, (np.floor(y / B) + .5) * B), B) * B

    @staticmethod
    def near(P, x, y):
        """Distance to a polyline, and where along it."""
        best, at = np.full(np.shape(x), 1e9), np.zeros(np.shape(x))
        for i, (a, b) in enumerate(zip(P, P[1:])):
            d = b - a; t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1); q = np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]); m = q < best; best = np.where(m, q, best); at = np.where(m, i + t, at)
        return best, at

    def path(s, goal, start=(0, 0), w=1.6, slope=.45):
        """A winding way with at most `slope` rise, dug into or built up on the ground."""
        a, g = np.array(start, float), np.array(goal, float); n = max(3, int(np.hypot(*(g - a)) / 6)); t = np.linspace(0, 1, n)[:, None]; side = np.array([-(g - a)[1], (g - a)[0]]) / np.hypot(*(g - a)); P = a + (g - a) * t + side * (9 * np.sin(t * math.pi) * np.sin(t * 7 + s.seed))
        H = s.height(P[:, 0], P[:, 1]); st = np.hypot(*np.diff(P, axis=0).T) * slope
        lv = np.full(n, np.nan)
        for cx, cy, r0, r1, v in s.flat: lv[np.hypot(P[:, 0] - cx, P[:, 1] - cy) < r0 + 2] = v
        for _ in range(60): H[1:-1] = (H[:-2] + H[2:] + H[1:-1] * 2) / 4; H = np.where(np.isnan(lv), H, lv)
        H[0] = s.height(P[:1, 0], P[:1, 1])[0]
        for i in range(1, n): H[i] = np.clip(H[i], H[i - 1] - st[i - 1], H[i - 1] + st[i - 1]) if np.isnan(lv[i]) else lv[i]
        s.paths.append((P, np.maximum(H, .75), w)); return P


def blocks(h, size): return np.floor(h / size + 1e-6).astype(int)


def paint(land, X, Y, H, size, z0, nz):
    """Colour a column grid. H = height in blocks; the grid's lowest layer is block z0."""
    b = land.b; z = np.arange(z0, z0 + nz); g = np.zeros((*H.shape, nz), np.uint8); hm = H * size; solid = z < H[..., None]; n = land.noise
    top = col(b["top"] + ".0") + np.clip(np.round(2.6 + 1.5 * n(X, Y, 46, 20) + .5 * (n(X, Y, 9, 21) > .35)), 1, 4).astype(int); beach = (hm < 1.6 + .5 * n(X, Y, 20, 22)) & land.sea
    top = np.where(beach, col(b["beach"] + ".0") + np.where(hm <= 0, 1, 3), top); depth = H[..., None] - z
    band = np.floor((z * size + 1.4 * n(X, Y, 30, 23)[..., None]) / 1.5).astype(int); side = col(b["side"] + ".0") + np.array([2, 3, 2, 1, 2, 4, 3, 1])[band % 8]
    skin = np.maximum(1, int(round(1.0 / size))); g[:] = np.where(solid, np.where(depth <= skin, top[..., None], side), 0); road = np.full(H.shape, 1e9)
    for P, _, w in land.paths: road = np.minimum(road, land.near(P, X, Y)[0] - w)
    if land.village: road = np.minimum(road, np.hypot(X, Y) - 0)                            # the square gets its own colour below
    q = (land.noise(X, Y, 1.1, 24) * 2).round().astype(int)
    if size == B:
        r = (road < .1 + .6 * n(X, Y, 5, 25)) & (hm > 0); g[(depth == 1) & r[..., None]] = np.broadcast_to((col(b["path"] + ".2") + np.clip(q, -1, 1))[..., None], g.shape)[(depth == 1) & r[..., None]]
        if land.village: sq = np.hypot(X, Y) < 11.3; g[(depth == 1) & sq[..., None]] = np.broadcast_to((col("cobble.2") + np.clip(q, -1, 1))[..., None], g.shape)[(depth == 1) & sq[..., None]]
    return g


def ground_top(out, x, y, half):
    """Height of the written mesh at a spot: the proof that things placed by height() stand on it."""
    i, j = int((x + half) // TILE), int((y + half) // TILE); raw = open(f"{out}/SM_Ground_{i}_{j}.glb", "rb").read(); n = int.from_bytes(raw[12:16], "little"); d = json.loads(raw[20:20 + n]); k = d["accessors"][0]["count"]
    q = np.frombuffer(raw, "<f4", k * 6, 28 + n).reshape(2, k, 3); p, up = q[0].reshape(-1, 4, 3), q[1][::4, 1] > .5; x, z = x + half - i * TILE, -(y + half - j * TILE)
    lo, hi = p.min(1), p.max(1); m = up & (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z); return float(p[m][:, 0, 1].max())


def generate(out, biome="meadow", seed=7, size=384, far=1000, village=True, sea=True, houses=8):
    os.makedirs(out, exist_ok=True); [os.remove(f"{out}/{f}") for f in os.listdir(out) if f.startswith("SM_Ground_") and f.endswith(".glb")]
    b = BIOMES[biome]; L = Land(b, seed, village, sea); half = size / 2; rng = np.random.default_rng(seed); put, near, spots, tris = [], [], [], 0

    def add(m, x, y, z=None, yaw=0, r=1.0, scale=1.0, snap=B, nudge=True):
        if z is None: z = min(float(L.top(x + i * r * .4, y + j * r * .4)[0]) for i in (-1, 0, 1) for j in (-1, 0, 1))
        if snap: x, y = round(x / snap) * snap, round(y / snap) * snap
        n = np.zeros(3)
        if nudge:                                                                            # a few millimetres off the grid, and off every neighbour: shared planes flicker
            P = np.array(near).reshape(-1, 5); P = P[np.hypot(P[:, 0] - x, P[:, 1] - y) < 14][:, 2:]
            for ax, c in enumerate((SIDE, SIDE, DOWN)):
                d = abs((c[:, None] - np.append(P[:, ax], 0) + .03125) % .0625 - .03125).min(1); n[ax] = c[np.argmax(np.round(d, 5))]
            near.append((x, y, *n))
        put.append({"mesh": m, "at": [round(float(v), 3) for v in (x + n[0], y + n[1], z + n[2])], "yaw": int(yaw), **({"scale": scale} if scale != 1 else {})}); spots.append((x, y, r))

    # paths: one to the landmark, one to the shore, one inland
    hill = None
    if village:
        c = [(math.cos(a) * r, math.sin(a) * r) for a in np.arange(0, 6.28, .2) for r in (95, 110, 125) if r < half - 20]; hs = L.raw(np.array([p[0] for p in c]), np.array([p[1] for p in c])); hill = c[int(np.argmax(hs))]; lv = B * round(float(hs.max()) / B)
        L.flat.append((*hill, 7, 16, lv)); L.path(hill); sh = (-half * .33, -half * .52) if sea else (-half * .8, -half * .3); L.path(sh); o = np.array(hill) @ np.array([[0, 1], [-1, 0]]) * 1.1; L.path(tuple(o))
    # village: houses in a ring, turned to the square in quarter turns
    if village:
        add("SM_Well", 0, 0, r=3); a0 = rng.random(); foot = {"SM_House_A": (9, 11), "SM_House_B": (7.5, 9), "SM_House_C": (9, 10), "SM_House_Snow": (8, 10)}; done = 0
        for ring, k in ((20.5, 9), (33, 14)):
            for i in range(k):
                if done >= houses: break
                a = a0 + i * 6.2832 / k; x, y = ring * math.cos(a), ring * math.sin(a); m = b["houses"][done % len(b["houses"])]; w, d = foot[m]; r = math.hypot(w, d) / 2 + .6
                if min(float(L.near(P, np.array([x]), np.array([y]))[0][0]) for P, _, _ in L.paths) < r + .8 or any(math.hypot(x - q[0], y - q[1]) < r + q[2] for q in spots): continue
                yaw = (270 if abs(x) >= abs(y) and x > 0 else 90 if abs(x) >= abs(y) else 0 if y > 0 else 180)
                add(m, x, y, yaw=yaw, r=r); done += 1; f = math.radians(yaw); R = lambda u, v: (x + u * math.cos(f) - v * math.sin(f), y + u * math.sin(f) + v * math.cos(f))
                p = R(w * .36, -d / 2 - .6); add("SM_Barrel", *p, snap=.0625, r=.6); p = R(w * .36 - 1.1, -d / 2 - .7); add("SM_Crate", *p, snap=.0625, r=.6)
                g = R(-1.6, -d / 2 - 1.5); L.paths.append((np.array([g, [x * .4, y * .4]]), np.array([L.level, L.level]), .5))
        for i, (x, y, yaw, m) in enumerate(((6.5, 6, 0, "SM_Stall_Red"), (-6.5, 6, 0, "SM_Stall_Blue"), (6.8, -6.4, 180, "SM_Stall_Blue"), (-7, -5, 90, "SM_Signpost"))): add(m, x, y, yaw=yaw, r=1.8, snap=.125)
        for i in range(6): a = i * 1.0472; add("SM_Lamp", 11.8 * math.cos(a), 11.8 * math.sin(a), yaw=[0, 90, 180, 270][i % 4], r=.6, snap=.125)
        for P, _, w in L.paths[:3]:                                                          # lamps beside the ways
            for i in range(3, len(P) - 1, 3): d = P[i + 1] - P[i]; d = d / np.hypot(*d); q = P[i] + np.array([-d[1], d[0]]) * (w + 1.1); (add("SM_Lamp", *q, yaw=90 * (i % 4), r=.8, snap=.125) if abs(q).max() < half - 4 and L.height(q[:1], q[1:])[0] > .6 else None)
        add("SM_Tower", *hill, r=6); a = math.radians(25); add("SM_Campfire", 14 * math.cos(a), 14 * math.sin(a), r=1.5, snap=.125) if all(math.hypot(14 * math.cos(a) - q[0], 14 * math.sin(a) - q[1]) > q[2] + 1.5 for q in spots) else None

    # plants and trees: tried at random, kept where the ground is level enough and nothing stands
    def scatter(table, per_ha, r, reach, patch, k, sink=0, slope=2, inner=0):
        n = int(per_ha * (2 * reach) ** 2 / 1e4); x, y = rng.uniform(-reach, reach, (2, n * 2)); keep = (rng.random(n * 2) < np.clip(.5 + L.noise(x, y, patch, k) * 1.6, .03, 1)) & (np.maximum(abs(x), abs(y)) >= inner); x, y = x[keep][:n], y[keep][:n]
        x, y = np.round(x / B) * B, np.round(y / B) * B; names, p = list(table), np.array(list(table.values()), float); pick = rng.choice(len(names), len(x), p=p / p.sum()); e = np.array([footprint(m) for m in names])[pick]; h = L.top(x, y); st = (-1, -.5, 0, .5, 1); lo = np.min([L.top(x + i * e, y + k * e) for i in st for k in st], 0); road = np.min([L.near(P, x, y)[0] - w for P, _, w in L.paths], 0) if L.paths else np.full(len(x), 99)
        ok = (h - lo <= slope * B) & (h > (1.0 if sea else -99)) & (road > .9 + r * .25) & ((np.hypot(x, y) > 12.5 + r) if village else True)
        cell = {}
        for q in spots: [cell.setdefault((i, j), []).append(q) for i in range(int((q[0] - q[2]) // 8), int((q[0] + q[2]) // 8) + 1) for j in range(int((q[1] - q[2]) // 8), int((q[1] + q[2]) // 8) + 1)]
        c = 0
        for i in np.flatnonzero(ok):
            if any((x[i] - q[0]) ** 2 + (y[i] - q[1]) ** 2 < (r + q[2]) ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for q in cell.get((int(x[i] // 8) + u, int(y[i] // 8) + v), ())): continue
            m = names[pick[i]]; add(m, x[i], y[i], z=min(lo[i], h[i]), yaw=90 * rng.integers(4), r=r, snap=0); cell.setdefault((int(x[i] // 8), int(y[i] // 8)), []).append((x[i], y[i], r)); c += 1
        return c
    count = {"rocks": scatter(dict.fromkeys(b["rocks"], 1), 5, 2.2, half - 3, 60, 41), "trees": scatter(b["trees"], b["trees_per_ha"], 3.1, half - 3, 70, 40), "plants": scatter(b["plants"], b["plants_per_ha"], .55, min(half, 130), 25, 42, slope=0)}
    count["far_trees"] = scatter(b["trees"], b["trees_per_ha"] * .5, 3.6, min(far, 420), 110, 40, slope=6, inner=half + 3) if far > half else 0
    # a lawn of small clumps for the detailed look: [x, y, z, quarter turns]
    lawn = {}
    if b.get("grass"):
        reach = min(half - 2, 100); n = int(1.5 * (2 * reach) ** 2); x, y = rng.uniform(-reach, reach, (2, n)); d = np.hypot(x, y); keep = rng.random(n) < np.clip(.62 + L.noise(x, y, 14, 43) * 1.5, .06, 1) * np.clip(1.6 - d / reach, .15, 1); x, y = x[keep], y[keep]
        z = L.top(x, y); e = .39; flat = np.all([L.top(x + i * e, y + j * e) == z for i, j in ((1, 1), (1, -1), (-1, 1), (-1, -1))], 0); road = np.min([L.near(P, x, y)[0] - w for P, _, w in L.paths], 0) if L.paths else np.full(len(x), 99)
        ok = flat & (z > (2.2 if sea else -99)) & (road > .75) & (np.hypot(x, y) > (12 if village else 0))
        for px, py, pr in [q for q in spots if q[2] > 4]: ok &= (np.maximum(abs(x - px), abs(y - py)) > pr * .72 + .3) | (pr > 30)
        x, y, z = x[ok], y[ok], z[ok]; k = rng.integers(3, size=len(x))
        for i in range(3): m = k == i; lawn[f"SM_Grass_{b['grass']}{'ABC'[i]}"] = np.round(np.stack([x[m], y[m], z[m] - .008 - .004 * i, rng.integers(4, size=m.sum())], 1), 3).tolist()
    for i in range(16): a = i * 2.39996 + rng.random(); r = 210 + 34 * i; add(f"SM_Cloud_{'ABC'[i % 3]}", r * math.cos(a), r * math.sin(a), z=120 + 12 * (i % 5), yaw=0, r=0, snap=4)

    n, m = int(TILE / B), int(round(size / TILE)); meshes = []
    for i in range(m):
        for j in range(m):
            x0, y0 = -half + i * TILE, -half + j * TILE; gx, gy = (np.arange(-1, n + 1) + .5) * B + x0, (np.arange(-1, n + 1) + .5) * B + y0; X, Y = np.meshgrid(gx, gy, indexing="ij"); h = L.height(X, Y); H = blocks(h, B)
            rim = np.maximum(abs(X), abs(Y)) > half
            if far > half and rim.any(): fx, fy = (np.floor(X / F) + .5) * F, (np.floor(Y / F) + .5) * F; H = np.where(rim, np.round(blocks(L.height(fx, fy), F) * F / B).astype(int), H)   # wall down to the far ground: no gap
            z0 = int(H.min()) - 2; g = paint(L, X, Y, H, B, z0, int(H.max()) - z0 + 2); V, N, C, S = mesh(g, 1); up = N[:, 2] < 0; V, N, C, S = V[~up], N[~up], C[~up], S[~up]
            name = f"SM_Ground_{i}_{j}"; glb(f"{out}/{name}.glb", name, V * B + [0, 0, (z0 + 1) * B], N, C, S, B, lattice(V, N)); tris += len(V) * 2; meshes.append(name); put.append({"mesh": name, "at": [x0, y0, 0], "yaw": 0})
    if far > half:
        t = TILE_FAR; far = math.ceil(far / t) * t; k = int(2 * far / t); cells = int(t / F)
        for i in range(k):
            for j in range(k):
                x0, y0 = -far + i * t, -far + j * t; X, Y = np.meshgrid((np.arange(-1, cells + 1) + .5) * F + x0, (np.arange(-1, cells + 1) + .5) * F + y0, indexing="ij"); H = blocks(L.height(X, Y), F); inner = np.maximum(abs(X), abs(Y)) < half; H = np.where(inner, H.min() - 1, H)
                if (H <= -2).all(): continue
                z0 = int(H.min()) - 2; V, N, C, S = mesh(paint(L, X, Y, H, F, z0, int(H.max()) - z0 + 2), 1); w = N[:, 2] < 0; c = V.mean(1) * F + [x0, y0, 0] - N * .1; w |= np.maximum(abs(c[:, 0]), abs(c[:, 1])) < half - .01
                V, N, C, S = V[~w], N[~w], C[~w], S[~w]
                if not len(V): continue
                name = f"SM_Ground_Far_{i}_{j}"; glb(f"{out}/{name}.glb", name, V * F + [0, 0, (z0 + 1) * F], N, C, S, F, lattice(V, N)); tris += len(V) * 2; meshes.append(name); put.append({"mesh": name, "at": [x0, y0, 0], "yaw": 0})
    x, y = rng.uniform(-half + 1, half - 1, (2, 40)); off = max(abs(ground_top(out, i, j, half) - L.top(i, j)[0]) for i, j in zip(x, y))
    if off > .01: raise RuntimeError(f"ground is {off:.2f} m away from its height function")
    view = {"square": [0, -15, L.level + 1.6], "landmark": [*map(float, hill), lv] if hill else None}
    json.dump({"biome": biome, "seed": seed, "sea": sea, "half_m": half, "far_m": far, "village_z": L.level, "view": view, "paths": [np.round(P, 1).tolist() for P, _, _ in L.paths[:3]], "ground": meshes, "place": put, "lawn": lawn}, open(f"{out}/placements.json", "w")); pictures(out)
    return {"biome": biome, "ground_meshes": len(meshes), "ground_triangles": tris, "models_placed": len(put) - len(meshes), "lawn": sum(map(len, lawn.values())), **count, "village_z": L.level, "landmark": view["landmark"]}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--biome", default="meadow", choices=list(BIOMES)); p.add_argument("--seed", type=int, default=7); p.add_argument("--size", type=int, default=384, help="near ground in metres, multiple of 128"); p.add_argument("--far", type=float, default=1000)
    p.add_argument("--houses", type=int, default=8); p.add_argument("--no-village", action="store_true"); p.add_argument("--no-sea", action="store_true"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    if a.size % 128: p.error("--size must be a multiple of 128")
    print(json.dumps(generate(a.out, a.biome, a.seed, a.size, a.far, not a.no_village, not a.no_sea, a.houses)))
