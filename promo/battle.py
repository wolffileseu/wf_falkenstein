"""Record a bot match as a demo: a dedicated server plays it, a spectator who follows one bot after the other records it.
Usage: battle.py [minutes]   -> build/home/promo_battle/legacy/demos/battle.dm_84

(In a game without a dedicated server the bots do not move.)"""
import subprocess
import sys
import time
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))
from common import *

MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 13
PORT, FPS, EACH = 27947, 60, 7                        # EACH: seconds with one bot
H = home("promo_battle")
d = H / "legacy"
d.mkdir(parents=True, exist_ok=True)
for f in (d / "demos").glob("battle*"):
    f.unlink()
sec = lambda s: f"wait {round(s * 120)}"            # measured: 120 of them are a second here
order = [9, 2, 11, 10, 4, 12, 7, 5, 8, 1, 3, 9, 11, 6, 12]          # bots 1-6 Axis, 7-12 Allies, only a first guess: the server log has the names
out = [sec(4), "team s", sec(1), "record battle", sec(1)]
for i in range(round(MIN * 60 / EACH)):
    out += [f"follow {order[i % len(order)] - 1}", sec(EACH)]
(d / "battle.cfg").write_text("\n".join(out + ["stoprecord", sec(1), "quit"]) + "\n")
server = subprocess.Popen([sys.executable, str(TOOLS_DIR / "bottest.py"), "--stage", "--speed", "1", "--port", str(PORT), "--limit", str(round(MIN * 60 + 90))],
                          stdout=open(LOGS / "promo_server.txt", "w"), stderr=subprocess.STDOUT)
try:
    time.sleep(12)
    o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": 640, "r_customheight": 360, "s_initsound": 0, "com_maxfps": FPS, "rate": 99999, "snaps": 40, "net_port": PORT + 1, "cl_allowDownload": 0, "name": "camera"}
    rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+connect", f"127.0.0.1:{PORT}", "+exec", "battle.cfg"], H, "promo_battle.log", timeout=MIN * 60 + 60)
finally:
    server.terminate()                                # the game server is tied to it and ends as well
print("exit", rc, [(p.name, p.stat().st_size) for p in (d / "demos").glob("battle*")])
