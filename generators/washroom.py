"""Washrooms on +1: women with four cubicles, men with three cubicles and three urinals. Building coordinates.

The rooms take the western half of the corridor, 1 unit = 2.5 cm: cubicles 1.6 m x 1.8 m, doors 1.2 m."""
import layout as L
from layout import Z
from mapfmt import Tex
from mats import CEIL, METAL_L, P, T, WALL

SOLID, ORG = "common/clipweap", "common/origin"
TILE, FLOOR = T("wc_tile", 0.125), T("wc_floor", 0.125)
X0, X1 = 32, 272                              # outer wall, corridor wall
WOMEN, MEN = (1136, 1412), (1420, 1784)       # inner faces of the walls
DOORS = {"wc_women": 1150, "wc_men": 1440}    # 64 wide, in the corridor wall
CEILING = 136                                 # suspended ceiling
BACK, FRONT, PITCH = X0 + 4, X0 + 76, 64
OCCUPIED = 2                                  # easter egg: the author sits in this cubicle of the men, behind the closed door
BROKEN = 2                                    # urinal without water


def walls():
    """Structural walls, called by building.level_p1."""
    from building import D, wall
    z, t = Z[1], Z[1] + L.CLEAR
    o = wall("y", X1, 8, 1128, MEN[1], z, t, {"w": TILE, "e": WALL, "*": WALL}, [(y, y + 64, z, z + D) for y in DOORS.values()])
    o += wall("x", 1128, 8, X0, X1, z, t, {"n": TILE, "s": WALL, "*": WALL})
    return o + wall("x", WOMEN[1], 8, X0, X1, z, t, TILE)


# (kind, x, y, height) of everything with running water; mapscript.py gives each one its script
WATER = [("flush", BACK, WOMEN[0] + PITCH * i + PITCH // 2) for i in range(4)]
WATER += [("flush", BACK, MEN[1] - 4 - 3 * PITCH + PITCH * i + PITCH // 2) for i in range(3) if i != OCCUPIED]
WATER += [("urinal", BACK, 1452 + 44 * i) for i in range(3) if i != BROKEN]
WATER += [("tap", X1, y + d) for y in (1315, 1610) for d in (-48, 0, 48)]
MODELS = {"flush": "water_bowl", "urinal": "water_urinal", "tap": "water_tap"}


def water(m):
    """Use key at the flush plate or at the tap: water runs for a few seconds, with its sound."""
    z = Z[1] + 1
    for i, (kind, x, y) in enumerate(WATER):
        # the usable volume has to stand in front of the clip brushes of the fixture
        r = {"flush": (x, y - 11, z + 2, x + 36, y + 11, z + 52), "urinal": (x, y - 8, z + 22, x + 16, y + 8, z + 58), "tap": (x - 24, y - 10, z + 27, x, y + 10, z + 50)}[kind]
        m.ent("func_invisible_user", [lb(*r, "common/trigger")], targetname=f"wc_use{i}", scriptname=f"wc_use{i}", cursorhint="hint_activate", delay=5, spawnflags=4)
        m.ent("misc_gamemodel", origin=at(x, y, z), angle=180 if kind == "tap" else 0, targetname=f"wc_water{i}", scriptname=f"wc_water{i}",
              model=f"models/mapobjects/wf_falkenstein/{MODELS[kind]}.md3")
        # a misc_gamemodel stays silent when its script plays a sound, a speaker does not
        m.ent("target_speaker", origin=at(x + (-14 if kind == "tap" else 14), y, z + 40), targetname=f"wc_sound{i}", scriptname=f"wc_sound{i}", noise="sound/player/default/blank.wav")


def cubicles(m, y0, count, hpl, door, occupied=None):
    z = Z[1]
    lo, hi = z + 7, z + 80
    y1 = y0 + PITCH * count
    for i in range(count + 1):
        y = min(y0 + PITCH * i, y1 - 2)
        m.add(lb(BACK, y, lo, FRONT - 2, y + 2, hi, hpl, True))
        model(m, "cubicle_foot", FRONT - 1, max(y0 + 3, min(y + 1, y1 - 3)), z + 1)
        a, b = max(y0, y0 + PITCH * i - 6), min(y1, y0 + PITCH * i + 6)
        m.add(lb(FRONT - 2, a, lo, FRONT, b, hi, hpl, True))
    m.add(lb(FRONT - 2, y0, hi, FRONT + 1, y1, hi + 2, METAL_L, True))
    for i in range(count):
        a = y0 + PITCH * i + 6
        d = P + door + ("_busy" if i == occupied else "")
        leaf = lb(FRONT - 2, a, lo, FRONT, a + 52, hi, {"e": Tex(d, fit=(1, 1)), "w": Tex(d, fit=(-1, 1)), "*": METAL_L})
        m.ent("func_door_rotating", [leaf, lb(FRONT - 3, a - 2, z + 30, FRONT + 1, a + 2, z + 50, ORG)], type=4, speed=110)
        c = y0 + PITCH * i + PITCH // 2
        model(m, "wc_bowl_closed" if i % 3 == 1 else "wc_bowl", BACK, c, z + 1)
        if i == occupied:
            model(m, "author_wc", BACK, c, z + 1)
            m.ent("light", origin=at(FRONT - 12, c, z + 92), light=70, spawnflags=3, _color="1 0.95 0.86")     # nobody overlooks the face
            m.add(lb(BACK + 3, c - 13, z + 17, BACK + 30, c + 13, z + 52, SOLID, True))
        m.add(lb(BACK, c - 8, z, BACK + 22, c + 8, z + 17, SOLID, True))
        model(m, "paper_holder", BACK + 30, y0 + PITCH * i + 2, z + 29, 90)
        model(m, "wc_brush", BACK + 6, c + 22, z + 1)


def basins(m, y):
    z = Z[1]
    model(m, "basin_counter", X1, y, z + 1, 180)
    model(m, "mirror_wide", X1, y, z + 8, 180)
    # the glass is a real mirror: a portal surface shows the reflection when its misc_portal_surface has no target
    m.add(lb(X1 - 1, y - 69, z + 55, X1, y + 69, z + 85, {"w": T("wc_mirror", fit=(1, 1)), "*": "common/caulk"}, True))
    m.ent("misc_portal_surface", origin=at(X1 - 6, y, z + 70))
    m.add(lb(X1 - 21, y - 75, z + 28, X1, y + 75, z + 36, SOLID, True))
    for d in (-24, 24):
        model(m, "soap_dispenser", X1, y + d, z + 46, 180)


def build(m, terrain):
    global lb, at, model, lighting
    import lighting                            # these modules import gameplay.py, which needs the door list from here
    from dctech import model
    from gameplay import at, lb
    z = Z[1]
    water(m)
    blue, wood = T("hpl_blue", 0.25), T("hpl_wood", 0.25)
    for y0, y1 in (WOMEN, MEN):
        m.add(lb(X0, y0, z, X1, y1, z + 1, {"t": FLOOR, "*": METAL_L}, True))
        m.add(lb(X0, y0, z + CEILING, X1, y1, z + CEILING + 4, {"b": CEIL, "*": METAL_L}, True))
        m.add(lb(X0, y0, z + 1, BACK, y1, z + CEILING, TILE, True))                 # pre-wall with the cisterns
        for y in ((y0 + y1) / 2 - 80, (y0 + y1) / 2 + 80):
            lighting.lamp(m, L.BX + 160, L.BY + lighting.centre(y, 0), z + CEILING, "light_white", 105, "y")
    m.add(lb(BACK, MEN[1] - 4, z + 1, X1, MEN[1], z + CEILING, TILE, True))
    for y in DOORS.values():
        m.add(lb(X1, y, z, X1 + 8, y + 64, z + 1, METAL_L, True))                    # threshold

    cubicles(m, WOMEN[0], 4, wood, "hpl_wood_door")
    m.add(lb(BACK, WOMEN[0] + 4 * PITCH, z + 1, FRONT, WOMEN[1], z + CEILING, TILE, True))     # service shaft
    basins(m, 1315)
    model(m, "towel_dispenser", X1, 1229, z + 56, 180)
    model(m, "waste_bin_wall", X1, 1229, z + 1, 180)
    model(m, "hand_dryer", X1, 1401, z + 48, 180)

    first = MEN[1] - 4 - 3 * PITCH
    cubicles(m, first, 3, blue, "hpl_blue_door", OCCUPIED)
    model(m, "sign_wc_defect", BACK, 1452 + 44 * BROKEN, z + 62)
    for i in range(3):
        y = 1452 + 44 * i
        model(m, "urinal", BACK, y, z + 1)
        m.add(lb(BACK, y - 7, z + 18, BACK + 13, y + 7, z + 48, SOLID, True))
        model(m, "urinal_screen", BACK, y + 22, z + 1)
        m.add(lb(BACK, y + 21, z + 16, BACK + 18, y + 23, z + 56, SOLID, True))
    basins(m, 1610)
    model(m, "towel_dispenser", X1, 1519, z + 56, 180)
    model(m, "waste_bin_wall", X1, 1519, z + 1, 180)
    model(m, "hand_dryer", X1, 1702, z + 48, 180)
    model(m, "mop_bucket", 246, 1756, z + 1, 200)
    model(m, "wet_floor_sign", 190, 1560, z + 1, 30)

    for name, y in (("w", 1139), ("m", 1429)):
        model(m, f"sign_wc_{name}", X1 + 8, y, z + 64)
