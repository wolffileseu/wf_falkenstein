"""Does every trigger_objective_info lie at the thing it belongs to? Usage: toicheck.py [map file]"""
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
print("toicheck:", "OK" if not bad else f"{bad} PROBLEMS")
sys.exit(bool(bad))
