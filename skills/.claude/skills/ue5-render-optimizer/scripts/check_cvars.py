#!/usr/bin/env python3
"""Check that console variables really exist in an installed Unreal Engine.

Unreal silently accepts unknown r.* lines in .ini files, so an invented or renamed
CVar looks applied while doing nothing. Run this before writing CVars anywhere.

  python check_cvars.py --engine "C:/Path/UE_5.9" r.Lumen.Reflections.Allow r.Foo
  python check_cvars.py --engine "C:/Path/UE_5.9" --file Config/DefaultEngine.ini
  python check_cvars.py --engine ... --plugins "MyProject/Plugins" r.NGX.DLSS.Enable

Prints JSON. Exit 0 = all found, 1 = some missing, 2 = bad usage.
"import-only" third-party plugins that ship without source cannot be verified this
way; confirm those in the editor console by typing the name with a trailing "?".
"""
import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

NAME = re.compile(r"^(?:r|sg|t|fx|foliage|grass|Slate|p|au|wp|Agent|D3D12|n)\.[A-Za-z0-9_.]+$")
INI_LINE = re.compile(r"^\s*[+]?((?:r|sg|t|fx|foliage|grass|p|au|wp|D3D12)\.[A-Za-z0-9_.]+)\s*=")
# sg.* groups are built from names in Scalability.cpp, usually as string literals.
QUOTED = re.compile(r'"((?:r|sg|t|fx|foliage|grass|Slate|p|au|wp|Agent|D3D12|n)\.[A-Za-z0-9_.]+)"')
DEPRECATED = re.compile(
    r'FAutoConsoleVariableDeprecated\s+\w+\s*\(\s*TEXT\("([^"]+)"\)\s*,\s*TEXT\("([^"]+)"\)')
SKIP = {"Intermediate", "Binaries", "ThirdParty", "Content", "Tests", "Saved"}


def source_files(roots):
    for root in roots:
        for path, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP]
            for f in files:
                if f.endswith((".cpp", ".h", ".inl")):
                    yield os.path.join(path, f)


def scan(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
    except OSError:
        return set(), {}
    if '"' not in text:
        return set(), {}
    return set(QUOTED.findall(text)), dict(DEPRECATED.findall(text))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cvars", nargs="*")
    ap.add_argument("--engine", required=True, help="folder that contains Engine/")
    ap.add_argument("--file", action="append", default=[], help=".ini file to check")
    ap.add_argument("--plugins", action="append", default=[], help="extra source folder to search")
    a = ap.parse_args()

    wanted = {}
    for c in a.cvars:
        if not NAME.match(c):
            print(f"not a console variable name: {c}", file=sys.stderr)
            return 2
        wanted.setdefault(c, "argument")
    for f in a.file:
        with open(f, encoding="utf-8-sig", errors="ignore") as fh:
            for n, line in enumerate(fh, 1):
                m = INI_LINE.match(line)
                if m:
                    wanted.setdefault(m.group(1), f"{f}:{n}")
    if not wanted:
        print("nothing to check", file=sys.stderr)
        return 2

    eng = os.path.join(a.engine, "Engine")
    roots = [os.path.join(eng, "Source", "Runtime"), os.path.join(eng, "Plugins")] + a.plugins
    if not os.path.isdir(roots[0]):
        print(f"no engine source under {roots[0]}", file=sys.stderr)
        return 2

    found, moved = set(), {}
    with ThreadPoolExecutor(8) as pool:
        for names, dep in pool.map(scan, source_files(roots), chunksize=64):
            found |= names
            moved.update(dep)

    lower = {n.lower(): n for n in found}  # CVar lookup is case-insensitive
    lower_moved = {k.lower(): v for k, v in moved.items()}
    out = {"ok": [], "renamed": {}, "missing": {}}
    for name, where in sorted(wanted.items()):
        if name.lower() in lower_moved:
            out["renamed"][name] = {"use": lower_moved[name.lower()], "from": where}
        elif name.lower() in lower:
            out["ok"].append(name)
        else:
            out["missing"][name] = where
    print(json.dumps(out, indent=2))
    return 1 if out["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
