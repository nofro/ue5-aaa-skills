# The detailed look

Same cubes, same ladder of sizes, same bright palette as the classic look, but it reads as a game of today: surfaces you can almost touch, light that has a direction, and something moving in every view. It is the default. The classic flat look stays available for a retro feel or weak graphics cards.

## What makes the difference

Listed by how much each one adds. If something has to go for speed, cut from the bottom.

1. **Light.** Lumen, a softer sun, haze that the sun lights up, slow cloud shadows, part of the film curve. Leaves let light through, so trees glow at the rim against the sun.
2. **Grain made of tiny cubes.** One tiling picture with four height maps (stone, wood, leaf, fine) built from 3 cm cells. Up close, a block is made of small blocks. It never looks like a photo pasted on a cube.
3. **A soft cut on outer edges only.** Where a cube ends in the open, its rim is rounded by the light and a little darker. Where cubes touch there is no line: a rim round every cube reads as a black grid up close and vanishes further off. `mesh()` stores the open sides of each face (UV0.y), so this needs no setting up. `EdgeRound` and `EdgeLine` set the strength, 0 turns it off. Between touching cubes, tint and grain do the separating, and sides are slightly darker than tops (`SideShade`).
4. **Every cube its own tint,** about 8 % lighter or darker, a little warmer or cooler.
5. **Finer plants and rocks.** `Vox.refine()` halves the cubes and loosens the surface: single leaves stick out, stone is chipped. Outline and size stay.
6. **Lawn.** About 15,000 small clumps within 100 m, in patches, never on paths or across a step.
7. **Movement.** Trees sway slowly and grass quickly, chimneys smoke in cubes, pollen drifts through the light. All in materials; nothing is simulated.
8. **Different materials feel different.** Metal is metal, roofs shine a little, sand is dull, ice is smooth.
9. **Water** with waves, sun glints and foam in small squares along the shore.

## How it works

Every face carries its palette colour and open sides (UV0), corner shade and cube size (UV1) and its place on the cube grid (UV2). `M_VoxelDetail` draws rims, tint and grain from those, so any model made with `voxkit` gets the look for free, however it is turned. Everything small fades out with distance before it can shimmer.

| Material | For | Main settings |
|---|---|---|
| `M_VoxelDetail` | Everything solid, characters | `CubeTint`, `Grain`, `Relief`, `CornerShade`, `SideShade`, `EdgeRound`, `EdgeLine`, `EdgeWidth` |
| `MI_Wind_Tree`, `_Bush`, `_Grass` | Plants | `Sway` and `Flutter` in cm, `Tall` = height at which it moves fully, `LeafLight` |
| `MI_Smoke`, `MI_Pollen` | Instanced `SM_Cube` | `Move`, `Speed`, `Wander`, `Glow`. Copy one for fireflies, sparks, falling leaves, snow |
| `M_VoxelWaterDetail` | Sea, lakes | `Waves`, `Shore`, `Scatter`, `Absorb` |

Which ramp counts as wood, stone or metal, and how rough it is, stands in `SURFACE` in `voxkit.py`.

## Keep it voxel

- Grain stays under the cube: if you see the pattern before you see the cubes, lower `Grain`.
- No photo textures, no smooth round meshes, no realistic grass cards. New detail is made of cubes from the ladder, down to 3 cm.
- Characters keep clean faces: skin, eyes and cloth have almost no grain.
- The palette stays strong. "Modern" is not brown and grey.
- Shade must stay readable. Look under a tree and at the side of a house that faces away from the sun; if they go black, raise `sky` in the look.

## Restyling

`build(..., detail=True)` and `set_look(name, detail=True)` use the values in `DETAILED` on top of `LOOKS`. For another mood change those two tables, not the materials.

Models made before the open sides were stored have to be written and imported again, or their rims sit in the wrong places. FBX turns the second texture coordinate over on import and glTF does not: `voxrig.py` allows for that, your own exporter must too.
