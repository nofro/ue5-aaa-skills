# Layout patterns

From general level design practice, and from looking at the top-down plans of about 16 multiplayer shooter maps. Shapes were judged by eye, not measured.

| Pattern | Shape seen from above | Plays like | Good for | Watch out for |
|---|---|---|---|---|
| **Core and ring** | Dense building cluster in the middle, open loop around it, rough natural edge | People fight inside, vehicles circle outside, both meet at the doors | Mixed foot and vehicle | An empty ring: add rocks or wrecks every 25 - 40 m |
| **Spine** | One long object cuts the map: ship, viaduct, river, road | Two halves with a few crossings that matter | Strong identity, easy callouts | Too few crossings turns into a stalemate: 4 or more, at different heights |
| **Frame** | Buildings form a closed ring round a yard, with more open ground outside | Inner fight, roof run, outer flank | Tactical and arena shooters | Roofs that see everything |
| **Two bases** | A base at each end, three parallel columns between them | Clear front line that moves | Capture the flag, attack and defend | Boring if both halves are identical: match the timing, vary the art |
| **Islands** | Several high plateaus or hulks with low ground between | Climbing, crossing, being seen while crossing | Large scale, long views | Low ground becomes a death pit: give it cover and tunnels |
| **Room chain** | Round or square rooms joined by short halls, with loops | Close range, fast, many corners | Small teams, interiors | Dead ends: every room needs 2 or more exits |
| **Small arena** | Rounded rectangle, 2-fold symmetric, one feature in the centre | Constant contact | 1v1 to 4v4 | Symmetry makes people lose direction: colour each end |

**By type of game:** tactical: Two bases or Frame, with narrow crossings. Arena: Small arena, Room chain, Core and ring. Movement: Core and ring, Spine, Islands. Hero: Spine with one main road. Large: Islands of buildings, or Core and ring. Extraction: Islands with exits at the edge. Co-op, story and horror: Room chain with loops.

Things most multiplayer maps share:

1. **Spawns sit at the ends, outside the dense part,** with something solid between them and the middle.
2. **Three objectives in a line or a flat triangle:** one near each team, one contested.
3. **Blocks are turned a few degrees from each other.** Slightly rotated buildings break long sight lines and look like a real place. A perfect grid gives endless straight views.
4. **Streets stay readable:** the space between buildings has a shape of its own. Draw the gaps, not just the boxes.
5. **Detail gets sparser towards the edge,** where rocks, trees and wrecks replace buildings.
6. **The edge is irregular** and has a reason: canyon wall, shoreline, hull, wall.
7. **Building sizes vary a lot:** one or two large, several medium, many small.

Several of the maps behind this page come from a game with wall-running. The shapes work without it, as long as every height is linked on foot; see `special-moves.md` for games that have such moves.

## Single-player and open areas

- Swap "lanes" for a rhythm: quiet, hint, challenge, reward, view. Show the goal early, take it away, then return to it from a new side.
- Loop back through known places with a new way open, instead of long corridors.
- For open areas, put something worth walking to every 30 - 60 s, and let the next one be visible from the last.

`layout.py` still helps here: use the entrance and exit as the two spawns, and read route lengths and sight lines.

## Common complaints

| Players say | Look at | Try |
|---|---|---|
| "Unfair side" | `gap_s`, `spawn_exposure` | Move the spawn before moving walls |
| "Snipers everywhere" | sight picture, `p95_m` | Rotate a block 5 - 15 degrees, put a tall object in the line, offset doors |
| "Can't find anyone" | size, spawn time | Shrink the bounds before adding players |
| "Always the same fight" | `lanes` | Shorten the flank, or add an exit behind the strongest position |
| "I keep getting lost" | landmark, area colours | One tall landmark, one accent colour per area |
| "Stuck on things" | collision clutter | Simple collision on walls and ground, detail without collision |
