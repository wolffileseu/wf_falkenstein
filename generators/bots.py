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
     points where the links alone would mean a long detour
  5. points where the nearest waypoint is behind a wall or on another floor: a bot
     walks to the nearest one first, whatever is in between, and gets stuck there

The goals come from two places: make_goals() finds spots around the objectives,
MORE lists what a team of people would add (mines, guns, smoke, a second line).
HELD and MORE also say at which stage and how urgently each of them is used."""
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
AXIS, ALLIES, CLOSED, CROUCH, DOOR, CLIMB = 0x11, 0x12, 0x20, 0x40, 0x80, 0x200      # navigation flags of Omni-Bot 0.9x
SNEAK, JUMPLOW = 0x400, 0x40000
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


# Railings to jump over, down to the flight of stairs below: middle of the railing on the side of the floor, the way over
# it, thickness. The central stairs from +1 to the ground floor. Not the one in the north-west corner from +2 to +1: a bot
# flies far up the lower flight there and has to come back, the stairs are quicker.
HOPS = {"central stairs": (w(B.CENTRAL[0] - 8, (B.CENTRAL[1] + B.CENTRAL[3]) / 2, 1), (1, 0), 8)}


# Places for snipers that the net does not touch: hills outside the fence that can be walked to, with a view into the yard (the gate, the
# turnstile), and for the Axis the south end of the roof and the meadow between the fence and the road.
LOOKOUTS = [(-632, -2168, 110), (1096, 2696, 245), (-712, -328, 772), (1256, -1912, 59)]

# No ways to these places here: the ledge between the west fence and the stream is two steps wide, bots slip off its south end into the bed
# and stand there in front of the bank until they give up. x and y from, x and y to.
LEDGES = [(-1960, -1230, -1840, -100)]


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
        self.z, self.ceil, self.cell = z, ceil, cell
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
        self.out, s = out, np.zeros(len(self.z))
        for k in (0, 2):
            p, q = self.nb[:, k], self.nb[:, k + 1]
            a, b = np.where(p >= 0, self.z[p], self.z), np.where(q >= 0, self.z[q], self.z)
            s += ((a - b) / (CELL * np.maximum(1, (p >= 0) * 1 + (q >= 0)))) ** 2
        self.bad = bad = out & (s > 0.95 ** 2)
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


class Fall(Grid):
    """The way a player takes who just walks on: down over every edge, through the wire, but not up a steep bank."""

    def __init__(self, z, ceil, cell):
        super().__init__(z, ceil, cell)
        self.steep()
        count = np.diff(self.first)
        i, j = cell // N.NY, cell % N.NY
        self.nb[:] = -1
        for k, (di, dj) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            a, b = i + di, j + dj
            ok = (a >= 0) & (a < N.NX) & (b >= 0) & (b < N.NY)
            c = np.where(ok, a * N.NY + b, 0)
            for q in range(count.max()):                       # from below, the highest floor that fits stays
                t = np.where(ok & (count[c] > q), self.first[c] + q, 0)
                hit = ok & (count[c] > q) & (z[t] - z <= 18.5) & (z - z[t] <= 230) & (np.maximum(z, z[t]) + 72 <= np.minimum(ceil, ceil[t]))
                hit &= (z[t] <= z + 1) | ~(self.bad | self.bad[t])
                self.nb[hit, k] = t[hit]


def load_grid(path):
    ents = N.parse(path)
    key = CACHE.with_name(f"nav2_{hashlib.md5(path.read_bytes()).hexdigest()[:12]}.npz")
    if key.exists():
        d = np.load(key)
        return ents, Grid(*(d[f"c{i}"] for i in range(3))), Grid(*(d[f"o{i}"] for i in range(3))), Fall(*(d[f"f{i}"] for i in range(3)))
    fixed, moving, wire = ([[] for _ in range(N.NX * N.NY)] for _ in range(3))
    nav = object.__new__(N.Nav)
    for keys, brushes in ents:
        cn, name = keys["classname"], keys.get("targetname", "")
        if cn == "trigger_hurt":           # barbed wire outside the fence: nobody shall walk there
            for b in brushes:
                nav.add(wire, [(n, d + (400 if n[2] > .99 else 0), t) for n, d, t in b])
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
    c, o, f = nodes([fixed, wire, moving]), nodes([fixed, wire]), nodes([fixed])
    key.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(key, **{f"c{i}": v for i, v in enumerate(c)}, **{f"o{i}": v for i, v in enumerate(o)}, **{f"f{i}": v for i, v in enumerate(f)})
    return ents, Grid(*c), Grid(*o), Fall(*f)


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
        self.useless, self.rungs = [], []              # points of the cubicle doors, points of the ladders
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
                if swing and min(self.size[k] for k, _ in ends) < 60:
                    self.useless += range(len(self.pos), len(self.pos) + 3)         # a toilet cubicle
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
                if not (L.C[0] < c[0] < L.C[2] and L.C[1] < c[1] < L.C[3]):
                    continue                    # trees and tree stands: perches()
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
                self.rungs.append((a, None if over else (m, e, d), n, way))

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
                chain = [i] + [self.add(int(t)) for t in self.straight(path)[1:-1]] + [j]
                for u, v in zip(chain, chain[1:]):
                    if u != v and v not in self.links[u]:
                        self.link(u, v); added += 1
            print(f"  corner pass {turn + 1}: {added} links, {len(self.pos)} waypoints")
            if not added:
                break

    def straight(self, path):
        """The corners of a way through the grid: from each one a player can walk straight to the next, in both directions."""
        g, pts, s = self.g, [path[0]], 0
        while s < len(path) - 1:
            ends = np.arange(s + 1, len(path))
            t = np.array(path)[ends]
            f, low1 = g.walk(np.full(len(t), path[s]), t)
            r, low2 = g.walk(t, np.full(len(t), path[s]))
            floor = min(1, min(g.clear[path[s]], 1))
            good = np.nonzero(f & r & (np.minimum(low1, low2) >= floor))[0]
            good = good if len(good) else np.nonzero(f & r)[0]
            s = int(ends[good[-1]]) if len(good) else s + 1
            pts.append(path[s])
        return pts

    def prune(self):
        """Drop links that only repeat a walk over a third waypoint."""
        for a in list(self.links):
            for b, d in sorted(self.links[a].items(), key=lambda t: -t[1]):
                if len(self.links[a]) > 3 and len(self.links[b]) > 3 and self.name[a] + self.name[b] == "" and \
                        any(b in self.links[c] and e + self.links[c][b] < 1.06 * d for c, e in self.links[a].items() if c != b):
                    del self.links[a][b], self.links[b][a]

    def drop(self, ids):
        """Take waypoints out, with everything that hangs on them alone."""
        ids = set(ids)
        while True:
            into = {j for i, to in self.links.items() if i not in ids for j in to}
            more = {i for i in range(len(self.pos)) if i not in ids and i not in into and not set(self.links[i]) - ids}
            if not more:
                break
            ids |= more
        keep = [i for i in range(len(self.pos)) if i not in ids]
        new = {i: k for k, i in enumerate(keep)}
        self.pos, self.node, self.radius, self.flags, self.name = ([q[i] for i in keep] for q in (self.pos, self.node, self.radius, self.flags, self.name))
        self.links = defaultdict(dict, {new[i]: {new[j]: d for j, d in self.links[i].items() if j in new} for i in keep})
        self.portal = {n: [new[i] for i in p if i in new] for n, p in self.portal.items()}
        self.rungs = [(new[a], up and tuple(new[i] for i in up), *more) for a, up, *more in self.rungs if a in new]
        return len(ids)

    def mend(self, fall):
        """What bots got stuck at or fell from. Done after the goals, their places are chosen from the net before it."""
        wire = [i for i, k in enumerate(self.node) if k >= 0 and self.g.out[k] and self.g.clear[k] < 1 and not self.flags[i] and not self.name[i]]
        print(f"  {self.drop(self.useless + wire)} waypoints less: toilet cubicles, the ledge between the wire and the stream")
        # the same places in the grid where the barbed wire is no obstacle
        self.fall, self.same = fall, np.full(len(fall.z), -1)
        for q in range(np.diff(self.g.first).max()):
            t = self.g.first[fall.cell] + q
            t = np.where(t < self.g.first[fall.cell + 1], t, -1)
            self.same = np.where((t >= 0) & (abs(self.g.z[t] - fall.z) < 1), t, self.same)
        self.spot = [-1 if (k := fall.at(p, 40, 2)) is None else k for p in self.pos]
        self.climbs()
        self.traps()
        self.traps(self.hops())                         # from here on no other point moves
        self.perches()

    def climbs(self):
        self.beside = {}                                # point of a ladder -> its foot, the axis along the wall
        for a, up, n, way in self.rungs:
            self.beside[a] = a, 1 - n
            ahead = lambda p: (-1 if abs(p[1 - n] - self.pos[a][1 - n]) > 9 else (self.pos[a] - p)[n] * way[n])     # straight in front of it
            near = [k for k in self.around(self.pos[a], 140) if self.g.clear[k] > 0]
            at = lambda k: np.array([self.g.x[k], self.g.y[k], self.g.z[k]])
            # up only from straight in front: who comes from the side climbs beside the hole and hits the floor above
            foot = min(((ahead(at(k)), k) for k in near if abs(self.g.z[k] - self.pos[a][2]) < 20 and ahead(at(k)) > 56), default=None)
            i = foot and self.escape(foot[1])
            if i:
                for j in range(len(self.pos)):
                    if a in self.links[j] and ahead(self.pos[j]) < 0:
                        del self.links[j][a]
                self.link(i, a)
            # down over a point in the hole itself, crouched: a bot runs across the hole, and towards a point far below him
            # he hardly moves (his speed is the level part of the direction), he stood on the edge until he gave up
            if up:
                m, e, d = up
                head = [k for k in near if abs(self.g.z[k] - self.pos[m][2]) < 20 and 60 < ahead(at(k)) < 70]
                q = head and self.escape(head[0])
                if q:
                    self.links[m].pop(e)
                    self.links[e].pop(d)
                    self.link(m, q, both=False)
                    e = q
                p = self.pos[a] - way * 12
                hole = self.add(None, 6, CROUCH, "", (p[0], p[1], self.pos[e][2]))
                self.spot.append(-1)
                self.links[e].pop(d, None)
                self.link(e, hole, both=False)
                self.link(hole, d, both=False)
                self.beside[hole] = self.beside[d] = a, 1 - n
            print(f"  {self.name[a]}: way up {'straight' if i else 'as before'}, way down {'straight' if up and q else 'as before'}")

    def hops(self):
        """Over a railing instead of round the stairs: line up, walk (SNEAK) the last steps to the railing, over it. The links
        over it lead only down. On the way to a point with JUMPLOW Omni-Bot jumps whenever something knee-high is right in
        front of him, again and again until he is over; the flag JUMP presses the key only once, and whoever is pushed in
        that moment is left standing at the railing. Walking, because at a run from the side he drifts along the railing in
        the air. The point behind the railing hangs in the air at the height of the floor (the way to it is measured level):
        that makes it nobody's nearest waypoint, where every way starts."""
        new = []
        for name, (p, over, thick) in HOPS.items():
            over = np.array([*over, 0])
            line, land = self.g.at(p - over * 80, 20, 1, 2), self.g.at(p + over * (thick + 60) - (0, 0, 145), 80, 1, 1)
            if line is None or land is None:
                sys.exit(f"bots.py: no room to jump over the railing: {name}")
            line, land = self.escape(line), self.escape(land)
            edge = self.add(None, 10, SNEAK, "", p - over * 22)
            past = self.add(None, 14, JUMPLOW, "", p + over * (thick + 40))
            self.spot += [self.fall.at(self.pos[edge], 2, 1), -1]
            self.link(line, edge)
            self.link(edge, past, both=False)
            self.link(past, land, both=False)
            new += [line, edge, past, land]
            print(f"  jump over the railing, {name}: {self.pos[line].round()} -> {self.pos[land].round()}")
        return new

    def stop(self, k):
        """Waypoint on the standing place k, also when the net is finished."""
        if k not in self.node:
            self.spot.append(self.fall.at((self.g.x[k], self.g.y[k], self.g.z[k]), 2, 0))
        return self.add(k)

    def trail(self, k, ways=3):
        """Waypoint on the standing place k with ways to the net, along the shortest walk through the grid. More than one where
        the others would mean a long detour."""
        mat = self.nbmatrix(True).tocoo()
        ledge = np.zeros(len(self.g.z), bool)
        for x0, y0, x1, y1 in LEDGES:
            ledge |= (self.g.x > x0) & (self.g.x < x1) & (self.g.y > y0) & (self.g.y < y1)
        firm = ~(ledge[mat.row] | ledge[mat.col])
        mat = coo_matrix((mat.data[firm], (mat.row[firm], mat.col[firm])), shape=mat.shape).tocsr()
        far, back = dijkstra(mat, indices=k, return_predecessors=True, limit=12000)
        ids = np.array([i for i, q in enumerate(self.node) if q >= 0 and self.links[i] and not self.flags[i] and not self.name[i]])
        d = far[[self.node[i] for i in ids]]
        i, known = self.stop(k), np.full(len(ids), 1e9)
        while ways and len(ids) and np.isfinite(d).any():
            q = int(np.argmin(np.where(d < 0.6 * known, d, np.inf)))
            if not d[q] < 0.6 * known[q]:
                break
            path = [self.node[ids[q]]]
            while path[-1] != k:
                path.append(int(back[path[-1]]))
            chain = [int(ids[q])] + [self.stop(int(t)) for t in self.straight(path)[1:-1]] + [i]
            for a, b in zip(chain, chain[1:]):
                self.link(a, b)
            known = np.minimum(known, d[q] + dijkstra(self.matrix(), indices=int(ids[q]))[ids])
            ways -= 1
        return i, float(d.min(initial=np.inf))

    def perches(self):
        """High places outside for snipers: LOOKOUTS, the tree stands and the trees with a ladder around the trunk. Up the ladder from
        outside. Down over the edge: 0.16 of the height counts as damage above 38, and these are 200 high. The point in the air
        keeps the way level: towards a point far below him a bot hardly moves. The ladder of a stand ends above its floor, he jumps over it."""
        g = self.g
        def point(p, r, flags=0):
            self.spot.append(-1)
            return self.add(None, r, flags, "", p)
        for p in LOOKOUTS:
            i, d = self.trail(g.at(p, 40, 3, 1))
            print(f"  lookout {self.pos[i].round()}: {d:.0f} from the net")
        for lo, hi in [bounds([b]) for _, bs in self.ents for b in bs if b and "ladder" in b[0][2]]:
            c = (lo + hi) / 2
            if L.C[0] < c[0] < L.C[2] and L.C[1] < c[1] < L.C[3]:
                continue
            n = int(np.argmin((hi - lo)[:2]))
            trunk = (hi - lo)[1 - n] < 24
            floor = hi[2] if trunk else hi[2] - 24
            deck = [np.array([g.x[k], g.y[k]]) for k in self.around(c, 110) if abs(g.z[k] - floor) < 1]
            if not deck:
                print("  ladder without a place to stand:", c.round())
                continue
            deck = c[:2] if trunk else np.mean(deck, 0)
            if not any(math.dist(deck, m[5][:2]) < 60 for m in MORE if m[4].startswith("SNIPE_")):
                continue                                    # nobody has a place up there
            sides = [s * np.eye(3)[q] for q in range(2) for s in (-1, 1)] if trunk else [np.sign(c[n] - deck[n]) * np.eye(3)[n]]
            foot = {}
            for j, o in enumerate(sides):
                k = g.at((*(c + o * ((hi - lo)[n] / 2 + 56))[:2], lo[2] + 16 * trunk), 60, 1, 1)
                m = g.at((*(c + o * ((hi - lo)[n] / 2 + 28))[:2], lo[2] + 16 * trunk), 60, 1)
                if None not in (k, m) and g.walk([k], [m])[0][0]:
                    foot[j] = k
            if not foot:
                print("  ladder without a foot:", c.round())
                continue
            ways = {j: self.trail(k, 0 if len(foot) > 1 else 3) for j, k in foot.items()}
            up = min(ways, key=lambda j: ways[j][1])
            if len(foot) > 1:                                   # the nearest side gets the ways to the net, the others are linked to it
                self.trail(foot[up])
                for j in foot:
                    if j != up:
                        self.trail(foot[j], 1)
            if not np.isfinite(ways[up][1]):
                print("  nobody can walk to the ladder:", c.round())
                continue
            o, h = sides[up], (hi - lo)[n] / 2
            a = point((*(c + o * (h + 18))[:2], g.z[foot[up]]), 10, CLIMB)
            t = point((*(c + o * (h + 8))[:2], hi[2] + 2), 12, CLIMB)
            e = point((*deck, floor), 8 if trunk else 14)
            self.link(ways[up][0], a, both=False)
            self.link(a, t, both=False)
            self.link(t, e, both=False)
            down = max(foot, key=lambda j: (g.z[foot[j]], j != up))        # where the ground is highest
            o = sides[down]
            q = point((*(c + o * (h + 50))[:2], hi[2]), 14, 0 if trunk else JUMPLOW)
            self.link(e, q, both=False)
            self.link(q, ways[down][0], both=False)
            print(f"  {'tree' if trunk else 'tree stand'} {self.pos[e].round()}: foot {self.pos[ways[up][0]].round()}, {ways[up][1]:.0f} from the net, down {floor - g.z[foot[down]]:.0f}")

    def traps(self, new=None):
        """A bot starts every way at the waypoint that is nearest through the air. Where a wall, a fence or a floor
        is in between it runs against that until it kills itself, so its side of the wall gets a nearer one.
        new: points added later, only the places around them are looked at."""
        fall, g = self.fall, self.g
        near = (fall.x > L.C[0] - 400) & (fall.x < L.C[2] + 400) & (fall.y > L.C[1] - 400) & (fall.y < L.C[3] + 400)
        a, k = np.nonzero(fall.nb >= 0)
        mat = coo_matrix((np.ones(len(a)), (a, fall.nb[a, k])), shape=(len(fall.z),) * 2).tocsr()
        d = dijkstra(mat, indices=np.unique([k for k in self.spot if k >= 0]), min_only=True, unweighted=True, limit=40)
        fence = (fall.x < L.C[0]) | (fall.x > L.C[2]) | (fall.y < L.C[1]) | (fall.y > L.C[3])
        dry = (self.same >= 0) & (~fence | (g.clear[self.same] > 1))
        cells = np.nonzero(np.isfinite(d) & near & dry & ~fall.bad)[0]          # nobody stops on a bank, he slides down
        xyz = np.c_[fall.x, fall.y, fall.z]
        if new:
            cells = cells[cKDTree(np.array(self.pos)[new]).query(xyz[cells])[0] < 250]
        first, stuck = len(self.pos), []
        for turn in range(4):
            d, i = cKDTree(np.array(self.pos)).query(xyz[cells])
            t = np.array(self.spot)[i]
            ok = (t >= 0) & fall.walk(cells, np.maximum(t, 0))[0] | (t < 0) & (d < 40)
            for f, (a, side) in self.beside.items():    # beside a ladder is no place to start climbing
                ok &= (i != f) | (abs(xyz[cells, side] - self.pos[a][side]) < 17)
            stuck.append(int((~ok).sum()))
            groups = defaultdict(list)
            for c, w, q in zip(cells[~ok], i[~ok], d[~ok]):
                groups[int(w)].append((q + 60 * (g.clear[self.same[c]] < 1), int(c), q))
            for w, left in groups.items():
                left.sort()
                while len(left) > 2:                    # one or two corners do not hold a bot
                    k = left[0][1]
                    self.escape(int(self.same[k]))
                    c = np.array([q[1] for q in left])
                    gone = fall.walk(c, np.full(len(c), k))[0] & (np.linalg.norm(xyz[c] - xyz[k], axis=1) < [q[2] for q in left])
                    gone[0] = True
                    left = [q for q, x in zip(left, gone) if not x]
        print(f"  places with the nearest waypoint behind a wall: {stuck} of {len(cells)}, {len(self.pos) - first} waypoints more")

    def escape(self, k):
        """Waypoint on k, linked in both directions where that can be walked, otherwise only away from it."""
        if k in self.node:
            return self.node.index(k)
        g, fall = self.g, self.fall
        p = np.array([g.x[k], g.y[k], g.z[k]])
        s = fall.at(p, 2, 0)
        d = np.linalg.norm(np.array(self.pos) - p, axis=1)
        near = [j for j in np.argsort(d)[:40] if d[j] < 420 and self.spot[j] >= 0 and self.links[j]
                and (not self.flags[j] or self.flags[j] == DOOR and self.node[j] >= 0)]          # beside a door is fine, in it not
        links = []
        for both, c in ((True, [j for j in near if self.node[j] >= 0]), (False, near)):
            if not c or links:
                continue
            if both:
                t = np.array([self.node[j] for j in c])
                (go, low), (back, _) = g.walk(np.full(len(c), k), t), g.walk(t, np.full(len(c), k))
                ok = go & back & ((low > 0) | ~g.out[k])                # not along the wire
            else:
                ok = fall.walk(np.full(len(c), s), np.array([self.spot[j] for j in c]))[0]
            for j in np.array(c)[ok]:
                if len(links) < (5 if both else 1) and all(d[q] + np.linalg.norm(self.pos[q] - self.pos[j]) >= 1.15 * d[j] for q in links):
                    links.append(j)
            two = both
        if not links:
            return None
        i = self.add(k, 12 if two else 20)
        self.spot.append(s)
        for j in links:
            self.link(i, int(j), two)
        return i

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
    if isinstance(value, bool):
        return str(value).lower()
    return f'"{value}"' if isinstance(value, str) else str(value)


# Omni-Bot 0.92 loads no goal without its type
KINDS = ("ARTILLERY_S", "CALLARTILLERY", "AIRSTRIKE", "MOBILEMG42", "MOBILEMORTAR", "SMOKEBOMB", "PLANTMINE", "GRENADE", "CAMP", "ESCORT", "ROUTE", "Attack", "Defend", "CapPoint", "Snipe")


def kind(name):
    return next(k for k in KINDS if name.startswith(k.upper() + "_"))


def aim(yaw, pitch):
    """Direction of view in degrees, up is positive."""
    a, b = math.radians(yaw), math.radians(pitch)
    return np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])


class Goals:
    def __init__(self, net, sight):
        self.net, self.sight, self.all = net, sight, {}
        self.p = np.array(net.pos)
        self.ground = [(b, *bounds([b])) for k, bs in net.ents if k["classname"] in ("worldspawn", "func_group") for b in bs if b and "/terrain" in " ".join(f[2] for f in b)]

    def put(self, name, pos, look=None, **k):
        v = {"GoalType": kind(name)}
        if look is not None:
            d = np.asarray(look, float) - (np.asarray(pos) + (0, 0, EYE))
            v["AimVectors"] = [d / np.linalg.norm(d)]
        v["Position"] = np.asarray(pos, float)
        self.all[name] = v | k

    def landmine_ground(self, p):
        """Mines need the terrain shaders (surfaceparm landmine)."""
        q = np.asarray(p, float) - (0, 0, 8)
        return any(all(n @ q - d < 8 for n, d, _ in b) for b, lo, hi in self.ground if lo[0] <= q[0] <= hi[0] and lo[1] <= q[1] <= hi[1])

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
STAND = USE | {                                        # for the bots only, the net grows from the places above
    # beside the parked truck; the goal itself is truck_repair high in the sky, bots went to the waypoint below it: the roof
    "PLANT_Truck": [np.array([TRUCK[0] + x, TRUCK[1] - 140, 0.]) for x in (-92, 92)],
    # a step back: the finished reader crushed the engineer who touched its place
    "BUILD_Mantrap_Card_Reader": [w(L.CORE_X + 68, 1052, 0)],
}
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
    # long range: watchtower of the Axis; the other places for snipers are in MORE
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
    return g


# --- who holds what, and when --------------------------------------------------------
# The stage of the round in the map script: 1 perimeter, 2 entrance, 3 Control Room, power and key card, 4 tapes,
# 5 transmission, 6 plaques, 7 truck. leg = where the truck is: 0 yard and gate, 1 bends behind the gate, 2 first slope,
# 3 second slope, 4 near the tunnel. The conditions are written into the map script as they stand here.
AX, AL = "TEAM.AXIS", "TEAM.ALLIES"
ROOF = "ph == 5 || ph == 4 && Map.Tapes"               # the tapes are on their way to the roof or being sent
VAULT = "ph == 4 && !Map.Tapes"
PLAQUES = "ph == 6 || ph == 5 && Map.Late"             # two men wait at the closed hall before the transmission ends
HELD = [                                               # goals of make_goals() and of the game: team, condition, priority, names
    (AX, "ph == 1", 0.6, ["DEFEND_rear_1", "DEFEND_rear_3", "DEFEND_gate_5", "DEFEND_gate_6"]),
    (AX, "ph == 1", 0.58, ["DEFEND_culvert_.*"]),
    (AX, "ph == 1", 0.5, ["DEFEND_rear_2", "DEFEND_gate_[1-4]"]),
    (AX, "ph == 1 || ph == 2", 0.8, ["SNIPE_tower"]),
    (AX, "ph == 2", 0.6, ["DEFEND_mantrap_[145]"]),
    (AX, "ph == 2", 0.64, ["DEFEND_mantrap_2", "DEFEND_mantrap_3"]),       # the best two of the places at the card reader
    (AX, "ph == 3 && !Map.Mantrap", 0.55, ["DEFEND_mantrap_.*"]),
    # one man waits inside before the building falls: from the Axis spawn it is 33 s to the key card, and it was gone after 24
    (AX, "ph == 2 || ph == 3 && !Map.Card && !Map.CardOut", 0.67, ["DEFEND_card_1"]),
    (AX, "ph == 3 && !Map.Card && !Map.CardOut", 0.56, ["DEFEND_card_2", "DEFEND_card_3"]),
    (AX, "ph == 2 && Map.Many", 0.62, ["DEFEND_control_1"]),
    (AX, "ph == 3 || ph == 4 && !Map.Tapes", 0.55, ["DEFEND_control_.*"]),
    (AX, "ph == 2 && Map.Culvert", 0.63, ["DEFEND_power_5"]),
    (AX, "ph == 3 && !Map.Power", 0.64, ["DEFEND_power_3"]),
    (AX, "ph == 3 && !Map.Power", 0.57, ["DEFEND_power_5"]),
    (AX, "ph == 3 && !Map.Power", 0.52, ["DEFEND_power_1", "DEFEND_power_2", "DEFEND_power_4"]),
    # the card has to come to the vault
    (AX, "ph == 3 && Map.CardOut", 0.66, ["DEFEND_vault_.*"]),
    (AX, "ph == 3 && !Map.CardOut", 0.57, ["DEFEND_vault_2"]),
    (AX, "ph == 3 && !Map.CardOut", 0.53, ["DEFEND_vault_[134]"]),
    (AX, VAULT, 0.64, ["DEFEND_vault_.*"]),
    (AX, ROOF, 0.6, ["DEFEND_uplink_.*"]),
    (AX, "ph == 6", 0.66, ["DEFEND_plaques_2", "DEFEND_plaques_3"]),       # these two stand in the hall itself
    (AX, "ph == 6", 0.6, ["DEFEND_plaques_1", "DEFEND_plaques_4"]),
    (AX, "ph == 6", 0.5, ["DEFEND_truck_.*"]),
    (AX, "ph == 7 && leg < 1", 0.55, ["DEFEND_truck_.*"]),
    (AX, "ph == 7 && leg < 2", 0.58, ["DEFEND_road8_.*"]),
    (AX, "ph == 7 && leg < 3", 0.58, ["DEFEND_road13_.*"]),
    (AX, "ph == 7 && leg > 0", 0.58, ["DEFEND_road18_.*"]),
    (AX, "ph == 6", 0.59, ["PLANTMINE_axis_road_.*"]),                      # only when the team has men left, urgent once the truck drives
    # nobody walks to the flag of the Control Room as long as it is neutral; the man at the key card stays there
    (AX, "ph >= 3 && ph < 7", 0.65, ["CHECKPOINT_noc_flag"]),
    # Dynamite that is still ticking when the transmission ends stops the server: the map script has removed uplink_toi by then.
    (AX, "( " + ROOF + " ) && Map.Terminal && !Map.Late", 0.9, ["PLANT_Uplink_Terminal"]),
    (AX, "ph == 6", 0.8, ["PLANT_Truck"]),
    # mates wait at the vault for the man with the card
    (AL, "ph == 3 && Map.CardOut || " + VAULT, 0.5, ["ATTACK_vault_.*"]),
]
# HELD names some goals of a group one by one, but make_goals() numbers them anew when the map changes: the goal at the place gets its number back
NUMBERED = {
    "DEFEND_gate_5": (312, -1064, 0), "DEFEND_gate_6": (-360, -1112, 0), "DEFEND_rear_1": (664, 1592, 0), "DEFEND_rear_3": (1288, 1976, 0),
    "DEFEND_mantrap_2": (664, 728, 0), "DEFEND_mantrap_3": (120, 712, 96), "DEFEND_card_1": (-456, -232, 312), "DEFEND_control_1": (-680, 792, 312),
    "DEFEND_power_3": (-664, -264, -120), "DEFEND_power_5": (-472, -264, -120), "DEFEND_vault_2": (-360, 1096, -120), "DEFEND_plaques_2": (-248, 264, 528), "DEFEND_plaques_3": (-280, 920, 528),
}
GATE_MINES = "ph == 2 && Map.Gate"
REAR_MINES = "ph == 2 && Map.Rear"
GATE_FIGHT, REAR_FIGHT = "ph == 1 || ph == 2 && Map.Gate", "ph == 1 || ph == 2 && Map.Rear"
PANZER = 11                                            # weapon number of Omni-Bot
SCOPE, WALK = 2400, 1200                                # how far a sniper sees through his scope, and on the way to his place
FAR = {"SNIPE_allied_tree_gate": 2650, "SNIPE_axis_roof_s": 2650}   # these two lie 2563 apart; the next spawn point is 2796 from the tree
CAMP_OF = {                                             # places outside: the camps of the Allies they can be reached from (Map.SpawnPoints)
    "SNIPE_allied_tree_gate": (1, 4), "SNIPE_allied_hill_gate": (1, 4), "SNIPE_allied_tree_west": (1, 2), "SNIPE_allied_tree_east": (3, 4),
    "SNIPE_allied_tree_rear": (3, 2), "SNIPE_allied_hill_rear": (3, 2), "SNIPE_allied_stand": (3, 2),
}
LANE, SPLASH = 90, 220                                 # no rocket when a mate is so near to its way or to its target
EDGES = [                                              # the parapet at the head of the two ladders to the roof: in a fight bots step to the side there, over the edge
    ((-1345, 370, 744), (-1235, 770, 900)),
    ((-50, 1595, 744), (330, 1700, 900)),
]
PATIENCE = {5: 120, 6: 0, 7: 120, 8: 60}                    # Allies a side -> seconds the truck has stood damaged on its way before they send a third engineer
MORE = [                                               # group, team, condition, priority, name, place, directions or target
    # A second line: men on the ways of the tapes and plaques, one stage ahead, because the walk from the spawn is too long.
    ("depth", AX, VAULT, 0.6, "DEFEND_axis_hall_1", (-552, 1448, -120), [(-100, -4)]),
    ("depth", AX, VAULT, 0.6, "DEFEND_axis_hall_2", (-1064, 1480, -120), [(-90, -6)]),
    ("depth", AX, "ph == 4 && Map.Tapes", 0.62, "DEFEND_axis_ground_1", (-904, 504, 96), [(80, -10)]),
    ("depth", AX, "ph == 4 && Map.Tapes", 0.62, "DEFEND_axis_ladder", (-1336, 632, 312), [(-10, -4)]),
    ("depth", AX, "ph == 4 && Map.Tapes", 0.62, "DEFEND_axis_up_1", (-136, 504, 312), [(165, -6)]),
    # one man is on the roof as soon as the vault is open: nobody was near when the tapes arrived at the terminal
    ("depth", AX, "ph == 4 && Map.Many || ph == 5", 0.65, "DEFEND_axis_roof_1", (-904, 1032, 744), [(-135, -6)]),
    ("depth", AX, ROOF, 0.61, "DEFEND_axis_roof_2", (-440, 1560, 784), [(-100, -4)]),
    ("depth", AX, ROOF, 0.61, "DEFEND_axis_roof_3", (-904, 1384, 744), [(-75, -3)]),
    ("depth", AX, PLAQUES, 0.65, "DEFEND_axis_plaque_1", (-1096, 968, 528), [(40, -4)]),
    ("depth", AX, PLAQUES, 0.65, "DEFEND_axis_plaque_2", (-904, 1512, 528), [(-75, -5)]),
    ("depth", AX, "ph == 6", 0.61, "DEFEND_axis_plaque_3", (664, 728, 0), [(-170, 3)]),
    ("depth", AX, "ph == 7 && leg < 1", 0.6, "DEFEND_axis_gate_1", (-552, -1304, 0), [(-30, -1)]),
    ("depth", AX, "ph == 7 && leg < 1", 0.6, "DEFEND_axis_gate_2", (1192, 104, 0), [(155, -2)]),
    ("depth", AX, "ph == 7 && leg < 2", 0.6, "DEFEND_axis_road_1", (1464, -2584, 108), [(-55, 3)]),
    ("depth", AX, "ph == 7 && leg > 0", 0.6, "DEFEND_axis_road_2", (3000, -3912, 336), [(155, -9)]),
    # Mines hold only in the ground of the terrain: outside the gates and along the road, never in the yard.
    ("mines", AX, GATE_MINES, 0.8, "PLANTMINE_axis_gate_1", (-105, -1250, 0), None),
    ("mines", AX, GATE_MINES, 0.8, "PLANTMINE_axis_gate_2", (90, -1330, 0), None),
    ("mines", AX, REAR_MINES, 0.8, "PLANTMINE_axis_rear_1", (222, 2190, 0), None),
    ("mines", AX, REAR_MINES, 0.8, "PLANTMINE_axis_rear_2", (150, 2262, 0), None),
    ("mines", AX, "ph == 7 && leg < 1", 0.79, "PLANTMINE_axis_road_1", (205, -1610, 4), None),
    ("mines", AX, "ph == 7 && leg < 1", 0.79, "PLANTMINE_axis_road_2", (275, -2008, 21), None),
    ("mines", AX, "ph == 7 && leg < 1", 0.79, "PLANTMINE_axis_road_3", (630, -2220, 31), None),
    ("mines", AX, "ph == 7 && leg < 2", 0.79, "PLANTMINE_axis_road_4", (983, -2380, 59), None),
    ("mines", AX, "ph == 7 && leg < 2", 0.79, "PLANTMINE_axis_road_5", (1299, -2572, 93), None),
    ("mines", AX, "ph == 7 && leg < 3", 0.79, "PLANTMINE_axis_road_6", (2047, -3408, 202), None),
    # Guns on their bipods, two places a stage. In one of four rounds the soldier brings the mortar instead (Map.Mortar).
    ("guns", AX, "ph == 1 && !Map.Mortar", 0.78, "MOBILEMG42_axis_gate", (-696, -1112, 0), [(-50, 1), (-30, 1)]),
    ("guns", AX, "ph == 1 && !Map.Mortar", 0.78, "MOBILEMG42_axis_rear", (664, 1592, 0), [(120, 8)]),
    ("guns", AX, "ph == 2 && !Map.Mortar", 0.78, "MOBILEMG42_axis_entrance_1", (1096, 392, 0), [(165, 4)]),
    ("guns", AX, "ph == 2 && !Map.Mortar", 0.78, "MOBILEMG42_axis_entrance_2", (648, 200, 0), [(120, 3)]),
    ("guns", AX, "( " + ROOF + " ) && !Map.Mortar", 0.78, "MOBILEMG42_axis_roof_1", (-376, 1368, 744), [(-110, 0)]),
    ("guns", AX, "( " + ROOF + " ) && !Map.Mortar", 0.78, "MOBILEMG42_axis_roof_2", (-8, 600, 744), [(180, 1)]),
    ("guns", AX, "ph == 6", 0.78, "MOBILEMG42_axis_core", (40, 1160, 312), [(175, 1)]),
    ("guns", AX, "ph == 6", 0.78, "MOBILEMG42_axis_truck", (1144, 248, 0), [(145, 4)]),
    ("guns", AL, "ph == 1", 0.78, "MOBILEMG42_allied_rear", (424, 2696, 230), [(-75, -6)]),
    ("guns", AX, "ph == 1 && Map.Mortar", 0.78, "MOBILEMORTAR_axis_road", (488, -616, 0), [(-120, 26), (-122, 23.1), (-98, 24.6)]),
    ("guns", AX, "ph == 5 && Map.Mortar", 0.78, "MOBILEMORTAR_axis_terminal", (-280, -232, 744), [(108, 26.1), (121, 25.7)]),
    # Snipers. The covert ops of each side takes one of them at a time. Outside the Allies have hills, a tree stand and trees with a ladder
    # (perches()), always at the way in that is fought for. The Axis have a place that sees exactly that spot: the tower for the rear and the
    # east, the roof for the gate, the fire ladder for the west. No place sees spawning players within SCOPE. Tried and left out: Allied places
    # at the road (the escort of the truck comes first, nobody stayed there) and an Axis one at the south end of the yard (only a victim).
    ("snipers", AL, GATE_FIGHT, 0.86, "SNIPE_allied_tree_gate", (-1049, -2868, 708), [(61, -18), (28, -14)]),
    ("snipers", AL, GATE_FIGHT, 0.86, "SNIPE_allied_hill_gate", (-632, -2168, 110), [(68, -4), (28, -4)]),
    ("snipers", AL, REAR_FIGHT, 0.86, "SNIPE_allied_tree_rear", (2007, 2602, 473), [(224, -12), (195, -13)]),
    ("snipers", AL, REAR_FIGHT, 0.86, "SNIPE_allied_hill_rear", (1096, 2696, 245), [(260, -6), (222, -12)]),
    ("snipers", AL, REAR_FIGHT, 0.86, "SNIPE_allied_stand", (1580, 2652, 414), [(238, -15), (205, -14)]),
    ("snipers", AL, "ph == 1 || ph == 2", 0.86, "SNIPE_allied_tree_east", (1997, 1324, 330), [(204, -10), (160, -11)]),
    ("snipers", AL, "ph == 1 || ph == 2 && Map.Culvert", 0.86, "SNIPE_allied_tree_west", (-2322, -468, 227), [(77, -14), (357, -6)]),
    ("snipers", AX, GATE_FIGHT, 0.8, "SNIPE_axis_roof_s", (-712, -328, 772), [(253, -18), (300, -19)]),
    ("snipers", AX, "ph == 1 || ph == 2 && Map.Culvert", 0.8, "SNIPE_axis_ladder", (-1336, 632, 312), [(228, -3), (105, -7)]),
    ("snipers", AX, "ph == 2", 0.8, "SNIPE_axis_entrance", (1352, 872, 12), [(175, 0)]),
    ("snipers", AX, ROOF, 0.8, "SNIPE_axis_roof_n", (-216, 1448, 744), [(-120, -2)]),
    ("snipers", AX, ROOF, 0.8, "SNIPE_axis_roof_e", (-8, 408, 744), [(160, -3)]),
    ("snipers", AX, "ph == 6", 0.8, "SNIPE_axis_truck", (1096, 392, 0), [(150, 2)]),
    ("snipers", AX, "ph == 7 && leg < 2", 0.8, "SNIPE_axis_bank", (1256, -1912, 59), [(151, -2), (234, 24)]),
    # Artillery and airstrikes: every target lies under open sky and away from the own men. Tried and left out, because they
    # killed as many Axis as Allies: airstrikes on the terminal, the truck and the road at the gate, artillery on that road.
    ("strikes", AX, "ph == 1", 0.8, "ARTILLERY_S_axis_south", (-367, -2009, 46), None),
    ("strikes", AX, "ph == 1", 0.8, "CALLARTILLERY_axis_south", (488, -888, 0), None),
    ("strikes", AX, "ph == 1", 0.8, "ARTILLERY_S_axis_north", (222, 2420, 38), None),
    ("strikes", AX, "ph == 1", 0.8, "CALLARTILLERY_axis_north", (-520, 1880, 0), None),
    ("strikes", AX, "ph == 1", 0.8, "AIRSTRIKE_axis_gate", (488, -968, 0), [(-136, 15)]),
    ("strikes", AX, "ph == 1", 0.8, "AIRSTRIKE_axis_rear", (840, 1864, 0), [(147, 20)]),
    ("strikes", AX, "ph == 5", 0.8, "ARTILLERY_S_axis_terminal", (-576, 700, 746), None),
    ("strikes", AX, "ph == 5", 0.8, "CALLARTILLERY_axis_terminal", (-440, 1544, 760), None),
    ("strikes", AL, "ph == 2", 0.8, "ARTILLERY_S_allied_yard_e", (936, 376, 2), None),
    ("strikes", AL, "ph == 2", 0.8, "CALLARTILLERY_allied_gate_yard", (1736, -1592, 3), None),
    # The Panzerfaust against the truck. No places for the flamethrower: bots burn themselves with it, up to eight times a round.
    ("heavy", AX, "ph == 7 && leg < 1", 0.72, "CAMP_axis_panzer_truck", (1192, 104, 0), [(155, -2)], PANZER),
    ("heavy", AX, "ph == 7 && leg < 2", 0.72, "CAMP_axis_panzer_road_1", (1256, -2536, 90), [(145, -5)], PANZER),
    ("heavy", AX, "ph == 7 && leg > 0", 0.72, "CAMP_axis_panzer_road_2", (3000, -3912, 336), [(155, -9)], PANZER),
    ("heavy", AX, "ph == 7 && Map.InGate", 0.8, "GRENADE_axis_truck_gate", (-552, -1304, 0), [(15, 5)]),
    # Smoke in front of the engineers, the carriers and, on the roof, the Axis engineer.
    ("smoke", AL, "ph == 1 && !Map.Gate", 0.86, "SMOKEBOMB_allied_gate", (-88, -1512, 0), [(80, 0)]),
    ("smoke", AL, "ph == 1 && !Map.Rear", 0.86, "SMOKEBOMB_allied_rear", (200, 2616, 89), [(-83, 5)]),
    ("smoke", AL, "ph == 2", 0.86, "SMOKEBOMB_allied_entrance", (488, 920, 0), [(-127, 0)]),
    ("smoke", AL, "ph == 6", 0.86, "SMOKEBOMB_allied_truck", (280, 1048, 0), [(-59, 0)]),
    ("smoke", AX, "ph == 5", 0.86, "SMOKEBOMB_axis_terminal", (-296, 1192, 744), [(-123, 0)]),
    # Allies who go with the man who carries: at the vault, half way up and at the door of the plaques.
    ("escort", AL, "ph == 4 && Map.Tapes", 0.75, "ATTACK_way_1", (-904, 504, 96), [(80, -10)]),
    ("escort", AL, "ph == 4 && Map.Tapes", 0.75, "ATTACK_way_2", (-1336, 632, 312), [(-10, -4)]),
    ("escort", AL, "ph == 6", 0.6, "ATTACK_hall_1", (-1096, 968, 528), [(40, -4)]),
    ("escort", AL, "ph == 6", 0.6, "ATTACK_hall_2", (-120, 840, 312), [(140, -6)]),
]
# Bots take the shortest way every time. From these places one of several ways is drawn, all of about the same length.
ROUTES = {                                             # name: place, radius
    "ROUTE_camp_sw": ((-4060, -4160, 0), 990), "ROUTE_camp_se": (None, 990), "ROUTE_camp_nw": (None, 990), "ROUTE_camp_ne": (None, 990),
    "ROUTE_yard_sw": ((184, 184, 0), 120), "ROUTE_yard_se": ((920, -168, 0), 120), "ROUTE_yard_nw": ((168, 1656, 0), 120), "ROUTE_yard_ne": ((936, 1576, 0), 120),
    "ROUTE_vault": ((-200, 1384, -120), 400), "ROUTE_noc": ((-488, 1368, 312), 500),
    "ROUTE_ladder": ((-1310, 640, 312), 90), "ROUTE_hatch": ((-904, 1448, 528), 90),
}
YARD_S, YARD_N, UP = ["ROUTE_yard_sw", "ROUTE_yard_se"], ["ROUTE_yard_nw", "ROUTE_yard_ne"], ["ROUTE_ladder", "ROUTE_hatch"]
CAMPS = {"ROUTE_camp_sw": YARD_S, "ROUTE_camp_se": YARD_S, "ROUTE_camp_nw": YARD_N, "ROUTE_camp_ne": YARD_N}
WAYS = {                                               # goals: where the bot sets out -> one of these
    "BUILD_Mantrap_Card_Reader": CAMPS, "ATTACK_mantrap_.*": CAMPS,
    "CAPPOINT_Uplink_Terminal": {"ROUTE_vault": UP, "ROUTE_noc": UP}, "ATTACK_hold_.*": {"ROUTE_noc": UP},
}


def beside(net, i):
    """A place next to the waypoint: a gun that lies on it would block the way for everybody else."""
    p, best, far = np.array(net.pos[i], float), None, 0
    ends = [(np.array(net.pos[a], float), np.array(net.pos[b], float) - net.pos[a]) for a in [i, *net.links[i]] for b in net.links[a]]
    for a in range(0, 360, 30):
        k = net.g.at(p + 48 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]), 40, 1)
        if k is None or net.node[i] < 0 or not net.g.walk([net.node[i], k], [k, net.node[i]])[0].all():
            continue
        q = np.array([net.g.x[k], net.g.y[k], net.g.z[k]], float)
        d = min(np.linalg.norm(q - s - v * np.clip(np.dot(q - s, v) / max(np.dot(v, v), 1), 0, 1)) for s, v in ends)
        if d > far:
            best, far = q, d
    return p if best is None else best


def renumber(g):
    for name, p in NUMBERED.items():
        far = {n: np.linalg.norm(g.all[n]["Position"] - p) for n in g.all if n.rsplit("_", 1)[0] == name.rsplit("_", 1)[0]}
        n = min(far, key=far.get)
        if far[n] > 130:
            print(f"  {name}: no goal of its group near its place, the next one is {far[n]:.0f} away")
        g.all[name], g.all[n] = g.all[n], g.all[name]


def more_goals(g, land):
    """The goals of MORE. The waypoint next to the place counts, so that the list survives small changes of the map."""
    for group, team, when, prio, name, p, look, *weapon in MORE:
        t, k, p = kind(name), {}, np.array(p, float)
        i = g.net.nearest(p)
        d = np.linalg.norm(p - g.net.pos[i])
        if d > (130 if look is None else 40):
            print(f"  {name}: next waypoint is {d:.0f} away")
        if t == "PLANTMINE":
            if not g.landmine_ground(p):
                print(f"  {name}: mines do not hold here")
        elif t != "ARTILLERY_S":
            p = beside(g.net, i) if t in ("MOBILEMG42", "MOBILEMORTAR") else np.array(g.net.pos[i], float)
        v = [aim(*q) for q in look or ()]
        if t == "GRENADE":
            k = {"Facing": v[0], "TargetGoal": "MOVER_truck", "IgnoreDead": True, "Count": 2, "PrimeGrenade": 2}
        elif v:
            k = {"MortarAim" if t == "MOBILEMORTAR" else "AimVectors": v}
        if weapon:
            k["Weapons"] = {f"[{weapon[0]}]": 1}
        g.put(name, p, **k)
    for name, (p, r) in ROUTES.items():
        if name.startswith("ROUTE_camp"):
            p = ground(land, L.SPAWN[name[-2:].upper()])
        g.put(name, np.array(g.net.pos[g.net.nearest(p)], float), Radius=r)


def orders():
    """HELD and MORE as lines of the map script: everything off, then on what the stage needs."""
    rows, names = defaultdict(list), defaultdict(list)
    for team, when, prio, goals in HELD + [(m[1], m[2], m[3], [m[4]]) for m in MORE]:
        rows[team, when, prio] += goals
        names[team] += [n for n in goals if n not in names[team]]
    text = lambda n: "{ " + ", ".join(f'"{q}"' for q in n) + " }"
    off = "".join(f"\t\tMap.Off( {t}, {text(n)} );\n" for t, n in names.items())
    return off + "".join(f"\t\tif ( {w} ) {{ Map.Hold( {t}, {p}, {text(n)} ); }}\n" for (t, w, p), n in rows.items())


def ways():
    """WAYS as lines of the map script."""
    inner = lambda vias: "{ " + ", ".join(f"{v} = {{}}" for v in vias) + " }"
    return "".join(f"""\tway[ "{goal}" ] = {{ {", ".join(f"{start} = {inner(vias)}" for start, vias in at.items())} }};\n""" for goal, at in WAYS.items())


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
	CardOut = false,		// key card on its way to the vault
	Stolen = false,			// tapes taken at least once
	Tapes = false,			// tapes out of the vault, not delivered
	Sending = false,		// tapes delivered
	Terminal = true,		// terminal intact
	Late = false,			// transmission too far for dynamite
	Starts = 0,				// how often the transmission has started
	Finale = false,
	Driving = false,		// all plaques loaded
	Gate = false,			// which ways into the yard are open
	Rear = false,
	Culvert = false,
	Sewer = false,			// the way out of the sewer is open: grate blown and no boards in it
	Asked = {},				// game id -> when Map.Clear() was called for it, and what came out
	Free = {},
	Perch = { @PERCH@ },	// the places for snipers, and how far one sees there
	Camp = { @CAMP@ },	// the camps they belong to
	Sniper = "",			// camp and stage they are switched for
	Truck = null,			// where the truck is
	InGate = false,			// the truck is in the Main Gate
	Mortar = false,			// this round the Axis soldier brings a mortar instead of the machine gun
	Many = true,			// five or more Axis players
	Held = 0,				// seconds of stage 3
	Wreck = false,			// the truck stands damaged
	Lost = 0,				// seconds it has stood damaged on its way, all stops together
	State = "",				// what Map.Shift() was called for last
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

	// 1 perimeter, 2 entrance, 3 Control Room, power and key card, 4 tapes, 5 transmission, 6 plaques, 7 truck
	Stage = function()
	{
		if ( Map.Driving ) { return 7; }
		if ( Map.Finale ) { return 6; }
		if ( Map.Sending ) { return 5; }
		if ( Map.Vault ) { return 4; }
		if ( Map.Mantrap || Map.Power ) { return 3; }
		if ( Map.Perimeter ) { return 2; }
		return 1;
	},

	// where the truck is: 0 yard and gate, 1 bends behind the gate, 2 first slope, 3 second slope, 4 near the tunnel
	Leg = function()
	{
		goal = GetGoal( "MOVER_truck" );
		if ( goal ) { Map.Truck = GetEntPosition( goal.GetEntity() ); }
		p = Map.Truck;
		Map.InGate = false;
		if ( !p ) { return 0; }
		if ( p.x < 300 && p.y < -850 && p.y > -1400 ) { Map.InGate = true; }
		if ( p.y > -1300 && p.x < 1700 ) { return 0; }
		if ( p.x < 850 ) { return 1; }
		if ( p.x < 2000 ) { return 2; }
		if ( p.x < 3050 ) { return 3; }
		return 4;
	},

	Hold = function( team, priority, goals )
	{
		Map.On( team, goals );
		foreach ( name in goals ) { SetGoalPriority( name, priority, team ); }
	},

	// the guns in the watchtower and the windows all look at the yard: nobody sits there while the fight is somewhere else.
	// Only the south gun of the tower is worth a man, it sees the truck as well.
	Guns = function( ph, leg )
	{
		mgs = {};
		GetGoals( mgs, 0, "MOUNTMG42_.*" );
		foreach ( goal in mgs )
		{
			p = goal.GetPosition();
			south = p.z < 300 && p.y < @TOWER@;
			Map.Off( TEAM.AXIS, goal.GetName() );
			if ( ph == 1 || ph == 7 && leg < 1 || ph == 6 && ( south || p.z > 300 ) )
			{
				if ( south ) { Map.Hold( TEAM.AXIS, 0.65, { goal.GetName() } ); }
				else { Map.Hold( TEAM.AXIS, 0.55, { goal.GetName() } ); }
			}
		}
	},

	// Who holds what. The Axis defend one stage ahead: from their spawn they come too late once something has fallen.
	Shift = function( ph, leg )
	{
@ORDERS@		Map.Guns( ph, leg );
		// in the halls bots blow themselves up with rockets and rifle grenades: machine pistols for the fight inside the building
		foreach ( team in { TEAM.AXIS, TEAM.ALLIES } )
		{
			WeaponTable.SetWeaponTeamAvailability( team, CLASS.SOLDIER, { WEAPON.MP40, WEAPON.THOMPSON }, ph == 3 || ph == 4 );
			WeaponTable.SetWeaponTeamAvailability( team, CLASS.SOLDIER, WEAPON.PANZERFAUST, ph < 3 || ph > 4 );
			WeaponTable.SetWeaponTeamAvailability( team, CLASS.ENGINEER, { WEAPON.KAR98, WEAPON.CARBINE }, ph < 3 || ph > 4 );
		}
	},

	// The classes follow the size of the team, players included. The numbers add up to the team for 4 to 10 a side:
	// Omni-Bot gives every man above them some class of its own choice. The second Axis engineer decides a lot, because the Power
	// Distribution is 9 s from their spawn: with him nearly every dynamite there is defused. A team of four needs him, without him
	// the Allies won every round. In a team of eight or more he comes back as field ops when stage 3 has lasted seven minutes,
	// otherwise the Allies often stay in the basement until the end.
	Classes = function()
	{
		count = { 0, 0, 0, 0 };
		for ( i = 0; i < 64; i += 1 )
		{
			if ( EntityIsValid( i ) )
			{
				t = GetEntTeam( i );
				if ( t == TEAM.AXIS || t == TEAM.ALLIES ) { count[ t ] = count[ t ] + 1; }
			}
		}
		Map.Many = count[ TEAM.AXIS ] > 4;

		n = count[ TEAM.AXIS ];
		c = Server.MinClassCount[ TEAM.AXIS ];
		late = Map.Held >= 420;
		// five to seven: until stage 3 has lasted 240 s or the power is gone. He comes instead of the covert ops, the second medic
		// or the second soldier
		two = n > 4 && n < 8 && Map.Held < 240 && !Map.Power;
		c[ CLASS.ENGINEER ] = 1 + ToInt( n == 4 || two ) + ToInt( n > 7 && !late );
		c[ CLASS.MEDIC ] = 1 + ToInt( n > 5 && !( n == 6 && two ) ) + ToInt( n > 9 );
		c[ CLASS.FIELDOPS ] = 1 + ToInt( n > 7 && late ) + ToInt( n > 8 );
		c[ CLASS.COVERTOPS ] = ToInt( n > 4 && !( n == 5 && two ) );
		c[ CLASS.SOLDIER ] = ToInt( n > 4 ) + ToInt( n > 6 && !( n == 7 && two ) );
		if ( Map.Driving && n > 3 && n < 7 )
		{
			// two men with the Panzerfaust against the truck are worth more than the sniper, or with four men the field ops and
			// the second engineer
			c[ CLASS.COVERTOPS ] = 0;
			c[ CLASS.SOLDIER ] = 2;
			c[ CLASS.ENGINEER ] = 1;
			c[ CLASS.FIELDOPS ] = ToInt( n > 4 );
		}

		n = count[ TEAM.ALLIES ];
		c = Server.MinClassCount[ TEAM.ALLIES ];
		c[ CLASS.ENGINEER ] = 2 + ToInt( n > 8 );
		c[ CLASS.MEDIC ] = 1 + ToInt( n > 6 );
		c[ CLASS.FIELDOPS ] = 1 + ToInt( n > 9 );
		c[ CLASS.COVERTOPS ] = ToInt( n > 4 );
		c[ CLASS.SOLDIER ] = ToInt( n > 5 ) + ToInt( n > 7 );
		after = { @PATIENCE@ };		// for 5, 6, 7 and 8 players
		if ( Map.Driving && n > 4 && n < 9 && Map.Lost >= after[ n - 5 ] )
		{
			// the truck stands damaged for more than half of its way, and often no engineer is alive near it: a third one is worth
			// more there than the covert ops
			c[ CLASS.COVERTOPS ] = 0;
			c[ CLASS.ENGINEER ] = c[ CLASS.ENGINEER ] + 1;
		}
	},

	// May this bot fire the Panzerfaust at its target? Omni-Bot does not look for mates in the line of fire: a wave that runs out of
	// the building in a row shot its own first men, and the shooter with them. No rocket while a mate is in the way or at the target.
	Clear = function( bot, target )
	{
		from = bot.GetPosition();
		way = GetEntPosition( target ) - from;
		far = way.Length();
		way = way * ( 1.0 / Max( far, 1.0 ) );
		me = bot.GetGameId();
		for ( i = 0; i < 64; i += 1 )
		{
			if ( i != me && EntityIsValid( i ) && GetEntTeam( i ) == bot.GetTeam() && !GetEntFlags( i, ENTFLAG.DEAD ) )
			{
				v = GetEntPosition( i ) - from;
				along = v.DotProduct( way );
				if ( along > 0 && along < far + @SPLASH@ )
				{
					side = v - way * along;
					side = side.Length();
					if ( side < @LANE@ || along > far - @SPLASH@ && side < @SPLASH@ ) { return false; }
				}
			}
		}
		return true;
	},

	// how much a bot wants the Panzerfaust, Omni-Bot asks for every enemy in sight; 0 = he takes another weapon and keeps the rocket
	Rocket = function( bot, info )
	{
		target = bot.GetTarget();
		if ( info.Class == CLASS.BREAKABLE ) { return 0; }
		if ( !target || info.Distance < 400 ) { return 0.2; }
		id = bot.GetGameId();
		if ( Map.Asked[ id ] != GetTime() )
		{
			Map.Asked[ id ] = GetTime();
			Map.Free[ id ] = Map.Clear( bot, target );
		}
		if ( Map.Free[ id ] ) { return 0.8; }
		return 0;
	},

	Rockets = function()
	{
		foreach ( bot in BotTable )
		{
			if ( bot.GetClass() == CLASS.SOLDIER )
			{
				gun = bot.GetWeapon( WEAPON.PANZERFAUST );
				if ( gun ) { gun.PrimaryFire.CalculateDesirability = Map.Rocket; }
			}
		}
	},

	// The places outside lie up to 9000 from the camp a sniper comes from. He takes one that belongs to his camp, or none at all.
	Nearby = function()
	{
		foreach ( bot in BotTable )
		{
			if ( bot.GetTeam() == TEAM.ALLIES && bot.GetClass() == CLASS.COVERTOPS )
			{
				spot = Map.Spot[ bot.GetGameId() ];
				key = "" + spot + Map.State;
				if ( spot == null || key == Map.Sniper ) { return; }
				Map.Sniper = key;
				foreach ( name and camps in Map.Camp )
				{
					p = 0.86 * ToInt( spot == 0 );			// from the Control Room every place that is switched on
					foreach ( camp in camps ) { if ( camp == spot ) { p = 0.86; } }
					SetGoalPriority( name, p, TEAM.ALLIES, CLASS.COVERTOPS );
				}
				return;
			}
		}
	},

	// Behind a scope Omni-Bot sees 8000 far whatever OnBotJoin says, through a fog in which a player sees next to nothing at 3500.
	// And a sniper on the way to his place does not stop for enemies far away: with one in sight he looks at him instead of at the
	// ladder and never gets up.
	Scopes = function()
	{
		foreach ( bot in BotTable )
		{
			see = @SCOPE@;
			far = false;
			if ( bot.GetClass() == CLASS.COVERTOPS && bot.MaxViewDistanceNormal )
			{
				m = bot.GetMapGoalName();
				if ( m && Map.Perch[ m ] )
				{
					see = Map.Perch[ m ];
					goal = GetGoal( m );
					way = goal.GetPosition() - bot.GetPosition();
					far = way.Length() > 90;
				}
			}
			if ( bot.MaxViewDistanceZoom && bot.MaxViewDistanceZoom != see ) { bot.MaxViewDistanceZoom = see; }
			if ( far && !bot.SeesNormal )
			{
				bot.SeesNormal = bot.MaxViewDistanceNormal;
				bot.MaxViewDistanceNormal = @WALK@;
				bot.MaxViewDistance = @WALK@;
			}
			else if ( !far && bot.SeesNormal )
			{
				bot.MaxViewDistanceNormal = bot.SeesNormal;
				bot.MaxViewDistance = bot.SeesNormal;
				bot.SeesNormal = null;
			}
		}
	},

	// An engineer has reached the damaged truck. Omni-Bot would now walk towards the goal while he works, and that is truck_repair, high
	// in the sky over the yard: he ran against the bank or the truck until he gave up, or left. Here he stays at the truck until it drives.
	Repair = function( goal )
	{
		bot = goal.Bot;
		bot.DoNotKill = true;
		goal.Position = GetEntityWorldSpace( goal.VehicleEnt, Vec3( 140, 0, 40 ) );
		goal.AddAimRequest( Priority.High, "position", goal.Position );
		goal.AddWeaponRequest( WEAPON.PLIERS );
		goal.BlockForWeaponChange( WEAPON.PLIERS );
		for ( i = 0; i < 400 && bot.GetConstructableState( goal.TargetEntity ) > 0; i += 1 )
		{
			bot.ResetStuckTime();		// he works, he is not stuck: without this he kills himself after five seconds
			bot.MoveTowards( goal.Position );
			bot.HoldButton( BTN.ATTACK1, 99 );
			yield();
		}
	},

	// looks at the state of the round, not at the last event: it does not matter who did it, bot or player, or in which order
	Watch = function()
	{
		tick = 0;
		while ( 1 )
		{
			if ( tick % 5 == 0 ) { Map.Classes(); }
			Map.Rockets();
			Map.Scopes();
			tick += 1;
			ph = Map.Stage();
			if ( ph == 3 ) { Map.Held += 1; }
			if ( ph == 7 && Map.Wreck ) { Map.Lost += 1; }
			leg = Map.Leg();
			state = "" + ph + leg;
			foreach ( flag in { Map.Mantrap, Map.Power, Map.Card, Map.CardOut, Map.Tapes, Map.Terminal, Map.Late, Map.Gate, Map.Rear, Map.Culvert, Map.InGate, Map.Many } ) { state = state + ToInt( flag ); }
			if ( state != Map.State )
			{
				Map.State = state;
				Map.Shift( ph, leg );
				Map.Log( "state " + state );
			}
			Map.Nearby();
			sleep( 1 );
		}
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
		Map.Sewer = true;
		if ( !Map.Power ) { Map.Power_On(); Map.On( TEAM.AXIS, "BUILD_Sewer_Barricade" ); }
	},

	// ATTACK_power_2 lies in the sewer, behind the grate: without a way through it a bot only stands in front of the boards
	Power_On = function()
	{
		Map.On( TEAM.ALLIES, { "PLANT_Power_Distribution", "ATTACK_power_.*" } );
		if ( !Map.Sewer ) { Map.Off( TEAM.ALLIES, "ATTACK_power_2" ); }
	},

	Sewer_Locked = function()
	{
		Map.Flag( { "sewer_grate" }, "closed", true );
		Map.Log( "sewer boarded up" );
		Map.Sewer = false;
		Map.Off( TEAM.ALLIES, "ATTACK_power_2" );
		if ( !Map.Power && !Map.Mantrap ) { Map.On( TEAM.ALLIES, "PLANT_Sewer_Barricade" ); }
	},

	Sewer_Blown = function()
	{
		Map.Open( { "sewer_grate" }, "closed" );
		Map.Log( "sewer barricade blown" );
		Map.Off( TEAM.ALLIES, "PLANT_Sewer_Barricade" );
		Map.Sewer = true;
		if ( !Map.Power ) { Map.On( TEAM.ALLIES, "ATTACK_power_2" ); }
	},

	Perimeter_Open = function()
	{
		if ( Map.Perimeter ) { return; }
		Map.Perimeter = true;

		// the gate stays a target, it is the short way for everybody and the way out for the truck
		SetGoalPriority( "PLANT_Main_Gate", 0.6, TEAM.ALLIES );
		SetGoalPriority( "PLANT_Rear_Turnstile", 0.4, TEAM.ALLIES );
		Map.Off( TEAM.ALLIES, { "ATTACK_gate_.*", "ATTACK_rear_.*", "PLANT_Drainage_Culvert", ".*ARTILLERY.*" } );
		Map.On( TEAM.ALLIES, { "BUILD_Mantrap_Card_Reader", "ATTACK_mantrap_.*" } );
		Map.Off( TEAM.AXIS, ".*ARTILLERY.*" );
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
		if ( !Map.Power ) { Map.Power_On(); }

		Map.On( TEAM.AXIS, "PLANT_Command_Post" );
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
		if ( !Map.Mantrap ) { Map.On( TEAM.ALLIES, { "CHECKPOINT_noc_flag", "ATTACK_control_.*" } ); }
		Map.Card_On();
	},

	// the key card goes from the office to the reader at the vault
	Card_On = function()
	{
		if ( Map.Card ) { return; }
		Map.On( TEAM.ALLIES, { "FLAG_keycard", "CAPPOINT_Vault_Reader" } );
	},

	Card_Taken = function()
	{
		Map.Log( "key card taken" );
		Map.CardOut = true;
	},

	Card_Returned = function()
	{
		Map.Log( "key card returned" );
		Map.CardOut = false;
	},

	Card_Used = function()
	{
		Map.Card = true;
		Map.CardOut = false;
		Map.Log( "key card used" );
		Map.Off( TEAM.ALLIES, { "FLAG_keycard", "CAPPOINT_Vault_Reader" } );
	},

	// --- stage 4 ---
	Vault_Open = function()
	{
		Map.Vault = true;
		Map.Open( { "vault_door" }, "closed" );
		Map.Log( "vault" );
		Map.On( TEAM.ALLIES, { "FLAG_tapes", "CAPPOINT_Uplink_Terminal" } );
	},

	Tapes_Taken = function()
	{
		if ( !Map.Vault || Map.Sending ) { return; }
		Map.Stolen = true;
		Map.Tapes = true;
		Map.Log( "tapes taken" );
		Map.On( TEAM.ALLIES, "ATTACK_hold_.*" );
	},

	Tapes_Returned = function()
	{
		if ( Map.Sending ) { return; }
		Map.Log( "tapes returned" );
		Map.Tapes = false;
		Map.Off( TEAM.ALLIES, "ATTACK_hold_.*" );
	},

	// --- stage 5 ---
	// Dynamite ticks for 30 s and arming it takes a while: nobody starts with it in the second half of the transmission.
	Too_Late = function( start )
	{
		sleep( 14 );
		if ( start == Map.Starts ) { Map.Late = true; }
	},

	Uplink_Started = function()
	{
		Map.Log( "uplink established" );
		Map.Late = false;
		Map.Starts += 1;
		thread( Map.Too_Late, Map.Starts );
		if ( Map.Sending ) { return; }
		Map.Sending = true;
		Map.Tapes = false;
		Map.Off( TEAM.ALLIES, { "FLAG_tapes", "CAPPOINT_Uplink_Terminal" } );
		Map.On( TEAM.ALLIES, { "ATTACK_hold_.*", "BUILD_Uplink_Terminal" } );
		// nothing is more important than somebody at the terminal
		SetGoalPriority( "ATTACK_hold_.*", 0.95, TEAM.ALLIES );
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

	Half = function() { Map.Late = true; Map.Log( "transmission 30 s left" ); },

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
		Map.Off( TEAM.AXIS, "PLANT_Command_Post" );
		SetGoalPriority( "CHECKPOINT_noc_flag", 0.94, TEAM.ALLIES );		// the spawn next to the truck
		Util.SetMaxUsersInProgress( 2, "CHECKPOINT_noc_flag" );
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
	},

	Truck_Damaged = function() { Map.Wreck = true; Map.Log( "truck damaged" ); },
	Truck_Repaired = function() { Map.Wreck = false; Map.Log( "truck repaired, " + Map.Lost + " s lost so far" ); },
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

	// one name in each call: Omni-Bot 0.92 stops at a list here
	foreach ( name in { "DEFEND_.*", "ATTACK_.*", "SNIPE_.*", "MOUNTMG42_.*", "MOBILEMG42_.*", "MOBILEMORTAR_.*", "CAMP_.*", "PLANTMINE_.*",
		"SMOKEBOMB_.*", "AIRSTRIKE_.*", "CALLARTILLERY_.*", "GRENADE_.*", "BUILD_Command_Post", "PLANT_Command_Post" } ) { Util.SetMaxUsers( 1, name ); }
	// one engineer for each way in
	foreach ( name in { "PLANT_Drainage_Culvert", "PLANT_Rear_Turnstile", "PLANT_Main_Gate", "FLAG_plaque.*", "PLANT_Uplink_Terminal" } ) { Util.SetMaxUsersInProgress( 1, name ); }
	foreach ( name in { "CHECKPOINT_noc_flag", "BUILD_Mantrap_Card_Reader", "FLAG_tapes", "FLAG_keycard", "BUILD_Truck", "PLANT_Power_Distribution" } ) { Util.SetMaxUsersInProgress( 2, name ); }
	Util.SetMaxUsers( 6, "ESCORT_truck" );
	Util.SetMaxUsers( 1, "PLANT_Sewer_Grate" );

	SetMapGoalProperties( "ATTACK_.*", { MinCampTime = 8, MaxCampTime = 20 } );
	SetMapGoalProperties( "ATTACK_hold_.*", { MinCampTime = 60, MaxCampTime = 90 } );
	SetMapGoalProperties( "DEFEND_.*", { MinCampTime = 15, MaxCampTime = 35 } );
	SetMapGoalProperties( "MOUNTMG42_.*", { MinCampTime = 20, MaxCampTime = 60 } );
	SetMapGoalProperties( "MOBILEMG42_.*", { MinCampTime = 30, MaxCampTime = 60 } );
	SetMapGoalProperties( "SNIPE_.*", { MinCampTime = 30, MaxCampTime = 60 } );
	// no steps to the side in a fight: a tree and a tree stand have an edge all around
	foreach ( name in { "SNIPE_allied_tree_.*", "SNIPE_allied_stand" } ) { SetMapGoalProperties( name, { DisableCM = 1 } ); }
	SetMapGoalProperties( "CAMP_.*", { MinCampTime = 20, MaxCampTime = 40 } );
	SetMapGoalProperties( "DEFEND_card_1", { MinCampTime = 60, MaxCampTime = 90 } );

	SetGoalPriority( "PLANT_Main_Gate", 0.9, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Rear_Turnstile", 0.9, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Drainage_Culvert", 0.9, TEAM.ALLIES );
	SetGoalPriority( "BUILD_Mantrap_Card_Reader", 0.95, TEAM.ALLIES );
	SetGoalPriority( "PLANT_Power_Distribution", 0.92, TEAM.ALLIES );
	SetGoalPriority( "CHECKPOINT_noc_flag", 0.85, TEAM.ALLIES );
	// what was dropped comes first for everybody who is near it
	SetGoalPriority( "FLAGRETURN_.*", 0.98, TEAM.AXIS, 0, true );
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
	SetGoalPriority( "BUILD_Truck", 0.95, TEAM.ALLIES );
	SetGoalPriority( "ESCORT_truck", 0.9, TEAM.ALLIES );
	// Omni-Bot walks to the middle of the objective, right into the boards it builds, and gets crushed: stay on the side of the hall
	SetMapGoalProperties( "BUILD_Sewer_Barricade", { PaththroughFunction = function( goal ) { goal.Position = @BOARDS@; } } );
	SetMapGoalProperties( "BUILD_Truck", { Vehicle = "MOVER_truck", Offsets = { @OFFSETS@ }, PaththroughFunction = Map.Repair } );

	// one of several ways is drawn every time a bot sets out
	way = {};
@WAYS@	Util.Routes( way );

	Util.DisableGoal( ".*", true );
	Map.On( TEAM.ALLIES, { "PLANT_Main_Gate", "PLANT_Rear_Turnstile", "PLANT_Drainage_Culvert", "ATTACK_gate_.*", "ATTACK_rear_.*",
		"ARTILLERY_S_yard.*", "CALLARTILLERY_yard.*", "AMMOCAB_cab_allied.*", "HEALTHCAB_cab_allied.*", "AMMOCAB_cab_noc.*", "HEALTHCAB_cab_noc.*" } );
	Map.On( TEAM.AXIS, { "ARTILLERY_S_road.*", "CALLARTILLERY_road.*", "AMMOCAB_cab_[bnt].*", "HEALTHCAB_cab_[bnt].*" } );
	Map.Mortar = RandInt( 1, 4 ) == 1;
	if ( Map.Mortar ) { Map.Log( "plan: mortar" ); }
	// bots of both teams burn themselves with the flamethrower in the narrow halls
	WeaponTable.SetWeaponAvailability( CLASS.SOLDIER, WEAPON.FLAMETHROWER, false );
@EDGES@	thread( Map.Spread );
	thread( Map.Watch );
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
    use = "".join(f'\tUtil.AddUsePoint( "{n}", {{ {", ".join(place(q) for q in p)} }} );\n' for n, p in STAND.items())
    path.write_text(SCRIPT.replace("@TRIGGERS@", trig).replace("@USE@", use).replace("@ORDERS@", orders()).replace("@WAYS@", ways()).replace("@LANE@", str(LANE)).replace("@PATIENCE@", ", ".join(str(PATIENCE[n]) for n in (5, 6, 7, 8))).replace("@EDGES@", "".join("\tOnTriggerRegion( AABB(" + ", ".join(f"{v:.0f}" for v in (*a[:2], N.lower_z(a[2]), *b[:2], N.lower_z(b[2]))) + "), RegionTrigger.DisableCombatMovement );\n" for a, b in EDGES)).replace("@SPLASH@", str(SPLASH)).replace("@SCOPE@", str(SCOPE)).replace("@WALK@", str(WALK)).replace("@CAMP@", ", ".join(f"{n} = {{ {c[0]}, {c[1]} }}" for n, c in CAMP_OF.items())).replace("@PERCH@", ", ".join(f"{n} = {FAR.get(n, SCOPE)}" for n in ["SNIPE_tower"] + [m[4] for m in MORE if m[4].startswith("SNIPE_")])).replace("@TOWER@", str(L.TOWER[1] - 50)).replace("@BOARDS@", place(USE["BUILD_Sewer_Barricade"][0] + (4, 0, 40))).replace("@OFFSETS@", ", ".join(vec((x, y, 0)) for x, y in ESCORT)), encoding="utf-8", newline="\n")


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
    ents, closed, opened, fall = load_grid(path)
    closed.steep()
    opened.steep()
    print(f"{len(closed.z)} standing positions")
    net = Net(ents, closed, opened)
    net.portals()
    net.ladders()
    net.cover(seeds(ents, land))
    net.connect()
    goals = make_goals(net, Sight(ents), land)
    net.mend(fall)
    net.finish()
    renumber(goals)
    more_goals(goals, land)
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
