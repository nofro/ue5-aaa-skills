"""List the small faults of the open level. Run in the Unreal editor; it only reads.

  A = runpy.run_path(r"<skill>/scripts/ue_audit.py"); r = A["audit"](); A["show"](r)
  audit(only="Town")   looks only at actors whose label or folder contains the word

Every entry is a suspect, not a verdict. ue_fix.py repairs the common ones. Static mesh actors and lights are checked one by one; instanced
fields (grass, PCG) only for materials and Nanite; landscapes, Blueprints' inner logic and sound volume not at all.
"""
import collections
import math

import unreal

DEFAULTS = ("WorldGridMaterial", "DefaultMaterial", "BasicShapeMaterial", "DefaultLitMaterial", "M_Default", "PrototypeGrid", "MI_PrototypeGrid", "M_FlatCol")
GLOW = ("lamp", "light", "lantern", "lit", "glow", "emis", "neon", "screen", "window", "fire", "flame", "torch", "candle", "bulb", "tube", "sign", "glass")
CM = 100.0


def _prop(o, n, d=None):
    try: return o.get_editor_property(n)
    except Exception: return d


def audit(only=None, float_cm=4, sunk=.6, clutter_cm=25, max_faults=4000):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
    SM = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); F = []
    def add(rank, kind, a, why): F.append({"rank": rank, "kind": kind, "actor": a.get_actor_label() if a else "", "at_m": [round(v / CM, 1) for v in a.get_actor_location().to_tuple()] if a else None, "why": why})
    wanted = lambda a: not only or only.lower() in (a.get_actor_label() + " " + str(a.get_folder_path())).lower()
    info = {}
    def mesh_info(m):
        k = m.get_path_name()
        if k not in info:
            b = m.get_bounding_box(); s = b.max.subtract(b.min); body = _prop(m, "body_setup")
            try: simple = SM.get_simple_collision_count(m) + SM.get_convex_collision_count(m)
            except Exception: simple = -1
            info[k] = dict(size=max(s.x, s.y, s.z), tris=m.get_num_triangles(0), nanite=bool(_prop(_prop(m, "nanite_settings"), "enabled", False)), box=b, simple=simple,
                           complex=body is not None and _prop(body, "collision_trace_flag") == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        return info[k]
    glows, statics, lights = [], [], []
    for a in actors:
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.static_mesh
            if not m:
                if wanted(a): add(1, "missing mesh", a, "the mesh is empty")
                continue
            mats = [c.get_material(i) for i in range(c.get_num_materials())]
            names = " ".join([a.get_actor_label(), m.get_name()] + [x.get_name() for x in mats if x]).lower()
            if any(g in names for g in GLOW): glows.append(a.get_actor_bounds(False))
            if not wanted(a) or not _prop(c, "visible", True) or a.is_hidden_ed(): continue
            low = [x.get_name() if x else "none" for x in mats]
            if any(n == "none" or n in DEFAULTS for n in low): add(1, "placeholder material", a, ", ".join(sorted({n for n in low if n == "none" or n in DEFAULTS})))
            i = mesh_info(m)
            solid = all(x is None or x.get_blend_mode() in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED) for x in mats)
            if i["tris"] > 8000 and not i["nanite"] and solid: add(4, "dense without Nanite", a, f"{m.get_name()}: {i['tris']} triangles")
            if isinstance(a, unreal.StaticMeshActor): statics.append((a, c, m, i))
        for c in a.get_components_by_class(unreal.LightComponent):
            if not isinstance(c, unreal.SkyLightComponent) and _prop(c, "affects_world", True): lights.append((a, c))
    # contact with what is below, size, collision
    nocol = collections.defaultdict(list)
    for a, c, m, i in statics:
        s = a.get_actor_scale3d(); v = [abs(s.x), abs(s.y), abs(s.z)]
        if min(s.x, s.y, s.z) < 0: add(3, "mirrored", a, "negative scale; check the normals and collision")
        if min(v) > 0 and max(v) / min(v) > 2.5: add(3, "stretched", a, f"scale {v[0]:.2f} {v[1]:.2f} {v[2]:.2f}")
        elif max(v) > 4 or min(v) < .25: add(4, "extreme size", a, f"scale {max(v):.2f}: texture detail no longer fits")
        size = i["size"] * max(v); hits = c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION and (i["simple"] != 0 or i["complex"])
        o, e = a.get_actor_bounds(False)
        if size > 200 and not hits and e.z > 60: nocol[m.get_path_name().split(".")[0]].append((a, size))
        if 0 < size < clutter_cm and hits: add(4, "clutter with collision", a, "small enough to trip over; turn its collision off")
        if size < 400:                                     # props only: walls and roofs are held by other things
            hit, best = None, None
            for x, y in ((0, 0), (.6, .6), (-.6, .6), (.6, -.6), (-.6, -.6)):
                p = unreal.Vector(o.x + e.x * x, o.y + e.y * y, o.z - e.z + min(30.0, e.z))
                h = unreal.SystemLibrary.line_trace_single(world, p, unreal.Vector(p.x, p.y, p.z - 400), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [a], unreal.DrawDebugTrace.NONE, True)
                if h:
                    z = h.to_tuple()[4].z; gap = (o.z - e.z) - z; best = gap if best is None else min(best, gap)
            if best is None: continue
            side = any(unreal.SystemLibrary.sphere_overlap_actors(world, unreal.Vector(o.x, o.y, o.z), max(e.x, e.y, e.z) + 8, [], None, [a]) or []) if best > float_cm else False
            if best > float_cm and not side: add(2, "floats", a, f"{best:.0f} cm above what is below it")
            elif best > float_cm and best < 60 and e.z < 60: add(3, "may float", a, f"{best:.0f} cm above what is below it, but something is beside it (shelf, wall?)")
    for p, v in nocol.items(): add(2, "no collision", v[0][0], f"{p} ({len(v)} x, up to {max(x[1] for x in v) / CM:.1f} m) can be walked through")
    # copies
    same = collections.defaultdict(list)
    for a, c, m, i in statics:
        r, s = a.get_actor_rotation(), a.get_actor_scale3d(); same[(m.get_name(), round(r.yaw) % 360, round(r.pitch), round(s.x, 2), round(s.z, 2))].append((a, i))
    for (n, yaw, _, sc, _2), v in same.items():
        if len(v) >= 4 and v[0][1]["size"] * sc < 400: add(3, "same turn and size", v[0][0], f"{len(v)} x {n}, all turned {yaw} degrees")
    # lights
    far = lambda p, b: math.sqrt(sum(max(0, abs(getattr(p, k) - getattr(b[0], k)) - getattr(b[1], k)) ** 2 for k in "xyz"))
    suns, shadowed = [], 0
    for a, c in lights:
        if isinstance(c, unreal.DirectionalLightComponent): suns.append(a); continue
        rad = _prop(c, "attenuation_radius", 0); sh = _prop(c, "cast_shadows", False); shadowed += bool(sh)
        if not wanted(a): continue
        d = min((far(c.get_world_location(), g) for g in glows), default=1e9)
        if d > 120: add(2, "light without a source", a, "nothing nearby is named like a lamp, window or fire" if d > 1e8 else f"nearest thing named like a lamp or window is {d / CM:.1f} m away")
        if rad > 2500: add(4, "large light radius", a, f"{rad / CM:.0f} m")
        if isinstance(c, unreal.LocalLightComponent) and _prop(c, "mobility") == unreal.ComponentMobility.STATIC: add(4, "static light", a, "does nothing without baked lighting")
    if shadowed > 12: add(4, "many shadowed lights", None, f"{shadowed}; measure, or use MegaLights")
    # one of each
    count = lambda cls: [a for a in actors if isinstance(a, cls)]
    if len(suns) > 1: add(1, "several suns", suns[1], ", ".join(a.get_actor_label() for a in suns))
    for cls, n in ((unreal.SkyLight, "sky lights"), (unreal.SkyAtmosphere, "sky atmospheres"), (unreal.ExponentialHeightFog, "height fogs")):
        g = count(cls)
        if len(g) > 1: add(1, "several " + n, g[1], ", ".join(a.get_actor_label() for a in g))
    vols = count(unreal.PostProcessVolume); whole = [v for v in vols if _prop(v, "unbound")]
    if not vols: add(2, "no post process volume", None, "exposure and grade are the engine's defaults")
    elif len(whole) > 1 and len({_prop(v, "priority") for v in whole}) < len(whole): add(2, "several endless post process volumes", whole[1], "same priority, so which one wins is luck")
    for v in whole[:1]:
        q = v.get_editor_property("settings"); lo, hi = q.get_editor_property("auto_exposure_min_brightness"), q.get_editor_property("auto_exposure_max_brightness")
        if not (q.get_editor_property("override_auto_exposure_min_brightness") and q.get_editor_property("override_auto_exposure_max_brightness")) and not q.get_editor_property("override_auto_exposure_method"): add(3, "free exposure", v, "brightness may drift by several stops; limit it")
        elif hi - lo > 5: add(3, "wide exposure range", v, f"{lo:.1f} to {hi:.1f}")
    if not count(unreal.PlayerStart): add(1, "no player start", None, "the player appears at the world's origin")
    comps = lambda cls: sum(len(a.get_components_by_class(cls)) for a in actors)
    sound, fx = comps(unreal.AudioComponent), comps(unreal.NiagaraComponent)
    if not sound: add(3, "silent", None, "no sound source in the level")
    if not count(unreal.DecalActor): add(4, "no decals", None, "stains, cracks and signs break up large surfaces")
    if not fx: add(4, "no effects", None, "no dust, smoke or drips; fine if something else moves")
    F.sort(key=lambda f: (f["rank"], f["kind"])); by = collections.Counter(f["kind"] for f in F)
    return {"level": world.get_name(), "actors": len(actors), "checked": len(statics), "lights": len(lights), "shadowed": shadowed, "sounds": sound, "effects": fx, "count": dict(by), "faults": F[:max_faults]}


def show(r, each=5):
    names = {1: "BROKEN", 2: "SHOWS", 3: "LOOK AT IT", 4: "MINOR"}
    print(f"{r['level']}: {r['actors']} actors, {r['checked']} mesh actors checked, {r['lights']} lights ({r['shadowed']} with shadows), {r['sounds']} sounds, {r['effects']} effects")
    seen = collections.Counter()
    for f in r["faults"]:
        seen[f["kind"]] += 1
        if seen[f["kind"]] <= each: print(f"[{names[f['rank']]}] {f['kind']}: {f['actor']} {f['at_m'] or ''} - {f['why']}")
        elif seen[f["kind"]] == each + 1: print(f"    ... {r['count'][f['kind']]} x {f['kind']} in all")
