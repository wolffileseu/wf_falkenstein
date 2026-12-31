"""The open floor of +2: ventilation duct around the Hall of Fame, pipes along the outer wall, transport crates in the dead corners."""
import layout as L
import props
from building import HOF2
from mapfmt import box
from mats import METAL, METAL_L

H, D = 22, 30                              # height and depth of the duct
#         local x, y, heading; clear of the spawns, the ladder and the ways
CRATES = [("crate_transport", 1350, 1700, 180), ("crate_transport", 1350, 1610, 180), ("cable_drum", 1346, 360, 90), ("crate_transport", 1350, 270, 180), ("crate_wf", 1120, 60, 90), ("crate_wf", 1066, 60, 0)]


def build(m, terrain):
    z, top = L.Z[2], L.Z[2] + L.CLEAR
    lb = lambda a, b, c, d, e, f, t: m.add(box(L.BX + a, L.BY + b, c, L.BX + d, L.BY + e, f, t, True))
    a, b, c, d = HOF2
    lo, hi = top - H - 4, top - 4
    # duct on all four sides, corners belong to the runs along x
    runs = [("x", a - D - 2, c + D + 2, b - D - 2, b - 2), ("x", a - D - 2, c + D + 2, d + 2, d + D + 2), ("y", b - 2, d + 2, a - D - 2, a - 2), ("y", b - 2, d + 2, c + 2, c + D + 2)]
    for axis, u0, u1, v0, v1 in runs:
        put = (lambda p, q, r, s, e, f, t: lb(p, r, e, q, s, f, t)) if axis == "x" else (lambda p, q, r, s, e, f, t: lb(r, p, e, s, q, f, t))
        put(u0, u1, v0, v1, lo, hi, METAL_L)
        n = max(2, round((u1 - u0) / 144))
        for i in range(1, n):
            u = round(u0 + (u1 - u0) * i / n)
            put(u - 2, u + 2, v0 - 2, v1 + 2, lo - 2, top, METAL)             # flange, holds the duct at the ceiling
            if i % 2:
                g = round(u + (u1 - u0) / n / 2)
                put(g - 20, g + 20, v0 + 7, v1 - 7, lo - 1, lo, METAL)         # outlet
    # two pipes below the ceiling of the east wall
    x = L.BW - 32
    for k, r in ((6, 5), (16, 4)):
        lb(x - k - r, 60, top - 24, x - k, L.BL - 60, top - 24 + r, METAL)
    for y in range(160, L.BL - 100, 256):
        lb(x - 22, y, top - 26, x, y + 4, top, METAL_L)
    for name, cx, cy, yaw in CRATES:
        x, y, (a, b, h) = L.BX + cx, L.BY + cy, props.COVER[name]
        a, b = (b, a) if yaw % 180 else (a, b)
        # fixed, not breakable as elsewhere: the game takes 256 moving parts at most, see farcull.py
        m.ent("misc_model", origin=(x, y, z), angle=yaw, model=f"{props.REL}{name}.md3")
        m.add(box(x - a, y - b, z, x + a, y + b, z + h, props.SOLID, True))
