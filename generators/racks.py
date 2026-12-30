"""Puts a modelled front (or rear) on every rack position of the server labyrinth."""
import numpy as np

import building
import layout as L
import lighting
from mapfmt import Tex
from props import lb, mdl

FRONT = ("servers", "glass", "storage", "servers2", "door", "network", "glass", "servers", "tapes", "servers2", "door", "storage")
REAR = ("rear", "rear2", "door", "rear2", "rear", "rear", "door", "rear2")
OUT = {"n": (0, 1, 90), "s": (0, -1, 270), "e": (1, 0, 0), "w": (-1, 0, 180)}
DEPTH, WIDTH = 6, 32
CRAC = (300, 1946)         # precision air conditioner standing in the row at the north end of the first cold aisle (dctech.py)


def build(m, terrain):
    z = L.Z[-1]
    solid = np.array([b.bounds() for b in m.world.brushes], float).reshape(-1, 6)
    solid = solid[(solid[:, 2] < z + 60) & (solid[:, 5] > z + 30)]
    keep = []                                      # doors, gates, cabinets: no racks in front of or behind them
    for e in m.ents:
        if e.keys["classname"] in ("func_door", "func_door_rotating", "func_static", "func_explosive", "func_constructible") and e.brushes:
            q = np.array([b.bounds() for b in e.brushes], float).reshape(-1, 6)
            keep.append([*q[:, :3].min(0), *q[:, 3:].max(0)])
        elif e.keys["classname"].startswith("misc_cabinet"):
            x, y, c = map(float, str(e.keys["origin"]).split())
            keep.append([x - 30, y - 30, c, x + 30, y + 30, c + 80])
    keep.append([L.BX + CRAC[0] - 32, L.BY + CRAC[1] - 20, z, L.BX + CRAC[0] + 32, L.BY + CRAC[1], z + 90])
    keep = np.array([k for k in keep if k[2] < z + 80 and k[5] > z + 10])
    n = 0
    over = lambda x, y: any(r[0] < x - L.BX < r[2] and r[1] < y - L.BY < r[3] for r in (building.STAIR_DOWN, building.HOT_HOLE))      # nothing hangs over a hole in the floor

    def rear(x, y):
        """Like in a real data centre: every rack turns its front to a cold aisle and its back to a hot one."""
        x, y = x - L.BX, y - L.BY
        d = lambda r: max(r[0] - x, x - r[2], 0) + max(r[1] - y, y - r[3], 0)
        return min((r for r in lighting.AISLES if r[4] in ("light_cold", "light_hot")), key=d)[4] == "light_hot"

    def blocked(x, y, boxes, r=0):
        return bool(((boxes[:, 0] - r < x) & (x < boxes[:, 3] + r) & (boxes[:, 1] - r < y) & (y < boxes[:, 4] + r)).any())
    for k, (side, c, a, b, kind) in enumerate(building.RACK_FACES):
        dx, dy, yaw = OUT[side]

        def pos(u, d):
            return (L.BX + c + dx * d, L.BY + u) if dx else (L.BX + u, L.BY + c + dy * d)
        # free: at least a player's width in front of the face
        ok = [not any(blocked(*pos(u + 0.5, d), solid) for d in (1, 8, 40, 66)) and not blocked(*pos(u + 0.5, 1), keep, 6) and not over(*pos(u + 0.5, 3)) for u in range(a, b)]
        u = 0
        while u < len(ok):
            if not ok[u]:
                u += 1
                continue
            v = u
            while v < len(ok) and ok[v]:
                v += 1
            # inner corners: leave room for the row on the other wall
            lo = u + (DEPTH + 1 if u > 0 or blocked(*pos(a + u - 1, 3), solid) else 0)
            hi = v - (DEPTH + 1 if v < len(ok) or blocked(*pos(a + v + 1, 3), solid) else 0)
            num = max(0, (hi - lo) // WIDTH)
            num = 0 if num == 1 and v - u < 60 else num                          # a single rack in a corner looks lost
            start = a + lo + ((hi - lo) - num * WIDTH) // 2
            for i in range(num):
                x, y = pos(start + WIDTH * i + WIDTH // 2, 0)
                names = REAR if rear(*pos(start + WIDTH * i + WIDTH // 2, 40)) else FRONT
                mdl(m, "rack_slim_" + names[(i * 7 + k * 5 + i // 3) % len(names)], x - L.BX, y - L.BY, z, yaw, _cs=0)   # the solid block behind casts the shadow
                n += 1
            # sheet metal where no rack fits, instead of the bare body
            for p, q in ((a + u, start), (start + num * WIDTH, a + v)) if num else ((a + u, a + v),):
                if q - p >= 10:
                    o, i = c + (dx or dy), sorted
                    x0, x1 = i((c, o)) if dx else (p, q)
                    y0, y1 = (p, q) if dx else i((c, o))
                    m.add(lb(x0, y0, z, x1, y1, z + building.RACK_H, {side: Tex(building.P + "rack_side", fit=(max(1, round((q - p) / 44)), 1)), "*": building.METAL}, True))
            u = v
    print(n, "modelled racks")
