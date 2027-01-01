"""Starts the original W:ET 2.60b client with a finished pk3 and takes pictures. It is much stricter than ET: Legacy.
Usage: test260.py file.pk3 [camera regex] [seconds]   Game files: build/downloads/et260b_game (unpacked from the maker's
WolfET_2_60b_custom.exe on cdn.splashdamage.com, without PunkBuster). Runs in its own copy of the folder."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = next(p for p in (ROOT / "build/downloads/et260b_game", ROOT.parent / "wf_falkenstein/build/downloads/et260b_game") if p.exists())
pk3 = Path(sys.argv[1]).resolve()
rx = sys.argv[2] if len(sys.argv) > 2 else "."
SHIFT = int((re.search(rb'"lowered" "(-?\d+)"', next(z.read(n) for z in [zipfile.ZipFile(pk3)] for n in z.namelist() if n.endswith(".bsp"))) or [0, 0])[1])      # see lower.py
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 100
mapname = re.match(r"(wf_[a-z]+)", pk3.name)[1]
stock = os.environ.get("STOCK")             # compare with a map of the game: STOCK=oasis, only a timedemo-like frame count
G = ROOT / "build" / "et260_run"
E = G / "etmain"
E.mkdir(parents=True, exist_ok=True)
for f in ("et.exe", "etmain/cgame_mp_x86.dll", "etmain/qagame_mp_x86.dll", "etmain/ui_mp_x86.dll", "etmain/mp_bin.pk3", "etmain/pak1.pk3", "etmain/pak2.pk3", "etmain/hunkusage.dat"):
    shutil.copy2(SRC / f, G / f)
if not (E / "pak0.pk3").exists():
    os.link(SRC / "etmain/pak0.pk3", E / "pak0.pk3")
for old in E.glob("wf_*.pk3"):
    old.unlink()
shutil.copy2(pk3, E / pk3.name)
cams = [c for c in json.loads((ROOT / "tools/cameras.json").read_text())[mapname] if re.search(rx, c["name"])]
lines = ["wait 200", "team s", "wait 60", "cg_draw2D 0", "cg_drawGun 0"]
for c in cams:
    x, y, z, pitch, yaw = c["view"]
    z += SHIFT
    lines += [f"setviewpos {x} {y} {z} {yaw}", "wait 30", f"screenshotJPEG {c['name']}", "wait 10"]
if os.environ.get("MAPS"):                   # MAPS=r or b (team): compass and big map as a player at every camera
    lines = ["wait 200", f"team {os.environ['MAPS']} 2 8", "wait 780", "god", "noclip"]
    for c in cams:
        x, y, z, pitch, yaw = c["view"]
        z += SHIFT
        lines += [f"setviewpos {x} {y} {z} {yaw}", "wait 30", "+mapexpand", "wait 60", f"screenshotJPEG {c['name']}", "wait 10", "-mapexpand", "wait 10"]
if os.environ.get("CFG"):                    # CFG=file with own console commands; "pictures" are then what it takes
    lines = Path(os.environ["CFG"]).read_text().splitlines()
    cams = [dict(name=n) for n in re.findall(r"screenshotJPEG (\S+)", "\n".join(lines))]
if stock:
    mapname, cams = stock, [dict(name=f"stock_{i}") for i in range(3)]
    lines = ["wait 200", "team s"] + [x for c in cams for x in ("wait 40", f"screenshotJPEG {c['name']}")]
(E / "wfshots.cfg").write_text("\n".join(lines + ["quit"]) + "\n")
log = E / "etconsole.log"
log.unlink(missing_ok=True)
shutil.rmtree(E / "screenshots", ignore_errors=True)
args = [str(G / "et.exe")]
for k, v in dict(fs_basepath=G, fs_homepath=G, logfile=2, r_fullscreen=0, r_mode=6, s_initsound=os.environ.get("SOUND", "0"), sv_pure=0, cl_punkbuster=0, sv_punkbuster=0, com_introplayed=1, com_maxfps=60, g_gametype=2, net_port=os.environ.get("PORT", "27990"), r_primitives=2, in_mouse=0, r_allowExtensions=os.environ.get("EXT", "1")).items():
    args += ["+set", k, str(v)]
for kv in os.environ.get("SET", "").split():     # more settings: SET="r_primitives=2 r_dynamiclight=0"
    args += ["+set", *kv.split("=")]
p = subprocess.Popen(args + ["+devmap", mapname, "+exec", "wfshots.cfg"], cwd=G)
t = time.time()
ended = False
first = last = 0
while time.time() - t < limit:
    time.sleep(1)
    text = log.read_text("latin-1") if log.exists() else ""
    n = len(list((E / "screenshots").glob("*.jpg")))
    if n and not first:
        first = time.time()
    if n >= len(cams) and not last:
        last = time.time()
    if p.poll() is not None:
        ended = True
        break
    if re.search(r"^ERROR:|\*{10,}\s*\nERROR", text, re.M):
        break
if p.poll() is None:
    p.kill()
text = log.read_text("latin-1") if log.exists() else ""
out = ROOT / "build/screenshots" / ("et260_" + pk3.stem)
out.mkdir(parents=True, exist_ok=True)
shots = list((E / "screenshots").glob("*.jpg"))
for q in shots:
    shutil.copy2(q, out / q.name)
(ROOT / "build/logs").mkdir(exist_ok=True)
(ROOT / f"build/logs/et260_{pk3.stem}.log").write_text(text, "utf-8")
seen = [l for l in dict.fromkeys(text.splitlines()) if re.search(r"error|warning|could ?n.t|could not|missing|exceed|MAX_|overflow|too many|more than", l, re.I)]
print("\n".join("   " + l[:190] for l in seen[:40]))
ok = ended and len(shots) == len({c["name"] for c in cams}) and "ERROR:" not in text
if last > first:
    print(f"   {(len(cams) - 1) * 40 / (last - first):.0f} frames per second between the pictures")
print(f"2.60b {pk3.name}: {'OK' if ok else 'FAILED'}, {len(shots)}/{len(cams)} pictures, {time.time() - t:.0f} s, exit {p.returncode}")
sys.exit(not ok)
