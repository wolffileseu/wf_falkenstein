"""Forest, bushes and rocks in the valley: baked models, trunks and rocks are solid."""
import math

import numpy as np

import layout as L
from mapfmt import box
from terrain import HALF

REL = "models/mapobjects/wf_falkenstein/"
TREES = ("tree_spruce_a", "tree_spruce_a", "tree_spruce_b", "tree_spruce_b", "tree_spruce_c", "tree_birch", "tree_dead")


def build(m, t):
    rng = np.random.default_rng(1944)
    placed = np.empty((0, 2))
    count = {}

    def free(x, y, road, gap):
        c, s = L.C, L.STRIP + 110
        if c[0] - s < x < c[2] + s and c[1] - s < y < c[3] + s:
            return False
        if t.tree.query([x, y])[0] < road or any(math.dist((x, y), p) < 560 for p in L.SPAWN.values()):
            return False
        if x > L.PORTAL_X - 700 and abs(y - L.SPAWN["SE"][1]) < 620:         # tunnel and its gorge
            return False
        return not len(placed) or np.hypot(*(placed - (x, y)).T).min() > gap

    def put(name, x, y, sink=0.0, scale=1.0):
        z = min(t.z_at(x + a, y + b) for a in (-12, 12) for b in (-12, 12)) - sink
        m.ent("misc_model", origin=(round(x), round(y), round(z)), angle=int(rng.integers(360)), modelscale=round(scale, 2), model=f"{REL}{name}.md3", _cs=0)
        count[name] = count.get(name, 0) + 1
        return round(z)

    def slope(x, y):
        return max(abs(t.z_at(x + 48, y) - t.z_at(x - 48, y)), abs(t.z_at(x, y + 48) - t.z_at(x, y - 48))) / 96

    # clumps: the density follows a few random centres
    hearts = rng.uniform(-HALF + 300, HALF - 300, (70, 2))
    lim = HALF - 260
    for want, names, road, gap, steep in ((330, TREES, 250, 190, 1.0), (110, ("bush_a", "bush_b"), 190, 110, 0.9),
                                          (90, ("grass_tuft",), 150, 70, 0.8), (34, ("rock_a", "rock_b"), 230, 240, 0.7), (10, ("log",), 260, 260, 0.3)):
        n = tries = 0
        while n < want and tries < 40000:
            tries += 1
            x, y = hearts[rng.integers(len(hearts))] + rng.normal(0, 620, 2) if rng.random() < 0.7 else rng.uniform(-lim, lim, 2)
            solid = names[0][:4] in ("rock", "log")
            if max(abs(x), abs(y)) > (L.PLAY - 900 if solid else lim) or not free(x, y, road, gap) or slope(x, y) > steep:
                continue
            name = names[rng.integers(len(names))]
            s = rng.uniform(0.85, 1.25)
            z = put(name, x, y, 6 if solid else 4, s)
            placed = np.vstack([placed, (x, y)])
            n += 1
            a, b = round(x), round(y)
            if name.startswith("tree") and max(abs(x), abs(y)) < L.PLAY:
                m.add(box(a - 9, b - 9, z - 16, a + 9, b + 9, z + 190, "common/clipweap", True))
            elif name.startswith("rock"):
                r, h = (30, 50) if name == "rock_a" else (18, 26)
                m.add(box(a - r, b - r, z - 16, a + r, b + r, z + round(h * s), "common/clipweap", True))
    print("nature:", sum(count.values()), count)
