# From a level to a game

What the scripts here make is a finished, fixed world: quick to draw, easy to dress by hand, ready for gameplay. Decide early whether the game needs more, because the answer changes how the ground is built.

| The game needs | Build it like this |
|---|---|
| A fixed or hand-made world | `voxworld.py` once, then edit in Unreal. Nothing more to do |
| A new world every time, no digging | Make many worlds ahead (seconds each to generate, about a minute to import) and pick one; or make chunks while playing, as below |
| An endless world | Chunks while playing, made on worker threads |
| Digging and building | Chunks while playing, stored as block arrays, remeshed when a block changes |

## Chunks while playing (a plan; not built or tested in this pack)

This needs C++; Blueprint and Python are far too slow for it. Say that to the user before starting, and ask whether they want an existing plugin instead (look in their Fab library and the free listings first: `ue5-world-builder`, `references/library-and-tools.md`).

- **Data:** 32 x 32 x 32 blocks a chunk, one byte a block: the palette index, as in `voxkit.py`. Save only chunks that a player changed.
- **Ground:** port `Land` from `voxworld.py`. It is a pure function of x, y and seed, so any chunk can be made alone and in any order, and neighbours always fit.
- **Mesh:** port `mesh()` from `voxkit.py`. It needs one block of rim from each neighbour, or seams show and corner shading breaks at the edge. `tests/check_mesh.py` holds the counts that a port must reproduce.
- **Threads:** make data and mesh off the game thread, hand over finished arrays, and limit how many go live per frame (2 to 4).
- **Drawing:** Dynamic Mesh or Procedural Mesh components can't use Nanite. Compare the triangle count of the visible range with a card's budget before promising a view distance, and use 2 m blocks far out.
- **Collision:** cook it in the background, and only near players and creatures.
- **Multiplayer:** the server sends the seed and the changed blocks, never meshes.

## The player

- Ground steps are 50 cm. Unreal's walking character climbs 45 cm by default, so it would stop at every contour line. Set **Max Step Height to 55** for a flowing walk (houses still need their door), or leave it and make jumping part of the movement. Ask which one; it changes how the whole land feels. Smooth the camera's height a little, or each step jolts it.
- Capsule for the sample heroes: radius 35, half height 80. Doors in `house()` are 125 cm wide and 250 cm high.
- Third person: camera 350 to 450 cm behind, field of view 70 to 80. First person works too: eye height about 115 cm for these characters, which makes the world feel big; hands are the floating cube hands from the character's own parts.
- The characters face +Y in Unreal, like Epic's own, so the usual -90° turn of the mesh inside a Character Blueprint fits.
- Clips: Idle, Run and Jump loop or play on the spot, Attack is about 0.7 s with the hit at 0.35 s. Speed of the run clip fits about 5 m/s; scale its play rate with the speed.
- Because parts are stiff, new clips are quick: add a function to `clips()` in `voxrig.py`. Ragdolls: one box per part.

## Effects

Cubes too. Niagara with the engine's cube as mesh particle, `M_VoxelGlow` or a palette colour, sizes from the ladder, turning freely, shrinking to nothing instead of fading. Hits: 6 to 12 cubes in the colours of what was hit.
