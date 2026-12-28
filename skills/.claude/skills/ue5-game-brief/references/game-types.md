# Game types and what they change

Starting points from general design practice. **They are judgement, not measurements,** and the game's own character always wins: read its speed and jump first. `ue5-map-layout` uses the same names in `plan.json` (`"game": "tactical"`) and checks a plan against them.

## First-person shooters

| Type (`game`) | Run speed | Spawn to first fight | Usual long view (`sight.p95_m`) | Built share | Ways between teams | What it needs most |
|---|---|---|---|---|---|---|
| **Tactical** (`tactical`): one life, slow, precise | 4 - 6 m/s | 8 - 20 s | 25 - 50 m | .35 - .6 | 2 - 4 | Clear angles, few hiding places per corner, plain backgrounds behind heads |
| **Arena, team deathmatch** (`arena`): quick respawn | 5 - 7.5 m/s | 5 - 15 s | 25 - 60 m | .2 - .5 | 3 - 5 | Loops without dead ends, fair spawns |
| **Movement** (`movement`): slides, wall-runs, grapples | 6 - 12 m/s | 5 - 15 s | 35 - 90 m | .2 - .4 | 3 - 6 | Routes in the air, clean walls, wide landings |
| **Retro arena** (`retro`): very fast, item pick-ups | 8 - 14 m/s | 2 - 8 s | 25 - 70 m | .25 - .6 | 3 - 7 | Several floors, item timing, bright readable shapes |
| **Hero, abilities** (`hero`): roles, one objective | 5 - 6.5 m/s | 10 - 25 s | 25 - 55 m | .3 - .55 | 2 - 4 | One main road with side rooms and high ground; corners to break line of sight |
| **Large scale** (`large`): vehicles, 32 players and more | 5 - 7 m/s | 15 - 45 s | 80 - 250 m | .05 - .25 | 3 - 8 | Cover between objectives, separate vehicle and foot routes, distance fog and HLOD |
| **Extraction, survival** (`extraction`): loot, few players, tension | 4 - 6 m/s | 30 - 180 s | 40 - 150 m | .1 - .4 | 3 or more | Landmarks, sound, several exits, places worth the risk |

These have no two teams, so the plan's "spawns" are the way in and the way out:

| Type (`game`) | Run speed | Usual long view | What it needs most |
|---|---|---|---|
| **Co-op against AI** (`coop`) | 4.5 - 6.5 m/s | 20 - 60 m | Arenas with several enemy entrances, a place to hold, a short breather after each |
| **Story** (`story`) | 3.5 - 6 m/s | 15 - 80 m | Rhythm (quiet, hint, fight, reward, view), one clear way on, framed views |
| **Horror** (`horror`) | 2 - 4.5 m/s | 6 - 25 m | Short views, dark with a few sure lights, loops to flee through, sound before sight |

## What every first-person game shares

- The **weapon and hands fill a quarter of the screen all the time.** They deserve the most detail and the best animation in the game: `ue5-character-builder/references/first-person.md`.
- Players see surfaces from 30 cm. Walls, door frames and floors near routes need real textures (`ue5-textures`).
- Readability beats beauty: an enemy must stand out from the background at the usual fighting range. Keep the busiest detail above head height and below the knee.
- Door 1.1 m wide or more (1.4 m where people fight), 2.2 m high; corridors 2 m and up. First person feels narrower than it is.
- Eye height about 1.6 m. Cover to crouch behind is 1.0 to 1.2 m, cover to stand behind 1.9 m and up. Heights in between leave heads sticking out by accident; avoid them.
- Frame rate matters more than in other games: 60 FPS is the floor, and competitive types should aim for 120 and up on the target card.

## Other genres

The skills work for these too. Change the camera and what gets the detail:

| Genre | Changes |
|---|---|
| Third-person action | Camera needs room: ceilings from 3.5 m, corridors from 3 m. The character's back gets the detail |
| Top-down, strategy | Roofs and floors matter, walls hardly. Light by shape and colour, large simple forms |
| Racing, vehicles | Track width in car widths (3 to 5), long smooth curves, fast streaming, detail by speed |
| Exploration, role-playing | One thing worth walking to every 30 to 60 s; more props and stories, fewer lanes |
| Side-scroller | Depth in layers, clear silhouettes on the play plane, no detail that looks like a platform |
