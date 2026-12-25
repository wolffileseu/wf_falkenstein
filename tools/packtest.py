"""Start a dedicated server that knows nothing but the packed pk3. Usage: packtest.py [version]"""
import re
import sys

from common import *

sys.path.insert(0, str(ROOT / "generators"))
from layout import VERSION

v = sys.argv[1] if len(sys.argv) > 1 else VERSION
pk3 = ROOT / "dist" / f"{MAPNAME}_{v}.pk3"
H = home(f"pack_{v}")
(H / "etmain").mkdir(parents=True, exist_ok=True)
shutil.copy2(pk3, H / "etmain" / pk3.name)
args = [str(x) for x in engine_args(H)]
# the stage folder with the loose files must not be on the search path
assert "fs_basepath" in " ".join(args)
for k in range(12):
    rc, log = run_logged([ETDIR / "etlded.exe", *args, "+set", "net_port", "27990", "+map", MAPNAME, "+wait", "600", "+quit"], f"pack_{v}.log", timeout=40, cwd=ETDIR)
    if f"version {v}" in log:
        break
ok = rc == 0 and f"version {v}" in log
print("tries", k + 1, "exit", rc)
for l in [l for l in log.splitlines() if re.search(rf"version {v}|{pk3.stem}|Script Error|Can't find map|ERROR", l)][:8]:
    print("  ", l[:160])
print("packtest", v, "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
