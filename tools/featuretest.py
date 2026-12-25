"""Checks in the real game that players can mount every machine gun and that the
tower ladder works from the inside only. Usage: featuretest.py"""
import math
import re
import sys

from common import *

sys.path.insert(0, str(ROOT / "tools"))
from navcheck import L, parse

guns = [k for k, _ in parse(ROOT / "src/maps/wf_falkenstein.map") if k["classname"] == "misc_mg42"]
out = ["wait 60", "team r 2 1", "wait 300", "map_restart 0", "wait 200", "god", "cg_draw2D 0"]
want = []


def go(x, y, z, yaw, pitch=0):
    for _ in range(3):
        out.extend([f"setviewpos {round(x)} {round(y)} {round(z)} {pitch} {yaw} 0 1", "wait 4"])
    out.append("wait 20")


for i, k in enumerate(guns):
    x, y, z = map(float, k["origin"].split())
    yaw = int(float(k.get("angle", 0)))
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    go(x - 46 * c - 10 * s, y - 46 * s + 10 * c, z + 38, yaw, 20)
    out += ["+activate", "wait 5", "-activate", "wait 30", "viewpos", "wait 5", f"screenshotJPEG mg_{i}", "wait 5", "+attack", "wait 20", "-attack", "+activate", "wait 5", "-activate", "wait 30"]
    want.append(("gun", x - 36 * c, y - 36 * s, z))
tx, ty = L.TOWER
for name, x, yaw in (("outside", tx - 150, 0), ("inside", tx - 60, 180)):
    go(x, ty, 66, yaw, -40)
    out.append("+forward")
    # several samples: a player who climbs keeps running once he is up
    for _ in range(12):
        out += ["wait 15", "viewpos"]
    out += [f"screenshotJPEG ladder_{name}", "wait 5", "-forward", "wait 30"]
    want.append((name, x, ty, 0))
stage_assets()
H = home("feature")
(H / "legacy").mkdir(parents=True, exist_ok=True)
(H / "legacy" / "wffeat.cfg").write_text("\n".join(out + ["quit"]) + "\n")
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "960", "+set", "r_customheight", "540",
                      "+set", "s_initsound", "0", "+set", "com_maxfps", "60", "+set", "g_gametype", "2", "+set", "net_port", "27978", "+set", "g_doWarmup", "0", "+set", "g_warmup", "5",
                      "+devmap", MAPNAME, "+exec", "wffeat.cfg"], H, "feature.log", timeout=150)
d = BUILD / "screenshots" / "feature"
d.mkdir(parents=True, exist_ok=True)
for p in (H / "legacy" / "screenshots").glob("*.jpg"):
    shutil.copy2(p, d / p.name)
got = [tuple(map(float, q)) for q in re.findall(r"\((-?\d+) (-?\d+) (-?\d+)\) :", log)]
ok = len(got) == len(guns) + 24
print("positions read:", len(got))
for w, g in zip(want, got[:len(guns)] + [got[len(guns):-12], got[-12:]]):
    if w[0] == "gun":                          # the engine clamps the player 36 behind the gun, the view sits 4 further in front
        good = math.hypot(g[0] - w[1], g[1] - w[2]) < 6
    else:
        top = max(q[2] for q in g)
        good = top > 300 if w[0] == "inside" else top < 100
    ok &= good
    print("  ", "ok   " if good else "WRONG", w[0], [round(v) for v in w[1:]], "-> player at", g)
print("featuretest", "PASSED" if ok else "FAILED", "| exit", rc)
sys.exit(0 if ok else 1)
