---
name: ue5-voxel-style
description: Make Unreal Engine 5 games in a colourful voxel style in the spirit of Cube World, either as a modern detailed look (fine grain, swaying grass, rich light) or classic and flat. Models props and characters from small cubes in code, rigs and animates them, generates whole landscapes (meadow, autumn, canyon, snow) with a village, and sets up materials, sky and light in Unreal. Use whenever the user mentions voxels, voxel art, cubes or blocks as a look, Cube World, Minecraft-like, Trove, Crossy Road or MagicaVoxel (.vox files), or wants a blocky, toy-like world or character, even if they only say "make it look like it is built from cubes". Not for Nanite's voxel setting on realistic trees (ue5-world-builder).
---

# Voxel style

Everything is built from cubes in code, so a tree takes 15 lines and a new hero takes one function. The look comes from few things done strictly: **a ladder of cube sizes, strong colours, shaded corners, coloured haze.** [references/look.md](references/look.md) has the rules and the measured colours: read it before designing anything.

There are two finishes for the same models and worlds:

| Finish | Looks like | Use it for |
|---|---|---|
| **Detailed** (default) | A voxel game of today: cubes with fine grain and softly cut outer edges, loose leaves, lawns and trees in the wind, smoke, sunlit haze | Almost everything. Read [references/detailed.md](references/detailed.md) |
| **Classic** | Flat colours only, like the games of 2013 | Retro on purpose, very weak graphics cards, a quick first look |

Make original designs. Cube World is the reference for the style, not a source of models, names, races or interface. Tell the user that this is the approach.

This style replaces parts of the other skills: no texture downloads, no modelled bevels or wear (`ue5-hero-modeling`, `ue5-textures`), a fixed exposure instead of real lux values (`ue5-aaa-lookdev`), and quads with hard edges are right here. Map planning, polish, export checks and frame-time work stay the same.

## Ask first

Read `GameBrief.md` and the project, then ask what is still open, in one round with ready choices (`ue5-game-brief`):

1. **What kind of world?** Meadow with a village / autumn forest / desert canyon / snow / an own idea or a mix
2. **How is it played?** Third person / first person / from above. It sets how much detail props and characters get
3. **Fixed or endless, and can players dig and build?** Fixed is ready to use. Endless or diggable needs C++ work first: say so, see [references/playable.md](references/playable.md)
4. **Who lives there?** The hero in one line, and two or three creatures
5. **Detailed or classic finish?** Recommend detailed; show the two sample pictures if they are at hand
6. **How do players take a half-metre step?** Walk up smoothly / jump. Ask only if there is no character yet

"Just make something" is an answer: meadow, third person, fixed, detailed, and say so in the report.

## Workflow

Needs Python with numpy; without it, run the same scripts through Blender (`blender -b --factory-startup --python x.py -- args`). Characters need Blender and the `ue5-blender-pipeline` skill beside this one.

1. **Props.** `python scripts/example_models.py Exports/Props --detail` writes 61 finished models (without `--detail`: 51 simpler ones for the classic finish). Look at them: `blender -b --factory-startup --python scripts/voxsheet.py -- Exports/Props sheet.png --cols 9`. Copy the functions into the project's own file, change them, add what the game needs.
2. **World.** `python scripts/voxworld.py Exports/Meadow --biome meadow --seed 7`. Try three or four seeds and look at each before choosing; a seed takes seconds. New biomes are one entry in the `BIOMES` table.
3. **Characters.** `blender -b --factory-startup --python-exit-code 1 --python scripts/voxrig.py -- scripts/example_characters.py Exports/Characters --sheet heroes.png` writes eight rigged characters with Idle, Run, Attack and Jump, and a picture of all poses.
4. **Into Unreal**, with the editor open:

```python
import runpy
V = runpy.run_path(r"<this skill>/scripts/ue_voxel.py"); P = r"D:/Game/Exports"
V["setup"](png=P + "/Props/T_VoxelPalette.png"); V["setup_detail"](P + "/Props")
V["import_folder"](P + "/Props", "/Game/Voxel/Props")
V["import_folder"](P + "/Meadow", "/Game/Voxel/Meadow", limit=12)        # repeat until "left" is 0: about 2 minutes in all
V["build"]("/Game/Maps/L_Meadow", P + "/Meadow", "/Game/Voxel/Meadow", "/Game/Voxel/Props", look="noon", detail=True)
V["check_ground"](P + "/Props")                                                    # must list nothing
I = runpy.run_path(r"<skills>/ue5-blender-pipeline/scripts/import_to_ue5.py")["import_asset"]
I(P + "/Characters/SK_Ranger.fbx", "/Game/Voxel/Characters")
V["character"]("/Game/Voxel/Characters/SK_Ranger", (1, -6, 7), yaw=-20, clip="Idle", detail=True)     # metres; z = village_z from placements.json
```

5. **Light:** `V["set_look"]("golden", detail=True)`. There are `noon`, `golden`, `winter`, `dusk` and `night`; change single values with `set_look("noon", detail=True, sun=4, start=40)`. The night looks put real lights into the lanterns.
6. **Look** at it from a player's height and from a hill, then measure (`ue5-render-optimizer`) and polish (`ue5-polish-pass`).

`build` only refills a level that it made itself, and leaves actors the user added. It writes each model as instances; to hand-place more, use the meshes as usual and turn them in quarter turns. For the classic finish leave `setup_detail` and `detail=True` out.

## Modelling with cubes

```python
from voxkit import Vox, save
v = Vox((16, 16, 14), seed=1)                                # cubes wide, deep, high; -y is the front
v.tube((8, 8, 0), (8, 8, 8), 2, 1.4, "bark_pale.3")          # from, to, radius at both ends, colour.step (0 dark .. 4 light)
v.ball((8, 8, 7), (7, 7, 6), "red.2", flat=7)                # flat = cut off below; power=3..5 makes it boxier
v.paint(4, 9, 2, 1, "white.4")                               # recolour the outermost cubes seen from the front
save({"SM_Toadstool": (v, 0.125)}, "Exports/Props")          # cube size in metres: 0.5, 0.25, 0.125 or 0.0625
```

- **Silhouette first.** Squint at the sheet. If the outline doesn't say what it is, more cubes won't.
- Three or four ramps a model. Light on top, dark at the foot, one accent.
- Thicker than real: beams, handles and stems are at least one cube, better two. Step heights and doors are oversized.
- A box needs whole numbers: a cube is filled when its centre lies inside, so a box one wide at x = 4.5 is empty.
- Slopes and roofs: overlap the steps by a cube, or light leaks through the edges.
- `save` lists triangles, size and **floating cubes**. Anything floating that isn't meant to is a mistake.
- `.vox` files are written next to each model, and `read_vox` brings one in from MagicaVoxel, with its colours moved to the nearest in the palette. Good for users who like to draw by hand.
- Collision is one box by default; `"mesh"` for houses, rocks and ground; boxes for trunks; none for grass.

**Colours** live in `RAMPS` in `voxkit.py`. All meshes point into one small palette picture, so a different palette restyles everything at once: `palette_png("T_Autumn.png", [{"grass": ("#7a5a10", "#e8c040")}])`, then give the texture to an instance of `M_Voxel`. That also makes teams, seasons and rare items free. New ramps go at the end of the table, or older meshes change colour.

## Characters

A character is a set of separate parts, each with a joint, and every part is one bone. Nothing bends, so there is no weight painting, and clips are short formulas in `clips()`. `example_characters.py` has four heroes and four creatures of three body types: `biped`, `quad` and `heavy`.

Extra parts (hat, cape, tail, scarf, shoulder plates, weapons) move by themselves if they use those names. Different gear is a different part, not a new character.

## Nothing floats

A house that hovers half a block above the grass is the mistake players see first. `voxworld.py` sets each model to the lowest block under its whole footprint, so it sinks into a slope instead of sticking out over it. `check_ground` proves it in Unreal: it traces down under the middle and the corners of every model and lists each gap. Run it after every build, after moving things by hand, and after changing the terrain. When you add a model to the generator, add its half width to `footprint()`.

It also finds holes in the collision. Unreal takes collision from a simplified copy of a Nanite mesh, which left gaps along the edges of the ground tiles. `import_folder` therefore keeps the full mesh for everything with `"mesh"` collision; do the same for your own walkable meshes.

## Nothing flickers

Everything sits on the same grid, so faces of neighbouring things would share a plane and fight over it. The scripts prevent that: each character part is shifted by its own small fraction of a cube, and each placed prop by about a centimetre. Keep both when you change the scripts, and nudge what you place by hand. `voxrig.py` runs the z-fighting check on every export.

## Speed

GPU time per frame, RTX 5080, 1440p, Epic settings, Lumen on, no frame cap, nothing else using the card. View over the whole village and valley, the heaviest of the sample cameras:

| Scene | Unreal's default (drawn at 1600 x 900, scaled up by TSR) | Full 2560 x 1440 (`r.ScreenPercentage 100`) |
|---|---|---|
| Meadow, detailed | 4.9 ms | 8.0 ms |
| Meadow, detailed, Lumen off | 4.2 ms | not measured |
| Meadow at night, lanterns lit | 4.9 ms | not measured |
| Autumn, golden light | 5.3 ms | 8.3 ms |
| Meadow, classic | 3.7 ms | 6.0 ms |

- **Nanite on** for ground and props. Characters stay ordinary meshes of 3,000 to 5,000 triangles.
- One material for everything solid. Don't add a material per colour.
- Merging equal neighbours into rectangles is done for you. Heavy `speckle` undoes it.
- Grass and flowers vanish at 70 to 90 m; the ground colour carries on.
- Sizes: 384 m of walkable ground (`--size`), hills to about 1 km (`--far`). Bigger walkable areas: several worlds as streamed levels, or World Partition.

`tests/check_flicker.py <world> <models>` finds surfaces that share a plane and would flicker; `voxworld.py` shifts every model a few millimetres against its neighbours to prevent it. Run it after changing the placement, and give things you place by hand such a shift too. The four sample worlds have no hits; another seed can leave a single tiny one (a flower in a bush): move or delete that entry in `placements.json`, then build.

## Before you say it is done

1. `python tests/check_mesh.py` after any change to the mesher.
2. Look at the Blender sheet: no floating cubes, no holes, every model readable when small.
3. `check_ground` lists nothing.
4. Pictures from the running game: from the square, from a hill, at the shore, close to a character.
5. Walk it: every slope passable, doors wide enough, no invisible edges.
6. Frame time from the worst of those cameras, with card and resolution.
7. Say what wasn't tested.

## Files

| File | Does |
|---|---|
| `scripts/voxkit.py` | Cubes, colours, meshing, `.glb` and `.vox` files |
| `scripts/example_models.py` | 51 props, 61 with `--detail`: grass, trees, plants, rocks, houses, tower, market, clouds |
| `scripts/example_characters.py`, `voxrig.py` | Eight characters; rig, clips, FBX |
| `scripts/voxworld.py` | Landscape, paths, village, plants, far hills |
| `tests/` | Proof of the mesher and its rims; search for flickering surfaces |
| `scripts/voxsheet.py` | Pictures of models in Blender |
| `scripts/ue_voxel.py` | Unreal: import, materials, level, sky and light |
| `references/detailed.md` | The detailed finish: what it adds, settings, how to keep it voxel |
| `references/look.md` | Rules of the style, sizes, colours, what goes wrong |
| `references/playable.md` | Player settings, effects, endless or diggable worlds |
