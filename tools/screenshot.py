"""Take in-game screenshots from the positions in cameras.json.
Usage: screenshot.py [map] [--out M1] [--only regex] [--extra "cmd; cmd"]"""
import argparse
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor

from common import *

ap = argparse.ArgumentParser()
ap.add_argument("map", nargs="?", default=MAPNAME)
ap.add_argument("--out", default="work")
ap.add_argument("--only", default=".")
ap.add_argument("--extra", default="")
ap.add_argument("--fov", default="100")
ap.add_argument("--size", default="1280x720")
ap.add_argument("--jobs", type=int, default=3)
ap.add_argument("--cams", help="another file with a list of cameras")
ap.add_argument("--2d", dest="hud", action="store_true")
a = ap.parse_args()
allcams = json.loads(open(a.cams).read()) if a.cams else json.loads((ROOT / "tools" / "cameras.json").read_text())[a.map]
cams = [c for c in allcams if re.search(a.only, c["name"])]
stage_assets()
w, h = a.size.split("x")
out = BUILD / "screenshots" / a.out
out.mkdir(parents=True, exist_ok=True)


def shoot(job):
    """One client takes every n-th picture; each client has its own homepath."""
    idx, part = job
    lines = ["wait 120", "team s", "wait 60", f"cg_draw2D {int(a.hud)}", "cg_drawGun 0", f"cg_fov {a.fov}", "r_gamma 1.0", "cg_atmosphericEffects 1"]
    lines += [c.strip() for c in a.extra.split(";") if c.strip()]
    for c in part:
        x, y, z, pitch, yaw = c["view"]
        lines += [f"cg_fov {c.get('fov', a.fov)}"]
        # Repeating the command cancels the push that follows a teleport.
        for _ in range(4):
            lines += [f"setviewpos {x} {y} {z} {pitch} {yaw} 0 1", "wait 9"]
        lines += [f"wait {2 * c.get('pause', 1) + 2}", f"screenshotJPEG {c['name']}", "wait 6"]
    H = home(f"client{idx}")
    cfg = H / "legacy" / "wfshots.cfg"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(lower_cfg("\n".join(lines + ["quit"]) + "\n"))
    shots = H / "legacy" / "screenshots"
    for c in part:
        (shots / f"{c['name']}.jpg").unlink(missing_ok=True)
    rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1",
                          "+set", "r_customwidth", w, "+set", "r_customheight", h, "+set", "s_initsound", "0",
                          "+set", "r_picmip", "0", "+set", "com_maxfps", "60", "+set", "g_gametype", "2",
                          "+set", "net_port", str(27960 + idx), "+set", "r_ext_texture_filter_anisotropic", "1", "+set", "r_lodbias", "-2",
                          "+devmap", a.map, "+exec", "wfshots.cfg"], H, f"{a.map}_client{idx}.log", timeout=100)
    done = 0
    for c in part:
        p = shots / f"{c['name']}.jpg"
        if p.exists():
            shutil.copy2(p, out / p.name)
            done += 1
    return done, rc, log


jobs = max(1, min(a.jobs, (len(cams) + 7) // 8))
with ThreadPoolExecutor(jobs) as ex:
    res = list(ex.map(shoot, [(i, cams[i::jobs]) for i in range(jobs)]))
done = sum(r[0] for r in res)
log = "\n".join(r[2] for r in res)
print(f"{done}/{len(cams)} screenshots in {out.relative_to(ROOT)} (exit {[r[1] for r in res]})")
for l in list(dict.fromkeys(l for l in log.splitlines() if re.search(r"couldn't find|could not find|warning|error|missing", l, re.I)))[:15]:
    print("  ", l[:200])
if re.search(r"\*{10,}[^\n]*\n[^\n]*ERROR", log) or done < len(cams) or re.search(r"Couldn't find a spawn point", log):
    raise SystemExit(f"client run FAILED, see build/logs/{a.map}_client*.log")
