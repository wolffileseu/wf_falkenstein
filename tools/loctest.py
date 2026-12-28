"""Does the game show the right place in team messages? A player stands in every place, writes to the team, and the
name in the message is compared with tools/locations.py. Usage: loctest.py"""
import re
import sys

import numpy as np

from common import *

d = np.load(BUILD / "loc.npz")
rng = np.random.default_rng(4)
spots = []
for n in sorted(set(d["label"])):
    p = d["every"][d["label"] == n]
    mid = p[np.argsort(np.linalg.norm(p - np.median(p, 0), axis=1))]
    spots.append((n, mid[0]))                                             # the middle of the place
    if len(p) > 900:
        spots.append((n, mid[rng.integers(len(mid) // 2)]))
stage_assets()
h = home("loctest")
c = h / "legacy"
c.mkdir(parents=True, exist_ok=True)
o = ["wait 150", "team b 2 8", "wait 60", "kill", "wait 200", "god", "wait 5"]
for i, (n, (x, y, z)) in enumerate(spots):
    o += [f"setviewpos {x:.0f} {y:.0f} {z + 6:.0f} 0 90 0 1", "wait 3"] * 2 + ["wait 25", f"say_team SPOT{i}", "wait 6"]
o += ["wait 30", "quit"]
# exec has a limit per file, so the list is cut into pieces that call each other
parts = [o[i:i + 150] for i in range(0, len(o), 150)]
for i, p in enumerate(parts):
    (c / f"loc{i}.cfg").write_text(lower_cfg("\n".join(p + ([f"exec loc{i + 1}.cfg"] if i + 1 < len(parts) else [])) + "\n"))
run_client([ETDIR / "etl.exe", *engine_args(h), *("+set r_fullscreen 0 +set r_mode -1 +set r_customwidth 640 +set r_customheight 360 +set s_initsound 0 +set com_maxfps 60 +set g_gametype 2 "
            "+set g_doWarmup 0 +set sv_floodProtect 0 +set g_floodProtection 0 +set logfile 2 +set net_port 27987 +devmap").split(), MAPNAME, "+exec", "loc0.cfg"], h, "loctest.log", timeout=150)
log = (c / "etconsole.log").read_text("latin-1", "ignore")
clean = re.sub(r"\^.", "", log)
print(*[re.sub(r"\^.", "", l) for l in log.splitlines() if "ocations" in l][:4], sep="\n")
good, seen = 0, 0
for i, (n, p) in enumerate(spots):
    m = re.search(rf"\)\s*\(([^()\n]*(?:\([^()]*\))?)\)\s*:\s*SPOT{i}\b", clean) or re.search(rf"\(([^\n]*)\)[^\n(]*SPOT{i}\b", clean)
    got = m[1] if m else None
    seen += got is not None
    good += got == n
    if got != n:
        print(f"  {n} at {p.astype(int).tolist()}: shown {got}")
print(f"loctest: {good} of {len(spots)} right, {seen} messages, {'PASSED' if good >= .9 * len(spots) else 'FAILED'}")
sys.exit(good < .9 * len(spots))
