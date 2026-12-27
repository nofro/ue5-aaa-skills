# Foliage and forests

Lines marked **tested** were measured on the pack's own trees (UE 5.9.0, RTX 5080, 1440p). The rest summarises Epic's Nanite Foliage documentation, read December 2026. The feature is experimental, so its settings can change with any engine update. Ask the user before turning it on in their project.

## What always holds

- Leaves are real geometry with an opaque material. Cards with see-through edges cost more under Nanite than the triangles they save.
- Trees and grass stand in instanced fields.
- Wind through World Position Offset stops at a distance (`world_position_offset_disable_distance`) and has a maximum displacement set on the material.
- Three or four different trees, turned and scaled, are enough for a forest.

## Far trees: which Nanite mode

Nanite removes triangles with distance. Leaves are small and loose, so the crown thins out and the forest looks bald. The mesh's *Shape Preservation* setting decides what happens:

| Mode | Far away | Use |
|---|---|---|
| None | Leaves vanish | Rocks, walls, trunks |
| Preserve Area | Remaining leaves grow to fill the crown | Default for plants |
| Voxelize | Crown turns into tiny voxels, about a pixel each | Dense forests with long views |

**Tested** with a field of 3,000 pines of 3,400 to 4,500 triangles: no crown went bald in any mode, the voxel forest looked a little denser and darker, and the three modes cost the same within the difference between runs (about 6 ms of GPU time for the whole scene). So for light trees like these, stay with Preserve Area. Try voxels when crowns visibly thin out, or when trees have hundreds of thousands of triangles, and measure both.

### Turning voxels on

1. Add `r.Nanite.Foliage=True` under `[/Script/Engine.RendererSettings]` in `DefaultEngine.ini` and restart the editor.
2. `M["voxelize"](["/Game/Art/SM_Pine_A", ...])` from `scripts/ue_materials.py`.

Two traps:

- **Grey trees in the game (tested).** The material needs the *Voxels* usage. The editor doesn't complain loudly; the game log says `missing usage flag Voxels`, and the whole tree is drawn in the default material. `voxelize` sets it.
- **Wind strength (from the documentation).** Voxels keep their normals in the vertex colour's alpha, which is where these skills keep wind strength. So wind must already be off at the distance where voxels begin. If trees move strangely far away, shorten the wind distance.

## Bigger steps, from the documentation only (not tested here)

- **Assemblies:** a tree is stored as a list of repeated parts (one branch used 200 times). Epic's largest example shrinks from gigabytes to tens of megabytes. Worth it for a hero tree or dozens of species, not for trees of about 4,000 triangles like ours. Parts can't contain other assemblies.
- **Dynamic Wind** plugin: bends the tree by bones on the graphics card, instead of by the material. Needs Shader Model 6, skeletal trees and wind data for each tree.
- **Procedural Vegetation Editor:** grows trees inside Unreal, with assemblies and wind data included.
- **Quixel Megaplants** on Fab: finished trees made for this system. The user adds them with their own account; check the licence shown on the item.
