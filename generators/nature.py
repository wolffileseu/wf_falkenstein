"""Forest, bushes and rocks in the valley: baked models, trunks and rocks are solid."""
import math

import numpy as np

import layout as L
import md3
from mapfmt import box, hull
from terrain import HALF

# trees with a sniper platform on clearings with a view of the yard: x, y, yaw of the open side
STANDS = [(1580, 2700, 270), (-500, -2740, 90), (-2900, 780, 0)]
# trees that can be climbed, for snipers: the trunk nearest to the place is taken. Chosen by what is seen from the top of the trunk (eye 254
# above its foot) free of walls and crowns: the gate with the south yard, the rear turnstile with the north-east yard, the east yard, the
# west yard with the culvert, the truck between the gate and the village. No spawn point is nearer than 2400: both outposts stand open in the
# yard, and every tree that sees none of their points sees nothing of the fight either.
CLIMB = [(-1049, -2868), (2007, 2602), (1997, 1324), (-2322, -468), (327, -3176)]

REL = "models/mapobjects/wf_falkenstein/"
TREES = ("tree_spruce_a", "tree_spruce_a", "tree_spruce_b", "tree_spruce_b", "tree_spruce_c", "tree_birch", "tree_dead")

RIM = 5000                              # players get as far as 4856 (tools/geocheck.py: escape)


def build(m, t):
    rng = np.random.default_rng(1944)
    placed = np.empty((0, 2))
    count, trunks = {}, {}

    def stand(x, y, yaw):
        c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw]
        z = round(min(t.z_at(x, y) + 8, t.z_at(x + 44 * c + 60 * s, y + 44 * s - 60 * c)))
        m.ent("misc_model", origin=(x, y, z), angle=yaw, model=f"{REL}tree_stand.md3", _cs=0)

        def b(x0, y0, z0, x1, y1, z1, tex):
            p, q = (x0 * c - y0 * s, x0 * s + y0 * c), (x1 * c - y1 * s, x1 * s + y1 * c)
            m.add(box(x + min(p[0], q[0]), y + min(p[1], q[1]), z + z0, x + max(p[0], q[0]), y + max(p[1], q[1]), z + z1, tex, True))
        b(-14, -14, -16, 14, 14, 300, "common/clipweap")
        b(-14, -48, 170, 82, 48, 176, "common/clipweap")
        for r in ((80, -48, 84, 48), (-14, 46, 82, 50), (-14, -50, 22, -46), (66, -50, 82, -46)):
            b(r[0], r[1], 176, r[2], r[3], 208, "common/clip")
        b(28, -57, 0, 60, -50, 200, "common/ladder")

    for q in STANDS:
        stand(*q)

    def in_view(x, y):
        """Clearing around a stand and a gap in front of it."""
        for a, b, yaw in STANDS:
            d = math.dist((x, y), (a, b))
            off = abs((math.degrees(math.atan2(y - b, x - a)) - yaw + 180) % 360 - 180)
            if d < 230 or (d < 900 and off < 40):
                return True
        return False

    def free(x, y, road, gap):
        if gap > 90 and in_view(x, y):
            return False
        c, s = L.C, L.STRIP + 110
        if c[0] - s < x < c[2] + s and c[1] - s < y < c[3] + s:
            return False
        if t.path_tree.query([x, y])[0] < 125:
            return False
        if t.tree.query([x, y])[0] < road or any(math.dist((x, y), p) < 560 for p in L.SPAWN.values()):
            return False
        if x > L.PORTAL_X - 700 and abs(y - L.SPAWN["SE"][1]) < 620:         # tunnel and its gorge
            return False
        return not len(placed) or np.hypot(*(placed - (x, y)).T).min() > gap

    first = len(m.ents)
    real, t.h = t.h, t.solid                                   # the valley behind the tunnel leaves every other tree where it was
    dug = lambda x, y: x > L.PORTAL_X and t.exit[round((x + HALF) / L.GRID), round((y + HALF) / L.GRID)]

    def put(name, x, y, sink=0.0, scale=1.0):
        t.h = real                                           # places as ever, but on the ground as it is now
        z = min(t.z_at(x + a, y + b) for a in (-12, 12) for b in (-12, 12)) - sink
        yaw = int(rng.integers(360))
        if name == "log":                                    # climb over it or walk around it
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            u = np.arange(-90, 91, 15)                       # it lies on the slope: the best line through the ground below it
            g = np.array([t.z_at(x + q * c, y + q * s) for q in u])
            rise, z = np.polyfit(u, g, 1)
            if np.abs(g - rise * u - z).max() > 9:           # hollow or hump: half of it would be buried
                return None
            z -= 3
            m.add(hull([(round(x + q * c - v * s), round(y + q * s + v * c), round(z + q * rise) + h) for q in (-100, 100) for v in (-12, 12) for h in (-16, 24)], "common/clip", True))
            m.ent("misc_model", origin=(round(x), round(y), round(z)), angles=f"{-math.degrees(math.atan(rise)):.1f} {yaw} 0", modelscale=round(scale, 2), model=f"{REL}{name}.md3", _cs=0)
            count[name] = count.get(name, 0) + 1
            return round(z)
        m.ent("misc_model", origin=(round(x), round(y), round(z)), angle=yaw, modelscale=round(scale, 2), model=f"{REL}{name}.md3", _cs=0)
        count[name] = count.get(name, 0) + 1
        return round(z)

    def slope(x, y):
        return max(abs(t.z_at(x + 48, y) - t.z_at(x - 48, y)), abs(t.z_at(x, y + 48) - t.z_at(x, y - 48))) / 96

    # clumps: the density follows a few random centres
    hearts = rng.uniform(-HALF + 300, HALF - 300, (110, 2))
    lim = HALF - 260
    # first the verges: trees along both sides of every road, then the slopes
    for want, names, road, gap, steep in ((160, TREES[:-1], 185, 150, 0.9), (700, TREES, 235, 140, 1.05), (250, ("bush_a", "bush_b"), 185, 95, 0.95),
                                          (320, ("grass_tuft",), 150, 60, 0.8), (70, ("rock_a", "rock_b"), 230, 220, 0.7), (10, ("log",), 260, 260, 0.3),
                                          (90, ("bush_a", "bush_b"), 175, 70, 0.95), (260, ("grass_tuft",), 150, 40, 0.85)):
        n = tries = 0
        while n < want and tries < 40000:
            tries += 1
            x, y = hearts[rng.integers(len(hearts))] + rng.normal(0, 620, 2) if rng.random() < 0.7 else rng.uniform(-lim, lim, 2)
            if road == 185 and names[0] == TREES[0]:
                q, r = t.pts[rng.integers(len(t.pts))], rng.uniform(185, 300)
                w = rng.uniform(0, 2 * math.pi)
                x, y = q[0] + r * math.cos(w), q[1] + r * math.sin(w)
            solid = names[0][:4] in ("rock", "log")
            if max(abs(x), abs(y)) > (L.PLAY - 900 if solid else lim) or not free(x, y, road, gap) or slope(x, y) > steep:
                continue
            name = names[rng.integers(len(names))]
            s = 0.7 * 2.05 ** ((rng.uniform(0.85, 1.25) - 0.85) / 0.4)         # 0.7 to 1.43, more small ones than big ones; one random number, as ever: the trees keep their places
            # beyond the reach of the players nobody can tell the simple model from the detailed one
            if name.startswith("tree_spruce") and t.tree.query([x, y])[0] > 700 and max(abs(x - (L.C[0] + L.C[2]) / 2), abs(y - (L.C[1] + L.C[3]) / 2)) > 2400:
                name = ("tree_far_a", "tree_far_b")[n % 2]
            # nobody gets up the cliff around the valley: pictures of the trees are enough there
            if name.startswith("tree") and max(abs(x), abs(y)) > RIM and not t.exit[round((x + HALF) / L.GRID), round((y + HALF) / L.GRID)]:
                name = {"tree_far_a": "tree_spruce_a", "tree_far_b": "tree_spruce_b"}.get(name, name) + "_card"
            z = put(name, x, y, 6 if solid else 4, s)
            t.h = t.solid
            if z is None:
                continue
            placed = np.vstack([placed, (x, y)])
            n += 1
            a, b = round(x), round(y)
            if name.startswith("tree") and not name.endswith("_card") and max(abs(x), abs(y)) < L.PLAY:
                m.add(box(a - 9, b - 9, z - 16, a + 9, b + 9, z + 190, "common/clipweap_wood", True))
                trunks[a, b] = z
            elif name.startswith("rock"):
                r, h = (30, 50) if name == "rock_a" else (18, 26)
                m.add(box(a - r, b - r, z - 16, a + r, b + r, z + round(h * s), "common/clipweap", True))
    t.h = real
    # A ladder around the whole trunk: up from every side. It is one unit wider than the clip on each side, because the game looks at the
    # surface of the first brush a player runs into. Boards across the trunk show that it can be climbed.
    md3.boxes("trunk_steps", [(-20, -2, z, 20, 2, z + 4) if i % 2 else (-2, -20, z, 2, 20, z + 4) for i, z in enumerate(range(-85, 95, 20))],
              "treestand_inst", (0.02, 0.195, 0.42, 0.245))
    for p in CLIMB:
        a, b = min(trunks, key=lambda q: math.dist(p, q))
        if math.dist(p, (a, b)) > 60:
            raise SystemExit(f"nature.py: no tree to climb at {p}, the next one stands at {a} {b}")
        z = trunks[a, b]
        m.add(box(a - 10, b - 10, z - 16, a + 10, b + 10, z + 190, "common/ladder", True))
        m.ent("misc_gamemodel", origin=(a, b, z + 95), model=f"{REL}trunk_steps.md3")
    gone = lambda e: e.keys["classname"] == "misc_model" and "origin" in e.keys and dug(*map(float, e.keys["origin"].split()[:2]))
    m.ents[first:] = [e for e in m.ents[first:] if not gone(e)]
    print("nature:", sum(count.values()), count)
