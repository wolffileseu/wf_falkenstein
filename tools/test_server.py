"""Start the map on a dedicated server, let it run briefly, and scan the log.
Usage: test_server.py [map] [legacy|etmain-mod-dir]"""
import re
import sys

from common import *

name = sys.argv[1] if len(sys.argv) > 1 else MAPNAME
game = sys.argv[2] if len(sys.argv) > 2 else "legacy"
stage_assets()
cmd = [ETDIR / "etlded.exe", *engine_args(home("server")), "+set", "dedicated", "1", "+set", "fs_game", game,
       "+set", "net_port", "27990", "+set", "developer", "1", "+map", name, "+wait", "400", "+quit"]
# etlded 2.86.2 sometimes segfaults (exit 11) while printing its search path, before
# any map is loaded. Only that early case is retried; later crashes are failures.
for attempt in range(1, 13):
    rc, log = run_logged(cmd, f"{name}_server_{game}.log", timeout=60, cwd=ETDIR)
    if "Server Initialization" in log or "InitGame" in log or rc != 11:
        break
if attempt > 1:
    print(f"note: {attempt - 1} engine start(s) crashed before map load and were retried")
bad = re.compile(r"error|warning|couldn't|can't|unknown|not found|doesn't have|missing|G_Script|without|no spawn", re.I)
skip = re.compile(r"omnibot|lua|wolfadmin|sv_master|geoip|etl\.db|campaign|punkbuster|\.cfg|mapcycle|autoupdate|motd|PID file|hunkusage|cvar \"|Sys_LoadDll|\\.ent$|mapscripts/", re.I)
hits = [l for l in log.splitlines() if bad.search(l) and not skip.search(l)]
ok = "ShutdownGame" in log and not re.search(r"\*{10,}[^\n]*\n[^\n]*ERROR", log)
print("server ran the map and shut down cleanly:", ok, "| exit", rc, "| suspicious lines:", len(hits))
for l in list(dict.fromkeys(hits))[:40]:
    print("  ", l[:220])
sys.exit(0 if ok and rc == 0 else 1)
