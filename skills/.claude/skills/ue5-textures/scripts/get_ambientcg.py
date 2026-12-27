"""Find CC0 texture sets on ambientCG, look at them, and download them in the same layout as make_surfaces.py.

  python get_ambientcg.py find sheet.jpg "mossy rock" "wet cobblestone" [--each 8]    one row of labelled previews per search
  python get_ambientcg.py search rock moss                       the same as text: id, real size, how it was made
  python get_ambientcg.py get <out folder> Rock051=Rock_Layered:3 Ground054=Sand_Dry [--res 2K]

ID=Name:width_in_metres. The name and the width are optional; the width comes from the site when it is known there.
CC0 means free for any use, and the files may be passed on. Check the licence page again if you use this much later:
https://docs.ambientcg.com/license/ . Needs numpy and pillow. Only pictures are read from the zip, nothing is run.
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import zipfile

import numpy as np
from PIL import Image

ALIAS = {"cobblestone": "paving", "cobble": "paving", "pavement": "paving", "sidewalk": "paving", "dirt": "soil", "mud": "ground", "timber": "wood", "steel": "metal", "cliff": "rock", "stucco": "plaster"}      # the site's own words
API = "https://ambientcg.com/api/v2/full_json?"


def web(url):
    if urllib.parse.urlparse(url).hostname not in ("ambientcg.com", "www.ambientcg.com", "acg-media.struffelproductions.com"):
        raise ValueError("unexpected address " + url)
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "texture-pack-builder/1.0"}), timeout=90).read()


def ask(**k):
    return json.loads(web(API + urllib.parse.urlencode({"type": "Material", "include": "downloadData,dimensionsData,tagData,imageData", **k})))["foundAssets"]


def get(aid, out, name=None, width=None, res="2K"):
    found = [a for a in ask(id=aid) if a["assetId"].lower() == aid.lower()]
    if not found:
        raise SystemExit(aid + ": not found")
    a = found[0]; name = name or aid; dl = {d["attribute"]: d for f in a["downloadFolders"].values() for c in f["downloadFiletypeCategories"].values() for d in c["downloads"]}
    if res + "-JPG" not in dl:
        raise SystemExit(f"{aid}: no {res}-JPG, only {', '.join(dl)}")
    d = dl[res + "-JPG"]; raw = web(d["downloadLink"]); z = zipfile.ZipFile(io.BytesIO(raw)); files = {}
    for n in z.namelist():
        for key in ("Color", "NormalDX", "Roughness", "AmbientOcclusion", "Metalness", "Displacement"):
            if n.lower().endswith((f"_{key}.jpg".lower(), f"_{key}.png".lower())) and z.getinfo(n).file_size < 2e8:
                files[key] = z.read(n)
    for key in ("Color", "NormalDX", "Roughness"):
        if key not in files:
            raise SystemExit(f"{aid}: has no {key} map")
    pic = lambda k: Image.open(io.BytesIO(files[k]))
    base = pic("Color").convert("RGB"); size = base.size; base.save(f"{out}/T_{name}_D.jpg", quality=95, subsampling=0); pic("NormalDX").convert("RGB").save(f"{out}/T_{name}_N.jpg", quality=95, subsampling=0)
    grey = lambda k, v: pic(k).convert("L").resize(size) if k in files else Image.new("L", size, v)
    Image.merge("RGB", (grey("AmbientOcclusion", 255), grey("Roughness", 200), grey("Metalness", 0))).save(f"{out}/T_{name}_ORM.jpg", quality=95, subsampling=0); grey("Displacement", 128).save(f"{out}/T_{name}_H.jpg", quality=95)
    q = np.asarray(grey("Roughness", 200).resize((256, 256)), np.float32) / 255; rough = [round(float(q.mean()), 3), round(float(q.std()), 3)]
    real = (a.get("dimensionX") or 0) / 100; c = np.asarray(base.resize((64, 64)), np.float32) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).mean((0, 1))
    return name, {"use": a["displayName"], "size_m": width or real or 2.0, "size_known": bool(real), "aspect": round(size[0] / size[1], 3), "mean_linear": [round(float(x), 3) for x in c], "metal": "Metalness" in files, "rough": rough, "pattern": a["assetId"].startswith(("PavingStones", "Bricks", "PaintedBricks", "Tiles", "RoofingTiles", "Facade")),
                  "source": "https://ambientcg.com/a/" + a["assetId"], "licence": "CC0 1.0"}, len(raw)


def find(path, searches, each=8, px=256):
    """Previews of the best matches, one row per search. When the words match nothing together, the last word (the thing itself) is
    searched alone; adjectives are not, because "wet" alone finds snow and mud."""
    from PIL import ImageDraw
    rows = []
    for q in searches:
        words = [w for x in q.lower().split() for w in ALIAS.get(x, x).split()]; hit = ask(q=",".join(words), sort="Popular", limit=each)
        if len(hit) < 3:
            extra = ask(q=words[-1], sort="Popular", limit=each); hit += [a for a in extra if a["assetId"] not in {h["assetId"] for h in hit}]; q += f" (mostly just '{words[-1]}')"
        rows.append((q, hit[:each])); time.sleep(.3)
    o = Image.new("RGB", (px * each, (px + 34) * len(rows)), "white"); d = ImageDraw.Draw(o)
    for j, (q, hit) in enumerate(rows):
        y = j * (px + 34); d.text((4, y + 2), f"{q}: {len(hit)} shown", "red"); print(q, "->", " ".join(a["assetId"] for a in hit) or "nothing")
        for i, a in enumerate(hit):
            im = Image.open(io.BytesIO(web(a["previewImage"]["256-JPG-FFFFFF"]))).convert("RGB").resize((px, px)); o.paste(im, (i * px, y + 16)); how = "scan" if "Photo" in a["creationMethod"] else "made"
            d.text((i * px + 4, y + px + 18), f"{a['assetId']}  {(a.get('dimensionX') or 0) / 100 or '?'} m  {how}", "black")
    o.save(path, quality=88)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True); q = s.add_parser("search"); q.add_argument("words", nargs="+"); f = s.add_parser("find"); f.add_argument("sheet"); f.add_argument("searches", nargs="+"); f.add_argument("--each", type=int, default=8); g = s.add_parser("get"); g.add_argument("out"); g.add_argument("items", nargs="+"); g.add_argument("--res", default="2K"); a = p.parse_args()
    if a.cmd == "find":
        find(a.sheet, a.searches, a.each); sys.exit()
    if a.cmd == "search":
        for x in ask(q=",".join(a.words), sort="Popular", limit=30): print(f"{x['assetId']:22}{(x.get('dimensionX') or 0) / 100 or '?'} m  {x['creationMethodName']}")
        sys.exit()
    os.makedirs(a.out, exist_ok=True); j = os.path.join(a.out, "surfaces.json"); info = json.load(open(j)) if os.path.exists(j) else {}
    for it in a.items:
        aid, _, r = it.partition("="); n, _, w = r.partition(":"); n, v, mb = get(aid, a.out, n or None, float(w) if w else None, a.res); info[n] = v; print(n, v["size_m"], v["size_known"], v["aspect"], v["mean_linear"], round(mb / 1e6, 1), "MB", flush=True); json.dump(info, open(j, "w"), indent=1); time.sleep(.5)
