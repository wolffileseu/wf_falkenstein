"""Registration hut beside the main gate, outside the fence, with a guard at the window. Clear of the road and of the truck."""
import layout as L
from geom import wall
from mapfmt import CAULK, ROOT, box
from mats import *

DARK = T("metal_dark", 0.25)           # window frames: white ones glow against the night
X0, Y0, X1, Y1 = HUT = (268, -1388, 404, -1264)
H = 112
REL = "models/mapobjects/wf_falkenstein/"


def build(m, terrain):
    o = [box(X0 - 8, Y0 - 8, 0, X1 + 8, Y1 + 8, 4, {"t": YARD, "*": PLINTH}, True)]
    t, w = 8, {"*": SIDING}
    # west: window to the gate; south: window to the road; east: door; north: closed
    o += wall("y", X0, t, Y0, Y1, 4, H, {"w": SIDING, "e": WALL_W, "*": DARK}, [(Y0 + 18, Y1 - 18, 36, 96)], True)
    o += wall("y", X1 - t, t, Y0, Y1, 4, H, {"e": SIDING, "w": WALL_W, "*": DARK}, [], True)
    o += wall("x", Y0, t, X0 + t, X1 - t, 4, H, {"s": SIDING, "n": WALL_W, "*": DARK}, [(X0 + 20, X1 - 36, 36, 96)], True)
    o += wall("x", Y1 - t, t, X0 + t, X1 - t, 4, H, {"n": SIDING, "s": WALL_W, "*": DARK}, [], True)
    # windows: glass, bars and sills
    g = T(GLASS, 0.5)
    o.append(box(X0 + 3, Y0 + 18, 36, X0 + 5, Y1 - 18, 96, {"e": g, "w": g, "*": CAULK}, True))
    o.append(box(X0 + 20, Y0 + 3, 36, X1 - 36, Y0 + 5, 96, {"n": g, "s": g, "*": CAULK}, True))
    mid = (Y0 + Y1) // 2
    o.append(box(X0 + 2, Y0 + 40, 36, X0 + 6, Y0 + 43, 96, DARK, True))
    o.append(box(X0 + 82, Y0 + 2, 36, X0 + 85, Y0 + 6, 96, DARK, True))
    o.append(box(X0 - 12, mid - 32, 32, X0, mid + 32, 35, METAL_L, True))                       # shelf outside
    # door
    o.append(box(X1, mid - 26, 4, X1 + 2, mid + 26, 104, {"e": T(DOOR_M, fit=(1, 1)), "*": METAL}, True))
    o.append(box(X1 + 8, mid - 30, 0, X1 + 30, mid + 30, 4, {"t": YARD, "*": PLINTH}, True))
    # roof with a wide eave, plate on two sides
    o.append(box(X0 - 14, Y0 - 14, H, X1 + 14, Y1 + 14, H + 8, {"t": ROOF, "b": CEIL_C, "*": METAL}, True))
    o.append(box(X0 - 17, mid - 44, H - 3, X0 - 14, mid + 44, H + 13, {"w": T("hut_sign", fit=(1, 1)), "*": METAL}, True))
    cx = (X0 + X1) // 2
    o.append(box(cx - 44, Y0 - 17, H - 3, cx + 44, Y0 - 14, H + 13, {"s": T("hut_sign", fit=(1, 1)), "*": METAL}, True))
    # counter along the west window
    o.append(box(X0 + t, Y0 + t, 32, X0 + t + 24, Y1 - t, 35, {"t": WOOD, "*": METAL_L}, True))
    o.append(box(X0 + t, Y0 + t, 4, X0 + t + 2, Y1 - t, 32, METAL_L, True))
    o.append(box(cx - 24, mid - 4, H - 3, cx + 24, mid + 4, H, {"b": T("light_warm", fit=(1, 1)), "*": METAL_L}, True))
    o.append(box(X0 + 42, mid - 26, 4, X1 - t, mid + 30, 12, {"t": WOOD, "*": METAL}, True))                # step, so that the guard looks over the sill
    m.add(o)

    def put(name, x, y, z, yaw, **k):
        m.ent("misc_model", origin=(x, y, z), angle=yaw % 360, model=f"{REL}{name}.md3", **k)
    if (ROOT / f"src/{REL}guard.md3").exists():
        put("guard", X0 + 66, mid + 2, 12, 184)
    put("crt_monitor", X0 + 20, Y1 - 26, 35, 325)
    put("tester_keyboard", X0 + 21, Y1 - 52, 35, 350)
    put("tester_mouse", X0 + 20, Y1 - 68, 35, 355)
    put("red_phone", X0 + 22, mid - 34, 35, 10)
    put("pizza_boxes", X0 + 100, Y1 - 24, 4, 20)
    put("energy_can", X0 + 17, mid + 20, 35, 0)
    put("shelf_binders", X1 - t - 8, Y1 - 60, 12, 180)
    put("bin", X0 + 46, Y1 - 18, 4, 0)
    # contact shadows: chair of the guard, bin, binders, boxes
    for x, y, z, r, s in ((X0 + 68, mid + 2, 12, 24, 24), (X0 + 46, Y1 - 18, 4, 11, 11), (X1 - t - 9, Y1 - 60, 12, 9, 26), (X0 + 100, Y1 - 24, 4, 19, 19)):
        x0, x1, y0, y1 = max(x - r, X0 + t), min(x + r, X1 - t), max(y - s, Y0 + t), min(y + s, Y1 - t)
        m.add(box(x0, y0, z, x1, y1, z + 1, {"t": T("contact", fit=(1, 1)), "*": "common/nodrawnonsolid"}, True))
    m.ent("light", origin=(cx, mid, H - 14), light=80, _color="1 0.86 0.64", spawnflags=3)
    m.ent("light", origin=(X0 + 24, Y1 - 40, 58), light=16, _color="0.6 0.85 1", spawnflags=3)                # the screen
