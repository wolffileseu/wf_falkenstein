"""Security Center on -2, the first spawn of the Axis: office in the corner of the camera monitor, armoury, evidence room,
custody cell with the booking desk, lockers. Building coordinates.

The weapons are the original models of the game. The map only names their paths in pak0.pk3 (misc_gamemodel without a
targetname: drawn by the client, no entity slot), nothing of them is copied into the pk3 or into this repository."""
import guardroom_tex as G
import layout as L
from dctech import model
from eggs import light
from gameplay import at, lb
from layout import Z
from mats import *
from props import CLIP, SOLID, cover, meeting, put, workplace

F = Z[-2]
N, S0 = 976, 344                                       # inner faces of the north and south wall
FRONT = 760                                            # mesh in front of armoury and evidence room
MESH = T("fence", 0.25)
M, W = "models/multiplayer/", "models/weapons2/"
# model, middle of its box along x and z, how far it reaches back (+y); measured in the files of the game
WEAPONS = {
    "K43": (M + "kar98/kar98_3rd.md3", 12, -1, 1), "M1 GARAND": (M + "m1_garand/m1_garand_3rd.md3", 13, 0, 1), "FG42": (W + "fg42/fg42.md3", 8, 1, 3),
    "MG42": (M + "mg42/mg42_3rd.md3", 10, 0, 11), "THOMPSON": (W + "thompson/thompson.mdc", 2, 0, 1), "MP40": (W + "mp40/mp40.mdc", 10, 0, 1),
    "STEN": (W + "sten/sten.mdc", 4, -1, 8), "PANZERFAUST": (W + "panzerfaust/pf.mdc", 9, 2, 3), "COLT": (W + "colt/ss_colt.mdc", 3, 0, 1),
    "LUGER": (W + "luger/ss_luger.mdc", 3, 0, 1), "KNIFE": (M + "knife/knife.mdc", 1, -1, 2), "FLAMETHROWER": (W + "flamethrower/pu_flamethrower.mdc", 0, 3, 4),
    "STICK GRENADE": (W + "grenade/ss_grenade.mdc", 0, 0, 2), "FRAG GRENADE": (W + "grenade/ss_pineapple.mdc", 0, 0, 2), "SMOKE": (M + "smokegrenade/smokegrenade.md3", 0, -3, 4),
    "DYNAMITE": (M + "dynamite/dynamite_3rd.md3", 0, -4, 6), "LANDMINE": (M + "landmine/landmine.md3", 7, -3, 4), "SYRINGE": (M + "syringe/syringe.md3", 3, -2, 2),
    "PLIERS": (M + "pliers/pliers.md3", 0, 1, 1), "BINOCULARS": (M + "binocs/binocs.md3", 2, -4, 6)}


def original(m, path, x, y, z, yaw=0):
    m.ent("misc_gamemodel", origin=at(x, y, z), angle=yaw, model=path, _cs=0)


def mesh(m, x0, x1, y, h=128):
    """Cage front along x with posts and a rail."""
    m.add(lb(x0, y, F, x1, y + 1, F + h, {"n": MESH, "s": MESH, "*": "common/nodraw"}, True), lb(x0, y - 1, F + h, x1, y + 2, F + h + 4, METAL, True), lb(x0, y - 1, F, x1, y + 2, F + 4, METAL, True))
    for x in sorted({x0, x1 - 4, *range(x0 + 64, x1 - 40, 64)}):
        m.add(lb(x, y - 2, F, x + 4, y + 3, F + h + 4, METAL, True))
    m.add(lb(x0, y, F + h, x1, y + 1, F + L.CLEAR, CLIP, True))


def board(m, name, x0, y0, z0, x1, y1, z1, side):
    m.add(lb(x0, y0, F + z0, x1, y1, F + z1, {side: T(name, fit=(1, 1)), "*": METAL}, True))


def armoury(m):
    mesh(m, 752, 880, FRONT)
    mesh(m, 984, 1120, FRONT)
    m.add(lb(880, FRONT - 1, F + 128, 984, FRONT + 2, F + 132, METAL, True))
    board(m, "sign_armoury", 884, FRONT - 3, 132, 980, FRONT + 1, 156, "s")
    x0, z0 = 760, 64
    m.add(lb(x0 - 4, N - 4, F + z0 - 4, x0 + G.BOARD_W + 4, N, F + z0 + G.BOARD_H + 4, METAL, True))
    board(m, "weapon_board", x0, N - 6, z0, x0 + G.BOARD_W, N - 4, z0 + G.BOARD_H, "s")
    for name, x, z in G.slots():
        path, mx, mz, back = WEAPONS[name]
        original(m, path, x0 + x - mx, N - 7 - back, F + z0 + z - mz)
        w = 9 if z > 50 else 3
        for s in (-1, 1):                                  # hooks
            m.add(lb(round(x0 + x + s * w) - 1, N - 10, F + z0 + z - 4, round(x0 + x + s * w), N - 6, F + z0 + z - 3, METAL_L, True))
    # below: ammunition, mortar with its shells
    for x in (784, 832, 1060):
        cover(m, "crate_transport", L.BX + x, L.BY + N - 26, F, 90)
    for x, y, h, yaw in ((784, 946, 44, 80), (828, 950, 44, 100), (1056, 948, 44, 85), (876, 944, 1, 60), (900, 954, 1, 95)):
        original(m, M + "ammopack/ammopack_pickup.md3", x, y, F + h, yaw)
    original(m, M + "medpack/medpack_pickup.md3", 1080, 940, F + 44, 100)
    original(m, M + "mortar/mortar_3rd.md3", 970, 930, F + 30, 270)
    for x in (840, 1030):
        light(m, x, 900, F + 150, 210, "1 0.94 0.82")


def evidence(m):
    mesh(m, 480, 736, FRONT)
    board(m, "sign_evidence", 562, FRONT - 3, 132, 658, FRONT + 1, 156, "s")
    board(m, "sign_evidence", 752, 838, 118, 754, 902, 134, "e")
    for x in (522, 594, 666):
        cover(m, "shelf_steel", L.BX + x, L.BY + N - 14, F, 270)
        for h in (8, 32, 56):
            model(m, "evidence_row", x, N - 14, F + h, 270)
    for y in (810, 882):
        cover(m, "shelf_steel", L.BX + 494, L.BY + y, F, 0)
    for y, h, n, yaw in ((810, 8, "part_psu_stack", 0), (790, 32, "part_gpu", 8), (826, 32, "part_hdd_stack", 355), (810, 56, "evidence_row", 0),
                         (882, 8, "evidence_row", 0), (866, 32, "carton_open", 5), (900, 32, "part_ram_tray", 0), (882, 56, "evidence_row", 0)):
        model(m, n, 494, y, F + h, yaw)
    put(m, "table_meeting", 610, 850, F, 0)
    model(m, "evidence_bags", 612, 846, F + 30, 0)
    model(m, "bench_lamp", 604, 898, F + 30, 300)
    model(m, "slr", 596, 874, F + 30, 340)
    model(m, "lost_radar", 606, 806, F + 30, 20)
    light(m, 608, 850, F + 150, 170, "1 0.95 0.86")


def custody(m):
    """Cell between the two doors to the corridor; closed for everybody."""
    x0, x1, y1, h = 768, 992, 472, 128
    for z in (0, 60, h):
        m.add(lb(x0, y1 - 3, F + z, x1, y1, F + z + 3, METAL, True), lb(x0, S0, F + z, x0 + 3, y1 - 3, F + z + 3, METAL, True), lb(x1 - 3, S0, F + z, x1, y1 - 3, F + z + 3, METAL, True))
    for za, zb in ((3, 60), (63, h)):
        for x in range(x0 + 8, x1 - 4, 9):
            m.add(lb(x, y1 - 2, F + za, x + 1, y1 - 1, F + zb, METAL_L, True))
        for y in range(S0 + 6, y1 - 4, 9):
            for x in (x0 + 1, x1 - 2):
                m.add(lb(x, y, F + za, x + 1, y + 1, F + zb, METAL_L, True))
    for x in (x0, x1 - 4, 856, 904):                       # corner posts, frame of the barred door
        m.add(lb(x, y1 - 4, F, x + 4, y1, F + h + 3, METAL, True))
    m.add(lb(892, y1 - 5, F + 48, 904, y1 + 1, F + 60, METAL_L, True))         # lock
    m.add(lb(x0, S0, F, x1, y1, F + L.CLEAR, CLIP, True))
    board(m, "sign_custody", 832, y1 - 4, 131, 928, y1 - 1, 155, "n")
    for n, x, yaw in (("prisoner_a", 816, 82), ("prisoner_c", 940, 100)):
        model(m, "chair_simple", x, 378, F, yaw)
        model(m, n, x, 378, F, yaw)
    light(m, 880, 424, F + 150, 170, "0.9 0.95 1")


def booking(m):
    """Desk where personal data are taken, height chart on the side of the stairs, camera."""
    workplace(m, 1206, 560, F, 180)
    model(m, "donut_box", 1206, 582, F + 30, 170)
    model(m, "chair_simple", 1256, 560, F, 180)
    model(m, "prisoner_b", 1256, 560, F, 180)
    m.add(lb(1242, 546, F, 1272, 574, F + 40, CLIP, True))
    # terminal beside the desk, screen towards the room
    m.add(lb(1194, 480, F, 1218, 516, F + 4, METAL, True), lb(1202, 486, F + 4, 1216, 510, F + 38, METAL_L, True), lb(1190, 480, F + 38, 1218, 516, F + 41, {"t": T("keyboard", fit=(1, 1)), "*": METAL}, True),
          lb(1204, 479, F + 41, 1212, 517, F + 81, METAL, True))
    board(m, "booking", 1203, 480, 43, 1204, 516, 79, "w")
    m.add(lb(1190, 479, F, 1218, 517, F + 81, CLIP, True))
    board(m, "height_chart", 1290, 612, 0, 1292, 676, 128, "w")
    model(m, "mugshot_camera", 1222, 644, F, 0)
    model(m, "slr", 1222, 644, F + 51, 0)
    m.add(lb(1212, 634, F, 1232, 654, F + 60, CLIP, True))
    light(m, 1250, 640, F + 120, 90, "1 0.96 0.9")
    light(m, 1180, 520, F + 120, 60, "0.7 0.85 1")


def office(m):
    # glazed front from the wall of the armoury to the back of the stairs, open doorway beside it
    x0, x1 = 1236, 1288
    m.add(lb(1292, 688, F, 1376, 712, F + L.CLEAR, CONC, True),                                              # closes the slot behind the stairs
          lb(1136, 704, F + 116, 1292, 712, F + L.CLEAR, CONC, True), lb(1136, 703, F + 112, 1292, 713, F + 116, METAL, True))
    for x in (1136, 1232, x1):
        m.add(lb(x, 703, F, x + 4, 713, F + 112, METAL, True))
    m.add(lb(x0, 704, F, x1, 712, F + 38, METAL_L, True), lb(x0, 702, F + 38, x1, 714, F + 41, METAL, True),       # parapet and sill
          lb(x0, 707, F + 41, x1, 709, F + 112, {"n": T(GLASS, 0.5), "s": T(GLASS, 0.5), "*": METAL}, True))
    board(m, "sign_office", 1140, 702, 120, 1236, 704, 144, "s")
    put(m, "desk", 1154, 892, F, 0)
    put(m, "crt_monitor", 1150, 912, F + 30, 0)
    model(m, "donut_box", 1156, 880, F + 30, 12)
    for x, yaw in ((1196, 96), (1318, 80)):
        model(m, "chair_office", x, 902, F, yaw)
    put(m, "coffee_station", 1363, 750, F, 180)
    light(m, 1240, 800, F + 150, 110, "1 0.95 0.86")


def lockers(m):
    for y in (614, 666, 718):
        put(m, "locker", 490, y, F, 0) if y == 666 else (model(m, "locker_open", 490, y, F, 0), m.add(lb(480, y - 24, F, 499, y + 24, F + 76, SOLID, True)))
    # seen by everybody who spawns
    for name, x in (("calendar_server", 536), ("calendar_beach", 584)):
        board(m, name, x - 14, S0, 38, x + 14, S0 + 1, 94, "n")
    light(m, 560, S0 + 60, F + 110, 70, "1 0.95 0.86")


def build(m, terrain):
    for f in (armoury, evidence, custody, booking, office, lockers):
        f(m)
