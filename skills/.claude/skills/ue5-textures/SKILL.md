---
name: ue5-textures
description: Find, make, import and check PBR textures for Unreal Engine 5 - looks up free textures online that fit the current scene, previews them, downloads them where the licence allows, or generates seamless sets (stone, brick, concrete, metal, tiles, plaster) - and wires them into one fast master material at real-world size. Use whenever a model, wall, floor, terrain or level needs textures or materials, looks flat, plain, blurry, stretched or repetitive, when the user asks for a texture pack, names ambientCG, FreePBR, Fab, Megascans or Poly Haven, or sends a photo of a surface and wants it in the game. Works with ue5-world-builder and ue5-hero-modeling.
---

# Textures

Pick textures for the scene in front of you. The sample pack shows the layout and is a starting stock, not the answer to every wall.

## Ask first

For a new set: the place and its age, clean or worn, and whether files may be downloaded (site, number, size). Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how). Small or exact requests need no questions.

## Workflow

1. **List the surfaces** the scene needs, one line each: what it is, its age, its colour, how close the player gets. Take them from the user's references. Five to ten good surfaces carry a whole map; more looks messy and costs memory.
2. **Decide: shape or texture?** Anything deeper than about 2 cm that the player walks past must be geometry. In a photo of a wall with raised blocks, the blocks are modelled and only the stone is a texture. See `examples/stone_court_kit.py`.
3. **Look in stock:** `surfaces.json` in the project's texture folder.
4. **Find** what is missing, look at the previews, pick by eye (below).
5. **Make** what can't be found, or what needs an exact size or pattern.
6. **Import and assign** with `scripts/ue_surfaces.py`.
7. **Check** in the game view, with the scene's light, near and far.

## Find

```
python scripts/get_ambientcg.py find sheet.jpg "mossy cliff" "wet cobblestone" "chipped paint metal"
python scripts/get_ambientcg.py get D:/Game/RawAssets/Surfaces Rock051=Rock_Layered:3 PavingStones115B=Cobble_Wet:2
```

Open `sheet.jpg` and look at it; names say little. Two plain words work best: a quality and a thing. Compare colour, wear and scale with the reference. Prefer "scan" for nature and "made" for clean man-made things. If the site doesn't know the real width it shows `?`: estimate it from something recognisable (a brick is 22 cm, a plank 10 to 15 cm) and give it after the colon.

**Ask the user before the first download** of a task unless they already told you to fetch textures; name the site, the sets and the size (a 2K set is 15 to 40 MB).

| Source | In the user's game | Pass on in a pack or repository | How |
|---|---|---|---|
| ambientCG | Yes, any use (CC0) | Yes | `get_ambientcg.py` |
| Poly Haven | CC0 by its own statement; check the page | Yes, if so | By hand |
| Fab (search, library and install: `ue5-world-builder/references/library-and-tools.md`) | Under the licence shown on the item, commercial too with the Standard License | Not as loose assets | The user adds it in Fab and in the editor; needs their account |
| FreePBR | Free for non-commercial games; selling the game needs their paid licence | No | The user downloads it from the site |
| Search engine pictures, other games | No | No | |

Checked December 2026. Licences change, so read the page again before relying on one. Note the source of every set in `surfaces.json`; the script does it for ambientCG. If a free game later becomes a paid one, that list shows what has to be replaced.

Sets from other places: rename to `T_<Name>_D`, `_N` (the DirectX one), `_ORM` (R occlusion, G roughness, B metallic, packed from the single maps), `_H`, and add `size_m`, `aspect`, `pattern` (true for bricks and tiles) and `rough` to `surfaces.json`.

## Make

```
python scripts/make_surfaces.py D:/Game/RawAssets/Surfaces --only Slate,Brick_Red --size 2048
python scripts/make_surfaces.py x --list
```

Fifteen man-made surfaces, seamless, at any size, no licence. Each is one short function that returns height in millimetres, colour, roughness and metal; normals and occlusion come from the height, so everything agrees. For a photo from the user, copy the nearest function and change it until a crop at full size looks like the photo. Don't make rock, soil, grass, bark or wood this way: they look synthetic beside a scan.

Colour values that keep materials believable (linear, from Epic's documentation): charcoal .02, worn asphalt .08, bare soil .13, grass .21, sand .36, fresh concrete .51, snow .81. Metals are bright: iron .56, aluminium .91. Metal is 0 or 1: paint is 0, the bare steel in a chip is 1.

## Use in Unreal

```python
X = runpy.run_path(r"<this skill>/scripts/ue_surfaces.py")
X["setup"](folder=r"D:/Game/RawAssets/Surfaces", root="/Game/Materials", names=["Slate", "Pavers"], params={"Pavers": {"WorldXY": 1, "Wet": .5}})
X["skin"]({"Rock": {"surface": "Rock_Rough", "TopAmount": .4}}, root="/Game/Materials")      # give a role of a style file a real texture
```

One master, `M_Surface`; a mesh slot `M_Slate` gets `MI_Slate`. It needs UV0 in metres, which every kit from `ue5-hero-modeling` has.

- **Repetition:** `MacroStrength` adds large soft patches. `PartShift` gives each block its own piece of the texture. Keep it 0 for bricks and tiles, which must line up.
- **Floors** made of several pieces: `WorldXY` 1.
- **Wet ground:** `Wet` .3 to .8. Puddles fill the low parts first.
- **Raking light** shows texture; light from behind the wall hides it. Move the sun before you touch the normal strength.
- **Displaced floors:** `setup(displace=True)` also makes `M_SurfaceDisplaced` (Nanite tessellation). Set the master's Displacement magnitude in cm and centre 1, so that the surface only sinks. Use it on the ground near the player, not everywhere.

- **Dark blotches** on a scan: its roughness average is missing from `surfaces.json` (`rough`: mean and spread). The scripts write it; add it for sets from elsewhere.
- **Joints between boxes** of one wall show as grooves. Build walls with openings from square-cornered plates (`wall()` in `examples/old_town_kit.py`).

## Worked examples

- `examples/stone_court_kit.py` and `stone_court_level.py`: a courtyard from a photo of a slate wall, mostly with textures made here.
- `examples/old_town_kit.py` and `old_town_level.py`: an old-town alley with only downloaded textures. They were chosen from one `find` sheet:

```
get_ambientcg.py get <folder> PavingStones151=Cobbles:5.4 Bricks089=Old_Stone:2.2 RoofingTiles014B=Roof_Clay:2.9 PaintedPlaster018=Plaster_Ochre:2.5 WoodFloor041=Planks_Dark:1.9
```

```python
X["setup"](folder, root=R, params=dict(Cobbles=dict(WorldXY=1, Wet=.42), Plaster_Ochre=dict(Brightness=.7, RoughnessAdd=.3, Dirt=.35), Planks_Dark=dict(Brightness=.8)))
X["skin"](dict(Shutter=dict(surface="Planks_Dark", Tint=[.45, 1.25, 1.0], Brightness=1.5)), root=R)     # painted shutters from the same planks
```

The plants and metal come from `style_old_town.json` in `ue5-world-builder`, the lit windows and lantern flames from its `scripts/ue_lights.py`. `MOOD` in the level script switches between golden evening light (the default) and day.

## Check

- Joints, bricks and planks have real sizes next to a person.
- From the longest view, no pattern repeats visibly. If it does: more `MacroStrength`, or break it up with props and plants.
- 2K for a 2 m surface is about 10 pixels per cm, enough for first person. Use 4K only for something the player presses against.
- Memory: one 2K set is about 15 MB on the graphics card. Count the sets, not the objects.
- The log has no "Default Material will be used".
