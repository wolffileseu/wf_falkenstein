"""Gallery of the ET mods in the long room "Hall of Fame" on -1 (wish of the author)."""
from building import HOF1, RACK_D
from gameplay import at, lb
from layout import Z
from mats import *
from pictures import MODS
from props import EYE

S = 32                                    # half the size of a sign
BIG = 48                                  # the mod of the author, at the head of the room


def sign(m, x, y, side, name, S=S):
    """Plate on a wall; side = compass direction it faces, (x, y) = middle on the wall surface."""
    z = Z[-1] + EYE - S
    dx, dy = {"e": (1, 0), "w": (-1, 0), "n": (0, 1), "s": (0, -1)}[side]
    a = lb(min(x, x + 3 * dx) - S * abs(dy), min(y, y + 3 * dy) - S * abs(dx), z, max(x, x + 3 * dx) + S * abs(dy), max(y, y + 3 * dy) + S * abs(dx), z + 2 * S,
           {side: T(f"mod_{name}", fit=(1, 1)), "*": METAL}, True)
    m.add(a)
    m.ent("light", origin=at(x + 44 * dx, y + 44 * dy, z + 2 * S + 26), light=70, spawnflags=3, _color="1 0.95 0.86")


def build(m, terrain):
    x0, y0, x1, y1 = HOF1
    x0, x1, y0, y1 = x0 + 16, x1 - RACK_D, y0 + 16, y1 - 16
    n = iter(MODS)
    sign(m, (x0 + x1) / 2, y1, "s", next(n), BIG)                    # opposite the long way through the room
    for k in range(4):
        sign(m, x1, y0 + 44 + 78 * k, "w", next(n))
    for k in range(6):
        sign(m, x0, y0 + 36 + 72 * k, "e", next(n))
    sign(m, (x0 + x1) / 2, y0, "n", next(n))
