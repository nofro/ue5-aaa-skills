"""Hard-surface building blocks for Blender 4.1+ (tested on 5.2). Units are metres, Z is up.

Everything goes into one Builder, which becomes one mesh. Each part gets, for free:
  - real chamfers with a support loop, so edges catch light and shading stays clean
  - UV0 in metres (1 UV unit = 1 m), so any tiling texture has the right size
  - a "Masks" colour attribute: R = edge (paint wear), G = ambient occlusion (dirt, filled by
    finish.py), B = one random value per part (small colour shifts), A = 1

  import sys; sys.path.insert(0, r"<skill>/scripts")
  from hardsurface import Builder, T
  b = Builder("SM_Wall_A", seed=3)
  b.panels(8, 4, "Paint", split=1.4)            # an 8 x 4 m wall, front face towards -Y
  with b.at(T(2, -0.2, 1.5)):
      b.vent(1.0, 0.6)
  ob = b.build()

Front convention: wall-like parts lie in the XZ plane, centred on X, standing on z = 0,
and grow towards -Y. Move them with b.at(T(x, y, z, yaw=degrees)).
"""
import contextlib
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(_here)), "ue5-blender-pipeline", "scripts"))      # zfight.py; no "..": Windows fails on long paths


def T(x=0, y=0, z=0, yaw=0, pitch=0, roll=0, s=1):
    """Transform: roll about X, then pitch about Y, then yaw about Z (degrees), then move."""
    m = Matrix.Translation((x, y, z))
    for a, ax in ((yaw, "Z"), (pitch, "Y"), (roll, "X")):
        if a:
            m = m @ Matrix.Rotation(math.radians(a), 4, ax)
    return m @ Matrix.Scale(s, 4) if s != 1 else m


FRONT = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # 2D (x, y) -> XZ plane, height -> -Y


def rect(w, h, cut=0.0, corners="abcd", cx=0.0, cy=0.0):
    """Rectangle outline, counter-clockwise. cut = 45 degree corner cut on the listed corners
    (a = bottom left, b = bottom right, c = top right, d = top left)."""
    x, y = w / 2, h / 2
    c = min(cut, x * 0.95, y * 0.95)
    out = []
    for k, (px, py, p, q) in zip("abcd", ((-x, -y, (0, c), (c, 0)), (x, -y, (-c, 0), (0, c)),
                                          (x, y, (0, -c), (-c, 0)), (-x, y, (c, 0), (0, -c)))):
        if c > 0 and k in corners:
            out += [(px + p[0], py + p[1]), (px + q[0], py + q[1])]
        else:
            out.append((px, py))
    return [(a + cx, b + cy) for a, b in out]


def ngon(r, n, phase=0.0):
    return [(r * math.cos(phase + math.tau * i / n), r * math.sin(phase + math.tau * i / n)) for i in range(n)]


def _inset(pts, d):
    """Move every edge of a counter-clockwise outline inwards by d."""
    n, out = len(pts), []
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e0, e1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        m = n0 + n1
        k = m.dot(n0)
        m = m * (d / k) if k > 0.15 else n1 * d
        out.append((p1.x + m.x, p1.y + m.y))
    # An edge shorter than the inset turns round and folds the face over itself. Close it to a point where its neighbours meet.
    dirs = [(Vector(pts[(i + 1) % n]) - Vector(pts[i])) for i in range(n)]
    dead = [i for i in range(n) if dirs[i].length > 1e-9 and (Vector(out[(i + 1) % n]) - Vector(out[i])).dot(dirs[i]) < 0]
    if dead and n - len(dead) >= 3:
        live = [i for i in range(n) if i not in dead]; off = {i: Vector(pts[i]) + Vector((-dirs[i].y, dirs[i].x)).normalized() * d for i in live}
        for i in dead:
            a, c = (i - 1) % n, (i + 1) % n
            while a in dead: a = (a - 1) % n
            while c in dead: c = (c + 1) % n
            u, v = dirs[a], dirs[c]; det = u.x * v.y - u.y * v.x
            if abs(det) < 1e-9:
                continue
            w = off[c] - off[a]; s = (w.x * v.y - w.y * v.x) / det; q = off[a] + u * s
            k = (a + 1) % n
            while True:
                out[k] = (q.x, q.y)
                if k == c: break
                k = (k + 1) % n
    return out


def _width(pts):
    """Smallest distance from an edge to the farthest point across it: how much can be inset."""
    best = 1e9
    for i in range(len(pts)):
        a, b = Vector(pts[i - 1]), Vector(pts[i])
        e = b - a
        if e.length < 1e-6:
            continue
        nrm = Vector((-e.y, e.x)).normalized()
        best = min(best, max((Vector(p) - a).dot(nrm) for p in pts))
    return best


class Builder:
    def __init__(self, name, seed=0, bevel=0.012):
        self.name, self.bevel = name, bevel
        self.rng = random.Random(seed)
        self.v, self.f, self.fm, self.fc, self.fs = [], [], [], [], []; self.spans = []      # spans: vertices of each part
        self.mats, self.m, self.warp = [], Matrix.Identity(4), None

    # --- placement -------------------------------------------------------------------------
    @contextlib.contextmanager
    def at(self, m):
        old, self.m = self.m, self.m @ m
        try:
            yield self
        finally:
            self.m = old

    @contextlib.contextmanager
    def warped(self, fn):
        """Send every new vertex through fn(Vector) -> Vector, after placement.
        Use it to wrap flat panels around a hull or a tower."""
        old, self.warp = self.warp, fn
        try:
            yield self
        finally:
            self.warp = old

    def _mat(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def _add(self, verts, faces, mat, edge, smooth=True):
        """verts in local space; edge: one R value per vertex, or a list of lists per face corner."""
        base, m, w = len(self.v), self.m, self.warp
        flip = m.determinant() < 0
        for p in verts:
            q = m @ Vector(p)
            self.v.append(tuple(w(q) if w else q))
        mi, rnd = self._mat(mat), self.rng.random()
        for i, f in enumerate(faces):
            e = edge[i] if edge and isinstance(edge[0], (list, tuple)) else [edge[k] for k in f] if edge else [0] * len(f)
            idx = [base + k for k in f]
            if flip:
                idx.reverse(); e = list(e)[::-1]
            self.f.append(idx); self.fm.append(mi); self.fs.append(smooth)
            self.fc.append([(x, 1.0, rnd, 1.0) for x in e])
        self.spans.append((base, len(self.v)))

    # --- primitives ------------------------------------------------------------------------
    def prism(self, outline, h, mat="Metal", bevel=None, frame=None, back=False, z=0.0, taper=0.0):
        """Extrude a counter-clockwise outline from z to z+h with chamfered top edges.
        frame=FRONT makes it a wall plate. back=True also closes and chamfers the underside."""
        width = _width(outline)
        b = min(self.bevel if bevel is None else bevel, h * 0.45, width * 0.2)
        s = min(b * 2.5, width * 0.18)                       # support loop: wear fades out over it
        n = len(outline)
        top = _inset(outline, taper) if taper else outline
        rings = [(outline, z, 0.0)]
        if back:
            rings = [(_inset(outline, b), z, 1.0), (outline, z + b, 1.0)]
        if h > b * 4 + s:
            k = 1 - (b + s) / h
            mid = [(o[0] + (t[0] - o[0]) * k, o[1] + (t[1] - o[1]) * k) for o, t in zip(outline, top)]
            rings.append((mid, z + h - b - s, 0.0))
        rings += [(top, z + h - b, 1.0), (_inset(top, b), z + h, 1.0), (_inset(top, b + s), z + h, 0.0)]
        verts, edge, faces = [], [], []
        for pts, zz, e in rings:
            verts += [(p[0], p[1], zz) for p in pts]; edge += [e] * n
        for r in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append((r * n + i, r * n + j, r * n + n + j, r * n + n + i))
        last = (len(rings) - 1) * n
        faces.append(tuple(range(last, last + n)))
        if back:
            faces.append(tuple(range(n - 1, -1, -1)))
        if frame is not None:
            with self.at(frame):
                self._add(verts, faces, mat, edge)
        else:
            self._add(verts, faces, mat, edge)

    def box(self, c, size, mat="Metal", bevel=None, cut=0.0):
        """Box centred on c. All edges are chamfered."""
        with self.at(T(c[0], c[1], c[2] - size[2] / 2)):
            self.prism(rect(size[0], size[1], max(cut, min(size[0], size[1], size[2]) * 0.06)), size[2], mat, bevel, back=True)

    def plate(self, outline, h, mat="Paint", bevel=None, y=0.0):
        """Wall plate: outline in X/Z, thickness h towards -Y."""
        self.prism(outline, h, mat, bevel, frame=T(0, -y, 0) @ FRONT)

    def sweep(self, profile, path, mat="Metal", up=(0, 0, 1), closed=False, edge=0.0, scale=None):
        """Run a counter-clockwise 2D profile along a path of points (no twisting)."""
        P = [Vector(p) for p in path]
        n, k, verts, faces, ev = len(P), len(profile), [], [], []
        t = (P[1] - P[0]).normalized()
        x = t.cross(Vector(up))
        x = (x if x.length > 1e-3 else t.cross(Vector((1, 0, 0)))).normalized()
        for i in range(n):
            a = P[i] - P[i - 1] if i else (P[0] - P[-1] if closed else P[1] - P[0])
            c = P[(i + 1) % n] - P[i] if i < n - 1 or closed else a
            t2 = (a.normalized() + c.normalized())
            t2 = t2.normalized() if t2.length > 1e-4 else c.normalized()
            x = (x - t2 * x.dot(t2)).normalized()
            y = x.cross(t2)
            mitre = 1 / max(0.5, a.normalized().dot(t2))
            s = scale[i] if scale else 1.0
            verts += [P[i] + x * p[0] * s * mitre + y * p[1] * s for p in profile]
            ev += [edge] * k
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for q in range(k):
                r = (q + 1) % k
                faces.append((i * k + r, i * k + q, j * k + q, j * k + r))
        if not closed:
            faces += [tuple(range(k)), tuple((n - 1) * k + q for q in range(k - 1, -1, -1))]
        self._add(verts, faces, mat, ev)

    def lathe(self, prof, mat="Metal", sides=32, frame=None, arc=360.0):
        """Spin (radius, z) points around Z. List them from the bottom up on the outside."""
        full = arc >= 360
        cols, m = (sides if full else sides + 1), len(prof)
        pts, ev = [], []
        for i in range(m):                                     # chamfer every hard corner of the profile
            p = Vector(prof[i])
            if 0 < i < m - 1 and p.x > 1e-5:
                a, c = Vector(prof[i - 1]) - p, Vector(prof[i + 1]) - p
                if a.length > 1e-6 and c.length > 1e-6 and abs(a.normalized().dot(c.normalized())) < 0.94:
                    d = min(self.bevel, a.length * 0.16, c.length * 0.16)              # 3 d from both ends must fit
                    pts += [p + a.normalized() * d * 3, p + a.normalized() * d, p + c.normalized() * d, p + c.normalized() * d * 3]
                    ev += [0, 1, 1, 0]
                    continue
            pts.append(p); ev.append(0)
        k, verts, edge, faces = len(pts), [], [], []
        for i in range(cols):
            a = math.radians(arc) * i / sides
            verts += [(p.x * math.cos(a), p.x * math.sin(a), p.y) for p in pts]; edge += ev
        for i in range(sides):
            j = (i + 1) % cols
            for q in range(k - 1):
                f = [i * k + q, j * k + q, j * k + q + 1, i * k + q + 1]
                if pts[q].x < 1e-5:
                    f.pop(1)
                elif pts[q + 1].x < 1e-5:
                    f.pop(2)
                faces.append(tuple(f))
        if frame is not None:
            with self.at(frame):
                self._add(verts, faces, mat, edge)
        else:
            self._add(verts, faces, mat, edge)

    # --- parts -----------------------------------------------------------------------------
    def bolt(self, x, z, r=0.02, y=0.0, mat="Metal", sides=6):
        with self.at(T(x, -y, z) @ FRONT):
            self.prism(ngon(r * 1.5, 12), r * 0.35, mat, r * 0.15)
            self.prism(ngon(r, sides, self.rng.random()), r * 0.7, mat, r * 0.2, z=r * 0.3)

    def pipe(self, points, r=0.06, mat="Metal", bend=None, sides=16, flange=None):
        """Pipe through points with rounded bends. flange = spacing of collars in metres."""
        P = [Vector(p) for p in points]
        bend = bend or r * 2.5
        path = [P[0]]
        for i in range(1, len(P) - 1):
            a, c = P[i - 1] - P[i], P[i + 1] - P[i]
            d = min(bend, a.length * 0.45, c.length * 0.45)
            s, e = P[i] + a.normalized() * d, P[i] + c.normalized() * d
            path += [s.lerp(P[i], t).lerp(P[i].lerp(e, t), t) for t in (0, .17, .34, .5, .66, .83, 1)]
        path.append(P[-1])
        self.sweep(ngon(r, sides), path, mat)
        if flange:
            for a, c in zip(P, P[1:]):
                L = (c - a).length
                for i in range(int(L / flange) + 1):
                    p = a.lerp(c, min(0.98, max(0.02, i * flange / L)))
                    q = (c - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
                    with self.at(Matrix.Translation(p) @ q @ T(0, 0, -r * 0.35)):
                        self.prism(ngon(r * 1.35, sides), r * 0.7, mat, r * 0.12, back=True)

    def cable(self, a, c, sag=0.6, r=0.02, mat="Rubber", n=20, sides=8):
        """A hanging cable. Real cables sag: roughly 5 to 10 percent of their length."""
        a, c = Vector(a), Vector(c)
        self.sweep(ngon(r, sides), [a.lerp(c, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], mat)

    def vent(self, w, h, mat="Metal", depth=0.08, slats=None):
        f = min(w, h) * 0.09
        self.plate(rect(w, f, 0, cy=f / 2), depth, mat); self.plate(rect(w, f, 0, cy=h - f / 2), depth, mat)
        for s in (-1, 1):
            self.plate(rect(f, h, 0, cx=s * (w - f) / 2, cy=h / 2), depth * 1.001, mat)
        self.plate(rect(w - f, h - f, cy=h / 2), 0.004, "Dark", 0.001)
        n = slats or max(3, int(h / 0.07)); step = (h - 2 * f) / n
        for i in range(n):
            with self.at(T(0, -depth * 0.35, f + step * (i + 0.5), roll=-38)):
                self.box((0, 0, 0), (w - 2 * f, step * 0.95, 0.008), mat, 0.002)

    def panels(self, w, h, mat="Paint", split=1.2, gap=0.018, depth=(0.03, 0.09), detail=0.6, max_edge=None, trim="Metal", bolts=True):
        """Break a w x h wall into uneven plates: the main cure for big blank surfaces.
        split = typical plate size; detail = share of plates that get an inset, vent, hatch or bolts.
        max_edge cuts plates into a grid with cells no larger than this; needed with warped().
        mat may be a list: each plate picks one, so repeat a name to make it more common."""
        r = self.rng
        pick = mat if isinstance(mat, (list, tuple)) else [mat]
        self.plate(rect(w, h, cy=h / 2), 0.012, "Dark", 0.001) if not max_edge else self._grid(rect(w, h, cy=h / 2), 0.012, "Dark", max_edge)
        cells, stack = [], [(-w / 2, 0.0, w, h)]
        while stack:
            x, z, cw, ch = stack.pop()
            big = max(cw / 1.35, ch)
            if big > split * (0.75 + r.random()) and big > split * 0.6:
                t = r.choice((0.33, 0.5, 0.5, 0.62, 0.7))
                if cw / 1.35 > ch:
                    stack += [(x, z, cw * t, ch), (x + cw * t, z, cw * (1 - t), ch)]
                else:
                    stack += [(x, z, cw, ch * t), (x, z + ch * t, cw, ch * (1 - t))]
            else:
                cells.append((x, z, cw, ch))
        for x, z, cw, ch in cells:
            mat = r.choice(pick)
            pw, ph, cx, cz = cw - gap, ch - gap, x + cw / 2, z + ch / 2
            d, small = r.uniform(*depth), min(pw, ph)
            cut = small * r.choice((0, 0, 0, 0.12, 0.2))
            out = rect(pw, ph, cut, r.choice(("abcd", "ac", "bd", "c", "a")), cx, cz)
            if max_edge:
                self._grid(out, d, mat, max_edge)
            else:
                self.plate(out, d, mat)
            if small < 0.25 or r.random() > detail:
                continue
            k = r.random()
            if k < 0.42 and bolts:
                m = min(0.09, small * 0.12)
                nx = max(2, round((pw - 2 * m) / 0.7) + 1)
                for i in range(nx):
                    bx = cx - pw / 2 + m + (pw - 2 * m) * i / (nx - 1)
                    for bz in (cz - ph / 2 + m, cz + ph / 2 - m):
                        self.bolt(bx, bz, 0.016, d - 0.001, trim)
            elif k < 0.74:
                q = r.uniform(0.62, 0.8)
                o2 = rect(pw * q, ph * q, small * 0.1, "abcd", cx, cz)
                self._grid(o2, 0.018, mat, max_edge, d - 0.001) if max_edge else self.plate(o2, 0.018, mat, y=d - 0.001)
            elif k < 0.88 and small > 0.4:
                vw, vh = min(pw * 0.6, 0.9), min(ph * 0.45, 0.5)
                with self.at(T(cx, -d, cz - vh / 2)):
                    self.vent(vw, vh, trim, 0.05)
            else:
                n = r.randint(2, 4)
                for i in range(n):
                    self.plate(rect(pw * 0.7, min(0.05, ph * 0.06), 0, cx=cx, cy=cz + (i - (n - 1) / 2) * min(0.14, ph * 0.16)), 0.025, trim, y=d - 0.001)

    def _grid(self, outline, h, mat, cell, y=0.0):
        """Plate cut into cells so that it can bend. The outline's bounding box is used."""
        xs, zs = [p[0] for p in outline], [p[1] for p in outline]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        b = min(self.bevel, h * 0.45); s = b * 2.5
        def cuts(a, c):
            n = max(1, math.ceil((c - a - 2 * (b + s)) / cell))
            return [a, a + b, a + b + s] + [a + b + s + (c - a - 2 * (b + s)) * i / n for i in range(1, n)] + [c - b - s, c - b, c]
        X, Z = cuts(x0, x1), cuts(z0, z1); nx, nz = len(X), len(Z)
        verts, edge, faces = [], [], []
        for j, z in enumerate(Z):
            for i, x in enumerate(X):
                rim = min(i, nx - 1 - i, j, nz - 1 - j)
                verts.append((x, -y - (h - b if rim == 0 else h), z)); edge.append(1.0 if rim <= 1 else 0.0)
        for j in range(nz - 1):
            for i in range(nx - 1):
                a = j * nx + i; faces.append((a, a + 1, a + nx + 1, a + nx))
        ring = [i for i in range(nx)] + [j * nx + nx - 1 for j in range(1, nz)] + [(nz - 1) * nx + i for i in range(nx - 2, -1, -1)] + [j * nx for j in range(nz - 2, 0, -1)]
        base = len(verts)
        for k in ring:
            verts.append((verts[k][0], -y, verts[k][2])); edge.append(0)
        for k in range(len(ring)):
            q = (k + 1) % len(ring); faces.append((ring[q], ring[k], base + k, base + q))
        self._add(verts, faces, mat, edge)

    def ibeam(self, a, c, w=0.3, h=0.4, t=0.04, mat="Metal", up=(0, 0, 1)):
        x, y = w / 2, h / 2
        q = t / 2
        self.sweep([(-x, -y), (x, -y), (x, -y + t), (q, -y + t), (q, y - t), (x, y - t), (x, y), (-x, y), (-x, y - t), (-q, y - t), (-q, -y + t), (-x, -y + t)],
                   [a, c], mat, up)

    def truss(self, a, c, size=0.5, r=0.035, mat="Metal", bays=None):
        """Square lattice girder from a to c."""
        a, c = Vector(a), Vector(c)
        t = (c - a).normalized(); L = (c - a).length
        x = t.cross(Vector((0, 0, 1))); x = (x if x.length > 1e-3 else Vector((1, 0, 0))).normalized(); y = x.cross(t)
        n = bays or max(1, round(L / size))
        cs = [x * sx * size / 2 + y * sy * size / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in cs:
            self.sweep(ngon(r, 8), [a + k, c + k], mat)
        for i in range(n):
            p, q = a + t * L * i / n, a + t * L * (i + 1) / n
            for j in range(4):
                u, v = cs[j], cs[(j + 1) % 4]
                self.sweep(ngon(r * 0.65, 6), [p + (u if i % 2 else v), q + (v if i % 2 else u)], mat)
                self.sweep(ngon(r * 0.55, 6), [p + u, p + v], mat)

    def railing(self, points, h=1.05, mat="Hazard", spacing=1.4):
        P = [Vector(p) for p in points]; up = Vector((0, 0, 1))
        for k in (1.0, 0.55):
            self.pipe([p + up * h * k for p in P], 0.024 if k == 1 else 0.016, mat, 0.08, 10)
        for a, c in zip(P, P[1:]):
            n = max(1, round((c - a).length / spacing))
            for i in range(n + 1):
                p = a.lerp(c, i / n)
                self.sweep(ngon(0.022, 8), [p, p + up * h], mat); self.box(p + up * 0.01, (0.12, 0.12, 0.02), mat, 0.003)
            d = (c - a).normalized(); y = math.degrees(math.atan2(d.y, d.x))
            with self.at(Matrix.Translation(a.lerp(c, 0.5)) @ T(0, 0, 0.07, yaw=y)):
                self.box((0, 0, 0), ((c - a).length, 0.012, 0.12), mat, 0.003)

    def stairs(self, w, rise, step=0.17, run=0.28, mat="Metal", rail="Hazard"):
        """Climbs towards +Y, first tread at the origin."""
        n = max(1, round(rise / step)); step = rise / n
        for i in range(n):
            self.box((0, run * (i + 0.5), step * (i + 1) - 0.02), (w, run * 1.05, 0.04), mat, 0.006)
        for s in (-1, 1):
            with self.at(Matrix(((0, 0, 1, s * w / 2 - 0.025), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
                self.prism([(0, -0.18), (0.28, -0.18), (run * n, rise - 0.22), (run * n, rise), (0, step)], 0.05, mat, 0.008, back=True)
            if rail:
                self.railing([(s * (w / 2 + 0.05), 0.1, step), (s * (w / 2 + 0.05), run * n, rise)], 1.0, rail)

    def lamp(self, mat="Metal", glow="Glow", size=0.35):
        """Bulkhead lamp on a wall. Put a real light just in front of it in Unreal."""
        self.plate(rect(size * 1.2, size * 0.7, size * 0.12, cy=0), 0.05, mat)
        self.plate(rect(size * 0.95, size * 0.4, size * 0.08, cy=0), 0.04, glow, y=0.05)
        for x in (-0.3, 0, 0.3):
            self.box((x * size, -0.105, 0), (0.014, 0.05, size * 0.5), mat, 0.003)
        with self.at(T(0, -0.05, size * 0.33)):
            self.box((0, -0.07, 0), (size * 1.25, 0.2, 0.02), mat, 0.004)

    def container(self, L=6.0, w=2.4, h=2.6, mat="Paint", frame="Metal"):
        """Ribbed cargo container, standing on z = 0, long side along X."""
        for y in (-w / 2, w / 2):
            for x in (-L / 2, L / 2):
                self.box((x, y, h / 2), (0.16, 0.16, h), frame)
            for z in (0.09, h - 0.09):
                self.box((0, y, z), (L, 0.13, 0.18), frame)
        for x in (-L / 2, L / 2):
            for z in (0.09, h - 0.09):
                self.box((x, 0, z), (0.13, w, 0.18), frame)
        for x in (-L / 2, L / 2):
            for y in (-w / 2, w / 2):
                for z in (0.09, h - 0.09):
                    self.box((x, y, z), (0.2, 0.2, 0.2), frame, 0.015)
        self.box((0, 0, h - 0.08), (L, w, 0.05), mat); self.box((0, 0, 0.15), (L, w, 0.05), mat)
        for yaw, ln, off in ((0, L, w / 2), (180, L, w / 2), (90, w, L / 2), (270, w, L / 2)):
            with self.at(T(yaw=yaw) @ T(0, -off + 0.05, 0.15)):
                self.plate(rect(ln, h - 0.3, cy=(h - 0.3) / 2), 0.01, mat, 0.002)
                n = max(3, round(ln / 0.3))
                for i in range(n):
                    self.plate(rect(ln / n * 0.55, h - 0.42, 0, cx=-ln / 2 + ln * (i + 0.5) / n, cy=(h - 0.3) / 2), 0.045, mat, 0.014, y=0.009)

    def hvac(self, w=1.2, d=0.9, h=1.0, mat="Paint", trim="Metal"):
        """Rooftop machine: vented box with a fan, feet and a pipe."""
        for x in (-1, 1):
            self.box((x * w * 0.38, 0, 0.04), (0.1, d, 0.08), trim)
        self.box((0, 0, 0.08 + h / 2), (w, d, h), mat, 0.02)
        with self.at(T(0, -d / 2, 0.08 + h * 0.14)):
            self.vent(w * 0.8, h * 0.6, trim, 0.05)
        with self.at(T(0, d / 2, 0.08 + h * 0.14, yaw=180)):
            self.vent(w * 0.8, h * 0.6, trim, 0.05)
        r = min(w, d) * 0.36
        with self.at(T(0, 0, 0.08 + h)):
            self.lathe([(r * 1.1, 0), (r * 1.1, 0.08), (r * 0.95, 0.08), (r * 0.95, 0.0)], trim, 28)
            self.prism(ngon(r * 0.95, 28), 0.006, "Dark", 0.001)
            for i in range(7):
                with self.at(T(0, 0, 0.03, yaw=i * 360 / 7) @ T(r * 0.5, 0, 0, roll=28)):
                    self.box((0, 0, 0), (r * 0.8, r * 0.3, 0.008), trim, 0.002)
            self.prism(ngon(r * 0.2, 16), 0.06, trim)
        self.pipe([(w / 2 - 0.02, d * 0.25, h * 0.7), (w / 2 + 0.16, d * 0.25, h * 0.7), (w / 2 + 0.16, d * 0.25, 0)], 0.035, trim)

    def text(self, s, size=1.0, mat="Decal", depth=0.006, align="CENTER", font=None):
        """Raised lettering on a wall, baseline at z = 0. depth is small so it reads as paint."""
        cu = bpy.data.curves.new("txt", "FONT"); cu.body = s; cu.size = size; cu.extrude = depth / 2; cu.align_x = align; cu.resolution_u = 3
        if font:
            cu.font = bpy.data.fonts.load(font, check_existing=True)
        ob = bpy.data.objects.new("txt", cu); bpy.context.scene.collection.objects.link(ob)
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        with self.at(FRONT):
            self._add([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons], mat, None, smooth=False)
        bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)

    # --- output ----------------------------------------------------------------------------
    def face_out(self):
        """Turn closed parts that are inside-out (a clockwise outline, say): Unreal would not draw them."""
        turned, i = 0, 0
        for a, c in self.spans:
            j = i
            while j < len(self.f) and a <= self.f[j][0] < c: j += 1
            fs = self.f[i:j]; edges = {}
            for f in fs:
                for p, q in zip(f, f[1:] + f[:1]): edges[(p, q)] = edges.get((p, q), 0) + 1
            if fs and all((q, p) in edges for p, q in edges):
                o = Vector(self.v[a]); vol = 0.0
                for f in fs:
                    p = Vector(self.v[f[0]]) - o
                    for k in range(1, len(f) - 1): vol += p.dot((Vector(self.v[f[k]]) - o).cross(Vector(self.v[f[k + 1]]) - o))
                if vol < 0:
                    turned += 1
                    for k in range(i, j): self.f[k] = self.f[k][::-1]; self.fc[k] = self.fc[k][::-1]
            i = j
        if turned: print(f"{self.name}: turned {turned} inside-out parts")
        return turned

    def settle(self, rounds=14):
        """Parts that share a visible surface would flicker (z-fighting). Swell the smaller one of each
        pair by a hair, again until none are left. Returns what is left, normally nothing."""
        try:
            import zfight
        except ImportError as e:
            raise RuntimeError("zfight.py from the ue5-blender-pipeline skill is needed to keep surfaces from flickering. "
                               "Keep the skill folders side by side, or call build(settle=False)") from e
        P = np.array(self.v, float); tri, face = [], []
        for k, f in enumerate(self.f):
            for a in range(1, len(f) - 1): tri.append((f[0], f[a], f[a + 1])); face.append(k)
        # triangle fans go wrong on hollow outlines, so let Blender cut those
        big = [k for k, f in enumerate(self.f) if len(f) > 4]
        if big:
            from mathutils.geometry import tessellate_polygon
            b = set(big); keep = [i for i, k in enumerate(face) if k not in b]; tri = [tri[i] for i in keep]; face = [face[i] for i in keep]
            for k in big:
                f = self.f[k]; n = np.zeros(3)
                for a in range(len(f)): n += np.cross(P[f[a]], P[f[(a + 1) % len(f)]])
                for t in tessellate_polygon([[Vector(P[i]) for i in f]]):
                    t = [f[i] for i in t]; tri.append(t if np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), n) > 0 else t[::-1]); face.append(k)
        F = np.array(tri); owner = np.zeros(len(P), int)
        for k, (a, c) in enumerate(self.spans): owner[a:c] = k
        size = [float(np.prod(np.sort(np.ptp(P[a:c], axis=0))[1:])) if c > a else 0 for a, c in self.spans]; tol = zfight.gap_for(float(np.ptp(P, axis=0).max())) * 1.5; own = owner[F[:, 0]]; left = []
        clean = 0
        for r in range(rounds):
            left = [h for h in zfight.overlaps(P, F, tol, lambda a, b: own[a] == own[b], seed=r)]
            move = {}
            for i, j, *_ in left:
                a, b = int(own[i]), int(own[j]); a, b = (a, b) if (size[a], a) > (size[b], b) else (b, a); move[b] = move.get(b, 0) + 1
            clean = 0 if move else clean + 1
            if clean == 3:                                            # three clean looks at different points
                break
            if not move:
                continue
            C = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); C /= np.linalg.norm(C, axis=1)[:, None] + 1e-15; N = np.zeros_like(P)
            for a in range(3): np.add.at(N, F[:, a], C)
            N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
            for b in move: a, c = self.spans[b]; P[a:c] += N[a:c] * tol * (1.2 + .4 * (b % 5))
        self.v = [tuple(p) for p in P]
        return left

    def build(self, smooth=60.0, collection=None, grid=None, settle=True, ids=False):
        """Make the object: UVs in metres, masks, materials, clean normals.
        grid = spacing of extra cuts through large faces (default: size / 8, 0.12 to 0.75 m). The masks
        live on vertices, so a big face with corners hidden inside a post would turn black without them."""
        self.face_out()
        if settle:
            left = self.settle()
            if left: print(f"{self.name}: {len(left)} z-fighting samples could not be separated, first at {tuple(round(c, 3) for c in left[0][2])}")
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(bpy.data.materials.get("M_" + m) or bpy.data.materials.new("M_" + m))
        me.polygons.foreach_set("material_index", self.fm)
        me.polygons.foreach_set("use_smooth", self.fs)
        col = me.color_attributes.new("Masks", "FLOAT_COLOR", "CORNER")
        col.data.foreach_set("color", [x for f in self.fc for c in f for x in c])
        me.color_attributes.active_color = col
        if ids:                                                        # remember which vertex came from where
            me.attributes.new("src", "INT", "POINT").data.foreach_set("value", range(len(self.v)))
        me.update()
        _cut_grid(me, grid)
        box_uv(me)
        ob = bpy.data.objects.new(self.name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        clean_normals(ob, smooth)
        return ob


def _cut_grid(me, grid=None):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    g = grid or min(0.75, max(0.12, max(h - l for h, l in zip(hi, lo)) / 8))
    for i in range(3):
        n = int((hi[i] - lo[i]) / g)
        for k in range(1, n + 1):
            c = lo[i] + (hi[i] - lo[i]) * k / (n + 1)
            es = [e for e in bm.edges if (e.verts[0].co[i] - c) * (e.verts[1].co[i] - c) < 0 and e.calc_length() > g * 0.8]
            fs = {f for e in es for f in e.link_faces}
            if fs:
                geom = list(fs) + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})
                p, q = [0, 0, 0], [0, 0, 0]; p[i], q[i] = c, 1
                bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=p, plane_no=q)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)      # corners that closed to a point
    bm.to_mesh(me); bm.free()


def box_uv(me, scale=1.0):
    """UV0 in metres, projected along each face's main axis. V is up on walls."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    co, out = me.vertices, [0.0] * (len(me.loops) * 2)
    for p in me.polygons:
        n = p.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            v = co[me.loops[li].vertex_index].co
            u, w = ((v.y if n.x > 0 else -v.y), v.z) if a == 0 else ((-v.x if n.y > 0 else v.x), v.z) if a == 1 else (v.x, v.y)
            out[li * 2], out[li * 2 + 1] = u * scale, w * scale
    uv.data.foreach_set("uv", out)


def clean_normals(ob, angle=60.0):
    """Sharp above the angle, area-weighted normals below it. 45 degree chamfers stay smooth."""
    me = ob.data
    me.set_sharp_from_angle(angle=math.radians(angle))
    m = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); m.keep_sharp = True; m.weight = 60
