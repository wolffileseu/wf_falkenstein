"""Surveillance: cameras on the site and the monitor wall in the Security Center (-2).

The large monitor shows real live pictures: a portal surface displays the view of a
misc_portal_camera. The engine draws one portal per frame and picks the portal
entity by its distance to the screen plane, so the script keeps exactly one of the
four linked at a time (cctv_clock in mapscript.py)."""
import math

import numpy as np

import layout as L
from compound import TOWER_Z
from gameplay import at, lb
from lighting import obox
from mapfmt import CAULK, box
from mats import *

Z = L.Z
E = L.BX + L.BW              # east face of the building
N = L.BY + L.BL              # north face
# live cameras: name, position of the lens, view direction. The network format knows
# only 162 directions, these are taken from that set.
LIVE = [("gate", (0, L.BY - 26, 260), (0.0, -0.955423, -0.295242)),
        ("yard", (E + 26, 1560, 270), (0.5, -0.809017, -0.309017)),
        ("fence", (90, N + 26, 260), (0.425325, 0.688191, -0.587785)),
        ("roof", at(1318, 1290, Z[3] + 150), (-0.864188, -0.442863, -0.238856))]
# cameras that are only props: lens position, look at
PROPS = [((L.C[0] + 60, 260, 230), (L.C[0], 64, 40)), ((190, L.C[1] + 24, 240), (0, L.C[1] - 300, 0)),
         (at(1350, 890, Z[0] + 176), at(1100, 1100, Z[0] + 40)), (at(1350, 2000, Z[1] + 176), at(930, 1500, Z[1])),
         (at(1290, 1910, Z[-1] + 176), at(1080, 1700, Z[-1])), ((L.TOWER[0] - 120, L.TOWER[1] - 120, TOWER_Z + 100), (300, 600, 0))]


def perpendicular(v):
    """PerpendicularVector of the engine: the smallest axis projected on the plane."""
    k = min(range(3), key=lambda i: abs(v[i]))
    a = np.zeros(3)
    a[k] = 1
    r = a - np.dot(a, v) / np.dot(v, v) * np.array(v)
    return r / np.linalg.norm(r)


def upright(d, n=(0, -1, 0)):
    """Roll in degrees that puts the picture upright. Follows R_GetPortalOrientations
    and CG_Portal for a screen with normal n and a camera looking along d."""
    d, n = np.array(d, float), np.array(n, float)
    s = [n, perpendicular(n)]
    s.append(np.cross(s[0], s[1]))
    c0, c1 = -d, perpendicular(d)
    up = np.array([0, 0, 1.0])
    best = None
    for k in range(256):
        a = math.radians(k * 360 / 256)
        r1 = c1 * math.cos(a) + np.cross(c0, c1) * math.sin(a) + c0 * np.dot(c0, c1) * (1 - math.cos(a))
        cam = [c0, r1, np.cross(c0, r1)]
        u = sum(np.dot(up, s[i]) * cam[i] for i in range(3))
        if best is None or u[2] > best[0]:
            best = (u[2], k * 360 / 256)
    return best[1]


def housing(m, p, q):
    """Weatherproof camera housing with sun shield; the lens sits at p."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    x, y, z = p
    cx, cy = x - dx * 13, y - dy * 13
    m.add(obox(cx, cy, z - 5, z + 5, 22, 10, dx, dy, METAL_L), obox(cx + dx * 2, cy + dy * 2, z + 5, z + 7, 30, 14, dx, dy, METAL),
          obox(x - dx, y - dy, z - 4, z + 4, 2, 7, dx, dy, METAL))
    return cx, cy


def bracket(m, cx, cy, z, wall):
    """Arm from the housing to a wall plane: (axis, coordinate)."""
    axis, w = wall
    cx, cy = round(cx), round(cy)
    if axis == "x":
        a, b = sorted((cx, w))
        m.add(box(a, cy - 2, z - 9, b, cy + 2, z - 5, METAL, True), box(min(w, w + (4 if cx > w else -4)), cy - 6, z - 14, max(w, w + (4 if cx > w else -4)), cy + 6, z, METAL, True))
    else:
        a, b = sorted((cy, w))
        m.add(box(cx - 2, a, z - 9, cx + 2, b, z - 5, METAL, True), box(cx - 6, min(w, w + (4 if cy > w else -4)), z - 14, cx + 6, max(w, w + (4 if cy > w else -4)), z, METAL, True))


def post(m, cx, cy, z0, z1):
    cx, cy = round(cx), round(cy)
    m.add(box(cx - 4, cy - 4, z0, cx + 4, cy + 4, z1 - 5, METAL_L, True))


def build(m, terrain):
    walls = [("y", L.BY), ("x", E), ("y", N), None]
    for i, ((name, p, v), w) in enumerate(zip(LIVE, walls), 1):
        q = tuple(round(a + 400 * b) for a, b in zip(p, v))
        cx, cy = housing(m, p, q)
        bracket(m, cx, cy, p[2], w) if w else post(m, cx, cy, Z[3], p[2])
        d = math.dist(p[:2], q[:2])
        # the view starts just in front of the lens
        ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        m.ent("misc_portal_camera", origin=(round(p[0] + 4 * ux), round(p[1] + 4 * uy), p[2]), targetname=f"cctv_cam_{i}", target=f"cctv_look_{i}", roll=round(upright(v), 3))
        m.ent("info_notnull", origin=q, targetname=f"cctv_look_{i}")
    pw = [("x", L.C[0] + 0), None, ("x", E - L.OW), ("x", E - L.OW), None, None]
    for (p, q), w in zip(PROPS, pw):
        cx, cy = housing(m, p, q)
        if p[2] < 0 or w is None and p[2] > 300:
            m.add(box(round(cx) - 2, round(cy) - 2, p[2] + 7, round(cx) + 2, round(cy) + 2, Z[-1] + L.CLEAR if p[2] < 0 else TOWER_Z + 120, METAL, True))
        elif w and p[2] > 200 and p[0] < 0 and p[0] < L.BX or w is None:
            post(m, cx, cy, 0, p[2])
        else:
            bracket(m, cx, cy, p[2], w)
    monitor_wall(m)


def monitor_wall(m):
    """North wall of the control corner next to the Axis spawn, screens face south."""
    z, y = Z[-2], 976
    cx = 1256
    m.add(lb(1136, y - 6, z + 28, 1376, y, z + 144, {"*": METAL}, True))                       # panel
    m.add(lb(cx - 68, y - 10, z + 46, cx + 68, y - 6, z + 134, {"*": METAL_L}, True))          # frame of the big screen
    m.add(lb(cx - 64, y - 11, z + 50, cx + 64, y - 10, z + 130, {"s": T("cctv_live", fit=(1, 1)), "*": METAL_L}, True))
    for n, x0 in (("mon_status", 1140), ("mon_log", 1328)):
        for k, zz in enumerate((50, 92)):
            t = ("mon_status", "mon_log")[(k + (n == "mon_log")) % 2]
            m.add(lb(x0, y - 9, z + zz, x0 + 44, y - 6, z + zz + 38, {"s": T(t, fit=(1, 1)), "*": METAL_L}, True))
    for i in range(1, 5):
        m.ent("misc_portal_surface", origin=at(cx, y - 14, z + 90), target=f"cctv_cam_{i}", targetname=f"cctv_{i}", scriptname=f"cctv_{i}")
        m.ent("func_static", [lb(cx - 40, y - 12, z + 134, cx + 40, y - 6, z + 144, {"s": T(f"cctv_label_{i}", fit=(1, 1)), "*": METAL})],
              targetname=f"cctv_{i}", scriptname=f"cctv_{i}")
    # control desk with keyboards
    m.add(lb(1136, y - 44, z + 30, 1376, y - 12, z + 34, {"t": METAL_L, "*": METAL}, True))
    for x in (1136, 1252, 1368):
        m.add(lb(x, y - 40, z, x + 8, y - 14, z + 30, METAL, True))
    for x in (1188, 1240, 1292):
        m.add(lb(x, y - 40, z + 34, x + 32, y - 28, z + 36, {"t": T("rack_side", fit=(1, 1)), "*": METAL}, True))
    m.ent("light", origin=at(cx, y - 60, z + 104), light=70, _color="0.6 0.8 1", spawnflags=3)
    m.ent("script_mover", [lb(1300, 990, z + 4, 1308, 998, z + 12, CAULK)], targetname="cctv_clock", scriptname="cctv_clock")
