"""The people who tested the map, honoured on the whiteboard of the testers' office.

Names are written as in the game, colour codes included (^ and a character). One line per tester; new ones simply go below."""
TESTERS = [
    ("^>=^SW^>F^S= ^6Dennis", "double flag, stretched mountains, make it thunder!"),
    ("^0La-^QC^xo^/@^rs^ET", "does not load on 2.60b!"),
    ("^0RendeL", "my dot is gone on the map!"),
]

# colour table of the game (g_color_table), index = (character - '0') & 31
COLORS = [
    (0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0),
    (0, 0, 1), (0, 1, 1), (1, 0, 1), (1, 1, 1),
    (1, 0.5, 0), (0.5, 0.5, 0.5), (0.75, 0.75, 0.75), (0.75, 0.75, 0.75),
    (0, 0.5, 0), (0.5, 0.5, 0), (0, 0, 0.5), (0.5, 0, 0),
    (0.5, 0.25, 0), (1, 0.6, 0.1), (0, 0.5, 0.5), (0.5, 0, 0.5),
    (0, 0.5, 1), (0.5, 0, 1), (0.2, 0.6, 0.8), (0.8, 1, 0.8),
    (0, 0.4, 0.2), (1, 0, 0.2), (0.7, 0.1, 0.1), (0.6, 0.2, 0),
    (0.8, 0.6, 0.2), (0.6, 0.6, 0.2), (1, 1, 0.75), (1, 1, 0.5),
]


def parse(name):
    """[(text, colour index)] of a name with colour codes."""
    out, c, i = [], 7, 0
    while i < len(name):
        if name[i] == "^" and i + 1 < len(name) and name[i + 1] != "^":
            c = (ord(name[i + 1]) - ord("0")) & 31
            i += 2
            continue
        if out and out[-1][1] == c:
            out[-1] = (out[-1][0] + name[i], c)
        else:
            out.append((name[i], c))
        i += 1
    return out


# ---------------------------------------------------------------- the office on +2, opposite the door of the Hall of Fame
ROOM = (32, 888, 296, 1224)                 # inside, building-local
DOOR = (1010, 1098)
DESKS = (72, 150, 228)
FRAMES = 4                                  # pictures per screen


def walls():
    import layout as L
    from geom import offset, wall
    from mats import WALL_W
    z, t = L.Z[2], L.Z[2] + L.CLEAR
    x0, y0, x1, y1 = ROOM
    o = wall("y", x1, 8, y0 - 8, y1 + 8, z, t, WALL_W, [(*DOOR, z, z + L.DOOR_H)])
    o += wall("x", y0 - 8, 8, x0, x1, z, t, WALL_W) + wall("x", y1, 8, x0, x1, z, t, WALL_W)
    return offset(o, L.BX, L.BY, 0)


def build(m, terrain):
    import layout as L
    from dctech import model
    from mats import CARPET, METAL, METAL_L, T
    from props import SOLID, lb, put
    z, t = L.Z[2], L.Z[2] + L.CLEAR
    x0, y0, x1, y1 = ROOM
    m.add(walls())
    # sign above the door, whiteboard opposite of it
    m.add(lb(x1 + 8, 1006, z + L.DOOR_H + 10, x1 + 10, 1102, z + L.DOOR_H + 34, {"e": T("tester_sign", fit=(1, 1)), "*": METAL}, True))
    m.add(lb(x0, 970, z + 42, x0 + 2, 1138, z + 126, {"e": T("tester_board", fit=(1, 1)), "*": METAL_L}, True),
          lb(x0 + 2, 1010, z + 40, x0 + 5, 1098, z + 42, METAL_L, True))
    # three players in a row at the north wall
    for i, x in enumerate(DESKS):
        y = y1 - 17
        put(m, "desk", x, y, z, 270)
        model(m, f"tester_{'abc'[i]}", x, y - 38, z, 90)
        model(m, "chair_office", x, y - 38, z, 90)
        m.add(lb(x - 13, y - 50, z, x + 13, y - 17, z + 54, SOLID, True))
        model(m, "tester_crt", x, y - 1, z + 30, 270)
        m.add(lb(x - 7, y - 1, z + 36, x + 7, y, z + 47, {"s": T(f"tester_screen_{i + 1}", fit=(1, 1)), "*": METAL}, True))
        model(m, "tester_keyboard", x - 2, y - 13, z + 30, 270)
        model(m, "tester_mouse", x + 10, y - 14, z + 30, 270)
        model(m, "tester_tower", x - 28, y + 2, z, 270)
        model(m, "sticky_notes_monitor", x, y - 3, z + 48, 270)
    # ashtray beside the smoker in the middle, a thin thread of smoke above it
    model(m, "tester_ashtray", 124, y1 - 27, z + 30, 0)
    model(m, "tester_smoke", 125, y1 - 28, z + 32, 0)
    model(m, "tester_smoke", 148, y1 - 49, z + 42, 0)                     # cigarette of the one in the middle
    model(m, "sticky_notes_a", 111, y1, z + 78, 270)
    model(m, "sticky_notes_b", 189, y1, z + 80, 270)
    model(m, "energy_can_mess", 111, y1 - 12, z + 30, 90)
    model(m, "energy_can", 178, y1 - 26, z + 30, 40)
    model(m, "energy_can", 254, y1 - 10, z + 30, 200)
    model(m, "energy_can_crushed", 256, y1 - 24, z + 30, 70)
    model(m, "energy_bin", 278, y1 - 14, z, 200)
    model(m, "energy_can_crushed", 190, 1110, z + 1, 30)
    model(m, "energy_can_crushed", 262, 1120, z, 130)
    # south wall: sofa for the night, coffee, the pyramid
    put(m, "sofa", 84, y0 + 19, z, 90)
    put(m, "coffee_station", 170, y0 + 14, z, 90)
    model(m, "energy_can_pyramid", 236, y0 + 16, z + 30, 90)
    put(m, "desk", 246, y0 + 18, z, 90)
    model(m, "pizza_boxes", 268, y0 + 18, z + 30, 80)
    model(m, "sticky_notes_b", 246, y0, z + 78, 90)
    model(m, "plant", 48, 950, z, 0)
    # lived in: carpet, posters beside the door, more pizza, old tubes in the corner
    m.add(lb(60, 960, z, 262, 1150, z + 1, {"t": CARPET, "*": METAL_L}, True))
    for n, y in ((3, 944), (7, 1156)):
        m.add(lb(x1 - 2, y - 32, z + 40, x1, y + 32, z + 104, {"w": T(f"poster_{n}", fit=(1, 1)), "*": METAL}, True))
    model(m, "pizza_boxes", 196, 1006, z + 1, 200)
    model(m, "energy_can_mess", 160, 1000, z + 1, 20)
    model(m, "energy_can_crushed", 226, 1018, z + 1, 250)
