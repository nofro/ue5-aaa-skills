---
name: ue5-map-layout
description: Plan, draw, measure and greybox game map layouts before art - top-down plans, lanes, spawns, objectives, sight lines, cover, high ground and flow, for multiplayer arenas, single-player levels and open areas in Unreal Engine 5. Use whenever the user wants a new map or level, a layout, blockout, greybox, minimap or top-down plan, shares a map picture as reference, or says a map is unfair, too open, too long, confusing, campy, a maze or no fun to move through. Comes before ue5-world-builder, which adds the art.
---

# Map layout

Players remember how a map plays longer than how it looks, and layout is the cheapest thing to change on day one and the dearest after art. So work as a drawing first, a greybox second, and art last. `scripts/layout.py` turns a small plan file into a top-down picture with numbers, so that "this feels unfair" becomes "team A reaches C eight seconds sooner".

## Ask first

For a new map: what kind of place, how it should play, how big and for how many players, and the mood. Read `GameBrief.md` and the project before asking, skip what they answer, and ask the rest in one round with ready choices (`ue5-game-brief` explains how). Small or exact requests need no questions.

## Workflow

1. **Brief.** Game type, mode, team size, how players move (run speed, jump height, special moves, vehicles) and the one idea that makes this place different. Read speed, jump and special moves from the project's character; don't guess them if it exists.
2. **Study references.** For a map picture, name its pattern, count its lanes, note where spawns, objectives and high ground sit, and which space is left empty. Use the structure, not the exact plan: tracing another game's map is copying. Patterns and what to look for: [references/patterns.md](references/patterns.md).
3. **Offer two or three rough plans** with different patterns, one line each on how they play. Let the user pick.
4. **Write `plan.json`** (start from `assets/example_plan.json`, an arena where every route works on foot, or from `example_plan_movement.json` only for a game with wall-running; the fields are explained at the top of `layout.py`). Give each block a place name. Callouts are part of the design.
5. **Measure:** `python scripts/layout.py plan.json --out plans`. Open both pictures and read the report. Change one thing, run again. Repeat until there are no warnings that you can't justify.
6. **Greybox** in Unreal with `scripts/blockout_ue.py`. It keeps to its own folder and tag, so it can be rerun safely.
7. **Walk it** at player height, then have people play it. Numbers catch broken maps; only play finds fun ones.
8. Lock the layout, then hand over to `ue5-world-builder`. Art follows the greybox's collision. If art needs to move a wall, measure again.

## Targets

Set `"game"` in `plan.json` to the type of game (`tactical`, `arena`, `movement`, `retro`, `hero`, `large`, `extraction`, `coop`, `story`, `horror`). The report then lists that type's targets and warns when the plan is outside them. They come from `ue5-game-brief/references/game-types.md` and are starting points, not laws: tell the user which ones you left on purpose. The table shows `arena`, the default.

| Measure (report field) | Aim | Why |
|---|---|---|
| Spawn to first fight (`first_contact_s`) | 5 - 15 s | Longer is a walking game, shorter is a spawn trap |
| `gap_s` on a neutral objective | under 1 s | A fair race |
| Home objectives | same gap, opposite sign | Mirrored in time, not necessarily in shape |
| `lanes` | 3 - 5, one with `detour` 1.15 - 1.4 | One lane is a grinder; a longer flank rewards risk |
| `width_m` of a lane | on-foot 4 - 8, vehicle 1.5 x its width or more | |
| `built_share` | 0.2 - 0.5 | Below this is a field, above it a maze |
| `sight.p95_m` | 25 - 60 m, or the range where the game's rifles stop winning | One or two long lines for snipers, not everywhere |
| `spawn_exposure` | the lowest on the map, and equal | Nobody should die on arrival |
| `vehicle_area_share` | 0.5 - 0.75 in vehicle modes | The rest is where people on foot are safe |

**Limits of the tool:** it measures the ground floor. Upper floors, roofs, bridges and special moves are not in its numbers, so list those routes yourself and time them in the greybox.

## Height and movement

**Build for the moves this game has, and no others.** The starting point is a player who walks, crouches and jumps a little. Wall-runs, slides, grapples, double jumps, zip lines and vehicles go into a map only when the player character has them: check with `ue5-game-brief/scripts/ue_player.py` or in `GameBrief.md`, then read [references/special-moves.md](references/special-moves.md). A reference picture from a game with wall-running is no reason either: take its shapes and flow, and link the heights with stairs, ramps and ladders.

- Three heights are enough to read: low (tunnel, trench), ground, high (roof, ledge). Give every high place at least two ways up **on foot** and one clear weakness.
- Stairs and ramps for every main route; never a jump that must succeed. Steps up to 45 cm (Unreal's default step height), drops up to 3 m without harm.
- Measure the real jump in the project. Things are either clearly low enough to jump on, or clearly too high.

## Finding your way

- One tall landmark visible from most places, off centre, so that it gives direction.
- Each area gets its own shape, colour accent and light. If two screenshots could be confused, players will get lost.
- Light and leading lines (cables, rails, road edges) point at the way on. Bright means go.
- Bound the map with things that explain themselves: cliffs, water, hulls, walls. Avoid invisible walls.

## Performance starts here

Layout decides how much is on screen at once. Bends, big blocks and offset doorways let Unreal skip what is hidden; one straight view across the whole map draws all of it. Before art, stand at the three most exposed places on the sight picture. They will be the slowest views in the finished game, so use them as the test cameras in `ue5-render-optimizer`.

## Report to the user

Show the plan picture, say how it plays in two or three sentences, give the timings, and list anything outside the targets and why you kept it. Say whether it has been play-tested.
