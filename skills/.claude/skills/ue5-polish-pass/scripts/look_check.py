"""Check captures for exposure and contrast, and lay before and after side by side. Needs numpy and pillow.

  python look_check.py shot1.png shot2.png --out check.jpg              picture, greyscale, small and blurred, plus a warning list
  python look_check.py --pair before1.png after1.png before2.png after2.png --out pair.jpg

Prints LOOK_RESULT <json>. The limits are rules of thumb: a night scene is allowed to be dark. Look at the sheet, not only at the list.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def measure(im):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    y = a @ np.array([.2126, .7152, .0722], np.float32)
    p5, p50, p95 = (float(np.percentile(y, q)) for q in (5, 50, 95))
    white, black = float((a.min(2) > .985).mean()), float((a.max(2) < .015).mean())
    sat = float((a.max(2) - a.min(2)).mean())
    # the eye's first stop: brightest place after a strong blur
    s = np.asarray(im.convert("L").resize((64, 36)).filter(ImageFilter.GaussianBlur(3)), np.float32)
    fy, fx = np.unravel_index(int(s.argmax()), s.shape)
    w = []
    if white > .03: w.append(f"{white:.0%} of the picture is pure white: lower exposure, or give the sky or window some tone")
    if black > .05: w.append(f"{black:.0%} is pure black: add a little fill or fog")
    if p95 - p5 < .30: w.append("low contrast: no clear darks and lights")
    if p50 < .08: w.append("very dark overall")
    if p50 > .65: w.append("very bright overall")
    if sat > .45: w.append("strong colour everywhere: nothing stands out")
    return {"dark_mid_light": [round(p5, 2), round(p50, 2), round(p95, 2)], "white": round(white, 3), "black": round(black, 3), "colour": round(sat, 2),
            "brightest_at": [round((fx + .5) / 64, 2), round((fy + .5) / 36, 2)], "warnings": w}


def main(args):
    out = "look_check.jpg"; pair = "--pair" in args
    if pair: args.remove("--pair")
    if "--out" in args: i = args.index("--out"); out = args[i + 1]; del args[i:i + 2]
    if not args or (pair and len(args) % 2): raise SystemExit(__doc__)
    W, H, res, rows = 800, 450, {}, []
    fit = lambda im: im.convert("RGB").resize((W, H), Image.LANCZOS)
    ims = [Image.open(f) for f in args]
    for f, im in zip(args, ims): res[f if len({os.path.basename(x) for x in args}) < len(args) else os.path.basename(f)] = measure(im)
    if pair:
        rows = [[(fit(ims[i]), "before"), (fit(ims[i + 1]), "after")] for i in range(0, len(ims), 2)]
    else:
        for f, im in zip(args, ims):
            t = fit(im); small = Image.new("RGB", (W, H), (30, 30, 30)); small.paste(im.convert("RGB").resize((160, 90), Image.LANCZOS), (40, 40)); small.paste(t.filter(ImageFilter.GaussianBlur(18)).resize((480, 270)), (280, 140))
            rows.append([(t, os.path.basename(f)), (t.convert("L").convert("RGB"), "greyscale"), (small, "thumbnail and blur")])
    sheet = Image.new("RGB", (W * len(rows[0]), (H + 26) * len(rows)), (18, 18, 18)); d = ImageDraw.Draw(sheet)
    for r, row in enumerate(rows):
        for c, (im, name) in enumerate(row): sheet.paste(im, (c * W, r * (H + 26) + 26)); d.text((c * W + 8, r * (H + 26) + 7), name, fill=(235, 235, 235))
    sheet.save(out, quality=90); print("LOOK_RESULT", json.dumps({"sheet": out, "pictures": res}))
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
