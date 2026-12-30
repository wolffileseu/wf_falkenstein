"""Surveillance: cameras on the site and the monitor wall in the Security Center (-2).

The large monitor shows real live pictures: a portal surface displays the view of a
misc_portal_camera. The engine draws one portal per frame and picks the portal
entity by its distance to the screen plane, so the script keeps exactly one of the
ten linked at a time, see script(). Two buttons on the desk choose the picture by hand."""
import math

import numpy as np

import layout as L
from compound import TOWER_Z
from gameplay import CLIP, at, lb
from mapfmt import CAULK, box
from mats import *

Z = L.Z
E = L.BX + L.BW              # east face of the building
N = L.BY + L.BL              # north face
# cameras: name on the monitor, position of the lens, view direction, mount. The network format knows only 162 directions,
# these are taken from that set.
CAMERAS = [("MAIN GATE", (0, L.BY - 26, 260), (0.0, -0.955423, -0.295242), ("y", L.BY)),
           ("DRIVEWAY", (-140, L.C[1] - 38, 258), (0.864188, -0.442863, -0.238856), ("y", L.C[1] - 16)),
           ("EAST YARD", (E + 26, 1528, 270), (0.5, -0.809017, -0.309017), ("x", E)),
           ("WATCHTOWER", (L.TOWER[0] - 122, L.TOWER[1] - 118, TOWER_Z + 100), (-0.5, -0.809017, -0.309017), TOWER_Z + 120),
           ("TURNSTILE", (-60, N + 26, 260), (0.425325, 0.688191, -0.587785), ("y", N)),
           ("WEST FENCE", (L.C[0] + 60, 260, 230), (-0.147621, -0.716567, -0.681718), "pole"),
           ("LOBBY", at(1344, 944, Z[0] + 176), (-0.688191, 0.587785, -0.425325), ("x", E - L.OW)),
           ("CONTROL ROOM", at(1350, 1992, Z[1] + 176), (-0.5, -0.809017, -0.309017), ("x", E - L.OW)),
           ("LEVEL -1", at(1259, 1879, Z[-1] + 170), (-0.688191, -0.587785, -0.425325), Z[-1] + L.CLEAR),
           ("ROOF UPLINK", at(1318, 1290, Z[3] + 150), (-0.864188, -0.442863, -0.238856), "roof")]
SHOW, HOLD = 4000, 5           # ms per picture; pictures' time that a choice by hand stays on the screen
# measures of the models, see blender/cctv.py: lens before and above the joint, lengths of the mounts
LENS, UP, DOWN = 14.0, 5.6, -5.9
ARMS, POLES, HANG = {"s": 11.0, "m": 14.5, "l": 18.5}, {"a": 236.0, "b": 148.0}, 9.0
MODEL = "models/mapobjects/wf_falkenstein/cctv_"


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


HEADS = []                    # (joint, forward, up, lens above the joint) for the checks


def camera(m, p, v, mount):
    """Camera with its lens at p, looking along v. mount: (axis, coordinate) of a wall, "pole" in the yard, "roof" or the height of a ceiling.
    The lens moves a little so that the mount fits; returns where it really is."""
    v = np.array(v, float) / np.linalg.norm(v)
    yaw, pitch = math.degrees(math.atan2(v[1], v[0])), -math.degrees(math.asin(v[2]))
    flat = np.array([v[0], v[1], 0]) / math.hypot(v[0], v[1])
    up = flat * math.sin(math.radians(pitch)) + np.array([0, 0, math.cos(math.radians(pitch))])
    hang = isinstance(mount, (int, float))
    arm = v * LENS + up * (DOWN if hang else UP)
    j = np.array(p, float) - arm                                   # the joint
    ent = lambda name, o, **k: m.ent("misc_model", origin=tuple(round(float(q), 2) for q in o), model=f"{MODEL}{name}.md3", **k)
    if hang:
        j[2] = mount - HANG
        ent("hang", j, angle=round(yaw) % 360)
    elif mount in ("pole", "roof"):
        floor = Z[3] if mount == "roof" else 0
        h = j[2] - floor
        n = min(POLES, key=lambda k: abs(POLES[k] - h))
        assert abs(POLES[n] / h - 1) < .05, (p, h)
        ent(f"pole_{n}", (j[0], j[1], floor), angle=round(yaw) % 360, modelscale_vec=f"1 1 {h / POLES[n]:.4f}")
        x, y = round(j[0]), round(j[1])
        m.add(box(x - 3, y - 3, floor, x + 3, y + 3, round(j[2]) - 2, CLIP, True))
    else:
        k = "xy".index(mount[0])
        side = 1 if j[k] > mount[1] else -1
        n = min(ARMS, key=lambda q: abs(ARMS[q] - abs(j[k] - mount[1])))
        assert abs(ARMS[n] - abs(j[k] - mount[1])) < 2.2, (p, j, mount)
        j[k] = mount[1] + side * ARMS[n]
        ent(f"arm_{n}", j, angle={(0, 1): 0, (0, -1): 180, (1, 1): 90, (1, -1): 270}[k, side])
    HEADS.append((j.copy(), v, up, DOWN if hang else UP))
    ent("head_hang" if hang else "head", j, angles=f"{pitch:.2f} {yaw:.2f} 0")
    return j + arm, v


def build(m, terrain):
    HEADS.clear()
    for i, (name, p, v, w) in enumerate(CAMERAS, 1):
        o, d = camera(m, p, v, w)
        # the view starts just in front of the hood
        o = tuple(round(float(q)) for q in o + d * 5)
        m.ent("misc_portal_camera", origin=o, targetname=f"cctv_cam_{i}", target=f"cctv_look_{i}", roll=round(upright(v), 3))
        m.ent("info_notnull", origin=tuple(round(a + 400 * b) for a, b in zip(o, v)), targetname=f"cctv_look_{i}")
    monitor_wall(m)


def monitor_wall(m):
    """North wall of the control corner next to the Axis spawn, screens face south."""
    z, y = Z[-2], 976
    cx = 1256
    m.add(lb(1136, y - 6, z + 28, 1376, y, z + 144, {"*": METAL}, True))                       # panel
    m.add(lb(cx - 68, y - 10, z + 46, cx + 68, y - 6, z + 134, {"*": METAL_L}, True))          # frame of the big screen
    m.add(lb(cx - 64, y - 11, z + 50, cx + 64, y - 10, z + 130, {"s": T("cctv_live", fit=(1, 1)), "*": METAL_L}, True))
    for n, x0 in (("mon_net", 1140), ("mon_log", 1328)):
        for k, zz in enumerate((50, 92)):
            t = ("mon_net", "mon_log")[(k + (n == "mon_log")) % 2]
            m.add(lb(x0, y - 9, z + zz, x0 + 44, y - 6, z + zz + 38, {"s": T(t, fit=(1, 1)), "*": METAL_L}, True))
    for i in range(1, len(CAMERAS) + 1):
        m.ent("misc_portal_surface", origin=at(cx, y - 14, z + 90), target=f"cctv_cam_{i}", targetname=f"cctv_{i}", scriptname=f"cctv_{i}")
        m.ent("func_static", [lb(cx - 40, y - 12, z + 134, cx + 40, y - 6, z + 144, {"s": T(f"cctv_label_{i}", fit=(1, 1)), "*": METAL})],
              targetname=f"cctv_{i}", scriptname=f"cctv_{i}")
    # control desk with keyboards
    m.add(lb(1136, y - 44, z + 30, 1376, y - 12, z + 34, {"t": METAL_L, "*": METAL}, True))
    for x in (1136, 1252, 1368):
        m.add(lb(x, y - 40, z, x + 8, y - 14, z + 30, METAL, True))
    for x in (1188, 1240, 1292):
        m.add(lb(x, y - 40, z + 34, x + 32, y - 28, z + 36, {"t": T("rack_side", fit=(1, 1)), "*": METAL}, True))
    # two buttons to choose the camera by hand
    for n, x in (("prev", 1220), ("next", 1272)):
        m.add(lb(x, y - 42, z + 34, x + 20, y - 26, z + 37, {"t": T(f"cctv_{n}", fit=(1, 1)), "*": METAL}, True))
        m.ent("func_invisible_user", [lb(x - 5, y - 48, z + 30, x + 25, y - 20, z + 48, "common/trigger")], targetname=f"cctv_{n}", scriptname=f"cctv_{n}", cursorhint="hint_button", delay=.4, spawnflags=4)
    m.ent("target_speaker", origin=at(cx, y - 34, z + 40), targetname="cctv_click", scriptname="cctv_click", noise="sound/player/default/blank.wav")
    m.ent("light", origin=at(cx, y - 60, z + 104), light=70, _color="0.6 0.8 1", spawnflags=3)
    for i, n in enumerate(("clock", "auto", "step", "wrap", "draw")):              # carriers of the script, inside the wall
        m.ent("script_mover", [lb(1300 - 16 * i, 990, z + 4, 1308 - 16 * i, 998, z + 12, CAULK)], targetname=f"cctv_{n}", scriptname=f"cctv_{n}")


def script():
    """globalaccum 1: picture on the monitor, 0 to 9; globalaccum 2: how many steps the clock has waited since the last choice."""
    n = len(CAMERAS)
    e = {"cctv_clock": {"spawn": ["wait 1500", "globalaccum 1 set 0", f"globalaccum 2 set {HOLD}", "trigger cctv_draw go", "trigger cctv_clock loop"],
                        "trigger loop": [f"wait {SHOW}", "trigger cctv_auto go", "trigger cctv_clock loop"]},
         "cctv_auto": {"trigger go": ["globalaccum 2 inc 1", f"globalaccum 2 abort_if_less_than {HOLD}", f"globalaccum 2 set {HOLD}", "trigger cctv_step up"]},
         "cctv_step": {"trigger up": ["globalaccum 1 inc 1", "trigger cctv_wrap high", "trigger cctv_draw go"],
                       "trigger down": ["globalaccum 1 inc -1", "trigger cctv_wrap low", "trigger cctv_draw go"]},
         "cctv_wrap": {"trigger high": [f"globalaccum 1 abort_if_less_than {n}", "globalaccum 1 set 0"],
                       "trigger low": ["globalaccum 1 abort_if_greater_than -1", f"globalaccum 1 set {n - 1}"]},
         "cctv_draw": {"trigger go": [f"setstate cctv_{i} invisible" for i in range(1, n + 1)] + [f"trigger cctv_{i} show" for i in range(1, n + 1)]},
         "cctv_click": {"spawn": [], "trigger go": ["playsound sound/movers/switches/butn2.wav volume 90"]}}
    for i in range(1, n + 1):
        e[f"cctv_{i}"] = {"spawn": [], "trigger show": [f"globalaccum 1 abort_if_not_equal {i - 1}", f"setstate cctv_{i} default"]}
    for k, d in (("prev", "down"), ("next", "up")):
        e[f"cctv_{k}"] = {f"activate {t}": ["trigger cctv_click go", "globalaccum 2 set 0", f"trigger cctv_step {d}"] for t in ("axis", "allies")}
    return e
