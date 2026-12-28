# First person: arms, weapon, body

Two versions of the player exist. The **first-person view** (arms and weapon) is for the player's own camera. The **world body** is what others see, and what casts the player's shadow. Build both from the same weapon and the same clothes, so that they match.

## Set it up with Unreal's own first-person rendering (5.5 and later; checked in 5.9)

| Where | Setting | Unreal's own FPS template uses |
|---|---|---|
| Camera | `bEnableFirstPersonFieldOfView`, `FirstPersonFieldOfView` | on, 70 |
| Camera | `bEnableFirstPersonScale`, `FirstPersonScale` | on, 0.6 |
| Arms and weapon | `FirstPersonPrimitiveType` = `FirstPerson`, `OnlyOwnerSee`, no collision | yes |
| World body | `FirstPersonPrimitiveType` = `WorldSpaceRepresentation` (hidden from its owner, still casts the shadow) | yes |

- **Own field of view:** the weapon keeps its shape when the player sets the game to 100 or 110 degrees. Without it, the front end stretches away.
- **Scale** pulls arms and weapon towards the camera, so they reach less far into walls. **Don't go too low:** tested at 0.6 the weapon was whole; at 0.3 the camera's near limit cut its back half off. Raise the scale, or move the weapon forward, when parts near the camera vanish.
- Scale shortens the reach; it doesn't stop the weapon from entering a wall. Add a short trace forward and lower or pull back the weapon when something is close.
- Muzzle flashes, tracers and dropped magazines start in the world, not in this shrunken space. Convert with `FMinimalViewInfo::TransformWorldToFirstPerson` or spawn them at the world body's muzzle and check that both agree.
- `r.FirstPerson.SelfShadow 1` adds the weapon's shadow on itself and the arms. It is off by default and costs time: measure.

In a project started from Unreal's First Person template all of this is there already. Keep it and swap the meshes.

## Model

- **Proportion by eye, through the game's camera.** Build in Blender with a camera of the same field of view, at the origin, weapon in place, and judge there. A real weapon's size often looks too thin; hands a little larger read better.
- **Detail where the player looks:** the rear and the top of the weapon, the sight, the hand that reloads. The muzzle and the right side of a right-handed weapon are hardly seen.
- 15,000 to 60,000 triangles for the weapon, 10,000 to 30,000 for the arms. Edges of 0.5 to 1.5 mm. Textures 2K, or 4K for a hero weapon; keep the texel density of hands and weapon alike.
- **Moving parts are separate, each with its pivot where it turns or slides:** magazine, bolt or slide, trigger, safety, sight parts, round in the chamber.
- Arms end behind the camera, not in view: check looking down, sprinting, and at the widest field of view offered. A sleeve or glove hides the wrist joint.
- Calm middle, busy ends. A flat, slightly dirty receiver with clear edges looks more expensive than detail everywhere.
- The example rifle in `example_ranger.py` was made to be seen on a character from a few metres. For first person it needs a rebuild at this level, not a new camera.

## Animation: the set to plan for

Idle (small breathing), walk, sprint, jump, land, aim in and out, fire (hip and aimed), last shot, reload with rounds left, reload empty, draw, put away, melee or use, inspect. Start with idle, aim, fire, reload, draw: these five decide how the game feels.

- Fire is a few frames: kick at once, slower return. Movement sway and recoil on top as procedural offsets, so that they mix with everything.
- The sight must line up with the centre of the screen when aiming, at every field of view. Place an `Aim` socket on the sight and move the weapon to it, not by numbers per weapon.
- The hand grips first, then the magazine moves.

## Check

1. Pictures through the game camera: idle, aim, middle of reload, looking down, 30 cm from a wall, darkest and brightest place in a map.
2. Lowest and highest field of view in the settings.
3. From a second player's view, or a mirror: the world body holds the same weapon, and the shadow has no floating arms.
4. Trails or smearing on the weapon in fast turns: see upscaling and motion vectors in `ue5-render-optimizer`.
