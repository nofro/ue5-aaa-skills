# Materials and surface detail

Before making a material, look for one in the project that already does the job. Then prefer an instance of it, and only then build a new master.

## Values that light correctly

| Surface | Base colour (sRGB 0-255) | Metallic | Roughness |
|---|---|---|---|
| Charcoal, new asphalt | 40 - 55 | 0 | 0.8 - 1.0 |
| Concrete | 110 - 165 | 0 | 0.6 - 0.95 |
| Wood | 80 - 150 | 0 | 0.4 - 0.8 |
| White paint | 215 - 240 | 0 | 0.3 - 0.7 |
| Rubber | 35 - 60 | 0 | 0.6 - 0.95 |
| Bare steel, aluminium | 180 - 235 | 1 | 0.2 - 0.6 |
| Rust | 80 - 130, brown | 0 | 0.8 - 1.0 |

- Keep base colour between about 30 and 240. Pure black or white breaks bounce light.
- Metallic is 0 or 1. In-between values belong only on blended edges, such as dust over metal. Painted metal is **not** metallic.
- Leave Specular at 0.5 unless you know why.
- Textures from a site or a photo are often too bright. Compare their average with this table and correct it on the instance.
- Wet surfaces: darken the base colour, drop roughness to about 0.1, and flatten the normal where water pools.

## A master material

Give it these inputs, grouped and named clearly:

1. Base colour (`_D`), normal (`_N`), ORM, tint, normal strength.
2. **Roughness min and max**, remapping the texture. This is the most useful control on an instance.
3. **Large-scale variation:** a big, soft, world-space noise that shifts colour and roughness slightly, to hide tiling.
   Also use large noise to decide *where* wear appears. Chips from a single small noise spread evenly and look like polka dots; multiplied by a large mask, they gather in worn patches.
4. **Detail normal:** a fine tiling normal, faded out with distance. Combine normals with `BlendAngleCorrectedNormals`, not by adding or lerping.
5. **Second layer** (damage, moss, wet) painted with vertex colour. Blend with a height map, so it fills cracks first instead of fading like fog.
6. **Dust on top:** a mask from the world normal's Z.

Each static switch doubles the shader versions: 4 switches make 16. Make separate masters for opaque, masked, translucent and decal materials rather than one that does everything.

**Vertex paint and Nanite:** painting on placed Nanite meshes depends on version and settings. Test it on one mesh before planning a level around it. World-space masks and decals always work.

**Substrate** gives true layering (clear coat, dust over metal). Check whether the project uses it (`r.Substrate`). Don't switch an existing project over without asking: every material recompiles and some change.

## Trim sheets

One texture holds strips of bevels, panels, vents and bolts, and dozens of meshes map onto it. It gives a kit one consistent look for little memory.

1. Plan the strips first, with heights in powers of two (for example 1024, 512, 256, 128 on a 2K sheet).
2. Model them on a flat 2 x 2 m plane in Blender. Tile horizontally only.
3. Bake normal, AO, and a wear mask. Use 45-degree bevels at strip edges so that any mesh edge can borrow one.
4. Unwrap kit pieces straight onto the strips.

## Edges

Real edges are never perfectly sharp. In order of cost:

1. Bevel plus weighted normals: 1-2 segments, 0.5-2 cm. The default for hard surfaces.
2. Trim sheet edges.
3. A unique high-to-low bake, for hero props only.

## Decals

The cheapest way to break up repetition: leaks, scuffs, cracks, signs, paint lines.

- Deferred decals project onto surfaces. Set Sort Order where they overlap, and turn off *Receives Decals* on things they shouldn't touch.
- Mesh decals (thin floating geometry) suit panel lines, bolts and trims that follow the model. With a translucent material they can't be Nanite, so keep them few.
- Large stacked decals cost fill rate. Set a fade screen size.

## Mask textures

After changing a texture's compression or sRGB setting from a script, save the texture and the material. The sampler type in the material must match the saved setting. If it doesn't, the material can look right in the open editor, then fail to compile in a fresh launch and turn into the grey checkered default.

A mask that is cut with a hard threshold (puddle edges, paint chips) shows compression blocks when a small texture is stretched over metres. Raise its resolution, soften the threshold, or store that one mask uncompressed.

## Texture memory

- 2K for most props, 4K for trims, landscapes and hero assets, 1K or less for small things.
- Stay on powers of two so that mips and streaming work.
- If textures turn blurry in play, the streaming pool is full (`stat streaming`). Shrink textures before raising `r.Streaming.PoolSize`.
