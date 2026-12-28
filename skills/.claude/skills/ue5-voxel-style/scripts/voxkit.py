"""Voxel models: build from cubes in code, mesh them clean, save as .glb (Unreal, Blender) and .vox (MagicaVoxel).

Needs Python with numpy. No Python? Blender has both:  blender -b --factory-startup --python my_model.py

  from voxkit import Vox, save
  v = Vox((16, 16, 20))                       # width (x), depth (y), height (z) in cubes; -y is the front
  v.ball((8, 8, 12), (7, 7, 6), "leaf")       # colours are names from the palette: "leaf" or "leaf.3" (0 dark .. 4 light)
  v.box((7, 7, 0), (2, 2, 8), "bark")
  save({"SM_Bush": (v, 0.25)}, "Exports")     # 0.25 = size of one cube in metres

Mesh: only visible faces; neighbours of one colour and shade become one rectangle. UV0 points at a palette
cell, UV1.x holds the baked corner shading (0 dark .. 1 open), UV1.y the cube size in metres and UV2 the place on
the cube grid (whole numbers = cube edges), so one material and small textures serve the whole game: flat or detailed. Skeletal Nanite meshes keep UVs (they drop vertex colours), and so do all others.
"""
import json
import os
import struct
import zlib

import numpy as np

# name: (dark, light) in sRGB, or five explicit steps; "glow" = emission strength. Order is fixed: add new ramps at the end.
RAMPS = {
    "grass": ("#2f8f1e", "#9be03a"), "grass_dry": ("#a07a1c", "#ecc84e"), "moss": ("#1f5a2c", "#5da043"), "sand": ("#cf9a3e", "#fbe7a1"),
    "dirt": ("#5a3218", "#a8683a"), "cliff": ("#b8591c", "#f5a94a"), "rock": ("#4a4c63", "#a7abc2"), "rock_dark": ("#26283a", "#5c6078"),
    "snow": ("#a9c4ee", "#ffffff"), "ice": ("#3e8fd0", "#c2f0ff"), "path": ("#a98b5c", "#e3cf9c"), "cobble": ("#6d6f78", "#b9bcc4"),
    "leaf": ("#12602a", "#58bf3a"), "leaf_lime": ("#4f9a16", "#c3ee45"), "leaf_red": ("#8c1a22", "#f0603a"), "leaf_gold": ("#c06a10", "#ffd23e"),
    "leaf_pink": ("#b23a78", "#ffb5d6"), "pine": ("#0d4038", "#3b8f58"), "bark": ("#3d2016", "#8a5230"), "bark_pale": ("#8d7a68", "#e6d9c4"),
    "wood": ("#6b3818", "#c98848"), "plank": ("#8f5a2a", "#e3ac66"), "timber": ("#2c1710", "#5f3522"), "plaster": ("#b9a88f", "#fff6e2"),
    "roof_red": ("#7d2018", "#dd5a34"), "roof_blue": ("#1c3f78", "#4f90d8"), "roof_straw": ("#94651f", "#e8bf5e"), "brick": ("#7a3320", "#c96a48"),
    "metal": ("#4d5866", "#dfe8f0"), "gold": ("#a8680c", "#ffe25a"), "black": ("#0c0d14", "#3a3c4a"), "white": ("#c3cad8", "#ffffff"),
    "red": ("#7e1018", "#f2463c"), "orange": ("#a83c08", "#ff9a2e"), "yellow": ("#c28a08", "#fff05a"), "green": ("#0f6a34", "#4fd866"),
    "teal": ("#0b5a60", "#35d0c4"), "blue": ("#16348f", "#4f9cf5"), "purple": ("#3c1a78", "#a566ee"), "pink": ("#a82e72", "#ff9ccf"),
    "skin_a": ("#b5765a", "#ffdcc0"), "skin_b": ("#6e4028", "#c08a5e"), "skin_c": ("#3a2018", "#80543a"), "hair": ("#4a2412", "#b56a30"),
    "cloth": ("#5b5348", "#b8ab94"), "leather": ("#4d2b16", "#a86a3c"), "water": ("#0f62b8", "#5fd0f5"),
    "lamp": ("#ff9a2e", "#ffe9a0", 6), "magic": ("#2fd8ff", "#d8fbff", 5), "lava": ("#e02a08", "#ffb52e", 4), "window": ("#ffb347", "#ffe0a0", 1.2),
}
NAMES, STEPS = list(RAMPS), 5
if len(NAMES) * STEPS > 255: raise ValueError("palette is full: 51 ramps of 5 steps fit")


def _hex(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def palette(ramps=None):
    """256 x 4 (RGB 0-255, glow). Pass {"leaf": ("#..", "#..")} to restyle; the same models then change colour."""
    r = {**RAMPS, **(ramps or {})}
    unknown = set(r) - set(RAMPS)
    if unknown: raise ValueError(f"not in the palette: {sorted(unknown)}")
    p = np.zeros((256, 4)); p[0, :3] = 255, 0, 255
    for i, n in enumerate(NAMES):
        v = r[n]; cols = [c for c in v if isinstance(c, str)]; glow = next((c for c in v if not isinstance(c, str)), 0)
        for s in range(STEPS):
            t = s / (STEPS - 1); c = _hex(cols[s]) if len(cols) == STEPS else _hex(cols[0]) * (1 - t) + _hex(cols[-1]) * t
            p[1 + i * STEPS + s] = *c, glow
    return p


def col(name):
    """'leaf' -> the middle step, 'leaf.4' -> the lightest."""
    if isinstance(name, (int, np.integer)): return int(name)
    n, _, s = name.partition(".")
    if n not in RAMPS: raise ValueError(f"no colour '{n}'. Known: {', '.join(NAMES)}")
    return 1 + NAMES.index(n) * STEPS + (int(s) if s else 2)


class Vox:
    def __init__(self, size, seed=0):
        self.a = np.zeros(size, np.uint8); self.rng = np.random.default_rng(seed)
        self.g = np.meshgrid(*[np.arange(n) + .5 for n in size], indexing="ij", sparse=True)

    def put(self, mask, c, only=None):
        """Colour the cells of a mask. c=None digs them out. only="empty" or "solid" limits it."""
        mask = np.broadcast_to(mask, self.a.shape)
        if only: mask = mask & ((self.a > 0) if only == "solid" else (self.a == 0))
        self.a[mask] = 0 if c is None else col(c)
        return self

    def box(self, at, size, c, **k):
        x, y, z = self.g
        return self.put((x > at[0]) & (x < at[0] + size[0]) & (y > at[1]) & (y < at[1] + size[1]) & (z > at[2]) & (z < at[2] + size[2]), c, **k)

    def _r(self, m, r, power, flat):
        d = sum(np.abs((g - c) / max(q, 1e-6)) ** power for g, c, q in zip(self.g, m, r))
        return (d <= 1) & (self.g[2] >= (-1e9 if flat is None else flat))

    def ball(self, m, r, c, power=2.0, flat=None, **k):
        """Ellipsoid around m. power 3-5 makes it boxier (heads, bodies); flat = lowest z that is filled."""
        return self.put(self._r(m, r, power, flat), c, **k)

    def tube(self, a, b, r0, r1, c, **k):
        """Round bar from a to b, r0 thick at the start and r1 at the end: trunks, branches, horns."""
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = max(d @ d, 1e-9)
        t = np.clip(sum((g - p) * q for g, p, q in zip(self.g, a, d)) / L, 0, 1)
        return self.put(sum((g - p - t * q) ** 2 for g, p, q in zip(self.g, a, d)) <= (r0 + (r1 - r0) * t) ** 2, c, **k)

    def leaves(self, m, r, ramp, rough=.12):
        """A crown: rounded clump with ragged edge, light on top and dark underneath."""
        x, y, z = self.g; d = sum(np.abs((g - c) / q) ** 2 for g, c, q in zip(self.g, m, r)) + (self.rng.random(self.a.shape) - .5) * rough * 2
        h = np.broadcast_to(np.clip((z - m[2]) / r[2] * .5 + .5, 0, .999), self.a.shape)
        for s in range(STEPS): self.put((d <= 1) & (h >= s / STEPS) & (h < (s + 1) / STEPS), f"{ramp}.{s}")
        return self

    def paint(self, x, z, w, h, c, side="front", depth=1):
        """Recolour the outermost cubes seen from one side: eyes, windows, emblems. depth 0 paints, -1 adds relief on top."""
        ax, back = {"front": (1, 0), "back": (1, 1), "left": (0, 0), "right": (0, 1)}[side]; g = np.moveaxis(self.a, ax, 0); g = g[::-1] if back else g
        for i in range(int(x), int(x + w)):
            for k in range(int(z), int(z + h)):
                q = np.flatnonzero(g[:, i, k])
                if not len(q): continue
                if depth < 0: g[max(q[0] + depth, 0):q[0], i, k] = col(c)
                else: g[q[0]:q[0] + max(depth, 1), i, k] = col(c)
        return self

    def speckle(self, ramp, amount=.2, step=1):
        """Move some cubes of a ramp one step lighter or darker. A little is lively; much is noise and costs triangles."""
        lo = col(ramp + ".0"); m = (self.a >= lo) & (self.a < lo + STEPS); r = self.rng.random(self.a.shape)
        s = self.a.astype(int) - lo + np.where(r < amount / 2, -step, np.where(r > 1 - amount / 2, step, 0))
        self.a[m] = (lo + np.clip(s, 0, STEPS - 1))[m]; return self

    def mirror(self):
        """Copy the left half (low x) onto the right half."""
        n = self.a.shape[0]; h = n // 2; self.a[n - h:] = self.a[:h][::-1]; return self

    def crop(self):
        """Cut away empty rims. Returns (model, offset of its corner)."""
        w = np.argwhere(self.a); lo, hi = w.min(0), w.max(0) + 1; v = Vox(hi - lo); v.a = self.a[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]].copy()
        return v, lo

    def paste(self, other, at):
        """Put another model in, its empty cells left out."""
        o = other.a; s = tuple(slice(p, p + n) for p, n in zip(at, o.shape)); t = self.a[s]
        if t.shape != o.shape: raise ValueError(f"does not fit: {o.shape} at {at} in {self.a.shape}")
        t[o > 0] = o[o > 0]; return self

    def refine(self, ramps=None, rough=.35, times=2):
        """Same model in cubes half the size, with a lively surface: loose leaves, chipped stone. The outline stays. For the
        detailed look (Nanite only: about 5 times the triangles). ramps: which colours get rough; None = plants and stone."""
        ramps = ramps or {"leaf": 1, "leaf_lime": 1, "leaf_red": 1, "leaf_gold": 1, "leaf_pink": 1, "pine": 1, "rock": .12, "rock_dark": .12, "moss": .5, "cliff": .12, "snow": .25, "bark": .12}
        a = self.a
        for ax in range(3): a = np.repeat(a, times, ax)
        a = np.pad(a, 1); amt = np.zeros(256); lo = np.zeros(256, int)
        for n, k in ramps.items(): i = col(n + ".0"); amt[i:i + STEPS] = k * rough; lo[i:i + STEPS] = i
        def around(m): return np.stack([np.roll(m, s, ax) for ax in range(3) for s in (1, -1)])
        occ = a > 0; r = self.rng.random(a.shape); a = np.where(occ & (around(occ).sum(0) < 6) & (around(occ).sum(0) > 2) & (r < amt[a] * .5), 0, a).astype(np.uint8)
        near = around(a).max(0); r = self.rng.random(a.shape); add = (a == 0) & (r < amt[near] * .6); add[:, :, 0] = False; a[add] = near[add]
        occ = a > 0; held = occ & (around(occ).sum(0) >= 4)
        for _ in range(8): held |= around(held).any(0) & occ                                   # crumbs that hang on nothing solid go
        a[~held] = 0
        rough_ = amt[a] > 0; d = self.rng.integers(-1, 2, a.shape) * (self.rng.random(a.shape) < .4); a[rough_] = (lo[a] + np.clip(a - lo[a] + d, 0, STEPS - 1))[rough_]
        v = Vox(a.shape); v.rng = self.rng; v.a = a; return v

    def floating(self):
        """Cubes in pieces that touch neither the ground nor the biggest piece by a face: usually a mistake."""
        return floating(self.a > 0)


def floating(occ):
    left = occ.copy(); air = [0]; big = 0; lo = np.argwhere(occ.any((0, 1)))[0][0] if occ.any() else 0
    while left.any():
        cur = np.zeros_like(occ); cur[tuple(np.argwhere(left)[0])] = True; n = 0
        while True:
            for ax in range(3):
                f = np.moveaxis(cur, ax, 0); l = np.moveaxis(left, ax, 0)
                for i in range(1, len(f)): f[i] |= f[i - 1] & l[i]
                for i in range(len(f) - 2, -1, -1): f[i] |= f[i + 1] & l[i]
            m = int(cur.sum())
            if m == n: break
            n = m
        left &= ~cur; g = cur[:, :, lo].any()
        big = max(big, n)
        if not g: air.append(n)
    return sum(air) - (max(air) if max(air) == big else 0)


def mesh(a, margin=0, merge=True):
    """Visible faces of a grid -> (verts N x 4 x 3 in cubes, normals N x 3, colour N, shade N x 4).
    Colour carries which sides of a face end in the open, for the rim of the detailed look: colour + 256 * (1 left, 2 right, 4 low, 8 high, as
    in lattice()). Cubes that touch have no rim between them. A face with an open side is one cube deep there, so the rim knows its place.
    margin: rim cells that hide faces and cast shade but are not drawn themselves (neighbour chunks)."""
    m = margin; P = np.pad(a, 1) if not m else a; k = 1 if not m else m                       # P always has a rim of k >= 1
    occ = P > 0; core = tuple(slice(k, n - k) for n in P.shape); V, N, C, S = [], [], [], []
    for ax in range(3):
        u, v = [(1, 2), (2, 0), (0, 1)][ax]                                                    # u x v = +ax
        for sg in (1, -1):
            def sh(du, dv, up=sg):
                t = [0, 0, 0]; t[ax], t[u], t[v] = up, du, dv
                return occ[tuple(slice(k + d, n - k + d) for d, n in zip(t, occ.shape))]
            vis = occ[core] & ~sh(0, 0)
            idx = np.argwhere(vis)
            if not len(idx): continue
            q = tuple(idx.T); c = P[core][q].astype(np.int64); sd = {(i, j): sh(i, j)[q] for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j}
            ao = np.stack([np.where(sd[i, 0] & sd[0, j], 0, 3 - sd[i, 0].astype(int) - sd[0, j] - sd[i, j]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
            l = ((-1, 0), (1, 0), (0, -1), (0, 1)); c = c + 256 * sum((~(sh(*g, 0)[q] | sd[g])).astype(np.int64) << n for n, g in enumerate((j, i) if ax == 1 else (i, j) for i, j in l)); key = c * 256 + ao @ np.array([64, 16, 4, 1]); p, pu, pv = idx[:, ax], idx[:, u], idx[:, v]
            along_u = (ao[:, 0] == ao[:, 1]) & (ao[:, 3] == ao[:, 2]); along_v = (ao[:, 0] == ao[:, 3]) & (ao[:, 1] == ao[:, 2])
            o = np.lexsort((pu, pv, p)); p, pu, pv, key, along_u, along_v, ao, c = (z[o] for z in (p, pu, pv, key, along_u, along_v, ao, c))
            new = np.ones(len(p), bool)
            if merge: new[1:] = ~((p[1:] == p[:-1]) & (pv[1:] == pv[:-1]) & (pu[1:] == pu[:-1] + 1) & (key[1:] == key[:-1]) & along_u[1:])
            st = np.flatnonzero(new); lu = np.diff(np.append(st, len(p))); p, pu, pv, key, along_v, ao, c = (z[st] for z in (p, pu, pv, key, along_v, ao, c))
            o = np.lexsort((pv, key, lu, pu, p)); p, pu, pv, key, along_v, ao, c, lu = (z[o] for z in (p, pu, pv, key, along_v, ao, c, lu))
            new = np.ones(len(p), bool)
            if merge: new[1:] = ~((p[1:] == p[:-1]) & (pu[1:] == pu[:-1]) & (lu[1:] == lu[:-1]) & (key[1:] == key[:-1]) & (pv[1:] == pv[:-1] + 1) & along_v[1:])
            st = np.flatnonzero(new); lv = np.diff(np.append(st, len(p))); p, pu, pv, ao, c, lu = (z[st] for z in (p, pu, pv, ao, c, lu))
            w = np.zeros((len(p), 4, 3)); w[:, :, ax] = (p + (sg > 0))[:, None]
            w[:, :, u] = np.stack([pu, pu + lu, pu + lu, pu], 1); w[:, :, v] = np.stack([pv, pv, pv + lv, pv + lv], 1)
            if sg < 0: w, ao = w[:, ::-1], ao[:, ::-1]
            f = ao[:, 0] + ao[:, 2] < ao[:, 1] + ao[:, 3]                                       # split along the lighter diagonal: no star shapes
            w[f], ao[f] = np.roll(w[f], 1, 1), np.roll(ao[f], 1, 1)
            n = np.zeros((len(p), 3)); n[:, ax] = sg; V.append(w); N.append(n); C.append(c); S.append(ao / 3)
    if not V: return np.zeros((0, 4, 3)), np.zeros((0, 3)), np.zeros(0, int), np.zeros((0, 4))
    return np.concatenate(V), np.concatenate(N), np.concatenate(C), np.concatenate(S)


def uv0(c): return (np.asarray(c) % 256 + .5) / 256
def uv0y(c): return (np.asarray(c) // 256 + .5) / 16                                            # open sides of the face


def lattice(V, N):
    """Place on the cube grid for every corner: (across, up) on sides, (x, y) on tops. Whole numbers are cube edges.
    A whole number per layer is added, so that cubes behind each other get different grain."""
    ax = np.abs(N).argmax(1); i = np.arange(len(V)); u = np.array([1, 0, 0])[ax]; v = np.array([2, 2, 1])[ax]
    return np.stack([V[i, :, u] + (np.round(V[i, 0, ax]) * 7)[:, None] % 64, V[i, :, v]], 2)


# How a ramp looks close up, for the detailed look: weights of (stone, wood, leaf, fine grain), roughness, metal
SURFACE = {**dict.fromkeys(("cliff", "rock", "rock_dark", "cobble", "brick"), ((1, 0, 0, .3), .82, 0)), **dict.fromkeys(("bark", "bark_pale", "wood", "plank", "timber"), ((0, 1, 0, .1), .70, 0)),
           **dict.fromkeys(("grass", "grass_dry", "moss", "leaf", "leaf_lime", "leaf_red", "leaf_gold", "leaf_pink", "pine", "roof_straw", "green"), ((0, 0, 1, .15), .75, 0)),
           **dict.fromkeys(("sand", "dirt", "path", "plaster", "cloth", "hair", "leather"), ((.15, 0, 0, 1), .90, 0)), "snow": ((0, 0, 0, .7), .55, 0), "ice": ((.4, 0, 0, 0), .12, 0),
           **dict.fromkeys(("roof_red", "roof_blue"), ((.35, .35, 0, .3), .55, 0)), "metal": ((.15, 0, 0, .25), .32, 1), "gold": ((.1, 0, 0, .2), .25, 1)}


def surface_png(path):
    """256 x 2: upper row the four weights, lower row roughness and metal. Goes with palette_png. Unreal: linear, nearest, no mips."""
    p = np.zeros((2, 256, 4)); p[1, :, 0] = .6; p[..., 3] = 0; p[1, :, 3] = 1
    for i, n in enumerate(NAMES):
        w, rough, metal = SURFACE.get(n, ((0, 0, 0, .35), .62, 0)); p[0, 1 + i * STEPS:1 + (i + 1) * STEPS] = w; p[1, 1 + i * STEPS:1 + (i + 1) * STEPS, :2] = rough, metal
    png(path, np.round(np.repeat(p, 4, 0) * 255))


def detail_png(path, size=1024, seed=3):
    """Tiling height maps, 2 m wide, one per channel: stone, wood (grain runs up), leaf, fine grain. Built from small cells
    (31 mm), so that close up the surface is made of tiny cubes too, with soft grain on top."""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(size) * size; fx, fy = np.meshgrid(f, f); n = 64; k = size // n
    def noise(lo, hi, sx=1.0, sy=1.0):                                                      # tiling noise with lo..hi waves over the picture
        q = np.hypot(fx * sx, fy * sy); a = np.fft.ifft2(np.fft.fft2(r.standard_normal((size, size))) * ((q >= lo) & (q <= hi)) / np.maximum(q, 1)).real; return a / a.std()
    big = lambda a: np.kron(a, np.ones((k, k))); cells = lambda a: big(a.reshape(n, k, n, k).mean((1, 3))); rnd = lambda: r.standard_normal((n, n))
    fine = noise(60, 400); stone = .55 * cells(noise(2, 14)) + .5 * big(rnd()) + .22 * fine; crack = np.abs(noise(3, 9)); stone -= 1.1 * np.clip(1 - crack / .10, 0, 1)
    col1 = r.standard_normal((1, n)).repeat(n, 0); wood = .75 * big(col1) + .35 * cells(noise(1, 30, 1, 8)) + .30 * noise(20, 300, 1, 14)
    leaf = .9 * big(rnd()) + .5 * cells(noise(2, 10)) + .18 * noise(40, 300, 1, 5); grain = .35 * big(rnd()) + .5 * cells(noise(2, 12)) + .45 * fine
    o = np.stack([stone, wood, leaf, grain], 2); png(path, np.clip(o / o.std((0, 1)) * 40 + 128, 1, 255))


def png(path, a):
    a = np.asarray(a, np.uint8); h, w, n = a.shape
    def part(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if n == 4 else 2, 0, 0, 0))
                + part(b"IDAT", zlib.compress(b"".join(b"\0" + r.tobytes() for r in a), 9)) + part(b"IEND", b""))


def palette_png(path, rows=(None,)):
    """One row per colour scheme (season, team). Alpha = glow / 8. Unreal: no mips, nearest filter, sRGB."""
    p = np.stack([palette(r) for r in rows]); p[..., 3] = np.clip(p[..., 3] / 8 * 255, 0, 255); png(path, np.repeat(np.round(p), 4, 0))


def glb(path, name, V, N, C, S, cube, grid=None):
    """V in metres, z up, -y front (Blender's axes). Written straight to glTF, no Blender needed. No material inside:
    Unreal would import and compile one for every file. grid: lattice(), worked out from V when left out."""
    n = len(V); v = V.reshape(-1, 3); v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype("<f4"); nn = np.repeat(N, 4, 0)
    nn = np.stack([nn[:, 0], nn[:, 2], -nn[:, 1]], 1).astype("<f4")
    a = np.stack([np.repeat(uv0(C), 4), np.repeat(uv0y(C), 4)], 1).astype("<f4"); b = np.stack([S.reshape(-1), np.full(n * 4, cube)], 1).astype("<f4"); t = (lattice(V / cube, N) if grid is None else grid).reshape(-1, 2).astype("<f4")
    i = (np.arange(n)[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])).reshape(-1).astype("<u4")
    parts = [v, nn, a, b, t, i]; off = np.cumsum([0] + [x.nbytes for x in parts]); vec = ["VEC3", "VEC3", "VEC2", "VEC2", "VEC2", "SCALAR"]
    acc = [{"bufferView": j, "componentType": 5125 if j == 5 else 5126, "count": len(x), "type": vec[j]} for j, x in enumerate(parts)]
    acc[0]["min"], acc[0]["max"] = v.min(0).tolist(), v.max(0).tolist()
    d = {"asset": {"version": "2.0", "generator": "voxkit"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
         "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "TEXCOORD_1": 3, "TEXCOORD_2": 4}, "indices": 5}]}],
         "accessors": acc, "bufferViews": [{"buffer": 0, "byteOffset": int(off[j]), "byteLength": x.nbytes, "target": 34963 if j == 5 else 34962} for j, x in enumerate(parts)],
         "buffers": [{"byteLength": int(off[-1])}]}
    j = json.dumps(d, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); raw = b"".join(x.tobytes() for x in parts)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(raw)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(raw), b"BIN\0") + raw)


def pictures(out, scheme=None):
    """The three small textures that all models share."""
    palette_png(f"{out}/T_VoxelPalette.png", scheme or (None,)); surface_png(f"{out}/T_VoxelSurface.png"); detail_png(f"{out}/T_VoxelDetail.png")


def write_vox(path, a):
    """MagicaVoxel file with this palette, to edit by hand. At most 256 cubes a side."""
    if max(a.shape) > 256: raise ValueError(f"{a.shape}: .vox allows 256 a side")
    w = np.argwhere(a); d = np.concatenate([w, a[tuple(w.T)][:, None]], 1).astype(np.uint8)
    def ch(t, b, kids=b""): return t + struct.pack("<II", len(b), len(kids)) + b + kids
    p = np.round(palette()).astype(np.uint8); p[:, 3] = 255; p = np.roll(p, -1, 0)
    with open(path, "wb") as f:
        f.write(b"VOX " + struct.pack("<I", 150) + ch(b"MAIN", b"", ch(b"SIZE", struct.pack("<III", *a.shape)) + ch(b"XYZI", struct.pack("<I", len(d)) + d.tobytes()) + ch(b"RGBA", p.tobytes())))


def read_vox(path):
    """First model of a MagicaVoxel file -> (Vox, note). Its colours go to the nearest palette colours."""
    b = open(path, "rb").read()
    if b[:4] != b"VOX ": raise ValueError("not a MagicaVoxel file")
    i = 20; size = xyzi = rgba = None
    while i + 12 <= len(b):
        t, n, k = b[i:i + 4], *struct.unpack_from("<II", b, i + 4); d = b[i + 12:i + 12 + n]; i += 12 + n
        if t == b"SIZE" and size is None: size = struct.unpack("<III", d[:12])
        elif t == b"XYZI" and xyzi is None: xyzi = np.frombuffer(d, np.uint8, offset=4).reshape(-1, 4)
        elif t == b"RGBA": rgba = np.frombuffer(d, np.uint8).reshape(256, 4)[:, :3].astype(float)
    if rgba is None: raise ValueError("the file has no palette: save it once in MagicaVoxel")
    p = palette()[1:1 + len(NAMES) * STEPS, :3]; src = np.roll(rgba, 1, 0); used = np.unique(xyzi[:, 3]); D = ((src[used, None] - p[None]) ** 2).sum(2) ** .5
    to = np.zeros(256, np.uint8); to[used] = D.argmin(1) + 1; v = Vox(size); v.a[tuple(xyzi[:, :3].T)] = to[xyzi[:, 3]]
    return v, f"{len(used)} colours, furthest from the palette: {D.min(1).max():.0f} of 441"


def save(models, out, vox=True, scheme=None):
    """models: {name: (Vox or grid, cube size in metres[, options])}. Options: pivot "bottom" (default), "corner" or (x, y, z)
    in cubes; collision "mesh", "box", "none" or a list of ((x, y, z), (w, d, h)) in cubes. Writes .glb, .vox and models.json."""
    os.makedirs(out, exist_ok=True); rep = {}
    for name, (v, cube, *o) in models.items():
        a = v.a if isinstance(v, Vox) else v; o = o[0] if o else {}; w = np.argwhere(a); lo, hi = w.min(0), w.max(0) + 1
        pv = o.get("pivot", "bottom"); pv = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]] if pv == "bottom" else lo if pv == "corner" else pv, float)
        V, N, C, S = mesh(a); glb(f"{out}/{name}.glb", name, (V - pv) * cube, N, C, S, cube, lattice(V, N))
        if vox and max(a.shape) <= 256: write_vox(f"{out}/{name}.vox", a)
        c = o.get("collision", "box"); c = [(lo.tolist(), (hi - lo).tolist())] if c == "box" else c
        b = np.argwhere(a[:, :, lo[2]]); f = ((np.concatenate([b.min(0), b.max(0) + 1]) - np.tile(pv[:2], 2)) * cube).round(3).tolist()      # what touches the ground
        rep[name] = {"cube_m": cube, "foot_m": f, "size_m": ((hi - lo) * cube).round(3).tolist(), "triangles": len(V) * 2, "cubes": int((a > 0).sum()), "floating_cubes": int(floating(a > 0)) if a.size < 4e5 else None,
                     "collision": c if isinstance(c, str) else [{"center": ((np.array(p) + np.array(s) / 2 - pv) * cube).round(4).tolist(), "size": (np.array(s) * cube).round(4).tolist()} for p, s in c]}
    f = f"{out}/models.json"; old = json.load(open(f)) if os.path.isfile(f) else {}; json.dump({**old, **rep}, open(f, "w"), indent=1)
    pictures(out, scheme); return rep
