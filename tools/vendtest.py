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
    assert s.count(a) == 4, a
    s = re.sub(rf"{a}(vend|take)_(can|bag)", rf'{a}\1_\2\n\t\twm_announce "VM {i} \1"', s)
(d / "maps" / f"{MAPNAME}.script").write_text(s, newline="\n")
sec = lambda q: f"wait {round(q * 120)}"
use = ["+activate", sec(.15), "-activate"]
out = ["wait 200", "team b 2 8", sec(6), "cg_drawCrosshairInfo 1"]
out += [f"setviewpos {L.BX + 1000} {L.BY - 200} 520 0 0 0 1", sec(2.2)]                      # a fall into the yard hurts
for i, (kind, x, y, lv) in enumerate(V.MACHINES):
    f, z, wy = L.BX + x - V.FRONT, L.Z[lv], L.BY + y
    e = f - V.ROLL[kind]
    buy = f"setviewpos {f - 62} {wy} {z + 60} 12 0 0 1"
    take = f"setviewpos {e - 40} {wy} {z + 60} 55 0 0 1"
    out += [buy, sec(.5), *use, sec(.95), f"screenshotJPEG vend_{i}a", sec(.3), f"screenshotJPEG vend_{i}b", sec(2), take, sec(.5), f"screenshotJPEG vend_{i}c", *use, sec(.6), f"screenshotJPEG vend_{i}d"]
    if i == 0:
        out += [buy, sec(.4), *use, sec(4.5), *use, sec(3), take, sec(.4), "screenshotJPEG vend_0e", *use, sec(.6), "screenshotJPEG vend_0f"]
(d / "vend.cfg").write_text(lower_cfg("\n".join(out + ["quit"]) + "\n"))
o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": 1280, "r_customheight": 720, "s_initsound": 0, "com_maxfps": 60, "g_gametype": 2, "g_doWarmup": 0, "net_port": 27983, "g_log": "", "logfile": 2}
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+devmap", MAPNAME, "+exec", "vend.cfg"], H, "vendtest.log", timeout=100)
ev = [m.group(0) for m in re.finditer(r"VM \d (?:vend|take)|[^\n]*(?:Script Error|G_Script\w*\(\)|ERROR)[^\n]*", log)]
print("exit", rc, ev)
n = {q: sum(e.endswith(q) for e in ev) for q in ("vend", "take")}
want = len(V.MACHINES) + 1                              # the first machine sells twice, not three times
ok = n["vend"] == want and n["take"] == want and not any("rror" in e or "ERROR" in e for e in ev)
print("sold", n["vend"], "taken", n["take"], "of", want)
from PIL import Image
import numpy as np


def health(name):
    """The white digits of the health display."""
    return np.asarray(Image.open(d / "screenshots" / f"vend_{name}.jpg").convert("L").crop((92, 694, 178, 720))) > 200


for a, b in (("0c", "0d"), ("0e", "0f"), ("1c", "1d")):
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
