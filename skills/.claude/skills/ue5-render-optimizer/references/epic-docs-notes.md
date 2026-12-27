# Notes from Epic's documentation

What Epic's Unreal 5.9 pages say that changes how a level, character or build should be made. Read in December 2026 and summarised, **not all tested here**. PC only: advice for other platforms was left out. Pages: `https://dev.epicgames.com/documentation/unreal-engine/<page>`. The console variables were checked to exist in 5.9.0. Some pages are old (they talk about version 4.x); where that matters it is noted.

Contents: 1 Meshes and Nanite · 2 Foliage · 3 Materials and textures · 4 Lights, shadows, fog · 5 Exposure and grade · 6 Picture sharpness and resolution · 7 Hitches and loading · 8 Large levels · 9 Landscape and water · 10 Characters and hair · 11 Effects · 12 Game code

## 1. Meshes and Nanite (`working-with-naniteenabled-content`, `nanite-technical-details`)

- A mesh should store fewer vertices than triangles. At 2 vertices per triangle something is wrong: flat shading everywhere, or every face its own UV island. It costs speed and disk space. `prep_for_ue5.py` checks this.
- Parts buried deep inside others are nearly free. Many layers lying just under the visible surface are not: they can't be culled and are drawn on top of each other. So don't stack thin plates to build up detail.
- Set *Max World Position Offset Displacement* on every material that moves vertices.
- The fallback mesh is what Lumen's hardware ray tracing, and complex collision use. Look at it once for large pieces.
- Trimming Nanite data saves download size, not frame time.

## 2. Foliage (`nanite-foliage`, `procedural-vegetation-editor`)

- Model leaves and grass as geometry. Masked-out pixels cost almost as much as drawn ones, so cards aren't faster with Nanite.
- *Preserve Area* on for all foliage meshes, and for nothing else.
- Wind by skinning is better than by World Position Offset, but animation has to stop in the distance (`r.Skinning.DefaultAnimationMinScreenSize`), or the shadow cache is redrawn all the time.
- The Procedural Vegetation Editor (experimental plugin, off by default) grows trees inside Unreal and exports Nanite foliage. Start from a sample graph. Only place the exported assets in the level, never the graph. Assets made in 5.7 don't open in 5.8 and later.

## 3. Materials and textures

- Variation between copies of a mesh: use Custom Primitive Data, not a dynamic material instance per copy. It keeps the copies in one draw call (`storing-custom-data...`).
- Pack masks into one texture with sRGB off. The green channel compresses best, so give it the most important mask. An alpha channel doubles the texture's memory (`using-texture-masks`).
- Roughness of exactly 0 or 1 looks wrong on nearly everything (`creating-shiny-materials`).
- Every combination of static switches compiles its own shader. A master material with ten switches means long compiles, large builds and more first-time stutter. Use few switches, and masks for the rest (`material-parameter-expressions`).
- Noise nodes are expensive per pixel. Find the look with them, then bake it into a texture (`vector-material-expressions`).
- Layered materials pay for every layer on every pixel. If parts can be separate material slots, use slots (`layered-materials`).
- Move UV maths to *Customized UVs*: they run per vertex instead of per pixel (`customized-uvs`).
- Runtime Virtual Texture: blends rocks and roads into a landscape and makes complex ground materials cheaper to draw. Store normals in world space, and put everything that reads or writes it inside the volume (`runtime-virtual-texturing`).
- Streaming virtual textures cost more per sample than normal ones, but use much less memory for 4K and 8K textures. Power-of-two sizes only (`streaming-virtual-texturing`).
- `stat streaming` shows whether the texture pool is over budget. If it is, textures look blurry.

## 4. Lights, shadows, fog

- **MegaLights** needs hardware ray tracing, and also lights fog and glass. It traces a fixed number of rays per pixel, so more lights mean more noise, not more time. Keep each light's radius, cone and barn doors tight, never put a light inside a mesh, and merge many small lights into one area light. Take a strong sun out of it if its shadow must be sharp. See where rays go with `r.MegaLights.Debug 1`, and which lights reach a pixel with `r.MegaLights.Visualize.LightComplexity` (`megalights`).
- A light function costs as much as a dynamic shadow. For flicker or window patterns on many lights use the Light Function Atlas; its materials can't read depth or world position (`using-light-functions`).
- Rect lights cost much more than spot or point lights when each casts its own shadow. Capsule shadows for characters do nothing with Virtual Shadow Maps, which new projects use.
- Contact shadows are off until *Contact Shadow Length* is above 0. A small value grounds props (`contact-shadows`).
- Volumetric fog: cost comes from its grid size, which follows the Shadow quality level. It ignores Start Distance and Fog Max Opacity (`volumetric-fog`, `exponential-height-fog`).
- Hardware ray tracing: the cost grows with the number of instances left after culling. `stat SceneRendering` shows the count. Epic gives no fixed limit for PC, so measure on the weakest card you support. Limit deforming meshes per frame with `r.RayTracing.DynamicGeometry.MaxUpdatePrimitivesPerFrame`; Epic suggests starting at 10,000 to 30,000 triangles (`ray-tracing-performance-guide`).

## 5. Exposure and grade

- Set up Local Exposure whenever Lumen is used. It holds bright windows and dark corners in one picture (`auto-exposure`).
- Grade with the Post Process Volume's colour settings, not a LUT. A LUT works after tone mapping and looks different on HDR screens (`color-grading...`).
- Time of day: the Day Sequence plugin drives sun, sky and fog together. The more often it updates, the more it costs (`day-sequence-time-of-day-plugin`).
- Volumetric clouds in a game: one octave of light scattering (`volumetric-cloud-component`).
- Bloom: the convolution kind is for film. Standard bloom is much faster (`bloom`).

## 6. Picture sharpness and resolution

- Wires, railings, grass and branches flicker because they are thinner than a pixel. `r.TSR.ThinGeometryDetection 1` steadies them. It is on by itself when Nanite Foliage is enabled in the project. **Tested:** about 0.1 ms on a field of 3,000 trees. Avoid rows of thin parallel lines (`thin-geometry-detection...`).
- Screen effects that use depth belong before TSR in the post process chain.
- Dynamic resolution keeps the frame rate by lowering the resolution for a moment: `r.DynamicRes.OperationMode 2`, budget in `r.DynamicRes.FrameTimeBudget`. It needs DX12, and doesn't work in editor viewports, so test in the running game (`dynamic-resolution`).

## 7. Hitches and loading (`pso-precaching`, `common-memory...`)

- A shader needed for the first time stops the game for a moment. Unreal prepares most of them by itself (`r.PSOPrecaching`), but the **first loading screen must wait until the number of open compiles is zero** (`FShaderPipelineCache::NumPrecompilesRemaining`). Epic expects under a minute on a mid-range processor.
- Test it like a new player: start the packaged game with `-clearPSODriverCache`. Otherwise the driver remembers and hides the problem.
- Spawn many actors over several frames, and reuse projectiles and effects from a pool.

## 8. Large levels (`world-partition...`, `level-instancing`)

- Buildings from many static pieces: **Packed Level Actor**, one actor with instanced meshes. Buildings with gameplay: Level Instance, *embedded* (the default). Keep each smaller than a streaming cell, and avoid many Standalone ones.
- HLOD layer types: *Instancing* for trees with imposters, *Merged Mesh* for groups of small pieces, *Simplified* or *Approximated Mesh* for whole buildings far away.
- Data Layers switch parts of a world on and off. Loading one during play can hitch: load it early, or hide the change (`world-partition-data-layers`).
- PCG shape grammar builds walls and fences along a line from modules, for example `{[A,P]:2,[B,P]:1}*`: sections A and B with posts, A twice as often, repeated until the line is full (`using-shape-grammar-with-pcg`).
- PCG on the GPU suits grass and pebbles only: its instances have no collision, navigation or ray tracing (`using-pcg-with-gpu-processing`).

## 9. Landscape and water

- Cave entrances: paint them with a *Visibility Mask* node in the landscape material. The older hole material costs more.
- Sizes that waste nothing: 505, 1009, 2017, 4033 or 8129 vertices per side. At most 1,024 components (`landscape-technical-guide`).
- Use edit layers: base shape, roads and hand sculpting apart from each other, 8 at most by default. A Spline layer cuts roads into the ground without destroying it.
- With World Partition HLOD, use Nanite landscape. After editing, rebuild its Nanite data before you measure.
- Water: `water-debugging-and-scalability-options` lists the settings for mesh detail and how to colour the tiles.

## 10. Characters and hair

- Characters from separate parts (`working-with-modular-characters`): *Leader Pose* is quick to set up but expensive on the render thread; *Copy Pose* allows physics per part and costs game thread; *Mesh Merge* is the cheapest to draw, but has no morph targets. For many characters on screen, merge, with one material and a texture atlas.
- Animation Blueprints: keep the Event Graph nearly empty and read values in thread-safe functions, so that animation runs beside the game thread (`animation-optimization`).
- Many animated characters: the Animation Budget Allocator plugin holds them to a fixed time per frame. It needs the mesh component class `SkeletalMeshComponentBudgeted` (`animation-budget-allocator`).
- Animations from another skeleton (Paragon, mocap): an IK Rig for each character with the same limb chains, then an IK Retargeter. Sliding feet are fixed with IK goals on the legs (`retargeting-bipeds-with-ik-rig`, `fix-foot-sliding-with-ik-retargeter`).
- Motion matching: few channels and few samples; both cost time for every character (`motion-matching`).
- Hair strands need cards and mesh LODs for distance.
- Skin: the subsurface profile takes a soft colour; a vivid one hides the variation of the skin.

## 11. Effects (Niagara)

- Give every effect an Effect Type asset: it sets the maximum distance and number for all effects of that kind. Without it, nothing limits them in a big fight.
- The cost is mostly the number of systems and emitters, not particles. One emitter with several renderers or spawn groups beats several emitters. For simple sparks and dust use *lightweight emitters*: they need no scripts and almost no CPU.
- Many particles: simulate on the GPU. A few: on the CPU, since one particle can cost a GPU as much as 64.
- Fixed bounds, except for effects that travel far. No warm-up time, and spread big bursts over several frames: both cause hitches.
- Bullet impacts: spawn with pooling, or feed one running system instead of starting a new one for each hit (`niagara-systems-as-a-service`).
- Meshes used as particles: no collision, no distance field, no shadow unless needed.

## 12. Game code

- Do work on events and timers, not on Tick. Split long work over frames.
