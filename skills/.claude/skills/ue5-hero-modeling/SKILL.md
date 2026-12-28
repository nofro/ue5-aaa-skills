---
name: ue5-hero-modeling
description: Model detailed, AAA-looking 3D assets in Blender with Python - machines, buildings, sci-fi panels, vehicles, weapons, props, modular kits, cliffs, rocks, trees, grass and terrain - with real bevels, layered detail and wear masks, ready for Unreal Engine 5. Use whenever the user wants a better, more detailed, less blocky or less plain model, a hero prop, a building or environment kit, or natural scenery, or says a model looks like boxes, looks cheap, flat or like a toy, even if they don't mention this skill. For characters and armour use ue5-character-builder, which builds on this one.
---

# Hero modelling

Cheap-looking models nearly always fail the same way: the big shape is a plain box, detail is spread evenly, and edges are razor sharp. The scripts here take care of edges, UVs and wear masks, so spend your effort on shape and on where the detail goes.

## Ask first

For a new model: what it is for in the game, how close players get, its style and age, and single piece or set. Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how). Small or exact requests need no questions.

## Workflow

1. **Collect the need.** What it is, its real size, how close the camera gets, and the style file in use (`ue5-world-builder`). Look at reference pictures if there are any. Take proportions, materials and construction logic from them; don't copy another game's design.
2. **Big shape first.** Build it from 3 to 6 parts and render it. The silhouette picture must be recognisable by itself. If it isn't, detail won't save it.
3. **Medium shapes.** Frames, ribs, recesses, overlapping plates, feet, brackets. Every part should look held up by something.
4. **Small detail in clusters.** Vents, bolts, pipes, handles, lamps, labels. Put about 70% of them on 30% of the surface, near things that have a job, and leave calm areas between.
5. **Finish** (`scripts/finish.py`): `bake_ao` for dirt, `review` for a six-picture sheet. Look at it and write down the three worst faults. Fix them and render again. Expect two to four rounds; the first is never good. Black parts are inside-out. For windows, call `window_masks([ob])` after `bake_ao`: it tells the window material (`ue5-world-builder/scripts/ue_lights.py`) where each point lies on its pane.
   Only a finished, checked model may serve as a reference or sample for later work: whoever copies it, person or AI, copies its faults and its level of detail too.
6. **Export** with `ue5-blender-pipeline`, then look at it in Unreal in the real lighting at the distance players will see it.

## Hard surfaces: `scripts/hardsurface.py`

```python
import sys; sys.path.insert(0, r"<this skill>/scripts")
from hardsurface import Builder, T, rect
b = Builder("SM_Wall_A", seed=3)                    # one Builder = one mesh
b.panels(8, 4, ["PaintGrey", "PaintGrey", "PaintRed"], split=1.4)
b.ibeam((-4, -.2, 0), (-4, -.2, 4))
with b.at(T(2, -.12, 3.2)): b.lamp()
ob = b.build()
```

| Need | Use |
|---|---|
| Any plate, frame, sign, cut-out shape | `prism`, `plate` with `rect(..., cut)`, `ngon` or your own outline |
| Large wall or hull that would look blank | `panels`: uneven plates with gaps, insets, vents, bolts |
| Curved hulls, bent walls | `with b.warped(fn):`, with `max_edge` on `panels` so that it can bend |
| Tubes, rails, trims, cables | `pipe`, `sweep`, `cable`, `railing` |
| Round things | `lathe` |
| Structure | `ibeam`, `truss`, `stairs` |
| Ready pieces | `lamp`, `vent`, `container`, `hvac`, `text` |

`build()` also turns inside-out parts the right way round, and separates parts that would z-fight by swelling the smaller one by about a millimetre. That is a safety net for parts that touch. Still place detail on purpose: sink it in a little and let its front stand at least 2 mm proud. For a smooth belly in `lathe`, use many short steps (under 20 degrees each), because it treats sharper corners as edges that chip.

Material names are roles ("PaintGrey", "Metal", "Hazard"), not looks. The style file decides what they look like, so one kit works in many worlds.

## Nature: `scripts/nature.py`

`rock` (also cliffs; `strata` adds ledges), `ground` (height function and path mask), `conifer`, `gnarled`, `grass`. Leaves and blades are real geometry, not see-through cards: opaque Nanite geometry is cheaper in Unreal and looks better up close.

- Bury rocks 10 to 30% deep and repeat them at different turns and sizes. Three good rocks fill a valley.
- Trees in groups of uneven size, with gaps. Tall grass at the edges of paths and against walls, where feet don't go.

## Wear masks

Every mesh carries a vertex colour called `Masks`: red = edges that chip, green = sheltered places (dirt collects where it is dark), blue = one random value per part, alpha = wind sway for leaves. One material reads it for every asset, so there is no texture set to paint or load. This is most of the reason that large scenes stay cheap. Surfaces that players see from close by (stone, brick, planks, bark) gain a lot from a real texture on top: `ue5-textures`. It uses the same UVs in metres and the same masks.

## What makes it look real

- **Bevels on everything.** The highlight on an edge is what the eye reads as "solid". 1 to 2 cm on machines, 2 to 4 mm on hand-held things, 0.5 to 1.5 mm on a weapon in first person.
- **Real sizes.** Door 2.1 m, step 17 cm, railing 1.05 m, bolt 2 to 4 cm. Compare with the 1.8 m person in the review sheet.
- **Thickness.** Show the edge of plates, doors and window frames.
- **No blank face over about 2 x 2 m** unless it is a deliberate rest for the eye.
- **Vary by part, not by noise.** Slightly different plates look built. Noise all over looks dirty or like sandpaper.

## Performance gate

Check these before calling an asset done:

- Static and opaque, so Nanite can be on. No see-through or masked materials unless something must be seen through.
- 2 to 6 materials for a building piece, 1 to 3 for a prop.
- Pieces that repeat are the same mesh placed again, never a new one.
- Collision is a few simple shapes. Terrain, cliffs and stairs use `walk_on_mesh=True` on import.
- Triangles are not the worry under Nanite, but file size is: a cliff at `detail=7` is large, so make two and reuse them.

## Report to the user

Show the review sheet. Say the size, triangles, materials, and what you would still improve. Be honest about limits: these scripts are strong on machines, buildings and rocks. Faces, animals, cloth and other sculpted shapes need a sculpt, a scan, a bought asset or an AI model generator, cleaned up with `ue5-blender-pipeline`.
