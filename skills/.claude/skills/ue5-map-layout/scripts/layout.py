"""Draw and measure a map plan before anything is modelled. Needs numpy only.

  python layout.py plan.json --out plan_dir
  blender -b --python layout.py -- plan.json --out plan_dir      (if plain Python has no numpy)

plan.json, in metres, X right, Y up (see assets/example_plan.json):
  name, bounds: [[x,y],...]          outline of the playable area
  game: "arena"                      type of game, sets the targets: tactical arena movement retro hero large
                                     extraction | coop story horror (spawns = way in, way out)
  moves: []                          special moves the player really has: wallrun slide mantle grapple ...
  speed: 6.0                         run speed in m/s
  vault_h: 1.2, eye_h: 1.6           highest thing jumped over, eye height
  vehicle_width: 0                   width of the largest vehicle or mech; 0 = none
  blocks: [{id, rect:[cx,cy,w,d,yaw] or pts:[[x,y],...], h, kind, doors:[[x,y,width],...]}]
        kind: building | rock | cover | wall. A block with doors can be entered.
        h up to vault_h is jumped over; under eye_h it doesn't block sight.
  spawns: [{id, at:[x,y]}]           the first two are the teams
  objectives: [{id, at:[x,y]}]

Writes <name>_plan.png (top-down plan), <name>_sight.png (how exposed each place is) and
<name>_report.json, and prints LAYOUT_RESULT <json>. It measures the ground floor only.
"""
import heapq
import json
import math
import os
import struct
import sys
import zlib

import numpy as np

CELL = 0.5
# starting points per type of game: seconds to the first fight, long view (95th percentile) in m, built share, ways through
GAMES = {"tactical": ((8, 20), (25, 50), (.35, .6), 2), "arena": ((5, 15), (25, 60), (.2, .5), 3), "movement": ((5, 15), (35, 90), (.2, .4), 3),
         "retro": ((2, 8), (25, 70), (.25, .6), 3), "hero": ((10, 25), (25, 55), (.3, .55), 2), "large": ((15, 45), (80, 250), (.05, .25), 3),
         "extraction": ((30, 180), (40, 150), (.1, .4), 3), "coop": (None, (20, 60), None, 1), "story": (None, (15, 80), None, 1), "horror": (None, (6, 25), None, 1)}
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-", (
    "757 5 5|656 5 6|744 4 7|655 5 6|746 4 7|746 4 4|745 5 7|557 5 5|722 2 7|111 5 7|556 5 5|444 4 7|577 5 5|675 5 5|755 5 7|757 4 4|755 7 1|756 5 5|747 1 7|722 2 2|555 5 7|555 5 2|557 7 5|552 5 5|557 2 2|712 4 7|"
    "755 5 7|262 2 7|717 4 7|717 1 7|557 1 1|747 1 7|747 5 7|711 1 1|757 5 7|757 1 7|007 0 0").replace(" ", "").split("|")))


def outline(b):
    if "pts" in b:
        return [tuple(p) for p in b["pts"]]
    cx, cy, w, d = b["rect"][:4]
    a = math.radians(b["rect"][4] if len(b["rect"]) > 4 else 0)
    return [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))
            for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def inside(pts, X, Y):
    r = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if y0 != y1:
            r ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return r


def spread(free, seeds, reach=1e9):
    """Walking distance in metres from the seed cells through free cells."""
    H, W = free.shape
    d = np.full(free.shape, np.inf)
    q = []
    for s in seeds:
        d[s] = 0; q.append((0.0, s))
    heapq.heapify(q)
    N = [(dy, dx, CELL * math.hypot(dy, dx)) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    while q:
        c, (y, x) = heapq.heappop(q)
        if c > d[y, x] or c > reach:
            continue
        for dy, dx, k in N:
            v, u = y + dy, x + dx
            if 0 <= v < H and 0 <= u < W and free[v, u] and c + k < d[v, u]:
                d[v, u] = c + k; heapq.heappush(q, (c + k, (v, u)))
    return d


def groups(mask):
    """Connected areas of True cells."""
    seen, out = np.zeros(mask.shape, bool), []
    for s in zip(*np.nonzero(mask)):
        if seen[s]:
            continue
        stack, g = [s], []; seen[s] = True
        while stack:
            y, x = stack.pop(); g.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v, u = y + dy, x + dx
                    if 0 <= v < mask.shape[0] and 0 <= u < mask.shape[1] and mask[v, u] and not seen[v, u]:
                        seen[v, u] = True; stack.append((v, u))
        out.append(g)
    return out


def png(path, a):
    h, w = a.shape[:2]
    raw = b"".join(b"\0" + a[i].astype(np.uint8).tobytes() for i in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 6)) + ch(b"IEND", b""))


def label(img, s, x, y, col=(255, 255, 255), k=3):
    s = str(s).upper(); w = len(s) * 4 * k
    x = int(min(max(2, x - w // 2), img.shape[1] - w - 2)); y = int(min(max(2, y), img.shape[0] - 5 * k - 2))
    img[y - 2:y + 5 * k + 2, x - 2:x + w] = (img[y - 2:y + 5 * k + 2, x - 2:x + w] * 0.25).astype(np.uint8)
    for c in s:
        for r, bits in enumerate(FONT.get(c, "00000")):
            for q in range(3):
                if int(bits) >> (2 - q) & 1:
                    img[y + r * k:y + r * k + k, x + q * k:x + q * k + k] = col
        x += 4 * k


def run(plan, out="."):
    os.makedirs(out, exist_ok=True)
    P = json.load(open(plan)) if isinstance(plan, str) else plan
    B = np.array(P["bounds"], float)
    lo, hi = B.min(0) - 2, B.max(0) + 2
    W, H = int((hi[0] - lo[0]) / CELL), int((hi[1] - lo[1]) / CELL)
    X, Y = np.meshgrid(lo[0] + (np.arange(W) + .5) * CELL, lo[1] + (np.arange(H) + .5) * CELL)
    play = inside([tuple(p) for p in P["bounds"]], X, Y)
    vault, eye = P.get("vault_h", 1.2), P.get("eye_h", 1.6)
    height, foot, inner = np.zeros((H, W)), np.zeros((H, W), bool), np.zeros((H, W), bool)
    for b in P["blocks"]:
        m = inside(outline(b), X, Y); h = b.get("h", 4)
        if h > vault:
            foot |= m
        if b.get("doors"):
            core = m.copy()                                   # walls 0.5 m thick, open at the doors
            core[1:] &= m[:-1]; core[:-1] &= m[1:]; core[:, 1:] &= m[:, :-1]; core[:, :-1] &= m[:, 1:]
            wall = m & ~core
            for x, y, w in b["doors"]:
                wall &= np.hypot(X - x, Y - y) > w / 2 + 0.25
            inner |= core; height[wall] = np.maximum(height[wall], h)
        else:
            height[m] = np.maximum(height[m], h)
    free = play & (height <= vault)
    see = play & (height < eye)
    cell = lambda p: (min(H - 1, max(0, int((p[1] - lo[1]) / CELL))), min(W - 1, max(0, int((p[0] - lo[0]) / CELL))))
    speed, warn, R = P.get("speed", 6.0), [], {}
    game = P.get("game", "arena")
    if game not in GAMES:
        raise SystemExit(f"unknown game type '{game}'; use one of: {', '.join(GAMES)}")
    contact, view, built, ways = GAMES[game]
    R["game"], R["moves"] = game, P.get("moves", [])
    R["targets"] = {"first_contact_s": contact, "sight_p95_m": view, "built_share": built, "ways": ways}
    for k in P["spawns"] + P.get("objectives", []):
        if not free[cell(k["at"])]:
            warn.append(f"{k['id']} is inside a wall or outside the map")
    R["size_m"] = [round(float(np.ptp(B[:, 0]))), round(float(np.ptp(B[:, 1])))]
    R["playable_m2"] = round(float(play.sum()) * CELL ** 2)
    R["built_share"] = round(float((foot & play).sum() / play.sum()), 2)
    R["indoor_share"] = round(float((inner & free).sum() / max(1, free.sum())), 2)
    A, Z = P["spawns"][0], P["spawns"][1]
    dA, dZ = spread(free, [cell(A["at"])]), spread(free, [cell(Z["at"])])
    total = float(dA[cell(Z["at"])])
    if not math.isfinite(total):
        warn.append("the two spawns are not connected on the ground")
        total = float("nan")
    R["spawn_to_spawn_s"] = round(total / speed, 1) if total == total else None
    if contact and total == total:
        R["first_contact_s"] = round(total / speed / 2, 1)
    R["objectives"] = {}
    for o in P.get("objectives", []):
        a, z = float(dA[cell(o["at"])]) / speed, float(dZ[cell(o["at"])]) / speed
        ok = math.isfinite(a) and math.isfinite(z)
        R["objectives"][o["id"]] = {A["id"]: round(a, 1), Z["id"]: round(z, 1), "gap_s": round(a - z, 1)} if ok else "unreachable"
        if not ok:
            warn.append(f"objective {o['id']} can't be reached from both spawns")
    # lanes: cells about equally far from both teams form one strip per way through
    both = np.isfinite(dA) & np.isfinite(dZ)
    lanes = []
    if total == total:
        for g in groups(both & (np.abs(np.where(both, dA, 0) - np.where(both, dZ, 1e6)) <= CELL * 1.5)):
            ys, xs = np.array(g).T
            w = math.hypot(np.ptp(ys) + 1, np.ptp(xs) + 1) * CELL
            detour = float((dA[ys, xs] + dZ[ys, xs]).min()) / total
            if w >= 1.0 and detour < 2.0:
                lanes.append({"at": [round(float(X[ys, xs].mean()), 1), round(float(Y[ys, xs].mean()), 1)],
                              "width_m": round(w, 1), "detour": round(detour, 2)})
    R["lanes"] = sorted(lanes, key=lambda l: l["detour"])
    if len(lanes) < ways:
        warn.append(f"only {len(lanes)} way(s) through; aim for {ways} or more")
    # clearance
    clear = spread(np.ones_like(free), list(zip(*np.nonzero(~free))))
    if P.get("vehicle_width"):
        r = P["vehicle_width"] / 2
        big = groups(free & (clear > r))
        main = max(big, key=len) if big else []
        R["vehicle_area_share"] = round(len(main) / max(1, int(free.sum())), 2)
        s = set(main)
        for k in (A, Z):
            y, x = cell(k["at"])
            n = int(8 / CELL)
            if not any((v, u) in s for v in range(y - n, y + n) for u in range(x - n, x + n)):
                warn.append(f"the vehicle can't leave spawn {k['id']}")
    lost = free & ~np.isfinite(dA)
    if lost.sum() * CELL ** 2 > 4:
        warn.append(f"{round(float(lost.sum()) * CELL ** 2)} m2 of open ground can't be reached (closed yards or courtyards)")
    # sight lines
    rng = np.random.default_rng(1)
    good = np.argwhere(free & np.isfinite(dA))
    pts = good[rng.choice(len(good), min(500, len(good)), replace=False)]
    def visible(p, q):
        d = np.hypot(*(p - q).T); n = max(2, int(d.max() / 1.5)); ok = np.ones(len(p), bool)
        for t in np.linspace(0, 1, n):
            c = np.rint(p + (q - p) * t).astype(int); ok &= see[c[:, 0], c[:, 1]]
        return ok
    i, j = np.triu_indices(len(pts), 1)
    v = visible(pts[i], pts[j]); L = np.hypot(*(pts[i] - pts[j]).T) * CELL
    seen = L[v]
    R["sight"] = {"median_m": round(float(np.median(seen)), 1), "p95_m": round(float(np.percentile(seen, 95)), 1),
                  "longest_m": round(float(seen.max()), 1), "pairs_seen": round(float(v.mean()), 3)}
    a, z = np.array([cell(A["at"])]), np.array([cell(Z["at"])])
    if visible(a, z)[0]:
        warn.append("the spawns can see each other" if contact else "the way out can be seen from the way in")
    for what, val, aim in (("first fight after (s)", R.get("first_contact_s"), contact), ("long view p95 (m)", R["sight"]["p95_m"], view), ("built share", R["built_share"], built)):
        if aim and val is not None and not aim[0] <= val <= aim[1]:
            warn.append(f"{what}: {val}, usual for '{game}' is {aim[0]} to {aim[1]}")
    score = (np.bincount(i, v, len(pts)) + np.bincount(j, v, len(pts))) / (len(pts) - 1)
    for k, c in ((A, a), (Z, z)):
        s = visible(pts, np.repeat(c, len(pts), 0)).mean()
        R.setdefault("spawn_exposure", {})[k["id"]] = round(float(s), 2)
    for o, t in R["objectives"].items():
        if isinstance(t, dict) and total == total:
            t["share_from_first"] = round(t[A["id"]] / max(.1, t[A["id"]] + t[Z["id"]]), 2)
    R["warnings"] = warn
    # pictures
    S = max(2, int(1100 / max(W, H)))
    img = np.zeros((H, W, 3), np.uint8); img[:] = (24, 26, 30); img[play] = (70, 74, 78)
    img[inner] = (96, 84, 66)
    col = {"building": (176, 182, 188), "rock": (122, 108, 90), "cover": (214, 160, 60), "wall": (150, 150, 150)}
    for b in P["blocks"]:
        m = inside(outline(b), X, Y)
        if b.get("doors"):
            m &= height > vault
        c = np.array(col.get(b.get("kind", "building"), (176, 182, 188)), float)
        img[m & play] = c * (0.62 + 0.38 * min(1, b.get("h", 4) / 14))
    def path(d, end):                                              # shortest walk, for the drawing
        y, x = end; out_ = [(y, x)]
        while d[y, x] > 0 and len(out_) < 9999:
            y, x = min(((y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= y + a < H and 0 <= x + b < W), key=lambda c: d[c]); out_.append((y, x))
        return out_
    if total == total:
        for l in R["lanes"]:
            c = cell(l["at"])
            if np.isfinite(dA[c]):
                for d in (dA, dZ):
                    for y, x in path(d, c):
                        img[y, x] = (90, 190, 235)
    big = np.repeat(np.repeat(img[::-1], S, 0), S, 1).copy()
    pos = lambda p: ((p[0] - lo[0]) / CELL * S, (H - (p[1] - lo[1]) / CELL) * S)
    yy, xx = np.mgrid[:big.shape[0], :big.shape[1]]
    for k, c in [(k, (235, 90, 60)) for k in P["spawns"]] + [(k, (120, 220, 120)) for k in P.get("objectives", [])]:
        x, y = pos(k["at"]); r = 1.6 / CELL * S
        q = (xx - x) ** 2 + (yy - y) ** 2 < r * r; big[q] = c; label(big, k["id"], x, y + r + 4, c)
    for b in P["blocks"]:
        if b.get("kind", "building") != "cover" and b.get("id"):
            x, y = pos(np.mean(outline(b), 0)); label(big, b["id"], x, y - 6, k=2)
    bar = int(20 / CELL * S); big[-26:-20, 20:20 + bar] = 255; label(big, "20M", 20 + bar // 2, big.shape[0] - 48)
    name = P.get("name", "map")
    png(os.path.join(out, name + "_plan.png"), big)
    heat = img.copy() // 2
    n = np.full((H, W), np.inf); val = np.zeros((H, W))
    for p, s in zip(pts, score):
        d = (np.arange(H)[:, None] - p[0]) ** 2 + (np.arange(W)[None] - p[1]) ** 2
        m = d < n; n[m] = d[m]; val[m] = s
    t = np.clip(val / max(1e-6, np.percentile(score, 97)), 0, 1)[..., None]
    c = np.where(t < .5, np.array([40, 70, 160]) + (np.array([230, 200, 70]) - [40, 70, 160]) * t * 2, np.array([230, 200, 70]) + (np.array([225, 50, 40]) - [230, 200, 70]) * (t - .5) * 2)
    heat[free] = c[free]
    png(os.path.join(out, name + "_sight.png"), np.repeat(np.repeat(heat[::-1], S, 0), S, 1))
    json.dump(R, open(os.path.join(out, name + "_report.json"), "w"), indent=1)
    return R


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    o = args[args.index("--out") + 1] if "--out" in args else "."
    print("LAYOUT_RESULT", json.dumps(run(args[0], o)))
