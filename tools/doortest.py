"""Open every swing door in the game and photograph it with its coordinates.
Usage: doortest.py [wc] -> build/screenshots/doors/ (wc: washroom doors, taps and flushes only)"""
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "generators"))
from common import *
import layout as L

FPS = 60
out = []
# name, x, y (building coordinates of the player), yaw towards the door
SPOTS = [("lobby_n", 1223, L.BAND[1] - 62, 90), ("lobby_n_back", 1223, L.BAND[1] + 78, 270),
         ("lobby_s", 1223, L.BAND[0] + 62, 270), ("lobby_s_back", 1223, L.BAND[0] - 78, 90),
         ("hall", L.HALL_X + 78, 1052, 180), ("hall_back", L.HALL_X - 62, 1052, 0),
         ("wing_s", L.WING_X + 78, 660, 180), ("wing_s_back", L.WING_X - 62, 660, 0),
         ("s2", 950, 714, 180), ("s2_back", 810, 714, 0),
         ("n1", L.WING_X + 78, 1340, 180), ("n2", 966, 1318, 180), ("n3", 125, 1470, 90), ("s3", 165, 538, 270)]
SPOTS = [(*s, 0, 0) for s in SPOTS]
if "wc" in sys.argv:       # name, x, y, yaw, level, pitch
    SPOTS = [("wc_men", 330, 1472, 180, 1, 0), ("wc_men_in", 215, 1472, 0, 1, 0), ("wc_women", 330, 1182, 180, 1, 0), ("wc_author", 150, 1748, 180, 1, 10), ("wc_cubicle", 150, 1168, 180, 1, 10),
             ("wc_mirror", 190, 1610, 0, 1, 0), ("wc_tap", 226, 1610, 0, 1, 40), ("wc_flush", 85, 1168, 180, 1, 40), ("wc_urinal", 82, 1452, 180, 1, 40)]
w = lambda s: out.append(f"wait {max(1, int(s * FPS))}")
out += ["wait 60"]
w(3); out.append("map_restart 0"); w(3)
out.append("team b 2 8"); w(13)
out += ["god", "set con_drawnotify 1", "set con_notifytime 3"]
for name, x, y, yaw, lvl, pitch in SPOTS:
    for _ in range(2):
        out += [f"setviewpos {round(L.BX + x)} {round(L.BY + y)} {L.Z[lvl] + 66} {pitch} {yaw + (0 if lvl else 14)} 0 1", "wait 3"]
    w(0.4)
    out.append("+activate"); w(0.15); out.append("-activate"); w(1.1)
    out += ["viewpos", "wait 10", f"screenshotJPEG doors_{name}"]; w(3.2)
out.append("quit")
stage_assets()
H = home("doors")
cfg = H / "legacy" / "wfdoors.cfg"
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(lower_cfg("\n".join(out) + "\n"))
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "960",
                      "+set", "r_customheight", "540", "+set", "s_initsound", "0", "+set", "com_maxfps", str(FPS), "+set", "g_gametype", "2",
                      "+set", "net_port", "27973", "+set", "g_doWarmup", "0", "+set", "g_warmup", "5", "+set", "cg_autoactivate", "1",
                      "+devmap", MAPNAME, "+exec", "wfdoors.cfg"], H, "doors.log", timeout=180)
d = BUILD / "screenshots" / "doors"
d.mkdir(parents=True, exist_ok=True)
n = [shutil.copy2(p, d / p.name) for p in (H / "legacy" / "screenshots").glob("doors_*.jpg")]
print(len(n), "of", len(SPOTS), "pictures | exit", rc)
