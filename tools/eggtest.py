"""Do the easter eggs work? A player shoots all five garden gnomes and uses cat, red button, games machine and printer. Usage: eggtest.py
Sheet of all pictures: build/promo/eggtest.jpg"""
import math
import re
import sys

from common import *
from PIL import Image

sys.path.insert(0, str(ROOT / "generators"))
import eggs2 as E
import layout as L

stage_assets()
H = home("eggtest")
d = H / "legacy"
(d / "maps").mkdir(parents=True, exist_ok=True)
shutil.rmtree(d / "screenshots", ignore_errors=True)
s = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
USES = {"egg_cat": "trigger meow", "egg_button": "trigger push", "egg_arcade": "trigger play", "egg_printer": "trigger kick"}
for n, t in USES.items():                                  # say when they answer; the button only when it is not resting
    k = "accum 0 set 1" if n == "egg_button" else "{"
    s, c = re.subn(rf"(?ms)(^{n}_sound\n.*?^\t{t}\n.*?{re.escape(k)}\n)", rf'\1\t\twm_announce "EGG {n}"\n', s, count=1)
    assert c == 1, n
(d / "maps" / f"{MAPNAME}.script").write_text(s, newline="\n")
sec = lambda q: f"wait {round(q * 120)}"
out = ["wait 90", sec(3), "map_restart 0", sec(3), "team b 2 8", sec(12)]
for i, (x, y, z, yaw) in enumerate(E.GNOMES):
    a, r = math.radians(yaw), 50
    out += [f"setviewpos {x + r * math.cos(a):.0f} {y + r * math.sin(a):.0f} {z + 60} {math.degrees(math.atan2(56, r)):.0f} {(yaw + 180) % 360} 0 1", sec(1), f"screenshotJPEG gnome_{i}a",
            "+attack", sec(1), "-attack", sec(1), f"screenshotJPEG gnome_{i}b", sec(1)]
at = lambda x, y, z, pitch, yaw: f"setviewpos {L.BX + x} {L.BY + y} {z} {pitch} {yaw} 0 1"
z = L.Z[1] + 60
for n, p, count in (("cat", at(546, 1350, z, 14, 180), 2), ("button", at(780, 1178, z, 8, 90), 2), ("arcade", at(950, 112, z, 12, 270), 1), ("printer", at(556, 482, z, 24, 270), 1)):
    out += [p, sec(.8), f"screenshotJPEG {n}_a"]
    for _ in range(count):
        out += ["+activate", sec(.15), "-activate", sec(.35), f"screenshotJPEG {n}_b", sec(3.6)]
    out += [f"screenshotJPEG {n}_c"]
out += [at(550, 1120, L.Z[0] + 60, 4, 90), sec(1), "screenshotJPEG lost"]
(d / "eggs.cfg").write_text(lower_cfg("\n".join(out + ["quit"]) + "\n"))
o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": 1280, "r_customheight": 720, "s_initsound": 0, "com_maxfps": 60, "g_gametype": 2, "g_doWarmup": 0, "g_warmup": 5, "net_port": 27987, "g_log": "", "logfile": 2}
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+devmap", MAPNAME, "+exec", "eggs.cfg"], H, "eggtest.log", timeout=170)
ev = re.findall(r"EGG (egg_\w+)", log)
n = len(E.GNOMES)
found = [k for k in range(1, n) if f"Garden gnome {k} of {n} found." in log]
last, joke = "All garden gnomes found!" in log, "Just kidding" in log
err = re.findall(r"[^\n]*(?:Script Error|G_Script\w*\(\)|ERROR)[^\n]*", log)
print("exit", rc, "gnomes", found, last, "uses", ev, "button", joke, err)
ok = not err and len(found) == n - 1 and last and joke and [ev.count(q) for q in USES] == [2, 1, 1, 1]
f = sorted((d / "screenshots").glob("*.jpg"))
S = Image.new("RGB", (5 * 480, 270 * max(1, -(-len(f) // 5))))
for k, p in enumerate(f):
    S.paste(Image.open(p).convert("RGB").resize((480, 270)), (k % 5 * 480, k // 5 * 270))
(BUILD / "promo").mkdir(exist_ok=True)
S.save(BUILD / "promo" / "eggtest.jpg", quality=90)
print("eggtest", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
