"""Load a map in the client with different com_hunkmegs values and report the memory that is really needed.
Usage: hunktest.py [map] [megs ...]   The default of the engine and of vanilla must be enough for a player."""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from common import *

name = sys.argv[1] if len(sys.argv) > 1 else MAPNAME
megs = sys.argv[2:] or ["default", "128", "512"]
stage_assets()


def run(m):
    H = home(f"hunk_{m}")
    (H / "legacy").mkdir(parents=True, exist_ok=True)
    (H / "legacy" / "etconfig.cfg").unlink(missing_ok=True)
    (H / "legacy" / "hunk.cfg").write_text("wait 200\ncom_hunkmegs\nmeminfo\nwait 20\nquit\n")
    args = engine_args(H)
    if m != "default":
        args += ["+set", "com_hunkmegs", m]
    port = 27980 + megs.index(m)
    try:
        rc, log = run_client([ETDIR / "etl.exe", *args, "+set", "r_fullscreen", "0", "+set", "r_mode", "-1",
                              "+set", "r_customwidth", "640", "+set", "r_customheight", "360", "+set", "net_port", str(port),
                              "+devmap", name, "+exec", "hunk.cfg"], H, f"hunk_{m}.log", timeout=55)
    except SystemExit as e:
        return m, "no log", []
    bad = re.search(r"Hunk_Alloc\w* failed.*|failed on \d+", log)
    return m, "FAILED " + bad.group(0) if bad else f"loaded, exit {rc}", \
        [l.strip() for l in log.splitlines() if re.search(r"total hunk|hunk (in|perm|temp|total)|perm|unused|hunkmegs|total zone", l, re.I)]


with ThreadPoolExecutor(3) as ex:
    for m, res, info in ex.map(run, megs):
        print(f"hunkmegs {m}: {res}")
        for l in info[:14]:
            print("    ", l[:140])
