"""List everything in the user's Fab library, through the MCP server of an open Unreal editor (UE 5.9).

    python fab_library.py [--port 8000] [--find forest] [--json out.json]

Read only: installs nothing and signs nobody in. Needs the plugins ModelContextProtocol and
ToolsetRegistry in the project, the MCP server running, and the user signed in to Fab once.
Marks: PACK can be added to the open project, PROJECT opens as its own project (migrate from it),
PLUGIN is code for one engine version, "no" can't be installed here (reason with --why).
"""
import argparse, collections, json, sys, time, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8000)
ap.add_argument("--find", default="")
ap.add_argument("--json", default="")
ap.add_argument("--why", action="store_true")
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
sid = None


def post(msg):
    global sid
    head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid:
        head["Mcp-Session-Id"] = sid
    r = urllib.request.urlopen(urllib.request.Request(
        f"http://127.0.0.1:{a.port}/mcp", json.dumps(msg).encode(), head), timeout=110)
    sid = r.headers.get("Mcp-Session-Id") or sid
    t = r.read().decode()
    data = [l[5:] for l in t.splitlines() if l.startswith("data:")]
    return json.loads(data[-1] if data else t) if t.strip() else None


def library(cursor):
    args = {"count": 24, **({"keywords": a.find} if a.find else {}), **({"cursor": cursor} if cursor else {})}
    for _ in range(40):
        r = post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "call_tool", "arguments": {
            "toolset_name": "FabToolset.FabToolset", "tool_name": "SearchFabMyLibrary", "arguments": args}}})
        text = "\n".join(c.get("text", "") for c in r["result"]["content"]) if "result" in r else str(r)
        if "slow task" not in text:      # the editor is still starting or compiling
            break
        time.sleep(2)
    try:
        return json.loads(json.loads(text)["returnValue"])
    except (ValueError, KeyError, TypeError):
        sys.exit("Fab answered: " + text[:400])


try:
    post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "fab_library", "version": "1"}}})
except OSError as e:
    sys.exit(f"No MCP server on port {a.port}: open the project with -ModelContextProtocolStartServer ({e})")
post({"jsonrpc": "2.0", "method": "notifications/initialized"})
items, cursor = [], ""
while True:
    page = library(cursor)
    items += page.get("results", [])
    cursor = page.get("nextCursor")
    if not cursor:
        break
if a.json:
    json.dump(items, open(a.json, "w", encoding="utf8"), indent=1)
kind = {"asset_pack": "PACK", "complete_project": "PROJECT", "code_plugin": "PLUGIN"}
groups = collections.defaultdict(list)
for x in items:
    v = [e[3:] for e in x.get("engineVersions") or []]
    newest = max(v, key=lambda s: tuple(map(int, s.split(".")))) if v else "?"
    k = kind.get(x.get("distributionMethod"), "?")
    line = f"{k:8}{'' if x.get('installable') or k == 'PROJECT' else 'no '}{x['title']} ({x['seller']}, up to {newest}) {x['fabUrl']}"
    if a.why and x.get("notInstallableReason"):
        line += "\n          " + x["notInstallableReason"]
    groups[x["listingType"]].append(line)
print(len(items), "items")
for g, lines in sorted(groups.items()):
    print(f"\n{g} ({len(lines)})")
    print("\n".join(sorted(lines)))
