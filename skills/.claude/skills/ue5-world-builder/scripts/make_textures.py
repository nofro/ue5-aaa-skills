"""Make a small set of seamless textures, so that a project can start without buying or scanning any.
Real scans (Megascans, Poly Haven, own photos) look better on hero surfaces; swap them in later.

  python make_textures.py <out folder> [size]      (needs numpy)
  blender -b --python make_textures.py -- <out folder> [size]

T_Grunge_M   R = large soft patches, G = fine grain, B = chip shapes. Linear, Masks compression
T_Streak_M   R = vertical streaks for rain and rust, G = scratches, B = soft cloud. Same settings
T_Metal_N, T_Concrete_N, T_Fabric_N, T_Rock_N, T_Soil_N   detail normals, already DirectX (-Y)
"""
import os
import struct
import sys
import zlib

import numpy as np


def png(path, a):
    a = np.clip(a * 255 + .5, 0, 255).astype(np.uint8); h, w = a.shape[:2]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 4)) + ch(b"IEND", b""))


def make(out, n=2048):
    os.makedirs(out, exist_ok=True); rng = np.random.default_rng(7)
    fy, fx = np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None] * n
    def nz(p, lo, hi, ax=1.0, ay=1.0, even=True):
        f = np.hypot(fx * ax, fy * ay); f[0, 0] = 1
        a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * f ** -p * (f >= lo) * (f <= hi)).real
        if even:
            a = np.argsort(np.argsort(a.ravel())).reshape(n, n) / (n * n)
            return a
        return (a - a.mean()) / a.std()
    def normal(h, k):
        dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
        l = np.sqrt(dx * dx + dy * dy + 1); return np.dstack([-dx / l, -dy / l, 1 / l]) * .5 + .5      # row 0 is the top: -Y down = DirectX
    png(out + "/T_Grunge_M.png", np.dstack([nz(1.7, 1, 220), nz(1.0, 14, 900), nz(1.75, 6, 700)]))
    png(out + "/T_Streak_M.png", np.dstack([nz(1.25, 3, 700, 1, 14), nz(1.1, 20, 900, 9, 1), nz(2.1, 1, 60)]))
    s = n / 2048
    png(out + "/T_Metal_N.png", normal(nz(1.6, 3, 300, even=False) * 1.1 + nz(.7, 60, 900, even=False) * .16, 1.0 * s))
    pits = np.clip(nz(1.3, 30, 700) - .93, 0, 1) * -45
    png(out + "/T_Concrete_N.png", normal(nz(1.5, 4, 800, even=False) * 1.3 + pits, 1.2 * s))
    r = np.clip(np.abs(nz(1.8, 3, 900, even=False)), 0, 2)
    png(out + "/T_Rock_N.png", normal(-r * 3.4 + nz(1.4, 12, 900, even=False) * .8, 1.6 * s))
    g = nz(1.2, 40, 800, even=False)
    png(out + "/T_Soil_N.png", normal(np.maximum(g, .2) * 1.6 + nz(1.7, 3, 90, even=False) * 2, 1.3 * s))
    c = 128; y, x = np.mgrid[:n, :n] / n * c; u, v = x % 1, y % 1; over = (np.floor(x) + np.floor(y)) % 2 == 0      # plain weave, 128 threads
    warp, weft = np.sin(u * np.pi) ** .7 * (.55 + .45 * np.sin(v * np.pi)), np.sin(v * np.pi) ** .7 * (.55 + .45 * np.sin(u * np.pi))
    png(out + "/T_Fabric_N.png", normal(np.where(over, warp, weft) * 4.2 + nz(1.9, 2, 40, even=False) * 1.6, 1.0 * s))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    make(a[0], int(a[1]) if len(a) > 1 else 2048)
