# From reference images to a style file

Look at all the references together and answer these. Write the answers down for the user before building; they are cheap to correct now.

## 1. Read

| Question | Write down |
|---|---|
| Three to five colours by area | main, second, ground, one accent. Give the accent's share of the picture (usually under 5%) |
| Light | direction, height, colour of light, colour of shadow, how hard the edges are |
| Haze | at what distance contrast drops by half, and its colour |
| Big shapes | round or square, heavy or thin, straight or leaning. How many times taller than a person |
| Surface | plate size, gap width, where panels change colour, clean or worn, where the wear sits |
| Detail | which places are busy, which are calm |
| Nature | how much, which kinds, where it meets the built parts |
| Layers | what is near, middle and far in each picture |
| Always there | things in every image: cables, lamps, stripes, birds, steam |

Then write three "always" and three "never" rules. They keep map ten in the same world as map one.

## 2. Two worked examples

**Worn industrial science fiction in nature** (`style_scifi_industrial.json`): the family that Titanfall 2's outdoor maps belong to, among others.
- Huge simple hulls and ribs, broken into plates of uneven size. Small detail only in bands: at the foot, along seams, around doors.
- Grey-blue machines, rust red bands, one safety orange. Warm lamps against cool mist.
- Nature is taking the place back: tall grass, pines, one tree in an unexpected colour.
- Cables and cranes cross the sky. A broken giant stands in the haze.
- Long flat walls facing each other, so fast movement has something to use.

**Sun-bleached desert outpost** (`style_desert_outpost.json`): the same meshes with sand and cream paint, a teal accent, a low warm sun and dust. Compare the two files to see which numbers carry a mood: `light`, the paint tints, `Ground`, `Rock` and the plants. Everything else hardly changed.

## 3. Fill in the file

- `Tint` is linear colour, darker than it looks on screen: `linear = (srgb / 255) ^ 2.2`. Painted metal is mostly 0.05 to 0.45, never pure white or black.
- `Wear` 0 to 1 is how much paint is missing, `EdgeWear` how far it keeps to edges. Above 0.7 everything looks like camouflage.
- `NormalStrength` stays under 0.2 on paint. More looks like sandpaper up close. Rock and soil take 1 or more.
- `Dirt`, `Rust`, `Streaks`: raise one or two of them, not all three.
- `light` holds the sun, sky, fog, exposure (`EV`) and lamp values read by `example_level.py`.

## 4. Compare

Put a game capture beside the reference at the same size. Then blur both, and shrink both to a thumbnail. Look for the first difference you notice, fix that, and repeat. The usual order is exposure, haze, main colour, contrast, shape size, detail.
