"""Find z-fighting: two surfaces facing the same way in (almost) the same place, which flicker in game.

As a module, in Blender:   from zfight import find, level;  find([ob])  ->  list of places, empty = clean
On files:                  blender -b --factory-startup --python zfight.py -- Exports/*.fbx
On a whole Unreal level:   run ue_placements() inside Unreal first (see the end of this file), then
                           blender -b --factory-startup --python zfight.py -- --level placements.json Exports

Faces that point away from each other are ignored (each is hidden by the other), and so are overlaps
buried inside a solid. The gap that counts as "the same place" grows with the size of the mesh, because
Nanite rounds vertex positions more coarsely on big meshes.
"""
import glob
import json
import math
import os
import sys

try:
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
except ImportError:                                   # inside Unreal only ue_placements() is used
    bpy = None

LEAVES = ("Needles", "Leaf", "Grass", "Foliage")        # moved by wind, so two never hold the same plane
RAYS = ((0, 0), (.9, 0), (-.9, 0), (0, .9), (0, -.9))


def gap_for(size):
    """Smallest safe distance between two same-facing surfaces on a mesh of this size, in metres."""
    return min(.004, max(.0005, size * 1e-4))


def gather(objs):
    """World-space triangles of several meshes: vertices, triangles, owner (object index), material name."""
    V, F, own, mat, n = [], [], [], [], 0
    for k, o in enumerate(objs):
        me = o.data; me.calc_loop_triangles(); c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c)
        M = np.array(o.matrix_world); V.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
        if o.matrix_world.determinant() < 0:
            t = t[:, ::-1]
        F.append(t + n); n += len(me.vertices); own += [k] * len(t)
        names = [m.name if m else "-" for m in me.materials] or ["-"]
        m = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("material_index", m); mat += [names[min(i, len(names) - 1)] for i in m]
    return np.concatenate(V).astype(np.float64), np.concatenate(F), np.array(own), mat


def overlaps(V, F, tol, skip=None, spacing=None, limit=400000, seed=1):
    """Yield (triangle a, triangle b, point, distance, area) for visible same-facing overlaps.
    skip(a, b) -> True leaves a pair out."""
    P = V[F]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; N = np.cross(e1, e2); A = np.linalg.norm(N, axis=1); ok = A > 1e-9
    N[ok] /= A[ok, None]; A *= .5
    W = np.unique(np.round(V / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)[F]     # files split vertices at hard edges: compare positions, not indices
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in f) for f in F])
    size = float(np.linalg.norm(V.max(0) - V.min(0))); spacing = spacing or min(.08, max(.004, size * .008)); rng = np.random.default_rng(seed)
    count = np.where(ok, np.clip(np.ceil(A / spacing ** 2), 1, 60), 0).astype(int)
    if count.sum() > limit:                                            # keep huge foliage meshes quick
        count = np.where(rng.random(len(F)) < limit / count.sum(), count, 0)
    ids = np.repeat(np.arange(len(F)), count); first = np.r_[True, ids[1:] != ids[:-1]] if len(ids) else np.zeros(0, bool)
    a, b = rng.random(len(ids)), rng.random(len(ids)); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]; a[first], b[first] = 1 / 3, 1 / 3
    Q = P[ids, 0] + e1[ids] * a[:, None] + e2[ids] * b[:, None]
    for i, q in zip(ids.tolist(), Q.tolist()):
        n = None
        for loc, m, j, _ in tree.find_nearest_range(q, tol):
            if j == i or not ok[j]:
                continue
            if n is None:
                n = Vector(N[i]); q = Vector(q); fi = set(W[i].tolist())
            if Vector(N[j]).dot(n) < .9995 or fi & set(W[j].tolist()):
                continue
            d = loc - q; h = d.dot(n)
            if (d - n * h).length > 1e-5 + size * 1e-6 or (skip and skip(i, j)):
                continue
            # visible? look outwards from just above: hitting the back of a face means we are inside a solid
            x = n.orthogonal().normalized(); y = n.cross(x); start = q + n * (max(h, 0) + tol * 1.5); seen = False
            for u, v in RAYS:
                r = (n + x * u + y * v).normalized(); hit = tree.ray_cast(start, r)
                if hit[2] is None or Vector(N[hit[2]]).dot(r) < 0:
                    seen = True; break
            if seen:
                yield i, j, q, abs(h), A[i] / count[i]
                break


def _leaf(name):
    return any(w.lower() in name.lower() for w in LEAVES)


def find(objs, tol=None, between_only=False, most=20, strict=False):
    """Places where surfaces fight, worst first: [{at, parts, materials, gap_mm, cm2}]. Empty means clean.
    Leaves out what nobody can see: leaves, and palm-sized folds where both sides have the same material.
    strict=True reports those too."""
    objs = [o for o in objs if o.type == "MESH" and len(o.data.polygons)]
    if not objs:
        return []
    V, F, own, mat = gather(objs); size = max(max(o.dimensions) for o in objs); tol = tol or gap_for(size); cell = max(.05, size * .1); out = {}
    for i, j, q, h, area in overlaps(V, F, tol, (lambda a, b: own[a] == own[b]) if between_only else None):
        if not strict and (_leaf(mat[i]) or _leaf(mat[j])):
            continue
        k = (tuple(sorted((objs[own[i]].name, objs[own[j]].name))), tuple(sorted((mat[i], mat[j]))), tuple(round(c / cell) for c in q))
        e = out.setdefault(k, {"at": [round(c, 3) for c in q], "parts": sorted(set(k[0])), "materials": sorted(set(k[1])), "gap_mm": 0.0, "cm2": 0.0}); e["cm2"] += area * 1e4 / 2; e["gap_mm"] = max(e["gap_mm"], round(h * 1000, 2))
    small, fold = min(4.0, (size * .4) ** 2), min(40.0, (size * 2) ** 2)    # cm2
    return [dict(e, cm2=round(float(e["cm2"]), 2)) for e in sorted(out.values(), key=lambda e: -e["cm2"]) if e["cm2"] >= (0 if strict else fold if len(e["materials"]) == 1 else small)][:most]


def level(placements, folder, radius=60.0, most=40):
    """Check how the pieces of a level touch each other. placements comes from ue_placements()."""
    P = json.load(open(placements)); src = {}; objs = []; missing = set()
    for p in P:
        n = p["mesh"]
        if n not in src:
            f = os.path.join(folder, n + ".fbx"); src[n] = None
            if os.path.exists(f):
                before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f); got = [o for o in bpy.data.objects if o not in before]
                src[n] = next((o for o in got if o.type == "MESH" and not o.name.startswith("UCX_")), None)
        if src[n] is None:
            missing.add(n); continue
        o = src[n].copy(); bpy.context.scene.collection.objects.link(o); m = Matrix([p["m"][k:k + 4] for k in (0, 4, 8, 12)])
        # Unreal: centimetres, Y the other way round
        S = Matrix.Diagonal((1, -1, 1, 1)); m.translation = m.translation / 100; o.matrix_world = S @ m @ S @ src[n].matrix_world; o.name = p["label"]; objs.append(o)
    bpy.context.view_layer.update(); box = []
    for o in objs:
        c = [o.matrix_world @ Vector(b) for b in o.bound_box]; box.append((Vector([min(v[i] for v in c) for i in range(3)]), Vector([max(v[i] for v in c) for i in range(3)])))
    out, pairs, tri = [], 0, {}
    for i in range(len(objs)):
        near = [j for j in range(len(objs)) if j > i and all(box[i][0][k] <= box[j][1][k] + .004 and box[j][0][k] <= box[i][1][k] + .004 for k in range(3))]
        for j in near:
            pairs += 1; lo = [max(box[i][0][k], box[j][0][k]) - .02 for k in range(3)]; hi = [min(box[i][1][k], box[j][1][k]) + .02 for k in range(3)]
            part = []
            for k in (i, j):
                if k not in tri:
                    v, f, _, m = gather([objs[k]]); tri[k] = (v[f], np.array(m, object))
                t, m = tri[k]; keep = np.all((t.max(1) >= lo) & (t.min(1) <= hi), axis=1); part.append((t[keep], m[keep]))
            V = np.concatenate([p[0].reshape(-1, 3) for p in part]); F = np.arange(len(V)).reshape(-1, 3); own = np.repeat([0, 1], [len(p[0]) for p in part]); mat = np.concatenate([p[1] for p in part])
            if not (own == 0).any() or not (own == 1).any():
                continue
            hits = [h for h in overlaps(V, F, max(gap_for(max(objs[i].dimensions)), gap_for(max(objs[j].dimensions))), lambda a, b: own[a] == own[b], spacing=.06, limit=60000) if not _leaf(mat[h[0]]) and not _leaf(mat[h[1]])]
            area = sum(h[4] for h in hits) * 1e4 / 2
            if area >= 4:
                out.append({"parts": [objs[i].name, objs[j].name], "at": [round(c, 2) for c in hits[0][2]], "materials": sorted({mat[hits[0][0]], mat[hits[0][1]]}), "cm2": round(float(area))})
    return {"pieces": len(objs), "pairs_checked": pairs, "missing": sorted(missing), "places": sorted(out, key=lambda e: -e["cm2"])[:most]}


def ue_placements(path, skip=()):
    """Inside Unreal: write the placement of every static mesh in the open level. skip = starts of mesh
    names to leave out: trees and plants, whose crossing leaves don't matter and take long to check.
      import runpy; runpy.run_path(r"<skill>/scripts/zfight.py")["ue_placements"](r"D:/Game/placements.json")"""
    import unreal
    out = []
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = a.static_mesh_component; m = c.get_editor_property("static_mesh")
        if not m or m.get_name().startswith(tuple(skip) or "\0"):
            continue
        t = a.get_actor_transform(); s = t.scale3d; ax = [unreal.MathLibrary.get_forward_vector(t.rotation.rotator()), unreal.MathLibrary.get_right_vector(t.rotation.rotator()), unreal.MathLibrary.get_up_vector(t.rotation.rotator())]; p = t.translation
        out.append({"label": a.get_actor_label(), "mesh": m.get_name(), "m": [ax[0].x * s.x, ax[1].x * s.y, ax[2].x * s.z, p.x, ax[0].y * s.x, ax[1].y * s.y, ax[2].y * s.z, p.y, ax[0].z * s.x, ax[1].z * s.y, ax[2].z * s.z, p.z, 0, 0, 0, 1]})
    json.dump(out, open(path, "w")); return len(out)


if __name__ == "__main__" and bpy and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]; bad = 0
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if a[0] == "--level":
        r = level(a[1], a[2]); bad = len(r["places"]); print("ZFIGHT", json.dumps({k: v for k, v in r.items() if k != "places"}))
        for e in r["places"]: print("  ", json.dumps(e))
    else:
        for f in [g for p in a for g in sorted(glob.glob(p))]:
            before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f); new = [o for o in bpy.data.objects if o not in before]
            r = find([o for o in new if not o.name.startswith("UCX_")]); bad += len(r); print("ZFIGHT", os.path.basename(f), len(r), "places")
            for e in r[:6]: print("  ", json.dumps(e))
            for o in new: bpy.data.objects.remove(o)
    print("ZFIGHT_TOTAL", bad)
