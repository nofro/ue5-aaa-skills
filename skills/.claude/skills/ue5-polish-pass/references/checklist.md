# Polish checklist

Go through it with the pictures open. Write down only what you can see or measure. "Fine" needs no note.

## Every view

- [ ] Shrink the picture to a thumbnail: is it still clear what the place is and where to go?
- [ ] In greyscale, do near, middle and far separate?
- [ ] Is the brightest spot where the player should look?
- [ ] Is the sky or a window a flat white patch? Is any corner pure black?
- [ ] Do you see the same prop, stain or tile twice, turned the same way?
- [ ] Does anything end in the air: pipes, cables, railings, walls, roads?
- [ ] Do objects meet the ground with dirt, grass or rubble, or in a clean line?
- [ ] Does every light have a lamp, window, fire or sky behind it?
- [ ] Is there a big calm surface next to the detail, or is everything equally busy?
- [ ] Seen from 50 cm: are the wall and floor sharp, with real size and relief?

## In motion

- [ ] Flicker on fences, wires, roof edges and grass? Trails behind moving things?
- [ ] Do plants, cloth, smoke, water or light move at all, and not all in the same rhythm?
- [ ] Does anything pop in or change shape while you walk?
- [ ] Walk along every wall on the main routes, jump on every ledge: stuck, blocked by nothing, or through?
- [ ] Can you get out of the map, or onto something that was meant as scenery?

## Feel, for first-person shooters

Play it, or read the Blueprints and code. Judge each by the question, not by whether a feature exists.

| Part | The question |
|---|---|
| **Fire** | In the same frame as the click: flash, sound, kick, camera, first smoke? Anything later than about 50 ms feels weak |
| **Recoil** | Quick kick, slower return. Does the weapon settle where the player expects? |
| **Hit** | Can you tell with closed eyes that you hit, and with the sound off as well? Marker, sound, reaction of the target. A kill differs from a hit |
| **Impact** | Different dust, sound and mark on stone, metal, wood, earth. Marks fade before they pile up |
| **Being hit** | Direction is clear at once, and the screen stays readable |
| **Reload, swap** | The moment it counts is visible and audible, not only at the end of the animation |
| **Movement** | Starts and stops crisply. Landing has weight in proportion to the fall. Head movement small, and it can be turned off |
| **Steps** | Match the ground and the pace. Others' steps can be told from your own and placed by ear |
| **Weapon on screen** | No clipping into the camera or walls, no empty arm ends at wide view or when looking down |
| **HUD** | Readable on the brightest and the darkest place of the map. Ammo and health found in a glance |
| **Enemies** | Stand out from the background at the usual fighting range |
| **Restart** | From death or defeat back into play in a few seconds |

Settings players expect on PC: field of view, mouse sensitivity (separate when aiming), motion blur off, camera shake amount, key bindings, volume groups, frame cap, colour-blind friendly markers.

## Sound

- [ ] A quiet bed for each area, and a change when you go in or out
- [ ] Every visible machine, fire and stream has a source with a sensible range
- [ ] Shots and steps sound different in a hall, a small room and outdoors
- [ ] No loop that you start to notice after a minute

## Last hour before showing it

- [ ] Packaged build starts, on a second PC if there is one
- [ ] First minute without stutter (`-clearPSODriverCache`, see `ue5-render-optimizer`)
- [ ] No text on screen from debugging; log without new errors
- [ ] Alt+Tab, window sizes, pause menu, quit
