"""Spare parts store on -2: shelves filled with server parts, workbench, transport crates."""
import random
import struct

import layout as L
import props
from dctech import REL, model
from layout import Z
from mapfmt import ROOT

props.COVER.update({"shelf_steel": (12, 32, 80), "shelf_blue": (14, 48, 84), "workbench": (18, 60, 38), "crate_transport": (20, 32, 44), "carton_stack": (11, 14, 34),
                    "work_stool": (8, 8, 28)})
props.BREAKABLE["crate_transport"] = ("wood", 80, 0)
WALL = 32                      # south wall of the store
STEEL, BLUE = (8, 32, 56, 80), (8, 34, 60, 84)
# what lies on the boards from below to the top, repeated until the board is full
STOCK = {
    "drives": (BLUE, 96, [["part_psu_stack", "carton_open"], ["part_ssd_tray"], ["part_hdd_stack", "part_hdd", "part_hdd_stack"], ["carton_stack", "carton_open"]]),
    "cards": (BLUE, 96, [["carton_open", "part_psu_stack"], ["part_gpu_pair", "part_gpu"], ["part_mainboard", "part_gpu"], ["carton_open", "carton_stack"]]),
    "memory": (STEEL, 64, [["part_psu_stack"], ["part_ram_tray", "part_ssd_tray"], ["part_cpu_tray", "part_ram_tray", "part_cpu_tray"], ["carton_open"]]),
    "power": (BLUE, 96, [["carton_open"], ["part_psu_stack", "part_psu"], ["part_psu", "part_ram_tray", "part_psu"], ["carton_open", "part_gpu_pair"]]),
}


def size(name):
    """Width along y of a model."""
    d = (ROOT / "src" / REL / f"{name}.md3").read_bytes()
    lo_hi = struct.unpack_from("<6f", d, struct.unpack_from("<i", d, 92)[0])
    return lo_hi[4] - lo_hi[1]


def shelf(m, kind, x, z, rng):
    boards, width, stock = STOCK[kind]
    depth = 28 if boards is BLUE else 24
    y = WALL + depth // 2 + 1
    props.cover(m, "shelf_blue" if boards is BLUE else "shelf_steel", L.BX + x, L.BY + y, z, 90)
    for zb, names in zip(boards, stock):
        u, i, row = 0, 0, []
        while u + (w := size(names[i % len(names)])) <= width - 8:
            row.append((names[i % len(names)], u + w / 2))
            u += w + rng.choice((2, 3, 5))
            i += 1
        off = x - (u - 3) / 2
        for n, c in row:
            model(m, n, off + c, y + rng.choice((-1, 0, 1)), z + zb, 90 + rng.choice((-4, 0, 3)))


def build(m, terrain):
    rng = random.Random(1993)
    z = Z[-2]
    for kind, x in (("drives", 532), ("cards", 630), ("memory", 712), ("power", 1020)):
        shelf(m, kind, x, z, rng)
    # workbench opposite the door: a server is being repaired
    bx, y = 860, WALL + 19
    props.cover(m, "workbench", L.BX + bx, L.BY + y, z, 90)
    top = z + 36
    for n, dx, dy, yaw in (("part_chassis", -6, 3, 90), ("part_cpu", 20, 12, 70), ("part_ram", 24, 6, 110), ("part_ram", 27, 9, 95), ("part_hdd", -30, 12, 100), ("part_ssd", -42, 11, 60),
                           ("multimeter", 33, 12, 80), ("bench_lamp", 38, -8, 90)):
        model(m, n, bx + dx, y + dy, top, yaw)
    props.cover(m, "work_stool", L.BX + bx - 8, L.BY + 88, z, 0)
    # north wall: small parts, patch cables, sign over the door inside
    model(m, "parts_bins", 640, 184, z + 44, 270)
    model(m, "cable_hooks", 720, 184, z + 52, 270)
    model(m, "cable_hooks", 910, 184, z + 52, 270)
    model(m, "sign_spares", 808, 200, z + 116, 90)               # corridor side, above the door
    # delivery at both ends of the room
    for x, yy, zz, yaw in ((502, 146, 0, 0), (502, 146, 44, 0), (1082, 146, 0, 0), (1082, 80, 0, 0), (1082, 146, 44, 0)):
        props.cover(m, "crate_transport", L.BX + x, L.BY + yy, z + zz, yaw)
    props.cover(m, "carton_stack", L.BX + 960, L.BY + 170, z, 270)
    model(m, "part_chassis_empty", 1000, 160, z, 270)
    model(m, "part_mainboard_stand", 936, WALL + 16, z, 90)
