"""Lamps: every light has a visible fixture. Rooms get a regular grid."""
import layout as L
from compound import PIT, STAIRS, TUNNEL, TOWER_Z
from geom import offset
from mapfmt import box
from mats import *

RGB = {"light_white": "1 0.97 0.9", "light_cold": "0.62 0.85 1", "light_hot": "1 0.42 0.18", "light_red": "1 0.12 0.06", "light_yellow": "1 0.78 0.42"}

# level: list of (x0, y0, x1, y1, spacing, colour, intensity, long axis)
ROOMS = {
    0: [(1064, 875, 1376, 1230, 180, "light_white", 260, "y"), (655, 875, 728, 1230, 200, "light_white", 200, "y"),
        (330, 875, 639, 1230, 180, "light_white", 230, "y"), (1016, 875, 1048, 1230, 178, "light_white", 150, "y"),
        (1064, 1246, 1376, 2016, 260, "light_white", 230, "y"), (904, 1246, 1048, 2016, 300, "light_white", 190, "y"),
        (742, 1246, 888, 2016, 300, "light_yellow", 170, "y"), (521, 1246, 726, 2016, 300, "light_white", 190, "y"),
        (32, 1246, 505, 1532, 240, "light_white", 210, "x"), (280, 1548, 505, 1784, 240, "light_white", 190, "x"),
        (1064, 32, 1376, 859, 260, "light_white", 230, "y"), (888, 32, 1048, 859, 300, "light_white", 190, "y"),
        (726, 32, 872, 859, 300, "light_yellow", 170, "y"), (521, 32, 710, 859, 300, "light_white", 190, "y"),
        (32, 476, 505, 859, 240, "light_white", 210, "x"), (280, 264, 505, 460, 240, "light_white", 190, "x")],
    1: [(480, 1262, 1376, 2016, 330, "light_cold", 130, "x"), (1024, 875, 1376, 1230, 180, "light_white", 230, "y"),
        (32, 284, 464, 1764, 300, "light_white", 190, "y"), (480, 875, 720, 1230, 180, "light_white", 200, "x"),
        (880, 400, 1376, 859, 240, "light_yellow", 220, "x"), (880, 32, 1376, 384, 240, "light_yellow", 190, "x"),
        (480, 400, 864, 859, 240, "light_white", 210, "x"), (480, 32, 864, 384, 240, "light_white", 200, "x")],
    2: [(290, 32, 1376, 618, 300, "light_white", 200, "x"), (290, 1481, 1376, 1930, 300, "light_white", 200, "x"),
        (32, 270, 470, 1770, 300, "light_white", 190, "y"), (1100, 618, 1376, 1481, 280, "light_white", 190, "y"),
        (517, 642, 1066, 1457, 270, "light_yellow", 220, "x")],
    -2: [(480, 344, 1376, 976, 280, "light_white", 230, "x"), (480, 200, 1120, 328, 260, "light_white", 170, "x"),
         (32, 32, 464, 560, 240, "light_yellow", 190, "x"), (480, 32, 1104, 184, 260, "light_red", 150, "x"),
         (1264, 96, 1376, 320, 220, "light_white", 150, "y")],
}
# Basement -1: cold aisles and hot stretches, following the labyrinth of sketch 03.
AISLES = [
    (176, 1260, 336, 1820, "light_cold"), (176, 1820, 800, 1936, "light_cold"), (688, 920, 800, 1820, "light_cold"),
    (100, 808, 800, 920, "light_hot"), (88, 640, 200, 820, "light_hot"), (100, 544, 856, 656, "light_cold"),
    (856, 544, 968, 1480, "light_hot"), (856, 1480, 1304, 1592, "light_cold"), (1136, 960, 1264, 1480, "light_hot"),
    (1136, 480, 1248, 930, "light_cold"), (300, 368, 1140, 480, "light_cold"), (176, 200, 296, 480, "light_hot"),
    (176, 96, 1090, 208, "light_cold"),
    (872, 1608, 1288, 1904, "light_white"), (496, 1104, 672, 1552, "light_yellow"), (984, 560, 1120, 1464, "light_yellow"),
    (216, 672, 784, 792, "light_white"), (608, 224, 816, 352, "light_red"), (270, 1040, 330, 1230, "light_white"),
]


def lamp(m, x, y, zc, col, power, along):
    """Ceiling fitting 64 x 16 with the lens facing down, plus a point light."""
    a, b = (32, 8) if along == "x" else (8, 32)
    lens = T(col, fit=(1, 1), rot=along == "y")
    m.add(box(x - a, y - b, zc - 6, x + a, y + b, zc, {"b": lens, "*": METAL_L}, True))
    m.ent("light", origin=(x, y, zc - 28), light=power, spawnflags=3, _color=RGB[col])


def grid(m, x0, y0, x1, y1, step, col, power, along, zc, skip=()):
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            x, y = round(x0 + (i + 0.5) * (x1 - x0) / nx), round(y0 + (j + 0.5) * (y1 - y0) / ny)
            if any(a - 20 < x < c + 20 and b - 20 < y < d + 20 for a, b, c, d in skip):
                continue
            lamp(m, L.BX + x, L.BY + y, zc, col, power, along)


def mast(m, x, y, z, dx, dy, power=1500, h=330, col="light_yellow"):
    m.add(box(x - 5, y - 5, z - 24, x + 5, y + 5, z + h, METAL_L, True), box(x - 12, y - 12, z - 24, x + 12, y + 12, z + 12, PLINTH, True))
    hx, hy = x + dx * 20, y + dy * 20
    m.add(box(hx - 20, hy - 20, z + h - 4, hx + 20, hy + 20, z + h + 6, {"b": T(col, fit=(1, 1)), "*": METAL}, True))
    m.ent("light", origin=(hx + dx * 16, hy + dy * 16, z + h - 30), light=power, spawnflags=3, _color=RGB[col])


def build(m, terrain):
    for lvl, rooms in ROOMS.items():
        zc = L.Z[lvl] + L.CLEAR
        for x0, y0, x1, y1, step, col, power, along in rooms:
            grid(m, x0, y0, x1, y1, step, col, power, along, zc)
    zc = L.Z[-1] + L.CLEAR
    for x0, y0, x1, y1, col in AISLES:
        along = "x" if x1 - x0 > y1 - y0 else "y"
        grid(m, x0, y0, x1, y1, 210, col, 185 if col != "light_hot" else 165, along, zc)
    # stairwells: wall-side fittings below every landing
    for y in (L.BL - 140, 140):
        for lvl in (0, 1):
            lamp(m, L.BX + 80, L.BY + y, L.Z[lvl] + 306 - 0, "light_white", 170, "y") if lvl == 0 else None
        lamp(m, L.BX + 160, L.BY + y, L.Z[2] + L.CLEAR, "light_white", 200, "x")
        m.ent("light", origin=(L.BX + 300, L.BY + y, L.Z[0] + 150), light=140, spawnflags=3, _color=RGB["light_white"])
        m.ent("light", origin=(L.BX + 300, L.BY + y, L.Z[1] + 150), light=140, spawnflags=3, _color=RGB["light_white"])
    # shed, stairs, tunnel
    s = L.SHED
    for x in (s[0] + 120, s[0] + 384, s[2] - 120):
        lamp(m, x, s[3] - 90, 176, "light_yellow", 190, "x")
    for i, x in enumerate((STAIRS[0] + 60, STAIRS[0] + 224, STAIRS[2] - 60)):
        m.ent("light", origin=(x, STAIRS[1] + 64, L.Z[-2] + 130 + i * 110), light=150, spawnflags=3, _color=RGB["light_red" if i == 0 else "light_yellow"])
    for y in range(TUNNEL[1] + 60, TUNNEL[3], 150):
        lamp(m, (TUNNEL[0] + TUNNEL[2]) // 2, y, L.Z[-2] + 128, "light_red", 150, "x")
    lamp(m, (PIT[0] + PIT[0] + 160) // 2, PIT[1] + 80, -16, "light_red", 160, "y")
    # canopy, fire exit, tower, roof
    for y in (980, 1116):
        lamp(m, L.BX + L.BW + 72, L.BY + y, L.Z[0] + 152, "light_white", 260, "y")
    m.add(box(L.BX - 12, L.BY + 1032, L.Z[1] + 128, L.BX, L.BY + 1064, L.Z[1] + 144, {"b": T("light_red", fit=(1, 1)), "*": METAL}, True))
    m.ent("light", origin=(L.BX - 40, L.BY + 1048, L.Z[1] + 120), light=200, spawnflags=3, _color=RGB["light_red"])
    lamp(m, L.TOWER[0], L.TOWER[1], TOWER_Z + 120, "light_yellow", 150, "x")
    for cx, cy in (L.OUTPOST_NW, L.OUTPOST_SE):
        lamp(m, cx, cy, 128, "light_white", 170, "x")
    r = L.Z[3]
    for x, y, dx, dy in ((70, 70, 1, 1), (1338, 70, -1, 1), (70, 1300, 1, 0), (1338, 1300, -1, 0), (560, 1980, 0, -1)):
        mast(m, L.BX + x, L.BY + y, r + 24, dx, dy, 520, 130)
    # yard and strip: masts light both sides of the fence
    c = L.C
    k = 200
    for x, y, dx, dy in ((c[0] + k, c[1] + 40, 0, 1), (-400, c[1] + 40, 0, 1), (400, c[1] + 40, 0, 1), (c[2] - k, c[1] + 40, 0, 1),
                         (c[2] - 40, -200, -1, 0), (c[2] - 40, 900, -1, 0), (c[2] - k, c[3] - 40, 0, -1), (400, c[3] - 40, 0, -1),
                         (-500, c[3] - 40, 0, -1), (c[0] + k, c[3] - 40, 0, -1), (c[0] + 40, 1000, 1, 0), (c[0] + 40, -300, 1, 0),
                         (400, 1000, -1, 0), (400, 0, -1, 0)):
        mast(m, x, y, 24 - 24, dx, dy, 900, 300)
    e = L.STRIP - 40
    for x, y, dx, dy in ((c[0] - e, c[1] - e, 1, 1), (c[2] + e, c[1] - e, -1, 1), (c[0] - e, c[3] + e, 1, -1), (c[2] + e, c[3] + e, -1, -1),
                         (c[0] - e, 400, 1, 0), (c[2] + e, 400, -1, 0), (0, c[3] + e, 0, -1), (-900, c[1] - e, 0, 1), (900, c[1] - e, 0, 1)):
        mast(m, x, y, 0, dx, dy, 1100, 340)
    # road lamps every ~900 units on alternating sides
    for name, pts in terrain.roads.items():
        acc, side, nxt = 0.0, 1, 500.0
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            seg = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            acc += seg
            if acc < nxt or seg == 0:
                continue
            nxt = acc + 950
            side = -side
            tx, ty = (bx - ax) / seg, (by - ay) / seg
            px, py = round(bx - ty * side * (L.ROAD_HALF + 40)), round(by + tx * side * (L.ROAD_HALF + 40))
            if c[0] - 420 < px < c[2] + 420 and c[1] - 420 < py < c[3] + 420:
                continue
            if any((px - q[0]) ** 2 + (py - q[1]) ** 2 < 500 ** 2 for q in L.SPAWN.values()):
                continue
            if terrain.tree.query([px, py])[0] < L.ROAD_HALF + 10:
                continue
            dx, dy = ty * side, -tx * side
            d2 = (int(round(dx)), 0) if abs(dx) > abs(dy) else (0, int(round(dy)))
            mast(m, px, py, round(terrain.z_at(px, py)), d2[0], d2[1], 620, 260)
    for k, (sx, sy) in L.SPAWN.items():
        z = round(terrain.spawn_z[k])
        for dx, dy in ((-1, 1), (1, -1)):
            mast(m, round(sx + 300 * dx), round(sy + 300 * dy), z, -dx, 0, 900, 300, "light_white" if k == "SW" else "light_yellow")
