# NVIDIA features

## Check first

1. **Is the plugin there?** Unreal doesn't include DLSS. It comes from NVIDIA's developer site and goes in the project's `Plugins/` folder. The user must download it and accept its licence; don't do that for them.
2. **Is it all in one place?** The download holds several plugins. `DLSS` covers Super Resolution, DLAA and Ray Reconstruction. Frame Generation is `StreamlineDLSSG`, which needs `StreamlineCore` and `StreamlineNGXCommon`. Reflex is `StreamlineReflex`. There is no separate Ray Reconstruction plugin, whatever a guide says.
3. **Does it match the engine?** Each build is for one engine version. In late December 2026, NVIDIA listed full builds up to UE 5.8. For 5.9 it had only a beta made for *Preview 2*, marked as not for shipping games. Look at the current page before planning around it. If there is no build, use TSR and say so. See "When the plugin won't load" below.
4. **Do the console variables exist?** DLSS and Streamline settings aren't in the engine. Verify each name in the plugin's source (`check_cvars.py --plugins <Project>/Plugins`) or by typing it in the console followed by `?`.

Every NVIDIA option needs a fallback, since many players don't have an RTX card. Ask the plugin whether a feature is supported, and hide the ones that aren't.

## When the plugin won't load

Prebuilt plugins only load in the exact engine build they were made for. Compare `BuildId` in the plugin's `Binaries/Win64/UnrealEditor.modules` with the one in `<UE>/Engine/Binaries/Win64/UnrealEditor.modules`. If they differ, compile the plugin from its included source (needs Visual Studio's C++ tools). Never edit the BuildId to match: that loads code built for a different engine.

```powershell
& "<UE>\Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=<Project>.uproject" -WaitMutex
```

Tested: the 5.9 Preview 2 beta (plugin 8.9.1) didn't match the 5.9.0 release, and compiled without errors in about a minute.

**Prove it is running.** If DLSS isn't active, Unreal quietly uses TSR and the picture still looks fine. Search the project's log in `Saved/Logs` (not the terminal output) for:

- `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1`
- `Creating   NGX DLSS Feature SrcRect=[0x0->2562x1441], DestRect=[0x0->3840x2160]`, which gives the real input and output sizes
- `DenoiseMode=DLSSRR` on the same line when Ray Reconstruction is on

`Using DRS Overridden Preset` means the player's NVIDIA App is choosing the DLSS model, so timings on that PC may not match other PCs.

## What each one does

| Feature | What it does | Needs |
|---|---|---|
| Super Resolution | Renders smaller and upscales. The main speed gain. | Any RTX |
| DLAA | Same model at full resolution. Quality, not speed. | Any RTX |
| Ray Reconstruction | One AI denoiser for ray-traced light. Better, but costs GPU time. | Any RTX |
| Frame Generation | Adds generated frames. Looks smoother; does **not** lower latency. | RTX 40 or newer |
| Multi Frame Generation | Several extra frames per real one. | RTX 50 |
| Reflex | Lowers input latency when the GPU is the limit. | GTX 900 or newer |

"Game boost" isn't one engine feature. Reflex *Enabled + Boost* is the part a game controls. GPU overclocking belongs to the player's NVIDIA App, so leave it out of the game.

## Super Resolution

| Output | Start with | Render scale |
|---|---|---|
| 1080p | DLAA or Quality | 100% / 67% |
| 1440p | Quality | 67% |
| 4K | Quality or Balanced / Performance | 67% / 58% / 50% |

- With console variables, turn it on with `r.NGX.DLSS.Enable 1` **and** set `r.ScreenPercentage` (66.7 Quality, 50 Performance, 100 DLAA). Keep `r.AntiAliasingMethod 4` and `r.TemporalAA.Upscaler 1`, since DLSS plugs into that path. In Blueprint, get the scale from `GetDlssModeInformation` rather than hard-coding it.
- `r.NGX.Enable` is read-only and already 1. Don't put it in a settings menu.
- Don't set `r.MipMapLODBias`. Unreal already derives a bias from the render scale, and a second makes textures shimmer.

**Measured** on an RTX 5080 at 4K output, one indoor Lumen scene at Epic GI and reflections, average GPU time of two runs each. The driver was forcing DLSS preset L.

| Render scale | TSR | DLSS | DLSS + Ray Reconstruction |
|---|---|---|---|
| 50% | 6.8 ms | 7.8 ms | - |
| 67% | 9.9 ms | 11.5 ms | 13.1 ms |
| 100% | 18.4 ms | 23.1 ms (DLAA) | - |

At the same render scale DLSS cost *more* than TSR here. Its gain is quality: at 50% it was cleaner than TSR at 50%, so a lower scale may be acceptable. Compare DLSS at one step lower against TSR, not both at the same scale. Only still frames were compared, so check motion yourself.
- Ghosting usually means missing motion vectors: check materials that animate with World Position Offset, and particles.

## Ray Reconstruction

It replaces Unreal's denoisers, so those have to be off or the image is filtered twice.

**Best way:** the plugin's *Enable DLSS-RR* Blueprint function. It turns the denoisers off, remembers their old values, and restores them when RR is switched off. With console variables, NVIDIA's guide lists:

```ini
r.NGX.DLSS.DenoiserMode=1
r.Lumen.Reflections.BilateralFilter=0
r.Lumen.Reflections.ScreenSpaceReconstruction=0
r.Lumen.Reflections.Temporal=0
r.Shadow.Denoiser=0
```

- The four engine variables exist in 5.9. The first belongs to the plugin.
- `r.Shadow.Denoiser` affects ray-traced shadows only. It does nothing for Virtual Shadow Maps.
- Don't put these in `DefaultEngine.ini`. Anyone without RR would then get noisy reflections. Set them with the switch, and put them back when RR is off.
- In the test above RR added about 1.6 ms, and in still frames of a scene without much noise it looked about the same. It is most useful where reflections or shadows are visibly noisy.
- Compare with RR on and off, in motion. Users have reported fine normal-map detail being smoothed away.

## Frame Generation

- Use it to turn a good frame rate into a smoother one. Get at least 60 real FPS first; from 30 it feels sluggish and shows artifacts.
- Always enable Reflex with it. NVIDIA's plugin does so by default (`t.Streamline.Reflex.Auto`).
- Windows needs Hardware-accelerated GPU scheduling switched on.
- It works in a standalone game window or a single *New Editor Window* PIE session, never in the editor's own viewport or with `-RenderOffscreen`. The plugin switches it off when the window loses focus.
- Unreal's own FPS counters don't see generated frames. Use `stat dlssg`, or `GetDLSSGFrameTiming`: if frames presented is 1, it isn't running, whatever mode is set.
- **Report real and displayed FPS separately, and tune with it off.** Generated frames hide a slow game from the counter.
- Turn it off in menus, loading screens and video, and while the resolution changes.
- If thin details smear, try `r.Streamline.DilateMotionVectors 1`. With HDR output, NVIDIA advises `r.Streamline.TagUIColorAlpha 0`.
- Keep the HUD in the UI layer so that it isn't warped.

**Measured** on an RTX 5080 in a 1600x900 window, DLSS Quality, Reflex on, two rounds:

| Mode | Real FPS | Displayed FPS |
|---|---|---|
| Off | 268 | 268 |
| 2x | 192 | 389 |
| 4x | 153 | 615 |

The real rate dropped 28% at 2x and 43% at 4x, and the game only responds at the real rate. The cost will differ at other resolutions. Picture quality of the generated frames was not judged.

## Reflex

Unreal includes a Reflex plugin (off by default) with Blueprint calls: `GetReflexAvailable` and `SetReflexMode` (Disabled, Enabled, Enabled + Boost). If you install NVIDIA's Streamline plugin, use its Reflex and leave the built-in one off, so that only one of them controls frame pacing.

Offer *Enabled* by default. *Boost* keeps GPU clocks up, which helps when the CPU is the limit and costs power.

## Settings menu

Group them as: Upscaler (TSR / DLSS / others), Quality, Ray Reconstruction, Frame Generation, Reflex. Grey out what isn't supported, and give the reason.
