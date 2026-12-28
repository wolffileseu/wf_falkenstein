"""Does the monitor in the Security Center show all cameras, and do the two buttons work? Usage: cctvtest.py
Every picture change is announced; sheet of all pictures: build/promo/cctvtest.jpg"""
import re
import sys

from common import *
from PIL import Image

sys.path.insert(0, str(ROOT / "generators"))
import cctv as C
import layout as L

stage_assets()
H = home("cctvtest")
d = H / "legacy"
(d / "maps").mkdir(parents=True, exist_ok=True)
shutil.rmtree(d / "screenshots", ignore_errors=True)
n = len(C.CAMERAS)
s = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
for i in range(1, n + 1):
    a = f"setstate cctv_{i} default"
    assert s.count(a) == 1, a
    s = s.replace(a, f'{a}\n\t\twm_announce "CAM {i} on"')
(d / "maps" / f"{MAPNAME}.script").write_text(s, newline="\n")
sec = lambda q: f"wait {round(q * 120)}"
z = L.Z[-2]
near = f"setviewpos {L.BX + 1256} {L.BY + 884} {z + 78} -3 90 0 1"
press = lambda x: [f"setviewpos {L.BX + x} {L.BY + 896} {z + 60} 32 90 0 1", sec(.3), "+activate", sec(.15), "-activate", sec(.4)]
out = ["wait 90", sec(3), "map_restart 0", sec(3), "team r 2 3", sec(12), "cg_drawGun 0", near]
for k in range(2 * n + 2):                                 # one round of the clock, two pictures per camera
    out += [sec(C.SHOW / 2000), f"screenshotJPEG auto_{k:02}"]
out += [*press(1282), "screenshotJPEG press_next", near, sec(.4), "screenshotJPEG next_1", *press(1282), *press(1230), "screenshotJPEG press_prev", *press(1230), near, sec(.4), "screenshotJPEG prev_2", sec(8), "screenshotJPEG held"]
(d / "cctv.cfg").write_text(lower_cfg("\n".join(out + ["quit"]) + "\n"))
o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": 1280, "r_customheight": 720, "s_initsound": 0, "com_maxfps": 60, "g_gametype": 2, "g_doWarmup": 0, "g_warmup": 5, "net_port": 27986, "g_log": "", "logfile": 2}
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+devmap", MAPNAME, "+exec", "cctv.cfg"], H, "cctvtest.log", timeout=170)
order = [int(q) for q in re.findall(r"CAM (\d+) on", log)]
order = order[::2]                                         # picture and its label both report
err = re.findall(r"[^\n]*(?:Script Error|G_Script\w*\(\)|ERROR)[^\n]*", log)
print("exit", rc, "order", order, err)
steps = [(b - a) % n for a, b in zip(order, order[1:])]
# after the restart the count starts again at 1; the presses: next, next, back, back
ok = not err and set(order) == set(range(1, n + 1)) and any(steps[i:i + 4] == [1, 1, n - 1, n - 1] for i in range(len(steps)))
f = sorted((d / "screenshots").glob("*.jpg"))
S = Image.new("RGB", (5 * 384, 216 * -(-len(f) // 5)))
for k, p in enumerate(f):
    S.paste(Image.open(p).convert("RGB").resize((384, 216)), (k % 5 * 384, k // 5 * 216))
S.save(BUILD / "promo" / "cctvtest.jpg", quality=90)
print("cctvtest", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
