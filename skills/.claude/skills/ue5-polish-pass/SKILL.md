---
name: ue5-polish-pass
description: The finishing pass for an Unreal Engine 5 map, character, weapon, prop or whole game - finds the small faults that make good work look unfinished, ranks them, fixes the worst ones without redesigning anything, and proves it with before and after pictures and frame times. Covers look (repetition, floating props, lights without a source, blown or crushed exposure, placeholder materials), feel for FPS games (weapon feedback, hits, sound, movement, HUD readability), collision and frame rate. Use when the user asks for polish, a final pass, a cleanup, a quality check, "make it feel finished", "what's wrong with this map", before a demo, trailer or release, and as the last step after ue5-world-builder, ue5-character-builder or ue5-hero-modeling.
---

# Polish pass

Polish means finding what breaks the illusion and removing it. It isn't adding more. A scene with ten faults looks worse than a plain one with none, so the work is: find everything, rank it, fix from the top, stop when the rest no longer shows.

**A polish pass changes no design.** Layout, style, story and game rules stay. If the real problem is one of those, say so and send it back to the right skill; polish can't rescue a weak plan.

## Ask first

What matters most (look, feel, frame rate, or everything), what must not change, and how far to go: safe fixes only, or new small pieces such as decals and sounds too. Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how).

## Workflow

1. **Save a way back.** Copy the level (`L_Map` to `L_Map_Polish`) or make sure the project is under version control. Work on the copy.
2. **Fix the cameras:** 5 to 8 at player height. The spawn, the main fight, the longest view, a doorway, a corner nobody planned, and one standing 50 cm from a wall. Players will find that last one. Capture them from the running game (`ue5-render-optimizer`): these are the *before* pictures, and the frame times come with them.
3. **Audit.** Run all three:
   - `scripts/ue_audit.py` in the open editor: reads the level and lists faults by kind (below). It changes nothing.
   - `scripts/look_check.py`: exposure, contrast and greyscale of the captures.
   - `zfight.py` on the level (`ue5-blender-pipeline`), if anything was moved since the last check.
4. **Look.** Scripts can't see ugly. Go through the pictures with the list in [references/checklist.md](references/checklist.md), and through the game itself if it runs. For shooters also use the *feel* part.
5. **One ranked list:** fault, where, how much it shows (every player / some / hardly), effort. Show the user the top ten before fixing if they asked to be involved.
6. **Fix in rounds of three to five,** the most visible and cheapest first. One kind of fix at a time, then the same cameras again. Undo what didn't clearly help.
7. **Stop** when a round no longer changes the pictures at normal viewing size, or the time agreed is used up. Put what is left on a list.
8. **Prove it:** before and after side by side (`look_check.py --pair`), frame time not worse, audit run again.

## The audit

```python
A = runpy.run_path(r"<this skill>/scripts/ue_audit.py")
r = A["audit"]()                     # the open level; add only="Town" to look at actors whose label or folder contains a word
A["show"](r)                         # short text, worst first
```

| Finds | Why it matters |
|---|---|
| Missing meshes, default and grid materials | The clearest sign of unfinished work |
| Props that float or are sunk in | The eye notices the missing contact shadow |
| Rows of the same mesh with the same turn and size | Looks copied |
| Extreme or mirrored scale | Stretched textures, wrong light |
| Two suns, two skies, two fogs, no post process, free exposure | They fight each other |
| Lights with nothing near them that could glow, huge radius, many shadows | Light without a source; cost |
| Dense meshes without Nanite | Cost |
| Big meshes without collision, small clutter with it | Falling through; getting stuck |
| No player start, no sound, nothing that moves | Dead world |

Three common repairs are ready in `scripts/ue_fix.py`: `solid` and `trunk` (collision), `drop` (set floating props down) and `vary` (turn and size of copies). Each only tells you what it would do until you pass `go=True`.

It lists **suspects**. A chandelier floats on purpose and a row of columns should be equal. Look at each before you touch it, and never fix a whole list blindly.

## Order of fixes

1. **Broken:** missing things, holes, stuck spots, flicker, falling out of the map
2. **Exposure and light:** no other fix changes every picture at once
3. **Contact:** floating things, hard lines where walls meet ground: sink it, add dirt, rubble or grass
4. **Repetition:** turn, scale a little (0.9 to 1.1), swap a third of the copies, break up long rows
5. **The 50 cm view:** walls and floors on the main routes
6. **Life:** one or two moving things and a sound in every view
7. **Feel** (games): see the checklist
8. **Frame time:** give back what the polish cost

## Characters, weapons and props

The same steps with other cameras: front, side, back, the player's usual distance, and in motion. For a first-person weapon the camera is the player's own: idle, aim, fire, reload. Fix outline first, then materials that read alike, then edges without a highlight, then clipping.

## Safety

- The audit only reads. `ue_fix.py` changes nothing without `go=True`. `solid` and `trunk` change the mesh itself, so they reach every level that uses it: tell the user.
- Never delete the user's actors to make a list shorter. Hide or move one, look, then ask.
- Gameplay code (recoil, damage, movement speed) is design. Report what you would change and let the user decide.

## Report to the user

Before and after pictures from the same cameras, the faults fixed, the faults left with the reason, and frame time before and after with the hardware. Say which parts were only looked at in stills and not played.
