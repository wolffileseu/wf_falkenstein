"""Start the map in a window for a look around.
F9 stores a screenshot together with the position; the files stay in
build/home/author/legacy (screenshots/ and etconsole.log). Usage: play.py [map]"""
import sys

from common import *

stage_assets()
H = home("author")
(H / "legacy").mkdir(parents=True, exist_ok=True)
(H / "legacy" / "wfplay.cfg").write_text(
    (ROOT / "tools" / "wf_screens.cfg").read_text() + 'set g_doWarmup 0\nset g_warmup 1\nset g_inactivity 0\n')
name = sys.argv[1] if len(sys.argv) > 1 else MAPNAME
extra = sys.argv[2:]
subprocess.Popen([str(c) for c in [ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1",
                  "+set", "r_customwidth", "1280", "+set", "r_customheight", "720", "+set", "g_gametype", "2", "+exec", "wfplay.cfg", "+devmap", name, *extra]], cwd=ETDIR)
print("F9 = screenshot + position, F10 = fly, F11 = HUD on/off")
