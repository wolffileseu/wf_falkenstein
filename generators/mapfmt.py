"""Writer for .map files (Valve 220 brush faces) plus geometry validation.

All coordinates are integers in world units: x = east, y = north, z = up.
"""
from __future__ import annotations

import itertools
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAULK = "common/caulk"
DETAIL = 134217728
EPS = 0.05

_tex_dirs = [ROOT / "src" / "textures", ROOT / "build" / "ref" / "textures"]
_tex_cache: dict[str, tuple[int, int]] = {}


def tex_size(name: str) -> tuple[int, int]:
    """Pixel size of a texture; q3map2 divides texture coordinates by it."""
    if name not in _tex_cache:
        size = (256, 256)
        for base in _tex_dirs:
            for ext in (".tga", ".jpg", ".png"):
                p = base / (name + ext)
                if p.exists():
                    from PIL import Image
                    with Image.open(p) as im:
                        size = im.size
                    break
            else:
                continue
            break
        _tex_cache[name] = size
    return _tex_cache[name]


class Tex:
    """Face material. scale = world units per texel; fit=(nu, nv) stretches the
    image to nu x nv repeats across the face."""

    __slots__ = ("name", "scale", "fit", "shift", "rot")

    def __init__(self, name, scale=0.5, fit=None, shift=(0, 0), rot=False):
        self.name = name
        self.scale = scale if isinstance(scale, tuple) else (scale, scale)
        self.fit = fit
        self.shift = shift
        self.rot = rot


def as_tex(t):
    return t if isinstance(t, Tex) else Tex(t)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def uv_axes(n):
    ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
    if az >= ax and az >= ay:
        return ((1, 0, 0), (0, -1, 0)) if n[2] > 0 else ((1, 0, 0), (0, 1, 0))
    if ax >= ay:
        return ((0, 1, 0) if n[0] > 0 else (0, -1, 0)), (0, 0, -1)
    return ((-1, 0, 0) if n[1] > 0 else (1, 0, 0)), (0, 0, -1)


class Brush:
    """Convex brush: list of (outward normal, ordered vertex loop, Tex)."""

    def __init__(self, faces, detail=False, note=""):
        self.faces = faces
        self.detail = detail
        self.note = note

    def verts(self):
        return {v for _, loop, _ in self.faces for v in loop}

    def bounds(self):
        vs = list(self.verts())
        return tuple(min(v[i] for v in vs) for i in range(3)), tuple(max(v[i] for v in vs) for i in range(3))

    def validate(self):
        vs = self.verts()
        if len(self.faces) < 4 or len(vs) < 4:
            return "too few faces/vertices"
        for v in vs:
            if any(c != int(c) for c in v):
                return f"off-grid vertex {v}"
            if any(abs(c) > 32000 for c in v):
                return f"vertex out of range {v}"
        for n, loop, _ in self.faces:
            ln = math.sqrt(dot(n, n))
            if ln == 0:
                return "degenerate face"
            for v in vs:
                d = dot(sub(v, loop[0]), n) / ln
                if d > EPS:
                    return f"not convex (or normal inwards), off by {d:.3f}"
            for v in loop:
                if abs(dot(sub(v, loop[0]), n) / ln) > EPS:
                    return "non-planar face"
        lo, hi = self.bounds()
        if any(hi[i] - lo[i] < 1 for i in range(3)):
            return "flat brush"
        # Every edge must be shared by exactly two faces, otherwise it is open.
        edges = {}
        for _, loop, _ in self.faces:
            for a, b in zip(loop, loop[1:] + loop[:1]):
                k = (a, b) if a < b else (b, a)
                edges[k] = edges.get(k, 0) + 1
        if any(c != 2 for c in edges.values()):
            return "open or non-manifold brush"
        return None

    def write(self):
        out = ["{"]
        flags = DETAIL if self.detail else 0
        for n, loop, t in self.faces:
            # Pick the widest triangle of the loop as plane points; q3map wants
            # them clockwise when seen from outside.
            a, b, c = loop[0], loop[len(loop) // 3], loop[(2 * len(loop)) // 3]
            if len(loop) == 4:
                a, b, c = loop[0], loop[1], loop[2]
            if dot(cross(sub(c, a), sub(b, a)), n) < 0:
                b, c = c, b
            u, v = uv_axes(n)
            if t.rot:
                u, v = v, tuple(-q for q in u)
            su, sv = t.scale
            hu, hv = t.shift
            if t.fit:
                w, h = tex_size(t.name)
                us = [dot(p, u) for p in loop]
                vv = [dot(p, v) for p in loop]
                su = (max(us) - min(us)) / (w * t.fit[0])
                sv = (max(vv) - min(vv)) / (h * t.fit[1])
                hu, hv = -min(us) / su + hu, -min(vv) / sv + hv       # shift picks a part of the picture
            pts = " ".join(f"( {int(p[0])} {int(p[1])} {int(p[2])} )" for p in (a, b, c))
            out.append(f"{pts} {t.name} [ {u[0]} {u[1]} {u[2]} {hu:.5g} ] [ {v[0]} {v[1]} {v[2]} {hv:.5g} ] 0 {su:.6g} {sv:.6g} {flags} 0 0")
        out.append("}")
        return "\n".join(out)


def _tx(tex, key):
    if isinstance(tex, dict):
        return as_tex(tex.get(key, tex.get("*", CAULK)))
    return as_tex(tex)


def box(x0, y0, z0, x1, y1, z1, tex=CAULK, detail=False):
    """Axis-aligned box. tex may be a dict with keys n s e w t b and '*'."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1,
                 {"t": _tx(tex, "t"), "b": _tx(tex, "b"), 0: _tx(tex, "s"), 1: _tx(tex, "e"),
                  2: _tx(tex, "n"), 3: _tx(tex, "w")}, detail)


def prism(poly, z0, z1, tex=CAULK, detail=False):
    """Vertical prism over a convex polygon given counter-clockwise from above.
    tex dict keys: t, b, edge index, '*'."""
    n = len(poly)
    faces = [((0, 0, 1), [(x, y, z1) for x, y in poly], _tx(tex, "t")),
             ((0, 0, -1), [(x, y, z0) for x, y in reversed(poly)], _tx(tex, "b"))]
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        faces.append(((by - ay, ax - bx, 0), [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], _tx(tex, i)))
    return Brush(faces, detail)


def terrain_prism(a, b, c, depth, top, detail=True):
    """Triangle a,b,c (counter-clockwise from above) extruded straight down."""
    lo = min(a[2], b[2], c[2]) - depth
    n = cross(sub(b, a), sub(c, a))
    d = [(p[0], p[1], lo) for p in (a, b, c)]
    ck = as_tex(CAULK)
    faces = [(n, [a, b, c], as_tex(top)), ((0, 0, -1), [d[2], d[1], d[0]], ck)]
    for (p, q, r, s) in ((a, b, d[1], d[0]), (b, c, d[2], d[1]), (c, a, d[0], d[2])):
        faces.append(((q[1] - p[1], p[0] - q[0], 0), [s, r, q, p], ck))
    return Brush(faces, detail)


def hull(points, tex=CAULK, detail=False):
    """Convex hull of a small point set. tex may be a callable(normal)->tex."""
    pts = sorted(set(points))
    faces = {}
    for a, b, c in itertools.combinations(pts, 3):
        n = cross(sub(b, a), sub(c, a))
        if n == (0, 0, 0):
            continue
        ds = [dot(sub(p, a), n) for p in pts]
        if max(ds) > 0 and min(ds) < 0:
            continue
        if max(ds) > 0:
            n, ds = tuple(-q for q in n), [-q for q in ds]
        on = tuple(p for p, d in zip(pts, ds) if d == 0)
        faces.setdefault(on, n)
    out = []
    for on, n in faces.items():
        ln = math.sqrt(dot(n, n)); nn = tuple(q / ln for q in n)
        cen = tuple(sum(p[i] for p in on) / len(on) for i in range(3))
        ref = sub(on[0], cen); bi = cross(nn, ref)
        loop = sorted(on, key=lambda p: math.atan2(dot(sub(p, cen), bi), dot(sub(p, cen), ref)))
        # drop collinear points
        loop = [p for i, p in enumerate(loop)
                if any(abs(q) > 1e-6 for q in cross(sub(p, loop[i - 1]), sub(loop[(i + 1) % len(loop)], p)))]
        out.append((n, loop, as_tex(tex(nn) if callable(tex) else tex)))
    return Brush(out, detail)


class Patch:
    """Quadratic patch; grid[row][col] = (x, y, z, s, t)."""

    def __init__(self, grid, tex):
        self.grid, self.tex = grid, tex

    def validate(self):
        r, c = len(self.grid), len(self.grid[0])
        return None if r % 2 and c % 2 and r > 2 and c > 2 else "patch size must be odd"

    def write(self):
        r, c = len(self.grid), len(self.grid[0])
        out = ["{", "patchDef2", "{", self.tex, f"( {r} {c} 0 0 0 )", "("]
        for row in self.grid:
            out.append("( " + " ".join("( " + " ".join(f"{q:.6g}" for q in p) + " )" for p in row) + " )")
        return "\n".join(out + [")", "}", "}"])


class Entity:
    def __init__(self, classname, brushes=None, **keys):
        self.keys = {"classname": classname}
        for k, v in keys.items():
            self[k] = v
        self.brushes = list(brushes or [])

    def __setitem__(self, k, v):
        if isinstance(v, (tuple, list)):
            v = " ".join(f"{q:g}" if isinstance(q, float) else str(q) for q in v)
        elif isinstance(v, float):
            v = f"{v:g}"
        self.keys[k] = str(v)


class Map:
    def __init__(self, **worldkeys):
        self.world = Entity("worldspawn", **worldkeys)
        self.ents: list[Entity] = []

    def add(self, *brushes):
        for b in brushes:
            if isinstance(b, (list, tuple)):
                self.add(*b)
            else:
                self.world.brushes.append(b)

    def ent(self, classname, brushes=None, **keys):
        e = Entity(classname, brushes, **keys)
        self.ents.append(e)
        return e

    def validate(self):
        errors = []
        for e in [self.world] + self.ents:
            for b in e.brushes:
                msg = b.validate()
                if msg:
                    where = b.bounds() if isinstance(b, Brush) else b.grid[0][0]
                    errors.append(f"{e.keys['classname']}: {msg} at {where}")
            for k, v in e.keys.items():
                if '"' in v or len(v) > 1000:
                    errors.append(f"{e.keys['classname']}: bad value for key {k}")
        return errors

    def save(self, path):
        errors = self.validate()
        if errors:
            raise SystemExit("map validation failed (%d):\n%s" % (len(errors), "\n".join(errors[:30])))
        out = []
        for i, e in enumerate([self.world] + self.ents):
            out.append(f"// entity {i}\n{{")
            out += [f'"{k}" "{v}"' for k, v in e.keys.items()]
            for j, b in enumerate(e.brushes):
                out.append(f"// brush {j}\n{b.write()}")
            out.append("}")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("\n".join(out) + "\n", encoding="latin-1", newline="\n")
        n = sum(len(e.brushes) for e in [self.world] + self.ents)
        det = sum(1 for e in [self.world] + self.ents for b in e.brushes if getattr(b, "detail", False))
        print(f"{Path(path).name}: {n} brushes ({det} detail), {len(self.ents)} entities")
