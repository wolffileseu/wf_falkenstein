"""Does every trigger_objective_info lie at the thing it belongs to, and is every icon on the picture of its floor? Usage: toicheck.py [map file]"""
import sys

from navcheck import *

ents = parse(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src/maps/wf_falkenstein.map")
box = {}
for k, bs in ents:
    q = [b for b in map(bounds, (b for b in bs if b)) if b is not None]
    if q:
        box.setdefault(k.get("targetname"), []).append((k["classname"], np.min([a for a, _ in q], 0), np.max([b for _, b in q], 0)))
    elif "origin" in k:
        o = np.array([float(v) for v in k["origin"].split()])
        box.setdefault(k.get("targetname"), []).append((k["classname"], o - 8, o + 8))
bad = 0
for k, bs in ents:
    if k.get("classname") != "trigger_objective_info":
        continue
    _, lo, hi = box[k["targetname"]][0]
    aim = box.get(k.get("target"), [])
    ok = k["targetname"] == "truck_toi" or any((a[1] <= hi + 48).all() and (a[2] >= lo - 48).all() for a in aim)
    bad += not ok
    print(f"  {'ok   ' if ok else 'WRONG'} {k['targetname']:20s} -> {k.get('target')} {[a[0] for a in aim]}")
# A constructible that is destroyed after the script removed its trigger stops the server: it has to go in the same event.
import re
script = (ROOT / "src/maps/wf_falkenstein.script").read_text("utf-8")
blocks = {m[1]: re.findall(r"^\t(\S.*?)\n\t\{(.*?)^\t\}", m[2], re.M | re.S) for m in re.finditer(r"^(\S+)\n\{(.*?)^\}", script, re.M | re.S)}
for k, bs in ents:
    if k.get("classname") != "func_constructible" or int(k.get("spawnflags", 0)) & 2:
        continue
    for t in (q for q, _ in ents if q.get("classname") == "trigger_objective_info" and q.get("target") == k["targetname"]):
        for event, body in blocks.get(t.get("scriptname"), []):
            if not re.search(r"^\t\tremove\b", body, re.M):
                continue
            call = f"trigger {t['scriptname']} {event.split()[-1]}\n"
            for name, events in blocks.items():
                for e, b in events:
                    if call in b and f"setstate {k['targetname']} invisible\n" not in b.split(call)[0]:
                        bad += 1
                        print(f"  WRONG {name} / {e} removes {t['targetname']}, but {k['targetname']} can still be destroyed: the server would stop")
# the same sum the game does: heights in steps of 128 cut off towards 0 pick the picture
import commandmap
from common import SHIFT
pic = lambda z: next(n for n, (_, top) in enumerate(commandmap.LAYERS) if z <= top)
want = lambda z: 0 if z < -230 else 1 if z < -10 else 2 if z < 500 else 3
for floor in L.Z.values():
    z = floor + 24 + SHIFT
    if not pic(z) == pic(int(z / 128) * 128) == want(floor):
        bad += 1
        print("  WRONG picture for players on", floor)
for k, bs in ents:
    c = k.get("classname", "")
    if "origin" not in k or c not in ("misc_commandmap_marker", "team_CTF_redflag", "team_WOLF_checkpoint", "team_WOLF_objective", "misc_cabinet_health", "misc_cabinet_supply", "script_mover"):
        continue
    raw = float(k["origin"].split()[2])
    z = raw + SHIFT
    sent = z if c == "team_WOLF_objective" else int(z / 128) * 128
    bad += pic(sent) != want(raw)
    print(f"  {c:24s} {k.get('targetname') or k.get('scriptname')!s:22s} {raw:6.0f} picture {pic(sent)}" + ("" if pic(sent) == want(raw) else f"  <- floor has {want(raw)}"))
print("toicheck:", "OK" if not bad else f"{bad} PROBLEMS")
sys.exit(bool(bad))
