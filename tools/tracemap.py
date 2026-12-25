"""Let the client write maps/<map>_tracemap.tga (height map that keeps the rain outdoors).
Needs a compiled map; the result is a source file and only changes with roofs or terrain."""
import shutil

from common import *

stage_assets()
H = home("tracemap")
cfg = H / "legacy" / "wftrace.cfg"
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text("wait 60\nteam s\nwait 30\ngenerateTracemap\nwait 60\nquit\n")
rel = Path("maps") / f"{MAPNAME}_tracemap.tga"
before = {p: p.stat().st_mtime for p in (H / "legacy" / rel, GAME / rel) if p.exists()}
rc, log = run_client([ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "640",
                      "+set", "r_customheight", "480", "+set", "s_initsound", "0", "+set", "developer", "1", "+set", "g_gametype", "2",
                      "+set", "net_port", "27975", "+devmap", MAPNAME, "+exec", "wftrace.cfg"], H, f"{MAPNAME}_tracemap.log", timeout=150)
new = [p for p in (H / "legacy" / rel, GAME / rel) if p.exists() and p.stat().st_mtime != before.get(p)]
if not new:
    print("\n".join(l for l in log.splitlines() if "race" in l or "nknown" in l))
    sys.exit("no tracemap written")
dst = ROOT / "src" / rel
if new[0] != dst:
    shutil.copy2(new[0], dst)
print(f"{dst.relative_to(ROOT)}: {dst.stat().st_size} bytes")
