# UVs and baking

## Does it need a bake?

Often not. Try these first:

- **Tiling material or trim sheet** for walls, floors, pipes and most architecture.
- **Bevels + weighted normals** for hard-surface props: clean edges with no unique textures.
- **Unique bake** for hero props, weapons, characters and sculpted detail.

## UVs

- `UV0` holds the texture. No overlaps if it will be baked; overlaps are fine for tiling and trim sheets.
- Keep texel density even across a scene. 512 px/m suits third person and 1024 px/m first person. One prop at a different density stands out more than a low density everywhere.
- Split UVs at every hard edge, or the normal map shows a seam. The reverse isn't needed.
- Leave padding of about 8 px at 2K and 16 px at 4K, and set the bake margin to match.
- A lightmap UV is needed only for baked lighting. Skip it in a Lumen project.

## Baking in Cycles

1. Make a low-poly mesh and a high-poly mesh in the same place.
2. Triangulate the low-poly before baking and export that same triangulation. Otherwise Unreal may split quads the other way and the shading won't match.
3. On the low-poly material, add an Image Texture node with a new image and make it the active node. That is where Blender writes.
4. Select the high-poly, then the low-poly last. Turn on Selected to Active, with a small extrusion or a cage.
5. Bake each map:

| Map | Bake type | Notes | Colour space |
|---|---|---|---|
| Base colour | Diffuse, Color only | Metals come out black: see below | sRGB |
| Normal | Normal, Tangent | Set green to -Y for Unreal | Non-Color |
| AO | Ambient Occlusion | 64+ samples | Non-Color |
| Roughness | Roughness | | Non-Color |
| Metallic | no such bake type | Wire metallic into an Emission shader and bake Emit | Non-Color |

The metal problem: a fully metallic surface has no diffuse colour, so a Diffuse bake returns black. Set Metallic to 0 while baking base colour, or bake it through Emission.

Save data maps (normal, ORM) as 8-bit PNG or TGA. Use 16-bit for the normal map if smooth gradients show banding.

## Channel packing

ORM: R = ambient occlusion, G = roughness, B = metallic. Three maps for the memory of one. Roughness goes in green because BC1/DXT compression keeps the most precision there.

## In Unreal

| Suffix | sRGB | Compression |
|---|---|---|
| `_D` base colour | on | Default |
| `_N` normal | off | Normalmap (sampler type Normal) |
| `_ORM` | **off** | Masks |
| `_E` emissive | on | Default |

If a surface looks evenly too shiny or too rough, check sRGB on the ORM first. If dents look like bumps, the green channel is wrong.

## Baked light

Don't bake lighting or shadows into base colour for a Lumen game. The scene lights it again, and it looks wrong as soon as anything moves. Bake AO to its own channel. The exceptions are deliberately stylized art and very low-end targets.
