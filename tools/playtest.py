"""Scripted solo run in the real game: an engineer plays through the objectives.

The client joins a listen server started with devmap, moves with setviewpos and
uses its real tools (dynamite, pliers, touching the flag and the tapes). The log
is checked for the announcements that the map script must produce, in order.
Usage: playtest.py [allies|defence|truck|order|inside|lock|sewer|walk|climb|post]"""
import re
import sys

import math

from common import *
import numpy as np

sys.path.insert(0, str(ROOT / "generators"))
import layout as L

Z = L.Z
PORTS = {"allies": "1", "defence": "2", "truck": "4", "order": "5", "inside": "6", "sewer": "8", "lock": "7", "walk": "9", "climb": "0", "post": "10"}
NAME = sys.argv[1] if len(sys.argv) > 1 else "allies"


def waits_per_second():
    """How many "wait" ticks the client does in a second (60 and 120 have been seen), measured on the map itself."""
    stage_assets()
    h = home(f"play_cal_{NAME}")                       # one of its own, runs may go side by side
    (h / "legacy").mkdir(parents=True, exist_ok=True)
    (h / "legacy" / "wfcal.cfg").write_text("wait 300\nsv_maxclients\nwait 600\nsv_maxclients\nwait 2\nquit\n")
    _, text = run_client([ETDIR / "etl.exe", *engine_args(h), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "960", "+set", "r_customheight", "540",
                          "+set", "s_initsound", "0", "+set", "com_maxfps", "60", "+set", "net_port", str(27980 + int(PORTS[NAME])), "+devmap", MAPNAME, "+exec", "wfcal.cfg"], h, f"play_cal_{NAME}.log", timeout=90)
    a, b = [int(t) for t in re.findall(r'^\s*(\d+) "sv_maxclients" is', text, re.M)][-2:]
    return 600000 / (b - a)


FPS = waits_per_second()
print(f"{FPS:.0f} waits per second")
SCALE = 1           # faster than 1 the waits depend on how busy the computer is
SLOW = 2 if "slow" in sys.argv else 1      # "wait" counts frames: use "slow" when an idle machine runs through them too quickly
run = NAME


def lb(x, y, lv, dz=66):
    return L.BX + x, L.BY + y, Z[lv] + dz


out = []
cmd = lambda *c: out.extend(c)
sleep = lambda s: out.append(f"wait {max(1, int(s * FPS * SLOW / SCALE))}")


def go(p, yaw, pitch=0):
    for _ in range(3):
        cmd(f"setviewpos {p[0]} {p[1]} {p[2]} {pitch} {yaw} 0 1", "wait 3")
    sleep(0.4)


def dynamite(p, yaw, hold=2.4):
    """Plant one charge and arm it, searching the floor in front with the pliers."""
    go(p, yaw, 50)
    cmd("weaponbank 6"); sleep(1.2)
    cmd("+attack"); sleep(0.4); cmd("-attack"); sleep(2)
    cmd("weaponbank 5"); sleep(1.2)
    cmd("+attack")
    for dy, pitch, secs in ((-15, 45, 1.6), (-30, 45, hold)):  # armed after 2 seconds of game time; much longer defuses it again
        cmd(f"setviewpos {p[0]} {p[1]} {p[2]} {pitch} {yaw + dy} 0 1"); sleep(secs)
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
cmd(f"timescale {SCALE}", "wait 5", "timescale")       # the restart can drop it: then every wait is only half as long in game time
shot = lambda n: cmd(f"screenshotJPEG play_{run}_{n}", "wait 3")
if run == "allies":
    expect = ["Main Gate has been destroyed", "Mantrap is open", "captured the Control Room", "stolen the Key Card", "Key Card has opened lock 1", "Destroy the Power Distribution", "Power Distribution has been destroyed", "Tape Vault door is open", "Uplink established",
              "30 seconds remaining", "5 seconds remaining", "Transmission complete"]
    join("b")
    shot("spawn")
    dynamite((-40, -1225, 66), 90); shot("gate"); go((-40, -1700, 40), 90)    # found with the second look only
    sleep(30)
    shot("gate_open")
    build((*lb(1100, 1052, 0),), 180, 16); shot("reader")
    go(lb(1000, 1300, 1), 180); walk(lb(930, 1440, 1), 90); sleep(2.5); shot("noc")
    go(lb(1300, 1960, 1), 200); sleep(2.5); shot("noc_board")
    # the terminal must not take the key card for the tapes
    go(lb(620, 140, 1), 180, 12); shot("keycard"); walk(lb(570, 140, 1), 180); go(lb(704, 1060, 3), 270); walk(lb(704, 1000, 3), 270); sleep(1); shot("card_at_terminal")
    go(lb(1088, 1495, -1), 90); shot("vault_locked"); walk(lb(1088, 1496, -1), 90, 1); sleep(3); shot("lock_1")
    dynamite(lb(712, 262, -1), 90); shot("power"); go(lb(712, 60, -1), 90); sleep(30)
    go(lb(712, 200, -1), 90); shot("power_wreck")
    # both panels of gate B have to be gone: walk through it
    go(lb(1192, 1030, -1), 270); shot("gate_b"); walk(lb(1192, 1030, -1), 270, 1.2); cmd("viewpos"); sleep(1); through = (L.BX + 1192, L.BY + 936)
    go(lb(1088, 1520, -1), 90); shot("vault_open")
    go(lb(1080, 1700, -1), 90); shot("vault"); walk(lb(1080, 1800, -1), 90); cmd("viewpos"); sleep(1); shot("tapes")
    go(lb(700, 1300, 1), 45, 5); sleep(2); shot("noc_locked")
    go(lb(704, 1060, 3), 270, 5); shot("terminal"); go(lb(704, 950, 3), 270); sleep(8); go(lb(704, 1330, 3), 270, -14); shot("beam"); go(lb(704, 950, 3), 270); sleep(2); shot("uplink")
    sleep(88)
    shot("end")
elif run == "order":
    # the other way round: power first, then the key card; pictures of the hints in front of the vault
    expect = ["Power Distribution has been destroyed", "Bring the Key Card from the office", "stolen the Key Card", "Key Card has opened lock 1", "Tape Vault door is open"]
    join("b")
    build((*lb(1100, 1052, 0),), 180, 16)
    door = lb(1088, 1540, -1)
    go(door, 90, -12); sleep(1.5); shot("0_both")
    dynamite(lb(712, 262, -1), 90); go(lb(712, 60, -1), 90); sleep(34)
    go(door, 90, -12); sleep(1.5); shot("1_card"); go(lb(1088, 1490, -1), 90, -28); shot("1_board")
    go(lb(620, 140, 1), 180, 12); walk(lb(570, 140, 1), 180); sleep(1)
    walk(lb(1088, 1496, -1), 90, 1); sleep(8); go(door, 90, -12); sleep(1.5); shot("2_open")
elif run == "lock":
    # the flag changes hands, then the tapes are taken while Axis hold it: the next Allied capture is final, and only one flag is left
    expect = ["captured the Control Room", "Axis have reclaimed the Control Room", "stolen the Master Tapes", "captured the Control Room"]
    once = ["Axis have reclaimed the Control Room"]
    flag = lambda: (go(lb(1000, 1300, 1), 180), walk(lb(930, 1440, 1), 90), sleep(3))
    join("b"); flag(); shot("0_allies")
    join("r"); flag(); go(lb(1000, 1300, 1), 90); shot("1_axis")
    join("b"); go(lb(1080, 1700, -1), 90); walk(lb(1080, 1800, -1), 90); sleep(1)
    flag(); go(lb(1000, 1300, 1), 90); shot("2_final")
    join("r"); flag(); flag(); go(lb(1000, 1300, 1), 90); sleep(1); shot("3_axis_tries")
elif run == "inside":
    # culvert blown from inside the sewer; the truck must not take damage before the finale; the telephone rings
    import truck
    expect = ["Drainage Culvert has been blown open"]
    forbid = ["Truck has been damaged"]
    (x0, y0) = truck.nodes()[0][0]
    join("b")
    go((-1790, 64, -54), 180, 8); shot("culvert_0"); dynamite((-1840, 24, -54), 180); go((-1600, 64, -54), 180); sleep(34)
    go((-1790, 64, -54), 180, 8); shot("culvert_1")
    go((-1165, 1470, 154), 90, 40); cmd("+activate"); sleep(0.5); cmd("-activate"); sleep(1); shot("phone")
    cmd("team r 2 3"); sleep(8); cmd("god")
    dynamite((round(x0 + 100), round(y0 - 80), 66), 180); go((round(x0), -700, 66), 90); sleep(34); shot("truck")
elif run == "post":
    # the command post: started and left alone until it falls apart, built, blown up by the Axis, built again
    expect = ["Command Post constructed", "Command Post has been destroyed", "Command Post constructed"]
    at, look = lb(150, 660, 0), lb(200, 640, 0)
    state = lambda n: (go(look, 180, 8), shot(n))
    join("b"); state("0_crate")
    build(at, 180, 1.2, 14); state("1_started"); sleep(38); state("2_decayed")
    build(at, 180, 9, 14); state("3_built")
    join("r"); dynamite(at, 180); go(lb(700, 1050, 0), 0); sleep(33); state("4_destroyed")
    join("b"); build(at, 180, 9, 14); state("5_rebuilt")
elif run == "climb":
    # up the ladder beside the rain pipe, first while its cover is locked, then with the mantrap open, and down again; then the ladder of the fire escape
    expect = ["Mantrap is open"]
    foot, up = lb(1328, 2048 + 40, 0), -60

    def climb(name, p, yaw, secs):
        go(p, yaw, up); shot(f"{name}_0"); cmd("viewpos", "+forward")
        for i in range(1, secs + 1):
            sleep(1); cmd("viewpos"); shot(f"{name}_{i}")
        cmd("-forward")
    join("b")
    climb("closed", foot, 270, 3)
    build((*lb(1100, 1052, 0),), 180, 16)
    sleep(2)
    climb("open", foot, 270, 10)
    go((foot[0], foot[1] - 80, Z[3] + 110), 90, 60); shot("down_0"); cmd("+forward"); sleep(1.2); cmd("viewpos"); shot("down_1"); sleep(2); cmd("viewpos"); shot("down_2"); cmd("-forward")
    climb("fire", lb(-50, 968, 1), 0, 6)
elif run == "walk":
    # a real player walks through both blown grates, also off the middle, and a spectator flies up to the lid
    import sewer
    expect = ["Sewer Grate has been blown open", "Drainage Culvert has been blown open"]
    walks = []

    def through_at(name, x, y, z, yaw, secs=1.3):
        go((x, y, z), yaw); cmd("+forward"); sleep(secs); cmd("-forward", "viewpos"); sleep(.3)
        walks.append((name, x, 1 if yaw == 0 else -1))

    join("b")
    gx, gy, gz = sewer.END - 28, sewer.YM, sewer.F + 66
    cx, cy = sewer.MOUTH_X + 32, 64
    dynamite((gx - 60, gy, gz), 0); go((sewer.XM, -100, gz), 270); sleep(34)
    for d in (0, -12, 12, -24, 24):
        through_at(f"sewer grate {d:+d} to the hall", gx - 100, gy + d, gz, 0)
        through_at(f"sewer grate {d:+d} back", gx + 110, gy + d, gz, 180)
    shot("grate")
    dynamite((cx + 64, cy - 40, gz), 180); go((sewer.XM, -100, gz), 270); sleep(34)
    for d in (0, -24, 24):
        through_at(f"culvert {d:+d} out", cx + 110, cy + d, gz, 180)
        through_at(f"culvert {d:+d} in", cx - 76, cy + d, gz, 0)
    shot("culvert")
    cmd("team s"); sleep(2)
    go((0, -900, 900), 0, -89); cmd("+forward"); sleep(6); cmd("-forward", "viewpos"); sleep(.5); shot("lid")
elif run == "sewer":
    # the Allies blow the grate, an Axis engineer boards up the end of the sewer, the Allies blow it up, he builds it once more
    import sewer
    expect = ["Sewer Grate has been blown open", "have boarded up the sewer", "Sewer Barricade has been blown up", "have boarded up the sewer"]
    gx, gy, gz = sewer.END - 24, sewer.YM, sewer.F + 66
    blow = lambda n: (dynamite((gx - 64, gy, gz), 0), go((sewer.XM, -100, gz), 270), sleep(34), go((gx - 190, gy, gz), 0), sleep(1), shot(n))
    join("b"); go((gx - 190, gy, gz), 0); shot("whole"); blow("broken")
    cmd("team r 2 3"); sleep(13); cmd("god"); go((gx + 130, gy, gz), 180); shot("broken_hall")
    build((gx + 62, gy, gz), 180, 14); go((gx + 130, gy, gz), 180); sleep(1); shot("locked")
    cmd("team b 2 8"); sleep(13); cmd("god")
    go((gx - 190, gy, gz), 0); shot("locked_inside")
    blow("open")
    cmd("team r 2 3"); sleep(13); cmd("god")
    build((gx + 62, gy, gz), 180, 14); go((gx + 130, gy, gz), 180); sleep(1); shot("again")
elif run == "truck":
    # Second finale: plaques into the truck, damage and repair, escort to the tunnel.
    import truck
    from terrain import Terrain
    expect = ["Transmission complete", "Hall of Fame is open", "first plaque", "second plaque", "Truck has been damaged", "Truck has been repaired", "All plaques",
              "through the tunnel"]
    t, (mid, _) = Terrain(), truck.nodes()
    join("b")
    build((*lb(1100, 1052, 0),), 180, 16)
    go(lb(1000, 1300, 1), 180); walk(lb(930, 1440, 1), 90); sleep(2.5)
    go(lb(1080, 1700, -1), 90); walk(lb(1080, 1800, -1), 90); sleep(1)
    go(lb(704, 950, 3), 270); sleep(95)                # spare time: game time lags behind on a busy machine
    go(lb(890, 1880, 1), 90, -10); shot("board")        # site status in the control room: UPLINK and MAIN GATE have to be red by now
    go(lb(900, 1050, 2), 0); shot("hall")
    x0, y0 = mid[0]
    for i, y in enumerate((860, 1050, 1240)):
        if i == 2:
            cmd("team r 2 3"); sleep(8); cmd("god")
            dynamite((round(x0 + 100), round(y0 - 80), 66), 180); shot("bomb"); go((round(x0), -700, 66), 90); sleep(34); shot("wreck")
            cmd("team b 2 8"); sleep(13); cmd("god")
            build((round(x0 + 105), round(y0 - 80), 66), 180, 12); shot("repaired")
        if i == 2 and "short" in sys.argv: break
        walk(lb(960, y, 2), 0); sleep(0.5)
        go((round(x0 - 200), round(y0 + 60), 66), 0); shot(f"load_{i}"); cmd("+forward"); sleep(1.2); cmd("-forward"); sleep(1)
        go((round(x0), round(y0 + 90), 130), 270, 40); shot(f"bed_{i}")
    # walk along next to the truck, at about the same speed
    side = 150
    for i in range(0 if "short" in sys.argv else truck.segments()):
        a, b = mid[i], mid[i + 1]
        n = max(1, int(np.hypot(*(b - a)) / 97))
        for j in range(n):
            d = (b - a) / np.hypot(*(b - a))
            q = a + (b - a) * j / n + d * 110
            px, py = q[0] + d[1] * -side, q[1] + d[0] * side
            yaw = round(math.degrees(math.atan2(-d[0], d[1])))
            cmd(f"setviewpos {round(px)} {round(py)} {round(t.z_at(px, py)) + 70} 5 {yaw} 0 1"); sleep(1)
        if i % 4 == 1:
            shot(f"drive_{i:02d}")
    # watch the last metres from the side of the road
    n = truck.segments()
    ty = L.SPAWN["SE"][1]
    zz = t.spawn_z["SE"] + 90
    for k in range(6):
        cmd(f"setviewpos {L.PORTAL_X - 330} {round(ty + 190)} {round(zz)} 0 -32 0 1"); sleep(1.5); shot(f"tunnel_{k}")
    sleep(4)
    shot("end")
else:
    # Axis destroys the terminal during the transmission, an allied engineer rebuilds it.
    expect = ["Drainage Culvert has been blown open", "Rear Turnstile has been blown up", "Uplink established", "Uplink Terminal has been destroyed", "Uplink Terminal has been rebuilt",
              "Uplink established", "Command Post constructed"]
    join("b")
    go((-1962, 64, -72), 0, 8); shot("culvert_0"); dynamite((-1962, 64, -72), 0); go((-1962, 500, 0), 270); sleep(34)
    go((-2000, 64, -72), 0, 8); shot("culvert_1")
    dynamite((256, 2115, 66), 270); go((256, 2400, 60), 270); sleep(27)
    go(lb(1080, 1700, -1), 90); walk(lb(1080, 1800, -1), 90); cmd("viewpos"); sleep(1)
    go(lb(704, 950, 3), 270); sleep(14); shot("sending")
    join("r")
    dynamite(lb(704, 985, 3), 270); go(lb(704, 1400, 3), 270)
    join("b"); sleep(14); shot("terminal_down")
    build(lb(704, 944, 3), 270, 16); shot("terminal_up"); sleep(12)
    build(lb(150, 660, 0), 180, 14); shot("cp")
    sleep(2)
cmd("quit")
stage_assets()
H = home(f"play_{run}")
cfg = H / "legacy" / "wfplay.cfg"
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(lower_cfg("\n".join(out) + "\n"))
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "960",
                      "+set", "r_customheight", "540", "+set", "s_initsound", "0", "+set", "com_maxfps", str(FPS), "+set", "g_gametype", "2",
                      "+set", "net_port", str(27960 + int(PORTS[run])), "+set", "g_doWarmup", "0", "+set", "g_userAxisRespawnTime", "5", "+set", "g_warmup", "5", "+set", "developer", "1", "+set", "cg_autoactivate", "1",
                      "+devmap", MAPNAME, "+exec", "wfplay.cfg"], H, f"play_{run}.log", timeout=570)
d = BUILD / "screenshots" / "play"
d.mkdir(parents=True, exist_ok=True)
for p in (H / "legacy" / "screenshots").glob(f"play_{run}_*.jpg"):
    shutil.copy2(p, d / p.name)
pos, ok = 0, True
for e in globals().get("forbid", []):
    if e in log:
        ok = False
        print("  WRONG  ", e)
if run == "climb":
    at = [int(q) for q in re.findall(r"\(-?\d+ -?\d+ (-?\d+)\) :", log)]
    for n, q, good in (("closed ladder", at[:4], lambda z: z < 230), ("open ladder", at[4:15], lambda z: z > Z[3] + 90), ("ladder of the fire escape", at[17:], lambda z: z > Z[3] + 50)):
        good = bool(q) and good(max(q))
        ok &= good
        print("  ok     " if good else "  WRONG  ", n, "highest", max(q, default=None))
if "walks" in globals():
    at = [tuple(map(int, q)) for q in re.findall(r"\((-?\d+) (-?\d+) (-?\d+)\) :", log)]
    if len(at) != len(walks) + 1:
        ok = False
        print("  WRONG   number of positions", len(at))
    for (n, x, way), q in zip(walks, at):
        far = (q[0] - x) * way
        ok &= far > 150
        print(f"  {'ok     ' if far > 150 else 'BLOCKED'} {n}: {far} units")
    print(f"  spectator stops at {at[-1][2]}, lid at {L.FLY_TOP}")
    ok &= 1200 < at[-1][2] <= L.FLY_TOP + 64
if "through" in globals():
    at = [tuple(map(int, q)) for q in re.findall(r"\((-?\d+) (-?\d+) -?\d+\) :", log)]
    if not any(abs(x - through[0]) < 48 and through[1] - 500 < y < through[1] - 20 for x, y in at):
        ok = False
        print("  BLOCKED gate B, positions", at)
    else:
        print("  gate B is open")
for e in globals().get("once", []):
    if log.count(e) > 1:
        ok = False
        print("  TWICE  ", e, log.count(e))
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
