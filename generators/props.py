"""Models that make the rooms look lived in. Baked into the BSP as misc_model;
collision comes from simple clip boxes."""
import struct

import layout as L
import md3
from itertools import count

from building import HOF2
from pictures import N_POSTERS, ORIGINALS
from gameplay import CLIP, SCREENS, STATUS_ROWS, Z, at, lb
from mapfmt import CAULK, ROOT, box
from mats import *

REL = "models/mapobjects/wf_falkenstein/"
SOLID = "common/clipweap_metal"


def mdl(m, name, x, y, z, yaw=0, **k):
    """Model at local coordinates; its front faces yaw."""
    m.ent("misc_model", origin=at(x, y, z), angle=yaw % 360, model=f"{REL}{name}.md3", **k)
    if name == "plant":
        m.add(lb(round(x) - 8, round(y) - 8, z, round(x) + 8, round(y) + 8, z + 48, CLIP, True))
    if name.startswith("chair"):                  # nobody walks through a chair, shots pass between the parts
        m.add(lb(round(x) - 10, round(y) - 10, z, round(x) + 10, round(y) + 10, z + 38, CLIP, True))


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
    # wire tray above
    n = (x1 - x0) / 3
    for k in range(3):
        m.ent("misc_model", origin=at(round(x0 + n * (k + .5)), y, z + L.CLEAR), angle=90, model=f"{REL}cable_tray.md3", modelscale_vec=f"1 {n / 128:.4f} 1", _cs=0)


EYE = 64                  # eye height of a standing player: middle of everything that hangs on a wall to be read


HUNG = count()


def poster(m, x, y, zz, yaw):
    """Framed picture 72 x 72 on a wall that faces yaw 0 or 180 (x is the wall surface). The pictures take turns."""
    n = next(HUNG) % N_POSTERS + 1
    s = 1 if yaw == 0 else -1
    x0, x1 = sorted((x, x + 3 * s))
    m.add(lb(x0, y - 36, zz, x1, y + 36, zz + 72, {"e" if s > 0 else "w": T(f"poster_{n}", fit=(1, 1)), "*": METAL}, True))


def original(m, name, x, y, zz):
    """Framed picture of one of the game's own maps, on a wall that faces yaw 0: our frame with the title,
    the levelshot of the game on a panel of its own in front of it."""
    m.add(lb(x, y - 36, zz, x + 3, y + 36, zz + 72, {"e": T(f"frame_{name}", fit=(1, 1)), "*": METAL}, True),
          lb(x + 3, y - 33, zz + 13, x + 4, y + 33, zz + 69, {"e": T(f"original_{name}", fit=(1, 1)), "w": CAULK, "*": METAL}, True))


def hall_of_fame(m):
    a, b, c, d = HOF2
    z = Z[2]
    rack_row(m, 580, b + 24, z, 90, ROW)
    rack_row(m, 580, d - 24, z, 270, ROW)
    # carpet, framed levelshots of community maps beside the plaques, the original maps beside the door
    m.add(lb(a + 40, y0 := 990, z, c - 110, y0 + 128, z + 1, {"t": CARPET, "*": METAL_L}, True), lb(c - 110, 800, z, c - 70, 1300, z + 1, {"t": CARPET, "*": METAL_L}, True))
    for y in (760, 955, 1145, 1340):
        poster(m, c - 24, y, z + EYE - 36, 180)
    for name, y in zip(ORIGINALS, (740, 840, 940, 1168, 1268, 1368)):      # read from left to right, facing the door
        original(m, name, a + 24, y, z + EYE - 36)
    for y in (860, 1050, 1240):                          # spotlights for the plaques
        m.add(lb(c - 108, y - 6, z + L.CLEAR - 14, c - 96, y + 6, z + L.CLEAR, {"b": T("light_warm", fit=(1, 1)), "*": T("lamp_housing", 0.25)}, True))
        m.ent("light", origin=at(c - 102, y, z + 130), light=170, spawnflags=3, _color="1 0.95 0.86")
    # the old terminal in the middle, screen towards the door
    x, y = 800, 1050
    mdl(m, "desk", x, y, z + 1, 180)
    # easter egg: the author of the map at work
    mdl(m, "chair_office", x - 38, y, z + 1, 0)
    mdl(m, "author_pc", x - 38, y, z + 1, 0)
    m.add(lb(x - 48, y - 12, z + 1, x - 17, y + 12, z + 54, SOLID, True))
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
    for i, n in enumerate(("mon_site", "mon_nosignal", "mon_log", "mon_net")):
        x = 830 + 124 * i
        m.add(lb(x, 2008, z + 71, x + 120, 2016, z + 151, {"s": T(n, fit=(1, 1)), "*": METAL}, True))
    # alarm lamps of the site board and a copy of the uplink terminal, both switched by the script
    for k, n in enumerate(STATUS_ROWS):
        q = z + 151 - 18 - 8 * k
        m.ent("func_static", [lb(830 + 84, 2007, q - 3, 830 + 114, 2008, q + 3, {"s": T("mon_alarm", fit=(1, 1)), "*": METAL})], targetname=f"st_{n}", scriptname=f"st_{n}")
    for n in SCREENS:
        t = "terminal" if n == "term_idle" else n
        m.ent("func_static", [lb(954, 2007, z + 71, 1074, 2008, z + 151, {"s": T(t, fit=(1, 1)), "*": METAL})], targetname=n, scriptname=n)
    put(m, "shelf_binders", 1368, 1330, z, 180)
    put(m, "shelf_binders", 1368, 1380, z, 180)
    mdl(m, "plant", 500, 1290, z, 20)
    for y in range(1590, 1800, 32):                      # small server row on the west wall
        mdl(m, ("rack_servers", "rack_network", "rack_door")[(y // 32) % 3], 506, y, z, 0)
    m.add(lb(484, 1574, z, 528, 1798, z + 88, SOLID, True))
    meeting(m, 660, 1700, z, 0, "chair_office")
    for x in (516, 566, 616):
        put(m, "shelf_binders", x, 2009, z, 270)
    # landing and west hall
    for i, y in enumerate((1260, 1345, 1580, 1665)):
        poster(m, 280, y, z + EYE - 36, 0)
    for i, y in enumerate((330, 440, 550)):
        poster(m, 464, y, z + EYE - 36, 180)
    for y in (420, 520):
        put(m, "sofa", 51, y, z, 0)
    mdl(m, "plant", 58, 610, z, 30)
    mdl(m, "plant", 446, 1640, z, 200)
    # north office
    put(m, "shelf_binders", 487, 480, z, 0)
    put(m, "locker", 855, 480, z, 180)
    for x in (540, 640, 770):
        workplace(m, x, 840, z, 270)
    mdl(m, "whiteboard", 480, 760, z + EYE, 0)
    put(m, "shelf_binders", 856, 730, z, 180)
    mdl(m, "plant", 845, 420, z, 60)
    mdl(m, "bin", 590, 845, z, 0)
    # south office with the meeting table
    for x in (560, 780):
        workplace(m, x, 51, z, 90)
    meeting(m, 620, 260, z, 90, "chair_office")
    mdl(m, "whiteboard", 480, 260, z + EYE, 0)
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
    poster(m, 880, 780, z + EYE - 36, 0)
    poster(m, 1376, 560, z + EYE - 36, 180)
    # break room
    meeting(m, 1120, 250, z, 90, "chair_simple")
    put(m, "sofa", 1190, 51, z, 90)
    put(m, "sofa", 1357, 200, z, 180)
    put(m, "coffee_station", 1240, 450, z, 270)
    put(m, "vending_coffee", 1330, 449, z, 270)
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
        m.add(lb(1080 + dx - 6, 1790, z + L.CLEAR - 14, 1080 + dx + 6, 1802, z + L.CLEAR, {"b": T("light_white", fit=(1, 1)), "*": T("lamp_housing", 0.25)}, True))
        m.ent("light", origin=at(1080 + dx, 1796, z + 130), light=150, spawnflags=3, _color="0.9 0.96 1")


def outside(m):
    """Logo on the facade and in the lobby, scrap racks and the old forklift in the yard."""
    zl = Z[2] + 110
    md3.reskin("logo_facade", "logo_letters", {"logo_sign": "logo_letters"})
    tag, halo = T("logo_tag", fit=(1, 1)), T("logo_halo", fit=(1, 1))
    for side, u in (("s", 770), ("e", 1372)):             # south front seen from the gate, east front beside the entrance
        def plate(d, u0, z0, u1, z1, tex):
            m.add(lb(u + u0, -d - 1, zl + z0, u + u1, -d, zl + z1, {"s": tex, "*": CAULK}, True) if side == "s" else
                  lb(L.BW + d, u + u0, zl + z0, L.BW + d + 1, u + u1, zl + z1, {"e": tex, "*": CAULK}, True))
        mdl(m, "logo_letters", *((u, 0) if side == "s" else (L.BW, u)), zl, 270 if side == "s" else 0, _cs=0)
        plate(1, -272, -90, 272, 90, halo)
        plate(9, 24, -60, 240, -5, tag)
        for d in (-150, 0, 150):
            m.ent("light", origin=at(*((u + d, -70) if side == "s" else (L.BW + 70, u + d)), zl), light=70, spawnflags=3, _color="1 0.16 0.08")
    # smaller on the beam above the main gate
    m.ent("misc_model", origin=(6, L.C[1] - 17, 238), angle=270, modelscale=0.48, model=f"{REL}logo_letters.md3", _cs=0)
    for x in (-70, 70):
        m.ent("light", origin=(x, L.C[1] - 60, 250), light=34, spawnflags=3, _color="1 0.2 0.1")
    m.add(box(-24, L.C[1] - 8, 202, 24, L.C[1] + 8, 208, {"b": T("light_yellow", fit=(1, 1)), "*": T("lamp_housing", 0.25)}, True))          # work light over the leaves
    m.ent("light", origin=(0, L.C[1] - 40, 190), light=110, spawnflags=3, _color="1 0.78 0.42")
    mdl(m, "logo_sign", L.CORE_X + 16, 1052, Z[0] + 152, 0)          # above the card reader, in the middle between the glass doors
    yard = [("forklift", 1150, 330, 205, (60, 34, 70)), ("old_rack_a", 1255, 520, 170, (24, 24, 92)), ("old_rack_b", 1262, 620, 180, (24, 35, 92)),
            ("old_rack_down", 1215, 190, 250, (36, 46, 30)), ("pallet", 1250, 420, 95, (24, 32, 8)), ("pallet", 1250, 420, 88, None), ("old_rack_a", 1240, 60, 200, (24, 24, 92))]
    for i, (n, x, y, yaw, c) in enumerate(yard):
        m.ent("misc_model", origin=(x, y, 8 if c is None else 0), angle=yaw, model=f"{REL}{n}.md3")
        if c:
            m.add(box(x - c[0], y - c[1], 0, x + c[0], y + c[1], c[2], SOLID, True))


COVER = {"roof_ac": (16, 25, 68), "roof_vent": (12, 12, 44), "antenna_mast": (12, 12, 230), "generator": (26, 60, 68), "container_hq": (46, 112, 98),
         "cable_drum": (32, 20, 62), "crate_wf": (24, 24, 40), "barrel": (12, 12, 36), "barrier": (12, 48, 40),
         "van": (100, 40, 84), "dumpster": (24, 40, 50), "boom_barrier": (12, 12, 46), "bollard": (7, 7, 36), "bike_stand": (30, 40, 30), "floodlight_trailer": (34, 24, 60),
         "pallet_tarp": (25, 32, 54), "pallet_boxes": (24, 32, 44), "pipe_stack": (36, 58, 60), "gas_bottles": (12, 30, 58), "sandbags": (14, 55, 38), "crt_pile": (28, 36, 30),
         "tool_cart": (12, 19, 42)}


BREAKABLE = {"crate_wf": ("wood", 60, 0), "barrel": ("metal", 90, 90)}      # debris, health, damage around it


def machine(m, name, x, y, z, yaw):
    """Outdoor unit at world coordinates with a body of exactly its size; yaw in steps of 90 degrees."""
    x, y, z, yaw = round(x), round(y), round(z), yaw % 360
    d = (ROOT / "src" / f"{REL}{name}.md3").read_bytes()
    x0, y0, z0, x1, y1, z1 = struct.unpack_from("<6f", d, struct.unpack_from("<i", d, 92)[0])
    a, b, c, d = {0: (x0, y0, x1, y1), 90: (-y1, x0, -y0, x1), 180: (-x1, -y1, -x0, -y0), 270: (y0, -x1, y1, -x0)}[yaw]
    m.ent("misc_model", origin=(x, y, z), angle=yaw, model=f"{REL}{name}.md3")
    m.add(box(x + round(a), y + round(b), z + round(z0), x + round(c), y + round(d), z + round(z1), SOLID, True))


def cover(m, name, x, y, z, yaw):
    """Technical prop at world coordinates that gives cover; yaw in steps of 90 degrees."""
    if name == "ac_pair":                                     # two outdoor units as on the author's reference pictures
        for k in (-27, 27):
            machine(m, "roof_ac", x + (k if yaw % 180 else 0), y + (0 if yaw % 180 else k), z, yaw)
        return
    a, b, h = COVER[name]
    if yaw % 180:
        a, b = b, a
    if name in BREAKABLE:
        kind, health, dmg = BREAKABLE[name]
        md3.reskin(name, f"{name}_ent", {"tech_b": "tech_ent", "crate_transport": "crate_transport_ent"})
        m.ent("func_explosive", [box(x - a, y - b, z, x + a, y + b, z + h, SOLID), box(x - 2, y - 2, z - 2, x + 2, y + 2, z + 2, "common/origin")],
              model2=f"{REL}{name}_ent.md3", type=kind, health=health, dmg=dmg, mass=120)
        return
    m.ent("misc_model", origin=(x, y, z), angle=yaw, model=f"{REL}{name}.md3")
    m.add(box(x - a, y - b, z, x + a, y + b, z + h, SOLID, True))


def technics(m, t):
    zr = Z[3]
    for n, x, y, yaw in (("ac_pair", 560, 1730, 90), ("ac_pair", 200, 900, 180),
                         ("roof_vent", 980, 1760, 0), ("roof_vent", 430, 1400, 0), ("roof_vent", 1250, 700, 0), ("roof_vent", 860, 1560, 0),
                         ("antenna_mast", 1290, 1880, 0), ("antenna_mast", 170, 200, 90), ("crate_wf", 520, 1260, 0), ("crate_wf", 930, 1200, 90)):
        cover(m, n, L.BX + x, L.BY + y, zr, yaw)
    for n, x, y, yaw in (("generator", -1420, 640, 180), ("barrel", -1430, 540, 0), ("barrel", -1404, 526, 90), ("barrel", -1436, 512, 270), ("cable_drum", -1480, 250, 0),
                         ("cable_drum", -1420, 180, 90), ("crate_wf", -440, -690, 0), ("crate_wf", -440, -636, 90), ("barrier", -340, -960, 90), ("barrier", 330, -960, 90),
                         ("barrier", 420, 1840, 90), ("barrier", -700, 1840, 90), ("ac_pair", -900, 1700, 90), ("crate_wf", 300, 1500, 0),
                         # vehicles and work places; the road of the truck stays free
                         ("van", 1180, 1240, 270), ("van", -860, -1040, 0), ("bike_stand", 164, 900, 180), ("dumpster", -1322, 1350, 180), ("dumpster", -1322, 1256, 180),
                         ("crt_pile", -1326, 1160, 180), ("boom_barrier", 215, -1060, 0), *[("bollard", 240, 440 - 110 * i, 0) for i in range(5)],
                         ("floodlight_trailer", 980, -330, 180), ("floodlight_trailer", -1000, 1880, 270), ("pallet_tarp", 1290, 790, 0), ("pallet_tarp", 1290, 866, 0),
                         ("pallet_tarp", -1700, -520, 0), ("pallet_tarp", -1700, -600, 180), ("pallet_boxes", 1160, 960, 90), ("pallet_boxes", -440, -540, 0), ("pallet_boxes", 1010, 520, 0),
                         ("pipe_stack", -1690, 1340, 0), ("pipe_stack", 760, 1930, 90), ("gas_bottles", -640, 1646, 90), ("gas_bottles", -570, 1646, 90),
                         ("sandbags", -330, -520, 270), ("sandbags", 960, -560, 270), ("sandbags", 250, 1690, 90), ("sandbags", -1560, -180, 180), ("sandbags", 560, 1290, 0),
                         ("crt_pile", 1270, 990, 180), ("tool_cart", 1080, 430, 180), ("crate_wf", 960, 560, 0), ("crate_wf", 1290, 1090, 0), ("crate_wf", 1290, 1140, 90),
                         ("crate_wf", -1700, -440, 0), ("crate_wf", -1500, 1500, 0), ("crate_wf", 700, 1420, 90), ("crate_wf", 240, -560, 0), ("barrel", 1000, -270, 0), ("barrel", 1026, -262, 0),
                         ("barrel", 860, 1920, 0)):
        cover(m, n, x, y, 0, yaw)
    # the generator house: what the plant needs, along the north wall and clear of the doors and the stairs
    for n, x, y, yaw in (("generator", -640, -668, 90), ("gas_bottles", -748, -654, 90), ("tool_cart", -548, -690, 180), ("pallet_boxes", -1006, -666, 90), ("barrel", -1062, -656, 0), ("barrel", -1088, -662, 90)):
        cover(m, n, x, y, 1, yaw)
    for k in range(4):
        m.ent("misc_model", origin=(-1180 + 160 * k, -684, 176), angle=90, model=f"{REL}cable_tray.md3", modelscale_vec="1 1.25 1", _cs=0)
    for x, y, dx, dy in ((980, -330, -1, 0), (-1000, 1880, 0, -1)):
        m.ent("light", origin=(x + 60 * dx, y + 60 * dy, 176), light=750, spawnflags=3, _color="0.9 0.95 1")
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
