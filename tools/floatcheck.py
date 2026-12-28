"""Does everything outside stand on the ground? Groups of touching brushes and models whose lowest point is above the terrain and
that touch nothing else. Usage: floatcheck.py"""
import sys

from navcheck import *
import terrain
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

t = terrain.Terrain()
ents = parse(ROOT / "src/maps/wf_falkenstein.map")
box, what = [], []
inside = lambda x, y, m=0: L.C[0] - m < x < L.C[2] + m and L.C[1] - m < y < L.C[3] + m
for k, bs in ents:
    if k["classname"].startswith(("trigger", "func_group")):
        continue
    for b in bs:
        tex = {f[2] for f in b} if b else set()
        if not b or all("common/" in q or "fog" in q or "sky" in q for q in tex):
            continue
        q = bounds(b)
        if q is None or max(q[1][:2] - q[0][:2]) > 700:
            continue
        box.append((*q[0], *q[1])); what.append(next(x for x in tex if "common/" not in x).split("/")[-1])
box = np.array(box)
c = (box[:, :3] + box[:, 3:]) / 2
out = np.array([not inside(*p[:2]) and max(abs(p[:2])) < L.PLAY and not (p[0] > L.PORTAL_X and p[1] < -4000) for p in c        # in the tunnel lamps hang from the ceiling
               ])
box, c, what = box[out], c[out], [w for w, o in zip(what, out) if o]
near = cKDTree(c[:, :2]).query_pairs(750, output_type="ndarray")
touch = ((box[near[:, 0], :3] <= box[near[:, 1], 3:] + 3) & (box[near[:, 1], :3] <= box[near[:, 0], 3:] + 3)).all(1)
a, b = near[touch].T
lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (len(box), len(box))), directed=False)[1]
bad = 0
for g in range(lab.max() + 1):
    i = np.flatnonzero(lab == g)
    gap = min(box[n, 2] - min(t.z_at(x, y) for x in (box[n, 0], c[n, 0], box[n, 3]) for y in (box[n, 1], c[n, 1], box[n, 4])) for n in i)
    if gap > 3:
        bad += 1
        print(f"  {gap:5.0f} above the ground: {sorted({what[n] for n in i})[:4]} at {c[i].mean(0).round().astype(int).tolist()}")
n = 0
for k, _ in ents:
    m = k.get("model", "")
    if "origin" not in k or not m.endswith(".md3"):
        continue
    x, y, z = map(float, k["origin"].split())
    if inside(x, y) or not any(q in m for q in ("/tree", "/bush", "/rock", "/grass", "/log.", "/stone")):
        continue
    n += 1
    gap = z - t.z_at(x, y)
    if gap > 7:
        bad += 1
        print(f"  {gap:5.0f} above the ground: {m.split('/')[-1]} at {round(x), round(y)}")
print(f"{lab.max() + 1} groups of brushes, {n} plants and stones")
print("floatcheck:", "OK" if not bad else f"{bad} FLOATING")
sys.exit(bool(bad))
