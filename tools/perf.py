"""Drawing load per camera (r_speeds). Usage: perf.py [map] [--only regex] [--save name] [--cmp name]"""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor

from common import *

ap = argparse.ArgumentParser()
ap.add_argument("map", nargs="?", default=MAPNAME)
ap.add_argument("--only", default=".")
ap.add_argument("--save")
ap.add_argument("--cmp")
a = ap.parse_args()
cams = [c for c in json.loads((ROOT / "tools" / "cameras.json").read_text())[a.map] if re.search(a.only, c["name"]) and not c["name"].startswith("top")]
stage_assets()


def run(job):
    i, part = job
    lines = ["wait 60", "team s", "wait 25", "cg_draw2D 0", "cg_drawGun 0", "cg_fov 100", "cg_atmosphericEffects 0"]
    for c in part:
        x, y, z, p, yaw = c["view"]
        lines += [f"setviewpos {x} {y} {z} {p} {yaw} 0 1", "wait 3"] * 3 + [f"set wfmark PERF_{c['name']}", "wfmark", "r_speeds 1", "wait 6", "r_speeds 0", "wait 1", "set wfmark PERF_END", "wfmark"]
    H = home(f"client{i}")
    cfg = H / "legacy" / "wfperf.cfg"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(lower_cfg("\n".join(lines + ["quit"]) + "\n"))
    rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "1280", "+set", "r_customheight", "720",
                          "+set", "s_initsound", "0", "+set", "com_maxfps", "60", "+set", "g_gametype", "2", "+set", "net_port", str(27960 + i),
                          "+devmap", a.map, "+exec", "wfperf.cfg"], H, f"{a.map}_perf{i}.log", timeout=110)
    return log


with ThreadPoolExecutor(3) as ex:
    logs = list(ex.map(run, [(i, cams[i::3]) for i in range(3)]))
res, name = {}, None
for l in "\n".join(logs).splitlines():
    if "PERF_END" in l:
        name = None
    elif q := re.search(r"PERF_(\w+)", l):
        name = q.group(1)
    elif name and (q := re.search(r"(\d+)/(\d+) shaders/surfs (\d+) leafs (\d+) verts (\d+)/(\d+) tris", l)):
        v = [int(k) for k in q.groups()]
        res[name] = {"surfs": v[1], "leafs": v[2], "tris": v[4]}
old = json.loads((BUILD / "perf" / f"{a.cmp}.json").read_text()) if a.cmp else {}
if a.save:
    (BUILD / "perf").mkdir(exist_ok=True)
    (BUILD / "perf" / f"{a.save}.json").write_text(json.dumps(res))
print(f"{len(res)}/{len(cams)} measured, mean tris {sum(r['tris'] for r in res.values()) // max(1, len(res))}")
for n, r in sorted(res.items(), key=lambda q: -q[1]["tris"])[:14]:
    print(f"  {n:22s} {r['tris']:7d} tris {r['surfs']:5d} surfs {r['leafs']:5d} leafs", f"  before {old[n]['tris']}" if n in old else "")
common = [n for n in res if n in old]
if common:
    print(f"same {len(common)} cameras: {sum(old[n]['tris'] for n in common) // len(common)} -> {sum(res[n]['tris'] for n in common) // len(common)} tris on average")
