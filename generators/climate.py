"""Air conditioning of the offices (indoor unit, pipe duct, outdoor unit on the same wall) and solar panels on the roof."""
import layout as L
import lighting
import props
from dctech import model
from layout import Z
from mats import METAL_L

props.COVER["solar_row"] = (28, 72, 28)
# (level, inner wall face, position along the wall, direction into the room): control room, canteen, break room, office, command post
SPLITS = [(1, "e", 1570), (1, "e", 1164), (1, "e", 560), (1, "s", 980), (1, "s", 640), (0, "w", 650)]
SOLAR = [(420 + 150 * i, y) for y in (116, 206) for i in range(3)]


def split(m, lv, wall, u):
    z = Z[lv]
    inner, outer, yaw = {"e": ((L.BW - 32, u), (L.BW, u), 180), "w": ((32, u), (0, u), 0), "s": ((u, 32), (u, 0), 90)}[wall]
    model(m, "ac_indoor", *inner, z + 164, yaw)
    dx, dy = {"e": (0, 1), "w": (0, -1), "s": (1, 0)}[wall]              # the pipes leave the unit on its right
    props.machine(m, "ac_outdoor", L.BX + outer[0], L.BY + outer[1], z + 76, yaw + 180)
    # one duct from the outdoor unit up to the wall opening behind the indoor unit
    model(m, "ac_duct", outer[0] + dx * 18, outer[1] + dy * 18, z + 70, yaw + 180, modelscale_vec=f"1 1 {96 / 64}")


def build(m, terrain):
    for s in SPLITS:
        split(m, *s)
    z = Z[3]
    for x, y in SOLAR:
        props.cover(m, "solar_row", L.BX + x, L.BY + y, z, 270)
    model(m, "solar_inverter", 330, 32, z + 22, 90)
    # variable refrigerant units in groups of three; the pipes collect along the row and go down through a roof box
    for x, y0, yaw, side in ((1180, 1440, 0, -1), (300, 1480, 180, 1)):
        for i in range(3):
            props.machine(m, "roof_ac", L.BX + x, L.BY + y0 + 58 * i, z, yaw)
        px = x + side * 24
        for i in range(3):
            model(m, "roof_ac_pipes", px, y0 + 4 + 64 * i, z, 0)
        m.add(props.lb(px - 12, y0 + 164, z, px + 12, y0 + 192, z + 26, METAL_L, True))
    # ceiling cassettes of the same system in the cold aisles of the server halls, between the lamps; the offices have split units
    n = 0
    for a, b, c, d, _ in (q for q in lighting.AISLES if q[4] == "light_cold"):
        x_long = c - a > d - b
        row = sorted({(x - L.BX, y - L.BY) for x, y, zc in lighting.LAMPS if zc == Z[-1] + L.CLEAR and a < x - L.BX < c and b < y - L.BY < d},
                     key=lambda q: q if x_long else q[::-1])
        for (x0, y0), (x1, y1) in list(zip(row, row[1:]))[::2]:
            model(m, "ac_cassette", (x0 + x1) / 2, (y0 + y1) / 2, Z[-1] + L.CLEAR, 0 if x_long else 90)
            n += 1
    print(n, "ceiling cassettes")
