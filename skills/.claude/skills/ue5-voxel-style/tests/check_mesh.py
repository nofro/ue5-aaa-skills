"""Proof that the mesher is right, by counting faces the slow way. Run after any change to voxkit.mesh, or against a port of it.

  python check_mesh.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from voxkit import Vox, floating, mesh, read_vox, write_vox  # noqa: E402

rng = np.random.default_rng(1)
for fill in (.1, .3, .5, .7, .9, 1):
    a = ((rng.random((9, 7, 8)) < fill) * rng.integers(1, 4, (9, 7, 8))).astype(np.uint8); p = np.pad(a > 0, 1); keep = None
    want = sum(int((p & ~np.roll(p, s, ax)).sum()) for ax in range(3) for s in (1, -1))
    for merge in (True, False):
        V, N, C, S = mesh(a, merge=merge); rim = C // 256; C = C % 256; n = np.cross(V[:, 1] - V[:, 0], V[:, 3] - V[:, 0]); area = np.linalg.norm(n, axis=1)
        assert abs(area.sum() - want) < 1e-9, "faces missing or doubled"
        assert np.allclose(n / area[:, None], N), "a face looks inwards"
        got = ({int(c): round(float(area[C == c].sum()), 6) for c in np.unique(C)}, round(float((S.mean(1) * area).sum()), 6), {ax: round(float(area[abs(N[:, ax]) > .5].sum()), 6) for ax in range(3)})
        assert keep in (None, got), "merging changed colour or shading"; keep = got
        ax = abs(N).argmax(1); i = np.arange(len(V)); uv = np.array([[1, 2], [0, 2], [0, 1]])[ax]; lo, hi = V.min(1), V.max(1); ends = 0     # the rim: by hand, cube by cube
        for f in range(0, len(V), 7):
            base = lo[f].astype(int); base[ax[f]] -= N[f, ax[f]] > 0; w = [int(hi[f, x] - lo[f, x]) for x in uv[f]]
            for s in range(4):
                e, far = uv[f][s // 2], s % 2; o = uv[f][1 - s // 2]
                for t in range(w[1 - s // 2]):
                    q = base.copy(); q[o] += t; q[e] += w[s // 2] if far else -1; up = q + N[f].astype(int); assert (not (p[tuple(q + 1)] or p[tuple(up + 1)])) == bool(rim[f] >> s & 1), "rim on the wrong side"
                if rim[f] >> s & 1: assert w[s // 2] == 1, "a rim face deeper than one cube"; ends += 1
        assert ends or fill == 1, "no rims at all"
    print(f"filled {fill:.0%}: {want} cube faces, {len(mesh(a)[0])} rectangles")
a = np.zeros((20, 20, 20), np.uint8); a[2:18, 2:18, 2:9] = 5; full = mesh(a)[0]; w = 10                      # cut in two with a rim: same surface as in one piece
parts = [mesh(np.pad(a, 1)[x:x + w + 2], 1) for x in (0, w)]; assert abs(sum(np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 3] - V[:, 0]), axis=1).sum() for V, *_ in parts) - (2 * 256 + 4 * 112)) < 1e-9, "seam between chunks"
top = [V[N[:, 2] > 0][:, :, 2].max() for V, N, *_ in parts]; assert top == [9, 9], "a rim moved the height"
v = Vox((40, 40, 40)); v.leaves((20, 20, 20), (18, 18, 14), "leaf"); write_vox("_t.vox", v.a); r, note = read_vox("_t.vox"); os.remove("_t.vox"); assert (r.a == v.a).all(), "MagicaVoxel file differs"
b = np.zeros((9, 9, 9), bool); b[0:3, 0:3, 0:3] = b[5:7, 5:7, 5:7] = b[7:9, 0:2, 0:1] = True; assert floating(b) == 8, "floating cubes miscounted"
print("all right")
