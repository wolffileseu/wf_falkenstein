"""Furniture of the ground floor: guard room, goods-in, workshop corridors, stores, meeting room."""
import layout as L
from dctech import model
from layout import Z
from props import COVER, EYE, cover, meeting, poster, put, workplace

COVER.setdefault("old_rack_a", (20, 20, 88))
COVER.setdefault("old_rack_b", (20, 20, 88))

EMPTY_ROOMS = False           # on hold: the author decides what goes in there


def build(m, terrain):
    z = Z[0]
    c = lambda n, x, y, yaw, dz=0: cover(m, n, L.BX + x, L.BY + y, z + dz, yaw)
    # north-east: guard room behind the lobby, window to the yard
    workplace(m, 1190, 1420, z, 90)
    workplace(m, 1270, 1420, z, 90)
    for y in (1310, 1360, 1410, 1460):
        put(m, "locker", 1073, y, z, 0)
    meeting(m, 1230, 1690, z, 0, "chair_office")
    put(m, "coffee_station", 1240, 2002, z, 270)
    put(m, "sofa", 1357, 1920, z, 180)
    put(m, "shelf_binders", 1368, 1330, z, 180)
    model(m, "whiteboard", 1064, 1620, z + EYE, 0)
    model(m, "fire_panel", 1064, 1740, z + 48, 0)
    model(m, "plant", 1350, 1985, z, 10)
    # north corridors: retired hardware waits for the skip, posters
    c("shelf_steel", 534, 1560, 0)
    c("shelf_steel", 534, 1628, 0)
    c("old_rack_a", 545, 1730, 0)
    c("old_rack_b", 545, 1776, 0)
    c("carton_stack", 700, 1880, 180)
    model(m, "part_chassis_empty", 539, 1628, z + 56, 90)
    model(m, "part_chassis", 539, 1560, z + 32, 90)
    model(m, "carton_open", 535, 1556, z + 80, 5)
    model(m, "carton_open", 535, 1640, z + 8, 175)
    model(m, "part_psu_stack", 535, 1540, z + 8, 0)
    for y in (1560, 1760):
        poster(m, 1048, y, z + EYE - 36, 180)
        poster(m, 888, y, z + EYE - 36, 180)
    # north-west: store and meeting room
    c("shelf_blue", 489, 1600, 180)
    c("shelf_blue", 489, 1704, 180)
    for zz, n in ((8, "carton_open"), (34, "part_psu_stack"), (60, "part_ssd_tray"), (84, "carton_stack")):
        for y in (1574, 1610, 1680, 1720):
            model(m, n, 488, y, z + zz, 180)
    c("crate_transport", 60, 1700, 0)
    c("crate_transport", 60, 1700, 0, 44)
    c("crate_transport", 60, 1630, 0)
    meeting(m, 290, 1370, z, 90, "chair_office")
    model(m, "whiteboard", 32, 1370, z + EYE, 0)
    put(m, "shelf_binders", 250, 1525, z, 270)
    model(m, "plant", 480, 1470, z, 0)
    # south-east: goods-in
    for y in (290, 392, 494):
        c("shelf_blue", 1078, y, 0)
        for zz, n in ((8, "carton_open"), (34, "carton_open"), (60, "part_ram_tray"), (84, "carton_open")):
            for dy in (-28, 4, 32):
                model(m, n, 1079, y + dy, z + zz, dy)
    for x, y, zz in ((1346, 560, 0), (1346, 630, 0), (1346, 595, 44), (1346, 760, 0)):
        c("crate_transport", x, y, 0, zz)
    c("tool_cart", 1190, 46, 90)
    workplace(m, 1300, 51, z, 90)
    # south corridors
    c("shelf_steel", 534, 330, 0)
    c("shelf_steel", 534, 398, 0)
    for y in (314, 344, 384, 414):
        for zz, n in ((8, "part_psu_stack"), (32, "part_hdd_stack"), (56, "part_gpu"), (80, "carton_open")):
            model(m, n, 534, y, z + zz, 0)
    for y in (300, 480):
        poster(m, 1048, y, z + EYE - 36, 180)
        poster(m, 872, y, z + EYE - 36, 180)
    # south-west: lockers beside the command post, cartons in the store
    for y in (755, 805, 855):                     # the opened command post reaches to 727
        put(m, "locker", 41, y, z, 0)
    c("carton_stack", 480, 300, 180)
    c("carton_stack", 480, 340, 200 - 20)
    c("crate_transport", 470, 420, 0)
    # corridors left and right of the main entrance: a gallery of the maps the community plays (free walls: 88 wide, 56 deep)
    for x, yaw, ys in ((904, 0, (1440, 1660, 1880)), (1048, 180, (1390,)), (744, 0, (1320, 1480, 1660)),
                       (888, 0, (100, 250, 400, 550)), (728, 0, (220, 420, 620))):
        for y in ys:
            poster(m, x, y, z + EYE - 36, yaw)
    if EMPTY_ROOMS:
        empty_rooms(m, c)


def empty_rooms(m, c):
    """Draft for the rooms that are still bare: reception, rear hall, middle corridors, landing on +1, ring on +2, ready room on -2."""
    z = Z[0]
    # reception in front of the mantrap, seen from the entrance
    put(m, "desk", 1128, 1052, z, 0)
    put(m, "crt_monitor", 1132, 1036, z + 30, 180)
    model(m, "chair_office", 1096, 1056, z, 10)
    model(m, "plant", 1350, 895, z, 40)
    model(m, "plant", 1350, 1210, z, 200)
    # rear hall: waiting area
    put(m, "sofa", 540, 894, z, 90)
    put(m, "vending_coffee", 600, 1213, z, 270)
    model(m, "plant", 610, 900, z, 0)
    model(m, "bin", 566, 1216, z, 0)
    model(m, "fire_panel", 639, 940, z + 48, 180)
    for y in (936, 1172):
        poster(m, 655, y, z + EYE - 36, 0)
    # middle corridors: things on their way to the workshop
    c("shelf_steel", 755, 1480, 0)
    c("shelf_steel", 755, 1548, 0)
    c("tool_cart", 762, 1660, 0)
    c("crate_transport", 910, 330, 0)
    c("crate_transport", 910, 400, 0)
    c("shelf_blue", 903, 500, 0)
    c("shelf_steel", 859, 400, 180)
    for zz, n in ((8, "carton_open"), (32, "part_psu_stack"), (56, "part_hdd_stack"), (80, "carton_open")):
        for x, y in ((754, 1464), (754, 1496), (754, 1536), (858, 388), (858, 416)):
            model(m, n, x, y, z + zz, 0 if x < 800 else 180)
    for zz in (8, 34, 60):
        for dy in (-28, 4, 32):
            model(m, "carton_open", 904, 500 + dy, z + zz, dy)

    # +1: seats at the window of the landing
    z = Z[1]
    put(m, "sofa", 1357, 1180, z, 180)
    model(m, "plant", 1350, 893, z, 0)
    model(m, "bin", 1366, 1124, z, 0)

    # +2: quarters of the guards around the Hall of Fame; the spawn points and both guns stay clear
    z = Z[2]
    for i in range(6):
        put(m, "locker", 360 + 50 * i, 2006, z, 270)
    meeting(m, 520, 1780, z, 90, "chair_simple")
    put(m, "sofa", 1000, 1997, z, 270)
    put(m, "sofa", 1090, 1997, z, 270)
    model(m, "plant", 1160, 1990, z, 0)
    put(m, "coffee_station", 930, 2002, z, 270)
    for y in (1920, 1986):
        c2 = lambda n, x, yy, yaw, dz=0: cover(m, n, L.BX + x, L.BY + yy, z + dz, yaw)
        c2("crate_transport", 1346, y, 0)
    c2("crate_transport", 1346, 1953, 0, 44)
    c2("crate_transport", 1346, 480, 0)
    c2("carton_stack", 1350, 530, 180)
    put(m, "sofa", 51, 900, z, 0)
    put(m, "sofa", 51, 1190, z, 0)
    put(m, "coffee_station", 46, 1045, z, 0)
    model(m, "plant", 56, 980, z, 0)
    model(m, "plant", 56, 1110, z, 90)
    for i, y in enumerate((760, 880, 1220, 1340)):
        poster(m, 493, y, z + EYE - 36, 180)
    for x in (560, 650, 740, 830):
        workplace(m, x, 51, z, 90)
    meeting(m, 720, 300, z, 90, "chair_office")
    put(m, "shelf_binders", 920, 41, z, 90)
    put(m, "shelf_binders", 970, 41, z, 90)
    put(m, "sofa", 1357, 1260, z, 180)
    put(m, "sofa", 1357, 1350, z, 180)
    put(m, "vending_snack", 1358, 640, z, 180)
    put(m, "vending_cola", 1358, 690, z, 180)
    model(m, "plant", 1350, 1430, z, 0)

    # -2: ready room of the defenders
    z = Z[-2]
    for y in (600, 650, 700):
        put(m, "locker", 489, y, z, 0)
    meeting(m, 600, 890, z, 90, "chair_simple")
    put(m, "sofa", 900, 957, z, 270)
    put(m, "coffee_station", 980, 962, z, 270)
    model(m, "plant", 836, 955, z, 0)
    for x in (830, 900):
        c2 = lambda n, xx, yy, yaw, dz=0: cover(m, n, L.BX + xx, L.BY + yy, z + dz, yaw)
        c2("crate_transport", x, 366, 90)
    c2("crate_transport", 865, 366, 90, 44)
