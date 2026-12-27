# Lighting, exposure, atmosphere, grade

Properties live on the **component**, not the actor. Read the component's current values before setting any.

## 1. Choose one set of units

Mixing these two is the most common reason that a scene is pure white or black.

**Physical (recommended for realism).** Real-world values, with exposure to match.

| Light | Value | Scene | EV100 |
|---|---|---|---|
| Midday sun | 80,000 - 120,000 lux | Sunny exterior | 14 - 16 |
| Overcast sky | 5,000 - 15,000 lux | Overcast exterior | 11 - 13 |
| Sunset sun | 300 - 1,000 lux | Sunset | 7 - 10 |
| Household bulb | 800 lm | Lit interior | 5 - 8 |
| Office ceiling panel | 3,000 - 4,000 lm | Night street | 1 - 4 |

**Default (unitless feel).** The sun stays near Unreal's default of 10 lux and exposure sits around EV 1 - 3. This is fine for stylized work or an existing project, but real lumen values then look far too bright.

If the project already has a convention, keep it. "EV 0 to 2" is right only for the second; with a real sun it is about 13 stops too bright.

## 2. Exposure

- Turn on **Extend default luminance range in Auto Exposure settings** in Project Settings, so min and max are in EV100.
- Use one unbound Post Process Volume for the base look, and smaller volumes for special rooms.
- While lighting, fix exposure: set min and max to the same EV100, or use Manual. Otherwise the camera cancels out every change you make.
- For the game, allow a small range (about 2-3 stops) so that walking indoors feels natural.
- Exposure compensation is a trim of ±1 or so, not the main control.

## 3. Build the light

1. **Key:** one dominant source. A low angle (20-50 degrees) rakes across surfaces and shows their texture.
2. **Sky:** Sky Atmosphere plus a Sky Light with real-time capture. It fills the shadows. If shadows look grey and flat, this is too strong.
3. **Practicals:** give each light a visible source: lamp, window, screen. Use rect lights for panels and windows. Set the source size, since it controls shadow softness and highlight shape.
4. **Accents:** a little light behind or beside the focal point separates it from the background. Films cheat here and so can you, if nobody would ask where it comes from.

Contrast in colour temperature gives depth: warm lamps (2700-4000 K) against cool sky (6500-8000 K). Leave the sun's temperature near neutral, because Sky Atmosphere already reddens it near the horizon. Doing both looks orange.

**Lumen** needs readable surfaces: base colour not near black, walls at least 10 cm thick, and separate wall, floor and ceiling meshes rather than one hollow room. Leaks and black patches usually come from these.

**Emissive** surfaces do light the scene through Lumen, but small bright ones make noise. Let the material glow and put a real light beside it to do the lighting. For windows and lanterns use `ue5-world-builder/scripts/ue_lights.py`: a room behind the glass and a flame in the lamp, instead of a flat glowing card. Set the glow to about half of the brightness that turns white (1.2 x 2^EV nits), or the detail burns out. To take a small prop out of indirect light altogether, turn off its *Affect Dynamic Indirect Lighting*.

**MegaLights** makes many shadowed local lights affordable. It is worth using once lights overlap heavily.

**A worked interior** (12 x 8 x 4 m industrial room, exposure fixed at EV100 6.2) to start from: three ceiling tubes as rect lights at 2,300 lm and 4200 K, one cool spot (7200 K, 85,000 lm, 17 degree cone) shining through a ceiling grate as the key, fog density 0.02 with Volumetric Scattering at 3 on the key and 0.35 on the tubes. At 260,000 lm the same spot burned the floor to white; at 3000 K the tubes turned grey concrete orange.

## 4. Atmosphere

- Exponential Height Fog for distance and depth. Start very low (0.002 - 0.02), and lower still at sunset.
- **Volumetric Fog** is a checkbox on that same Height Fog component, along with its **View Distance**. It isn't in the Post Process Volume. The range is 6,000 cm by default; shorten it indoors, where it buys sharper shafts.
- Set each light's **Volumetric Scattering Intensity**: near 0 for most, 1 or more for the one or two that should show a shaft.
- If the sky colour looks wrong, check cloud coverage before touching atmosphere settings.

## 5. Grade and camera

Keep it small. These are starting points:

| Setting | Start |
|---|---|
| Bloom | 0.2 - 0.5 |
| Vignette | 0.2 - 0.4 |
| Motion blur | 0 - 0.3, always with an off switch |
| Chromatic aberration, grain, lens flare | 0, unless the style calls for it |

- **Tone curve:** the default is Unreal's *Filmic*, which has slope, toe and shoulder controls. *Standard ACES* is a separate choice in 5.9 and ignores those controls. Pick one early, because switching changes the whole look.
- Grade with the volume's colour wheels. They work correctly in HDR; an old-style LUT doesn't.
- Local Exposure can hold a bright window and a dark room together. Too much looks like a phone HDR filter.

## Check

View Lighting Only and Detail Lighting modes to judge light without textures. Compare a hard case with the Path Tracer: where Lumen differs a lot, the cause is usually geometry or material values.
