"""Map changes and restarts on a dedicated server with the packed pk3. Usage: rotationtest.py [port] [rounds]"""
import re
import sys

from common import *

sys.path.insert(0, str(ROOT / "generators"))
from layout import VERSION

port = sys.argv[1] if len(sys.argv) > 1 else "27971"
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 2
pk3 = ROOT / "dist" / f"{MAPNAME}_{VERSION}.pk3"
H = home(f"rotation_{port}")
(H / "etmain").mkdir(parents=True, exist_ok=True)
shutil.copy2(pk3, H / "etmain" / pk3.name)
seq = []
for _ in range(rounds):
    seq += ["+map", MAPNAME, "+wait", "120", "+map_restart", "0", "+wait", "120", "+map", "radar", "+wait", "100"]
seq += ["+map", MAPNAME, "+wait", "120"]
want = 3 * rounds + 1
for k in range(8):
    rc, log = run_logged([ETDIR / "etlded.exe", *[str(x) for x in engine_args(H)], "+set", "net_port", port, *seq, "+quit"], f"rotation_{port}.log", timeout=100, cwd=ETDIR)
    if "InitGame" in log or "Game Initialization" in log:
        break
n = len(re.findall(r"Game Initialization completed", log))
quit_at = log.find("Server Shutdown (Server quit)")
crash = log.find("signal 11")
ok = n >= want and quit_at > 0 and (crash < 0 or crash > quit_at)
print(f"starts tried {k + 1}, map starts {n} of {want}, crash {'none' if crash < 0 else 'only after quit' if crash > quit_at > 0 else 'WHILE RUNNING'}, exit {rc}")
print("rotationtest", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
