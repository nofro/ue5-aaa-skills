---
name: ue5-character-builder
description: Design and build game characters for Unreal Engine 5, and the arms and weapons players see in first person - soldiers, robots, armoured heroes, enemies, NPCs and their gear - on Unreal's own skeleton, so that existing animations work at once. Works on Manny, Quinn and MetaHuman bodies. Covers cloth layers, armour plates, helmets, straps, pouches, held weapons, first-person view models, materials, LODs and performance. Use whenever the user wants a player character, enemy, MetaHuman, outfit, armour set, helmet or a better-looking mannequin, wants characters to match a game's art style, or has a character that is too plain, stiff, clips or loses its animations.
---

# Character builder

Players look at characters more than at anything else, and read them in this order: outline, then movement, then detail. So keep a skeleton that already moves well, get the outline right, and only then add gear.

## Ask first

For a new character: role and personality in one line, armour or cloth or a real face, seen in first person, third person or both, and one hero or one of many. Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how). Small or exact requests need no questions.

## Choose the route

| Character | Route |
|---|---|
| Armoured, masked, robotic, uniformed | This skill's scripts: suit plus plates on an existing body |
| Realistic human face | MetaHuman for the head and body, with gear from this skill: read `references/metahuman.md`, use `scripts/metahuman.py` |
| Creature, bare skin, stylised face | A sculpt, a bought asset or an AI model generator, then `ue5-blender-pipeline` to clean, retopologise and rig |

Before building, look at what the user already owns and what is free on Fab (`ue5-world-builder/references/library-and-tools.md`). Scripts can't sculpt a convincing face. Say so early and offer the other routes. If a generator or shop costs money or credits, ask before spending.

**Base body.** Export `SKM_Manny` or `SKM_Quinn` from the project as FBX. Epic's licence allows these in Unreal products, so keep the exported FBX, and any model made from it, inside the Unreal project. Don't sell or share it as a stand-alone model.

## Workflow

1. **One line of identity** and one shape rule, such as "light scout, everything swept back". Use the world's style file for colours, with **one** accent colour.
2. **Copy `scripts/example_ranger.py`** and change `design(a)`. Work from big to small: helmet, chest, shoulders, then thighs, shins and forearms, then straps, pouches and hoses.
3. **Build:**
   ```bash
   blender -b --factory-startup --python-exit-code 1 --python scripts/build_character.py -- <skills folder> manny.fbx my_design.py SK_Scout Exports
   ```
   About 15 seconds. It writes a review sheet, the FBX and a report.
4. **Look at the sheet.** The black silhouette comes first: could you tell this character from the others in the game at 50 m? Fix the three worst faults and build again. Expect three or more rounds.
5. **Import** on the existing skeleton:
   ```python
   result = runpy.run_path(r"<skills>/ue5-blender-pipeline/scripts/import_to_ue5.py")["import_asset"](
       r"D:/Game/Exports/SK_Scout.fbx", "/Game/Art/Characters", lods=4,
       skeleton="/Game/Characters/Mannequins/Meshes/SK_Mannequin")
   ```
   Then `assign` the materials (`ue5-world-builder`).
6. **Test in motion:** aim, run, crouch, jump, reload. Look at shoulders, hips and knees for plates that cut into each other, and at the hands for the weapon grip.

## How the parts work

All of these are methods of the kit in `scripts/charkit.py`.

| Part | Use | Moves with |
|---|---|---|
| Suit | `make_suit`: cloth with folds at the joints | The body, softly |
| Plates | `shell` on a limb, given as angles around it and a range along it | One bone, stiffly |
| Helmet, mask | `shell` on `a.dome(...)` | The head |
| Belts, straps | `band`, `strap` | Softly, like the suit |
| Gear | `pouch`, `disc`, `tube`, or any hard-surface part inside `with a.spot("bone", T(...))` for a fixed place, or `with a.on("bone"), a.at(a.frame(...))` on the surface | One bone |

- Give fixed points as they are on Manny. The kit moves them to the body in use, so a design fits other heights too.
- Build one side inside `for side in a.sides():` and get both. Then break the symmetry in one or two places: a coloured shoulder, a radio, a screen.
- End plates 10 to 15% before each joint, or they collide when it bends.
- Stack two or three thin layers rather than one thick one, and let the suit show between plates.
- Straps should look as if they hold something.
- Real bodies are narrower than expected in the lower leg and forearm. Check from the side that plates sit on the limb and don't hover.

## First person: arms and weapon

In an FPS the player's own arms and weapon are on screen all the time, and other players see a different body. Both need setting up, and Unreal 5.9 has special rendering for it: read [references/first-person.md](references/first-person.md) before building anything for a first-person camera.

## Held weapons

Model the weapon with the grip at the origin, barrel along +X and up +Z. Attach it to the mannequin's `HandGrip_R` socket with yaw 90. Then nudge its position until the grip is in the palm in the aiming pose (the example rifle needed 5 cm forward and 3.5 cm up), and shape the front grip to where the left hand already is.

## Performance gate

| Check | Aim |
|---|---|
| Full-detail triangles | up to about 100,000 for the hero, 30,000 to 60,000 for characters seen in groups |
| LODs | 4, generated on import |
| Materials | 13 in the example is a comfortable prototype. For crowds, bring them down to 3 to 5 |
| Bones | Only the skeleton's own; add extra bones for cloth or gear on the hero only |

**Use LODs, not Nanite, for these characters.** In UE 5.9 Nanite drops the vertex colours of skeletal meshes, so the wear mask turns on everywhere and the character looks painted in camouflage. The import script warns about it. Measured on an RTX 5080: 16 more animated copies of the example in view made no measurable difference.

## Report to the user

Show the review sheet and an in-game picture in an action pose. Say the triangles, LODs, which animations you tested, and any clipping you saw. If you only looked at a few poses, say which.
