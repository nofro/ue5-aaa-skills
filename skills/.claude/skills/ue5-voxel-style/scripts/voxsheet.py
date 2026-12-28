"""Picture of finished voxel models, to look at before they go into Unreal.

  blender -b --factory-startup --python voxsheet.py -- Exports sheet.png [SM_Oak_A,SM_House_A,...] [--yaw 35] [--cols 5]
Same size in each cell, so the longest side is written in the printed list. Uses the same colours and corner shading as M_Voxel.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def material(palette_png, name="M_Voxel"):
    """The Unreal material's twin in Blender: palette colour, corner shading that deepens the colour, glow."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes.new, t.links.new; b = t.nodes["Principled BSDF"]
    u0 = N("ShaderNodeUVMap"); u0.uv_map = "UVMap"; u1 = N("ShaderNodeUVMap"); u1.uv_map = "UVMap.001"; im = N("ShaderNodeTexImage"); im.interpolation = "Closest"
    im.image = bpy.data.images.load(palette_png, check_existing=True); im.image.alpha_mode = "CHANNEL_PACKED"; L(u0.outputs[0], im.inputs[0]); x = N("ShaderNodeSeparateXYZ"); L(u1.outputs[0], x.inputs[0])
    sq = N("ShaderNodeMix"); sq.data_type = "RGBA"; sq.blend_type = "MULTIPLY"; sq.inputs[0].default_value = 1; L(im.outputs[0], sq.inputs[6]); L(im.outputs[0], sq.inputs[7])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(x.outputs[0], mx.inputs[0]); L(sq.outputs[2], mx.inputs[6]); L(im.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .15; L(im.outputs[0], b.inputs["Emission Color"]); k = N("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 6; L(im.outputs[1], k.inputs[0]); L(k.outputs[0], b.inputs["Emission Strength"])
    return m


def load(path, mat):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); o = next(x for x in set(bpy.data.objects) - before if x.type == "MESH"); o.data.materials.clear(); o.data.materials.append(mat); return o


def studio(w, h, samples=24, sky=(.55, .78, 1.0), exposure=0):
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = w, h
    try:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; s.cycles.device = "GPU"
    except Exception: pass
    s.view_settings.view_transform = "Standard"; s.view_settings.exposure = exposure; s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; bg = s.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*sky, 1); bg.inputs[1].default_value = .75
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 3.0; l.angle = .02; l.color = (1, .93, .8); o = bpy.data.objects.new("sun", l); o.rotation_euler = (math.radians(48), 0, math.radians(-38)); s.collection.objects.link(o); return s


def sheet(items, png, cols=5, yaw=35, cell=360, floor=(.36, .62, .85)):
    """items: list of lists of objects; one cell each."""
    n = len(items); cols = min(cols, n); rows = math.ceil(n / cols); s = studio(cols * cell, rows * cell); bpy.context.view_layer.update()
    pitch = math.radians(24); cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; c = bpy.data.objects.new("c", cam); s.collection.objects.link(c); s.camera = c; cam.ortho_scale = max(cols, rows) * 1.0; cam.clip_end = 1000
    c.rotation_euler = (math.pi / 2 - pitch, 0, 0); c.location = (0, -100 * math.cos(pitch), 100 * math.sin(pitch))
    fm = bpy.data.materials.new("floor"); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*floor, 1); fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    for i, obs in enumerate(items):
        P = np.array([o.matrix_world @ v.co for o in obs for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); size = max(np.hypot(*(hi - lo)[:2]) * .98, (hi - lo)[2] * 1.02); k = .8 / size
        x, zc = (i % cols - (cols - 1) / 2), ((rows - 1) / 2 - i // cols); e = bpy.data.objects.new("e", None); s.collection.objects.link(e)
        for o in obs:
            if o.parent is None: o.parent = e
        e.scale = (k,) * 3; e.rotation_euler.z = math.radians(yaw); mid = (lo + hi) / 2; a = math.radians(yaw)
        up = zc - (hi - lo)[2] * k / 2 * math.cos(pitch); y = up / math.sin(pitch)                       # move along the floor: cells stay on one ground plane
        e.location = (x - k * (mid[0] * math.cos(a) - mid[1] * math.sin(a)), y - k * (mid[0] * math.sin(a) + mid[1] * math.cos(a)), -lo[2] * k)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); bpy.context.object.data.materials.append(fm); s.render.filepath = os.path.abspath(png); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    folder, out = a[0], a[1]; info = json.load(open(folder + "/models.json")); names = a[2].split(",") if len(a) > 2 and not a[2].startswith("--") else list(info)
    bpy.ops.wm.read_factory_settings(use_empty=True); mat = material(os.path.abspath(folder + "/T_VoxelPalette.png"))
    sheet([[load(f"{folder}/{n}.glb", mat)] for n in names], out, opt("--cols", 5), opt("--yaw", 35)); print("SHEET", [(n, max(info[n]["size_m"])) for n in names])
