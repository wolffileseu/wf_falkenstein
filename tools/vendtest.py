"""Do the vending machines work? A hurt player buys at every machine, takes the ware, tries again too early and once more after the refill. Usage: vendtest.py
Pictures of it: build/promo/vend_*.jpg"""
import re
import sys

from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L
import vending as V

stage_assets()
H = home("vending")
d = H / "legacy"
(d / "maps").mkdir(parents=True, exist_ok=True)
shutil.rmtree(d / "screenshots", ignore_errors=True)
# every sale and every meal is announced, the refill takes 4 s instead of 15 s
s = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
s = s.replace(f"wait {V.REFILL}", "wait 4000")
for i in range(len(V.MACHINES)):
    a = f"trigger vm_sound{i} "
    assert s.count(a) == 2 * len(V.SPOTS[V.MACHINES[i][0]]), a
    s = re.sub(rf"{a}(vend|take)_(can|bag)", rf'{a}\1_\2\n\t\twm_announce "VM {i} \1"', s)
(d / "maps" / f"{MAPNAME}.script").write_text(s, newline="\n")
sec = lambda q: f"wait {round(q * 120)}"
use = ["+activate", sec(.15), "-activate"]
out = ["wait 90", sec(3), "map_restart 0", sec(3), "team b 2 8", sec(12), "cg_drawCrosshairInfo 1"]
out += [f"setviewpos {L.BX + 1000} {L.BY - 200} 520 0 0 0 1", sec(2.2)] * 1                  # a fall into the yard hurts
for i, (kind, x, y, lv) in enumerate(V.MACHINES):
    f, z, wy = L.BX + x - V.FRONT, L.Z[lv], L.BY + y
    buy = f"setviewpos {f - 62} {wy} {z + 60} 12 0 0 1"
    out += [buy, sec(.5)]
    for k in range(4):                                                                         # the fourth time it is empty
        out += [*use, sec(2.2)]
        if i == 0 and k == 0:
            out += [f"screenshotJPEG vend_{i}_first"]
    out += [f"setviewpos {f - 110} {wy} {z + 60} 30 0 0 1", sec(1), f"screenshotJPEG vend_{i}_three"]
    for k, (dx, dy) in enumerate(V.SPOTS[kind]):
        out += [f"setviewpos {f - dx - 40} {wy + dy} {z + 60} 55 0 0 1", sec(.4), f"screenshotJPEG vend_{i}{k}c", *use, sec(.6), f"screenshotJPEG vend_{i}{k}d"]
    out += [buy, sec(4.8), *use, sec(3)]                                                       # refilled
(d / "vend.cfg").write_text(lower_cfg("\n".join(out + ["quit"]) + "\n"))
o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": 1280, "r_customheight": 720, "s_initsound": 0, "com_maxfps": 60, "g_gametype": 2, "g_doWarmup": 0, "g_warmup": 5, "net_port": 27983, "g_log": "", "logfile": 2}
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+devmap", MAPNAME, "+exec", "vend.cfg"], H, "vendtest.log", timeout=170)
ev = [m.group(0) for m in re.finditer(r"VM \d (?:vend|take)|[^\n]*(?:Script Error|G_Script\w*\(\)|ERROR)[^\n]*", log)]
print("exit", rc, ev)
n = {q: sum(e.endswith(q) for e in ev) for q in ("vend", "take")}
sold = sum(len(V.SPOTS[k]) for k, *_ in V.MACHINES)
want = {"vend": sold + len(V.MACHINES), "take": sold}        # three in a row, not a fourth, one more after the refill
ok = n == want and not any("rror" in e or "ERROR" in e for e in ev)
print("sold and taken", n, "of", want)
from PIL import Image
import numpy as np


def health(name):
    """The white digits of the health display."""
    return np.asarray(Image.open(d / "screenshots" / f"vend_{name}.jpg").convert("L").crop((92, 694, 178, 720))) > 200


for a, b in [(f"{i}{k}c", f"{i}{k}d") for i, (kind, *_) in enumerate(V.MACHINES) for k in range(len(V.SPOTS[kind]))][:3]:
    q = int((health(a) ^ health(b)).sum())
    print(f"health display {a} -> {b}: {q} pixels changed")
    ok = ok and q > 25
f = sorted((d / "screenshots").glob("vend_*.jpg"))
S = Image.new("RGB", (4 * 480, 270 * max(1, -(-len(f) // 4))))
for k, p in enumerate(f):
    S.paste(Image.open(p).convert("RGB").resize((480, 270)), (k % 4 * 480, k // 4 * 270))
(BUILD / "promo").mkdir(exist_ok=True)
S.save(BUILD / "promo" / "vendtest.jpg", quality=90)
print("vendtest", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
