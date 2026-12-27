"""Build, preview and export a character in one go (about 15 s). Copy example_ranger.py, change the design, run this.

  blender -b --factory-startup --python-exit-code 1 --python build_character.py -- <skills folder> <base.fbx> <design.py> <SK_Name> <out folder>

Writes <out>/<SK_Name>.fbx with its report, <SK_Name>_review.png and <SK_Name>.blend.
"""
import os
import runpy
import sys
import time

import bpy

K, BASE, DESIGN, NAME, OUT = sys.argv[sys.argv.index("--") + 1:][:5]
sys.path[:0] = [K + "/ue5-hero-modeling/scripts", K + "/ue5-character-builder/scripts"]
from charkit import Armor, assemble, load_base, make_suit   # noqa: E402

t0 = time.time(); os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
F = runpy.run_path(K + "/ue5-hero-modeling/scripts/finish.py"); prep = runpy.run_path(K + "/ue5-blender-pipeline/scripts/prep_for_ue5.py")["prep"]
design = runpy.run_path(DESIGN)["design"]
arm, body = load_base(BASE)
suit = make_suit(body, arm); a = Armor(suit, arm); design(a)
hero = assemble(NAME, arm, suit, a); body.hide_render = True; body.hide_set(True)
F["bake_ao"]([hero], .12, 48)

# preview colours only; Unreal uses the style file
LOOK = {"Fabric": dict(base=(.045, .05, .055), wear=0, rough=.85), "Glove": dict(base=(.03, .03, .032), wear=0, rough=.7), "Boot": dict(base=(.035, .032, .03), wear=0, rough=.7),
        "ArmorA": dict(base=(.15, .165, .165)), "ArmorB": dict(base=(.5, .13, .03)), "ArmorC": dict(base=(.05, .055, .06), wear=.7), "Metal": dict(base=(.22, .22, .22), metal=1, rough=.42, wear=.2),
        "Rubber": dict(base=(.02, .02, .022), wear=0, rough=.65), "Webbing": dict(base=(.11, .10, .07), wear=0, rough=.9), "Dark": dict(base=(.015, .015, .017), wear=0),
        "Visor": dict(base=(.02, .035, .05), wear=0, rough=.28, dirt=.2), "Glow": dict(base=(1, .5, .15), emit=6, wear=0), "Screen": dict(base=(.2, .8, 1), emit=2, wear=0)}
for s in hero.material_slots:
    F["preview_material"](s.material, **LOOK.get(s.material.name[2:], {}))
print(F["review"]([hero], f"{OUT}/{NAME}_review.png", 760, 32, person=False, views=[(-.25, -1, .08), (1, -.35, .08), (.5, 1, .2), (-.7, -1, .15)]))
bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/{NAME}.blend")
for q in bpy.context.selected_objects:
    q.select_set(False)
hero.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = hero
r = prep(name=NAME, out=OUT, objects=[NAME])
print("RESULT", {k: r.get(k) for k in ("errors", "warnings", "bones", "size_cm", "exported")}, "seconds", round(time.time() - t0, 1))
