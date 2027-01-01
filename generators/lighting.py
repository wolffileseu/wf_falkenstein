"""Lamps: every light has a visible fixture. Rooms get a regular grid."""
import math

import layout as L
from compound import PIT, STAIRS, TUNNEL, TOWER_Z
from geom import offset
from mapfmt import box, prism
from mats import *

RGB = {"light_white": "1 0.97 0.9", "light_cold": "0.62 0.85 1", "light_hot": "1 0.42 0.18", "light_red": "1 0.12 0.06", "light_emergency": "1 0.2 0.12", "light_yellow": "1 0.78 0.42", "light_warm": "1 0.9 0.74"}

# level: list of (x0, y0, x1, y1, spacing, colour, intensity, long axis)
ROOMS = {
    0: [(1064, 875, 1376, 1230, 180, "light_white", 260, "y"), (655, 875, 728, 1230, 200, "light_white", 200, "y"),
        (330, 875, 639, 1230, 180, "light_white", 230, "y"), (1000, 875, 1048, 972, 178, "light_white", 150, "y"), (1000, 1132, 1048, 1230, 178, "light_white", 150, "y"),
        (1064, 1246, 1376, 2016, 260, "light_white", 230, "y"), (904, 1246, 1048, 2016, 300, "light_white", 190, "y"),
        (742, 1246, 888, 2016, 300, "light_yellow", 170, "y"), (521, 1246, 726, 2016, 300, "light_white", 190, "y"),
        (32, 1246, 505, 1532, 240, "light_white", 210, "x"), (32, 1548, 505, 1784, 240, "light_white", 190, "x"),
        (1064, 32, 1376, 859, 260, "light_white", 230, "y"), (888, 32, 1048, 859, 300, "light_white", 190, "y"),
        (726, 157, 872, 859, 300, "light_yellow", 170, "y"), (521, 157, 710, 859, 300, "light_white", 190, "y"), (521, 32, 872, 157, 175, "light_white", 150, "x"),
        (32, 476, 505, 859, 240, "light_white", 210, "x"), (32, 264, 505, 460, 240, "light_white", 190, "x"),
        (32, 875, 330, 1130, 300, "light_white", 200, "y"),
        (60, 1144, 336, 1230, 300, "light_white", 180, "x")],          # head of the stairs to -1
    1: [(480, 1262, 1376, 2016, 215, "light_cold", 165, "x"), (1024, 875, 1376, 1230, 180, "light_white", 230, "y"),
        (32, 284, 464, 1120, 215, "light_white", 150, "y"), (288, 1120, 464, 1764, 200, "light_white", 145, "y"), (480, 875, 720, 1230, 180, "light_white", 200, "x"),
        (880, 480, 1376, 859, 240, "light_warm", 220, "x"), (880, 32, 1376, 464, 240, "light_warm", 190, "x"),
        (480, 400, 864, 859, 240, "light_white", 210, "x"), (480, 32, 864, 384, 240, "light_white", 200, "x")],
    -2: [(480, 344, 1280, 976, 215, "light_white", 190, "x"), (480, 200, 1120, 328, 260, "light_white", 170, "x"),
         (32, 32, 464, 560, 240, "light_yellow", 190, "x"), (32, 576, 464, 976, 200, "light_white", 220, "x"), (480, 32, 1104, 184, 260, "light_white", 190, "x"),
         ],
}
# Basement -1: cold aisles and hot stretches, following the labyrinth of sketch 03.
AISLES = [
    (176, 1260, 336, 1820, "light_cold"), (176, 1820, 800, 1936, "light_cold"), (688, 920, 800, 1820, "light_cold"),
    (100, 808, 800, 920, "light_hot"), (88, 640, 200, 820, "light_hot"), (100, 544, 856, 656, "light_cold"),
    (856, 544, 968, 1480, "light_hot"), (856, 1480, 1240, 1592, "light_cold"), (1136, 960, 1240, 1480, "light_cold"), (1300, 700, 1368, 1580, "light_hot"),
    (1136, 480, 1248, 930, "light_cold"), (300, 368, 1140, 480, "light_cold"), (176, 200, 296, 480, "light_hot"),
    (176, 96, 1090, 208, "light_cold"),
    (872, 1608, 1288, 1904, "light_white"), (496, 1104, 672, 1552, "light_yellow"), (984, 560, 1120, 1464, "light_yellow"),
    (216, 672, 784, 792, "light_white"), (608, 256, 816, 352, "light_yellow"), (270, 1040, 330, 1230, "light_white"),
]


ALONG = []            # direction of each of these
LAMPS = []            # (x, y, z of the ceiling) of every ceiling fitting, for tools/geocheck.py


DROP, DIM = 72, 0.72    # light of the rooms: distance below the ceiling, and less power because it is closer to the floor


def lamp(m, x, y, zc, col, power, along, drop=28):
    """Ceiling fitting 64 x 16 with the lens facing down, plus a point light "drop" below the ceiling. Close to it the light draws
    bright discs with dark wedges between them, so the rooms use a larger one."""
    LAMPS.append((x, y, zc))
    ALONG.append(along)
    a, b = (32, 8) if along == "x" else (8, 32)
    lens = T(col, fit=(1, 1), rot=along == "y")
    m.add(box(x - a, y - b, zc - 6, x + a, y + b, zc, {"b": lens, "*": T("lamp_housing_dim" if col in ("light_emergency", "light_red") else "lamp_housing", 0.25)}, True))
    m.ent("light", origin=(x, y, zc - drop), light=power, spawnflags=3, _color=RGB[col])


def grid(m, x0, y0, x1, y1, step, col, power, along, zc, skip=(), drop=28):
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            x, y = round(x0 + (i + 0.5) * (x1 - x0) / nx), round(y0 + (j + 0.5) * (y1 - y0) / ny)
            if any(a - 20 < x < c + 20 and b - 20 < y < d + 20 for a, b, c, d in skip):
                continue
            lamp(m, L.BX + x, L.BY + y, zc, col, power, along, drop)


TILE = 64                                   # a panel of the ceiling; the lamp is as long as one
centre = lambda c, off, unit=TILE: round((c - off) / unit) * unit + off      # local coordinate of the nearest panel: off is 32 for x, 0 for y


def row(lo, hi, step, off):
    """Positions between two walls: evenly spaced, each in the middle of a panel or on a joint, the row as close to the middle of the room as that allows."""
    n = max(1, round((hi - lo) / step))
    s = min((k * TILE for k in range(1, 9)), key=lambda q: abs(q - (hi - lo) / n))
    a = centre((lo + hi - (n - 1) * s) / 2, off, TILE // 2)
    return [a + s * i for i in range(n)]


WIDE, STRONG = 1.5, 1.2                      # fewer lamps than a full field, each a little stronger: pools of light instead of one flat brightness


def panels(m, x0, y0, x1, y1, step, col, power, along, zc):
    step, power = step * WIDE, round(power * STRONG)
    for x in row(x0, x1, step, 32):
        for y in row(y0, y1, step, 0):
            lamp(m, L.BX + x, L.BY + y, zc, col, power, along, DROP)


def upper_floor(m):
    """+2 is one open floor around the Hall of Fame: one field of lamps for all of it, symmetric, all in the same direction."""
    zc = L.Z[2] + L.CLEAR
    for i, x in enumerate((160, 416, 608, 800, 992, 1248)):
        for j, y in enumerate((192, 448, 640, 832, 1024, 1216, 1408, 1600, 1856)):
            if (i + j) % 2:                                                            # every second one, like a chessboard
                continue
            band = y < 618 or y > 1481
            if not band and 480 < x < 1100 or x == 160 and y in (192, 1024, 1216, 1856):       # Hall of Fame, wall of the testers' office, stairs
                continue
            lamp(m, L.BX + x, L.BY + y, zc, "light_white", 185 if band else 160, "x", DROP)
    for y in (960, 1152):                                                             # testers' office
        lamp(m, L.BX + 160, L.BY + y, zc, "light_warm", 105, "x", DROP)
    for x in (608, 800, 992):
        for y in (768, 960, 1152, 1344):
            lamp(m, L.BX + x, L.BY + y, zc, "light_white", 112, "x", DROP)


MASTS = []            # (x, y, dx, dy) of every lamp post, for tools/geocheck.py


def obox(cx, cy, z0, z1, length, width, dx, dy, tex):
    """Box turned towards (dx, dy), corners rounded to the grid."""
    c = [(a * length / 2, b * width / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return prism([(round(cx + u * dx - v * dy), round(cy + u * dy + v * dx)) for u, v in c], z0, z1, tex, True)


def mast(m, x, y, z, dx, dy, power=1500, h=330, col="light_yellow", down=False):
    """down: the light falls in a cone onto the ground. Outside the fence a lamp must not light up the rock above itself."""
    # no shadow of its own: the light hangs so close that the post would draw a black band across the whole facade behind it
    post = [box(x - 5, y - 5, z, x + 5, y + 5, z + h, METAL_L, True), box(x - 12, y - 12, z - 24, x + 12, y + 12, z + 12, PLINTH, True)]
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    MASTS.append((x, y, dx, dy))
    # head and arm point along (dx, dy), any angle
    hx, hy = x + dx * 26, y + dy * 26
    lens = T(col, fit=(1, 1)) if min(abs(dx), abs(dy)) < 0.01 else T(col, fit=(0.1, 0.1), shift=(116, 116))        # a turned head shows the even middle of the lens
    m.ent("func_group", post + [obox(hx, hy, z + h - 4, z + h + 6, 44, 30, dx, dy, {"b": lens, "*": METAL})], _cs=0)
    # glow of the wet air around the lamp: two crossed faces that turn to the player
    gx, gy = round(hx), round(hy)
    m.ent("misc_model", origin=(gx, gy, z + h - 10), angle=0, model="models/mapobjects/wf_falkenstein/lamp_glow.md3")
    at = (round(hx + dx * 16), round(hy + dy * 16), z + h - 30)
    if not down:
        m.ent("light", origin=at, light=round(power * 0.8), spawnflags=3, _color=RGB[col])
        return
    name = f"lamp_down_{len(MASTS)}"
    reach = h - 30
    m.ent("info_null", origin=(round(at[0] + dx * 30), round(at[1] + dy * 30), at[2] - reach), targetname=name)
    # a light with a target loses strength with the square of the distance (spawnflags do not change that): from the wish on the ground to the value
    value = 0.85 * min(power * 0.75 - reach, 330) * reach ** 2 / 7500
    for share, wide in ((.34, .75), (.34, 1.25), (.32, 1.9)):                        # three cones, or the edge of the light would be a sharp ring
        m.ent("light", origin=at, light=round(value * share), _color=RGB[col], target=name, radius=round(reach * wide))


def build(m, terrain):
    for lvl, rooms in ROOMS.items():
        zc = L.Z[lvl] + L.CLEAR
        for x0, y0, x1, y1, step, col, power, along in rooms:
            if lvl < 0:                                       # plain concrete
                grid(m, x0, y0, x1, y1, step, col, round(power * DIM), along, zc, drop=DROP)
            else:
                panels(m, x0, y0, x1, y1, step, col, round(power * DIM), along, zc)
    upper_floor(m)
    zc = L.Z[-1] + L.CLEAR
    for x0, y0, x1, y1, col in AISLES:
        along = "x" if x1 - x0 > y1 - y0 else "y"
        grid(m, x0, y0, x1, y1, 210, col, 185 if col != "light_hot" else 165, along, zc)
    # stairwells: wall-side fittings below every landing
    for y in (L.BL - 140, 140):
        for lvl in (0, 1):
            lamp(m, L.BX + 80, L.BY + y, L.Z[lvl] + 308, "light_white", 170, "y") if lvl == 0 else None
        lamp(m, L.BX + 160, L.BY + centre(y, 0), L.Z[2] + L.CLEAR, "light_white", 200, "x")
        for lane in (84, 196):                                    # one per flight; in line with the divider it would throw a wedge of shadow
            for lvl in (0, 1):
                m.ent("light", origin=(L.BX + 300, L.BY + (L.BL - lane if y > 400 else lane), L.Z[lvl] + 150), light=95, spawnflags=3, _color=RGB["light_white"])
    lamp(m, L.BX + 72, L.BY + 1084, L.Z[0] - 16, "light_white", 130, "y")             # lower landing of the stairs to -1
    for x, y, z, p in ((-1160, -740, 70, 90), (L.BX + 130, L.BY + 660, L.Z[0] + 84, 170)):     # corner of the generator house, command post
        m.ent("light", origin=(x, y, z), light=p, spawnflags=3, _color=RGB["light_white"])
    # shaft from -1 to -2: it is open up to the ceiling of -1
    lamp(m, L.BX + 1320, L.BY + 208, L.Z[-1] + L.CLEAR, "light_white", 260, "y")
    m.ent("light", origin=(L.BX + 1320, L.BY + 208, L.Z[-1] + 20), light=130, spawnflags=3, _color=RGB["light_white"])
    # shed, stairs, tunnel
    s = L.SHED
    for x in (s[0] + 120, s[0] + 384, s[2] - 120):
        lamp(m, x, s[3] - 90, 176, "light_yellow", 190, "x")
    for i, x in enumerate((STAIRS[0] + 60, STAIRS[0] + 224, STAIRS[2] - 60)):
        m.ent("light", origin=(x, STAIRS[1] + 64, L.Z[-2] + 130 + i * 110), light=130 if i == 0 else 150, spawnflags=3, _color=RGB["light_warm" if i == 0 else "light_yellow"])
    for i, y in enumerate(range(TUNNEL[1] + 60, TUNNEL[3], 150)):                       # work light, only one weak red lamp between them
        lamp(m, (TUNNEL[0] + TUNNEL[2]) // 2, y, L.Z[-2] + 128, *(("light_emergency", 22) if i == 1 else ("light_warm", 120)), "x")
    lamp(m, (PIT[0] + PIT[0] + 160) // 2, PIT[1] + 80, -16, "light_yellow", 160, "y")
    # canopy, fire exit, tower, roof
    for y in (980, 1116):
        lamp(m, L.BX + L.BW + 72, L.BY + y, L.Z[0] + 152, "light_white", 260, "y")
    # red lamp over the fire exit: it hangs on the west wall and lights the door and the head of the ladder from where it is
    m.ent("misc_model", origin=(L.BX, L.BY + 1048, L.Z[1] + 138), angle=180, model="models/mapobjects/wf_falkenstein/exit_lamp.md3")
    m.ent("light", origin=(L.BX - 30, L.BY + 1048, L.Z[1] + 136), light=130, spawnflags=3, _color=RGB["light_red"])
    lamp(m, L.TOWER[0], L.TOWER[1], TOWER_Z + 120, "light_yellow", 150, "x")
    for cx, cy in (L.OUTPOST_NW, L.OUTPOST_SE):
        lamp(m, cx, cy, 128, "light_white", 170, "x")
    r = L.Z[3]
    for x, y, dx, dy in ((70, 70, 1, 1), (1338, 70, -1, 1), (70, 1300, 1, 0), (1338, 1220, -1, 0), (560, 1980, 0, -1)):
        mast(m, L.BX + x, L.BY + y, r + 24, dx, dy, 520, 130)
    # yard and strip: masts light both sides of the fence
    c = L.C
    k = 200
    for x, y, dx, dy in ((c[0] + k, c[1] + 40, 0, 1), (-400, c[1] + 40, 0, 1), (400, c[1] + 40, 0, 1), (c[2] - k, c[1] + 40, 0, 1),
                         (c[2] - 40, -200, -1, 0), (c[2] - 40, 900, -1, 0), (c[2] - k, c[3] - 40, 0, -1), (400, c[3] - 40, 0, -1),
                         (-500, c[3] - 40, 0, -1), (c[0] + k, c[3] - 40, 0, -1), (c[0] + 40, 1000, 1, 0), (c[0] + 40, -300, 1, 0),
                         (400, 1000, 1, 0), (400, 0, 1, 0)):
        mast(m, x, y, 24 - 24, dx, dy, 900, 300)
    # wires from post to post along the south and north side of the yard
    for y, xs in ((c[1] + 40, (c[0] + k, -400, 400, c[2] - k)), (c[3] - 40, (c[0] + k, -500, 400, c[2] - k))):
        for a, b in zip(xs, xs[1:]):
            for x, yaw in ((a + (b - a) // 4, 0), (b - (b - a) // 4, 180)):
                m.ent("misc_model", origin=(x, y, 292), angle=yaw, model=f"models/mapobjects/wf_falkenstein/yard_wire_{b - a}.md3")
    e = L.STRIP - 40
    for x, y, dx, dy in ((c[0] - e, c[1] - e, 1, 1), (c[2] + e, c[1] - e, -1, 1), (c[0] - e, c[3] + e, 1, -1), (c[2] + e, c[3] + e, -1, -1),
                         (c[0] - e, 400, 1, 0), (c[2] + e, 400, -1, 0), (0, c[3] + e, 0, -1), (-900, c[1] - e, 0, 1), (900, c[1] - e, 0, 1)):
        foot = round(min(terrain.z_at(x + i, y + j) for i in (-12, 12) for j in (-12, 12)))       # the one in the west stands in the bank of the brook
        mast(m, x, y, foot, dx, dy, 1100, 340 - foot, down=True)
    # road lamps every ~900 units on alternating sides, on the verge, arm towards the road
    def road(x, y):
        d, i = terrain.tree.query([x, y])
        return d, terrain.pts[i]

    def beside(x, y, ux, uy):
        """Move out along (ux, uy) until the foot stands just off the carriageway."""
        for k in range(L.ROAD_HALF + 24, L.ROAD_HALF + 90, 4):
            px, py = round(x + ux * k), round(y + uy * k)
            d, q = road(px, py)
            if L.ROAD_HALF + 20 <= d <= L.ROAD_HALF + 70:
                return px, py, q[0] - px, q[1] - py
        return None

    for name, pts in terrain.roads.items():
        if name == "link":
            continue
        acc, side, nxt = 0.0, 1, 500.0
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            seg = math.hypot(bx - ax, by - ay)
            acc += seg
            if acc < nxt or seg == 0:
                continue
            tx, ty = (bx - ax) / seg, (by - ay) / seg
            f = beside(bx, by, ty * side, -tx * side) or beside(bx, by, -ty * side, tx * side)
            if f is None:
                continue                                    # junction: try the next road point
            px, py, dx, dy = f
            if c[0] - 420 < px < c[2] + 420 and c[1] - 420 < py < c[3] + 420:
                continue
            if any(math.hypot(px - q[0], py - q[1]) < 620 for q in L.SPAWN.values()):
                continue
            if any(math.hypot(px - q[0], py - q[1]) < 500 for q in MASTS):
                continue
            nxt, side = acc + 1500, -side
            mast(m, px, py, round(terrain.z_at(px, py)), dx, dy, 700, 260, down=True)
    # one lamp half way along each path
    for p in terrain.paths.values():
        (ax, ay), (bx, by) = p[14], p[16]
        n = math.hypot(bx - ax, by - ay)
        ux, uy = (by - ay) / n, -(bx - ax) / n
        px, py = round(ax + ux * 100), round(ay + uy * 100)
        foot = min(terrain.z_at(px + i, py + j) for i in (-16, 16) for j in (-16, 16))              # never in the air on a slope
        mast(m, px, py, round(foot), -ux, -uy, 620, 260, "light_yellow", True)
    # spawns: two lamps at the edge of the paved area, off the road, facing the middle
    for k, (sx, sy) in L.SPAWN.items():
        spots = []
        for deg in range(0, 360, 10):
            ux, uy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            px, py = round(sx + 370 * ux), round(sy + 370 * uy)
            if road(px, py)[0] < L.ROAD_HALF + 24 or (k == "SW" and math.hypot(px - sx + 60, py - sy - 330) < 170) \
                    or max(abs(px), abs(py)) > L.PLAY - 250 or (k == "SE" and abs(py - sy) < 230 and px > sx):
                continue
            spots.append((ux, uy, px, py))
        a, b = min(((a, b) for a in spots for b in spots), key=lambda q: q[0][0] * q[1][0] + q[0][1] * q[1][1])
        for ux, uy, px, py in (a, b):
            mast(m, px, py, round(terrain.z_at(px, py)), -ux, -uy, 900, 300, "light_yellow", True)
