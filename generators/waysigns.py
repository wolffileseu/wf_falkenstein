"""Finger posts at every fork of the roads. The arrows follow the shortest way along roads and paths, so they stay right when a road moves."""
import math

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

import layout as L
from mapfmt import box

REL = "models/mapobjects/wf_falkenstein/"
STEP, TOP = 21, 136                       # distance of the boards, height of the first one
AHEAD = 420                               # the arrow points at the way this far ahead
# forks and starts, approximate; a free place beside the road is searched there
PLACES = {"sw": (-3700, -4330), "nw": (-4330, 4150), "ne": (4230, 4330), "se": (3650, -4530), "west fork": (-4058, 348), "south-west fork": (-2108, -2095),
          "culvert path": (-2919, -776), "turnstile path": (170, 2971), "north-east fork": (2261, 3044), "south fork": (-300, -1800), "east road": (4300, 0)}
SIGNS = []                                # (place, x, y, z, {destination: yaw}) for the checks


class Ways:
    def __init__(self, t):
        ends = {"gate": (0, -1152), "turnstile": L.PATHS["turnstile"], "culvert": L.PATHS["culvert"], "tunnel": (L.PORTAL_X, L.SPAWN["SE"][1])}
        x = np.arange(L.SPAWN["SE"][0], L.PORTAL_X + 1, 48)
        lines = [*t.roads.values(), *t.paths.values(), np.stack([x, np.full(len(x), L.SPAWN["SE"][1])], 1)]
        self.pts = np.vstack(lines)
        self.tree = cKDTree(self.pts)
        q = self.tree.query_pairs(135, output_type="ndarray")
        d = np.hypot(*(self.pts[q[:, 0]] - self.pts[q[:, 1]]).T)
        g = coo_matrix((np.r_[d, d] + 1e-6, (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 0]])), shape=(len(self.pts),) * 2).tocsr()
        self.dist, self.nxt = {}, {}
        for k, e in ends.items():
            self.dist[k], self.nxt[k] = dijkstra(g, indices=self.tree.query(e)[1], return_predecessors=True)

    def yaw(self, x, y, k):
        """Direction from a post to the way ahead, and the length of that way."""
        i = self.tree.query([x, y])[1]
        far = self.dist[k][i]
        assert np.isfinite(far), (x, y, k)
        while self.nxt[k][i] >= 0 and math.dist(self.pts[i], (x, y)) < AHEAD:
            i = self.nxt[k][i]
        return math.degrees(math.atan2(self.pts[i][1] - y, self.pts[i][0] - x)), far

    def arrivals(self, x, y):
        """Directions, seen from the post, from which people come."""
        d = np.hypot(*(self.pts - (x, y)).T)
        a = np.degrees(np.arctan2(*(self.pts[(d > AHEAD - 30) & (d < AHEAD + 60)] - (x, y)).T[::-1]))
        out = []
        for q in np.sort(a):
            if out and off(q, out[-1][-1]) < 15:
                out[-1].append(q)
            else:
                out.append([q])
        mid = [math.degrees(math.atan2(np.sin(np.radians(g)).mean(), np.cos(np.radians(g)).mean())) for g in out]
        return [q for i, q in enumerate(mid) if all(off(q, r) >= 25 for r in mid[:i])]


def off(a, b):
    return abs((a - b + 180) % 360 - 180)


def readable(yaw, roads, inward):
    """Turn a board just so far from its true direction that nobody who comes along a road looks at its edge."""
    own = min(roads, key=lambda r: off(r, yaw))
    see = lambda q: min([abs(math.sin(math.radians(q - r))) for r in roads if r != own] or [abs(math.sin(math.radians(q - own)))])
    turns = sorted(range(-50, 51, 5), key=lambda k: (abs(k), off(yaw + k, inward)))
    turns = [k for k in turns if own == min(roads, key=lambda r: off(r, yaw + k))]
    return yaw + next((k for k in turns if see(yaw + k) >= .57), max(turns, key=lambda k: see(yaw + k)))


def build(m, t):
    SIGNS.clear()
    w = Ways(t)
    taken = np.array([[float(v) for v in e.keys["origin"].split()[:2]] for e in m.ents
                      if e.keys.get("model", "").endswith(".md3") and "origin" in e.keys and "grass" not in e.keys["model"]])
    for name, (px, py) in PLACES.items():
        best = None
        for dx in range(-420, 421, 20):
            for dy in range(-420, 421, 20):
                x, y = px + dx, py + dy
                road = t.tree.query([x, y])[0]
                if not L.ROAD_HALF + 28 < road < L.ROAD_HALF + 80 or t.path_tree.query([x, y])[0] < 100 or max(abs(x), abs(y)) > L.PLAY - 250:
                    continue
                if np.hypot(*(taken - (x, y)).T).min() < 135:
                    continue
                z = [t.z_at(x + a, y + b) for a in (-48, 0, 48) for b in (-48, 0, 48)]
                score = math.hypot(dx, dy) + 6 * (max(z) - min(z))
                if best is None or score < best[0]:
                    best = score, x, y, round(min(z[4], *(t.z_at(x + a, y + b) for a in (-5, 5) for b in (-5, 5))))
        assert best, name
        _, x, y, z = best
        m.ent("misc_model", origin=(x, y, z), model=REL + "way_post.md3")
        m.add(box(x - 3, y - 3, z - 8, x + 3, y + 3, z + 150, "common/clipweap", True))
        yaws, roads = {}, w.arrivals(x, y)
        q = w.pts[w.tree.query([x, y])[1]]
        inward = math.degrees(math.atan2(q[1] - y, q[0] - x))
        for i, k in enumerate(sorted(w.dist, key=lambda k: w.yaw(x, y, k)[1])):        # the nearest one on top
            yaws[k] = readable(w.yaw(x, y, k)[0], roads, inward)
            m.ent("misc_model", origin=(x, y, z + TOP - STEP * i), angle=round(yaws[k]) % 360, model=f"{REL}way_{k}.md3")
        SIGNS.append((name, x, y, z, yaws))
        print(f"waysign {name}: ({x} {y} {z})", {k: (round(w.yaw(x, y, k)[0]), round(v)) for k, v in yaws.items()}, "roads", [round(r) for r in roads])
