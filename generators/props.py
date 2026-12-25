"""Models that make the rooms look lived in. Baked into the BSP as misc_model;
collision comes from simple clip boxes."""
import layout as L
from building import HOF2
from gameplay import CLIP, Z, at, lb
from mapfmt import box
from mats import *

REL = "models/mapobjects/wf_falkenstein/"
SOLID = "common/clipweap_metal"


def mdl(m, name, x, y, z, yaw=0, **k):
    """Model at local coordinates; its front faces yaw."""
    m.ent("misc_model", origin=at(x, y, z), angle=yaw % 360, model=f"{REL}{name}.md3", **k)


# front of the row faces yaw 90 (row along the south wall) or 270 (north wall)
ROW = ("door", "tapes", "servers", "door", "network", "door", "door", "servers", "door", "tapes", "door")


def rack_row(m, x0, y_wall, z, yaw, kinds):
    """Racks shoulder to shoulder, backs 6 units off the wall."""
    s = 1 if yaw == 90 else -1
    y = y_wall + s * 28
    for i, k in enumerate(kinds):
        mdl(m, f"rack_{k}", x0 + 16 + 32 * i, y, z, yaw)
    x1 = x0 + 32 * len(kinds)
    m.add(lb(x0, min(y_wall, y + s * 22), z, x1, max(y_wall, y + s * 22), z + 88, SOLID, True))
    # cable tray above
    m.add(lb(x0 - 8, y - 10, z + 112, x1 + 8, y + 10, z + 116, METAL_L, True), lb(x0 - 8, y - 12, z + 112, x1 + 8, y - 10, z + 122, METAL_L, True),
          lb(x0 - 8, y + 10, z + 112, x1 + 8, y + 12, z + 122, METAL_L, True))
    for x in range(x0 + 16, x1, 96):
        m.add(lb(x - 2, y - 2, z + 116, x + 2, y + 2, z + L.CLEAR, METAL, True))


def poster(m, x, y, zz, yaw, n):
    """Framed picture 72 x 72 on a wall that faces yaw 0 or 180 (x is the wall surface)."""
    s = 1 if yaw == 0 else -1
    x0, x1 = sorted((x, x + 3 * s))
    m.add(lb(x0, y - 36, zz, x1, y + 36, zz + 72, {"e" if s > 0 else "w": T(f"poster_{n}", fit=(1, 1)), "*": METAL}, True))


def hall_of_fame(m):
    a, b, c, d = HOF2
    z = Z[2]
    rack_row(m, 580, b + 24, z, 90, ROW)
    rack_row(m, 580, d - 24, z, 270, ROW)
    # carpet and framed levelshots of real maps, four beside the plaques, four beside the door
    m.add(lb(a + 40, y0 := 990, z, c - 90, y0 + 128, z + 1, {"t": CARPET, "*": METAL_L}, True), lb(c - 110, 800, z, c - 70, 1300, z + 1, {"t": CARPET, "*": METAL_L}, True))
    for i, (wall_x, y) in enumerate([(c - 24, 760), (c - 24, 955), (c - 24, 1145), (c - 24, 1340), (a + 24, 760), (a + 24, 900), (a + 24, 1200), (a + 24, 1340)]):
        poster(m, wall_x, y, z + 62, 180 if i < 4 else 0, i + 1)
    for y in (860, 1050, 1240):                          # spotlights for the plaques
        m.add(lb(c - 108, y - 6, z + L.CLEAR - 14, c - 96, y + 6, z + L.CLEAR, METAL_L, True))
        m.ent("light", origin=at(c - 102, y, z + 130), light=170, spawnflags=3, _color="1 0.95 0.86")
    # the old terminal in the middle, screen towards the door
    x, y = 800, 1050
    mdl(m, "desk", x, y, z + 1, 180)
    mdl(m, "chair_office", x - 40, y + 14, z + 1, 20)
    mdl(m, "retro_pc", x, y, z + 31, 180)
    m.add(lb(x - 17, y - 36, z + 1, x + 17, y + 36, z + 31, SOLID, True), lb(x - 8, y - 18, z + 30, x + 20, y + 18, z + 52, SOLID, True))


# depth, width, height of the body; chairs, bins and plants do not block players
SIZE = {"desk": (34, 72, 30), "table_meeting": (48, 128, 30), "shelf_binders": (14, 48, 84), "locker": (18, 48, 76), "sofa": (34, 76, 24),
        "coffee_station": (24, 60, 40), "vending_cola": (32, 38, 78), "vending_snack": (32, 40, 78), "vending_coffee": (30, 34, 74), "crt_monitor": (20, 20, 20)}


def put(m, name, x, y, z, yaw, **k):
    """Model plus clip box; yaw in steps of 90 degrees."""
    mdl(m, name, x, y, z, yaw, **k)
    if name in SIZE:
        d, w, h = SIZE[name]
        a, b = (d // 2, w // 2) if yaw % 180 == 0 else (w // 2, d // 2)
        m.add(lb(x - a, y - b, z, x + a, y + b, z + h, SOLID, True))


def workplace(m, x, y, z, yaw):
    """Desk with an old monitor and a chair; the person sits on the side yaw points to."""
    dx, dy = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw]
    put(m, "desk", x, y, z, yaw)
    put(m, "crt_monitor", x - 5 * dx - 14 * dy, y - 5 * dy + 14 * dx, z + 30, yaw)
    mdl(m, "chair_office", x + 30 * dx, y + 30 * dy, z, yaw + 165)


def meeting(m, x, y, z, yaw, chair):
    """Table with three chairs on each long side (yaw 0: long side along y)."""
    put(m, "table_meeting", x, y, z, yaw)
    for s in (-1, 1):
        for i in (-1, 0, 1):
            o, side = 42 * i, 36 * s
            px, py = (x + side, y + o) if yaw % 180 == 0 else (x + o, y + side)
            mdl(m, chair, px, py, z, (180 if s > 0 else 0) + (0 if yaw % 180 == 0 else 90) + 12 * i)


def offices(m):
    z = Z[1]
    # NOC: two rows look at the video wall in the north
    for y in (1720, 1850):
        for x in (850, 926, 1090, 1166, 1242):
            workplace(m, x, y, z, 270)
    for i, n in enumerate(("mon_status", "term_p3", "mon_log", "mon_status")):
        x = 830 + 124 * i
        m.add(lb(x, 2008, z + 72, x + 120, 2016, z + 150, {"s": T(n, fit=(1, 1)), "*": METAL}, True))
    put(m, "shelf_binders", 1368, 1330, z, 180)
    put(m, "shelf_binders", 1368, 1380, z, 180)
    mdl(m, "plant", 500, 1290, z, 20)
    for y in range(1590, 1800, 32):                      # small server row on the west wall
        mdl(m, ("rack_servers", "rack_network", "rack_door")[(y // 32) % 3], 506, y, z, 0)
    m.add(lb(484, 1574, z, 528, 1798, z + 88, SOLID, True))
    meeting(m, 660, 1700, z, 0, "chair_office")
    for x in (560, 610, 660):
        put(m, "shelf_binders", x, 2005, z, 270)
    # landing and west hall
    for i, y in enumerate((1190, 1300, 1410, 1520)):
        poster(m, 32, y, z + 62, 0, i + 1)
    for i, y in enumerate((330, 440, 550)):
        poster(m, 464, y, z + 62, 180, i + 5)
    for y in (420, 520):
        put(m, "sofa", 51, y, z, 0)
    mdl(m, "plant", 58, 610, z, 30)
    mdl(m, "plant", 58, 1650, z, 200)
    # north office
    put(m, "shelf_binders", 495, 480, z, 0)
    put(m, "locker", 855, 480, z, 180)
    for x in (540, 640, 770):
        workplace(m, x, 840, z, 270)
    mdl(m, "whiteboard", 480, 760, z + 40, 0)
    put(m, "shelf_binders", 856, 730, z, 180)
    mdl(m, "plant", 845, 420, z, 60)
    mdl(m, "bin", 590, 845, z, 0)
    # south office with the meeting table
    for x in (560, 780):
        workplace(m, x, 51, z, 90)
    meeting(m, 620, 260, z, 90, "chair_office")
    mdl(m, "whiteboard", 480, 260, z + 40, 0)
    put(m, "shelf_binders", 670, 41, z, 90)
    mdl(m, "bin", 505, 46, z, 0)
    # canteen
    meeting(m, 1240, 640, z, 0, "chair_simple")
    meeting(m, 985, 770, z, 90, "chair_simple")
    put(m, "vending_cola", 1358, 830, z, 180)
    put(m, "vending_snack", 1358, 788, z, 180)
    put(m, "coffee_station", 1362, 728, z, 180)
    mdl(m, "bin", 1366, 685, z, 0)
    mdl(m, "plant", 1350, 500, z, 0)
    poster(m, 880, 780, z + 62, 0, 4)
    poster(m, 1376, 560, z + 62, 180, 7)
    # break room
    meeting(m, 1120, 250, z, 90, "chair_simple")
    put(m, "sofa", 1190, 51, z, 90)
    put(m, "sofa", 1357, 200, z, 180)
    put(m, "coffee_station", 1240, 450, z, 270)
    put(m, "vending_coffee", 1330, 446, z, 270)
    for y in (300, 350, 400):
        put(m, "locker", 889, y, z, 0)
    mdl(m, "plant", 1350, 56, z, 0)


def vault(m):
    """Tape vault on -1: tape libraries along the walls, transport crates, spotlights on the tapes."""
    z = Z[-1]
    for x in range(888, 1290, 32):                       # north wall, facing the door
        mdl(m, "rack_slim_tapes", x, 1904, z, 270)
    for y in range(1656, 1870, 32):
        mdl(m, "rack_slim_tapes" if (y // 32) % 3 else "rack_slim_storage", 872, y, z, 0)
        mdl(m, "rack_slim_tapes" if (y // 32) % 3 != 1 else "rack_slim_storage", 1288, y, z, 180)
    for x, y, zz, yaw in ((905, 1668, 0, 90), (905, 1720, 0, 0), (905, 1690, 40, 90), (1256, 1668, 0, 0)):
        mdl(m, "crate_wf", x, y, z + zz, yaw)
        m.add(lb(x - 24, y - 24, z + zz, x + 24, y + 24, z + zz + 40, SOLID, True))
    for dx in (-50, 50):
        m.add(lb(1080 + dx - 6, 1790, z + L.CLEAR - 14, 1080 + dx + 6, 1802, z + L.CLEAR, METAL_L, True))
        m.ent("light", origin=at(1080 + dx, 1796, z + 130), light=150, spawnflags=3, _color="0.9 0.96 1")


def outside(m):
    """Logo on the facade and in the lobby, scrap racks and the old forklift in the yard."""
    zl = Z[2] + 110
    mdl(m, "logo_facade", 770, 0, zl, 270)                # south front, seen from the gate
    mdl(m, "logo_facade", L.BW, 1372, zl, 0)              # east front beside the entrance
    for d in (-170, 0, 170):
        m.ent("light", origin=at(770 + d, -60, zl), light=130, spawnflags=3, _color="1 0.10 0.06")
        m.ent("light", origin=at(L.BW + 60, 1372 + d, zl), light=130, spawnflags=3, _color="1 0.10 0.06")
    mdl(m, "logo_sign", 1220, 875, Z[0] + 130, 90)
    yard = [("forklift", 1150, 330, 205, (60, 34, 70)), ("old_rack_a", 1255, 520, 170, (24, 24, 92)), ("old_rack_b", 1262, 620, 180, (24, 35, 92)),
            ("old_rack_down", 1215, 190, 250, (36, 46, 30)), ("pallet", 1250, 420, 95, (24, 32, 8)), ("pallet", 1250, 420, 88, None), ("old_rack_a", 1240, 60, 200, (24, 24, 92))]
    for i, (n, x, y, yaw, c) in enumerate(yard):
        m.ent("misc_model", origin=(x, y, 8 if c is None else 0), angle=yaw, model=f"{REL}{n}.md3")
        if c:
            m.add(box(x - c[0], y - c[1], 0, x + c[0], y + c[1], c[2], SOLID, True))


COVER = {"ac_unit": (24, 48, 56), "roof_vent": (12, 12, 44), "antenna_mast": (12, 12, 230), "generator": (26, 60, 68), "container_hq": (46, 112, 98),
         "cable_drum": (32, 20, 62), "crate_wf": (24, 24, 40), "barrel": (12, 12, 36), "barrier": (12, 48, 40)}


def cover(m, name, x, y, z, yaw):
    """Technical prop at world coordinates that gives cover; yaw in steps of 90 degrees."""
    m.ent("misc_model", origin=(x, y, z), angle=yaw, model=f"{REL}{name}.md3")
    a, b, h = COVER[name]
    if yaw % 180:
        a, b = b, a
    m.add(box(x - a, y - b, z, x + a, y + b, z + h, SOLID, True))


def technics(m, t):
    zr = Z[3]
    for n, x, y, yaw in (("ac_unit", 1180, 1470, 0), ("ac_unit", 1180, 1620, 0), ("ac_unit", 300, 1560, 180), ("ac_unit", 560, 1730, 90), ("ac_unit", 200, 900, 180),
                         ("roof_vent", 980, 1760, 0), ("roof_vent", 430, 1400, 0), ("roof_vent", 1250, 700, 0), ("roof_vent", 860, 1560, 0),
                         ("antenna_mast", 1290, 1880, 0), ("antenna_mast", 170, 200, 90), ("crate_wf", 520, 1260, 0), ("crate_wf", 930, 1200, 90)):
        cover(m, n, L.BX + x, L.BY + y, zr, yaw)
    for n, x, y, yaw in (("generator", -1420, 640, 180), ("barrel", -1430, 540, 0), ("barrel", -1404, 526, 90), ("barrel", -1436, 512, 270), ("cable_drum", -1480, 250, 0),
                         ("cable_drum", -1420, 180, 90), ("crate_wf", -440, -690, 0), ("crate_wf", -440, -636, 90), ("barrier", -340, -960, 90), ("barrier", 330, -960, 90),
                         ("barrier", 420, 1840, 90), ("barrier", -700, 1840, 90), ("ac_unit", -900, 1700, 90), ("crate_wf", 300, 1500, 0)):
        cover(m, n, x, y, 0, yaw)
    # mobile field office at the allied camps, on level ground away from the road;
    # not in the south-east, the truck passes through there
    for k in ("SW", "NW", "NE"):
        sx, sy = L.SPAWN[k]
        best = None
        for r in (230, 260, 290):
            for dx, dy, yaw in ((1, 0, 180), (-1, 0, 0), (0, 1, 270), (0, -1, 90)):
                x, y = round(sx + dx * r), round(sy + dy * r)
                a, b = (52, 116) if dx else (116, 52)
                h = [t.z_at(x + i, y + j) for i in (-a, 0, a) for j in (-b, 0, b)]
                if max(h) - min(h) < 6:
                    best = max(best or (0,), (t.tree.query([x, y])[0], x, y, yaw, round(min(h))))
        cover(m, "container_hq", best[1], best[2], best[4], best[3])


SIRENS = [(-1660, -1020), (1290, -1040), (1285, 1920), (-1300, 1920)]


def sirens(m):
    """Four alarm masts in the corners of the yard; they howl once the perimeter is open."""
    for x, y in SIRENS:
        m.ent("misc_model", origin=(x, y, 0), angle=45, model=REL + "siren_mast.md3")
        m.add(box(x - 8, y - 8, 0, x + 8, y + 8, 300, SOLID, True))
        m.ent("target_speaker", origin=(x, y, 250), targetname="siren_sound", noise="sound/world/alarm_02.wav", spawnflags=2, volume=255, radius=2600)
    m.ent("target_script_trigger", origin=(*SIRENS[0], 320), targetname="siren", scriptname="siren", target="run")


def build(m, terrain):
    offices(m)
    vault(m)
    outside(m)
    technics(m, terrain)
    sirens(m)
    hall_of_fame(m)
