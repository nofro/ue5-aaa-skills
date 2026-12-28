# Unreal Engine 5 + Blender game

<!-- Fill this in. Claude plans budgets and art choices from it. -->
- **Game:** (one line: type, camera, setting)
- **Movement:** (what the player can really do: walk, sprint, climb, ... Maps are built for these moves only)
- **Look:** (reference games, films or images) - style file: (path)
- **Target:** (for example 1440p, 60 FPS on an RTX 3060; 120 FPS on an RTX 5080)
- **Platform:** Windows PC only. No settings, budgets or assets for other platforms
- **Engine:** UE 5.9, installed at (path)
- **Sold or free:** (decides which asset licences fit)
- **Light units:** physical (real lux and lumens), see `ue5-aaa-lookdev`

## Which skill

| Task | Skill |
|---|---|
| Ask what is still open before building anything new | `ue5-game-brief` |
| Plan, measure or greybox a map | `ue5-map-layout` |
| Build a world or restyle one from references | `ue5-world-builder` |
| A game made of cubes: voxel worlds, props and characters | `ue5-voxel-style` (takes the place of modeling, textures and lookdev) |
| Model machines, buildings, props, rocks, plants | `ue5-hero-modeling` |
| See what the user owns, or find free assets and tools | `ue5-world-builder`, `references/library-and-tools.md` |
| Find, make or import textures; a photo of a surface | `ue5-textures` |
| Player characters, MetaHumans, enemies, armour, weapons in hand | `ue5-character-builder` |
| Clean, bake, rig, export or import an asset | `ue5-blender-pipeline` |
| Materials, level art, lighting, mood | `ue5-aaa-lookdev` |
| Frame rate, stutter, console variables, DLSS | `ue5-render-optimizer` |
| Final pass: find and fix what looks or feels unfinished | `ue5-polish-pass` |

A new map goes through them roughly in that order. A small fix needs only one.

## Folders

```
RawAssets/   downloads and reference; textures in Surfaces/ with surfaces.json (source and licence of each)
Blender/     .blend source files
Exports/     .fbx and .report.json written by prep_for_ue5.py
Content/
  Art/       Environment/ Props/ Weapons/ Characters/   (meshes and their textures)
  Materials/ Master/ Instances/ Functions/
  Maps/      VFX/ Audio/ Blueprints/ UI/
```

## Names

`SM_` static mesh, `SK_` skeletal mesh, `Anim_` animation, `M_` master material, `MI_` instance, `T_..._D/_N/_ORM/_E` texture, `BP_` Blueprint, `NS_` Niagara, `MS_` MetaSound, `L_` level. Collision in Blender: `UCX_<mesh name>_01`.

## Smooth and good-looking

Both count, and neither is finished without the other. The frame budget is 1000 / target FPS in milliseconds.

- Measure at three points: the first finished corner, the first full pass, and the end. Use the worst camera, in the running game.
- Over budget stops new art until it is fixed. Fix content before lowering quality settings.
- Leave a third of the budget free until gameplay, effects and characters are in.
- Every report on a scene gives a picture and a frame time, with the hardware, resolution and settings.

## Rules

- **Ask first.** Before making, redesigning or restyling something, read `GameBrief.md` and the project, then ask the three or four questions that are still open, in one round, with ready choices (`ue5-game-brief`). Not for small or exact requests, or when the user says to just do it.
- **Build for this game.** Special moves (wall-run, slide, grapple, double jump, vehicles) shape a map only if this game's player has them. Examples and reference pictures from other games don't count.
- 1 Blender unit = 1 m = 100 Unreal units. Player eye height is about 160 cm.
- Look at what the user already owns before making or downloading anything. Ask before installing.
- Look before changing: read the current actors, values and settings first.
- No z-fighting: clear every warning from the export script, and check the level too (`ue5-blender-pipeline`).
- Use only finished, checked assets as references for new ones.
- One kind of change at a time, then a screenshot from the same camera.
- Edit material instances, not masters, unless asked.
- Textures and models only from sources whose licence is known and noted. Never from an image search or another game.
- Ask before deleting or replacing anything in `Content/`, and before changing project-wide render settings.
- Save before large changes. Unreal can't always undo what an agent does.
- Never invent a console variable. Unreal ignores unknown ones without an error, so check with `check_cvars.py`.
- Say what was measured and what wasn't. No claimed FPS gain without before and after numbers.
