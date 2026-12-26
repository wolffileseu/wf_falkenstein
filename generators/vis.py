"""Visibility: hint planes in the open, area portals in the opaque doors.

Area portals only make sense where closed doors separate two spaces completely, and only in doors
that the mover code opens and closes. Doors which the script makes invisible never get one."""
import building
import washroom
import layout as L
from layout import Z
from mapfmt import box
from terrain import HALF

HINT, SKIP, PORTAL = "common/hint", "common/skip", "common/areaportal"
D = L.DOOR_H
# (level, axis of the wall normal, wall centre, opening from, to)
_v, _h = building.VAULT, building.HOT[0] - building.RACK_D // 2
PORTALS = {
    "n1": (0, "x", L.WING_X + 8, 1292, 1386), "n2": (0, "x", 896, 1271, 1367),
    "s1": (0, "x", L.WING_X + 8, 562, 757), "s2": (0, "x", 880, 648, 781),
    **{n: (1, "x", washroom.X1 + 4, y, y + 64) for n, y in washroom.DOORS.items()},
    "vault": (-1, "y", _v[1] + 8, 1040, 1136), "hot": (-1, "x", _h, *building.HOT_EXIT),
    "base1": (-2, "x", 472, 440, 536), "base2": (-2, "y", 336, 640, 736), "base3": (-2, "y", 336, 1000, 1096),
}


def build(m, terrain):
    for lv, axis, at, u0, u1 in PORTALS.values():
        z = Z[lv]
        r = (at - 1, u0, z, at + 1, u1, z + D) if axis == "x" else (u0, at - 1, z, u1, at + 1, z + D)
        m.add(box(r[0] + L.BX, r[1] + L.BY, r[2], r[3] + L.BX, r[4] + L.BY, r[5], PORTAL))
    # planes through the faces of the building: around the corner is out of sight
    x0, y0, x1, y1 = L.BX, L.BY, L.BX + L.BW, L.BY + L.BL
    lo, top = -16, Z[3] + 40
    for x, side in ((x0, "e"), (x1, "w")):
        for a, b in ((-HALF, y0), (y1, HALF)):
            q = (x - 8, x) if side == "e" else (x, x + 8)
            m.add(box(q[0], a, lo, q[1], b, top, {side: HINT, "*": SKIP}))
    for y, side in ((y0, "n"), (y1, "s")):
        for a, b in ((-HALF, x0), (x1, HALF)):
            q = (y - 8, y) if side == "n" else (y, y + 8)
            m.add(box(a, q[0], lo, b, q[1], top, {side: HINT, "*": SKIP}))
    # nobody on the ground sees over the roof
    m.add(box(-HALF, -HALF, top, HALF, HALF, top + 8, {"b": HINT, "*": SKIP}))
