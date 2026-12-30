"""Data centre equipment: cable trays, smoke detectors, CO2 extinguishing system, battery room of the UPS."""
import building
import layout as L
import lighting
import md3  # noqa: F401
import props
from layout import Z
from mapfmt import box, prism
from mats import METAL, METAL_L, T
from racks import CRAC

REL = "models/mapobjects/wf_falkenstein/"
RED = T("metal_red_dark", 0.25)
DIRS = {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}
props.COVER.update({
    "co2_battery": (17, 62, 86), "co2_tank": (40, 40, 171), "crac_unit": (18, 36, 84), "ups_cabinet": (17, 28, 84), "battery_rack_tall": (20, 48, 86),
    "battery_rack_low": (22, 48, 54), "transformer": (30, 45, 62), "fiber_cabinet": (11, 26, 56), "battery_breaker": (10, 24, 92)})

# Power: battery racks -> breaker -> tray -> UPS cabinets -> riser -> power distribution on -1.
# Centre lines of the trays below the ceiling, building coordinates; per leg the side of the racks
# that the cables drop to (0 = none). The trays run beside the lamps in the middle of the aisle.
TRAYS = [
    (-1, [(202, 1244), (202, 1910), (774, 1910), (774, 834), (114, 834), (114, 570), (942, 570), (942, 1566), (1246, 1566)],
     [(-1, 0), (0, 1), (1, 0), (0, -1), (-1, 0), (0, -1), (1, 0), (0, 0)]),
    (-1, [(1162, 1478), (1162, 394), (270, 394), (270, 122), (712, 122), (712, 350)], [(-1, 0), (0, -1), (1, 0), (0, -1), (0, 0)]),
    (-1, [(1358, 700), (1358, 1590)], [(0, 0)]),
    (-2, [(218, 976), (218, 60), (712, 60), (712, 214)], [(0, 0), (0, 0), (0, 0)]),
    (-2, [(202, 786), (32, 786)], [(0, 0)]), (-2, [(234, 786), (464, 786)], [(0, 0)]),       # from wall to wall across the battery rows
]
# Cables from a tray down to a piece of equipment: (level, x, y on the centre line of the tray, side, distance, height).
# The bundles to the racks of -1 are found automatically.
RUNS = [(-2, x, 786, (0, -1), 23, h) for x, h in ((54, 87), (164, 56), (332, 56), (442, 87))] + \
       [(-2, 214, 960, (0, 1), 0, 76), (-2, 218, 958, (1, 0), 48, 84)] + [(-2, x, 56, (1, 0), 0, 84) for x in (240, 298, 356, 414)]
# Fire suppression: CO2 bottles in the plant room, one pipe network to all nozzles below the
# ceiling (on the other side of the lamps). Per line the distance between two nozzles.
PIPES = [
    (-2, [(51, 170), (51, 628), (332, 628), (332, 930)], 150, 2), (-2, [(164, 628), (164, 930)], 150, 0),
    (-1, [(176, 456), (1224, 456), (1224, 1506), (1000, 1506), (1000, 1860)], 256, 0),
    (-1, [(640, 456), (640, 626), (176, 626), (176, 894), (712, 894), (712, 1846), (312, 1846), (312, 1270)], 256, 1),
]


def model(m, name, x, y, z, yaw=0, **k):
    if name == "plant":
        m.add(props.lb(round(x) - 8, round(y) - 8, z, round(x) + 8, round(y) + 8, z + 48, props.CLIP, True))
    m.ent("misc_model", origin=(round(L.BX + x), round(L.BY + y), round(z)), angle=yaw % 360, model=f"{REL}{name}.md3", _cs=0, **k)


def run(m, lv, x, y, side, dist, height):
    model(m, f"cable_run_{dist}_{height}", x, y, Z[lv] + L.CLEAR, DIRS[side])


def tray(m, lv, pts, sides, racks, count):
    zc = Z[lv] + L.CLEAR
    n = len(pts) - 1
    dirs = [((q[0] > p[0]) - (q[0] < p[0]), (q[1] > p[1]) - (q[1] < p[1])) for p, q in zip(pts, pts[1:])]
    for i, (p, q, d) in enumerate(zip(pts, pts[1:], dirs)):
        a, b = (16 if i else 0), (16 if i < n - 1 else 0)
        length = abs(q[0] - p[0]) + abs(q[1] - p[1]) - a - b
        k = max(1, round(length / 128))
        side = sides[i]
        for j in range(k):
            s = a + length * (j + 0.5) / k
            model(m, "cable_tray", p[0] + d[0] * s, p[1] + d[1] * s, zc, 0 if d[0] == 0 else 90, modelscale_vec=f"1 {length / k / 128:.4f} 1")
        if side != (0, 0):
            # every fourth rack below the leg gets its cables, always in the middle of the rack
            at = []
            for x, y in racks:
                along, off = (x - p[0]) * d[0] + (y - p[1]) * d[1], (x - p[0]) * side[0] + (y - p[1]) * side[1]
                if a + 14 < along < a + length - 14 and 24 <= off <= 28:
                    at.append(along)
            for s in sorted(at)[1::4]:
                run(m, lv, p[0] + d[0] * s, p[1] + d[1] * s, side, 23, 88)
                count[0] += 1
        if i < n - 1:
            e = dirs[i + 1]
            want = {(-d[0], -d[1]), e}
            for yaw, rot in ((0, lambda x, y: (x, y)), (90, lambda x, y: (-y, x)), (180, lambda x, y: (-x, -y)), (270, lambda x, y: (y, -x))):
                if {rot(0, -1), rot(1, 0)} == want:
                    model(m, "cable_tray_corner", *q, zc, yaw)


def pipe(m, lv, pts, gap, skip):
    """Red pipe below the ceiling; the first legs may stay without nozzles."""
    zc = Z[lv] + L.CLEAR
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        x0, x1, y0, y1 = min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])
        along_x = x1 - x0 > y1 - y0
        # every second leg is one unit lower, so that no faces share a plane at the corners
        o = i % 2
        m.add(props.lb(x0 - 2 - o, y0 - 2, zc - 8 - o, x1 + 2 + o, y1 + 2, zc - 4 - o, RED, True) if along_x
              else props.lb(x0 - 2, y0 - 2 - o, zc - 8 - o, x1 + 2, y1 + 2 + o, zc - 4 - o, RED, True))
        length = (x1 - x0) + (y1 - y0)
        k = int(length // gap)
        if i < skip:
            continue
        for j in range(k):
            s = length * (j + 0.5) / k
            model(m, "co2_nozzle", p[0] + (q[0] > p[0]) * s - (q[0] < p[0]) * s, p[1] + (q[1] > p[1]) * s - (q[1] < p[1]) * s, zc, 90 if along_x else 0)


def battery_room(m):
    z = Z[-2]
    c = lambda name, x, y, yaw: props.cover(m, name, L.BX + x, L.BY + y, z, yaw)
    for y in (690, 786, 882):
        c("battery_rack_tall", 54, y, 0)
        c("battery_rack_tall", 442, y, 180)
    for y in (716, 812, 908):
        c("battery_rack_low", 164, y, 0)
        c("battery_rack_low", 332, y, 180)
    c("battery_breaker", 212, 960, 270)
    c("ups_cabinet", 266, 958, 270)
    model(m, "eye_wash", 336, 576, z + 40, 90)
    model(m, "co2_warning", 248, 576, z + 118, 90)


def plant_room(m):
    z = Z[-2]
    c = lambda name, x, y, yaw: props.cover(m, name, L.BX + x, L.BY + y, z, yaw)
    c("co2_battery", 51, 230, 0)
    c("co2_battery", 51, 366, 0)
    for x in (240, 298, 356, 414):
        c("ups_cabinet", x, 50, 90)
    c("crac_unit", 445, 380, 180)
    # manifold of the bottles up to the pipe below the ceiling
    top = z + L.CLEAR
    pole = lambda r, z0, z1, t: prism([(L.BX + 51 + a, L.BY + 298 + b) for a, b in ((-r, -1), (-1, -r), (1, -r), (r, -1), (r, 1), (1, r), (-1, r), (-r, 1))], z0, z1, t, True)
    m.add(pole(2, z + 80, top - 5, RED), pole(4, z + 80, z + 84, METAL), pole(5, top - 2, top, METAL_L))
    # riser of the tray into the floor of the power distribution above
    m.add(props.lb(696, 200, z + 150, 728, 214, z + L.CLEAR, METAL, True), props.lb(694, 200, z + L.CLEAR - 4, 730, 216, z + L.CLEAR, METAL_L, True))
    model(m, "fire_panel", 130, 560, z + 44, 270)
    model(m, "ups_entry", 248, 560, z + 118, 270)


def build(m, terrain):
    racks = []
    for e in m.ents:
        if "rack_slim_" in e.keys.get("model", ""):
            x, y, _ = map(float, e.keys["origin"].split())
            racks.append((x - L.BX, y - L.BY))
    count = [0]
    for t in TRAYS:
        tray(m, *t, racks if t[0] == -1 else [], count)
    for r in RUNS:
        run(m, *r)
    print(count[0], "cable bundles to racks")
    battery_room(m)
    plant_room(m)
    for sign, inside, x, y, h, yaw in (("co2_entry", "vault_exit", 1088, 1592, 187, 270), ("power_entry", "hall_exit", 712, 208, 116, 270)):    # the first one above the lock board of the vault
        model(m, sign, x, y, Z[-1] + h, yaw)              # outside: what is behind the door; inside: this room or the way out
        model(m, inside, x, y + building.RACK_D, Z[-1] + 124, 90)
    props.cover(m, "crac_unit", L.BX + CRAC[0], L.BY + CRAC[1], Z[-1], 270)     # cools the first cold aisle, flush with the racks
    # outside: low pressure tank with its pipe through the wall of the plant room, transformer by the generator, fibre by the wall
    props.cover(m, "co2_tank", L.BX - 62, L.BY + 230, 0, 180)
    m.add(props.lb(-64, 214, 20, -60, 232, 24, RED, True), props.lb(-64, 228, 24, -60, 232, 34, RED, True), props.lb(-60, 214, 20, 0, 218, 24, RED, True))
    m.add(props.lb(-60, 182, 0, -41, 190, 179, "common/ladder", True))         # the ladder of the tank can be climbed
    m.add(props.lb(690, 204, Z[-1] + L.CLEAR - 32, 734, 208, Z[-1] + L.CLEAR - 4, METAL_L, True))     # collar where the tray enters the power room
    props.cover(m, "transformer", -1420, 790, 0, 180)
    m.ent("misc_model", origin=(-1420, 790, 0), angle=180, model="models/mapobjects/wf_falkenstein/transformer_lines.md3")     # three phases into the wall
    props.cover(m, "fiber_cabinet", -260, L.BY + L.BL + 13, 0, 90)
    # a smoke detector beside every second lamp inside the building
    n, done = 0, []
    for i, (x, y, zc) in enumerate(lighting.LAMPS):
        bx, by = x - L.BX, y - L.BY
        if i % 2 or not (32 < bx < 1376 and 32 < by < 2016) or zc > Z[2] + L.CLEAR or (zc - Z[0]) % 216 != L.CLEAR:
            continue
        if any(q == zc and abs(a - bx) < 300 and abs(b - by) < 200 for a, b, q in done):       # one is enough for a small room
            continue
        done.append((bx, by, zc))
        s = -60 if (round(bx) + 60, round(by)) == (696, 108) or (round(bx) + 60, round(by)) == (700, 264) else 64 if zc >= Z[0] + L.CLEAR else 60     # in the middle of the next panel; there is a cable tray on the other side
        at = (bx + s, by) if lighting.ALONG[i] == "x" else (bx, by + s)
        if (round(bx), round(by)) == (72, 1084):                                     # lower landing of the stairs to -1: beside the lamp, away from the edge of the opening
            at = (bx + 60, by)
        model(m, "smoke_detector", *at, zc)
        n += 1
    print(n, "smoke detectors")
