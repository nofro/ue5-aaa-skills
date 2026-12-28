---
name: ue5-game-brief
description: Ask the user the few questions that decide how an Unreal Engine 5 game, map, character, weapon, model, texture set or look should turn out, before anything is built, and remember the answers for the whole project. Use at the start of every request to make, redesign or restyle something for a game, above all when the prompt is short or open ("make another map", "add a boss room", "make a cool gun", "make it look better"), when a project has no GameBrief.md yet, or when the user says "ask me" or "plan this with me". Knows FPS types (tactical, arena, movement, large-scale, hero, extraction, co-op, story, horror, retro) and also works for other genres. Other ue5 skills start from its answers.
---

# Game brief: ask first, then build

A short prompt leaves most decisions open. Guess them and the user gets a finished map they didn't want. Ask everything and they get a form instead of a game. So ask **a few questions with ready answers, once**, and then work through to the end.

## Workflow

1. **Look before asking.** Read `GameBrief.md` in the project root, `CLAUDE.md`, any picture in the message, and the project itself: the player character (`scripts/ue_player.py` reads speed, jump, camera and signs of special moves), existing maps, style files, `surfaces.json`, target hardware. Whatever these answer is not a question. Say in one line what you found.
2. **Pick the questions** from the tables below. Keep those where different answers lead to clearly different results, and drop the rest.
3. **Ask in one round:** three or four questions, each with two to four concrete choices. Use the question tool (`AskUserQuestion`) if there is one; otherwise a short numbered list that can be answered with "1b 2a 3c".
4. **Repeat the plan** in three to six lines: what you will make, the answers, and what you decided yourself. Then start; don't wait for another yes unless the plan holds something the user must allow (step 6).
5. **Save what lasts.** Answers about the whole game go into `GameBrief.md` (start from `assets/GameBrief.md`), so that they are never asked twice. Answers about this one map or model go into its own section there.
6. **Permissions in the same round:** downloads (site, number, size), installs from Fab, anything that costs money or credits, and changes to existing content. One question that covers them is better than a stop halfway.

## Good questions

- **Offer real choices,** not "what do you want?". "Tight rooms with two floors" and "one long street with side alleys" can be pictured; "indoor or outdoor" can't.
- **Put your recommendation first** and mark it, with the reason in a few words: what fits their game, not what is easiest to build.
- **Say what each choice changes** in play, look, time or frame rate.
- **Plain words.** Explain any term a player wouldn't know.
- **Let ideas in.** The user may answer with something else entirely, and that answer wins.
- "You choose" is an answer. Then choose, say what you chose, and don't ask again.

**Second round:** only when an answer opens a real fork that couldn't be seen before, at most two questions. After that, decide small things yourself and list them in the report.

**Don't ask when** the request is small or already exact ("make this wall 3 m high"), when it is a fix or a measurement, when the user said to just do it, or when nobody is there to answer. In the last two cases write your assumptions at the top of the report instead.

## The whole game (once per project)

| Question | Changes |
|---|---|
| What kind of game is it? (offer the nearest types from [references/game-types.md](references/game-types.md)) | Map size, sight lines, speed, detail, frame budget |
| How do players move? (walk, crouch and jump / with sprint, slide and climbing / with wall-runs, grapples or double jumps / with vehicles) | Heights, gaps, widths. Read it from the character if there is one. **Never assume a special move:** without a sign of it, maps are built for walking |
| Who plays together? (alone, co-op, small teams, large teams) | Spawns, lanes, sight lines, budget for characters |
| What should it look like? (two or three references, or directions you propose: realistic, stylised, or built from cubes) | Style file, light, textures. Cubes: `ue5-voxel-style` has its own questions |
| Weakest graphics card and frame rate? | Every budget |
| Will it be sold? | Which asset licences fit |

These are six, so ask in two rounds, or take the four that the current task needs and fill in the rest later.

## One task

| Task | Ask about |
|---|---|
| **Map or level** | What place it is (offer 3 that differ from the maps they have); how it plays (pattern, one idea that makes it special); size and player count; time of day and mood |
| **Restyle, "look better"** | Which direction (offer 2 or 3 moods); what must stay; how far to go: light only, light and materials, or new pieces too |
| **Character** | Role and personality in one line; armour, cloth, robot or real face; seen from first person, third person or both; hero or one of many |
| **Weapon or held item** | Type and how it should feel; condition (new, worn, home-made); which parts move; seen in first person or only in the world |
| **Prop, building, kit** | What it is for in play (cover, landmark, background); how close players get; style and age; single piece or a set |
| **Textures** | The place and its age; clean or worn; may files be downloaded |
| **Polish pass** | Which part matters most (look, feel, frame rate, everything); what must not change; how far to go |
| **Performance** | Usually nothing: measure first. Ask for the target card and FPS if neither is written down |

## An example

> "make another map, use some nice textures"

The project has two outdoor sci-fi maps, a first-person character that walks, sprints and jumps, and no word about downloads. So the round is:

1. **What kind of place?** Overgrown temple ruins (recommended: nothing like your other two) / Flooded old town / Mountain monastery in snow
2. **How should it play?** Two floors linked by stairs and ramps (recommended: your other maps are flat) / Ring around a courtyard / Two long lanes with crossings
3. **How big?** Small, 1v1 to 3v3 / Medium, 4v4 to 6v6 / Large, 8v8 and up
4. **May I download textures?** Up to 10 sets from ambientCG, free for any use, about 400 MB at most / Only use what is there / Make them myself, no downloads

If the script had found a wall-run or a grapple, question 2 would offer a layout that uses it. Not asked: speed and jump height (read from the character), engine version, frame rate (in `CLAUDE.md`).
