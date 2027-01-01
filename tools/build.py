"""Generate, stage and compile a map. Usage: build.py [map] [--final] [--no-light] [--only bsp,vis,light]"""
import argparse
import re
import shutil
import subprocess
import sys
import time

import blend
import lower
from common import *

ap = argparse.ArgumentParser()
ap.add_argument("map", nargs="?", default=MAPNAME)
ap.add_argument("--final", action="store_true")
ap.add_argument("--dirty", action="store_true", help="soft shading in corners; takes about half an hour longer, every vertex of the models is shaded too")
ap.add_argument("--bounce", default="2", help="light bounces of the preview; 0 is much faster")
ap.add_argument("--fullvis", action="store_true", help="complete visibility also in the preview")
ap.add_argument("--only", default="gen,bsp,vis,light")
a = ap.parse_args()
steps = a.only.split(",")
gen = {"wf_testbox": "testbox.py", MAPNAME: "build_map.py"}[a.map]
mapdir = BUILD / "testbox" / "maps" if a.map == "wf_testbox" else ROOT / "src" / "maps"

if "gen" in steps:
    subprocess.run([sys.executable, str(ROOT / "generators" / gen)], check=True)
    if a.map == MAPNAME:
        subprocess.run([sys.executable, str(ROOT / "generators" / "shaders.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "generators" / "mapscript.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "generators" / "commandmap.py")], check=True)
stage_assets()
if a.map == "wf_testbox":
    sync_tree(mapdir, GAME / "maps")
mapfile = GAME / "maps" / f"{a.map}.map"
base = [Q3MAP2, "-game", "et", "-fs_basepath", ETDIR, "-fs_homepath", STAGE, "-threads", "8"]
stages = {
    "ents": ["-bsp", "-onlyents"],         # new entities into the finished BSP; only when no brush has changed
    # no -patchmeta: it lost part of the round sewer vault
    "bsp": ["-bsp", "-meta", "-samplesize", "16"],
    "vis": ["-vis", "-saveprt"] + ([] if a.final or a.fullvis else ["-fast"]),
    "light": ["-light"] + (["-fast", "-filter", "-bounce", "4", "-samples", "3", "-patchshadows"] if a.final else ["-fast", "-bounce", a.bounce]) + (["-dirty", "-dirtscale", "0.55", "-dirtdepth", "40"] if a.dirty else []),
}
bsp = GAME / "maps" / f"{a.map}.bsp"
own = a.map == MAPNAME and set(steps) & set(stages)
if own and "bsp" not in steps:
    shutil.copy2(RAWBSP, bsp)              # go on from the map as compiled
for st in ("ents", "bsp", "vis", "light"):
    if st not in steps:
        continue
    t = time.time()
    rc, log = run_logged(base + stages[st] + [mapfile], f"{a.map}_{st}.log")
    warn = [l for l in log.splitlines() if re.search(r"warning|error|leak|MAX_|Couldn't|unknown", l, re.I)]
    print(f"{st}: rc={rc} {time.time() - t:.1f}s, {len(warn)} warnings")
    for l in list(dict.fromkeys(warn))[:12]:
        print("   ", l.strip()[:200])
    if re.search(r"\*+ leaked|leaked \*+", log, re.I) or "LEAKED" in log:
        sys.exit("LEAK: see " + str((GAME / "maps" / f"{a.map}.lin").relative_to(ROOT)))
    if rc != 0:
        print("\n".join(log.splitlines()[-8:]))
        sys.exit(1)
if own:
    RAWBSP.parent.mkdir(exist_ok=True)
    shutil.copy2(bsp, RAWBSP)
    blend.blend(bsp)
    lower.lower(bsp)
    if "bsp" in steps:                     # speakers out of the walls of the map just compiled
        subprocess.run([sys.executable, str(ROOT / "generators" / "ambience.py")], check=True, stdout=subprocess.DEVNULL)
        stage_assets()
if own and "light" in steps:
    # dirt goes over the finished light
    subprocess.run([sys.executable, str(ROOT / "tools" / "wear.py"), str(bsp), str(bsp)], check=True)
    # small cells where players stand, so that the next two steps can tell the window from the back of the room
    subprocess.run([sys.executable, str(ROOT / "tools" / "cells.py"), str(bsp), str(bsp)], check=True)
    # the same fog number everywhere: fewer calls
    subprocess.run([sys.executable, str(ROOT / "tools" / "onefog.py"), str(bsp), str(bsp)], check=True)
    # models and small faces only where they can be made out. A process of its own: its workers load the main script again
    subprocess.run([sys.executable, str(ROOT / "tools" / "farcull.py"), str(bsp), str(bsp)], check=True)
    # the same for the models the client game draws
    subprocess.run([sys.executable, str(ROOT / "tools" / "entcull.py"), str(bsp), str(bsp)], check=True)
    # light grid only where players can be, no unused planes, flat neighbours as one surface: less memory and fewer surfaces, same picture
    for tool in ("gridcut", "planes", "joinfaces"):
        subprocess.run([sys.executable, str(ROOT / "tools" / f"{tool}.py"), str(bsp)], check=True)
    subprocess.run([sys.executable, str(ROOT / "tools" / "strips.py"), str(bsp), str(bsp)], check=True)      # fewer corners for W:ET 2.60b
print(f"{bsp.name}: {bsp.stat().st_size / 1e6:.2f} MB")
