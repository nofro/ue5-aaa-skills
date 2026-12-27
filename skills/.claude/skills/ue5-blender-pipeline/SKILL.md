---
name: ue5-blender-pipeline
description: Get 3D assets from Blender into Unreal Engine 5 at the right size, with working collision, clean normals and an unscaled skeleton. Use for modelling, fixing, UV unwrapping, baking, rigging, exporting or importing any prop, weapon, character, animation or modular kit piece bound for UE5, for AI-generated or downloaded meshes that need cleanup, and whenever an imported asset looks wrong in Unreal (tiny, huge, rotated, black, inside out, missing collision, extra root bone, root scale 100). Pairs with ue5-aaa-lookdev (materials, levels, lighting) and ue5-render-optimizer (frame rate).
---

# Blender to Unreal asset pipeline

The goal is an asset nobody has to fix later. Most bad imports raise no error: a skeleton with a root scale of 100 looks perfect until something is attached to it. So the two scripts here measure the asset on both sides, and their reports are the evidence that it worked.

## Workflow

1. **Inspect.** Look at the objects, modifiers, materials, dimensions and unit scale before changing anything. Ask what the asset is for only if you can't tell; it decides triangle budget, pivot and collision.
2. **Clean** the mesh in Blender (below).
3. **UV and bake** if it needs its own textures: read [references/baking.md](references/baking.md).
4. **Rig** if it deforms: read [references/skeletal.md](references/skeletal.md).
5. **Export** with `scripts/prep_for_ue5.py`. Fix what it reports instead of using `--force`. It also warns when a dense mesh stores more vertices than triangles (hard edges or UV cuts on nearly every face), which makes Nanite slow.
6. **Import** with `scripts/import_to_ue5.py`. An empty `problems` list is the pass mark.
7. **Look.** Place it in a lit level beside a 180 cm mannequin and take a screenshot. Then hand over to `ue5-aaa-lookdev`.

Save the `.blend` before editing, and don't apply modifiers on the user's originals; the export script applies them to copies.

## Export

From Blender MCP, in the open scene:

```python
import runpy
result = runpy.run_path(r"<this skill>/scripts/prep_for_ue5.py")["prep"](
    name="SM_Crate", out=r"D:/MyGame/Exports", smooth=30)
```

In the background:

```bash
blender -b Crate.blend --python-exit-code 1 --python scripts/prep_for_ue5.py -- --name SM_Crate --out Exports --smooth 30
```

It exports the selected meshes, joined into one, and leaves the scene as it was. `SM_` names are static, `SK_` names are skeletal.

| Option | Use |
|---|---|
| `pivot` | `bottom` for props that stand on the floor. `origin` for doors (hinge) and held items (grip): set the object origin first. `world` for modular kit pieces, so they snap. |
| `collision` | `auto` uses hand-made `UCX_` shapes, or one hull if there are none. `parts` makes one hull per loose part (tables, shelves). `box` for crates and walls. `none` if it is never touched. |
| `smooth` | Hard-surface assets: marks edges sharper than this angle and adds weighted normals. Leave out for organic shapes or when normals were set by hand. |
| `check` | Report only. |

A single hull fills in every hollow. For a doorway, arch, or anything the player walks into or under, model the `UCX_` pieces by hand.

## Import

In the open editor, through its Python tool:

```python
import runpy
result = runpy.run_path(r"<this skill>/scripts/import_to_ue5.py")["import_asset"](
    r"D:/MyGame/Exports/SM_Crate.fbx", "/Game/Art/Props", nanite=True)
result
```

Keep that last line. The MCP tool (`PythonScriptingTools.execute_python`) returns only the value of the final expression; an assignment or a `print` comes back empty, which looks like nothing happened.

Other options: `lods=4` and `skeleton="/Game/.../SK_Mannequin"` for characters that share existing animations, and `walk_on_mesh=True` for terrain, cliffs and stairs, where the player should stand on the real surface instead of a hull.

It compares size, collision count, root bone and clip length with the Blender report. It won't replace an existing asset unless told to; ask the user before passing `replace=True`. It saves the changed assets in the target folder. The headless form is in the script's header, and writes its result to `<name>.import.json` beside the FBX. Use that only when the project isn't open in an editor, because two processes writing the same assets can corrupt them.

If the MCP server has no Python tool, use its import tools and check the same four things by hand.

## No z-fighting

Two surfaces that face the same way in the same place flicker in the game, and a still picture often hides it. Check in both places where it starts:

- **In a mesh:** the export script runs `scripts/zfight.py` and lists each place with its position, area and materials under `warnings`. Fix every one: move a surface at least 2 mm (1 cm on things seen from far away), or delete the hidden one. Check other files with `blender -b --factory-startup --python scripts/zfight.py -- "Exports/*.fbx"`.
- **Between meshes in a level:** pieces that are clean alone still fight where they overlap, mostly wall corners, floors on floors, and stairs that meet a deck. In the open editor run `runpy.run_path(r"<this skill>/scripts/zfight.py")["ue_placements"](r"D:/Game/placements.json", skip=("SM_Grass", "SM_Pine"))`, then `blender -b --factory-startup --python scripts/zfight.py -- --level D:/Game/placements.json Exports`. Offset one of each pair by 5 to 10 mm.

It leaves out leaves, which move, and palm-sized folds within one material; `find(objs, strict=True)` lists those too. The level check reads static mesh actors only, not instanced fields, Blueprints or skeletal meshes. It samples surfaces, so also move the camera slowly past large flat joins once.

## Rules that prevent silent failures

Tested by exporting from Blender 5.2 and importing into UE 5.9.

- **Skeletal FBX: export centimetres.** With ordinary settings, including "Apply Scalings: FBX All", the root bone arrives at scale 100. The script scales the data up by 100 and exports at 0.01, which gives scale 1.
- **Name the armature object exactly `Armature`.** Unreal then drops it. Any other name, such as `SK_Hero`, becomes an extra bone above the root.
- **Collision names** are `UCX_` + exact mesh name + `_01`. This works in both FBX and glTF. `UBX_`, `USP_` and `UCP_` give cheaper box, sphere and capsule shapes.
- **Y flips.** Blender +X stays +X (forward) in Unreal; Blender +Y becomes Unreal -Y.
- **Auto Smooth is gone** since Blender 4.1. Don't set `mesh.use_auto_smooth`. Use `bpy.ops.object.shade_smooth_by_angle(angle=...)` and a Weighted Normal modifier.
- **Normal maps:** Blender bakes OpenGL (+Y), Unreal reads DirectX (-Y). Flip green once, in the bake or on the Unreal texture, not both.

glTF is a good choice for simple textured static props. For skeletal meshes use the FBX route: glTF leaves the root bone rotated by 90 degrees.

**Vertex colours** are exported as linear data, so masks (wear, dirt, wind) arrive with the values they had in Blender. `ue5-hero-modeling` explains the shared `Masks` layout.

## Cleaning a mesh

- Keep a bevel under half the thickness of the part it is on. Wider ones collapse into zero-area faces, which the export script reports.
- Look for z-fighting (above), hidden interior faces, loose vertices, duplicated faces and zero-area triangles.
- Weld with care. Merging by distance can close intended splits and destroy custom normals, so use the smallest distance that works and compare before and after.
- Recalculate normals only on closed shapes. On open meshes (planes, cloth, leaves) it is a guess; check Face Orientation.
- AI-generated meshes usually need more: real-world scale, a reduced triangle count, new UVs, and lighting removed from the base colour. If one must deform, retopologize it; decimated triangles don't bend well.

## Triangle budgets

With **Nanite**, triangle count is mostly a disk and memory question. Model real bevels, and don't build LODs. Nanite suits opaque static meshes. On skeletal meshes UE 5.9 drops vertex colours with Nanite on, so use `lods=4` there if the material reads them. Translucent materials aren't supported by default. Masked materials work but cost more, so for foliage prefer modelled leaves to large alpha cards.

Without Nanite, start here and then profile:

| Asset | Triangles |
|---|---|
| Small prop | 500 - 3,000 |
| Modular piece | 1,000 - 10,000 |
| Hero prop, first-person weapon | 15,000 - 60,000 |
| Main character | 50,000 - 100,000 |

Material slots matter in both cases. Aim for one or two per prop.

## Report to the user

Say what was exported, its size in centimetres, triangle count, collision count, and anything the scripts flagged. If a step was skipped or not checked, say so.
