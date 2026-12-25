"""Rectangle helpers and the wall / slab / stair builders."""
from mapfmt import CAULK, Tex, as_tex, box, prism


def subtract(rect, holes):
    """rect and holes are (u0, v0, u1, v1); returns disjoint rects."""
    out = [rect]
    for h in holes:
        nxt = []
        for r in out:
            u0, v0, u1, v1 = r
            a0, b0, a1, b1 = max(u0, h[0]), max(v0, h[1]), min(u1, h[2]), min(v1, h[3])
            if a0 >= a1 or b0 >= b1:
                nxt.append(r)
                continue
            for q in ((u0, v0, a0, v1), (a1, v0, u1, v1), (a0, v0, a1, b0), (a0, b1, a1, v1)):
                if q[0] < q[2] and q[1] < q[3]:
                    nxt.append(q)
        out = nxt
    return out


def slab(x0, y0, x1, y1, z0, z1, tex, holes=(), detail=False):
    return [box(a, b, z0, c, d, z1, tex, detail) for a, b, c, d in subtract((x0, y0, x1, y1), holes)]


def wall(axis, at, thick, u0, u1, z0, z1, tex, openings=(), detail=False):
    """Wall running along 'x' or 'y'. openings: (ua, ub, za, zb)."""
    out = []
    for a, b, c, d in subtract((u0, z0, u1, z1), [(o[0], o[2], o[1], o[3]) for o in openings]):
        if axis == "x":
            out.append(box(a, at, b, c, at + thick, d, tex, detail))
        else:
            out.append(box(at, a, b, at + thick, c, d, tex, detail))
    return out


def flight(x_low, x_high, y0, y1, z_low, n, tex, side, rise=12, thick=24, solid_to=None):
    """Straight flight along x that climbs from x_low towards x_high."""
    out = []
    run = (x_high - x_low) // n
    for i in range(n):
        a = x_low + i * run
        zt = z_low + (i + 1) * rise
        zb = solid_to if solid_to is not None else zt - thick
        out.append(box(a, y0, zb, a + run, y1, zt, {"t": tex, "*": side, "b": side}, True))
    return out


def offset(items, dx, dy, dz=0):
    from mapfmt import Brush, Patch
    out = []
    for b in items:
        if isinstance(b, (list, tuple)):
            out.append(offset(b, dx, dy, dz))
        elif isinstance(b, Patch):
            out.append(Patch([[(p[0] + dx, p[1] + dy, p[2] + dz, p[3], p[4]) for p in r] for r in b.grid], b.tex))
        else:
            out.append(Brush([(n, [(v[0] + dx, v[1] + dy, v[2] + dz) for v in loop], t) for n, loop, t in b.faces], b.detail))
    return out
