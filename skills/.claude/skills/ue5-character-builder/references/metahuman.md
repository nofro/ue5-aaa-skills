# MetaHuman in UE 5.9

Read this when a character needs a realistic human face, or when armour must fit a MetaHuman. All calls are in `scripts/metahuman.py`.

## What works without signing in, and what doesn't

| Step | Function | Needs |
|---|---|---|
| Create a character; height, build, skin tone, eye colour | `create` | The MetaHumanCharacter plugin (off by default) |
| Export body and head meshes, body as FBX for Blender | `export_body` | The same |
| Fit this skill's armour and play the mannequin's animations | `build_character.py`, `own_skeleton` | The same |
| Real skin on the preview, hair, eyelashes, clothes | wardrobe | **MetaHuman Creator Core Data**, an option of the engine in the Epic Games Launcher |
| Facial rig, high-resolution skin, the finished Blueprint | `finish` | Core Data, and the user signed in to their Epic account |

Tested in 5.9: the first three rows. The last two are written from Epic's own Python examples and source and have **not** been run; say so, and check each result.

- Ask before enabling the plugin (it changes the project and needs a restart). The user installs Core Data and signs in; never do either for them.
- `finish` sends the character to Epic's service. It refuses to run until you pass `user_agreed=True`, which means the user said yes in chat.
- Without Core Data the head shows coloured patches (Epic's placeholder material). That isn't a bug in the mesh.

## Workflow

1. `check()`, then tell the user what is missing.
2. `create(...)` with height and build first: armour is made for that body, so a later change means building it again.
3. Export and build:
   - **Helmet on:** `export_body(path, fbx, full=True)`. Head and body are one mesh, the neck is covered.
   - **Face visible:** `export_body(path, fbx)`. The body ends at the neck, `a.headless` is true and the example design leaves its helmet off. The MetaHuman head mesh lines up with it exactly.
4. `own_skeleton(result["skeleton"], "/Game/...")`. It copies the skeleton into the project and lets it play `SK_Mannequin` animations. Import the armoured FBX on that copy.
5. For the face: `finish(...)`, then `wear(blueprint, armoured_mesh)`. In the Blueprint the head follows the body's pose. A head placed on its own and animated separately drifts off the neck.

Points in a design are given for Manny. `a.spot`, `a.dome`, `a.strap`, `a.tube` and `a.limb` move them to the body in use, so one design fits a 172 cm woman and Manny. Very heavy or very short bodies are untested: check the review sheet.

## Cost

- Use the **Optimized** pipeline at Medium for a game. Cinematic is for film.
- Hair decides the price. Strands only for the hero and only close up; cards or a mesh from the first LODs of everyone else. A helmet or hood removes the cost completely.
- One MetaHuman hero plus armoured or masked extras is the cheap mix. For crowds, look at Epic's MetaHumanCrowd plugin (experimental, untested here).
- Measure with `ue5-render-optimizer` before and after adding the character.

## Other routes

- Epic's `MetaHumanGenerator` toolset (experimental) offers the same body, skin and eye settings through Unreal's MCP server. It needs Core Data.
- A MetaHuman from Fab (`metahuman` format) can be installed with the Fab tools; see `ue5-world-builder/references/library-and-tools.md`.
- Licence: Epic's MetaHuman terms apply. Keep the source files in the project, and don't share them as stand-alone models.
