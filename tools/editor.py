"""Opens the map in the editor (NetRadiant-custom) with all textures and models: editor.py, or a double click on tools/editor.cmd.

It opens a copy, build/editor/etmain/maps/view.map: the real map is written by generators/, changes in the editor do not
reach it. Own additions belong into manual/*.map, the build mixes them in."""
import os

from common import *

ED = BUILD / "editor" / "etmain"
NR = TOOLS / "netradiant"
(ED / "maps").mkdir(parents=True, exist_ok=True)
stage_assets()
for p in (ETDIR / "etmain").glob("pak?.pk3"):               # second name for the same file, takes no space
    if not (ED / p.name).exists():
        os.link(p, ED / p.name)
for d in ("textures", "models", "scripts", "sound", "gfx"):
    if not (ED / d).exists():
        subprocess.run(["cmd", "/c", "mklink", "/J", str(ED / d), str(GAME / d)], check=True, stdout=subprocess.DEVNULL)
shutil.copy2(ROOT / "src" / "maps" / f"{MAPNAME}.map", ED / "maps" / "view.map")
# first start: tell the editor which game it is and where it lies
pref = lambda **k: '<?xml version="1.0"?>\n<qpref version="1.0">\n' + "".join(f'  <epair name="{a}">{b}</epair>\n' for a, b in k.items()) + "</qpref>\n"
ver = f"1.{(NR / 'RADIANT_MAJOR').read_text().strip()}.{(NR / 'RADIANT_MINOR').read_text().strip()}"
S = NR / "settings" / ver
for f, t in ((S / "global.pref", pref(gamefile="et.game", gamePrompt="false")), (S / "et.game" / "local.pref", pref(EnginePath=ED.parent.as_posix() + "/"))):
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t)
subprocess.Popen([str(NR / "radiant.exe"), str(ED / "maps" / "view.map")], cwd=NR)
