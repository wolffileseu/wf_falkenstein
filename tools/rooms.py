"""How furnished is every room? Counts models and furniture per room; lists the bare ones."""
import sys

from navcheck import parse
from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L
import lighting

SKIP = ("smoke_detector", "cable_", "co2_nozzle", "ac_", "rack_slim", "nato", "fence", "tree", "bush")
ents = parse(ROOT / "src/maps/wf_falkenstein.map")
pts = []
for k, b in ents:
    m = k.get("model", k.get("model2", ""))
    if m.endswith(".md3") and "origin" in k:
        pts.append((*map(float, k["origin"].split()), m.split("/")[-1][:-4]))
rows = []
for lv, rooms in [*lighting.ROOMS.items(), (-1, lighting.AISLES)]:
    for r in rooms:
        x0, y0, x1, y1 = r[:4]
        inside = [p for p in pts if x0 - 40 < p[0] - L.BX < x1 + 40 and y0 - 40 < p[1] - L.BY < y1 + 40 and L.Z[lv] - 4 <= p[2] < L.Z[lv] + 180]
        racks = sum("rack_slim" in p[3] for p in inside)
        n = [p[3] for p in inside if not p[3].startswith(SKIP)]
        rows.append((len(n) * 90000 / ((x1 - x0) * (y1 - y0)), lv, (x0, y0, x1, y1), len(n), racks, sorted(set(n))[:6]))
for d, lv, r, n, racks, names in sorted(rows, key=lambda q: q[0]):
    if d < 2.5:
        print(f"{lv:3d} {str(r):26s} props {n:3d} racks {racks:3d} density {d:4.1f} {names}")
