"""Walkability test with the real player box (36 x 36 x 72, step 18).

Builds a grid of standing positions from the brushes in the generated .map and
searches it. Reports unreachable places, run times, and - with doors closed -
places that must not be reachable yet. Usage: navcheck.py"""
import re
import sys

from concurrent.futures import ProcessPoolExecutor

from itertools import combinations

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L

G = 16
SPEED = 256          # sprinting is faster, this is the plain run speed
X0, Y0 = L.C[0] - 400, L.C[1] - 400
NX, NY = (L.C[2] + 400 - X0) // G, (L.C[3] + 400 - Y0) // G
XS, YS = X0 + G / 2 + np.arange(NX) * G, Y0 + G / 2 + np.arange(NY) * G
NONSOLID = ("sewer_rust_open", "common/areaportal", "common/ladder", "common/hint", "common/skip", "common/trigger", "common/origin", "wf_falkenstein/fog", "wf_falkenstein/water", "wf_falkenstein/sewer_water", "wf_falkenstein/txt_", "nonsolid", "nodrawwater", "clipshot", "clipweap")


def parse(path):
    ents, cur, brush = [], None, None
    for l in path.read_text("latin-1").splitlines():
        if l.startswith('"'):
            k, v = re.match(r'"([^"]*)" "([^"]*)"', l).groups()
            cur[0][k] = v
        elif l.startswith("// entity"):
            cur = ({}, [])
            ents.append(cur)
        elif l.startswith("// brush"):
            brush = []
            cur[1].append(brush)
        elif l.startswith("patchDef2"):                # curved surfaces only cover solid brushes
            cur[1].pop()
            brush = None
        elif l.startswith("(") and brush is not None:
            t = l.split()
            p = np.array([[float(q) for q in t[i:i + 3]] for i in (1, 6, 11)])
            n = np.cross(p[2] - p[0], p[1] - p[0])
            n = n / np.linalg.norm(n)
            brush.append((n, n @ p[0], t[15]))
    return ents


def bounds(b):
    """Box around a brush, from the corner points of its planes."""
    ns, ds = np.array([f[0] for f in b]), np.array([f[1] for f in b])
    c = np.array(list(combinations(range(len(b)), 3)))
    m = ns[c]
    ok = np.abs(np.linalg.det(m)) > 1e-6
    p = np.linalg.solve(m[ok], ds[c][ok][..., None])[..., 0]
    p = p[(p @ ns.T <= ds + .05).all(1)]
    return (p.min(0), p.max(0)) if len(p) else None


class Nav:
    def __init__(self, ents, closed=(), gone=()):
        lo = [[] for _ in range(NX * NY)]
        self.ladders, self.covers = [], []
        self.ents = ents
        for keys, brushes in ents:
            name = keys.get("targetname", "") or keys.get("scriptname", "")
            cn = keys["classname"]
            if cn.startswith("trigger") or cn in ("func_door", "func_door_rotating", "func_static", "func_constructible", "func_explosive"):
                if name not in closed:
                    continue
            for b in brushes:
                if not b:
                    continue
                tex = b[0][2]
                if name in closed and name:                     # a closed gate stops players whatever it is made of
                    self.add(lo, b)
                    self.covers.append(bounds(b))
                    continue
                if any(k in tex for k in NONSOLID) or all("common/clipmissile" in f[2] for f in b):
                    if "ladder" in tex:
                        self.ladders.append(b)
                    continue
                self.add(lo, b)
        nodes, self.cells = [], [[] for _ in range(NX * NY)]
        for c, iv in enumerate(lo):
            iv.sort()
            top = None
            for a, b in iv:
                if top is None:
                    top = b
                    continue
                if a >= top + 72:
                    self.cells[c].append((len(nodes), top, a))
                    nodes.append((c, top))
                top = max(top, b)
            if top is not None:
                self.cells[c].append((len(nodes), top, 1e9))
                nodes.append((c, top))
        self.nodes = nodes
        self.link()

    def add(self, lo, b):
        # z interval of the box-expanded brush above each cell centre
        ex0, ex1, ey0, ey1 = -1e9, 1e9, -1e9, 1e9
        for n, d, _ in b:
            if abs(n[0]) > 0.999:
                if n[0] > 0: ex1 = d + 18
                else: ex0 = -d - 18
            if abs(n[1]) > 0.999:
                if n[1] > 0: ey1 = d + 18
                else: ey0 = -d - 18
        z0, z1 = -1e9, 1e9
        if -1e9 in (ex0, ey0) or 1e9 in (ex1, ey1):            # like the bevels of the compiler: a sharp corner does not reach past its box
            q = bounds(b)
            if q is not None:
                ex0, ey0 = max(ex0, q[0][0] - 18), max(ey0, q[0][1] - 18)
                ex1, ey1 = min(ex1, q[1][0] + 18), min(ey1, q[1][1] + 18)
                z0, z1 = q[0][2], q[1][2]
        i0, i1 = max(0, int(np.searchsorted(XS, ex0 + .01))), min(NX, int(np.searchsorted(XS, ex1 - .01)))
        j0, j1 = max(0, int(np.searchsorted(YS, ey0 + .01))), min(NY, int(np.searchsorted(YS, ey1 - .01)))
        if i0 >= i1 or j0 >= j1:
            return
        X, Y = np.meshgrid(XS[i0:i1], YS[j0:j1], indexing="ij")
        za, zb, ok = np.full(X.shape, -1e9), np.full(X.shape, 1e9), np.ones(X.shape, bool)
        for n, d, _ in b:
            r = d + 18 * (abs(n[0]) + abs(n[1])) - n[0] * X - n[1] * Y
            if abs(n[2]) < 1e-6:
                ok &= r > 1e-3
            elif n[2] > 0:
                zb = np.minimum(zb, r / n[2])
            else:
                za = np.maximum(za, r / n[2])
        za, zb = np.maximum(za, z0), np.minimum(zb, z1)
        ok &= zb > za + 1e-3
        for i, j in zip(*np.nonzero(ok)):
            lo[(i + i0) * NY + j + j0].append((za[i, j], zb[i, j]))

    def link(self):
        A, B, W = [], [], []
        for c, (cell, z) in enumerate(self.nodes):
            i, j = divmod(cell, NY)
            ceil = next(q[2] for q in self.cells[cell] if q[0] == c)
            for di, dj, w in ((1, 0, G), (-1, 0, G), (0, 1, G), (0, -1, G)):
                a, b = i + di, j + dj
                if not (0 <= a < NX and 0 <= b < NY):
                    continue
                for k, z2, ceil2 in self.cells[a * NY + b]:
                    if z2 - z <= 18.5 and z - z2 <= 230 and z2 + 72 <= ceil and z + 72 <= ceil2:
                        A.append(c); B.append(k); W.append(w)
        for b in self.ladders:
            f = {tuple(np.round(n).astype(int)): d for n, d, _ in b}
            cx, cy = (f[(1, 0, 0)] - f[(-1, 0, 0)]) / 2, (f[(0, 1, 0)] - f[(0, -1, 0)]) / 2
            z0, z1 = -f[(0, 0, -1)], f[(0, 0, 1)]
            rx, ry = (f[(1, 0, 0)] + f[(-1, 0, 0)]) / 2 + 30, (f[(0, 1, 0)] + f[(0, -1, 0)]) / 2 + 30       # a player has to touch it
            near = []
            for i in range(NX):
                if abs(XS[i] - cx) > 64: continue
                for j in range(NY):
                    if abs(YS[j] - cy) > 64: continue
                    touch = abs(XS[i] - cx) <= rx and abs(YS[j] - cy) <= ry
                    # at the top a jump over the edge is enough
                    near += [(k, z) for k, z, _ in self.cells[i * NY + j] if z0 - 20 <= z <= z1 + 40 and (touch or z > z1 - 60)]
            shut = [c for c in self.covers if c is not None and c[0][0] < cx < c[1][0] and c[0][1] < cy < c[1][1]]      # locked cover around it
            near = [(k, z) for k, z in near if not any(c[0][2] - 72 < z < c[1][2] for c in shut)]
            for k, z in near:
                for q, zq in near:
                    if abs(z - zq) > 60:
                        A.append(k); B.append(q); W.append(abs(z - zq) * 1.6)
        n = len(self.nodes)
        self.g = coo_matrix((W, (A, B)), shape=(n, n)).tocsr()

    def find(self, p):
        """Nearest standing node to a world position (feet height)."""
        i, j = int((p[0] - X0) // G), int((p[1] - Y0) // G)
        best = None
        for a in range(max(0, i - 3), min(NX, i + 4)):
            for b in range(max(0, j - 3), min(NY, j + 4)):
                for k, z, _ in self.cells[a * NY + b]:
                    if abs(z - p[2]) < 60:
                        s = abs(z - p[2]) + 2 * np.hypot(XS[a] - p[0], YS[b] - p[1])
                        if best is None or s < best[0]:
                            best = (s, k)
        return None if best is None else best[1]

    def dist(self, p):
        # grid distances use 4-neighbours; 0.85 is the mean correction to real paths
        return dijkstra(self.g, indices=self.find(p)) * 0.85


def b(x, y, lvl):
    return (L.BX + x, L.BY + y, L.Z[lvl])


PLACES = {
    "gate (outside)": (0, -1300, 0), "yard entrance": (400, 650, 0), "culvert outside": (-2110, 64, -118), "sewer": (-1650, 40, -120), "rear outside": (256, 2200, 0),
    "tower top": (L.TOWER[0] + 30, L.TOWER[1], 288), "outpost NW": (*L.OUTPOST_NW, 4), "outpost SE": (*L.OUTPOST_SE, 4), "outbuilding": (-700, -700, 0),
    "lobby": b(1200, 1050, 0), "core": b(680, 1050, 0), "rear hall": b(450, 1050, 0),
    "EG N1": b(1200, 1600, 0), "EG N2": b(960, 1600, 0), "EG N3": b(810, 1600, 0), "EG N4": b(610, 1600, 0), "EG corner N": b(420, 1660, 0), "EG rear N": b(200, 1390, 0),
    "EG S1": b(1200, 500, 0), "EG S2": b(960, 500, 0), "EG S3": b(800, 500, 0), "EG S4": b(610, 500, 0), "EG corner S": b(420, 350, 0), "command post": b(250, 650, 0),
    "-1 stairs": b(260, 1080, -1), "-1 HoF": b(580, 1330, -1), "-1 Obj1 vault": b(1080, 1760, -1), "-1 Obj2": b(712, 290, -1), "-1 axis room": b(500, 730, -1),
    "-1 museum": b(1050, 1000, -1), "-1 gate A": b(1080, 150, -1), "-1 gate B": b(1190, 1000, -1),
    "-1 hot aisle": b(1334, 1100, -1), "-1 vault front": b(1088, 1540, -1), "-2 battery room": b(248, 700, -2), "-2 spawn": b(900, 650, -2), "-2 plant": b(250, 300, -2), "-2 store": b(800, 100, -2),
    "+1 landing": b(1200, 1050, 1), "+1 NOC": b(930, 1640, 1), "+1 canteen": b(1100, 600, 1), "+1 break room": b(1100, 200, 1), "+1 office N": b(680, 650, 1), "+1 office S": b(680, 200, 1),
    "+1 corridor": b(200, 1050, 1), "+1 fire platform": (L.BX - 60, L.BY + 1048, L.Z[1]),
    "+1 women": b(180, 1300, 1), "+1 cubicle": b(104, 1168, 1), "+1 men": b(180, 1600, 1),
    "+2 east": b(1200, 1050, 2), "+2 HoF": b(930, 1050, 2), "roof": b(700, 1200, 3), "uplink": b(704, 960, 3),
}
# Every stair and ladder on its own: (from, to, longest acceptable path)
LINKS = {
    "stairs EG to -1": (b(300, 1184, 0), b(250, 1080, -1), 700), "stairs -1 to -2": (b(1090, 150, -1), b(1150, 264, -2), 700),
    "hot aisle stairs": (b(1260, 372, -2), b(1334, 700, -1), 700),
    "core stairs": (b(700, 1050, 0), b(1040, 1050, 1), 600),
    "corner NW EG to +1": (b(300, 1960, 0), b(300, 1860, 1), 700), "corner NW +1 to +2": (b(300, 1960, 1), b(300, 1860, 2), 700),
    "corner SW EG to +1": (b(300, 80, 0), b(300, 180, 1), 700), "corner SW +1 to +2": (b(300, 80, 1), b(300, 180, 2), 700),
    "roof ladder": (b(800, 1960, 2), b(800, 1900, 3), 700), "fire ladder": ((L.BX - 60, L.BY + 1030, L.Z[1]), b(60, 960, 3), 1200),
    "rain pipe": ((L.BX + L.BW - 80, L.BY + L.BL + 60, 0), b(L.BW - 80, L.BL - 60, 3), 1700),
    "tower ladder": ((L.TOWER[0] - 140, L.TOWER[1], 0), (L.TOWER[0], L.TOWER[1] + 40, 288), 900),
    "tunnel": ((-620, -860, 0), b(128, 100, -2), 1600), "entrance steps": ((420, 632, 0), b(1340, 1048, 0), 500),
}
RULES = []
try:
    from gameplay import NAV_RULES as RULES
except ImportError:
    pass


def check_rule(rule):
    title, closed, start, targets = rule
    nv = Nav(parse(ROOT / "src/maps/wf_falkenstein.map"), closed)
    dd, bad, out = nv.dist(PLACES.get(start, start)), 0, []
    names = {k.get("targetname") for k, _ in nv.ents}
    for c in closed:
        if c not in names:
            bad += 1
            out.append(f"  rule [{title}]: no entity named {c} WRONG")
    for t, want in targets.items():
        k = nv.find(PLACES[t])
        r = k is not None and bool(np.isfinite(dd[k]))
        bad += r != want
        out.append(f"  rule [{title}] {start} -> {t}: {'reachable' if r else 'blocked'}{f' {dd[k] / SPEED:.1f} s' if r else ''} {'ok' if r == want else 'WRONG'}")
    return bad, out


def main():
    ents = parse(ROOT / "src/maps/wf_falkenstein.map")
    nav = Nav(ents)
    print(len(nav.nodes), "standing positions")
    bad = 0
    d = nav.dist(PLACES["gate (outside)"])
    back = nav.dist(PLACES["-2 spawn"])
    for n, p in PLACES.items():
        k = nav.find(p)
        a = d[k] if k is not None else np.inf
        c = back[k] if k is not None else np.inf
        if not (np.isfinite(a) and np.isfinite(c)):
            bad += 1
        print(f"  {n:20s} from gate {a / SPEED:6.1f} s   from -2 spawn {c / SPEED:6.1f} s")
    for n, (p, q, limit) in LINKS.items():
        ends = nav.find(p), nav.find(q)
        r = [dijkstra(nav.g, indices=i, limit=limit * 1.5)[j] * 0.85 if None not in ends else np.inf for i, j in (ends, ends[::-1])]
        ok = max(r) <= limit
        bad += not ok
        print(f"  link {n:20s} {r[0]:6.0f} / {r[1]:6.0f} {'ok' if ok else 'BROKEN'}")
    with ProcessPoolExecutor(4) as ex:
        for n, lines in ex.map(check_rule, RULES):
            bad += n
            print("\n".join(lines))
    print("navcheck:", "OK" if not bad else f"{bad} PROBLEMS")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
