# Routes for special moves

**Only for games that have the move.** `ue5-game-brief/scripts/ue_player.py` reads the player characters and lists signs of such moves; `GameBrief.md` may name them too. Found nothing? Then the game doesn't have it, and nothing on this page belongs in the map. If you can't tell, ask. List the moves in `plan.json` as `"moves": ["wallrun", "slide"]`.

Measure each move in the project first: distance, height, time. Design at about 80% of what a good player reaches, so that an average one gets there. Every place that a special move reaches also needs a way on foot, unless it is a deliberate shortcut or a secret.

| Move (`moves`) | What the map gives it | Watch out for |
|---|---|---|
| `wallrun` | Long flat walls towards each other across a gap that one jump crosses. Chain three or more, and end the route somewhere useful. Keep pipes, vents and clutter off them up to the run height; put detail above it or flat on the wall | Runs that end nowhere; collision from small props |
| `doublejump`, `jetpack` | Ledges and roofs at two clear heights, wide landings | Every wall becomes a way over: close the map's edge higher up |
| `slide` | Gentle slopes and long clear floors, low gaps to slide under | Clutter on the running line |
| `mantle` | Ledges from 1.2 to 2 m, clearly shaped | Ledges that look climbable and aren't |
| `grapple` | Points high up with free air below: beams, cranes, roof edges | Swinging out of the map |
| `zipline` | A fast, exposed link between two important places | One end that nobody guards |
| `teleport`, `dash` | Gaps and windows just within reach | Getting into closed rooms |
| `swim` | Slow, hidden routes under or along the map | Nobody uses them unless they save time |
| `vehicle` | A ring and streets at least 1.5 times the vehicle's width; interiors, roofs and gaps for people on foot. Let the two cross in a few places on purpose | Vehicles that can reach a spawn |

The ground-floor numbers from `layout.py` don't include these routes, vehicles aside. List them for the user and time them in the greybox.

**Patterns that suit fast movement** (from `patterns.md`): Core and ring with roofs linked, Spine with the long object as a wall to run along, Frame with a roof run, Islands with links in the air.
