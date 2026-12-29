"""The server cat of the control room: three lives, a message to everybody, and the optional server script that names the culprit.
Usage: cattest.py [nolua]      Pictures: build/home/cattest*/legacy/screenshots, sheet build/promo/cattest.jpg"""
import re
import sys

from common import *
from PIL import Image

sys.path.insert(0, str(ROOT / "generators"))
import eggs2 as E
import layout as L

lua = "nolua" not in sys.argv
stage_assets()
H = home("cattest" + ("" if lua else "_nolua"))
d = H / "legacy"
(d / "maps").mkdir(parents=True, exist_ok=True)
shutil.rmtree(d / "screenshots", ignore_errors=True)
s = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
assert s.count(f"wait {E.HIDDEN}\n") == E.CATS - 1
(d / "maps" / f"{MAPNAME}.script").write_text(s.replace(f"wait {E.HIDDEN}\n", "wait 3000\n"), newline="\n")      # the cat comes back sooner
if lua:
    shutil.copy(ROOT / "server" / "falkenstein_cat.lua", d)
sec = lambda q: f"wait {round(q * 120)}"
x, y, h = E.CAT
out = ["wait 90", sec(3), "map_restart 0", sec(3), "team b 2 8", sec(12), f"setviewpos {L.BX + x + 70} {L.BY + y} {L.Z[1] + 60} 12 180 0 1", sec(1.5), "screenshotJPEG c0"]
for k in range(E.CATS):
    out += ["+attack", sec(.6), "-attack", sec(.5), f"screenshotJPEG c{k + 1}a", sec(4), f"screenshotJPEG c{k + 1}b", sec(1)]
(d / "cat.cfg").write_text(lower_cfg("\n".join(out + ["quit"]) + "\n"))
o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": 1280, "r_customheight": 720, "s_initsound": 0, "com_maxfps": 60, "g_gametype": 2, "g_doWarmup": 0, "g_warmup": 5, "net_port": 27986 - lua, "g_log": "", "logfile": 2,
     "name": "^1Test^7Player", "lua_modules": "falkenstein_cat.lua" if lua else ""}
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), *[q for k, v in o.items() for q in ("+set", k, str(v))], "+devmap", MAPNAME, "+exec", "cat.cfg"], H, "cattest.log", timeout=110)
plain = re.sub(r"\^.", "", log)
said = [plain.count(q) for q in ("Somebody shot at the server cat!", "Shot at the cat AGAIN!", "The server cat has had enough")]
named = len(re.findall(r"TestPlayer *shot at the server cat! ANIMAL KILLER!", plain))
err = re.findall(r"[^\n]*(?:Script Error|G_Script\w*\(\)|Lua[^\n]*rror|ERROR)[^\n]*", plain)
f = sorted((d / "screenshots").glob("*.jpg"))
S = Image.new("RGB", (4 * 640, 720))
for k, p in enumerate(f[:8]):
    S.paste(Image.open(p).convert("RGB").resize((640, 360)), (k % 4 * 640, k // 4 * 360))
S.save(BUILD / "promo" / "cattest.jpg", quality=90)
ok = said == [1, 1, 1] and not err and (named >= 3 if lua else named == 0)
print("exit", rc, "messages", said, "named", named, err)
print("cattest", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
