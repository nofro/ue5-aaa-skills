# Rigs and animation

## Before rigging

- One root bone, at the world origin, on the floor. Everything else hangs under it. Root motion needs it.
- Apply the armature's scale before animating. Applying it afterwards breaks location keys. The export script refuses a scaled rig.
- If the character should use existing Unreal animations, start from the UE5 mannequin's skeleton with the same bone names and hierarchy. A different skeleton still works through the IK Retargeter; that is normal, not a failure.
- With Rigify or any control rig, export the deform bones only. Mark control bones as non-deforming.

## Weights

- Every vertex needs weight on a deforming bone. The script reports vertices with none; in game they stay behind while the mesh walks away.
- Up to 8 influences per vertex. 4 is plenty for most props and weapons.
- Shape keys become morph targets. Blender can't apply other modifiers to a mesh with shape keys, so apply those first.

## Exporting animation

`anims=True` writes `SK_Hero.fbx` plus one `Anim_Hero_<Action>.fbx` for every action that uses the rig's bones. The final pose is sampled on each frame, so IK, constraints and drivers are baked in. Your actions aren't modified.

- Set the scene frame rate first (30 or 60). Clips use it.
- For loops, make the first and last frame match.
- Delete or rename test actions, or they will be exported too.

`import_to_ue5.py` brings the clips in on the new mesh's skeleton and checks their length. For clips that belong to a skeleton already in the project, choose that skeleton in the import dialog or through the MCP import tools.

## After import

1. Root bone scale is 1 and its name is your root bone. The import report shows both.
2. Play one clip in the editor and look at hands, feet and shoulders.
3. Attach something to a hand socket. If it is giant or tiny, the root scale is wrong.
4. Fit the generated Physics Asset. The automatic capsules are only a start.

## Cloth, destruction and simulation

- **Destruction:** fracture in Unreal with Chaos. It makes the clusters and interior faces that the game needs. Cell Fracture in Blender is for shapes you must control by hand.
- **Cloth:** use Chaos Cloth for characters.
- **Fixed simulations** that always play the same way: a Vertex Animation Texture is cheap on the CPU. Alembic is for cinematics; it is large and streams from disk.
- **Smoke and fire:** use Niagara. A Blender fluid sim can be rendered to a flipbook texture.
