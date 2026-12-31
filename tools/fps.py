"""Real frame rate per camera, and what it is without single parts. Usage: fps.py [--only regex] [--save name] [--cmp name] [--parts]
Time between two screenshots with a fixed number of frames in between; the computer has to be idle."""
import argparse
import json
import re

from common import *

ap = argparse.ArgumentParser()
ap.add_argument("--only", default="^(out_se_spawn|out_ne_junction|out_north_road|out_gate|yard_east|yard_dish|yard_north|tower_top|out_nw_spawn)$")
ap.add_argument("--save")
ap.add_argument("--cmp")
ap.add_argument("--parts", action="store_true")
ap.add_argument("--frames", type=int, default=200)
a = ap.parse_args()
cams = [c for c in json.loads((ROOT / "tools" / "cameras.json").read_text())[MAPNAME] if re.search(a.only, c["name"])]
PARTS = {"all": ""}
if a.parts:
    PARTS |= {"no entities": "r_drawentities 0", "no world": "r_drawworld 0", "no rain": "cg_atmosphericEffects 0", "no far half": "r_zfar 3000"}
OFF = "r_drawentities 1; r_drawworld 1; cg_atmosphericEffects 1; r_zfar 0"
H = home("fps")
shots = H / "legacy" / "screenshots"
for f in shots.glob("fps_*") if shots.exists() else ():
    f.unlink()
lines = ["wait 100", "team s", "wait 50", "cg_draw2D 0", "cg_fov 90"]
for k, c in enumerate(cams):
    x, y, z, p, yaw = c["view"]
    lines += [f"setviewpos {x} {y} {z} {p} {yaw} 0 1", "wait 5"] * 3 + (["wait 1500"] if k == 0 else [])     # the first seconds after the start are slow
    for i, cmd in enumerate(PARTS.values()):
        lines += [OFF, cmd or "wait 1", "wait 20", f"screenshotJPEG fps_{c['name']}_{i}a", f"wait {a.frames}", f"screenshotJPEG fps_{c['name']}_{i}b", "wait 2"]
cfg = H / "legacy" / "wffps.cfg"
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(lower_cfg("\n".join(lines + ["quit"]) + "\n"))
S = lambda **k: [q for n, v in k.items() for q in ("+set", n, str(v))]
run_client([ETDIR / "etl.exe", *engine_args(H), *S(r_fullscreen=0, r_mode=-1, r_customwidth=1600, r_customheight=900, r_swapInterval=0, s_initsound=0, com_maxfps=500, com_maxfpsUnfocused=500, com_maxfpsMinimized=500, cg_drawGun=0,
            sv_cheats=1, g_gametype=2, net_port=27990), "+devmap", MAPNAME, "+exec", "wffps.cfg"], H, f"{MAPNAME}_fps.log", timeout=170)
res = {}
for c in cams:
    for i, n in enumerate(PARTS):
        f = [shots / f"fps_{c['name']}_{i}{k}.jpg" for k in "ab"]
        if all(q.exists() for q in f):
            res.setdefault(c["name"], {})[n] = round(a.frames / (f[1].stat().st_mtime - f[0].stat().st_mtime))
old = json.loads((BUILD / "perf" / f"fps_{a.cmp}.json").read_text()) if a.cmp else {}
if a.save:
    (BUILD / "perf" / f"fps_{a.save}.json").write_text(json.dumps(res))
print(f"{len(res)}/{len(cams)} cameras")
for n, r in res.items():
    print(f"  {n:18s}", "  ".join(f"{k} {v}" for k, v in r.items()), f"  before {old[n]['all']}" if n in old else "")
