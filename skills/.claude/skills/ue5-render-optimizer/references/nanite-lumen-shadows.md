# Nanite, Lumen, Virtual Shadow Maps: rules for building content

Summarised from Epic's UE 5 documentation (read December 2026) unless marked **tested**. Features marked experimental change between versions, so check the page for the installed one.

## Nanite

- Opaque and masked materials only. Translucent parts need their own non-Nanite mesh.
- Use it on low-poly meshes too: they then share one fast path, above all for shadows.
- Not supported on Nanite meshes: morph targets, lighting channels, mesh decals with a translucent material. Lay decals as decal actors instead.
- World Position Offset works but costs. Set a maximum displacement on the material and a disable distance on the component; without the maximum, parts can vanish at the edges of the mesh.
- Turn off *Generate Lightmap UVs* on import unless the project bakes light.
- Limit: 16 million instances in the scene.
- Real surface depth: Nanite tessellation with a displacement map. Only where the player is close.
- With hardware ray tracing, reflections see a simplified mesh. `r.RayTracing.Nanite.Mode 1` uses the full one, for more memory and time.

## Lumen

- Walls at least 10 cm thick. Thinner ones leak light.
- Walls, floors and ceilings as separate meshes. One mesh for a whole room gives Lumen a poor picture of it.
- Pink areas in the Surface Cache view are missing there: raise *Max Lumen Mesh Cards* on that mesh, or split it.
- Glowing materials light the scene for free if they are large and soft. Small and very bright ones make noise; put a real lamp there.
- Software ray tracing ignores World Position Offset. Hardware ray tracing gets expensive above about 100,000 instances.
- **What Lumen costs by quality level** (Epic, `lumen-performance-guide`): each level down costs about half of the one above. Below *High*, Medium has simpler light and screen-space reflections; Low has no Lumen at all. *High* is Epic's own 60 FPS level, so offer it for global illumination and reflections on weaker cards, and check the look there too.
- Reflection rays are traced for pixels with roughness below 0.4. Everything rougher is nearly free, so floors and walls at 0.45 and up save time. See the pixels in the *Dedicated Reflection Rays* view.
- In scenes with many plants, `r.Lumen.Reflections.MaxRoughnessToTraceForFoliage 0` saves time without a visible loss.
- Hardware ray tracing suffers from overlapping meshes: turn off *Visible In Ray Tracing* on sky domes and grass. Scenes with a lot of overlap can run faster with software ray tracing.
- Static actors moved by code are costly for software ray tracing. `r.GlobalDistanceField.Debug.LogModifiedPrimitives` names them.
- Deep caves and very long views: raise *Lumen Scene View Distance* and *Max Trace Distance* in the Post Process Volume.

## Virtual Shadow Maps

- Shadows are cached. Whatever moves makes its part be drawn again, wind included, so stop wind at a distance.
- Look at the cache view. A still scene should have almost no invalidations. If a mesh is moved by code, set it to Movable, so that it doesn't spoil the cache of the static world.
- Meshes without Nanite need LODs.
- Very large local lights run out of shadow resolution: use a smaller radius or several lights.
- Movable lights without shadows are cheap. For many lights *with* shadows, try MegaLights and measure.

## Other

- World Partition is for large worlds. A small arena is simpler and just as fast without it.
- TSR: don't go below 50% render scale unless the output is larger than 4K.
- Landscape: blend layers by height, and use the visibility mask only on the pieces with holes.
