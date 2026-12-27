"""Make seamless PBR texture sets of man-made surfaces from maths: no scans, no licence, any size.
Natural ground, rock, bark and wood look better as scans: get_ambientcg.py.

  python make_surfaces.py <out folder> [--size 2048] [--only Slate,Brick_Red] [--jobs 5] [--list]     (needs numpy and pillow)

For each surface:
  T_<Name>_D.png    base colour, sRGB
  T_<Name>_N.png    normal, DirectX (-Y)
  T_<Name>_ORM.png  R occlusion, G roughness, B metallic, linear
  T_<Name>_H.png    height, linear grey, 0 = lowest point
and surfaces.json: real width in metres, height range in mm, mean colour. Everything is derived from one height map
in millimetres, so the slopes, the shadows in the gaps and the displacement agree with each other.
To add a surface, write a function that returns h (mm), col (linear RGB), ro and me, and give it a width in SURF.
"""
import argparse
import json
import os
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

F = np.float32


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, t):
    if np.ndim(t) == 2 and (np.ndim(a) in (1, 3) or np.ndim(b) in (1, 3)):
        t = t[..., None]
    return np.asarray(a, F) * (1 - t) + np.asarray(b, F) * t


class Tile:
    """Noise and patterns that repeat exactly at the edges. Frequencies are in cycles per tile."""
    def __init__(s, n, size, seed):
        s.n, s.size, s.rng = n, size, np.random.default_rng(seed); s.px = size * 1000 / n      # mm per pixel
        s.fy, s.fx = (np.fft.fftfreq(n)[:, None] * n).astype(F), (np.fft.rfftfreq(n)[None] * n).astype(F)
        s.y, s.x = np.mgrid[:n, :n].astype(F) / n

    def g(s, p=1.6, lo=1, hi=None, ax=1.0, ay=1.0):
        """Fractal noise, mean 0, deviation 1. p: 1 = grainy, 2 = soft. ax > ay gives vertical streaks."""
        hi = hi or s.n * .45; f = np.hypot(s.fx * ay, s.fy * ax); f[0, 0] = 1
        # white noise is drawn on a fixed grid of low frequencies first, so that a surface keeps its large shapes at every size
        m = 256; k = min(m, s.n) // 2; W = np.fft.rfft2(s.rng.standard_normal((m, m)).astype(F)) / m
        R = np.random.default_rng(int(s.rng.integers(1 << 31))); N = np.fft.rfft2(R.standard_normal((s.n, s.n)).astype(F)) / s.n
        N[:k, :k], N[-k:, :k] = W[:k, :k], W[-k:, :k]
        a = np.fft.irfft2(N * f ** -p * ((f >= lo) & (f <= hi)), s=(s.n, s.n)).astype(F); return (a - a.mean()) / (a.std() + 1e-9)

    def u(s, *a, **k):
        """The same with an even spread from 0 to 1, so that a threshold of .3 covers 30 percent."""
        v = s.g(*a, **k); q = np.quantile(v[::4, ::4], np.linspace(0, 1, 513)); return np.interp(v, q, np.linspace(0, 1, 513)).astype(F)

    def warp(s, a, dx, dy):
        """Move the picture by dx, dy (parts of a tile)."""
        x, y = (s.x + dx) * s.n, (s.y + dy) * s.n; x0, y0 = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32); fx, fy = x - x0, y - y0
        if a.ndim == 3: fx, fy = fx[..., None], fy[..., None]
        x0 %= s.n; y0 %= s.n; x1, y1 = (x0 + 1) % s.n, (y0 + 1) % s.n
        return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy

    def blur(s, a, mm):
        return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * mm / 1000 / s.size) ** 2 * (s.fx ** 2 + s.fy ** 2)), s=a.shape).astype(F)

    def cells(s, nx, ny=None, jit=.9, wx=0, wy=0):
        """Random stones: distance to the nearest centre, to the border, and one random number per stone. Units: cells."""
        ny = ny or nx; r = s.rng.random((ny, nx, 3)).astype(F); X, Y = (s.x + wx) * nx, (s.y + wy) * ny; cx, cy = np.floor(X).astype(np.int32), np.floor(Y).astype(np.int32)
        a = np.full(X.shape, 9, F); b = a.copy(); i = np.zeros(X.shape, np.int32)
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                gx, gy = (cx + ox) % nx, (cy + oy) % ny; q = r[gy, gx]
                d = np.hypot(cx + ox + .5 + (q[..., 0] - .5) * jit - X, cy + oy + .5 + (q[..., 1] - .5) * jit - Y)
                near = d < a; b = np.where(near, a, np.minimum(b, d)); i = np.where(near, gy * nx + gx, i); a = np.where(near, d, a)
        return a, (b - a) * .5, i

    def bricks(s, nx, ny, shift=.5, wob=0.0):
        """Rows of blocks: mm to the nearest edge, block number, and position inside the block (0 to 1)."""
        X, Y = s.x * nx, s.y * ny
        if wob:
            X, Y = X + s.g(1.8, 2, 60) * wob, Y + s.g(1.8, 2, 60) * wob
        row = np.floor(Y); X = X + (row % 2) * shift; c = np.floor(X); u, v = X - c, Y - row; w, h = s.size * 1000 / nx, s.size * 1000 / ny
        return np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h), (row % ny * nx + c % nx).astype(np.int32), u, v

    def rnd(s, i, k=1):
        """k random numbers for each stone or block number in i."""
        r = s.rng.random((int(i.max()) + 1, k)).astype(F)[i]; return r[..., 0] if k == 1 else r

    def cracks(s, n, width, keep=.5, warp=.03):
        """Thin branching cracks, 1 inside the crack. width in mm."""
        d = s.cells(n, jit=1, wx=s.g(1.7, 2, 200) * warp, wy=s.g(1.7, 2, 200) * warp)[1] * s.size * 1000 / n
        return (1 - step(d, width * .3, width)) * step(s.u(2, 1, 8), 1 - keep, 1 - keep + .12)


# ---------------------------------------------------------------- surfaces: t -> h (mm), col (linear), ro, me

def slate(t):
    big, mid, fine = t.u(1.9, 1, 30, 2.2, 1), t.u(1.25, 8, 500, 2.6, 1), t.u(.75, 60, None, 1.5, 1)
    pits = np.clip(t.u(1.0, 50, 420, 1.6, 1) - .8, 0, 1) * 5
    h = t.g(1.9, 1, 30) * .5 + (mid - .5) * .8 + (fine - .5) * .5 - pits * .75
    soft = t.u(1.7, 4, 260, 2.4, 1); k = np.clip(.38 * soft + .27 * mid + .1 * fine + .25 * big, 0, 1); col = mix([.034, .042, .048], [.17, .195, .21], k ** 1.25) * (.86 + .28 * fine)[..., None]; fleck = step(t.u(.9, 80, 700, 1.4, 1), .93, .995); col = mix(col, [.34, .37, .385], fleck * (.25 + .5 * big))
    lime = step(t.u(1.7, 2, 90, 3.5, 1), .86, .99) * step(fine, .25, .7); col = mix(col, [.36, .385, .39], lime * .5); col = mix(col, [.022, .026, .03], np.clip(pits, 0, 1) * .55)
    return h, col, .86 - .2 * step(k, .3, .9) + lime * .05, 0


def slate_cladding(t):
    nx, ny = 6, 4; e, i, u, v = t.bricks(nx, ny, 0); h, col, ro, _ = slate(t)
    off = t.rnd(i, 4); sh = lambda a: a[(np.arange(t.n)[:, None] + (off[..., 0] * t.n).astype(int)) % t.n, (np.arange(t.n)[None] + (off[..., 1] * t.n).astype(int)) % t.n]
    h, col, ro = sh(h), sh(col) * (.62 + .75 * off[..., 2:3]), sh(ro)
    e = e + t.g(1.2, 20, 500) * .5; j = 1 - step(e, 1.6, 3.4); h = h + (off[..., 3] - .5) * 9 - 2.5 * (1 - step(e, 2, 7)); col = mix(col, [.3, .32, .325], (1 - step(e, 2.5, 6)) * t.u(1.2, 20) * .7)
    return np.where(j > .5, -8 + t.g(.9, 60) * .3, h), mix(col, mix([.24, .25, .25], [.42, .43, .42], t.u(1, 10)), j), mix(ro, .92, j), 0


def concrete_cast(t):
    soft, mid, fine = t.u(2, 1, 12), t.u(1.5, 6, 300), t.u(.7, 100)
    e = np.minimum(np.abs(t.x - .5), np.minimum(t.x, 1 - t.x)) * t.size * 1000; f = np.minimum(np.abs(t.y - .5), np.minimum(t.y, 1 - t.y)) * t.size * 1000; e = np.minimum(e, f) + t.g(1.5, 4, 90) * .4
    board = t.g(1.5, 10, 700, .04, 1) * .16; h = t.g(1.9, 1, 20) * 1.0 + board + (fine - .5) * .22 - 5 * (1 - step(e, 2.5, 6)) + (step(t.x, .499, .501) - .5) * 1.0 * step(t.x, 0, .01) * (1 - step(t.x, .99, 1))
    a, _, i = t.cells(70, jit=1); big = t.rnd(i); hole = (1 - step(a, .02 + .17 * big ** 3, .05 + .2 * big ** 3)) * (big > .93) * step(mid, .4, .7); h = h - hole * 2.6
    X, Y = np.abs((t.x * 4) % 1 - .5), np.abs((t.y * 4) % 1 - .5); r = np.hypot((X - .0), (Y - .0)) * t.size * 250; tie = 1 - step(r, 13, 15); h = h - tie * 14 + (1 - step(np.abs(r - 17), 0, 3)) * .5
    k = np.clip(.45 * soft + .35 * mid + .2 * fine, 0, 1); col = mix([.20, .195, .183], [.41, .40, .375], step(k, .15, .85)); drip = step(t.u(1.5, 3, 300, .07, 1), .78, .99) * step(soft, .4, .8)
    drip2 = step(t.u(1.6, 3, 300, 12, 1), .74, .99); col = col * (1 - .35 * drip2[..., None]) * (1 - .06 * np.asarray(drip)[..., None]); col = mix(col, [.07, .066, .06], np.maximum(hole * .75, np.maximum(tie * .85, (1 - step(e, 1, 5)) * .7)))
    return h, col, np.clip(.72 + .2 * fine - .12 * step(k, .5, 1), 0, 1), 0


def concrete_worn(t):
    soft, mid, fine = t.u(2, 1, 12), t.u(1.4, 6, 400), t.u(.7, 90); c1, c2 = t.cracks(3, 7, .75), t.cracks(8, 3.5, .4)
    a, b, i = t.cells(150, jit=1); peb = np.clip(1 - a * 1.6, 0, 1); sp = step(t.u(1.6, 2, 120) + .25 * c1, .84, .9)                      # broken patches that show the stones inside
    h = t.g(2, 1, 16) * 1.6 + (mid - .5) * 1.0 + (fine - .5) * .45 - sp * (4.5 - peb * 3.2) - np.maximum(c1 * 9, c2 * 4); pr = t.rnd(i, 3)
    k = np.clip(.4 * soft + .4 * mid + .2 * fine, 0, 1); col = mix([.155, .15, .138], [.36, .35, .325], step(k, .1, .9)); col = mix(col, (.12 + .24 * pr[..., :1]) * np.array([1, .95, .86], F) * (.5 + .7 * peb[..., None]), sp)
    stain = step(t.u(2, 1, 40), .7, .95) * (.5 + .5 * mid); col = mix(col, [.06, .055, .046], np.maximum(stain * .55, np.maximum(c1, c2) * .85))
    return h, col, np.clip(.78 + .16 * fine - .22 * stain, 0, 1), 0


def asphalt(t):
    a, b, i = t.cells(210, jit=.95, wx=t.g(1.2, 60, 400) * .0008); r = t.rnd(i, 3); worn = t.u(1.9, 1, 14); fine = t.u(.6, 150)
    st = step(b, .03, .22) * (r[..., 0] > .24); h = st * (1.5 + 1.6 * r[..., 1]) - (1 - st) * 1.0 + t.g(2, 1, 10) * 1.8 + (fine - .5) * .4; c = t.cracks(4, 8, .55); h = h - c * 9
    col = mix([.016, .016, .017], (.045 + .115 * r[..., 1:2] ** 2 + .035 * worn[..., None]) * np.array([1, .98, .94], F), st * (.45 + .55 * worn)) * (.75 + .5 * fine[..., None]); col = mix(col, [.075, .066, .052], step(t.u(1.8, 2, 90), .8, 1) * .45); col = mix(col, [.012, .012, .012], c * .8)
    return h, col, np.clip(.9 - .16 * st * worn, 0, 1), 0


def brick(t, col_a=(.26, .075, .042), col_b=(.12, .042, .03), mortar=(.33, .305, .265)):
    e, i, u, v = t.bricks(10, 30, .5, .012); r = t.rnd(i, 4); fine, mid = t.u(.8, 60), t.u(1.4, 8, 400); chip = np.clip(t.u(1.3, 16, 350) - .72, 0, 1) * 34
    e = e - 4.8 + t.g(1.2, 30, 500) * .7 - chip * step(r[..., 3], .2, .9); b = step(e, 0, 1.6); edge = 1 - step(e, 1, 7)
    face = (r[..., 0] - .5) * 3.2 + (u - .5) * (r[..., 1] - .5) * 5 + (mid - .5) * 1.7 + (fine - .5) * .8 - edge * 1.1 - np.clip(t.u(1, 60, 500) - .93, 0, 1) * 30
    h = np.where(b > 0, mix(-6.5, face, b), -6.5) + (1 - b) * ((fine - .5) * 1.6 + (mid - .5) * 1.4)
    c = mix(col_a, col_b, np.clip(r[..., 1] * 1.15 - .1, 0, 1)); c = mix(c, [.33, .135, .07], (r[..., 2] > .82) * .6); c = c * (.68 + .4 * mid + .3 * fine)[..., None]; c = mix(c, [.34, .30, .26], step(t.u(1.6, 2, 160), .84, 1) * .5); c = mix(c, [.03, .024, .021], (r[..., 2] < .09) * (.3 + .5 * mid))
    m = np.asarray(mortar, F) * (.55 + .55 * mid + .25 * fine)[..., None]; soot = step(t.u(1.9, 1, 30), .55, 1) * .35; return h, mix(m, c, b) * (1 - soot[..., None]), np.clip(.94 - .13 * b + .05 * fine, 0, 1), 0


def pavers(t):
    e, i, u, v = t.bricks(6, 8, .5, .006); r = t.rnd(i, 4); fine, mid = t.u(.7, 100), t.u(1.3, 8, 500); e = e - 3 + t.g(1.4, 12, 400) * 1.0 - np.clip(t.u(1.4, 12, 200) - .86, 0, 1) * 60
    b = step(e, 0, 3); h = np.where(b > 0, mix(-9, (r[..., 0] - .5) * 4 + (u - .5) * (r[..., 1] - .5) * 4 + (v - .5) * (r[..., 2] - .5) * 4 + (mid - .5) * 1.4 + (fine - .5) * .7 - 2.5 * (1 - step(e, 1, 12)) ** 2, b), -9) + (1 - b) * (fine - .5) * 2.5
    sp = t.u(.35, 160); c = mix([.16, .155, .148], [.33, .325, .31], r[..., 3] * .75 + .25 * mid) * (.74 + .3 * mid)[..., None]; c = mix(c, [.045, .045, .046], step(sp, .8, .9) * .75); c = mix(c, [.5, .49, .47], step(1 - sp, .84, .95) * .5)
    dirt = mix([.05, .042, .03], [.045, .06, .018], step(t.u(1.7, 2, 40), .5, .8)) * (.6 + .8 * fine)[..., None]; g = 1 - step(e, 0, 5) * (1 - .3 * step(t.u(1.9, 1, 40), .6, 1)); return h, mix(c, dirt, g), np.clip(.66 + .16 * fine + .2 * g, 0, 1), 0


def tiles(t):
    e, i, u, v = t.bricks(4, 4, 0); r = t.rnd(i, 4); mid, fine = t.u(1.5, 4, 300), t.u(.8, 90); b = step(e, 1.6, 3.2); c = t.cracks(5, 1.6, .22, .015) * (r[..., 3] > .72)
    h = mix(-2.6 + (fine - .5) * .5, (r[..., 0] - .5) * .7 + (u - .5) * (r[..., 1] - .5) * .5 + t.g(1.8, 2, 40) * .03 - (1 - step(e, 3, 6)) * .5, b) - c * 1.2
    cloud = t.warp(t.u(1.5, 3, 300), t.g(1.9, 1, 12) * .03, t.g(1.9, 1, 12) * .03); vein = np.exp(-(np.abs(t.warp(t.g(1.9, 2, 60), t.g(1.8, 2, 40) * .03, t.g(1.8, 2, 40) * .03)) * 26) ** 1.2)
    col = mix([.34, .335, .32], [.55, .545, .53], cloud) * (.85 + .25 * r[..., 2:3]); col = mix(col, [.24, .235, .225], vein * .55); smear = step(t.u(1.8, 1, 80, 1, 2.2), .45, .95); col = mix(col, [.15, .135, .11], smear * .3 + (1 - step(e, 3, 22)) * .3 * mid); col = mix(mix([.1, .095, .085], [.2, .19, .175], mid), col, b); return h, mix(col, [.05, .045, .04], c), mix(.9, .13 + .33 * smear + .1 * mid, b), 0


def _rust(t, k):
    a, b = t.u(1.3, 12, 500), t.u(.8, 90); c = mix([.045, .017, .009], [.20, .068, .017], .6 * a + .4 * b); return mix(c, [.33, .15, .045], step(a, .8, 1) * .6), (a - .5) * .7 + (b - .5) * .5 + k * .35


def steel(t):
    br = t.g(1.0, 20, None, 1, 60); mid, big = t.u(1.6, 3, 250), t.u(1.9, 1, 14); scr = np.zeros(mid.shape, F)
    for q in range(3): scr = np.maximum(scr, np.exp(-(np.abs(t.g(1.6, 2, 24, *((1, 5), (4, 1), (2, 3))[q])) * 130) ** 1.1) * step(t.u(1.8, 2, 20), .55, .8))
    sm, ru = step(t.u(1.7, 2, 200), .5, .95), step(t.u(1.5, 3, 400) * .75 + .25 * big, .8, .88); rc, rh = _rust(t, ru); h = t.g(2, 1, 8) * .25 + br * .012 - scr * .06 + ru * rh * .6
    c = mix([.39, .385, .375], [.56, .555, .545], .5 * mid + .5 * big) * (1 + br * .02)[..., None]; c = mix(c, [.25, .235, .215], sm * .45); return h, mix(c, rc, ru), np.clip(mix(.27 + .22 * sm + .1 * mid + br * .012 - .05 * scr, .88, ru), 0, 1), 1 - ru


def _chipped(t, paint, h0, edge, amount=.5):
    n = t.u(1.45, 4, 500) * .62 + t.u(1.9, 1, 12) * .38 + edge * .28; q = float(np.quantile(n[::4, ::4], 1 - .17 * amount)); bare, ring = step(n, q, q + .006), step(n, q - .03, q + .004); mid, fine, big = t.u(1.5, 4, 300), t.u(.8, 100), t.u(1.9, 1, 14); rc, rh = _rust(t, bare)
    core = step(n, q + .035, q + .06) * step(fine, .2, .5); drip = step(t.u(1.5, 4, 500, 16, 1), .8, 1) * step(big, .4, .8); tiny = np.exp(-(np.abs(t.g(1.3, 6, 90, 1, 3)) * 60) ** 1.2) * step(t.u(1.6, 3, 60), .5, .9); c = np.asarray(paint, F) * (.68 + .26 * mid + .2 * big + .1 * fine)[..., None]; c = mix(c, [.2, .25, .24], tiny * .35); c = mix(c, [.13, .115, .095], step(t.u(1.8, 2, 100), .5, 1) * .28); c = mix(c, [.12, .045, .016], np.maximum((ring - bare) * .65, drip * .5))
    c = mix(c, mix(rc, [.42, .41, .4], core), bare); peel = t.g(1.0, 80, 600) * .025; return h0 + mix(peel, -.32 + rh * .3 * (1 - core), bare), c, np.clip(mix(.36 + .2 * mid + .12 * step(big, .4, 1) + drip * .15, mix(.88, .4, core), bare), 0, 1), bare * core


def painted_metal(t): return _chipped(t, (.052, .115, .105), t.g(2, 1, 9) * .35, 0)


def rusted_metal(t):
    a = t.u(1.7, 1, 90); rc, rh = _rust(t, 1); p = step(t.u(1.35, 5, 500), .55, .75); h = t.g(1.9, 1, 14) * .7 + rh * 1.1 - p * .55 + np.clip(t.u(1.1, 40, 500) - .82, 0, 1) * 2.4; c = mix(rc, [.035, .022, .018], step(a, .55, .95) * .75); c = mix(c, [.27, .125, .05], p * .35); return h, c, np.clip(.8 + .15 * t.u(.8, 90) - .15 * step(a, .7, 1), 0, 1), step(a, .75, 1) * .0


def tread_plate(t):
    n = 24; X, Y = t.x * n, t.y * n; odd = (np.floor(X) + np.floor(Y)) % 2; p, q = X % 1 - .5, Y % 1 - .5; w = t.size * 1000 / n; s = np.where(odd > 0, 1, -1); L, W = (p + q * s) * .7071 * w, (-p * s + q) * .7071 * w; r = (L / (w * .43)) ** 2; dia = np.sqrt(np.clip(1 - r, 0, 1)) * w * .105 - np.abs(W)
    top = step(dia, -.4, 1.6); b, c, ro, me = steel(t); worn = step(t.u(1.8, 1, 24), .3, .8); grime = (1 - top) * step(t.blur(top, 6), .05, .5); c = mix(c * .62, c * 1.12, top * worn); c = mix(c, [.045, .04, .034], np.clip(grime * .75 + (1 - top) * .28, 0, 1)); return b + top * 1.7, c, np.clip(ro + .24 * (1 - top) + .2 * grime - .08 * top * worn, 0, 1), me * (1 - step(grime, .45, .75))


def corrugated(t):
    k = 24; s = t.x * k % 1; prof = step(np.abs(s - .5), .14, .27) * 18; seam = np.exp(-(((t.y * 1) % 1 - .5) * t.size * 1000 / 3) ** 2); X, Y = (t.x * k / 2 % 1 - .5) * t.size * 2000 / k, ((t.y * 4) % 1 - .5) * t.size * 250; scr = 1 - step(np.hypot(X, Y), 5, 6.5)
    h, c, ro, me = _chipped(t, (.17, .19, .195), prof + t.g(2, 1, 9) * .5, step(np.abs(np.abs(s - .5) - .2), .09, 0) * .5, .6); h = h - seam * 1.2 + scr * 2.5; c = mix(c, [.17, .165, .16], scr * .8); low = step(18 - prof, 4, 18) * step(t.u(1.5, 4, 400, 9, 1), .4, .95); return h, mix(c, [.075, .058, .042], low * .5), np.clip(ro + low * .2, 0, 1), np.maximum(me, scr * .8)


def plaster(t):
    n = t.u(1.7, 1, 220) * .8 + t.u(1.2, 10, 300) * .2; off = step(n, .8, .806); th = step(n, .76, .806) * (1 - off); hb, cb, rb, _ = brick(t); mid, fine, big = t.u(1.6, 3, 250), t.u(.8, 90), t.u(1.9, 1, 12); c2 = t.cracks(5, 2.2, .5); trow = t.warp(t.g(1.3, 6, 300, 1, 5), t.g(2, 1, 9) * .06, t.g(2, 1, 9) * .06)
    h = mix(13 + t.g(2, 1, 12) * 1.1 + trow * .28 + (fine - .5) * .35 - c2 * 2.5, hb, off); c = mix([.36, .325, .265], [.57, .53, .45], .5 * big + .3 * mid + .2 * fine); run = step(t.u(1.5, 3, 400, 13, 1), .72, 1); c = mix(c, [.2, .17, .13], np.maximum(run * .4, th * .55)); c = mix(c, [.08, .07, .055], c2 * .75); return h, mix(c, cb * .85, off), mix(.82 + .12 * fine, rb, off), 0


def canvas(t):
    k = 220; x, y = t.x * k, t.y * k; u, v = x % 1, y % 1; over = (np.floor(x) + np.floor(y)) % 2 == 0; ta = np.sin(u * np.pi) ** .6 * (.5 + .5 * np.sin(v * np.pi)); tb = np.sin(v * np.pi) ** .6 * (.5 + .5 * np.sin(u * np.pi)); w = np.where(over, ta, tb); lx, ly = t.g(.6, 30, None, 60, 1), t.g(.6, 30, None, 1, 60); l = np.where(over, lx, ly); mid, big = t.u(1.6, 3, 250), t.u(1.9, 1, 14)
    h = w * .55 + t.g(1.9, 1, 14) * 1.6 + l * .05; c = mix([.05, .052, .036], [.15, .148, .1], .55 * w + .25 * mid + .2 * big) * (1 + .09 * l)[..., None]; c = mix(c, [.2, .175, .125], step(t.u(1.7, 2, 200), .75, 1) * .4); return h, c, np.clip(.9 - .06 * w, 0, 1), 0


SURF = {  # name: (function, width in metres, what it is for)
    "Slate": (slate, 1.6, "Dark split stone without joints; put it on real blocks"), "Slate_Cladding": (slate_cladding, 2.4, "Stone facing with pale joints, for walls further away"),
    "Concrete_Cast": (concrete_cast, 3.0, "Formwork wall with seams and tie holes"), "Concrete_Worn": (concrete_worn, 3.0, "Cracked, broken floor or wall"), "Asphalt": (asphalt, 2.0, "Road"),
    "Brick_Red": (brick, 2.25, "Running bond, 225 x 75 mm"), "Pavers": (pavers, 2.4, "Granite paving, 400 x 300 mm"), "Floor_Tiles": (tiles, 2.4, "Polished stone tiles, 600 mm"),
    "Steel": (steel, 2.0, "Brushed, scratched, a little rust"), "Metal_Painted": (painted_metal, 2.0, "Chipped paint over steel"),
    "Metal_Rusted": (rusted_metal, 2.0, "Fully rusted"), "Tread_Plate": (tread_plate, 1.2, "Anti-slip floor plate"), "Metal_Corrugated": (corrugated, 2.4, "Painted cladding, 100 mm ribs"),
    "Plaster_Brick": (plaster, 2.25, "Old plaster, brick showing through"), "Canvas": (canvas, .4, "Tarps, bags, tents")}

PATTERN = {"Slate_Cladding", "Concrete_Cast", "Brick_Red", "Pavers", "Floor_Tiles", "Tread_Plate", "Metal_Corrugated", "Plaster_Brick"}      # must line up from piece to piece, so never shift them per part


def make(name, out, n):
    fn, size, use = SURF[name]; t = Tile(n, size, zlib.crc32(name.encode())); h, col, ro, me = fn(t); h = np.asarray(h, F); full = lambda a: np.broadcast_to(np.asarray(a, F), h.shape)
    lo, hi = np.quantile(h[::2, ::2], (.0005, .9995)); h = np.clip(h, lo, hi)
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * t.px), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * t.px); lim = 2.2; m = np.hypot(dx, dy); q = lim * np.tanh(m / lim) / np.maximum(m, 1e-6); dx, dy = dx * q, dy * q; l = np.sqrt(dx * dx + dy * dy + 1)
    nrm = np.dstack([-dx / l, -dy / l, 1 / l]) * .5 + .5                                                                                # rows run down, so -dy is DirectX
    ao = np.ones(h.shape, F)
    for mm in (3 * t.px, 10 * t.px, 34 * t.px, 100 * t.px):                                                                           # hollows, seen at four sizes
        ao *= 1 - np.clip((t.blur(h, mm) - h) / mm * .55, 0, .5)
    col = np.clip(col * (.72 + .28 * ao[..., None]), .008, .9); s = np.where(col <= .0031308, col * 12.92, 1.055 * np.power(col, 1 / 2.4) - .055)
    save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{out}/T_{name}_{k}.png", compress_level=6)
    save(s, "D"); save(nrm, "N"); save(np.dstack([ao, np.clip(full(ro), .04, 1), full(me)]), "ORM"); save((h - lo) / (hi - lo), "H")
    return name, {"use": use, "size_m": size, "height_mm": round(float(hi - lo), 1), "mean_linear": [round(float(x), 3) for x in col.mean((0, 1))], "metal": bool(np.mean(full(me)) > .5), "rough": [round(float(full(ro).mean()), 3), round(float(full(ro).std()), 3)], "pattern": name in PATTERN}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--size", type=int, default=2048); p.add_argument("--only"); p.add_argument("--jobs", type=int, default=5); p.add_argument("--list", action="store_true"); a = p.parse_args()
    if a.list: print("\n".join(f"{k:18}{v[1]} m  {v[2]}" for k, v in SURF.items())); sys.exit()
    names = a.only.split(",") if a.only else list(SURF); os.makedirs(a.out, exist_ok=True); j = os.path.join(a.out, "surfaces.json"); info = json.load(open(j)) if os.path.exists(j) else {}
    with ProcessPoolExecutor(min(a.jobs, len(names))) as ex:
        for k, v in ex.map(make, names, [a.out] * len(names), [a.size] * len(names)): info[k] = v; print(k, v["height_mm"], v["mean_linear"], flush=True)
    json.dump(info, open(j, "w"), indent=1)
