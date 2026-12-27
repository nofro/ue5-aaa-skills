#!/usr/bin/env python3
"""Compare two UE 5.9 -AgentPerf captures (<Project>/Saved/Agent/*.perf.json).

  python compare_perf.py before.perf.json after.perf.json --budget 8.3

Reports the change per thread, what limits the frame, whether the budget is met, and
anything that makes the comparison unfair (different resolution, scalability, VSync...).
"""
import argparse
import json
import sys

KEYS = ("frame_ms", "game_ms", "render_ms", "gpu_ms")


def load(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def flat(d, prefix=""):
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            out.update(flat(v, prefix + k + "."))
        else:
            out[prefix + k] = v
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--budget", type=float, help="frame budget in ms (16.7=60, 11.1=90, 8.3=120, 5.6=180 FPS)")
    a = ap.parse_args()
    b, c = load(a.before), load(a.after)

    warn = []
    ignore = {"name", "png"}
    fb, fc = flat(b.get("context")), flat(c.get("context"))
    for k in sorted(set(fb) | set(fc)):
        if k not in ignore and fb.get(k) != fc.get(k):
            warn.append(f"{k}: {fb.get(k)} -> {fc.get(k)}")
    if str(fc.get("cvars.r.VSync", "0")) not in ("0", ""):
        warn.append("VSync is on: frame time is capped by the display")
    if min(b.get("frames", 0), c.get("frames", 0)) < 300:
        warn.append("fewer than 300 frames: treat p99 as noise")

    print(f"{'':10}{'before p50':>11}{'after p50':>11}{'change':>9}{'before p99':>12}{'after p99':>11}")
    for k in KEYS:
        x, y = b.get(k), c.get(k)
        if not x or not y:
            print(f"{k:10}  no data")
            continue
        pct = (y["p50"] - x["p50"]) / x["p50"] * 100 if x["p50"] else 0
        print(f"{k:10}{x['p50']:11.2f}{y['p50']:11.2f}{pct:8.1f}%{x['p99']:12.2f}{y['p99']:11.2f}")

    threads = {k: c[k]["p50"] for k in KEYS[1:] if c.get(k)}
    if threads:
        top = max(threads, key=threads.get)
        # The render thread's time includes waiting for the GPU, so the two are often close.
        if top == "render_ms" and threads.get("gpu_ms", 0) >= 0.85 * threads[top]:
            print("\nlimited by: probably the GPU (the render thread also counts time spent waiting for it)")
        else:
            print("\nlimited by:", top.replace("_ms", ""))
    for tag, d in (("before", b), ("after", c)):
        f = d.get("frame_ms") or {}
        if f.get("avg") and f.get("p50") and f["avg"] > 1.25 * f["p50"]:
            print(f"{tag}: frames arrive in bursts (average {f['avg']:.2f} ms, p50 {f['p50']:.2f} ms); trust the average, or cap t.MaxFPS and check p99")
    if a.budget and c.get("frame_ms"):
        f = c["frame_ms"]
        for p in ("p50", "p95", "p99"):
            print(f"{p}: {f[p]:.2f} ms {'within' if f[p] <= a.budget else 'OVER'} {a.budget} ms")
    if warn:
        print("\nNot a like-for-like comparison unless these were the intended change:")
        for w in warn:
            print(" -", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
