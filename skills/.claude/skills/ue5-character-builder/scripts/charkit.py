"""Build an armoured or clothed game character on an existing Unreal skeleton (Blender 4.1+, tested on 5.2).

Start from a base body that already fits the skeleton (Unreal's mannequin, a MetaHuman body, a bought or
sculpted one), exported from Unreal as FBX. The result keeps that skeleton, so its animations just work.

  import sys; sys.path[:0] = [r"<ue5-hero-modeling>/scripts", r"<this skill>/scripts"]
  from charkit import load_base, make_suit, Armor, assemble
  arm, body = load_base(r"D:/Game/RawAssets/manny.fbx")
  suit = make_suit(body, arm)                          # cloth layer with folds, weights copied from the body
  a = Armor(suit, arm)
  for side in a.sides():                               # everything inside is built twice, mirrored
      thigh = a.limb("thigh_l", "calf_l")
      a.shell(thigh, (-20, 95), (.18, .62), "ArmorA", off=.012)
      a.pouch(thigh, 80, .3, (.11, .15, .05), "Webbing")
  hero = assemble("SK_Hero", arm, suit, a)
  # then prep_for_ue5.py --name SK_Hero

Directions: the character faces -Y. On a limb, angle 0 = front, 90 = outwards (away from the body's
middle), 180 = back; t = 0 at the first joint, 1 at the second.
"""
import contextlib
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

from hardsurface import Builder, box_uv, clean_normals, ngon, rect, T   # noqa: F401  (from ue5-hero-modeling)

MIRROR = Matrix.Scale(-1, 4, (1, 0, 0))


def load_base(fbx, root="root"):
    """Import the FBX. Blender turns Unreal's root bone into the armature object; this puts the bone back."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE"); body = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    for o in (body, arm):
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        _active(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)     # Unreal exports centimetres at 0.01
    if root and root not in arm.data.bones:
        bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones; tops = [b for b in eb if not b.parent]
        r = eb.new(root); r.head, r.tail = (0, 0, 0), (0, .1 / max(arm.scale.x, 1e-6), 0)
        for b in tops:
            b.parent = r
        bpy.ops.object.mode_set(mode="OBJECT")
    arm.name = arm.data.name = "Armature"
    return arm, body


def _active(o):
    for q in bpy.context.selected_objects:
        q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o


def _apply(o):
    _active(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def _jd(arm, n):
    return arm.matrix_world @ arm.data.bones[n].head_local


# where cloth bunches up: (joint, reach in metres, strength)
FOLDS = [("lowerarm_%s", .13, 1.0), ("upperarm_%s", .11, .8), ("calf_%s", .15, 1.0), ("foot_%s", .15, 1.1), ("thigh_%s", .13, .7), ("hand_%s", .08, .7)]
LIMBS = [("upperarm_%s", "lowerarm_%s"), ("lowerarm_%s", "hand_%s"), ("thigh_%s", "calf_%s"), ("calf_%s", "foot_%s")]


def make_suit(body, arm, voxel=.004, folds=.013, loose=.010, tris=52000, head_cut="head", seed=0,
              slots=(("Fabric", ()), ("Glove", ("hand_l", "hand_r")), ("Boot", ("foot_l", "foot_r")))):
    """A clean cloth layer over the body: remeshed, smoothed, with folds at the joints.
    slots: (material, bones whose skin gets it, with their children). The first is the default.
    head_cut: remove the head above this bone, for helmets; None keeps it."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(body.evaluated_get(dg)); me.transform(body.matrix_world)
    me.materials.clear(); s = bpy.data.objects.new("Suit", me); bpy.context.scene.collection.objects.link(s)
    s.vertex_groups.clear()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)      # a MetaHuman body is open at the neck, and an open shell vanishes in the remesh
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(me); bm.free()
    r = s.modifiers.new("r", "REMESH"); r.mode, r.voxel_size = "VOXEL", voxel; _apply(s)
    m = s.modifiers.new("s", "SMOOTH"); m.factor, m.iterations = .5, 7; _apply(s); me = s.data
    n = len(me.vertices); co, no = np.zeros(n * 3), np.zeros(n * 3); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no)
    co, no = co.reshape(-1, 3), no.reshape(-1, 3); off = Vector((seed * 3.1, seed * 1.7, 5.0)); h = np.zeros(n); amount = np.zeros(n)
    joints = [(np.array(_jd(arm, b % x)), rad, k) for b, rad, k in FOLDS for x in "lr"] + [(np.array(_jd(arm, "spine_02")), .2, .8)]
    for j, rad, k in joints:
        amount = np.maximum(amount, np.exp(-(np.linalg.norm(co - j, axis=1) / rad) ** 2) * k)
    amount = np.maximum(amount, .22)
    hands = np.zeros(n)
    axis = np.tile(np.array([0, 0, 1.0]), (n, 1)); best = np.full(n, 1e9)
    for a, b in [(x % q, y % q) for x, y in LIMBS for q in "lr"] + [("pelvis", "neck_01")]:
        p, q = np.array(_jd(arm, a)), np.array(_jd(arm, b)); d = q - p; L = np.linalg.norm(d)
        t = np.clip((co - p) @ d / L ** 2, 0, 1); dist = np.linalg.norm(co - (p + t[:, None] * d), axis=1); m_ = dist < best; best[m_] = dist[m_]; axis[m_] = d / L
    for x in "lr":
        p, q = np.array(_jd(arm, "lowerarm_" + x)), np.array(_jd(arm, "hand_" + x)); d = (q - p) / np.linalg.norm(q - p); hands = np.maximum(hands, np.clip(((co - q) @ d + .015) / .02, 0, 1))
        a = np.array(_jd(arm, "foot_" + x)); hands = np.maximum(hands, ((np.linalg.norm(co[:, :2] - a[:2], axis=1) < .24) & (co[:, 2] < .17)).astype(float))
    along = (co * axis).sum(1); across = co - along[:, None] * axis
    for i in range(n):                                              # ridges run round the limb and wander along it
        c = across[i]; w = noise.noise(Vector((c[0] * 9, c[1] * 9, c[2] * 9 + along[i] * 4)) + off) * .034
        v = noise.noise(Vector((c[0] * 11, c[1] * 11, (along[i] + w) * 46)) + off)
        h[i] = (1 - abs(v) * 2.6) * .75 + noise.noise(Vector(co[i]) * 26 + off) * .4
    h = np.clip(h, -.7, 1)
    slack = np.ones(n)                                               # tight at the waist, wrists and ankles; baggy on thighs and forearms
    for b, rad in (("spine_02", .16), ("hand_l", .07), ("hand_r", .07), ("foot_l", .12), ("foot_r", .12), ("neck_01", .16)):
        slack = np.minimum(slack, 1 - .8 * np.exp(-(np.linalg.norm(co - np.array(_jd(arm, b)), axis=1) / rad) ** 2))
    co = co + no * ((h * folds * amount + loose * (.5 + amount) * slack) * (1 - hands * .93))[:, None]
    me.vertices.foreach_set("co", co.ravel()); me.update()
    if head_cut:
        z = _jd(arm, head_cut).z + .012; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > z], context="VERTS"); bm.to_mesh(me); bm.free()
    d = s.modifiers.new("d", "DECIMATE"); d.ratio = min(1, tris / (len(me.polygons) * 2)); _apply(s)
    copy_weights(body, s); me = s.data
    cav = _curvature(me); masks = np.ones((len(me.vertices), 4), np.float32); masks[:, 0] = np.clip(cav, 0, 1) * .5; masks[:, 1] = np.clip(1 + cav * .55, .25, 1); masks[:, 2] = .5
    _masks(me, masks)
    names = [g.name for g in s.vertex_groups]; owner = {}
    for k, (mat, bones) in enumerate(slots):
        me.materials.append(bpy.data.materials.get("M_" + mat) or bpy.data.materials.new("M_" + mat))
        for b in bones:
            for c in [arm.data.bones[b]] + list(arm.data.bones[b].children_recursive):
                owner[c.name] = k
    top = [owner.get(names[max(v.groups, key=lambda g: g.weight).group], 0) if v.groups else 0 for v in me.vertices]
    for p in me.polygons:
        p.material_index = max(top[v] for v in p.vertices); p.use_smooth = True
    box_uv(me); return s


def _curvature(me):
    from nature import curvature
    return curvature(me, 1)


def _masks(me, per_vertex):
    li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    c = me.color_attributes.new("Masks", "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", per_vertex[li].ravel()); me.color_attributes.active_color = c


def copy_weights(src, dst):
    """Weights from the nearest point on the source surface."""
    for g in src.vertex_groups:
        if g.name not in dst.vertex_groups:
            dst.vertex_groups.new(name=g.name)
    m = dst.modifiers.new("w", "DATA_TRANSFER"); m.object = src; m.use_vert_data = True; m.data_types_verts = {"VGROUP_WEIGHTS"}; m.vert_mapping = "POLYINTERP_NEAREST"
    hid = src.hide_get(); src.hide_set(False); _apply(dst); src.hide_set(hid)
    _active(dst); bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=.01); bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=8); bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)


class Limb:
    """A line through the body with a way to ask: where is the surface at this angle and height?"""
    def __init__(self, a, b, bone, tree, front=(0, -1, 0)):
        self.a, self.b, self.bone, self.tree = Vector(a), Vector(b), bone, tree
        self.d = (self.b - self.a).normalized(); f = Vector(front); self.f = (f - self.d * f.dot(self.d)).normalized()
        self.s = self.d.cross(self.f)
        if self.s.x < 0:
            self.s = -self.s

    def ray(self, ang, t):
        r = math.radians(ang); return self.a.lerp(self.b, t), (self.f * math.cos(r) + self.s * math.sin(r)).normalized()

    def point(self, ang, t):
        o, d = self.ray(ang, t); h = self.tree.ray_cast(o, d, .6); return o, d, (h[3] if h[0] else .06)


class Dome:
    """Same idea around a centre: t = elevation in degrees. For helmets, masks and hoods."""
    def __init__(self, centre, radii, bone, power=2.4):
        self.c, self.r, self.bone, self.p = Vector(centre), radii, bone, power

    def point(self, ang, el):
        a, e = math.radians(ang), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        k = sum(abs(d[i] / self.r[i]) ** self.p for i in range(3)) ** (-1 / self.p); return self.c, d, k


def _at(v, x):
    if not isinstance(v, (list, tuple)):
        return v
    k = x * (len(v) - 1); i = min(int(k), len(v) - 2); return v[i] + (v[i + 1] - v[i]) * (k - i)


# Manny's joints in metres. Designs give fixed points for this body; Armor moves them to the body in use.
REF = {"pelvis": (-0.000, -0.023, 0.959), "spine_01": (0.000, -0.020, 0.996), "spine_02": (0.000, -0.033, 1.062), "spine_03": (0.000, -0.043, 1.134), "spine_04": (-0.000, -0.037, 1.219), "spine_05": (-0.000, -0.005, 1.411), "neck_01": (-0.000, 0.016, 1.528), "neck_02": (-0.000, 0.003, 1.578), "head": (-0.000, -0.007, 1.626),
       "clavicle_l": (0.014, 0.017, 1.463), "upperarm_l": (0.190, 0.026, 1.436), "lowerarm_l": (0.350, 0.019, 1.209), "hand_l": (0.478, -0.157, 1.045),
       "thigh_l": (0.100, -0.025, 0.935), "calf_l": (0.123, -0.026, 0.503), "foot_l": (0.141, 0.010, 0.082), "ball_l": (0.158, -0.139, 0.008)}


class Armor(Builder):
    def __init__(self, suit, arm, seed=1, bevel=.0035):
        super().__init__("Armor", seed, bevel); self.arm, self.vb, self._bone, self.mir = arm, [], "pelvis", False
        bm = bmesh.new(); bm.from_mesh(suit.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); self.tree = BVHTree.FromBMesh(bm); bm.free(); self.soft = []
        self.headless = max(v.co.z for v in suit.data.vertices) < _jd(arm, "head").z - .03      # a MetaHuman body: its own head goes on top, so no helmet
        self.shift = {n: _jd(arm, n) - Vector(p) for n, p in REF.items() if n in arm.data.bones}

    def fit(self, p):
        """A point chosen on Manny, moved to the same place on this body."""
        p = Vector(p); w = {n: 1 / ((p - Vector(REF[n])).length + .02) ** 4 for n in self.shift}
        return p + sum((self.shift[n] * k for n, k in w.items()), Vector()) / sum(w.values())

    def dome(self, centre, radii, bone="head", **k):
        return Dome(Vector(centre) + self.shift[bone], radii, bone, **k)

    @contextlib.contextmanager
    def spot(self, bone, m=None):
        """Place a stiff part at a fixed spot on Manny; it moves with the bone on other bodies."""
        with self.on(bone), self.at(Matrix.Translation(self.shift[bone]) @ (m or Matrix.Identity(4))):
            yield self

    def sides(self):
        for m in (False, True):
            self.mir = m; self.m = MIRROR if m else Matrix.Identity(4); yield "r" if m else "l"
        self.mir, self.m = False, Matrix.Identity(4)

    def limb(self, a, b, bone=None, **k):
        """Always name the left side; sides() mirrors it."""
        g = lambda p: _jd(self.arm, p) if isinstance(p, str) else self.fit(p)
        return Limb(g(a), g(b), bone or a, self.tree, **k)

    @contextlib.contextmanager
    def on(self, bone):
        old, self._bone = self._bone, bone
        try:
            yield self
        finally:
            self._bone = old

    def _add(self, verts, faces, mat, edge, smooth=True):
        n = len(self.v); super()._add(verts, faces, mat, edge, smooth)
        b = self._bone; b = b[:-2] + "_r" if self.mir and b.endswith("_l") else b
        self.vb += [b] * (len(self.v) - n)

    def frame(self, limb, ang, t, off=0.0, tilt=0.0):
        """Matrix on the surface: Z points out, Y points up the limb (towards t = 0), X sideways."""
        o, d, r = limb.point(ang, t); up = -limb.d if isinstance(limb, Limb) else Vector((0, 0, 1))
        y = (up - d * up.dot(d)).normalized(); x = y.cross(d); m = Matrix((x, y, d)).transposed().to_4x4(); m.translation = o + d * (r + off)
        return m @ Matrix.Rotation(math.radians(tilt), 4, "Z")

    def shell(self, limb, ang, t, mat="ArmorA", off=.010, thick=.010, nu=4, nv=3, bevel=None, ridge=0.0):
        """Angular plate that follows the body. ang and t are (low, high); each end may be a list, which
        shapes that edge: ang=([-20,-45,-30], 60) swells in the middle. ridge lifts the centre line.
        nu, nv = facets across and along: few facets look machined, many look moulded."""
        P, D = [], []
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu, j / nv; A = _at(ang[0], v) + (_at(ang[1], v) - _at(ang[0], v)) * u; H = _at(t[0], u) + (_at(t[1], u) - _at(t[0], u)) * v
                da, dt = (_at(ang[1], v) - _at(ang[0], v)) / nu * .45, (_at(t[1], u) - _at(t[0], u)) / nv * .45
                R = max(limb.point(A + x * da, H + y * dt)[2] for x in (-1, 0, 1) for y in (-1, 0, 1)); o, d, _ = limb.point(A, H)
                P.append((o, d, R + off + ridge * (1 - abs(u * 2 - 1)))); D.append(d)
        rr = np.array([p[2] for p in P]).reshape(nv + 1, nu + 1)                # keep neighbours close, or the plate looks crumpled
        for _ in range(2):
            k = np.pad(rr, 1, mode="edge"); rr = np.maximum(rr, (k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]) / 4)
        rr = rr.ravel(); bm = bmesh.new()
        outer = [bm.verts.new(o + d * r) for (o, d, _), r in zip(P, rr)]; inner = [bm.verts.new(o + d * (r - thick)) for (o, d, _), r in zip(P, rr)]
        w = nu + 1
        for j in range(nv):
            for i in range(nu):
                a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i
                bm.faces.new((outer[a], outer[b], outer[c], outer[d])); bm.faces.new((inner[d], inner[c], inner[b], inner[a]))
        ring = list(range(w)) + [j * w + nu for j in range(1, nv + 1)] + [nv * w + i for i in range(nu - 1, -1, -1)] + [j * w for j in range(nv - 1, 0, -1)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            bm.faces.new((outer[b], outer[a], inner[a], inner[b]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
        self._bm(bm, mat, bevel, limb.bone)

    def _bm(self, bm, mat, bevel, bone):
        b = self.bevel if bevel is None else bevel
        lay = bm.faces.layers.float.new("wear")                       # real edges chip; shallow creases hardly do
        for lo, hi, off, wear in ((38, 181, b, 1.0), (9, 38, b * .6, .12)):
            es = [e for e in bm.edges if len(e.link_faces) == 2 and lo < math.degrees(e.calc_face_angle()) <= hi and not (wear < 1 and any(f[lay] for f in e.link_faces))]
            for f in bmesh.ops.bevel(bm, geom=es, offset=off, segments=2, profile=.6, affect="EDGES", clamp_overlap=True)["faces"]:
                f[lay] = max(f[lay], wear)
            bm.normal_update()
        bm.verts.index_update(); bm.faces.index_update()
        with self.on(bone):
            self._add([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], mat, [[f[lay]] * len(f.verts) for f in bm.faces])
        bm.free()

    def band(self, limb, t, width=.035, mat="Webbing", off=.003, thick=.004, tilt=0.0, n=40, soft=True):
        """Strap all the way round. soft=True lets it bend with the cloth."""
        R = np.array([limb.point(360 * i / n, _clip(t + tilt * math.cos(math.tau * i / n)))[2] for i in range(n)])
        for _ in range(3): R = np.maximum(R, (np.roll(R, 1) + np.roll(R, -1)) / 2)
        V, F, E = [], [], []; h = width / 2; b = thick * .4
        prof = [(0, -h), (thick - b, -h), (thick, -h + b), (thick, h - b), (thick - b, h), (0, h)]; k = len(prof)
        for i in range(n):
            o, d = limb.ray(360 * i / n, _clip(t + tilt * math.cos(math.tau * i / n)))
            for r, z in prof: V.append(o + d * (R[i] + off + r) + limb.d * z)
        for i in range(n):
            j = (i + 1) % n
            for q in range(k): F.append((i * k + q, j * k + q, j * k + (q + 1) % k, i * k + (q + 1) % k))
        o, d = limb.ray(0, t); f = F[2]; nrm = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]])
        if nrm.dot(d) < 0: F = [x[::-1] for x in F]
        s = len(self.v)
        with self.on(limb.bone): self._add(V, F, mat, [0, .6, 1, 1, .6, 0] * n)
        if soft: self.soft.append((s, len(self.v)))

    def strap(self, pts, width=.035, mat="Webbing", thick=.004, off=.004, steps=14, bone="spine_04", soft=True):
        """Webbing over the surface through rough points; it is pulled onto the body."""
        P = [self.fit(p) for p in pts]; path = [a.lerp(b, i / steps) for a, b in zip(P, P[1:]) for i in range(steps)] + [P[-1]]; Q, N = [], []
        for p in path:
            c, nr, _, _ = self.tree.find_nearest(p); Q.append(c + nr * off); N.append(nr)
        for _ in range(3):
            Q = [Q[0]] + [(Q[i - 1] + Q[i] * 2 + Q[i + 1]) / 4 for i in range(1, len(Q) - 1)] + [Q[-1]]; N = [N[0]] + [((N[i - 1] + N[i] + N[i + 1]) / 3).normalized() for i in range(1, len(N) - 1)] + [N[-1]]
        V, F = [], []
        for i, (q, nr) in enumerate(zip(Q, N)):
            c = self.tree.find_nearest(q); lift = (q - c[0]).dot(c[1]); q = q + c[1] * max(0, off - lift)
            t = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); x = t.cross(nr).normalized() * width / 2
            V += [q - x, q + x, q + x * .92 + nr * thick, q - x * .92 + nr * thick]
        for i in range(len(Q) - 1):
            for k in range(4): F.append((i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k))
        F += [(3, 2, 1, 0), tuple(len(V) - 4 + k for k in range(4))]; s = len(self.v)
        with self.on(bone): self._add(V, F, mat, [.3, .3, 1, 1] * len(Q))
        if soft: self.soft.append((s, len(self.v)))

    def pouch(self, limb, ang, t, size=(.08, .1, .04), mat="Webbing", flap=True, tilt=0, off=.004, buckle="Metal"):
        w, h, d = size
        with self.on(limb.bone), self.at(self.frame(limb, ang, t, off, tilt)):
            self.prism(rect(w, h, .012), d, mat, .006, back=True)
            if flap:
                self.prism(rect(w * 1.05, h * .45, .01, cy=h * .29), .006, mat, .002, z=d - .001, back=True); self.prism(rect(.022, .03, .004, cy=h * .06), .006, buckle, .0015, z=d + .003)
            for x in (-.3, .3): self.box((w * x, 0, d * .5), (.012, h * 1.02, d * 1.03), mat, .002)

    def disc(self, limb, ang, t, r=.012, h=.006, mat="Metal", off=.02, sides=16):
        with self.on(limb.bone), self.at(self.frame(limb, ang, t, off)):
            self.prism(ngon(r, sides), h, mat, h * .3); self.prism(ngon(r * .55, 6), h * .5, mat, h * .15, z=h * .9)

    def tube(self, pts, r=.008, mat="Rubber", bone="spine_04", steps=10, ribs=False):
        """Smooth hose through points (Catmull-Rom)."""
        P = [self.fit(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; path = []
        for i in range(1, len(P) - 2):
            a, b, c, d = P[i - 1:i + 3]
            for k in range(steps):
                t = k / steps; path.append(.5 * (b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3))
        path.append(P[-2])
        with self.on(bone): self.sweep(ngon(r, 12), path, mat, scale=[1.12 if ribs and i % 2 else 1 for i in range(len(path))])


def _clip(t):
    return min(.995, max(.005, t))


def assemble(name, arm, suit, armor, smooth=50):
    """Join suit and armour into one skinned mesh. Armour is stiff; soft straps take the suit's weights."""
    vb, soft = armor.vb, armor.soft; o = armor.build(smooth=smooth, grid=99, ids=True)
    src = [d.value for d in o.data.attributes["src"].data]; vb = [vb[i] for i in src]; o.data.attributes.remove(o.data.attributes["src"])
    groups = {}
    for i, b in enumerate(vb): groups.setdefault(b, []).append(i)
    isoft = {i for i, s in enumerate(src) if any(a <= s < b for a, b in soft)}
    if isoft:
        ref = o.copy(); ref.data = o.data.copy(); bpy.context.scene.collection.objects.link(ref); ref.modifiers.clear(); copy_weights(suit, ref); names = [g.name for g in ref.vertex_groups]
        w = {i: [(names[g.group], g.weight) for g in ref.data.vertices[i].groups] for i in isoft}; bpy.data.objects.remove(ref)
    for b, ids in groups.items():
        if b not in arm.data.bones: raise RuntimeError(f"no bone called {b}")
        (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i for i in ids if i not in isoft], 1.0, "REPLACE")
    for i in isoft:
        for b, x in w[i]: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i], x, "REPLACE")
    _apply(o); _active(o); suit.select_set(True); bpy.context.view_layer.objects.active = suit; bpy.ops.object.join()
    suit.name = suit.data.name = name; mw = suit.matrix_world.copy(); suit.parent = arm; suit.matrix_world = mw
    bm = bmesh.new(); bm.from_mesh(suit.data)                         # clamped bevels leave slivers, the remesh leaves strays
    bmesh.ops.dissolve_degenerate(bm, dist=2e-5, edges=bm.edges)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(suit.data); bm.free()
    m = suit.modifiers.new("Armature", "ARMATURE"); m.object = arm; return suit
