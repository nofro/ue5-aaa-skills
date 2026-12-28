# What makes this look work

Studied from about 45 pictures of Cube World (the maker's site and the fan wiki) and measured on six of them. Use the rules, never its models, races, names, logo or interface: design your own.

## Cube sizes: a ladder, not one size

The world, the props and the characters use **different cube sizes**, each half of the one before. That is the difference from a Minecraft look, where everything shares one block.

| Cube | For | Why |
|---|---|---|
| 0.5 m | Ground, cliffs, tree crowns, big ruins | A step is about a third of a person: hills become contour lines |
| 0.25 m | Houses, bridges, rocks, bushes, palms | Enough for windows, beams and roof steps |
| 0.125 m | Stalls, lamps, fences, flowers, big creatures | Reads as an object from 20 m |
| 0.0625 m | People, creatures, weapons, chests, crates | A face needs about 14 cubes across |
| 2 m, 4 m | Hills beyond 200 m, clouds | Looks the same size from there and costs a sixteenth |

Stay on the ladder. Never scale a model by 1.3 to fill a gap: cubes of odd sizes next to each other are the first thing that looks wrong.

## Colour

- **One colour per cube. No photo textures, no outlines, no gradients painted on.** (The detailed finish adds fine grain and light on top of it; see `detailed.md`.) Variety comes from five steps of a ramp, laid out in patches and layers, with a few cubes a step off.
- **Strong:** the pictures have a median saturation of 0.7 to 0.9. Lit grass is near `#C0FF40`, sand `#FFE080`, cliffs `#FFA020` to `#C04000`, sky `#0060E0` to `#0080E0`.
- **Dark stays coloured.** Shaded grass is near `#006020`, shaded cliffs dark red-brown. Shadows that turn grey kill the look. `M_Voxel` multiplies the colour by itself in corners for this reason.
- Middle brightness sits at 0.25 to 0.45, darks at 0.05 to 0.2, sunlit ground at 0.7 to 0.95: strong contrast, bright sun.
- Give each biome one ground colour, one cliff colour and one or two tree colours. Roofs, flowers and people carry the contrast.
- `look_check.py` (`ue5-polish-pass`) warns about "strong colour everywhere". For this style, ignore that one; its other warnings count.

## Light

- **Corner shading in every inner corner**, one cube wide, baked into the mesh. It draws each step and each cube without lines. It is the most important part of the look.
- Warm sun, crisp shadows, and enough sky light that shaded grass still reads as green.
- Deep blue sky that gets lighter towards the horizon, chunky white clouds with a flat, bluish underside, a square sun.
- **Coloured haze** from about 70 m. Far hills fade into the sky's blue (at dusk into violet, in the desert into pale orange). It gives depth to flat colours and hides where the world ends.
- Turn the film curve down. Unreal's default one washes bright flat colours out. The looks use about a third of it for classic, two thirds for detailed.

## Land

- Smooth, wide hills cut into half-metre steps: the steps run round the hills like lines on a map.
- Cliffs show coloured bands. Beaches, squares and paths are plain colour patches on the same steps, no separate meshes.
- Something tall stands on a hill in every view: tower, giant tree, odd rock.
- Trees are a thick trunk with three to five flattened crowns, light on top and dark below, 7 to 12 m high. Pines are stacked skirts.
- **Turn world pieces in quarter turns only,** so that all cubes stay parallel. Only living things and what they hold turn freely. That contrast is part of the charm.

## People and creatures

- **Head about half the height** and wider than the body. No neck, no arms, no legs: hands and feet float beside a small body.
- Eyes two cubes wide and three high, far apart, with a light outer edge. Eyebrows, blush and a tiny mouth carry the mood. A nose only for big-nosed folk and snouts.
- One big shape per character that is readable as a black outline: hood, horned helmet, tall hat, fox ears.
- Held things are oversized, about as long as the character is tall, and tilt out of the cube grid.
- Creatures are one round body with short legs, a big face and one feature: tusks, a cap, a crest.
- Bosses use the same recipe with cubes twice as large.

## Interface

White pixel letters with a dark edge, small bars with rounded pixel corners, a tilted 3D map in a corner. Use your own font and icons.

## What goes wrong

| Looks | Cause |
|---|---|
| Like Minecraft | One cube size for all, or textured blocks |
| Plastic, grey, tired | Full film curve, shiny material, grey shading |
| Noisy | Too many off-colour cubes. Keep `speckle` at 0.1 to 0.3, and off large walls |
| Flat | No corner shading, no haze, sun straight behind the camera |
| Shimmering in the distance | Far hills still in 0.5 m steps: use the far ground |
| Toy blocks glued together | Models turned by odd angles or scaled |
