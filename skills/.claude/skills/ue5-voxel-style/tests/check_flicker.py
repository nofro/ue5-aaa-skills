"""Find surfaces of a generated world that would flicker: two faces in one plane, looking the same way, one over the other.

  python check_flicker.py <world folder> <models folder>

Reads placements.json and the .glb files; no Unreal needed. Faces buried inside a solid count too, so 0 is a proof and a hit is a suspect.
Single grass blades (the lawn) are not looked at. Things turned by other than quarter turns: only their tops and undersides.
"""
import collections
import json
import sys

import numpy as np

NEAR, AREA = .002, .002                                                                        # metres apart; square metres shared


def faces(path):
    """One row for each rectangle: axis, sign, plane, u0, u1, v0, v1 (z up)."""
    raw = open(path, "rb").read(); n = int.from_bytes(raw[12:16], "little"); k = json.loads(raw[20:20 + n])["accessors"][0]["count"]
    p, q = np.frombuffer(raw, "<f4", k * 6, 28 + n).reshape(2, k, 3).astype(float); p, q = [np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1) for a in (p, q)]
    p, q = p.reshape(-1, 4, 3), q[::4]; ax = abs(q).argmax(1); i = np.arange(len(p)); lo, hi = p.min(1), p.max(1); u, v = (ax + 1) % 3, (ax + 2) % 3
    return np.stack([ax, np.sign(q[i, ax]), lo[i, ax], lo[i, u], hi[i, u], lo[i, v], hi[i, v]], 1)


def box(F):
    """Corners lo, hi of all rectangles."""
    ax = F[:, 0].astype(int); i = np.arange(len(F)); lo, hi = np.empty((len(F), 3)), np.empty((len(F), 3)); lo[i, ax] = hi[i, ax] = F[:, 2]
    lo[i, (ax + 1) % 3], hi[i, (ax + 1) % 3], lo[i, (ax + 2) % 3], hi[i, (ax + 2) % 3] = F[:, 3], F[:, 4], F[:, 5], F[:, 6]; return lo, hi


def placed(F, at, yaw, scale):
    lo, hi = box(F); n = np.zeros_like(lo); n[np.arange(len(F)), F[:, 0].astype(int)] = F[:, 1]; a = np.radians(yaw); c, s = np.cos(a), np.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    if yaw % 90: k = F[:, 0] == 2; lo, hi, n = lo[k], hi[k], n[k]
    A = np.stack([lo, hi, np.stack([lo[:, 0], hi[:, 1], lo[:, 2]], 1), np.stack([hi[:, 0], lo[:, 1], hi[:, 2]], 1)]) @ R.T * scale + np.array(at); lo, hi, n = A.min(0), A.max(0), n @ R.T
    ax = abs(n).argmax(1); i = np.arange(len(ax)); u, v = (ax + 1) % 3, (ax + 2) % 3; return np.stack([ax, np.sign(n[i, ax]), lo[i, ax], lo[i, u], hi[i, u], lo[i, v], hi[i, v]], 1)


def shared(A, B):
    """Square metres where a face of A lies on a face of B, looking the same way; and one spot."""
    total, spot = 0.0, None
    for ax in range(3):
        for sg in (1, -1):
            a, b = [X[(X[:, 0] == ax) & (X[:, 1] == sg)] for X in (A, B)]
            if not len(a) or not len(b): continue
            b = b[np.argsort(b[:, 2])]; lo, hi = np.searchsorted(b[:, 2], a[:, 2] - NEAR), np.searchsorted(b[:, 2], a[:, 2] + NEAR); m = hi - lo
            if not m.sum(): continue
            i = np.repeat(np.arange(len(a)), m); j = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m) + np.repeat(lo, m); p, q = a[i], b[j]
            s = np.clip(np.minimum(p[:, 4], q[:, 4]) - np.maximum(p[:, 3], q[:, 3]), 0, None) * np.clip(np.minimum(p[:, 6], q[:, 6]) - np.maximum(p[:, 5], q[:, 5]), 0, None)
            if s.sum() > 0:
                total += s.sum(); w = p[s.argmax()]; spot = [0, 0, 0]; spot[ax], spot[(ax + 1) % 3], spot[(ax + 2) % 3] = [round(float(x), 2) for x in (w[2], w[3], w[5])]
    return total, spot


def main(world, models):
    d = json.load(open(world + "/placements.json")); mesh, things = {}, []
    for p in d["place"]:
        n = p["mesh"]; mesh[n] = mesh[n] if n in mesh else faces(f"{world if n.startswith('SM_Ground') else models}/{n}.glb"); F = mesh[n]; lo, hi = box(F); at = np.array(p["at"], float); s = p.get("scale", 1)
        if p["yaw"] % 90: r = np.hypot(*np.maximum(abs(lo.min(0)), abs(hi.max(0)))[:2]); lo, hi = np.array([[-r, -r, lo[:, 2].min()]]), np.array([[r, r, hi[:, 2].max()]])
        a, b = np.radians(p["yaw"]), None; c, q = np.cos(a), np.sin(a); L, H = lo.min(0), hi.max(0)
        if p["yaw"] % 90 == 0: C = np.array([[x * c - y * q, x * q + y * c, 0] for x in (L[0], H[0]) for y in (L[1], H[1])]); L, H = np.array([*C.min(0)[:2], L[2]]), np.array([*C.max(0)[:2], H[2]])
        things.append((n, p, at + L * s, at + H * s))
    lo, hi = np.array([t[2] for t in things]), np.array([t[3] for t in things]); bad, pairs = [], 0
    for i, (n, p, a, b) in enumerate(things):
        near = np.nonzero((lo[:i] <= b + NEAR).all(1) & (hi[:i] >= a - NEAR).all(1))[0] if i else []
        if not len(near): continue
        A = placed(mesh[n], p["at"], p["yaw"], p.get("scale", 1))
        for j in near:
            m, q, c, e = things[j]; l, h = np.maximum(a, c) - .01, np.minimum(b, e) + .01; pairs += 1; two = []
            for F in (A, placed(mesh[m], q["at"], q["yaw"], q.get("scale", 1)) if not m.startswith("SM_Ground") else None):
                if F is None: F = mesh[m] + 0; k = F[:, 0].astype(int); at = np.array(q["at"], float); F[:, 2] += at[k]; F[:, 3:5] += at[(k + 1) % 3][:, None]; F[:, 5:7] += at[(k + 2) % 3][:, None]
                x, y = box(F); two.append(F[((x <= h) & (y >= l)).all(1)])
            s, spot = shared(*two)
            if s > AREA: bad.append((round(s, 3), n, m, spot))
    bad.sort(key=lambda t: -t[0]); print(f"{world}: {len(things)} meshes, {pairs} touching pairs, {len(bad)} with a shared face, {sum(t[0] for t in bad):.2f} m2")
    for k, c in collections.Counter((t[1], t[2].split("_")[1]) for t in bad).most_common(6): print("  ", c, "x", *k)
    [print("  ", *t) for t in bad[:4]]; return len(bad)


if __name__ == "__main__": sys.exit(1 if main(sys.argv[1], sys.argv[2]) else 0)
