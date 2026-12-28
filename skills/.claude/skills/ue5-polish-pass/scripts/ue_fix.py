"""Safe repairs for what ue_audit.py found. Run in the Unreal editor, on a copy of the level.

  F = runpy.run_path(r"<skill>/scripts/ue_fix.py")
  F["solid"](["/Game/Kit/SM_Hull"])                       give meshes collision from their visible triangles
  F["trunk"](["/Game/Kit/SM_Tree"], radius=25, height=250) trees: a capsule for the trunk, leaves stay free
  F["drop"](["Crate3", "Pot2"])                            set floating props down on what is below them
  F["vary"](["Rock1", "Rock2"], turn=True, scale=.1)       break up copies: another turn and up to 10% size
Everything only reports what it would do. Pass go=True to do it; then look, and save the level yourself.
solid and trunk change the mesh asset, so every level that uses it: they save that asset. drop and vary change only actors, in one undo step.
"""
import math
import random

import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _actors(labels):
    want = set(labels); got = [a for a in EAS.get_all_level_actors() if a.get_actor_label() in want]
    missing = want - {a.get_actor_label() for a in got}
    if missing: raise RuntimeError(f"not in this level: {sorted(missing)}")
    return got


def _mesh(path):
    m = unreal.load_asset(path)
    if not isinstance(m, unreal.StaticMesh): raise RuntimeError(f"{path} is not a static mesh")
    return m


def solid(paths, go=False):
    out = []
    for p in paths:
        m = _mesh(p); b = m.get_editor_property("body_setup"); t = m.get_num_triangles(0); out.append(f"{m.get_name()}: collides with its triangles ({t})")
        if go: m.modify(); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    return out


def trunk(paths, radius=25, height=250, go=False):
    out = []
    for p in paths:
        m = _mesh(p); b = m.get_editor_property("body_setup"); g = b.get_editor_property("agg_geom")
        n = sum(len(g.get_editor_property(k)) for k in ("convex_elems", "box_elems", "sphere_elems", "sphyl_elems"))
        if n: out.append(f"{m.get_name()}: has {n} collision shapes already, left alone"); continue
        out.append(f"{m.get_name()}: capsule {radius} cm wide each way, {height} cm high at its origin")
        if go:
            m.modify(); c = unreal.KSphylElem()
            for k, v in (("center", unreal.Vector(0, 0, height / 2)), ("radius", float(radius)), ("length", float(max(1, height - 2 * radius)))): c.set_editor_property(k, v)
            g.set_editor_property("sphyl_elems", [c])
            b.set_editor_property("agg_geom", g); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT); unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    return out


def drop(labels, sink=.3, reach=400, go=False):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); out = []
    with unreal.ScopedEditorTransaction("Set props down"):
        for a in _actors(labels):
            o, e = a.get_actor_bounds(False); low = o.z - e.z; top = None
            for x, y in ((0, 0), (.6, .6), (-.6, .6), (.6, -.6), (-.6, -.6)):
                s = unreal.Vector(o.x + e.x * x, o.y + e.y * y, low + min(30.0, e.z))
                h = unreal.SystemLibrary.line_trace_single(world, s, unreal.Vector(s.x, s.y, low - reach), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [a], unreal.DrawDebugTrace.NONE, True)
                if h: z = h.to_tuple()[4].z; top = z if top is None else max(top, z)
            if top is None: out.append(f"{a.get_actor_label()}: nothing with collision below it"); continue
            d = top - sink - low; out.append(f"{a.get_actor_label()}: {d:+.1f} cm")
            if go: a.modify(); p = a.get_actor_location(); a.set_actor_location(unreal.Vector(p.x, p.y, p.z + d), False, True)
    return out


def vary(labels, turn=True, scale=.1, seed=1, go=False):
    r, out = random.Random(seed), []
    with unreal.ScopedEditorTransaction("Vary copies"):
        for a in sorted(_actors(labels), key=lambda a: a.get_actor_label()):
            yaw = r.uniform(0, 360) if turn else 0; k = 1 + r.uniform(-scale, scale); out.append(f"{a.get_actor_label()}: turn {yaw:.0f}, size x{k:.2f}")
            if go:
                a.modify(); q = a.get_actor_rotation(); s = a.get_actor_scale3d(); low = a.get_actor_bounds(False); low = low[0].z - low[1].z
                a.set_actor_rotation(unreal.Rotator(roll=q.roll, pitch=q.pitch, yaw=q.yaw + yaw), True); a.set_actor_scale3d(unreal.Vector(s.x * k, s.y * k, s.z * k))
                b = a.get_actor_bounds(False); p = a.get_actor_location(); a.set_actor_location(unreal.Vector(p.x, p.y, p.z + low - (b[0].z - b[1].z)), False, True)
    return out
