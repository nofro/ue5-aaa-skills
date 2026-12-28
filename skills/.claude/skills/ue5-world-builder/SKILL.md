---
name: ue5-world-builder
description: Turn reference images, a described mood or a favourite game's look into a whole Unreal Engine 5 environment - a reusable style file, matching materials, a modular kit, terrain, vegetation, skyline and lighting - that looks high-end and still runs fast. Use whenever the user wants a game world, map, level art, biome or scene, says "make it look like this" or names a game as the visual target, wants several maps in one consistent style, or wants an existing scene restyled. Comes after ue5-map-layout (the plan) and uses ue5-hero-modeling (the models).
---

# World builder

For a world made of cubes (Cube World, Minecraft-like, voxel art) use `ue5-voxel-style` instead.

A strong game world is a small number of decisions repeated without exceptions. Write the decisions down in one **style file**, build everything against it, and measure the frame rate at every stage so that beauty never has to be taken out later.

## Ask first

For a new world: which place, which mood and time of day (offer directions if there are no pictures), what must be kept, and whether textures may be downloaded. Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how). Small or exact requests need no questions.

## Workflow

1. **Read the references** into a style sheet: [references/style-from-images.md](references/style-from-images.md). Take the palette, light, shape rules and density. Make new designs with them. Don't copy another game's maps, logos, vehicles or characters, and tell the user that this is the approach.
2. **Agree on the target:** hardware, resolution, FPS. Write the frame budget in milliseconds (1000 / FPS).
3. **What is there already?** Look in the project (`scripts/ue_inventory.py`), the user's whole Fab library (`scripts/fab_library.py`) and the free listings before building: [references/library-and-tools.md](references/library-and-tools.md). It also lists Epic's own skills and example graphs for scattering, forests and town blocks.
4. **Style file.** Copy the nearest one from `assets/` and edit it. Then set up the materials (below).
5. **Layout** from `ue5-map-layout`. If there is none, make at least a quick greybox; art on a bad layout is wasted.
6. **One finished corner first.** About 15 x 15 m, from one camera, taken all the way: kit, ground, plants, light. Compare it with the references side by side. Changing a style in one corner takes minutes, across a map it takes days.
7. **Kit.** List the pieces the map needs, 20 to 40 for most maps. Build them with `ue5-hero-modeling`.
8. **Dress the map** in the order below, then light it.
9. **Measure** from the worst cameras with `ue5-render-optimizer`. Over budget means fix it now.
10. **Polish** with `ue5-polish-pass` once the whole map stands.

`examples/example_kit.py` (32 pieces, about 10 s per half) and `examples/example_level.py` (dressing, light, cameras) are a complete worked example. For interiors there are `examples/pump_room_kit.py` (14 pieces) and `examples/pump_room_level.py`. Read the one that is closer before writing your own. When a script clears a level before rebuilding it, volumes count as `unreal.Brush` too: compare with `type(a)`, not `isinstance`, or old post process volumes pile up unseen.

## Materials and the style file

```python
import runpy
M = runpy.run_path(r"<this skill>/scripts/ue_materials.py")
M["setup"](textures=r"D:/Game/RawAssets/Textures", style=r"<this skill>/assets/style_scifi_industrial.json", root="/Game/Materials")
M["assign"](unreal.load_asset("/Game/Art/SM_Wall_A"), "/Game/Materials")     # M_Paint slot -> MI_Paint
```

`python scripts/make_textures.py <folder>` makes the seven tiling textures first (needs numpy and pillow; made from maths, so there is no licence to worry about).

Those seven are enough for painted metal and distant things. For stone, ground, brick and bark near the player, use `ue5-textures`: it finds or makes a fitting texture and gives it to a role with `skin()`.

There are two master materials: `M_Kit` for everything solid and `M_Foliage` for leaves and grass. Each role gets one instance. To restyle a world, call `make_instances` with another style file: every asset changes at once, no model is touched, and the cost stays the same. The four styles in `assets/` are examples, not the choice on offer: `scifi_industrial` and `desert_outpost` (the same level twice), `plant_room` (interior), `old_town` (European town with real textures). For anything else, from a jungle temple to a snow base or a clean office, copy the nearest and change paints, plants and light; [references/style-from-images.md](references/style-from-images.md) has starting values.

If a role is missing, add it to every style file of the project. Add a parameter to a master only when no instance can do the job, because each one is paid for on every pixel.

## Dressing order

1. **Skyline:** one huge landmark, 5 to 20 times as tall as a house, pale in the haze. It gives scale and direction.
2. **Middle:** the large structure players fight around, cliffs, tree line.
3. **Play space:** ground, path, cover, buildings. In a shooter, keep walls behind fighting spots calm, so that people stand out from them.
4. **Overhead:** cables, beams, cranes. They frame the picture and link the parts, and cost almost nothing.
5. **Clusters:** crates by doors, pipes on walls, rubble at the foot of things. Leave the running lines clear.
6. **Plants** last, thick at the edges and thin on paths. For a forest, read [references/foliage.md](references/foliage.md).

Turn and scale repeated pieces a little. Sink things into the ground. Nothing man-made should float or meet the ground in a clean line.

Then check for z-fighting between the pieces (`ue5-blender-pipeline`, "No z-fighting"). Walls that cross at a corner and kit pieces with tops at the same height are the usual causes.

## Light

Pick one clear contrast and hold it: cool haze with small warm lamps, or a warm low sun with cool shadows. Then:

- Sun low (15 to 35 degrees) and to the side or slightly behind the subject, so that shapes get a bright edge.
- Fog separates the layers. Each layer further away should be paler.
- Small warm lamps mark doors, stairs and routes. Players follow light.
- Fixed exposure while building, so that a change you see is a change you made.

**Light sources must look like sources.** A glowing flat card looks wrong at once. `scripts/ue_lights.py` makes lit windows with a room, shelves and curtains behind the glass, dark windows, and lantern glass with a flame, all opaque and cheap. Model the panes with `window_masks` (`ue5-hero-modeling`), then put a real light at each: a point light in the lantern, a rect light in front of a large window.

Settings and values: `ue5-aaa-lookdev`.

## Performance gate

Check at the finished corner, at first full dressing, and at the end. Use at least three cameras, one of them the longest view on the map.

| Rule | Why |
|---|---|
| Opaque Nanite meshes for everything static | See-through layers are what kills frame rate outdoors |
| Grass and rubble in instanced fields, never one actor each | Hundreds of actors become a few draws |
| Wind stops at a set distance (`world_position_offset_disable_distance`, 40 m in the example) | Moving leaves force shadows to be drawn again every frame |
| Shadows only on the lamps that shape a scene | The example has 4 of 6 bays shadowed; fill lights have none |
| Lamp radius as short as looks right | Overlapping radii cost, even when you can't see them |
| Two master materials | Fewer shaders, less stutter |
| One volumetric fog, distance limited | |

Keep about a third of the frame free for characters, effects and gameplay code that don't exist yet.

Measured on the example level (RTX 5080, 1440p, Epic settings, Unreal's default upscaling, UE 5.9): 4.2 to 5.6 ms of GPU time, 165 to 210 FPS; the indoor pump room takes about 4 ms, no hitches after warm-up. The old-town alley (`ue5-textures`) takes 3.7 to 4.0 ms by day or evening, capped at 120 FPS with no frame over 8.5 ms, and 5.2 ms with three armoured characters close up. In one run each, 4K took 7.6 ms and 1440p without upscaling 9.5 ms. Grass cost about 1.3 ms. Volumetric fog and 16 more animated characters were too small to tell apart from the difference between runs (about 0.5 ms). Slower cards will be well below this: measure on the card the players have.

## Report to the user

Show pictures from the game, not the editor, beside the reference. Say what matches, what doesn't yet, the frame time with hardware and settings, and what would be next.
