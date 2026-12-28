<div align="center">

<img src="images/banner.jpg" alt="One Unreal level in two styles: a misty industrial site on the left, a golden desert on the right">

# UE5 AAA skills for Claude

**Eleven skills that teach Claude Code to build first-person shooters and other games with Unreal Engine 5 and Blender: worlds, characters and models that look good and run fast.**

![Unreal Engine 5.9](https://img.shields.io/badge/Unreal_Engine-5.9-264f45?logo=unrealengine&logoColor=white)
![Blender 5.2](https://img.shields.io/badge/Blender-5.2-e87d0d?logo=blender&logoColor=white)
![Windows PC](https://img.shields.io/badge/Platform-Windows_PC-3b6ea5)

[Skills](#the-skills) &nbsp;&nbsp; [Samples](#samples) &nbsp;&nbsp; [Install](#install) &nbsp;&nbsp; [Speed](#speed) &nbsp;&nbsp; [Not tested yet](#not-tested-yet)

</div>

The picture above is **one level with two style files**. A style file sets the materials, plants and light, so swapping it changes the whole place. The game scenes on this page are screenshots from Unreal Engine 5.9.

## From a plan to a finished place

<table>
<tr>
<td width="25%"><img src="images/step1_plan.jpg" alt="Map plan from above with routes and spawns"></td>
<td width="25%"><img src="images/step2_sight_lines.jpg" alt="Heat map of how much a player sees from each spot"></td>
<td width="25%"><img src="images/step3_greybox.jpg" alt="Plain grey blocks where the buildings will stand"></td>
<td width="25%"><img src="images/step4_world.jpg" alt="The finished level"></td>
</tr>
<tr valign="top">
<td><b>1. Plan</b><br>Lanes, spawns, objectives and high ground</td>
<td><b>2. Sight lines</b><br>Finds the spots where a player sees too much</td>
<td><b>3. Greybox</b><br>Plain blocks at real size, before any art</td>
<td><b>4. World</b><br>Models, materials, plants and light</td>
</tr>
</table>

## The skills

| Skill | What it does |
|:--|:--|
| 💬 **`ue5-game-brief`** | Asks a few questions with ready choices before anything is built, and remembers the answers |
| 🗺️ **`ue5-map-layout`** | Plans a map from above for your type of game, checks sight lines, cover and routes, then builds a greybox |
| 🏜️ **`ue5-world-builder`** | Turns reference pictures into a whole level in one consistent style |
| ⚙️ **`ue5-hero-modeling`** | Models machines, buildings, props, rocks and trees in Blender with real bevels and wear |
| 🪖 **`ue5-character-builder`** | Builds armoured characters on Unreal's own skeleton, MetaHuman bodies included |
| 🟩 **`ue5-voxel-style`** | Builds colourful voxel worlds, props and animated characters from cubes, modern or classic |
| 🧱 **`ue5-textures`** | Finds free textures that fit the scene, or makes them |
| 💡 **`ue5-aaa-lookdev`** | Materials, lighting, fog and mood |
| 📦 **`ue5-blender-pipeline`** | Cleans, checks, exports and imports assets, and catches z-fighting |
| ⏱️ **`ue5-render-optimizer`** | Measures frame time, finds what is slow and fixes it |
| ✨ **`ue5-polish-pass`** | Finds the small faults that look unfinished, fixes the worst first and shows before and after |

## Made for your game

Claude reads your project first, then asks what is still open: which place, how it should play, how big, may it download textures. Maps are built for the moves your player really has. Wall-running, grapples or vehicles shape a map only if your game has them; otherwise every route works on foot.

There are targets for ten types of game: tactical, arena, movement, retro, hero, large scale, extraction, co-op, story and horror.

## Samples

<img src="samples/16_old_town_alley.jpg" alt="Old-town alley at golden hour with lanterns, barrels and wet cobbles">

**Old-town alley.** The skill worked out which surfaces it needed and found the textures online by itself.

<table>
<tr>
<td width="50%"><img src="images/pump.jpg" alt="Close view of a worn green motor and an orange pump"><br><b>Pump room</b>, modelled in Blender by script</td>
<td width="50%"><img src="images/pilot.jpg" alt="Armoured pilot aiming a rifle"><br><b>Pilot</b> on Unreal's skeleton, so existing animations work</td>
</tr>
<tr>
<td><img src="images/courtyard.jpg" alt="Courtyard with a wall of dark slate blocks"><br><b>Stone courtyard</b>, built from one photo of a slate wall</td>
<td><img src="images/armour.jpg" alt="Three armoured characters in the alley"><br><b>One armour design</b>, fitted to different bodies</td>
</tr>
<tr>
<td><img src="images/forest.jpg" alt="Dense pine forest"><br><b>Forest</b> of 3,000 trees</td>
<td><img src="images/pump_room.jpg" alt="Sunlight falling into a dark pump room"><br><b>Pump room</b> with light through the roof</td>
</tr>
</table>

### Voxel worlds

<img src="images/voxel_autumn.jpg" alt="Voxel village square in autumn at golden hour with three heroes made of cubes">

Villages, landscapes, 61 props and eight animated characters, all built from cubes by script. Another seed gives another world.

<table>
<tr>
<td width="50%"><img src="images/voxel_meadow.jpg" alt="Voxel village in a green valley, seen from above"><br><b>Meadow</b></td>
<td width="50%"><img src="images/voxel_snow.jpg" alt="Voxel village in the snow"><br><b>Snow</b></td>
</tr>
<tr>
<td><img src="images/voxel_canyon.jpg" alt="Voxel village in a sandy canyon by the sea"><br><b>Canyon</b></td>
<td><img src="images/voxel_night.jpg" alt="Voxel village at night with lit lanterns"><br><b>Night</b></td>
</tr>
</table>

More in [`samples`](samples), including the pump room's Blender file.

## Install

You need Windows, [Claude Code](https://code.claude.com), Unreal Engine 5.9, Blender 5.2 and Python 3 with `numpy` and `Pillow`.

1. Download this repository: **Code**, then **Download ZIP**.
2. Copy everything inside `skills` into your game project's main folder. That is `CLAUDE.md` and the `.claude` folder. If you already have a `CLAUDE.md`, merge the two.
3. Fill in the lines at the top of `CLAUDE.md`: your game, its look, and the graphics card and frame rate you are aiming for.
4. Optional: copy `textures` to `RawAssets/Surfaces` in your project. It holds 13 surfaces to start with.
5. Start Claude Code in the project folder and ask for something:

> Plan a small three-lane map for 4 against 4, then build it as a greybox.

> Do a polish pass on this map and show me before and after.

> Make my level look like these pictures, and keep it at 60 FPS.

## Speed

GPU time on an RTX 5080 at 1440p, Epic settings (120 FPS leaves 8.3 ms):

| Scene | GPU time |
|---|---|
| Stone courtyard | 2.9 ms |
| Old-town alley | 3.7 to 4.5 ms |
| Alley with three armoured characters | 5.2 ms |
| Forest of 3,000 trees | about 6 ms |
| Voxel village and valley, modern look | 4.9 to 5.3 ms |
| The same, classic look | 3.7 ms |

These use Unreal's default upscaling (TSR): a 1440p picture is drawn at about 1600 x 900. At full 1440p the voxel village takes 8.0 to 8.3 ms, 6.0 ms in the classic look; the other scenes weren't measured that way. A slower card needs more time. Measure on the weakest one you want to support; `ue5-render-optimizer` shows how.

## Not tested yet

- Walking through the voxel worlds as a player. Endless worlds and digging are only planned, not built
- The question and polish skills in a full project from start to finish. Their scripts are tested
- Graphics cards other than the RTX 5080, and a packaged game
- A full match with gameplay, effects and network play
- MetaHuman skin, hair and face rig. Body shape and armour work
- Installing items from Fab. Searching it and reading your library work
- Most advice in `epic-docs-notes.md` comes from Epic's documentation and wasn't measured here

## Credits

- Five of the textures are scans from [ambientCG](https://ambientcg.com) (CC0): Rock030, Ground037, Ground103, Bark014 and Planks023A. The other eight are generated.
- The sample characters use Epic's mannequin and MetaHuman bodies. Those models are not included; the scripts build the character inside your own Unreal project.
- NVIDIA's DLSS plugin is not included.

## License

[MIT](LICENSE) for the skills, scripts, samples and generated textures. The five ambientCG scans listed above stay CC0. Epic's characters shown in the screenshots belong to Epic Games.

This is a fan-made project, made with Claude. It isn't connected to Epic Games, NVIDIA, the Blender Foundation or Anthropic.
