"""Compass (a) and big map (b) on every floor and on a hill, limbo menu of both teams, in the packed map. Usage: mapcheck.py"""
import sys

from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L

H = BUILD / "home" / "packed_floors"
for d in ("legacy", "etmain"):
    (H / d).mkdir(parents=True, exist_ok=True)
for p in (H / "etmain").glob("*.pk3"):
    p.unlink()
shutil.copy2(ROOT / "dist" / f"{MAPNAME}_{L.VERSION}.pk3", H / "etmain")
sx, sy = L.SPAWN["NE"]
spots = [(f"floor{k}" + ("x" if (k, x) == (-1, 760) else ""), L.BX + x, L.BY + y, L.Z[k] + 64) for k, x, y in ((-2, 700, 700), (-1, 1000, 1000), (-1, 760, 450), (0, 700, 1060), (1, 700, 1180), (2, 1200, 1000), (3, 1100, 1300))] + [("sewer", -1650, 40, -90), ("brook", -2040, 300, -40), ("hill", round(sx), round(sy), 480)]
go = lambda x, y, z: [f"setviewpos {x} {y} {z} 0 0 0 1", "wait 3"] * 3 + ["wait 150"]
out = ["wait 200", "map_restart 0", "wait 200", "screenshotJPEG map_limbo_join1", "openlimbomenu", "wait 90", "screenshotJPEG map_limbo_join2", "team r 1 8", "wait 60", "screenshotJPEG map_limbo_join3", "openlimbomenu", "wait 720", "god", "noclip"]
for name, x, y, z in spots:
    out += go(x, y, z) + [f"screenshotJPEG map_{name}_a", "wait 5", "+mapexpand", "wait 60", f"screenshotJPEG map_{name}_b", "wait 5", "-mapexpand", "wait 10"]
# limbo menu; the game picks the floor when the menu opens. "openlimbomenu" opens and closes it.
limbo = lambda name: ["openlimbomenu", "wait 90", f"screenshotJPEG map_limbo_{name}", "wait 10", "openlimbomenu", "wait 30"]
out += go(*spots[0][1:]) + limbo("axis_base") + go(*spots[2][1:]) + limbo("axis_ground")
out += ["team b 2 8", "wait 780"] + go(*spots[-1][1:]) + limbo("allies_hill")
(H / "legacy" / "floor.cfg").write_text(lower_cfg("\n".join(out + ["quit"]) + "\n"))
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "1280", "+set", "r_customheight", "720", "+set", "s_initsound", "0",
                      "+set", "com_maxfps", "60", "+set", "g_gametype", "2", "+set", "net_port", "27974", "+set", "g_doWarmup", "0", "+set", "g_warmup", "5", "+devmap", MAPNAME, "+exec", "floor.cfg"], H, "floors.log", timeout=150)
d = BUILD / "screenshots" / "floors"
d.mkdir(parents=True, exist_ok=True)
for p in d.glob("*.jpg"):
    p.unlink()
for p in (H / "legacy" / "screenshots").glob("map_*.jpg"):
    shutil.move(p, d / p.name)
print("exit", rc, len(list(d.glob("*.jpg"))), "pictures")
