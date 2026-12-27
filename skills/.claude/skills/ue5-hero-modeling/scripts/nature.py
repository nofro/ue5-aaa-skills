"""Rocks, cliffs, trees, grass and ground for Blender 4.1+ (tested on 5.2). Metres, Z up.

Each function returns an object with UV0 in metres and the "Masks" colour attribute that
hardsurface.py uses: R = exposed edges, G = ambient occlusion (filled by finish.py),
B = random per leaf, blade or stone (rocks: rock layer), A = how far it may sway in wind (0 at the root).

  rock("SM_Rock_A", size=(4, 3, 2.5), seed=1, strata=0.5)
  grass("SM_Grass_A", size=2.0, blades=2600)
  conifer("SM_Pine_A", height=11), gnarled("SM_Tree_A", height=6)
  ground("SM_Ground", 80, 60, height=lambda x, y: 0.0, cell=0.5)
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector, noise


def _object(name, verts, faces, mats, face_mat, masks, smooth=True, uv=None):
    """masks: (n_verts, 4)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(bpy.data.materials.get("M_" + m) or bpy.data.materials.new("M_" + m))
    if face_mat is not None:
        me.polygons.foreach_set("material_index", face_mat)
    me.polygons.foreach_set("use_smooth", [smooth] * len(faces))
    li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    col = me.color_attributes.new("Masks", "FLOAT_COLOR", "CORNER")
    col.data.foreach_set("color", np.asarray(masks, np.float32)[li].ravel())
    me.color_attributes.active_color = col
    me.update()
    if uv is None:
        from hardsurface import box_uv
        box_uv(me)
    else:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32)[li].ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _arrays(me):
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    no = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("normal", no)
    ed = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", ed)
    return co.reshape(-1, 3), no.reshape(-1, 3), ed.reshape(-1, 2)


def curvature(me, steps=2):
    """-1 in cracks, +1 on ridges, from the shape itself."""
    co, no, ed = _arrays(me)
    a, b = ed[:, 0], ed[:, 1]
    d = co[b] - co[a]; L = np.linalg.norm(d, axis=1) + 1e-9
    c, n = np.zeros(len(co)), np.zeros(len(co))
    np.add.at(c, a, -(d * no[a]).sum(1) / L); np.add.at(c, b, (d * no[b]).sum(1) / L)
    np.add.at(n, a, 1); np.add.at(n, b, 1); n = np.maximum(n, 1); c /= n
    for _ in range(steps):
        s = np.zeros(len(co)); np.add.at(s, a, c[b]); np.add.at(s, b, c[a]); c = (c + s / n) / 2
    return np.clip(c / (np.percentile(np.abs(c), 97) + 1e-9), -1, 1)


def rock(name, size=(3, 2.5, 2), seed=0, strata=0.0, cuts=16, detail=6, mat="Rock", sink=0.15, rough=1.0):
    """Boulder or cliff. Flat broken faces come from plane cuts, not from noise: noise alone
    makes potatoes. strata 0-1 adds sedimentary ledges. detail 6 = 41k vertices, 7 = 164k."""
    rng = np.random.default_rng(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail + 1, radius=1)
    ob = bpy.context.object; ob.name = name; ob.data.name = name; me = ob.data
    p, _, _ = _arrays(me); p = p / np.linalg.norm(p, axis=1, keepdims=True)
    p = np.sign(p) * np.abs(p) ** 0.72; p *= 1.25 / np.abs(p).max()          # start blocky
    S, off = np.array(size) / 2, Vector(rng.uniform(-90, 90, 3))
    big = max(size)
    def cut(p, n, d, soft):
        # pull points back towards the centre, not straight down onto the plane: that would fold the
        # surface into layers a few millimetres apart, which flicker
        h = p @ n; t = np.where(h > d, d / np.maximum(h, 1e-9), 1.0)
        return p * (t + (1 - t) * soft)[:, None]
    for i in range(cuts):
        n = rng.normal(size=3); n[2] *= 0.7; n /= np.linalg.norm(n)
        p = cut(p, n, rng.uniform(0.62, 0.98), 0.04)
    p *= S
    warp = np.array([noise.noise_vector(Vector(q) * (1.1 / big) + off) for q in p]) * big * 0.05 * rough
    p = p + warp
    if strata:
        step = max(0.25, size[2] / 7)
        tilt = p[:, 2] + p[:, 0] * 0.08 + np.array([noise.noise(Vector((q[0], q[1], 0)) * (1.6 / big) + off) for q in p]) * step * 0.6
        k = tilt / step; f = k - np.floor(k); lay = np.floor(k)
        lut, li = np.random.default_rng(seed + 5).uniform(-1, 1, 4096), lay.astype(int) + 2000
        s = np.clip((f - 0.72) / 0.28, 0, 1); s = s * s * (3 - 2 * s)        # ease into the next layer: a hard step makes comb teeth
        r = lut[li % 4096] * (1 - s) + lut[(li + 1) % 4096] * s
        ledge = (r * 0.6 - 0.9 * np.exp(-((f - 0.86) / 0.09) ** 2)) * strata * step * 0.32
        rad = p.copy(); rad[:, 2] = 0; L = np.linalg.norm(rad, axis=1, keepdims=True) + 1e-6
        p = p + rad / L * ledge[:, None] * np.clip(L / (big * 0.25), 0, 1)
    else:
        lay = np.zeros(len(p))
    me.vertices.foreach_set("co", p.ravel()); me.update()
    _, no, _ = _arrays(me)
    def fr(scale, H=0.9):
        return np.array([noise.ridged_multi_fractal(Vector(q) * scale + off, H, 2.1, 5, 1.0, 2.0) for q in p])
    a = fr(2.2 / big); a = (a - a.mean()) / (a.std() + 1e-9)
    crack = np.array([noise.voronoi(Vector(q) * (3.2 / big) + off)[0] for q in p]); crack = np.clip((crack[:, 1] - crack[:, 0]) * 9, 0, 1)
    fine = np.array([noise.fractal(Vector(q) * (22 / big) + off, 0.7, 2.2, 5) for q in p])
    p = p + no * ((a * 0.011 - (1 - crack) * 0.016) * big * rough + fine * 0.004 * big)[:, None]
    p[:, 2] -= p[:, 2].min() + size[2] * sink
    me.vertices.foreach_set("co", p.ravel()); me.update()
    c = curvature(me)
    m = np.ones((len(p), 4), np.float32); m[:, 0] = np.clip(c, 0, 1) ** 1.3
    m[:, 2] = np.random.default_rng(seed + 9).uniform(0, 1, 4096)[(lay.astype(int) + 2000) % 4096]; m[:, 3] = 0
    f = [tuple(q.vertices) for q in me.polygons]
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return _object(name, p.tolist(), f, [mat], None, m)


def grass(name, size=2.0, blades=2600, height=(0.25, 0.65), seed=0, mat="Grass", ground=None, stalks=0.06, width=0.007):
    """A patch of modelled blades, denser in clumps. No transparent cards, so Nanite is cheap.
    ground(x, y) -> z lets it follow terrain. UV: u across, v from root (0) to tip (1)."""
    r = random.Random(seed); V, F, M, U = [], [], [], []
    clumps = [(r.uniform(-.5, .5) * size, r.uniform(-.5, .5) * size, r.uniform(.7, 1.25), r.uniform(0, math.tau)) for _ in range(int(size * size * 14))]
    for i in range(blades):
        cx, cy, ch, ca = r.choice(clumps)
        d = abs(r.gauss(0, 0.09)); a = r.uniform(0, math.tau)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        stalk = r.random() < stalks
        h = r.uniform(*height) * ch * (1.35 if stalk else 1); w = width * r.uniform(.6, 1.3) * (0.5 if stalk else 1)
        lean = r.uniform(.12, .75) * h * (0.4 if stalk else 1); la = a + r.gauss(0, .5) if r.random() < .7 else ca
        lx, ly, px, py = math.cos(la), math.sin(la), -math.sin(la), math.cos(la)
        z = ground(x, y) if ground else 0.0; rnd = r.random(); b = len(V); seg = 4
        for s in range(seg):
            t = s / seg; k = w * (1 - t * .55); bend = lean * t ** 2.1; zz = z - .03 + h * (t - .18 * t * t * lean / h)
            for sg in (-1, 1):
                V.append((x + lx * bend + px * k * sg, y + ly * bend + py * k * sg, zz)); M.append((0, .25 + .75 * t, rnd, t * t)); U.append((.5 + .5 * sg, t))
        V.append((x + lx * lean, y + ly * lean, z + h * (1 - .18 * lean / h))); M.append((0, 1, rnd, 1)); U.append((.5, 1))
        for s in range(seg - 1):
            q = b + s * 2; F.append((q, q + 1, q + 3, q + 2))
        q = b + (seg - 1) * 2; F.append((q, q + 1, q + 2))
        if stalk:                                                      # seed head
            tip = Vector(V[-1])
            for j in range(9):
                p = tip - Vector((0, 0, j * .013)); aa = j * 2.4; o = Vector((math.cos(aa), math.sin(aa), .9)) * .016; n = len(V)
                V.extend([tuple(p), tuple(p + o * .6 + Vector((0, 0, .008))), tuple(p + o)]); M.extend([(1, 1, rnd, 1)] * 3); U.extend([(.5, 1)] * 3); F.append((n, n + 1, n + 2))
    return _object(name, V, F, [mat], None, M, uv=U)


class _Tree:
    def __init__(self, seed):
        self.r = random.Random(seed); self.V, self.F, self.M, self.I, self.U = [], [], [], [], []

    def limb(self, pts, rad, sides=8, sway=0.0):
        b, n, x = len(self.V), len(pts), None; dist = 0
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            x = (x - t * x.dot(t)).normalized() if x else t.orthogonal().normalized(); y = t.cross(x)
            dist += (p - pts[i - 1]).length if i else 0
            for s in range(sides + 1):
                a = math.tau * s / sides; k = rad[i] * (1 + .13 * math.sin(a * 3 + i * .7) * (rad[i] > .05))
                self.V.append(tuple(p + (x * math.cos(a) + y * math.sin(a)) * k)); self.M.append((0, 1, .5, sway * i / n)); self.U.append((s / sides * max(1, round(rad[0] * 6)) * .5, dist))
        for i in range(n - 1):
            for s in range(sides):
                q = b + i * (sides + 1) + s; self.F.append((q, q + 1, q + sides + 2, q + sides + 1)); self.I.append(0)

    def leaf(self, p, d, up, L, w, rnd, sway=1.0, fold=.25):
        """Four-triangle leaf with a fold, so that it catches light on both halves."""
        d = d.normalized(); s = d.cross(up); s = (s if s.length > 1e-3 else d.orthogonal()).normalized(); n = s.cross(d); b = len(self.V)
        for q in (p, p + d * L * .45 + s * w * .5 + n * w * fold, p + d * L - n * L * .12, p + d * L * .45 - s * w * .5 + n * w * fold, p + d * L * .45):
            self.V.append(tuple(q)); self.M.append((0, 1, rnd, sway))
        self.U += [(.5, 0), (1, .45), (.5, 1), (0, .45), (.5, .45)]
        for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)):
            self.F.append(tuple(b + k for k in f)); self.I.append(1)

    def done(self, name, bark, leaf):
        return _object(name, self.V, self.F, [bark, leaf], self.I, self.M, uv=self.U)


def conifer(name, height=11.0, seed=0, bark="Bark", leaf="Needles", density=1.0):
    t = _Tree(seed); r = t.r; H = height; bend = Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), 0))
    at = lambda k: bend * (k * k * 2) + Vector((0, 0, H * k))
    t.limb([at(i / 14) - Vector((0, 0, .3 if i == 0 else 0)) for i in range(15)], [H * .017 * (1 - i / 14) ** .8 * (1.5 if i == 0 else 1) + .008 for i in range(15)], 12, .2)
    n = int(H * 9 * density)
    for i in range(n):
        k = .14 + .85 * (i / n) ** .92 + r.uniform(-.01, .01); k = min(k, .985); a = i * 2.39996 + r.uniform(-.3, .3)
        L = H * .23 * (1 - k) ** .8 * r.uniform(.65, 1.12) + .12
        if r.random() < .06: L *= .4
        d = Vector((math.cos(a), math.sin(a), 0)); droop = .12 + .5 * (1 - k); p0 = at(k)
        pts = [p0 + d * L * s + Vector((0, 0, L * (.16 * s - droop * s * s))) for s in (0, .25, .5, .75, 1)]
        t.limb(pts, [.05 * L * (1 - s) ** .7 * .5 + .004 for s in (0, .25, .5, .75, 1)], 5, .6)
        m = max(5, int(L * 15 * density)); side = Vector((-d.y, d.x, 0))
        for j in range(m):                                              # side twigs carrying flat needle sprays
            s = .18 + .82 * (j + r.random()) / m; q = d * L * s + Vector((0, 0, L * (.16 * s - droop * s * s))) + p0; sg = 1 if j % 2 else -1
            tw = (d * .75 + side * sg * r.uniform(.6, 1) + Vector((0, 0, r.uniform(-.4, .05)))).normalized(); TL = L * .34 * (1.1 - s * .6) + .08; rnd = r.random()
            c = max(5, int(TL * 30))
            for u in range(c):
                g = u / c; e = q + tw * TL * g + Vector((0, 0, -.16 * TL * g * g))
                sd = tw.cross(Vector((0, 0, 1))).normalized() * (1 if u % 2 else -1)
                t.leaf(e, tw * .8 + sd * .8 + Vector((0, 0, r.uniform(-.25, .3))), Vector((0, 0, 1)), r.uniform(.12, .2), .045, rnd, .7 + .3 * g, .1)
    return t.done(name, bark, leaf)


def gnarled(name, height=6.0, seed=0, bark="Bark", leaf="Leaf", leaves=1.0, spread=1.0, leaf_size=.09):
    """Twisted broadleaf tree, in the spirit of an old blossom tree."""
    t = _Tree(seed); r = t.r; H = height
    def grow(p, d, L, rad, lvl):
        n = 7 if lvl < 2 else 5; pts, rs = [p.copy()], [rad]; axis = Vector([r.gauss(0, 1) for _ in range(3)]).normalized()
        for i in range(1, n):
            d = (d + axis.cross(d) * r.uniform(.1, .32) + Vector([r.gauss(0, .16) for _ in range(3)]) + Vector((0, 0, .1 if lvl else .16))).normalized()
            p = p + d * L / (n - 1); pts.append(p.copy()); rs.append(rad * (1 - .5 * i / (n - 1)))
        t.limb(pts, rs, (14, 10, 7, 5, 4)[min(lvl, 4)], .15 * lvl)
        if lvl >= 3:
            for q in pts[1:]:
                for _ in range(int(34 * leaves)):
                    o = Vector([r.gauss(0, 1) for _ in range(3)]); v = (o.normalized() + Vector((0, 0, .25))).normalized()
                    t.leaf(q + o * H * .032, v, Vector([r.gauss(0, .5), r.gauss(0, .5), 1]), leaf_size * r.uniform(.7, 1.3), leaf_size * .62, r.random())
        if lvl < 4:
            for i in range((3, 3, 3, 2)[lvl]):
                k = n - 1 - (i % 2) * r.randint(0, 2); a = r.uniform(0, math.tau) if lvl else i * math.tau / 3 + r.uniform(-.4, .4)
                o = d.orthogonal().normalized(); o = (o * math.cos(a) + d.cross(o) * math.sin(a))
                nd = (d * .55 + o * (.75 + .3 * spread) * (.9 if lvl else 1.1) + Vector((0, 0, .12))).normalized()
                grow(pts[k], nd, L * r.uniform(.6, .82), rs[k] * r.uniform(.6, .78), lvl + 1)
    grow(Vector((0, 0, -.25)), Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), 1)).normalized(), H * .34, H * .045, 0)
    for i in range(6):                                                  # roots
        a = i * math.tau / 6 + r.uniform(-.3, .3); d = Vector((math.cos(a), math.sin(a), 0)); L = H * r.uniform(.09, .16)
        t.limb([Vector((0, 0, H * .05)) + d * H * .015, d * L * .5 + Vector((0, 0, H * .015)), d * L + Vector((0, 0, -H * .02))], [H * .028, H * .018, H * .006], 7)
    return t.done(name, bark, leaf)


def ground(name, w, d, height=None, cell=0.5, mat="Ground", path=None, center=(0, 0)):
    """Terrain mesh. height(x, y) -> z. path(x, y) -> 0..1 marks trodden dirt (mask R).
    For large landscapes use Unreal's Landscape instead; this suits arenas and test scenes."""
    nx, ny = int(w / cell) + 1, int(d / cell) + 1; V, M = [], []
    for j in range(ny):
        for i in range(nx):
            x, y = center[0] - w / 2 + i * cell, center[1] - d / 2 + j * cell
            z = height(x, y) if height else 0.0
            V.append((x, y, z)); M.append((path(x, y) if path else 0, 1, noise.noise(Vector((x, y, 0)) * .15) * .5 + .5, 0))
    F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    return _object(name, V, F, [mat], None, M)


def lumps(x, y, seed=0.0, scale=.08, octaves=5):
    """Smooth ground noise, about -1 to 1."""
    return noise.fractal(Vector((x * scale + seed, y * scale - seed, seed)), .8, 2.1, octaves)
