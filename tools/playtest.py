"""Scripted solo run in the real game: an engineer plays through the objectives.

The client joins a listen server started with devmap, moves with setviewpos and
uses its real tools (dynamite, pliers, touching the flag and the tapes). The log
is checked for the announcements that the map script must produce, in order.
Usage: playtest.py [allies|defence]"""
import re
import sys

from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L

Z = L.Z
FPS = 60
SCALE = 2           # game time runs twice as fast
run = sys.argv[1] if len(sys.argv) > 1 else "allies"


def lb(x, y, lv, dz=66):
    return L.BX + x, L.BY + y, Z[lv] + dz


out = []
cmd = lambda *c: out.extend(c)
sleep = lambda s: out.append(f"wait {max(1, int(s * FPS / SCALE))}")


def go(p, yaw, pitch=0):
    for _ in range(3):
        cmd(f"setviewpos {p[0]} {p[1]} {p[2]} {pitch} {yaw} 0 1", "wait 3")
    sleep(0.4)


def dynamite(p, yaw):
    """Plant one charge and arm it, searching the floor in front with the pliers."""
    go(p, yaw, 50)
    cmd("weaponbank 6"); sleep(1.2)
    cmd("+attack"); sleep(0.4); cmd("-attack"); sleep(2)
    cmd("weaponbank 5"); sleep(1.2)
    cmd("+attack")
    for dy, pitch in ((-15, 45), (-30, 45)):  # longer would defuse it again
        cmd(f"setviewpos {p[0]} {p[1]} {p[2]} {pitch} {yaw + dy} 0 1"); sleep(3)
    cmd("-attack")


def walk(p, yaw, secs=1.5):
    go(p, yaw)
    cmd("+forward"); sleep(secs); cmd("-forward")


def build(p, yaw, secs, pitch=20):
    go(p, yaw, pitch)
    cmd("weaponbank 5"); sleep(1.2)
    cmd("+attack"); sleep(secs); cmd("-attack")


def join(team):
    """Join as engineer and wait for the next spawn wave."""
    cmd(f"team {team} 2 {8 if team == 'b' else 3}"); sleep(1)
    sleep(12 if team == "b" else 7)  # Axis wave shortened by g_userAxisRespawnTime
    cmd("god")


cmd("wait 90", "g_engineerChargeTime 1500", "g_soldierChargeTime 1500", f"timescale {SCALE}", "cg_drawGun 1", "cg_thirdperson 0")
# The server appends its warmup restart behind this script, so do it here.
sleep(3); cmd("map_restart 0"); sleep(3)
shot = lambda n: cmd(f"screenshotJPEG play_{run}_{n}", "wait 3")
if run == "allies":
    expect = ["Main Gate has been destroyed", "Mantrap is open", "captured the NOC", "Tape Vault door", "Uplink established", "Power Distribution has been destroyed",
              "30 seconds remaining", "5 seconds remaining", "Transmission complete"]
    join("b")
    shot("spawn")
    dynamite((-40, -1225, 66), 90); shot("gate"); go((-40, -1700, 40), 90)
    sleep(27)
    shot("gate_open")
    build((*lb(1100, 1052, 0),), 180, 16); shot("reader")
    go(lb(1000, 1300, 1), 180); walk(lb(930, 1440, 1), 90); sleep(2.5); shot("noc")
    dynamite(lb(712, 262, -1), 90); shot("power")
    sleep(3)
    go(lb(1080, 1700, -1), 90); shot("vault"); walk(lb(1080, 1800, -1), 90); cmd("viewpos"); sleep(1); shot("tapes")
    go(lb(704, 1060, 3), 270, 5); shot("terminal"); go(lb(704, 950, 3), 270); sleep(2); shot("uplink")
    sleep(66)
    shot("end")
else:
    # Axis destroys the terminal during the transmission, an allied engineer rebuilds it.
    expect = ["Drainage Culvert has been cleared", "Rear Fence has been breached", "Uplink established", "Uplink Terminal has been destroyed", "Uplink Terminal has been rebuilt",
              "Uplink established", "Command Post constructed"]
    join("b")
    build((-1960, 64, 66), 0, 14); shot("culvert")
    dynamite((256, 2115, 66), 270); go((256, 2400, 60), 270); sleep(27)
    go(lb(1080, 1700, -1), 90); walk(lb(1080, 1800, -1), 90); cmd("viewpos"); sleep(1)
    go(lb(704, 950, 3), 270); sleep(2)
    join("r")
    dynamite(lb(704, 985, 3), 270); go(lb(704, 1400, 3), 270)
    join("b"); sleep(14); shot("terminal_down")
    build(lb(704, 944, 3), 270, 16); shot("terminal_up")
    build(lb(150, 660, 0), 180, 14); shot("cp")
    sleep(2)
cmd("quit")
stage_assets()
H = home(f"play_{run}")
cfg = H / "legacy" / "wfplay.cfg"
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text("\n".join(out) + "\n")
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "960",
                      "+set", "r_customheight", "540", "+set", "s_initsound", "0", "+set", "com_maxfps", str(FPS), "+set", "g_gametype", "2",
                      "+set", "net_port", "2797" + ("1" if run == "allies" else "2"), "+set", "g_doWarmup", "0", "+set", "g_userAxisRespawnTime", "5", "+set", "g_warmup", "5", "+set", "developer", "1", "+set", "cg_autoactivate", "1",
                      "+devmap", MAPNAME, "+exec", "wfplay.cfg"], H, f"play_{run}.log", timeout=200)
d = BUILD / "screenshots" / "play"
d.mkdir(parents=True, exist_ok=True)
for p in (H / "legacy" / "screenshots").glob(f"play_{run}_*.jpg"):
    shutil.copy2(p, d / p.name)
pos, ok = 0, True
for e in expect:
    i = log.find(e, pos)
    print(f"  {'ok     ' if i >= 0 else 'MISSING'} {e}")
    if i < 0:
        ok = False
    else:
        pos = i + 1
for l in list(dict.fromkeys(l for l in log.splitlines() if re.search(r"G_Script|script error|ERROR: (?!Can't find)", l)))[:10]:
    print("   ", l[:200])
print("playtest", run, "PASSED" if ok else "FAILED", "| exit", rc)
sys.exit(0 if ok else 1)
