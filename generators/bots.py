"""Omni-Bot navigation for the map: waypoints, goals and map script.

Everything is derived from the generated .map (walkable grid of tools/navcheck.py)
and from the generator data; there are no hand-placed waypoints. Output goes to
src/omni-bot/et/nav/. Run it again after every change of the geometry.
Usage: bots.py [map file]

How the waypoints come about
  1. the walkable grid of the whole valley with every door, gate and grate closed
  2. "portals": three waypoints in a row through each of them, the middle one named
     and flagged, so that the map script can lock and unlock it
  3. seeds on the road centre lines, at spawns and objectives, then a cover of the
     remaining floor: every spot is in straight walking distance of a waypoint
  4. links where a player can walk straight in both directions, and extra corner
     points where the links alone would mean a long detour"""
import hashlib
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "generators"), str(ROOT / "tools")]
import navcheck as N  # noqa: E402
import building as B  # noqa: E402
import dish  # noqa: E402
import gameplay as G  # noqa: E402
import layout as L  # noqa: E402
import sewer
import truck  # noqa: E402

NAME = "wf_falkenstein"
OUT = ROOT / "src" / "omni-bot" / "et" / "nav"
CACHE = ROOT / "build" / "bots" / "nav_cache"
CELL = 16
EYE, ORIGIN = 60, 24                       # above the floor: eye height, player origin
AXIS, ALLIES, CLOSED, DOOR, CLIMB = 0x11, 0x12, 0x20, 0x80, 0x200      # navigation flags of Omni-Bot 0.9x
Z = L.Z

# --- walkable grid ---------------------------------------------------------------
N.X0 = N.Y0 = -L.PLAY
N.NX = N.NY = 2 * L.PLAY // CELL
N.XS = N.X0 + CELL / 2 + np.arange(N.NX) * CELL
N.YS = N.XS.copy()

GATES = ("main_gate", "rear_fence", "culvert_grate", "sewer_grate", "sewer_gate")
ALWAYS_SOLID = ("power", "uplink_terminal", "cp_clip", "card_reader")


def w(x, y, lvl=None, z=None):
    """Building coordinates -> world, at floor height."""
    return np.array([L.BX + x, L.BY + y, Z[lvl] if z is None else z], float)


def bounds(brushes):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for b in brushes:
        if "origin" in b[0][2]:
            continue
        a, c = N.bounds(b)                     # from the corners: slanted bars have no straight sides
        lo, hi = np.minimum(lo, a), np.maximum(hi, c)
    return lo, hi


class Grid:
    """Standing positions with symmetric neighbours; built once with closed and once with open doors."""

    def __init__(self, z, ceil, cell):
        self.z, self.cell = z, cell
        n = len(z)
        self.x, self.y = N.XS[cell // N.NY], N.YS[cell % N.NY]
        first = np.searchsorted(cell, np.arange(N.NX * N.NY + 1))
        self.first = first
        count = np.diff(first)
        self.nb = np.full((n, 4), -1, np.int64)
        i, j = cell // N.NY, cell % N.NY
        for k, (di, dj) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            a, b = i + di, j + dj
            ok = (a >= 0) & (a < N.NX) & (b >= 0) & (b < N.NY)
            c = np.where(ok, a * N.NY + b, 0)
            for q in range(count.max()):
                t = np.where(ok & (count[c] > q), first[c] + q, 0)
                hit = ok & (count[c] > q) & (abs(z[t] - z) <= 18.5) & (z[t] + 72 <= ceil) & (z + 72 <= ceil[t])
                self.nb[hit, k] = t[hit]
        self.margin()

    def steep(self):
        """Take slopes a player slides down (over 43 degrees) out of the grid, outside the fence only."""
        out = (self.x < L.C[0] - 60) | (self.x > L.C[2] + 60) | (self.y < L.C[1] - 60) | (self.y > L.C[3] + 60)
        s = np.zeros(len(self.z))
        for k in (0, 2):
            p, q = self.nb[:, k], self.nb[:, k + 1]
            a, b = np.where(p >= 0, self.z[p], self.z), np.where(q >= 0, self.z[q], self.z)
            s += ((a - b) / (CELL * np.maximum(1, (p >= 0) * 1 + (q >= 0)))) ** 2
        bad = out & (s > 0.95 ** 2)
        self.nb[bad] = -1
        self.nb[(self.nb >= 0) & bad[self.nb]] = -1
        self.margin()

    def margin(self):
        """Steps to the nearest wall or edge."""
        self.clear = np.where((self.nb < 0).any(1), 0, 99)
        for r in range(1, 24):
            around = np.where(self.nb >= 0, self.clear[self.nb], 0).min(1)
            self.clear = np.where((self.clear == 99) & (around == r - 1), r, self.clear)
        self.clear = np.minimum(self.clear, 24)

    def at(self, p, tol=70, reach=4, clear=0):
        """Nearest standing position to a world point (floor height)."""
        i, j = int((p[0] - N.X0) // CELL), int((p[1] - N.Y0) // CELL)
        best = None
        for a in range(max(0, i - reach), min(N.NX, i + reach + 1)):
            f = self.first[a * N.NY + max(0, j - reach)], self.first[a * N.NY + min(N.NY, j + reach + 1)]
            for k in range(*f):
                if abs(self.z[k] - p[2]) < tol and self.clear[k] >= clear:
                    s = abs(self.z[k] - p[2]) + 2 * math.hypot(self.x[k] - p[0], self.y[k] - p[1])
                    if best is None or s < best[0]:
                        best = s, k
        return None if best is None else best[1]

    def walk(self, a, b):
        """Straight walk a -> b for arrays of nodes: (arrived, smallest clearance on the way)."""
        a, b = np.broadcast_arrays(np.asarray(a), np.asarray(b))
        cur, low = a.copy(), np.full(a.shape, 99)
        ia, ja, ib, jb = self.cell[a] // N.NY, self.cell[a] % N.NY, self.cell[b] // N.NY, self.cell[b] % N.NY
        dx, dy = abs(ib - ia), abs(jb - ja)
        kx, ky = np.where(ib > ia, 0, 1), np.where(jb > ja, 2, 3)
        nx, ny = np.zeros_like(cur), np.zeros_like(cur)
        for s in range(int((dx + dy).max(initial=0))):
            go = (cur >= 0) & (nx + ny < dx + dy)
            xstep = (nx + .5) * dy < (ny + .5) * dx
            step = np.where(xstep, kx, ky)
            nxt = self.nb[cur, step]
            nx, ny = nx + (go & xstep), ny + (go & ~xstep)
            cur = np.where(go, nxt, cur)
            inner = go & (cur >= 0) & (nx + ny > 2) & (nx + ny < dx + dy - 2)
            low = np.where(inner, np.minimum(low, self.clear[cur]), low)
        return cur == b, low


def load_grid(path):
    ents = N.parse(path)
    key = CACHE.with_name(f"nav_{hashlib.md5(path.read_bytes()).hexdigest()[:12]}.npz")
    if key.exists():
        d = np.load(key)
        return ents, Grid(*(d[f"c{i}"] for i in range(3))), Grid(*(d[f"o{i}"] for i in range(3)))
    fixed, moving = [[] for _ in range(N.NX * N.NY)], [[] for _ in range(N.NX * N.NY)]
    nav = object.__new__(N.Nav)
    for keys, brushes in ents:
        cn, name = keys["classname"], keys.get("targetname", "")
        if cn == "trigger_hurt":           # barbed wire outside the fence: nobody shall walk there
            for b in brushes:
                nav.add(fixed, [(n, d + (400 if n[2] > .99 else 0), t) for n, d, t in b])
            continue
        if cn.startswith("trigger") or cn == "func_invisible_user" or name in ("truck", "truck_repair"):
            continue                       # the parked truck is turned by its script, see below
        door = cn.startswith("func_door") or name in GATES
        if cn in ("func_static", "func_constructible") and not door and name not in ALWAYS_SOLID:
            continue
        for b in brushes:
            if not b or "origin" in b[0][2]:
                continue
            if door:
                nav.add(moving, b)
            elif cn == "func_explosive" or name in ALWAYS_SOLID:
                nav.add(fixed, b)
            elif not (any(k in b[0][2] for k in N.NONSOLID) and "clipweap" not in b[0][2]) and not all("common/clipmissile" in f[2] for f in b):
                nav.add(fixed, b)
    x, y = truck.nodes()[0][0]
    box = [(np.array(n, float), d, "") for n, d in (((1, 0, 0), x + 60), ((-1, 0, 0), 60 - x), ((0, 1, 0), y + 4), ((0, -1, 0), 284 - y), ((0, 0, 1), 110.), ((0, 0, -1), -1.))]
    nav.add(moving, box)

    def nodes(parts):
        z, ceil, cell = [], [], []
        for c in range(N.NX * N.NY):
            top = None
            for a, b in sorted(sum((p[c] for p in parts), [])):
                if top is not None and a >= top + 72:
                    z.append(top); ceil.append(a); cell.append(c)
                top = b if top is None else max(top, b)
            if top is not None:
                z.append(top); ceil.append(1e9); cell.append(c)
        return np.array(z), np.array(ceil), np.array(cell)
    c, o = nodes([fixed, moving]), nodes([fixed])
    key.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(key, **{f"c{i}": v for i, v in enumerate(c)}, **{f"o{i}": v for i, v in enumerate(o)})
    return ents, Grid(*c), Grid(*o)


class Sight:
    """Line of sight against all opaque brushes of the map."""

    def __init__(self, ents):
        br = [b for k, bs in ents if k["classname"] in ("worldspawn", "func_group", "func_explosive") for b in bs
              if b and not any(t in b[0][2] for t in ("common/", "fence", "glass", "razorwire", "/fog", "sky"))]
        m = max(map(len, br))
        self.n, self.d = np.zeros((len(br), m, 3)), np.full((len(br), m), 1e9)
        for i, b in enumerate(br):
            self.n[i, :len(b)], self.d[i, :len(b)] = [f[0] for f in b], [f[1] for f in b]

    def free(self, p, q):
        p, q = np.asarray(p, float), np.asarray(q, float)
        a, b = self.n @ p - self.d, self.n @ (q - p)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = -a / b
        lo = np.where(b < -1e-9, t, 0).max(1)
        hi = np.where(b > 1e-9, t, 1).min(1)
        out = ((abs(b) <= 1e-9) & (a > 0)).any(1)
        return not ((np.maximum(lo, 0) < np.minimum(hi, 1) - 1e-6) & ~out).any()


# --- waypoints -------------------------------------------------------------------
class Net:
    def __init__(self, ents, closed, opened):
        self.ents, self.g, self.o = ents, closed, opened
        self.pos, self.node, self.radius, self.flags, self.name, self.fixed = [], [], [], [], [], []
        self.links = defaultdict(dict)                 # a -> {b: length}
        _, c = connected_components(self.nbmatrix(), directed=False)
        self.comp, self.size = c, np.bincount(c)[c]

    def add(self, k, radius=None, flags=0, name="", pos=None):
        """Waypoint on a standing position of the closed grid (or at a free position)."""
        if k is not None and pos is None:
            if not name and not flags and k in self.node:
                return self.node.index(k)
            pos = (self.g.x[k], self.g.y[k], self.g.z[k])
        self.pos.append(np.array(pos, float))
        self.node.append(-1 if k is None else k)
        self.radius.append(radius)
        self.flags.append(flags)
        self.name.append(name)
        return len(self.pos) - 1

    def link(self, a, b, both=True):
        d = float(np.linalg.norm(self.pos[a] - self.pos[b]))
        self.links[a][b] = d
        if both:
            self.links[b][a] = d

    def matrix(self, blocked=()):
        a, b, v = [], [], []
        for i, t in self.links.items():
            for j, d in t.items():
                if i not in blocked and j not in blocked:
                    a.append(i); b.append(j); v.append(max(d, 1))
        n = len(self.pos)
        return coo_matrix((v, (a, b)), shape=(n, n)).tocsr()

    # portals: everything that opens
    def portals(self):
        groups = []
        for keys, brushes in self.ents:
            name = keys.get("targetname", "")
            if keys["classname"].startswith("func_door") or name in GATES:
                lo, hi = bounds(brushes)
                for g in groups:
                    if (g[1] <= hi + 8).all() and (g[2] >= lo - 8).all():
                        g[1], g[2] = np.minimum(g[1], lo), np.maximum(g[2], hi)
                        break
                else:
                    groups.append([name, lo, hi, keys["classname"]])
        self.portal = {}
        for i, (name, lo, hi, cn) in enumerate(groups):
            swing = cn == "func_door_rotating"
            n = 0 if hi[0] - lo[0] < hi[1] - lo[1] else 1
            mid, floor, t = (lo + hi) / 2, lo[2], np.eye(3)[n]
            wide = (hi - lo)[1 - n]
            flag = CLOSED if name in GATES + ("vault_door", "hof_door") else 0 if swing else AXIS
            label = name or f"door_{i}"
            lanes = (-88, 0, 88) if wide > 250 else (0,)
            for q, off in enumerate(lanes):
                c = mid + np.eye(3)[1 - n] * off
                ends = []
                for s in (-1, 1):
                    for d in ((60, 72, 52, 44, 36, 28) if swing else (52, 44, 60, 36, 28)):
                        p = c + t * s * (d + (hi - lo)[n] / 2)
                        k = self.g.at((p[0], p[1], floor), 40, 1)
                        ko, m = self.o.at((p[0], p[1], floor), 40, 1), self.o.at((c[0], c[1], floor), 40, 1)
                        if None not in (k, ko, m) and self.o.walk([ko, m], [m, ko])[0].all():
                            ends.append((k, m))
                            break
                if len(ends) < 2:
                    print("  portal without room on both sides:", label, mid)
                    continue
                m = ends[0][1]
                tag = f"{label}_{q}" if len(lanes) > 1 else label
                a, b = (self.add(k, 12, DOOR if cn.startswith("func_door") else 0, f"{tag}_{s}") for (k, _), s in zip(ends, "ab"))
                x = self.add(None, 12, flag | (DOOR if cn.startswith("func_door") else 0), tag, (self.o.x[m], self.o.y[m], self.o.z[m]))
                self.link(a, x); self.link(x, b)
                self.portal.setdefault(label, []).append(x)

    def ladders(self):
        """Bottom and top point of every ladder brush; the top one hangs at the upper end."""
        for keys, brushes in self.ents:
            for b in brushes:
                if not b or "ladder" not in b[0][2]:
                    continue
                lo, hi = bounds([b])
                c = (lo + hi) / 2
                across = (1, 3) if hi[0] - lo[0] < hi[1] - lo[1] else (3, 1)      # rather in front of it than beside it
                near = lambda z, up, down, r: sorted((np.hypot(*(np.array([self.g.x[k], self.g.y[k]]) - c[:2]) * across), k)
                                                     for k in self.around(c, r) if z - down <= self.g.z[k] <= z + up)
                foot, head = near(lo[2], 24, 24, 80), near(hi[2], 40, 64, 80)
                n = int(np.argmin((hi - lo)[:2]))                       # not through the wall it hangs on
                foot = [q for q in foot if abs((self.g.x[q[1]], self.g.y[q[1]])[n] - c[n]) < (hi - lo)[n] / 2 + 36]
                if not foot or not head:
                    print("  ladder without foot or head:", lo, hi)
                    continue
                # the head is the floor the ladder leads to, not the parapet on the way
                f, h = foot[0][1], next((k for _, k in head if self.size[k] > 2000), head[0][1])
                if self.size[f] < 300:
                    continue                    # a tree stand nobody can walk to
                # climb with the back to the free side, body touching the ladder
                way = np.eye(3)[n] * (1 if (self.g.x[f], self.g.y[f])[n] < c[n] else -1)
                side = 1 - n
                stand = (self.g.x[f], self.g.y[f])[side]
                if min(hi[side], stand + 18) - max(lo[side], stand - 18) < 16:
                    print(f"  ladder at {c.round()} overlaps its standing place by less than 16 units, not used")
                    continue
                at = c - way * ((hi - lo)[n] / 2 + 18)
                over = self.g.z[h] <= hi[2] - 24                        # a parapet: only the way up works
                rain = c[1] > L.BY + L.BL and hi[2] > Z[2]
                name = f"ladder_{round(c[0])}_{round(c[1])}"
                a = self.add(None, 10, CLIMB | (CLOSED if rain else 0), "rain_pipe" if rain else name, (at[0], at[1], self.g.z[f]))
                self.node[a] = f
                q = at + way * 8
                t = self.add(None, 12, CLIMB, "", (q[0], q[1], hi[2] + 2 if over else self.g.z[h] + 4))
                self.link(a, t, both=False)
                if over:
                    e = self.add(h, 14)
                    m = c + way * 24
                    m = self.add(None, 14, 0, "", (m[0], m[1], hi[2] + 4))
                    self.link(t, m, both=False)
                    self.link(m, e, both=False)
                else:
                    # up: the bot ends standing on the ladder and steps aside; down: it walks into the hole
                    beside = []
                    for k in self.around(c, 110):
                        v = abs(np.array([self.g.x[k], self.g.y[k]]) - at[:2])
                        if -20 < self.g.z[k] - hi[2] < 20 and (v[side] > 34 or v[n] > 60):
                            beside.append((self.size[k] <= 2000, np.hypot(v[side], 2 * v[n]), k))
                    e = self.add(min(beside)[2] if beside else h, 12)
                    m = at + way * 4
                    m = self.add(None, 14, 0, "", (m[0], m[1], hi[2]))
                    d = at - way * 12
                    d = self.add(None, 14, 0, "", (d[0], d[1], self.g.z[f]))
                    self.link(t, m, both=False)
                    self.link(m, e, both=False)
                    self.link(e, d, both=False)
                    self.link(d, a)
                if rain:
                    self.portal["rain_pipe"] = [a]
                out = [k for d, k in sorted((np.hypot(self.g.x[k] - self.g.x[f], self.g.y[k] - self.g.y[f]), k) for k in self.around(c, 140)
                                            if abs(self.g.z[k] - self.g.z[f]) < 20) if d > 48 and self.g.walk([f], [k])[0][0]]
                if out:
                    self.link(self.add(out[0], 16), a)

    def around(self, c, r):
        i0, i1 = int((c[0] - r - N.X0) // CELL), int((c[0] + r - N.X0) // CELL)
        j0, j1 = int((c[1] - r - N.Y0) // CELL), int((c[1] + r - N.Y0) // CELL)
        return [k for i in range(max(i0, 0), min(i1, N.NX - 1) + 1)
                for k in range(self.g.first[i * N.NY + max(j0, 0)], self.g.first[i * N.NY + min(j1, N.NY - 1) + 1])]

    def reach(self, k):
        """Spacing of the waypoints: dense inside, wide in the valley."""
        x, y = self.g.x[k] - L.BX, self.g.y[k] - L.BY
        if -100 < x < L.BW + 60 and -60 < y < L.BL + 60:
            return 176
        return 260 if L.C[0] < self.g.x[k] < L.C[2] and L.C[1] < self.g.y[k] < L.C[3] else 400

    def cover(self, seeds):
        g = self.g
        for p in seeds:
            k = g.at(p, clear=1)
            if k is None:
                print("  seed not walkable:", np.round(p))
            else:
                self.add(k)
        # only ground that belongs to the game: connected to a seed and near the roads
        use = [k for k in self.node if k >= 0]
        roads = np.vstack([np.array([L.sketch(*p, lim=9e9) for p in r]) for r in L.ROADS.values()])
        dense = []
        for r in L.ROADS.values():
            pts = [L.sketch(*p, lim=9e9) for p in r]
            for a, b in zip(pts, pts[1:]):
                n = max(1, int(math.dist(a, b) // 64))
                dense += [np.add(a, np.subtract(b, a) * i / n) for i in range(n)]
        dist = cKDTree(np.array(dense + list(roads))).query(np.c_[g.x, g.y])[0]
        want = np.isin(self.comp, np.unique(self.comp[use]))
        inside = (g.x > L.C[0] - 400) & (g.x < L.C[2] + 400) & (g.y > L.C[1] - 400) & (g.y < L.C[3] + 400)
        camp = np.min([np.hypot(g.x - s[0], g.y - s[1]) for s in L.SPAWN.values()], 0) < 700
        want &= inside | camp | (dist < 420)
        self.area = want.copy()
        want &= g.clear >= 1
        for k in list(self.node):
            if k >= 0:
                self.mark(k, want)
        order = np.nonzero(want)[0]
        for k in order[np.lexsort((order, -np.minimum(g.clear[order], 8)))]:
            if want[k]:
                self.add(k)
                self.mark(k, want)

    def mark(self, k, want):
        r = self.reach(k)
        t = np.array([q for q in self.around((self.g.x[k], self.g.y[k]), r) if want[q]], int)
        if len(t):
            ok, low = self.g.walk(np.full(len(t), k), t)
            want[t[ok & (low >= 1)]] = False
        want[k] = False

    def nbmatrix(self, weight=False):
        n = len(self.g.z)
        a, k = np.nonzero(self.g.nb >= 0)
        b = self.g.nb[a, k]
        v = CELL * (1 + 3 / (1 + self.g.clear[b])) if weight else np.ones(len(a))
        return coo_matrix((v, (a, b)), shape=(n, n)).tocsr()

    def connect(self):
        g = self.g
        ids = [i for i, k in enumerate(self.node) if k >= 0]
        xy = np.array([self.pos[i][:2] for i in ids])
        for a, b in cKDTree(xy).query_pairs(620):
            i, j = ids[a], ids[b]
            if j in self.links[i] or np.hypot(*(xy[a] - xy[b])) > 1.55 * min(self.reach(self.node[i]), self.reach(self.node[j])):
                continue
            ok, low = g.walk([self.node[i], self.node[j]], [self.node[j], self.node[i]])
            if ok.all() and low.min() >= 1:
                self.link(i, j)
        self.prune()
        # corners: neighbours in the grid that the links do not join directly
        mat = self.nbmatrix(True)
        for turn in range(4):
            ids = np.array([i for i, k in enumerate(self.node) if k >= 0])
            src = np.array([self.node[i] for i in ids])
            d, pred, own = dijkstra(mat, indices=src, min_only=True, return_predecessors=True, limit=2500)
            of = {int(self.node[i]): int(i) for i in ids}
            a, k = np.nonzero(g.nb >= 0)
            b = g.nb[a, k]
            m = np.isfinite(d[a]) & np.isfinite(d[b]) & (own[a] < own[b]) & self.area[a] & self.area[b]
            a, b = a[m], b[m]
            best = {}
            for p, q, c in zip(a, b, d[a] + d[b]):
                e = (of[int(own[p])], of[int(own[q])])
                if e not in best or c < best[e][0]:
                    best[e] = c, p, q
            graph = dijkstra(self.matrix(), indices=ids, limit=3000)
            row = {int(i): r for r, i in enumerate(ids)}
            added = 0
            for (i, j), (c, p, q) in sorted(best.items(), key=lambda t: t[1][0]):
                path = [p]
                while pred[path[-1]] >= 0: path.append(pred[path[-1]])
                path = path[::-1] + [q]
                while pred[path[-1]] >= 0: path.append(pred[path[-1]])
                real = len(path) * CELL * 0.85
                if graph[row[i], j] <= max(1.4 * real, real + 90):
                    continue
                pts, s = [path[0]], 0
                while s < len(path) - 1:
                    e = len(path) - 1
                    ends = np.arange(s + 1, len(path))
                    t = np.array(path)[ends]
                    f, low1 = g.walk(np.full(len(t), path[s]), t)
                    r, low2 = g.walk(t, np.full(len(t), path[s]))
                    floor = min(1, min(g.clear[path[s]], 1))
                    good = np.nonzero(f & r & (np.minimum(low1, low2) >= floor))[0]
                    good = good if len(good) else np.nonzero(f & r)[0]
                    e = int(ends[good[-1]]) if len(good) else s + 1
                    pts.append(path[e]); s = e
                chain = [i] + [self.add(int(t)) for t in pts[1:-1]] + [j]
                for u, v in zip(chain, chain[1:]):
                    if u != v and v not in self.links[u]:
                        self.link(u, v); added += 1
            print(f"  corner pass {turn + 1}: {added} links, {len(self.pos)} waypoints")
            if not added:
                break

    def prune(self):
        """Drop links that only repeat a walk over a third waypoint."""
        for a in list(self.links):
            for b, d in sorted(self.links[a].items(), key=lambda t: -t[1]):
                if len(self.links[a]) > 3 and len(self.links[b]) > 3 and self.name[a] + self.name[b] == "" and \
                        any(b in self.links[c] and e + self.links[c][b] < 1.06 * d for c, e in self.links[a].items() if c != b):
                    del self.links[a][b], self.links[b][a]

    def finish(self):
        for i, k in enumerate(self.node):
            if self.radius[i] is None:
                self.radius[i] = int(np.clip(self.g.clear[k] * CELL * 0.6, 12, 40 if self.reach(k) == 176 else 90))

    def nearest(self, p, tol=60):
        d = [math.hypot(q[0] - p[0], q[1] - p[1]) + (0 if abs(q[2] - p[2]) < tol else 1e6) for q in self.pos]
        return int(np.argmin(d))


def write_way(net, path):
    """Waypoint file version 9: header, 255 bytes of comment, world bounds, then the
    waypoints with an option byte and 7-bit integers whose last byte has the top bit set."""
    def num(v):
        out = bytearray()
        while v > 127:
            out.append(v & 127)
            v >>= 7
        out.append(v | 128)
        return bytes(out)
    p = np.array(net.pos)
    text = f"{NAME} {L.VERSION}, generated by generators/bots.py".encode()
    out = bytearray(struct.pack("<BI", 9, len(p)) + text.ljust(264, b"\0"))
    out += struct.pack("<6f", *(p[:, :2].min(0) - 512), -65535, *(p[:, :2].max(0) + 512), 65535)
    for i, q in enumerate(net.pos):
        opt = (1 if net.flags[i] else 0) | (2 if net.name[i] else 0) | 8
        out += struct.pack("<B3f", opt, q[0], q[1], N.lower_z(q[2] + ORIGIN))
        if net.flags[i]:
            out += num(net.flags[i])
        out.append(min(int(net.radius[i]), 255))
        if net.name[i]:
            out += num(len(net.name[i])) + net.name[i].encode()
        out += num(len(net.links[i]))
        for j in sorted(net.links[i]):
            out += num(2 * (j - i) if j > i else 2 * (i - j) - 1)
    path.write_bytes(out)


# --- goals -----------------------------------------------------------------------
def vec(p):
    return "Vec3({:.3f}, {:.3f}, {:.3f})".format(*(float(q) for q in p))


def place(p):
    """A position in the game, see tools/lower.py. Directions and offsets go through vec()."""
    return vec((p[0], p[1], N.lower_z(p[2])))


def gm(value, tab=1):
    t = "\t" * tab
    if isinstance(value, dict):
        return "\n" + t + "{\n" + "".join(f"{t}\t{k} = {place(v) if k == "Position" else gm(v, tab + 1)},\n" for k, v in value.items()) + t + "}"
    if isinstance(value, list):
        return "\n" + t + "{\n" + "".join(f"{t}\t{gm(v, tab + 1)},\n" for v in value) + t + "}"
    if isinstance(value, np.ndarray):
        return vec(value)
    return f'"{value}"' if isinstance(value, str) else str(value)


class Goals:
    def __init__(self, net, sight):
        self.net, self.sight, self.all = net, sight, {}
        self.p = np.array(net.pos)
        self.ground = [(b, *bounds([b])) for k, bs in net.ents if k["classname"] in ("worldspawn", "func_group") for b in bs if b and "/terrain" in " ".join(f[2] for f in b)]

    def put(self, name, pos, look=None, **k):
        v = {}
        if look is not None:
            d = np.asarray(look, float) - (np.asarray(pos) + (0, 0, EYE))
            v["AimVectors"] = [d / np.linalg.norm(d)]
        v["Position"] = np.asarray(pos, float)
        self.all[name] = v | k

    def landmine_ground(self, p):
        """Mines need the terrain shaders (surfaceparm landmine)."""
        q = np.array([p[0], p[1], p[2]])
        for b, lo, hi in self.ground:
            if lo[0] <= q[0] <= hi[0] and lo[1] <= q[1] <= hi[1] and all(n @ q - d < 24 for n, d, _ in b) and all(n @ (q - (0, 0, 40)) - d < 24 for n, d, _ in b):
                return True
        return False

    def spots(self, target, lo, hi, n, closed=(), watch=None, ok=None):
        """n waypoints in walking distance lo..hi of the target that see it, spread out."""
        net = self.net
        blocked = {i for c in closed for i in net.portal[c]}
        d = dijkstra(net.matrix(blocked), indices=net.nearest(target))
        look = np.asarray(target if watch is None else watch, float) + (0, 0, 40)
        c = [i for i in np.nonzero((d >= lo) & (d <= hi))[0] if not net.flags[i] and not net.name[i] and net.node[i] >= 0
             and (ok is None or ok(self.p[i])) and self.sight.free(self.p[i] + (0, 0, EYE), look)]
        out = []
        while c and len(out) < n:
            i = max(c, key=lambda i: (min([np.linalg.norm(self.p[i] - self.p[j]) for j in out] or [0]), -abs(d[i] - (lo + hi) / 2)))
            if out and min(np.linalg.norm(self.p[i] - self.p[j]) for j in out) < 70:
                break
            out.append(i)
            c.remove(i)
        return [self.p[i] for i in out], look

    def group(self, prefix, target, lo, hi, n, **k):
        pts, look = self.spots(target, lo, hi, n, **k)
        for i, p in enumerate(pts):
            self.put(f"{prefix}_{i + 1}", p, look)
        if len(pts) < n:
            print(f"  {prefix}: {len(pts)} of {n} places")


TX, TY = 704, 896                                      # uplink terminal, front edge y
USE = {                                                # where a player stands to work on an objective
    "PLANT_Main_Gate": [np.array([x, L.C[1] - 64, 0.]) for x in (-64, 64)],
    "PLANT_Rear_Turnstile": [np.array([sum(L.BREACH_N) / 2, L.C[3] + 84, 0.])],
    "PLANT_Drainage_Culvert": [np.array([sewer.MOUTH_X - 26, sum(L.BREACH_W) / 2, float(sewer.bed(64))])],
    "PLANT_Sewer_Grate": [np.array([sewer.END - 74, sewer.YM, float(sewer.F)])],
    "BUILD_Sewer_Barricade": [np.array([sewer.END + 58, sewer.YM, float(sewer.F)])],
    "PLANT_Sewer_Barricade": [np.array([sewer.END - 74, sewer.YM, float(sewer.F)])],
    "BUILD_Mantrap_Card_Reader": [w(L.CORE_X + 52, 1052, 0)],
    "PLANT_Power_Distribution": [w(690, 292, -1), w(734, 292, -1)],
    "BUILD_Uplink_Terminal": [w(TX, TY + 56, 3)],
    "PLANT_Uplink_Terminal": [w(TX, TY + 60, 3)],
    "BUILD_Command_Post": [w(G.CP[0] + 58, G.CP[1], 0)],
    "PLANT_Command_Post": [w(G.CP[0] + 66, G.CP[1], 0)],
}
FLAG, TAPES = w(930, 1500, 1), w(1080, 1850 - 46, -1)
CARD, SLOT = w(G.CARD[0] + 34, G.CARD[1], 1), w(1088, B.VAULT[1] - 40, -1)
PLAQUE = [w(B.HOF2[2] - 46 - 46, y, 2) for y in (860, 1050, 1240)]
TRUCK = truck.nodes()[0][0]
LOAD = np.array([TRUCK[0], TRUCK[1] + 72, 0.])
ESCORT = [(-70, 0), (-60, 60), (-60, -60), (50, 104), (50, -104), (170, 104), (170, -104)]     # in the truck's own axes
PERIM, INNER = ("main_gate", "rear_fence", "culvert_grate"), ("mantrap_a", "mantrap_b", "sec_n", "sec_s", "tunnel_door", "rain_pipe")
LOCKED = ("vault_door", "hof_door")


def seeds(ents, land):
    out = [p for u in USE.values() for p in u] + [FLAG + (0, 44, 0), CARD, SLOT, TAPES, LOAD, w(TX, TY + 72, 3), *PLAQUE]
    out += [np.array(p, float) for p in N.PLACES.values()]
    for k, _ in ents:
        if k["classname"] in ("team_CTF_redspawn", "team_CTF_bluespawn"):
            p = np.array(k["origin"].split(), float) - (0, 0, 28)
            if all(np.linalg.norm(p - q) > 90 for q in out):
                out.append(p)
    for r in L.ROADS.values():
        p = np.array([L.sketch(*q) for q in r])
        for a, b in zip(p, p[1:]):
            n = max(1, round(math.dist(a, b) / 330))
            out += [ground(land, a + (b - a) * i / n) for i in range(n)]
    return out + [ground(land, c) for c in L.PATHS.values()]


def ground(land, p):
    return np.array([p[0], p[1], land.z_at(p[0], p[1])], float)


def make_goals(net, sight, land):
    g = Goals(net, sight)
    shut = PERIM + INNER + LOCKED
    yard = lambda p: L.C[0] < p[0] < L.C[2] and L.C[1] < p[1] < L.C[3] and p[2] < 90
    gate_in, gate_out = np.array([0., L.C[1] + 80, 0]), np.array([0., L.C[1] - 80, 0])
    rear_in, rear_out = np.array([256., L.C[3] - 90, 0]), np.array([256., L.C[3] + 120, 0])
    reader = USE["BUILD_Mantrap_Card_Reader"][0]
    power, term = USE["PLANT_Power_Distribution"][0], w(TX, TY + 100, 3)
    in_front = w((B.OBJ2[0] + B.OBJ2[2]) / 2, B.OBJ2[1] - 10, -1)
    vault = w(1088, B.VAULT[1] - 60, -1)
    a = dish.AREA
    on_roof = lambda p: abs(p[2] - Z[3]) < 60
    hold = lambda p: on_roof(p) and a[0] + 40 < p[0] - L.BX < a[2] - 40 and a[1] + 40 < p[1] - L.BY < a[3] - 40
    # Axis
    g.group("DEFEND_gate", gate_in, 250, 1300, 6, closed=shut, ok=yard)
    g.group("DEFEND_rear", rear_in, 200, 1100, 3, closed=shut, ok=yard)
    g.group("DEFEND_culvert", np.array([-1504., -100, sewer.F]), 180, 1000, 2, closed=shut, ok=lambda p: p[2] < -90 and p[0] < L.BX + 500)
    g.group("DEFEND_mantrap", reader, 90, 900, 6, closed=INNER + LOCKED, watch=reader)
    g.group("DEFEND_control", FLAG, 120, 900, 5)
    g.group("DEFEND_card", CARD, 60, 500, 3)
    g.group("DEFEND_power", power, 120, 900, 5, watch=in_front)
    g.group("DEFEND_vault", vault, 100, 900, 4)
    g.group("DEFEND_uplink", term, 100, 1200, 6, ok=on_roof)
    g.group("DEFEND_plaques", PLAQUE[1], 150, 1100, 4)
    g.group("DEFEND_truck", LOAD, 250, 1500, 6, ok=yard)
    # Allies
    g.group("ATTACK_gate", gate_out, 200, 1400, 6, closed=shut)
    g.group("ATTACK_rear", rear_out, 150, 1000, 2, closed=shut)
    g.group("ATTACK_mantrap", reader, 80, 800, 5, closed=INNER + LOCKED)
    g.group("ATTACK_control", FLAG, 100, 800, 4)
    g.group("ATTACK_power", power, 100, 800, 4, watch=in_front)
    g.group("ATTACK_vault", vault, 80, 800, 3)
    g.group("ATTACK_hold", term, 30, 900, 6, ok=hold)
    g.group("ATTACK_truck", LOAD, 150, 1200, 5, ok=yard)
    # the road of the truck behind the gate, one place for each side
    mid = np.array(truck.nodes()[0])
    for i in range(8, truck.segments() - 2, 5):
        k = net.nearest(ground(land, mid[i]))
        ahead = ground(land, mid[i - 2])
        g.group(f"DEFEND_road{i}", net.pos[k], 150, 900, 2, watch=ahead)
    g.put("CAPPOINT_Uplink_Terminal", w(TX, TY + 60, 3))
    g.put("CAPPOINT_Truck", LOAD)
    g.put("CAPPOINT_Vault_Reader", SLOT)
    g.put("ESCORT_truck", LOAD, Offsets=[np.array([x, y, 0.]) for x, y in ESCORT], Vehicle="MOVER_truck")
    # long range: tree stands of the Allies, watchtower of the Axis
    stands = [i for i in range(len(net.pos)) if net.flags[i] & CLIMB and not net.name[i]]
    n = 0
    for i in stands:
        top = next((j for j in net.links[i] if not net.flags[j]), None)
        if top is None:
            continue
        p = net.pos[top]
        if not (L.C[0] - 200 < p[0] < L.C[2] + 200 and L.C[1] - 200 < p[1] < L.C[3] + 200):
            seen = [t for t in (gate_in, rear_in, np.array([400., 650, 0]), np.array([700., -300, 0])) if sight.free(p + (0, 0, EYE), t + (0, 0, 50))]
            if seen:
                n += 1
                g.put(f"SNIPE_stand_{n}", p, seen[0] + (0, 0, 50))
    tower = np.array([L.TOWER[0], L.TOWER[1], G.TOWER_Z], float)
    g.put("SNIPE_tower", tower + (30, 0, 0), rear_out + (0, 0, 40))
    # artillery: targets in the open, callers that see them
    for name, team, pts in (("yard", 0, [np.array([0., -700, 0]), np.array([400., -900, 0])]), ("road", 1, [gate_out - (0, 350, 0), rear_out + (0, 300, 0)])):
        for i, t in enumerate(pts):
            t = net.pos[net.nearest(ground(land, t))] * (0, 0, 1) + t * (1, 1, 0)
            inside = (lambda p: yard(p) or p[2] > Z[2]) if team else (lambda p: not (L.C[0] - 60 < p[0] < L.C[2] + 60 and L.C[1] - 60 < p[1] < L.C[3] + 60))
            c = [q for k, q in enumerate(net.pos) if not net.flags[k] and net.node[k] >= 0 and inside(q) and 700 < np.linalg.norm(q - t) < 3200
                 and sight.free(q + (0, 0, EYE), t + (0, 0, 30))]
            if c:
                g.put(f"ARTILLERY_S_{name}_{i + 1}", t + (0, 0, 30))
                g.put(f"CALLARTILLERY_{name}_{i + 1}", min(c, key=lambda q: np.linalg.norm(q - t)))
            else:
                print("  no artillery observer for", name, i + 1)
    # mines only stick in the ground of the terrain shaders
    for name, c in (("gate", gate_in), ("rear", rear_in)):
        d = [q for k, q in enumerate(net.pos) if yard(q) and not net.flags[k] and not net.name[k] and np.linalg.norm(q - c) < 700 and g.landmine_ground(q)]
        for i, q in enumerate(sorted(d, key=lambda q: np.linalg.norm(q - c))[:2]):
            g.put(f"PLANTMINE_{name}_{i + 1}", q)
    return g


# --- map script --------------------------------------------------------------------
SCRIPT = """// wf_falkenstein - Omni-Bot map script
// generated by generators/bots.py - do not edit
//
// Stages: perimeter (gate, turnstile or culvert) -> mantrap -> Control Room and
// Power Distribution -> Tape Vault -> uplink on the roof -> plaques and truck.

global Map =
{
	Quiet = true,
	Perimeter = false,		// a way into the yard is open
	Mantrap = false,		// the building is open
	Noc = false,			// Allies hold the Control Room
	Power = false,			// power distribution destroyed
	Card = false,			// key card used
	Vault = false,
	Stolen = false,			// tapes taken at least once
	Sending = false,		// tapes delivered
	Terminal = true,		// terminal intact
	Finale = false,
	Driving = false,		// all plaques loaded
	Gate = false,			// which ways into the yard are open
	Rear = false,
	Culvert = false,
	Slots = {},				// game id of an allied bot -> its number in the team
	NumSlots = 1,			// an empty entry counts as 0
	Spot = {},				// game id -> spawn point it uses

	// one defender stays an engineer for the command post, mines and defusing
	Roles =
	{
		AXIS = { DEFENDER1 = { numbots = 1, crucialClass = CLASS.ENGINEER, }, },
		ALLIES = { ATTACKER1 = { numbots = 2, crucialClass = { CLASS.ENGINEER, CLASS.ENGINEER }, }, },
	},

	On = function( team, goals ) { SetAvailableMapGoals( team, true, goals ); },
	Off = function( team, goals ) { SetAvailableMapGoals( team, false, goals ); },

	// lock or unlock the named waypoints in doors and gates
	Flag = function( waypoints, flag, on )
	{
		foreach ( wp in waypoints ) { Wp.SetWaypointFlag( wp, flag, on ); }
	},

	Open = function( waypoints, flag ) { Map.Flag( waypoints, flag, false ); },

	Log = function( text )
	{
		print( "FALKENBOT " + ToInt( ETUtil.GetTimeElapsed() ) + " " + text );
	},

	// Allies start from all four roads (1 southwest, 2 northwest, 3 northeast, 4 southeast) and later
	// only near an open way in. With the Control Room in their hands the game chooses (0).
	SpawnPoints = function()
	{
		if ( Map.Noc ) { return { 0 }; }
		if ( !Map.Perimeter ) { return { 1, 3, 4, 2 }; }
		if ( Map.Gate && Map.Rear ) { return { 1, 3, 4, 2 }; }
		if ( Map.Rear ) { return { 3, 2 }; }
		if ( Map.Gate ) { return { 1, 4 }; }
		return { 1, 2 };
	},

	Spread = function()
	{
		while ( 1 )
		{
			spots = Map.SpawnPoints();
			n = tableCount( spots );
			foreach ( bot in BotTable )
			{
				if ( bot.GetTeam() == TEAM.ALLIES )
				{
					id = bot.GetGameId();
					if ( Map.Slots[ id ] == null )
					{
						Map.Slots[ id ] = Map.NumSlots;
						Map.NumSlots = Map.NumSlots + 1;
					}
					want = spots[ ( Map.Slots[ id ] - 1 ) % n ];
					if ( Map.Spot[ id ] != want )
					{
						Map.Spot[ id ] = want;
						bot.ChangeSpawnPoint( want );
						Map.Log( "spawn point " + want + " for bot " + id );
					}
				}
			}
			sleep( 1 );
		}
	},

	// --- stage 1 ---
	Gate_Destroyed = function()
	{
		Map.Open( { "main_gate.*" }, "closed" );
		Map.Off( TEAM.ALLIES, "PLANT_Main_Gate" );
		Map.Gate = true;
		Map.Log( "main gate" );
		Map.Perimeter_Open();
	},

	Turnstile_Destroyed = function()
	{
		Map.Open( { "rear_fence" }, "closed" );
		Map.Off( TEAM.ALLIES, "PLANT_Rear_Turnstile" );
		Map.Rear = true;
		Map.Log( "rear turnstile" );
		Map.Perimeter_Open();
	},

	Culvert_Cleared = function()
	{
		Map.Open( { "culvert_grate" }, "closed" );
		Map.Culvert = true;
		Map.Log( "culvert" );
		// only dynamite opens the grate: mostly one engineer goes on through the sewer while the other one builds the card reader
		if ( RandInt( 1, 4 ) > 1 ) { SetGoalPriority( "PLANT_Sewer_Grate", 0.97, TEAM.ALLIES ); }
		if ( !Map.Power ) { Map.On( TEAM.ALLIES, "PLANT_Sewer_Grate" ); }
	},

	Sewer_Open = function()
	{
		Map.Open( { "sewer_grate" }, "closed" );
		Map.Log( "sewer grate" );
		Map.Off( TEAM.ALLIES, "PLANT_Sewer_Grate" );
		// the sewer ends next to the Power Distribution
		if ( !Map.Power ) { Map.On( TEAM.ALLIES, { "PLANT_Power_Distribution", "ATTACK_power_.*" } ); Map.On( TEAM.AXIS, { "DEFEND_power_.*", "BUILD_Sewer_Barricade" } ); }
	},

	Sewer_Locked = function()
	{
		Map.Flag( { "sewer_grate" }, "closed", true );
		Map.Log( "sewer boarded up" );
		if ( !Map.Power && !Map.Mantrap ) { Map.On( TEAM.ALLIES, "PLANT_Sewer_Barricade" ); }
	},

	Sewer_Blown = function()
	{
		Map.Open( { "sewer_grate" }, "closed" );
		Map.Log( "sewer barricade blown" );
		Map.Off( TEAM.ALLIES, "PLANT_Sewer_Barricade" );
	},

	Perimeter_Open = function()
	{
		if ( Map.Perimeter ) { return; }
		Map.Perimeter = true;

		// the gate stays a target, it is the short way for everybody and the way out for the truck
		SetGoalPriority( "PLANT_Main_Gate", 0.6, TEAM.ALLIES );
		SetGoalPriority( "PLANT_Rear_Turnstile", 0.4, TEAM.ALLIES );
		Map.Off( TEAM.ALLIES, { "ATTACK_gate_.*", "ATTACK_rear_.*", "PLANT_Drainage_Culvert", "SNIPE_stand.*", ".*ARTILLERY.*" } );
		Map.On( TEAM.ALLIES, { "BUILD_Mantrap_Card_Reader", "ATTACK_mantrap_.*" } );

		Map.Off( TEAM.AXIS, { "DEFEND_gate_.*", "DEFEND_rear_.*", "DEFEND_culvert_.*", "SNIPE_tower", ".*ARTILLERY.*", "PLANTMINE_.*" } );
		if ( !Map.Mantrap ) { Map.On( TEAM.AXIS, "DEFEND_mantrap_.*" ); }
	},

	// --- stage 2 ---
	Mantrap_Open = function()
	{
		Map.Mantrap = true;
		Map.Open( { "mantrap_a", "mantrap_b", "sec_n", "sec_s", "tunnel_door", "gate_c" }, "axis" );
		Map.Open( { "rain_pipe" }, "closed" );
		Map.Log( "mantrap" );

		Map.Off( TEAM.ALLIES, { "BUILD_Mantrap_Card_Reader", "ATTACK_mantrap_.*", "PLANT_Rear_Turnstile", "PLANT_Main_Gate" } );
		Map.On( TEAM.ALLIES, { "CHECKPOINT_noc_flag", "ATTACK_control_.*", "BUILD_Command_Post" } );
		Map.Card_On();
		if ( !Map.Power ) { Map.On( TEAM.ALLIES, { "PLANT_Power_Distribution", "ATTACK_power_.*" } ); }

		Map.Off( TEAM.AXIS, "DEFEND_mantrap_.*" );
		Map.On( TEAM.AXIS, { "DEFEND_control_.*", "PLANT_Command_Post" } );
		if ( !Map.Power ) { Map.On( TEAM.AXIS, "DEFEND_power_.*" ); }
	},

	// --- stage 3, any order ---
	Noc_Captured = function()
	{
		Map.Noc = true;
		Map.Log( "control room captured" );
		Map.Off( TEAM.ALLIES, "ATTACK_control_.*" );
	},

	Noc_Reclaimed = function()
	{
		Map.Noc = false;
		Map.Log( "control room reclaimed" );
		if ( !Map.Stolen ) { Map.On( TEAM.ALLIES, "ATTACK_control_.*" ); }
	},

	Power_Destroyed = function()
	{
		Map.Power = true;
		Map.Off( TEAM.ALLIES, { "PLANT_Sewer_Barricade", "PLANT_Sewer_Grate" } );
		Map.Off( TEAM.AXIS, "BUILD_Sewer_Barricade" );
		Map.Perimeter_Open();			// with the basement gates open the sewer is a way into the building
		Map.Open( { "gate_a", "gate_b", "gate_c" }, "axis" );
		Map.Log( "power" );
		Map.Off( TEAM.ALLIES, { "PLANT_Power_Distribution", "ATTACK_power_.*" } );
		Map.Off( TEAM.AXIS, "DEFEND_power_.*" );
		Map.On( TEAM.AXIS, "DEFEND_vault_.*" );
		if ( !Map.Mantrap ) { Map.On( TEAM.ALLIES, { "CHECKPOINT_noc_flag", "ATTACK_control_.*" } ); }
		Map.Card_On();
	},

	// the key card goes from the office to the reader at the vault
	Card_On = function()
	{
		if ( Map.Card ) { return; }
		Map.On( TEAM.ALLIES, { "FLAG_keycard", "CAPPOINT_Vault_Reader" } );
		Map.On( TEAM.AXIS, "DEFEND_card_.*" );
	},

	Card_Taken = function()
	{
		Map.Log( "key card taken" );
		Map.Off( TEAM.AXIS, "DEFEND_card_.*" );
		Map.On( TEAM.AXIS, "DEFEND_vault_.*" );
	},

	Card_Returned = function()
	{
		Map.Log( "key card returned" );
		if ( !Map.Card ) { Map.On( TEAM.AXIS, "DEFEND_card_.*" ); }
	},

	Card_Used = function()
	{
		Map.Card = true;
		Map.Log( "key card used" );
		Map.Off( TEAM.ALLIES, { "FLAG_keycard", "CAPPOINT_Vault_Reader" } );
		Map.Off( TEAM.AXIS, "DEFEND_card_.*" );
	},

	// --- stage 4 ---
	Vault_Open = function()
	{
		Map.Vault = true;
		Map.Open( { "vault_door" }, "closed" );
		Map.Log( "vault" );
		Map.On( TEAM.ALLIES, { "FLAG_tapes", "ATTACK_vault_.*", "CAPPOINT_Uplink_Terminal" } );
		Map.On( TEAM.AXIS, "DEFEND_vault_.*" );
	},

	Tapes_Taken = function()
	{
		if ( !Map.Vault || Map.Sending ) { return; }
		Map.Stolen = true;
		Map.Log( "tapes taken" );
		Map.Off( TEAM.ALLIES, "ATTACK_vault_.*" );
		Map.On( TEAM.ALLIES, "ATTACK_hold_.*" );
		Map.Off( TEAM.AXIS, { "DEFEND_vault_.*", "DEFEND_control_.*" } );
		Map.On( TEAM.AXIS, "DEFEND_uplink_.*" );
	},

	Tapes_Returned = function()
	{
		if ( Map.Sending ) { return; }
		Map.Log( "tapes returned" );
		Map.On( TEAM.ALLIES, "ATTACK_vault_.*" );
		Map.Off( TEAM.ALLIES, "ATTACK_hold_.*" );
		Map.On( TEAM.AXIS, "DEFEND_vault_.*" );
	},

	// --- stage 5 ---
	Uplink_Started = function()
	{
		Map.Log( "uplink established" );
		if ( Map.Sending ) { return; }
		Map.Sending = true;
		Map.Off( TEAM.ALLIES, { "FLAG_tapes", "CAPPOINT_Uplink_Terminal", "ATTACK_vault_.*", "PLANT_Command_Post" } );
		Map.On( TEAM.ALLIES, { "ATTACK_hold_.*", "BUILD_Uplink_Terminal" } );
		// nothing is more important than somebody at the terminal
		SetGoalPriority( "ATTACK_hold_.*", 0.95, TEAM.ALLIES );
		Map.Off( TEAM.AXIS, "DEFEND_vault_.*" );
		Map.On( TEAM.AXIS, { "DEFEND_uplink_.*", "PLANT_Uplink_Terminal" } );
	},

	Terminal_Down = function()
	{
		Map.Terminal = false;
		Map.Log( "terminal destroyed" );
		Map.On( TEAM.ALLIES, "BUILD_Uplink_Terminal" );
	},

	Terminal_Up = function()
	{
		Map.Terminal = true;
		Map.Log( "terminal rebuilt" );
	},

	Half = function() { Map.Log( "transmission 30 s left" ); },

	Transmission_Done = function() { Map.Log( "transmission complete" ); },

	// --- stage 6 ---
	Finale_Start = function()
	{
		Map.Finale = true;
		Map.Sending = true;
		Map.Open( { "main_gate.*", "hof_door" }, "closed" );
		Map.Log( "hall of fame open" );
		Map.Off( TEAM.ALLIES, { "ATTACK_hold_.*", "BUILD_Uplink_Terminal", "CAPPOINT_Uplink_Terminal", "FLAG_tapes" } );
		Map.On( TEAM.ALLIES, { "FLAG_plaque.*", "CAPPOINT_Truck", "ATTACK_truck_.*", "BUILD_Truck" } );
		Map.Off( TEAM.AXIS, { "DEFEND_uplink_.*", "PLANT_Uplink_Terminal", "DEFEND_control_.*", "PLANT_Command_Post" } );
		SetGoalPriority( "CHECKPOINT_noc_flag", 0.94, TEAM.ALLIES );		// the spawn next to the truck
		Util.SetMaxUsersInProgress( 2, "CHECKPOINT_noc_flag" );
		Map.On( TEAM.AXIS, { "DEFEND_plaques_.*", "DEFEND_truck_.*", "PLANT_Truck", "MOUNTMG42_.*" } );
	},

	Plaque_1 = function() { Map.Log( "plaque 1 loaded" ); },
	Plaque_2 = function() { Map.Log( "plaque 2 loaded" ); },

	Truck_Loaded = function()
	{
		Map.Driving = true;
		Map.Log( "plaque 3 loaded" );
		foreach ( bot in BotTable ) { bot.IgnoreTarget( "MOVER_truck", 0.1 ); }
		Map.Off( TEAM.ALLIES, { "FLAG_plaque.*", "CAPPOINT_Truck", "ATTACK_truck_.*" } );
		Map.On( TEAM.ALLIES, "ESCORT_truck" );
		Map.Off( TEAM.AXIS, { "DEFEND_plaques_.*", "PLANT_Truck" } );
		Map.On( TEAM.AXIS, "DEFEND_road.*" );
	},

	Truck_Damaged = function() { Map.Log( "truck damaged" ); },
	Truck_Repaired = function() { Map.Log( "truck repaired" ); },
	Truck_Away = function() { Map.Log( "truck escaped, Allies win" ); },
};

global OnMapLoad = function()
{
@TRIGGERS@
	// where to stand while working on an objective
@USE@
	// locks, opened again by the events above
	Map.Flag( { "main_gate.*", "rear_fence", "culvert_grate", "sewer_grate", "vault_door", "hof_door", "rain_pipe" }, "closed", true );
	Map.Flag( { "mantrap_a", "mantrap_b", "sec_n", "sec_s", "tunnel_door", "gate_a", "gate_b", "gate_c" }, "axis", true );

	Util.SetMaxUsers( 1, { "DEFEND_.*", "ATTACK_.*", "SNIPE_.*", "MOUNTMG42_.*", "BUILD_Command_Post", "PLANT_Command_Post" } );
	// one engineer for each way in
	Util.SetMaxUsersInProgress( 1, { "PLANT_Drainage_Culvert", "PLANT_Rear_Turnstile", "PLANT_Main_Gate" } );
	Util.SetMaxUsersInProgress( 2, { "BUILD_Mantrap_Card_Reader", "FLAG_tapes", "FLAG_keycard", "BUILD_Truck", "PLANT_Power_Distribution" } );
	Util.SetMaxUsersInProgress( 1, { "FLAG_plaque.*", "PLANT_Uplink_Terminal" } );
	Util.SetMaxUsersInProgress( 3, "CHECKPOINT_noc_flag" );
	Util.SetMaxUsers( 6, "ESCORT_truck" );
	Util.SetMaxUsers( 1, "PLANT_Sewer_Grate" );

	SetMapGoalProperties( "ATTACK_.*", { MinCampTime = 8, MaxCampTime = 20 } );
	SetMapGoalProperties( "ATTACK_hold_.*", { MinCampTime = 60, MaxCampTime = 90 } );
	SetMapGoalProperties( "DEFEND_.*", { MinCampTime = 15, MaxCampTime = 35 } );
	SetMapGoalProperties( "MOUNTMG42_.*", { MinCampTime = 20, MaxCampTime = 60 } );

	SetGoalPriority( "PLANT_Main_Gate", 0.9, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Rear_Turnstile", 0.9, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Drainage_Culvert", 0.9, TEAM.ALLIES );
	SetGoalPriority( "BUILD_Mantrap_Card_Reader", 0.95, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Power_Distribution", 0.92, TEAM.ALLIES );
	SetGoalPriority( "CHECKPOINT_noc_flag", 0.85, TEAM.ALLIES );
	SetGoalPriority( "CHECKPOINT_noc_flag", 0.75, TEAM.AXIS );
	SetGoalPriority( "FLAG_.*", 0.93, TEAM.ALLIES );
	SetGoalPriority( "BUILD_Uplink_Terminal", 1.0, TEAM.ALLIES );
	SetGoalPriority( "BUILD_Command_Post", 0.7 );
	SetGoalPriority( "BUILD_Sewer_Barricade", 0.8, TEAM.AXIS );
	SetGoalPriority( "PLANT_Sewer_Grate", 0.91, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Sewer_Barricade", 0.91, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Command_Post", 0.6 );
	// in every third round the engineers go for the sewer first, otherwise it would hardly ever be used
	if ( RandInt( 1, 3 ) == 1 )
	{
		SetGoalPriority( "PLANT_Drainage_Culvert", 0.97, TEAM.ALLIES );
		SetGoalPriority( "PLANT_Sewer_Grate", 0.97, TEAM.ALLIES );
		Map.Log( "plan: sewer" );
	}
	SetGoalPriority( "ATTACK_hold_.*", 0.7, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Uplink_Terminal", 0.9, TEAM.AXIS );
	SetGoalPriority( "PLANT_Truck", 0.8, TEAM.AXIS );
	SetGoalPriority( "BUILD_Truck", 0.95, TEAM.ALLIES );
	SetGoalPriority( "ESCORT_truck", 0.9, TEAM.ALLIES );
	// Omni-Bot walks to the middle of the objective, right into the boards it builds, and gets crushed: stay on the side of the hall
	SetMapGoalProperties( "BUILD_Sewer_Barricade", { PaththroughFunction = function( goal ) { goal.Position = @BOARDS@; } } );
	SetMapGoalProperties( "BUILD_Truck", { Vehicle = "MOVER_truck", Offsets = { @OFFSETS@ } } );

	Util.DisableGoal( ".*", true );
	Map.On( TEAM.ALLIES, { "PLANT_Main_Gate", "PLANT_Rear_Turnstile", "PLANT_Drainage_Culvert", "ATTACK_gate_.*", "ATTACK_rear_.*", "SNIPE_stand.*",
		"ARTILLERY_S_yard.*", "CALLARTILLERY_yard.*", "AMMOCAB_cab_allied.*", "HEALTHCAB_cab_allied.*", "AMMOCAB_cab_noc.*", "HEALTHCAB_cab_noc.*" } );
	Map.On( TEAM.AXIS, { "DEFEND_gate_.*", "DEFEND_rear_.*", "DEFEND_culvert_.*", "SNIPE_tower", "MOUNTMG42_.*", "REPAIRMG42_.*", "PLANTMINE_.*",
		"ARTILLERY_S_road.*", "CALLARTILLERY_road.*", "BUILD_Command_Post", "CHECKPOINT_noc_flag", "AMMOCAB_cab_[bnt].*", "HEALTHCAB_cab_[bnt].*" } );
	thread( Map.Spread );
	Map.Log( "map script loaded" );
};

global OnBotJoin = function( bot )
{
	bot.MaxViewDistance = 2600;		// night and fog
	if ( !Map.Driving ) { bot.IgnoreTarget( "MOVER_truck", 9999 ); }		// the parked truck is no target
};
"""

# announcement (or engine message) -> function of the map script
EVENTS = {
    "The Main Gate has been destroyed!": "Gate_Destroyed",
    "The Rear Turnstile has been blown up!": "Turnstile_Destroyed",
    "The Drainage Culvert has been blown open!": "Culvert_Cleared",
    "The Mantrap is open! The service tunnel has been unlocked as well.": "Mantrap_Open",
    "Allies have captured the Control Room!": "Noc_Captured",
    "Axis have reclaimed the Control Room!": "Noc_Reclaimed",
    "The Sewer Grate has been blown open!": "Sewer_Open",
    "The Axis have boarded up the sewer!": "Sewer_Locked",
    "The Sewer Barricade has been blown up!": "Sewer_Blown",
    "The Power Distribution has been destroyed! The basement gates are open.": "Power_Destroyed",
    "The Key Card has opened lock 1 of the Tape Vault!": "Card_Used",
    "Both locks are off: the Tape Vault door is open!": "Vault_Open",
    "Uplink established! Stay at the terminal: 60 seconds to go.": "Uplink_Started",
    "Transmission: 30 seconds remaining.": "Half",
    "The Uplink Terminal has been destroyed! Allied engineers must rebuild it.": "Terminal_Down",
    "The Uplink Terminal has been rebuilt.": "Terminal_Up",
    "Transmission complete! Project Wolffiles is safe.": "Transmission_Done",
    "The Hall of Fame is open! Carry the three plaques to the Truck in the yard.": "Finale_Start",
    "The first plaque is on the Truck. Two to go!": "Plaque_1",
    "The second plaque is on the Truck. One to go!": "Plaque_2",
    "All plaques are on the Truck! Escort it to the tunnel in the southeast.": "Truck_Loaded",
    "The Truck has been damaged!": "Truck_Damaged",
    "The Truck has been repaired!": "Truck_Repaired",
    "The Truck is through the tunnel. Next stop: the next village!": "Truck_Away",
}
ENGINE_EVENTS = {"Allies have stolen the Master Tapes!": "Tapes_Taken", "Flag returned tapes!": "Tapes_Returned",
                 "Allies have stolen the Key Card!": "Card_Taken", "Flag returned keycard!": "Card_Returned"}


def write_script(path):
    said = (ROOT / "src" / "maps" / f"{NAME}.script").read_text("utf-8")
    for t in EVENTS:
        if f'wm_announce "{t}"' not in said:
            sys.exit(f"bots.py: the map script no longer announces: {t}")
    # Omni-Bot cuts trigger names off after 71 characters
    trig = "".join(f'\tOnTrigger( "{t[:71]}", Map.{f} );\n' for t, f in (EVENTS | ENGINE_EVENTS).items())
    use = "".join(f'\tUtil.AddUsePoint( "{n}", {{ {", ".join(place(q) for q in p)} }} );\n' for n, p in USE.items())
    path.write_text(SCRIPT.replace("@TRIGGERS@", trig).replace("@USE@", use).replace("@BOARDS@", place(USE["BUILD_Sewer_Barricade"][0] + (4, 0, 40))).replace("@OFFSETS@", ", ".join(vec((x, y, 0)) for x, y in ESCORT)), encoding="utf-8", newline="\n")


def check(net):
    """Every objective has to be reachable in the stage it belongs to."""
    def reach(closed, start):
        blocked = {i for c in closed for i in net.portal[c]}
        return dijkstra(net.matrix(blocked), indices=net.nearest(start))
    allied = {f"allied {k}": np.array([*v, 0.]) for k, v in L.SPAWN.items()}
    base = ("base_door_1", "base_door_2", "base_door_3", "hot_door")
    bad = 0

    def test(title, closed, start, targets):
        nonlocal bad
        d = reach(closed, start)
        for n, (p, want) in targets.items():
            got = np.isfinite(d[net.nearest(p)])
            if got != want:
                bad += 1
                print(f"  WRONG [{title}] {n}: {'reachable' if got else 'not reachable'}")
    use = {k: v[0] for k, v in USE.items()}
    out = {k: (use[k], True) for k in ("PLANT_Main_Gate", "PLANT_Rear_Turnstile", "PLANT_Drainage_Culvert")}
    reader = {"reader": (use["BUILD_Mantrap_Card_Reader"], True)}
    from terrain import Terrain
    land = Terrain()
    for n, p in allied.items():
        test("start, " + n, PERIM + INNER + LOCKED + base + ("gate_a", "gate_b", "gate_c"), ground(land, p), out | {"yard": (N.PLACES["yard entrance"], False)})
    p = ground(land, L.SPAWN["SW"])
    for i in range(2):
        test("one way in: " + PERIM[i], PERIM[:i] + PERIM[i + 1:] + INNER + LOCKED + base + ("gate_a", "gate_b", "gate_c"), p, reader | {"control room": (FLAG, False)})
    pw = {"power": (use["PLANT_Power_Distribution"], True)}
    test("one way in: sewer", PERIM[:2] + INNER + LOCKED + base + ("gate_a", "gate_b", "gate_c"), p, pw | {"control room": (FLAG, False)})
    test("sewer, grate shut", ("sewer_grate",) + PERIM[:2] + INNER + LOCKED + base + ("gate_a", "gate_b", "gate_c"), p, {"grate": (use["PLANT_Sewer_Grate"], True), "power": (use["PLANT_Power_Distribution"], False)})
    test("sewer, power gone", PERIM[:2] + INNER + LOCKED + base, p, {"control room": (FLAG, True), "key card": (CARD, True), "vault reader": (SLOT, True)})
    shut = PERIM[1:] + LOCKED + base
    test("mantrap open", shut + ("gate_a", "gate_b"), p, {"flag": (FLAG, True), "key card": (CARD, True), "vault reader": (SLOT, True), "power": (use["PLANT_Power_Distribution"], True), "cp": (use["BUILD_Command_Post"], True),
                                                          "terminal": (use["BUILD_Uplink_Terminal"], True), "tapes": (TAPES, False), "Axis base": (N.PLACES["-2 spawn"], False)})
    test("vault open", PERIM[1:] + ("hof_door",) + base, p, {"tapes": (TAPES, True), "plaque": (PLAQUE[0], False)})
    test("vault to roof", PERIM[1:] + ("hof_door",) + base, TAPES, {"terminal": (use["BUILD_Uplink_Terminal"], True)})
    test("finale", PERIM[1:] + base, w(TX, TY + 60, 3), {f"plaque {i}": (q, True) for i, q in enumerate(PLAQUE)})
    test("finale", PERIM[1:] + base, PLAQUE[0], {"truck": (LOAD, True), "tunnel": (ground(land, truck.nodes()[0][truck.segments() - 1]), True)})
    test("axis", PERIM + LOCKED, N.PLACES["-2 spawn"], {"flag": (FLAG, True), "reader": (use["BUILD_Mantrap_Card_Reader"], True), "roof": (use["BUILD_Uplink_Terminal"], True),
                                                      "gate": (np.array([0., L.C[1] + 90, 0]), True), "tower": (N.PLACES["tower top"], True), "gate outside": (N.PLACES["gate (outside)"], False)})
    return bad


def main():
    from terrain import Terrain
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src" / "maps" / f"{NAME}.map"
    land = Terrain()
    ents, closed, opened = load_grid(path)
    closed.steep()
    opened.steep()
    print(f"{len(closed.z)} standing positions")
    net = Net(ents, closed, opened)
    net.portals()
    net.ladders()
    net.cover(seeds(ents, land))
    net.connect()
    net.finish()
    goals = make_goals(net, Sight(ents), land)
    OUT.mkdir(parents=True, exist_ok=True)
    write_way(net, OUT / f"{NAME}.way")
    (OUT / f"{NAME}_goals.gm").write_text("global _MG =" + gm(dict(sorted(goals.all.items())) | {"Version": 1}, 0) + ";\n", encoding="utf-8", newline="\n")
    write_script(OUT / f"{NAME}.gm")
    n = connected_components(net.matrix(), directed=False)[0]
    print(f"{len(net.pos)} waypoints, {sum(map(len, net.links.values()))} links, {n} separate parts, {len(goals.all)} goals")
    bad = check(net)
    print("bots:", "OK" if not bad else f"{bad} PROBLEMS")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
