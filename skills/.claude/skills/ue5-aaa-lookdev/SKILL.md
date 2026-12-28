---
name: ue5-aaa-lookdev
description: Make Unreal Engine 5 scenes look like a finished AAA game - art direction, material systems, trim sheets, decals, modular level dressing, lighting, exposure, fog, colour grading, ambient VFX and sound. Use when building or improving a level, environment, material or lighting setup, when the user wants something to look better, realistic, cinematic or "AAA", or says a scene looks flat, fake, empty, washed out, too dark, repetitive or like default Unreal. Pairs with ue5-blender-pipeline (getting assets in) and ue5-render-optimizer (frame rate).
---

# AAA look development in Unreal

High-end scenes look good because every part agrees: scale, material values, light and detail all tell the same story. More polygons and more effects rarely fix a weak scene. Work from big to small, because composition and light decide most of what the player sees, and look at a screenshot after each pass.

## Ask first

For a new look: which direction (offer two or three moods if there are no pictures), what must stay, and how far to go: light only, light and materials, or new pieces too. Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how). Small or exact requests need no questions.

## Start here

1. **Agree on a target.** Use the user's reference images, or propose a direction: place, time of day, mood, and one focal point. "AAA" isn't a direction. *Alien: Isolation* and *Horizon* share almost no choices.
2. **Look at what exists.** List the lights, sky, fog, post process volumes and master materials. Change what is there instead of adding a second sun or volume.
3. **Fix the cameras.** Pick 3-5 player-height views (about 160 cm) and reuse them for every screenshot. Place them as Camera Actors, so that the same view works in the editor and in game.
   - While working: `SceneCaptureToolset.CaptureEditorViewport` takes a camera position and is quick. Editor icons can show in it. Take two or three in a row and keep the last, so that Lumen has settled.
   - To judge the result: capture from the running game (see `ue5-render-optimizer`), with one camera's *Auto Activate for Player* set. Put the Player Start out of view, or the default player's white sphere stands in the shot.
4. **Check the server's own guidance.** Epic ships agent skills for materials, outdoor lighting, Niagara and MetaSounds. Call `AgentSkillToolset.ListSkills`, and load the ones that fit. They know this engine version's tools better than this file does.

If the level is a greybox that hasn't been play-tested, say so before dressing it. Art built on a layout that changes gets thrown away.

## The passes

Do them in this order. Finish each with screenshots from the fixed cameras.

### 1. Shapes and scale
- Check against a 180 cm person: doors about 210 cm, steps about 17 cm, railings about 100 cm. Wrong scale makes everything look like a toy, and no lighting hides it.
- Build from modular pieces on one grid (100/200/400 cm). Give each view a foreground, a middle and a background.
- Squint at the screenshot. If the shapes don't read in grey, detail won't help.

### 2. First lighting
Light it before detailing, while the surfaces are still plain. Read [references/lighting.md](references/lighting.md). Set exposure first; every other value depends on it.

### 3. Materials
Read [references/materials.md](references/materials.md). Get the textures with `ue5-textures`. Use a few flexible master materials with many instances. Most of the realism comes from **roughness variation**. A surface with one constant roughness looks like plastic.

### 4. Dressing, large to small
- **Large:** pillars, pipes, machinery, trees.
- **Medium:** what people there would use. Connect things: cables reach sockets, pipes enter walls.
- **Small:** decals, debris, stains, wear. Put them where cause and effect would: dirt in corners, wear on edges and handles, leaks under pipes.

Cluster detail and leave calm areas between. Even scatter looks generated. Ask what happened in this room and let the props answer.

### 5. Final lighting and grade
Relight with real materials in place, then grade gently. If a scene only works with a heavy grade, fix its lights or materials.

### 6. Life
- Something should always move a little: dust in light shafts, steam, a flickering tube, foliage, a hanging cable.
- Sound: room tone, a source for each visible machine, reverb that fits the room, footsteps by surface.
- Player feedback: impact effects and sounds that match the physical material.

### 7. Performance
Hand over to `ue5-render-optimizer`. Do this after each large pass too, not only at the end.

### 8. Polish
When everything is in place, `ue5-polish-pass` finds and fixes the small faults that remain.

## Critique

After each pass, look at the screenshots and answer honestly:

1. **Focus:** where does the eye go first? Is that the right place?
2. **Values:** in greyscale, are there clear darks, mids and lights?
3. **Materials:** can you tell metal, concrete, wood and rubber apart without colour?
4. **Grounding:** does everything touch the floor, with contact shadow and some dirt at the base?
5. **Repetition:** can you spot the same tile, prop or rotation twice?
6. **Edges:** do hard edges catch a highlight, or are they razor sharp?
7. **Scale:** does a person fit?

Name the **one** weakest thing, fix it, and look again. Changing five things at once hides which one helped. If you couldn't take a screenshot, say so; don't describe a result you haven't seen.

| It looks... | Usual cause |
|---|---|
| Flat | One even fill light, sky light too strong, no dominant direction |
| Like plastic | Constant roughness, or base colour too bright or saturated |
| Like default Unreal | Untouched sky and exposure, sharp edges, engine materials |
| Washed out | Too much fog, exposure fighting the lights, lifted blacks |
| Noisy or blotchy | Tiny bright emissive objects lighting the room: use real lights |
| Fake but detailed | Wrong scale, or detail spread evenly |

## Working safely

- Save before a big pass, and tell the user what you're about to change.
- Edit material instances. Changing a master recompiles and alters everything that uses it, so ask first.
- Never edit `/Engine/` content; copy it into the project.
- Don't delete the user's actors or assets without asking.
