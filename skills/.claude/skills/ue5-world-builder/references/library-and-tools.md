# What the user already owns, and free help

Read this at the start of a task, before building or downloading anything. A good asset the user owns beats a new one, and Unreal ships tools that save work.

## 1. Look in the project and the engine

```python
runpy.run_path(r"<this skill>/scripts/ue_inventory.py")["inventory"]()      # reads only
```

It lists the content packs in the project, plugins the user added, and useful engine plugins with on or off. Turning a plugin on changes the project and needs a restart: ask first.

## 2. Look in the user's Fab library

UE 5.9 has Epic's own tools for this: the toolset `FabToolset.FabToolset`, through Unreal's MCP server (plugins `ModelContextProtocol` and `ToolsetRegistry`; Fab itself is on by default). Names and arguments as `describe_tools` gives them:

| Tool | What for | Sign-in |
|---|---|---|
| `SearchFabMyLibrary` | Everything the user owns; `keywords`, `count` up to 24 | Needed |
| `SearchFabListings` | The whole shop; `bFreeOnly`, `minAverageRating`, `assetFormats`, `listingTypes`, `licenses` | No |
| `GetFabListingDetails` | Description, tags, licences, prices, whether AI training is forbidden. A price of 0 with `discountEndDate` is a sale that ends | Needed |
| `InstallFabListing` | Installs an owned or free item into the open project (not run by this skill yet) | Needed |

**Read the whole library, every time a new task starts.** With the editor open and its MCP server running:

```bash
python scripts/fab_library.py --port 8000
```

It lists every item by type, with link, newest engine version, and whether it can be added here. By hand: `SearchFabMyLibrary` with `count` 24, then again with `nextCursor` as `cursor` until none comes back. Don't search the library by keyword: it matches titles only, so "forest" does not find a forest pack called Frostscape. Don't rely on what the launcher shows either: it showed 6 products where this list had 87. The user adds things between sessions, so an old list is out of date. Go through every type: environments, characters, materials, animations, effects, sounds, game systems, templates and plugins. Then tell the user in two or three lines which items suit this task, which don't, and why. For example, a forest pack for its rocks and trees, a hero character for its animations, a 2D framework for nothing in a 3D shooter.

Judge a listing by its details and pictures, not by its name. If an item is a whole project, open it separately and migrate only what the level needs.

"Not signed in to Fab" means the user has to sign in once: in the editor's Fab window, or in the browser page that `FabSignIn` opens. Tell them, and wait. Never sign in for them, and never read the Epic Games Launcher's own files: they hold login data. If they'd rather not, a screenshot of **My Library** in the launcher is enough to work from.

No MCP server? The user can add an item by hand: Fab window in the editor, My Library, Add to project.

## 3. Search for something free that fits

```
SearchFabListings {"keywords": "stone wall", "bFreeOnly": true, "minAverageRating": 4, "assetFormats": "unreal-engine", "count": 8}
```

Search by thing and style, two or three words. Then sort out what doesn't fit:

- **Installable:** `installOptions` must not be empty. `complete_project` can't be added to a game. The user opens it as its own project and migrates the parts they want.
- **Version:** `engineVersions` up to the project's. Older asset packs mostly work; code plugins need the exact version.
- **Style:** it has to match the style file. Three good packs from three artists look worse than one plain kit.
- **Cost:** check triangles, texture sizes, materials and Nanite after installing, like any other asset (`ue5-render-optimizer`).
- **Reviews:** a 5.0 from two people says little. Prefer many ratings, or Epic and Quixel.

**Ask before installing**: name the item, seller, licence, link and what it is for. "Free" can end, and a code plugin runs code on the user's computer, so suggest one only for a clear need and from a seller with many reviews.

## 4. Licences

| Shown on Fab | In a game | Watch out |
|---|---|---|
| Standard (Personal or Professional) | Yes, commercial too. The tier depends on yearly income, so the user picks it | Never pass the files on by themselves |
| CC BY | Yes | Credit the author in the game; keep a list |
| CC0 | Yes | Nothing |
| UE Marketplace License | Yes, in Unreal games | As Standard |
| Anything marked "UE-Only" (much of Epic's own content, such as Paragon) | Only in Unreal products | Don't take it to another engine |

If a listing forbids AI training (`aiTrainingForbidden`), don't upload its files or pictures to a generator. Using it in the game is fine. Write every item into the project's asset list: name, seller, link, licence, date. This is a summary from December 2026; the listing and its licence text decide.

## 5. What Epic's own packs are good for

Many users own these from the old Marketplace. PACK adds to the open project, PROJECT opens on its own and you migrate parts. All of them forbid AI training, and most are for Unreal products only.

| Item | Kind | Use it for |
|---|---|---|
| City Sample Buildings | PACK (to 5.4) | 2,000+ modular walls, corners and entrances. Study how a facade is split, or use as background city |
| City Sample | PROJECT | Big-city streaming, crowds, traffic; very large download |
| Paragon: Agora and Monolith Environment | PACK | 500+ stone and temple pieces, foliage; near to a frontier-ruin look |
| Sun Temple, Soul: Cave | PACK | Older and light: layouts and blockouts, not close-ups |
| Open World Demo Collection | PACK (to 5.2) | Scanned rocks, cliffs, ground, trees |
| Electric Dreams Env, Project Titan | PROJECT | Learn PCG and open-world building; Titan is an art jam, so not a model for performance |
| Automotive Beach / Winter Scene | PACK (to 5.3) | Golden low sun and snow light; asphalt, plants, rocks |
| Automotive Materials | PACK (to 5.7) | 164 materials: car paint, metal, leather, plastic for vehicles, robots and armour |
| Game Animation Sample | PROJECT | First choice for player movement: motion matching, climbing and vaulting |
| Paragon heroes | PACK | Characters with full animation sets. Sci-fi soldiers: Lt. Belica, Steel, Twinblast, Wraith, Revenant. Animations must be retargeted to Manny |
| Mannequins Asset Pack | PACK (to 5.6) | Manny and Quinn; same skeleton as MetaHumans |
| Control Rig Samples Pack, Control Rig Vehicle Builder | PACK, PLUGIN | Rigs for robots, creatures and vehicles |
| Content Examples | PROJECT | A working example of nearly every engine feature |
| Water Planes, Realistic Rendering, UE4 effect samples | PACK/PROJECT (UE4) | Outdated: UE 5 has a Water plugin, Lumen and Niagara. Look, don't build on them |

A pack last updated for an older version usually opens in 5.9, but turn on Nanite, check its materials and measure it. "Fab does not offer a download for this entitlement" means it is owned but can't be fetched.

## 6. Places to start

All were free on Fab in December 2026. None has been installed or tested by this skill, so check price, licence and version again.

| Need | Free listing |
|---|---|
| Movement and animation for a player | Game Animation Sample (Epic; whole project, migrate from it) |
| Real scanned places to learn from or migrate | Medieval Village, Dark Ruins, Derelict Corridor, Military Trench Megascans Samples (Quixel; whole projects) |
| Village and town | Advanced Village Pack; FANTASTIC - Village Pack (stylised) |
| City, canal streets | Soul: City (Epic); Asian Canal Environment |
| Rocks and nature | Rock Collection 04 (Shadowmire); temperate Vegetation: Foliage Collection and Meadow Flowers (Project Nature); Open World Demo Collection (Epic) |
| Landscape material | MW Landscape Auto Material |
| Characters with animations | Paragon heroes (Epic), such as Wraith and Greystone |
| Effects | Perfect Fire VFX, Wind VFX (Vefects); Niagara Footstep VFX (Sidearm) |

Free outside Fab: ambientCG and Poly Haven for textures and skies (`ue5-textures`).

## 7. Tools inside Unreal worth using

**Setup, once per project (UE 5.9):** *Unreal MCP* and *All Toolsets* are on by default, and the server starts with the editor at `http://127.0.0.1:8000/mcp`. If nothing answers there, check both in Edit > Plugins, and *Auto Start Server* under Editor Preferences > Model Context Protocol. For Claude Code run `ModelContextProtocol.GenerateClientConfig ClaudeCode` in the editor's console: it writes `.mcp.json`, and Claude has to be started from the folder that holds it, after the editor. An editor started by a script needs its own port: `-ModelContextProtocolPort=8123`.

Through the MCP server, find them with `list_toolsets` and read one with `describe_toolsets`:

| Toolset | Use |
|---|---|
| `PerfToolset` (GPU, CSV, stats, memory) | Find what costs time, together with `ue5-render-optimizer` |
| `PCGToolset` | Scatter by rules over big areas |
| `EditorToolset` (materials, textures, static and skeletal meshes) | Read and change assets without a script |
| `NiagaraToolsets` | Build and check effects |
| `TextureGraphToolset` | Textures from nodes |
| `NavMeshToolset` | Check where AI can walk |

### Epic's own skills and example graphs for PCG

For scattering, forests, streets and town blocks, start from these instead of building a graph from nothing. They are in the 5.9 installation; this pack has not run them yet.

- **Written skills:** `Engine/Plugins/PCG/Skills/SKILL.md` and the folders beside it (graph editing, debugging, performance, generation while playing). Plain text, read them directly.
- **Skills inside the editor:** turn on the `PCGToolset` plugin, then read `Skill_PCGGraphGeneration` through the MCP server first. Epic calls that step mandatory. Others: `Skill_PCGShapeGrammarDefinition` (facades, fences, corridors), `Skill_PCGInstancingOnMeshActor` (small details over a surface), `Skill_PCGBiomeCore`, `Skill_InstantLevelOperations` (scatter or align a selection once).
- **Example graphs:** the `PCGPrimitives` plugin, `Content/Examples`, sorted into Basics, Buildings, City, Forest and Road. `City_European_Medieval_1km_2_arteries` is near to an old town. Copy an example and change it.
- Work on one graph at a time, show the plan before a large edit, and check the points with the Data View tool.

These plugins are experimental, and turning them on changes the project: ask first.

Seen in the 5.9 editor; only the Fab search and Python scripting were used here. A community plugin with an older version of the same tool, such as "Python Scripting Tools for UE 5.8", isn't needed in 5.9.
