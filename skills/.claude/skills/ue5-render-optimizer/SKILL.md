---
name: ue5-render-optimizer
description: Measure and improve Unreal Engine 5 frame rate while keeping the picture - Lumen, Nanite, Virtual Shadow Maps, MegaLights, volumetric fog, TSR, DLSS, frame generation, Reflex, scalability presets and console variables. Use for low or uneven FPS, stutter, hitches, GPU or CPU bottlenecks, noise, ghosting or shimmer, choosing render settings for a target GPU or frame rate, building a graphics settings menu, or before writing any r.* or sg.* setting. Pairs with ue5-aaa-lookdev (how it looks) and ue5-blender-pipeline (assets).
---

# Unreal render performance

Find what is slow, change that one thing, and prove it helped. Guessing at settings makes the game uglier without making it faster, because most frames are limited by one or two passes.

## 1. Set the target

Agree on hardware, resolution and FPS. Then work in milliseconds:

| FPS | 30 | 60 | 90 | 120 | 144 | 180 | 240 |
|---|---|---|---|---|---|---|---|
| Frame budget (ms) | 33.3 | 16.7 | 11.1 | 8.3 | 6.9 | 5.6 | 4.2 |

Aim for about 10% under it. If the user develops on a fast card, ask what the players will have: 120 FPS on an RTX 5080 can be 40 on a mainstream GPU.

**Windows PC only.** The user makes games for PC, so give no advice, budgets or settings for other platforms. In a new project, offer this once (it is project-wide, so ask first, and add to the files instead of replacing them):

- In the `.uproject`: `"TargetPlatforms": ["Windows"]`, and `{"Name": "AndroidFileServer", "Enabled": false}` under `Plugins`. Unreal has that plugin on by default.
- In `Config/DefaultEngine.ini`, DirectX 12 with Shader Model 6 only, so that shaders aren't built for older systems too:

```ini
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
-D3D11TargetedShaderFormats=PCD3D_SM5
```

The game then needs a DirectX 12 card with Shader Model 6. It runs this way in UE 5.9.0; a packaged build wasn't tested. This makes builds smaller, not frames faster.

PCs differ a lot: plan for the weakest card the game should support, and give players the quality levels in section 5.

## 2. Measure

**Quick look, in the editor.** The MCP server's performance toolset (when enabled) has `StatsToolset.GetFrameTimings` and `GpuProfilerToolset.TriggerGPUProfile`, which return numbers rather than on-screen text. The profiler needs `minInclusiveMs`; 0.1 hides the clutter. Otherwise use `stat unit`, `stat gpu` and `ProfileGPU`. Editor numbers are for finding the slow pass, not for claims: the editor adds its own cost.

**Real numbers, UE 5.9.** Run the game by itself, and let the engine record it:

```powershell
& "<UE>\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "<Project>.uproject" /Game/Maps/L_Test -game -RenderOffscreen -ResX=2560 -ResY=1440 -ForceRes -unattended -nosound -AgentCapture=before -AgentPerf=15 -AgentCaptureExit "-ExecCmds=r.VSync 0,t.MaxFPS 0"
```

This writes `before.png`, `before.json` and `before.perf.json` to `<Project>/Saved/Agent/`. Change one thing, run it again as `after`, then compare:

```bash
python scripts/compare_perf.py before.perf.json after.perf.json --budget 8.3
```

- The first run compiles shaders and is slow. Discard it.
- **Set every quality level in both runs**, even the ones you think are default. Unreal saves `sg.*` values to `GameUserSettings.ini`, so the last run's settings leak into the next.
- Run each version twice, in turn (A, B, A, B). If A differs from A as much as from B, there is no result.
- Look at the average beside p50. If p50 is well below the average, or below the GPU time, frames are arriving in bursts and p50 flatters. Cap to the target (`t.MaxFPS 120`) and see whether p99 holds. Example: with no cap, an indoor test level with virtual shadow maps ran at 6 ms on average with stalls up to 157 ms. Capped at 120 its longest frame was 9.3 ms. So ship with a frame cap or VSync on by default.
- Search the project's log for `Failed to compile Material`. The game then runs with a grey checkered stand-in, and the timings are for the wrong scene. Materials can work in the open editor and still fail here if a texture setting was never saved.
- Check that the files exist and look at the PNG. The process can exit with 0 even when the map failed to load.
- In Git Bash, run `export MSYS2_ARG_CONV_EXCL="*"` first, or it rewrites `/Game/...` into a Windows path. PowerShell is fine.
- **Check that the GPU is free, before and after every run:** `scripts/gpu_users.ps1` (Windows) lists other programs using it. Look for a packaged game too, not only editors. Example: another game in the background turned a steady 8.3 ms, longest frame 8.5, into stalls of over 100 ms, and it looked just like stutter in the level. Never close the user's programs; ask, or wait.
- For final figures, measure a packaged Test build.

## 3. What is the limit?

- **GPU time ≈ frame time:** GPU limited. Go to step 4.
- **Game time is highest:** too much Tick, AI, physics or Blueprint work. Use `stat game` or Unreal Insights. Render settings won't help.
- **Render thread is highest, with GPU time well below it:** (if they are close, the render thread is only waiting for the GPU) too many separate objects or draw calls. Use Nanite, instancing, or merge small props. Fewer shadow-casting lights help too.
- **Average is fine but p99 is bad:** it hitches. Look at shader compilation (`r.PSOPrecaching`), streaming, spawning and garbage collection.

**Say at which resolution the frame was really drawn.** With `r.ScreenPercentage 0`, Unreal's default, a 1440p window is drawn at about 1600 x 900 and scaled up by TSR. The voxel village took 4.9 ms that way and 8.0 ms at `r.ScreenPercentage 100`.

Quick test for GPU limits: drop `r.ScreenPercentage` to 50. If the frame time barely changes, resolution isn't the problem.

## 4. Fix the slowest pass

Prefer content fixes to global settings. One bad light or material often costs more than a whole quality level.

| Slow pass | Look at first | Then |
|---|---|---|
| Lumen GI | Many small emissive objects, overlapping huge meshes | `sg.GlobalIlluminationQuality` 3 → 2 |
| Lumen reflections | Large glossy floors | Lower Max Roughness To Trace in the Post Process Volume (0.4 → 0.3), or `sg.ReflectionQuality` 3 → 2 |
| Shadow depths (VSM) | Things that move every frame: foliage wind, big World Position Offset, moving sun. They refresh the cache. | Limit WPO distance; `sg.ShadowQuality` |
| Many shadowed lights | Radius too large, overlap | Shrink radii, turn off shadows on small fills, or use MegaLights |
| Base pass, Nanite | Masked materials, expensive or numerous materials | Simplify, use opaque geometry |
| Translucency | Overlapping smoke, glass and particles | Fewer and smaller layers |
| Volumetric fog | View Distance on the **Exponential Height Fog** component | Shorten it indoors; `r.VolumetricFog.GridPixelSize` 8 → 16 |
| Post process, TSR | Output resolution | Lower render scale |

Always look at the picture afterwards, in motion as well. Upscaler, Lumen and MegaLights faults show up as ghosting, boiling noise or shimmer that a still can't show.

## 5. Quality levels in UE 5.9

From the engine's own `BaseScalability.ini`:

| Level | Lumen GI (`sg.GlobalIlluminationQuality`) | Lumen reflections (`sg.ReflectionQuality`) |
|---|---|---|
| 0 Low | off | off |
| 1 Medium | on, cheap irradiance volume ("Lumen Lite") | **off**, screen-space only |
| 2 High | full, reduced | on, half resolution |
| 3 Epic | full | on, full resolution |
| 4 Cinematic | full, much heavier | on; for renders, not play |

- Medium GI is a good base for very high frame rates, but Medium **reflections** turn Lumen reflections off. Mirrors and wet floors then lose anything that is off screen. For high FPS with good reflections, use GI 1 with reflections 2.
- Hit lighting is only allowed at GI level 3 and up.
- Set levels through scalability groups so that players can change them. Hard-coding their contents in `DefaultEngine.ini` breaks the settings menu.

Starting points, to be measured and not trusted:

| Goal | GI | Reflections | Shadows | Render scale |
|---|---|---|---|---|
| Best picture, 60 FPS, high-end GPU | 3 | 3 | 3 | 67 - 100% |
| Balanced, 60 FPS, mid-range GPU | 2 | 2 | 2 | 60 - 67% |
| Competitive, 120+ FPS | 1 | 1 or 2 | 1 or 2 | 50 - 67% |

## 6. Feature notes

- **Before building or fixing content**, read [references/nanite-lumen-shadows.md](references/nanite-lumen-shadows.md): what each system needs from the meshes. For materials, effects, streaming, first-time stutter, landscapes or characters, see the matching section of [references/epic-docs-notes.md](references/epic-docs-notes.md).
- **Nanite:** on for nearly all opaque meshes, simple ones too, because of the shadows.
- **Hardware ray tracing:** better reflections and off-screen light, at a cost in GPU and memory. Compare it with software Lumen in your own scene.
- **Ray tracing culling:** `r.RayTracing.Geometry.NiagaraSprites` and `NiagaraRibbons` can be 0 when effects needn't show in reflections. **Leave `InstancedStaticMeshes` on.** Turning it off removes all instanced meshes (often most of a modular level) from ray-traced light and shadow.
- **MegaLights:** many shadowed lights at a mostly fixed cost. By default it traces rays for shadows and ignores the sun, which stays on Virtual Shadow Maps. With only a few lights it can be slower.
- **Renamed in 5.9:** only `r.MegaLights.MinSampleWeight` and `r.MegaLights.LightAttenuationFalloff` moved to `r.LightCulling.*`. The rest kept their names.
- **TSR:** good default upscaler for every GPU. 67% suits most games.
- **NVIDIA** (DLSS, Ray Reconstruction, Frame Generation, Reflex): read [references/nvidia.md](references/nvidia.md) first. The plugin isn't part of Unreal, and its 5.9 support was only a beta in December 2026.

## 7. Console variables

Unreal accepts misspelled and invented names in `.ini` files without an error, so a wrong setting looks applied. Check every name against the installed engine before writing it:

```bash
python scripts/check_cvars.py --engine "<folder containing Engine>" --file "<Project>/Config/DefaultEngine.ini"
```

It lists names as ok, renamed or missing, and takes under a minute. Test a value in the console first, and save it to config only once it has proved itself. Ask before changing project-wide settings, since some recompile every shader.

## 8. Report

Give: the target, hardware and resolution, what limited the frame, each change with before and after (p50 and p99), what it cost visually, and anything not tested. If nothing improved, say so and undo the change. Count generated frames separately from real ones.
