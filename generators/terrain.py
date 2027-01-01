"""Terrain: author's height data + road network -> adaptive triangle mesh,
structural hull columns underneath, index map for texture layers."""
import math

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, maximum_filter
from scipy.spatial import cKDTree

import layout as L
import sewer
from geom import subtract
from mapfmt import CAULK, ROOT, Entity, Tex, box, terrain_prism

HALF = L.PLAY + L.RIM                       # 6144
N = 2 * HALF // L.GRID                      # 192 cells
XS = np.arange(N + 1) * L.GRID - HALF
TILE = 32
GRASS, ROAD, DIRT, PATH, ROCK, ROCK_Y, ROCK_T = range(7)  # rock last, see tools/blend.py; rock is textured from the side it looks to: from the east, from the north, or from above
LAYERS = 7


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def weights(q, x, y):
    """Barycentric weights of a point in a triangle of grid points."""
    (ax, ay), (bx, by), (cx, cy) = q
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det
    v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det
    return np.stack([u, v, 1 - u - v], -1)


def load_heights():
    """Row 0 is the north edge, column 0 the west edge (checked against sketch 01)."""
    h = np.genfromtxt(ROOT / "referenzen/gelaende/terrain_heights_81x81.csv", delimiter=",")
    return (gaussian_filter(h, 1.0) - L.HEIGHT_BASE) * L.HEIGHT_SCALE


def base_height(x, y):
    h = load_heights()
    col = (np.clip(x, -L.PLAY, L.PLAY) + L.PLAY) / 128.0
    row = (L.PLAY - np.clip(y, -L.PLAY, L.PLAY)) / 128.0
    return np.maximum(map_coordinates(h, [row, col], order=1), -40)


def resample(points, step=48):
    p = [np.array(L.sketch(*q)) for q in points]
    # Catmull-Rom keeps the hand-drawn curves smooth.
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        n = max(2, int(np.linalg.norm(p[i + 1] - p[i]) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                              + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    out.append(p[-2])
    return np.array(out)


def rect_dist(x, y, r):
    dx = np.maximum(np.maximum(r[0] - x, x - r[2]), 0)
    dy = np.maximum(np.maximum(r[1] - y, y - r[3]), 0)
    return np.hypot(dx, dy)


class Terrain:
    def __init__(self):
        self.roads = {k: resample(v) for k, v in L.ROADS.items()}
        pts = np.vstack(list(self.roads.values()))
        z = base_height(pts[:, 0], pts[:, 1])
        d = rect_dist(pts[:, 0], pts[:, 1], L.C)
        fixed = d < L.STRIP
        spawn_z = {}
        for k, (sx, sy) in L.SPAWN.items():
            spawn_z[k] = float(np.clip(base_height(np.array([sx]), np.array([sy]))[0], 0, 420))
        tree = cKDTree(pts)
        nb = tree.query_ball_point(pts, 260)
        idx = np.concatenate([np.array(n) for n in nb])
        owner = np.repeat(np.arange(len(pts)), [len(n) for n in nb])
        cnt = np.bincount(owner)
        for _ in range(220):
            z[fixed] = 0
            for k, (sx, sy) in L.SPAWN.items():
                z[np.hypot(pts[:, 0] - sx, pts[:, 1] - sy) < 420] = spawn_z[k]
            z = np.bincount(owner, z[idx]) / cnt
        z[fixed] = 0
        self.pts, self.z, self.tree, self.spawn_z = pts, z, tree, spawn_z
        # paths: slightly winding, from the road to the fence
        self.paths = {}
        for k, end in L.PATHS.items():
            q = pts[tree.query(end)[1]]
            s = np.linspace(0, 1, 40)[:, None]
            e = np.array(end, float)
            side = np.array([-(e - q)[1], (e - q)[0]]) / np.hypot(*(e - q))
            self.paths[k] = q + (e - q) * s + side * 70 * np.sin(s * 2 * np.pi) * s * (1 - s) * 4
        self.path_tree = cKDTree(np.vstack(list(self.paths.values())))
        # even gradient from the road down to the level strip
        self.path_z = []
        for p in self.paths.values():
            dc = rect_dist(p[:, 0], p[:, 1], L.C) - L.STRIP
            self.path_z.append(z[tree.query(p[0])[1]] * np.clip(dc / dc[0], 0, 1))
        self.path_z = np.concatenate(self.path_z)
        X, Y = np.meshgrid(XS, XS, indexing="ij")
        self.h, self.layer = self.field(X, Y)
        self.h, self.solid = np.rint(self.h).astype(int), np.rint(self.solid).astype(int)
        self._settled = False
        self._ground = self._tris = None

    def field(self, X, Y):
        q = np.stack([X.ravel(), Y.ravel()], 1)
        dist, near = self.tree.query(q, k=6)
        w = 1 / (dist ** 2 + 200)
        rz = ((self.z[near] * w).sum(1) / w.sum(1)).reshape(X.shape)
        d = dist[:, 0].reshape(X.shape)
        b = base_height(X, Y)
        rng = np.random.default_rng(7)
        noise = gaussian_filter(rng.normal(size=X.shape), 5)
        noise = noise / np.abs(noise).max()
        # Hills rise away from the roads and the plateau: they hide the roads from
        # each other exactly where the sketch is dark.
        dc = rect_dist(X, Y, L.C)
        far = np.minimum(np.maximum(d - L.ROAD_HALF - L.VERGE, 0), np.maximum(dc - L.STRIP - 40, 0))
        dp = self.path_tree.query(q)[0].reshape(X.shape)
        far = np.minimum(far, np.maximum(dp - 130, 0) * 1.5)
        for sx, sy in L.SPAWN.values():
            far = np.minimum(far, np.maximum(np.hypot(X - sx, Y - sy) - 480, 0))
        hill = 560 * smoothstep(far / 700) + 90 * noise * smoothstep(far / 500)
        # The massif between compound and north road / east road stays lower so the
        # dish can be seen from the roads.
        h = b * smoothstep(far / 900) + rz * (1 - smoothstep(far / 900)) + hill
        flat = smoothstep((d - L.ROAD_HALF - 24) / (L.VERGE + 60))
        h = rz * (1 - flat) + h * flat
        for k, (sx, sy) in L.SPAWN.items():
            t = smoothstep((np.hypot(X - sx, Y - sy) - 440) / 260)
            h = self.spawn_z[k] * (1 - t) + h * t
        t = smoothstep((dc - L.STRIP) / 300)
        h = h * t
        w = smoothstep((dp - 70) / 150)
        pz = self.path_z[self.path_tree.query(q)[1]].reshape(X.shape)
        h = np.where(d > L.ROAD_HALF, pz * (1 - w) + h * w, h)
        # Rim: steep ridge all around the playable area.
        e = np.maximum(np.abs(X), np.abs(Y))
        rim = smoothstep((e - (L.PLAY - 260)) / 640)
        h = h + rim * (np.maximum(1250 + 160 * noise - h, 200))
        # A cliff all around that nobody can walk up (tools/geocheck.py: escape).
        h = h + 480 * smoothstep((e - (L.PLAY - 230)) / 170)
        # Second, higher range behind the cliff, scenery only.
        peaks = gaussian_filter(rng.normal(size=X.shape), 9)
        peaks = peaks / np.abs(peaks).max()
        h = h + smoothstep((e - L.PLAY - 80) / 1300) * (650 + 420 * peaks)
        # Gorge in front of the tunnel.
        gx0, gy0 = L.SPAWN["SE"]
        h = h + 340 * smoothstep((X - gx0 - 130) / 160) * smoothstep((np.abs(Y - gy0) - 290) / 170) * (1 - smoothstep((np.abs(Y - gy0) - 600) / 1100))      # runs out gently
        # Round off the ridges where two slopes meet; roads, paths, camps and the cliff at the edge keep their shape.
        m = smoothstep((d - L.ROAD_HALF - 60) / 260) * smoothstep((dp - 110) / 200) * smoothstep((dc - L.STRIP - 20) / 250) * smoothstep((L.PLAY - 330 - e) / 200)
        for sx, sy in L.SPAWN.values():
            m = m * smoothstep((np.hypot(X - sx, Y - sy) - 480) / 250)
        h = h * (1 - m) + gaussian_filter(h, 2.0) * m
        # Cutting for the road tunnel to the next village.
        sx, sy = L.SPAWN["SE"]
        cut = (X >= sx) & (X <= L.PORTAL_X + L.PORTAL_LEN + 40) & (np.abs(Y - sy) <= 230)
        h = np.where(cut, self.spawn_z["SE"], h)
        # Behind the tunnel: the gorge opens into a valley, the road runs down towards the next village (seen through the tube only).
        self.solid = h                                                   # the closed mountain: nature.py keeps its places
        s, dy = np.maximum(X - (L.PORTAL_X + L.PORTAL_LEN), 0), np.abs(Y - sy + 60 * np.sin((X - L.PORTAL_X) / 330) * (X > 5800))
        q = np.clip(s - 140, 0, None)
        floor = self.spawn_z["SE"] - 0.30 * q ** 2 / (q + 150)
        half = 195 + 300 * smoothstep(s / 1300)                         # half width of the bottom, it widens like a funnel
        bank = 190 + 1050 * smoothstep(s / 1300)
        self.exit = (s > 0) & (dy < half + bank)
        edge = np.clip((dy - half) / bank, 0, 1) ** 1.25
        verge = (60 * smoothstep((dy - 150) / 260) + 45 * noise * smoothstep((dy - 150) / 120)) * (1 - edge)
        h = np.where(self.exit, floor * (1 - edge) + verge + h * edge + 170 * noise * np.sin(np.pi * edge), h)
        # The picture of the village (truck.py: beyond) ends above the ground. A crest in front of it hides its lower edge, also from high up in the tunnel.
        h = np.where((X >= L.PORTAL_X + 2060) & (np.abs(Y - sy) < 1200), np.maximum(h, self.spawn_z["SE"] - 276), h)
        h, stream = sewer.carve(X, Y, h)
        # the knoll between the path and the brook would break off steeply: some of its triangles got no light
        w = smoothstep(1.5 - np.hypot(X + 2430, Y + 640) / 260)
        h = np.where(stream, h, h * (1 - w) + np.minimum(h, gaussian_filter(h, 2.2)) * w)
        # Texture layers.
        gx, gy = np.gradient(h, L.GRID)
        slope = np.hypot(gx, gy)
        layer = np.full(X.shape, GRASS)
        layer[(slope > 0.85)] = ROCK
        layer[(noise > 0.45) & (slope < 0.6)] = DIRT
        layer[(dp < L.PATH_HALF) & (dc > 0)] = PATH
        layer[stream] = PATH
        layer[(d < L.ROAD_HALF - 8) & (dc > 0)] = ROAD
        self.brook = np.abs(X - sewer.middle(Y)) < 330
        self.brook &= (Y > sewer.Y0 - 130) & (Y < sewer.Y1 + 130)
        self.camp = np.zeros(X.shape, bool)
        for sx, sy in L.SPAWN.values():
            self.camp |= np.hypot(X - sx, Y - sy) < 900
            layer[np.hypot(X - sx, Y - sy) < 330] = ROAD
        layer[cut & (np.abs(Y - L.SPAWN["SE"][1]) < 150)] = ROAD
        layer[self.exit & (layer == DIRT)] = GRASS
        layer[self.exit & (dy < 125)] = ROAD
        # the road ends at the foot of a rock face
        layer[(slope > 0.7) & (layer != ROCK) & ((layer == ROAD) | (slope > 0.85)) & ~cut & ~(self.exit & (dy < 125)) & (dc > 0)] = ROCK
        foot = (np.hypot(X - L.SPAWN["NW"][0], Y - L.SPAWN["NW"][1]) < 1500) & (maximum_filter(slope, 3) > 1.2)
        layer[foot & ((layer == GRASS) | (layer == DIRT))] = ROCK           # one material on the rock face behind the camp
        # rock: the texture comes from the side the face looks to, the two directions blend into each other like any other layer
        sx, sy = gaussian_filter(np.abs(gx), 1.5), gaussian_filter(np.abs(gy), 1.5)
        layer[(layer == ROCK) & (sy > sx)] = ROCK_Y
        self.slope = slope
        return h, layer

    def z_at(self, x, y):
        """Terrain height at a world position (bilinear on the fine grid)."""
        if L.C[0] <= x <= L.C[2] and L.C[1] <= y <= L.C[3]:
            return 0.0
        return float(map_coordinates(self.ground(), [[(x + HALF) / L.GRID], [(y + HALF) / L.GRID]], order=1)[0])

    def ground(self):
        """Heights to stand on: the simplified mesh as it is built, not the fine grid it was made from."""
        if self.h is self.solid:                                         # nature.py looks for places on the closed mountain
            return self.h.astype(float)
        if self._ground is None:
            self._ground = self.mesh_heights()
        return self._ground

    def road_z(self, x, y):
        return float(self.z[self.tree.query([x, y])[1]])

    # --- mesh -------------------------------------------------------------------
    def triangles(self):
        if self._tris is None:
            self._tris = self.simplify()
        return self._tris

    def simplify(self):
        h, lay = self.h, self.layer
        c0, c1 = (L.C[0] + HALF) // L.GRID, (L.C[1] + HALF) // L.GRID
        c2, c3 = (L.C[2] + HALF) // L.GRID, (L.C[3] + HALF) // L.GRID
        levels = [[]]
        for i in range(0, N, TILE):
            for j in range(0, N, TILE):
                levels[0].append(((i, j), (i + TILE, j + TILE), (i + TILE, j)))
                levels[0].append(((i + TILE, j + TILE), (i, j), (i, j + TILE)))
        while True:
            nxt = []
            for a, b, c in levels[-1]:
                if (a[0] + b[0]) % 2 or (a[1] + b[1]) % 2:
                    break
                m = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
                nxt.append((c, a, m))
                nxt.append((b, c, m))
            else:
                levels.append(nxt)
                continue
            break
        cuts = [[(v + HALF) // L.GRID for v in r] for r in sewer.CUTS]
        err = {}
        dcg = rect_dist(XS[:, None], XS[None, :], L.C)
        droad = self.tree.query(np.stack(np.meshgrid(XS, XS, indexing="ij"), -1).reshape(-1, 2))[0].reshape(h.shape)
        for lv in range(len(levels) - 2, -1, -1):
            for a, b, c in levels[lv]:
                m = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
                e = abs(h[m] - (h[a] + h[b]) / 2)
                r = max(abs(XS[m[0]]), abs(XS[m[1]]))
                e *= 1.2 if self.brook[m] else 0.8 if self.exit[m] else 0.05 if r > L.PLAY + 160 else 0.07 if r > L.PLAY - 290 else (0.9 if droad[m] < 380 else 0.45)
                xs, ys = (a[0], b[0], c[0]), (a[1], b[1], c[1])
                x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
                # Never straddle the compound outline.
                if x0 < c2 and x1 > c0 and y0 < c3 and y1 > c1 and not (x0 >= c0 and x1 <= c2 and y0 >= c1 and y1 <= c3):
                    e = 1e9
                for q0, q1, q2, q3 in cuts:
                    if x0 < q2 and x1 > q0 and y0 < q3 and y1 > q1 and not (x0 >= q0 and x1 <= q2 and y0 >= q1 and y1 <= q3):
                        e = 1e9                              # nor the outfall and the culverts
                tilt = [self.slope[q] for q in (a, b, m)]
                if lv < len(levels) - 1 and max(tilt) > 0.7 and min(tilt) < 0.3 and self.camp[m]:
                    e = 1e9                                  # a narrow row at the foot of the walls around the camps, or the ground fades up the whole face
                if r <= L.PLAY and len({lay[a], lay[b], lay[m]}) > 1 and (ROAD in (lay[a], lay[b], lay[m]) or PATH in (lay[a], lay[b], lay[m])) and lv < len(levels) - 3:
                    e = 1e9
                if lv < len(levels) - 1:
                    for u, v in ((c, a), (b, c)):
                        if not ((u[0] + v[0]) % 2 or (u[1] + v[1]) % 2):
                            e = max(e, err.get(((u[0] + v[0]) // 2, (u[1] + v[1]) // 2), 0))
                err[m] = max(err.get(m, 0), e)
        out = []

        def rec(a, b, c, lv):
            if lv < len(levels) - 1:
                m = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
                if err.get(m, 0) > 11:
                    rec(c, a, m, lv + 1)
                    rec(b, c, m, lv + 1)
                    return
            cx, cy = (a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3
            if c0 < cx < c2 and c1 < cy < c3 or any(q0 < cx < q2 and q1 < cy < q3 for q0, q1, q2, q3 in cuts):
                return
            out.append((a, b, c))

        for t in levels[0]:
            rec(*t, 0)
        return out

    def two_layers(self):
        """The engine blends two layers per triangle; a third one shows up as a hard corner. First every triangle gets at most two
        materials, then every point of the rock the direction its texture comes from."""
        tris = self.triangles()                 # the mesh itself stays, otherwise the repair would never settle
        if self._settled:
            return tris
        lay = self.layer
        lay[(lay == ROCK_Y) | (lay == ROCK_T)] = ROCK
        # "blur" is the stretching a view from the east, from the north and from above would cause around a point. Level ground counts
        # more, there one walks over it: from the side, the foot of a rock face would be nothing but streaks.
        blur, size, around, steep, wall = {}, {}, {}, [], set()
        for q in tris:
            p = [np.array([XS[v[0]], XS[v[1]], self.h[v]], float) for v in q]
            n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
            area = np.linalg.norm(n)
            u = n / area
            area *= 8 if u[2] > 0.7 else 1
            if u[2] < 0.5:
                steep.append(q)
            for v in q:
                blur[v] = blur.get(v, 0) + area * (np.maximum(0.4 - u, 0) / 0.4 - 0.02 * u)
                size[v] = size.get(v, 0) + area
                around.setdefault(v, []).append(q)
        fit = lambda v, k: blur[v][{ROCK: 0, ROCK_Y: 1}.get(int(k), 2)] / size[v]
        # the level road stays asphalt whatever happens around it; beside it a verge of grass, never a third material
        lock = {v for v in blur if lay[v] == ROAD and self.slope[v] < 0.3}
        verge = {v for q in tris if lock & set(q) for v in q} - lock
        upper = {v for q in steep for v in sorted(q, key=lambda v: self.h[v])[1:]} - lock     # where a wall stands right beside the road, no grass runs up it
        verge -= upper
        for v in verge:
            if lay[v] != ROAD:
                lay[v] = GRASS
        for q in steep:                         # grass and asphalt do not run up a wall: its two upper corners are rock, the foot as well away from the road
            for k, v in enumerate(sorted(q, key=lambda v: self.h[v])):
                if v in upper or v not in verge | lock and (k or lay[v] in (GRASS, DIRT)):
                    lay[v] = ROCK
                    wall.add(v)
        plan = lay.copy()                       # leaving it costs, most of all new asphalt and a wall that is not rock
        for seed in (6, 7, 11, 12, 5, 8, 9, 10):        # not every way of the search leads out; the order is fixed, so every build gives the same map
            try:
                self.repair(tris, around, lambda v, new: 0 if new == plan[v] else 0.2 + 1.5 * (new == ROAD) + 0.6 * (v in wall), lock, {v for v in blur if plan[v] != ROAD and self.tree.query((XS[v[0]], XS[v[1]]))[0] > L.ROAD_HALF + 190}, upper, seed)
                break
            except AssertionError as e:
                print(f"terrain: seed {seed} gives up, {e}")
                lay[:] = plan
        else:
            raise AssertionError("no seed gets rid of the triangles with three layers")
        for v in blur:                          # three directions may meet in a triangle: it is the same rock, tools/blend.py joins them
            if lay[v] == ROCK:
                lay[v] = min((ROCK_T, ROCK, ROCK_Y), key=lambda k: fit(v, k))
        self._settled = True
        return tris

    def repair(self, tris, around, cost, lock, dry=(), wall=(), seed=5):
        """Changes single points until no triangle has three layers. A change is weighed by the triangles it leaves and by its cost. dry: no asphalt here. wall: leaving the rock stays expensive to the end."""
        three = lambda q: len({int(self.layer[v]) for v in q}) == 3
        rng, off = np.random.default_rng(seed), {v for v in around if self.layer[v] != ROAD}
        bad = dict.fromkeys(q for q in tris if three(q))               # ordered, so that every build gives the same map
        for step in range(200000):
            if not bad:
                return
            ease = max(0, 1 - step / 30000)                           # the last ones only vanish in pairs and have to travel for it
            q = list(bad)[int(rng.integers(min(len(bad), 50)))]
            best, heat = None, 4 * rng.random() ** 4                  # mostly the best change, now and then another: that leads out of dead ends
            for v in q:
                if v in lock:
                    continue
                old = self.layer[v]
                before = sum(map(three, around[v])) + ease * cost(v, int(old)) + 2 * (v in wall and old < ROCK)
                for new in sorted({int(self.layer[w]) for w in q} - {int(old)}):
                    if new == ROAD and v in dry:
                        continue
                    self.layer[v] = new
                    score = sum(map(three, around[v])) + ease * cost(v, new) + 2 * (v in wall and new < ROCK) - before + heat * rng.random() + (v in off) * (int(new == ROAD) - int(old == ROAD))
                    if best is None or score < best[0]:
                        best = (score, v, new)
                self.layer[v] = old
            if best is None:
                continue
            self.layer[best[1]] = best[2]
            for r in around[best[1]]:
                if three(r):
                    bad[r] = None
                else:
                    bad.pop(r, None)
        raise AssertionError(f"{len(bad)} triangles with three layers")

    def build(self, m, holes):
        tris = self.two_layers()
        P = lambda q: (int(XS[q[0]]), int(XS[q[1]]), int(self.h[q]))
        g = Entity("func_group", _indexmap="maps/wf_falkenstein_index.tga", _layers=LAYERS, _shader="wf_falkenstein/terrain", _lightmapscale=4)
        for a, b, c in tris:
            pa, pb, pc = P(a), P(b), P(c)
            if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) < 0:
                pb, pc = pc, pb
            g.brushes.append(terrain_prism(pa, pb, pc, 16, "wf_falkenstein/terrain"))
        m.ents.append(g)                                                 # the index map is spread over its bounds: the whole terrain
        self.write_index()
        cols = self.columns(m, holes)
        print(f"terrain: {len(tris)} triangles, {cols} hull columns, height {self.h.min()}..{self.h.max()}")

    def raster(self, k=8):
        """Number of the triangle and weights of its corners for every pixel, k pixels to a cell."""
        num, wgt = np.full((N * k, N * k), -1), np.zeros((N * k, N * k, 3))
        for r, q in enumerate(self.triangles()):
            (ax, ay), (bx, by), (cx, cy) = q
            i, j = np.meshgrid(np.arange(min(ax, bx, cx) * k, max(ax, bx, cx) * k), np.arange(min(ay, by, cy) * k, max(ay, by, cy) * k), indexing="ij")
            w = weights(q, (i + 0.5) / k, (j + 0.5) / k)
            inside = w.min(-1) >= -1e-9
            num[i[inside], j[inside]], wgt[i[inside], j[inside]] = r, w[inside]
        near = distance_transform_edt(num < 0, return_distances=False, return_indices=True)      # the holes take over their edge
        return num[tuple(near)], wgt[tuple(near)]

    def write_index(self):
        """q3map2 cuts the triangles and looks up the layer of every new point as well. Each pixel therefore carries the layer of the
        corner with the greatest weight in its own triangle, so that no cut picks up the layer of a point next door."""
        from PIL import Image
        num, wgt = self.raster()
        corner = np.array([[self.layer[p] for p in q] for q in self.triangles()], np.uint8)
        img = np.take_along_axis(corner[num], wgt.argmax(-1)[..., None], -1)[..., 0]
        # s runs west -> east, t north -> south
        rgb = ((img.T[::-1] + 0.5) * 256 / LAYERS).astype(np.uint8)
        Image.fromarray(np.stack([rgb] * 3, -1)).save(ROOT / "src/maps/wf_falkenstein_index.tga", compression="tga_rle")

    def mesh_heights(self):
        """Height of the simplified mesh at every grid point (its edges run
        through grid points, so the minimum of a cell is found there)."""
        H = np.minimum(self.h, 1e9).astype(float).copy()
        for a, b, c in self.triangles():
            x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
            y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
            X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), indexing="ij")
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det
            v = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det
            ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            H[X[ok], Y[ok]] = (self.h[a] + u * (self.h[b] - self.h[a]) + v * (self.h[c] - self.h[a]))[ok]
        return H

    def columns(self, m, holes):
        """Structural caulk hull below the terrain; doubles as VIS blocker."""
        S = 512
        n = 2 * HALF // S
        k = S // L.GRID
        c = L.C
        mesh = self.mesh_heights()
        top = np.zeros((n, n), int)
        for i in range(n):
            for j in range(n):
                lo = int(mesh[i * k:i * k + k + 1, j * k:j * k + k + 1].min())
                x, y = i * S - HALF, j * S - HALF
                for a, b, c1, d, z in sewer.underground():
                    if x < c1 and x + S > a and y < d and y + S > b:
                        lo = min(lo, z + 24)
                top[i, j] = (lo - 40) // 64 * 64
        used = np.zeros((n, n), bool)
        cnt = 0
        strip = (c[0] - 64, c[1] - 64, c[2] + 64, c[3] + 64)
        for i in range(n):
            for j in range(n):
                if used[i, j]:
                    continue
                t = top[i, j]
                w = 1
                while i + w < n and not used[i + w, j] and top[i + w, j] == t:
                    w += 1
                d = 1
                while j + d < n and not used[i:i + w, j + d].any() and (top[i:i + w, j + d] == t).all():
                    d += 1
                used[i:i + w, j:j + d] = True
                r = (i * S - HALF, j * S - HALF, (i + w) * S - HALF, (j + d) * S - HALF)
                for q in subtract(r, [c]):
                    m.add(box(q[0], q[1], L.Z_BOTTOM, q[2], q[3], max(t, L.Z_BOTTOM + 64), CAULK))
                    cnt += 1
        # Below the yard slab, with holes for everything underground.
        for q in subtract(c, holes):
            m.add(box(q[0], q[1], L.Z_BOTTOM, q[2], q[3], -16, CAULK))
            cnt += 1
        for h in holes:
            m.add(box(h[0], h[1], L.Z_BOTTOM - 16, h[2], h[3], L.Z_BOTTOM, CAULK))
        s = "textures/" and "wf_falkenstein/sky"
        T, H = L.SKY_TOP, HALF
        zb = L.Z_BOTTOM - 16
        m.add(box(-H - 16, -H - 16, T, H + 16, H + 16, T + 16, {"b": s}),
              box(-H - 16, -H - 16, zb, -H, H + 16, T, {"e": s}), box(H, -H - 16, zb, H + 16, H + 16, T, {"w": s}),
              box(-H, -H - 16, zb, H, -H, T, {"n": s}), box(-H, H, zb, H, H + 16, T, {"s": s}))
        e = L.PLAY + 150
        m.add(box(-e - 16, -e, -64, -e, e, T, "common/clip", True), box(e, -e, -64, e + 16, e, T, "common/clip", True),
              box(-e, -e - 16, -64, e, -e, T, "common/clip", True), box(-e, e, -64, e, e + 16, T, "common/clip", True))
        # spectators bump into this lid instead of flying over the mountains; only players are stopped, no missiles
        m.add(box(-e, -e, L.FLY_TOP, e, e, L.FLY_TOP + 16, "common/clip", True))
        return cnt


if __name__ == "__main__":
    from PIL import Image
    t = Terrain()
    tr = t.triangles()
    s = np.clip((t.h - t.h.min()) / (t.h.max() - t.h.min()), 0, 1)
    img = np.stack([s * 255] * 3, -1).astype(np.uint8)
    img[t.layer == ROAD] = (190, 140, 100)
    rock = np.isin(t.layer, (ROCK, ROCK_Y, ROCK_T))
    img[rock] = img[rock] // 2 + np.array([60, 0, 0], np.uint8)
    im = Image.fromarray(img.transpose(1, 0, 2)[::-1]).resize((960, 960), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    f = lambda q: (q[0] * 960 / 193 + 2, 960 - q[1] * 960 / 193 - 2)
    for a, b, c in tr:
        d.line([f(a), f(b), f(c), f(a)], fill=(80, 120, 200))
    im.save(ROOT / "build/analysis/terrain_mesh.png")
    print(len(tr), "triangles; heights", t.h.min(), t.h.max(), "spawns", t.spawn_z)
    gz = [np.abs(np.diff(t.z[:1]))]
    for k, r in t.roads.items():
        zz = np.array([t.z_at(*p) for p in r])
        ds = np.hypot(*np.diff(r, axis=0).T)
        print(k, "length", int(ds.sum()), "max grade %.2f" % np.max(np.abs(np.diff(zz)) / np.maximum(ds, 1)))
