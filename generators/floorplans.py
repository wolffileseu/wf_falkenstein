"""Plans of all floors, drawn from the walls that are built: for the command map and as signs "You are here" at the stairs."""
from PIL import Image, ImageDraw, ImageFont

import building as B
import testers
import layout as L
from gameplay import at, lb
from layout import Z
from mapfmt import ROOT, Brush, Map
from mats import T
from props import EYE

NAMES = {-2: "-2", -1: "-1", 0: "0", 1: "+1", 2: "+2", 3: "ROOF"}
mid = lambda r: ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
# room names: (text, x, y) in building coordinates; the ones in KEY also stand on the big map
ROOMS = {
    -2: [("SECURITY\nCENTER", 930, 640), ("BATTE-\nRIES", 248, 770), ("PLANT\nROOM", 248, 300), ("STORE", 790, 108), ("ROCK\nFELS", 704, 1500)],
    -1: [("TAPE\nVAULT", *mid(B.VAULT)), ("POWER", *mid(B.OBJ2)), ("MOD\nGALLERY", *mid(B.HOF1)), ("AXIS ROOM", *mid(B.AXIS_ROOM))],
    0: [("ENTRY", 1212, 1052), ("COMMAND\nPOST", 268, 660), ("NORTH WING", 960, 1700), ("SOUTH WING", 960, 420)],
    1: [("CONTROL ROOM", 925, 1640), ("CANTEEN", 1125, 660), ("BREAK\nROOM", 1125, 250), ("OFFICES", 670, 560), ("WC", 150, 1400)],
    2: [("HALL OF\nFAME", *mid(B.HOF2)), ("TES-\nTERS", 172, 1056)],
}
GOLD, RED, BLUE, GREEN = "#8f6b1c", "#7c2019", "#2f5273", "#41603a"
# big map: text, place of the text, room, colour
KEY = {-2: [("AXIS", 928, 650, (480, 328, 1376, 976), RED)],
       -1: [("TAPES", 1080, 1945, B.VAULT, GOLD), ("POWER", 712, 112, B.OBJ2, RED)],
       1: [("CONTROL", 915, 1640, (464, 1240, 1376, 2016), BLUE)], 2: [("HALL OF\nFAME", 791, 1050, B.HOF2, GREEN)],
       3: [("UPLINK", 704, 1160, (614, 826, 794, 1014), GOLD)]}
# signs: name -> (floor, x, y on the wall, side it faces)
SIGNS = {
    "0_n": (0, 336, 1800, "n"), "0_s": (0, 336, 248, "s"), "0_e": (0, 1113, 1230, "s"),
    "p1_n": (1, 300, 1800, "n"), "p1_s": (1, 300, 248, "s"),
    "p2_n": (2, 330, 2016, "s"), "p2_s": (2, 700, 32, "n"),
    "m1_w": (-1, 296, 1032, "n"),
    "m2_c": (-2, 900, 328, "s"), "m2_h": (-2, 1180, 344, "n"),
}
W, H = 60, 75                               # size of a sign on the wall
font = lambda n, bold=True: ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", n)
_map = []


def brushes():
    if not _map:
        m = Map()
        B.build(m)
        m.add(testers.walls())
        _map.extend(b for b in m.world.brushes if isinstance(b, Brush) and not all("caulk" in f[2].name or f[2].name.startswith("common/") for f in b.faces))
    return _map


def plan(k, w, rooms, size, floor="#ece6d8", wall="#35322e", ink="#1f3a5c"):
    """Picture of one floor, w pixels wide, north up; walls cut at chest height."""
    z, s = Z[k], w / L.BW
    h = round(L.BL * s)
    im = Image.new("RGB", (w, h), floor)
    d = ImageDraw.Draw(im)
    box = lambda x0, y0, x1, y1: (x0 * s, h - y1 * s, x1 * s, h - y0 * s)
    if k == -2:
        r = box(0, 992, L.BW, L.BL)                                                  # solid ground: hatched
        g = Image.new("RGB", (round(r[2]), round(r[3])), "#b7ad97")
        e = ImageDraw.Draw(g)
        for k in range(-g.height, g.width, max(6, w // 24)):
            e.line([(k, g.height), (k + g.height, 0)], fill="#a2977f", width=max(1, w // 200))
        im.paste(g, (0, 0))
    cut, low = [], []
    for b in brushes():
        lo, hi = b.bounds()
        r = (lo[0] - L.BX, lo[1] - L.BY, hi[0] - L.BX, hi[1] - L.BY)
        if r[2] > L.BW + 8 or r[0] < -8 or r[3] > L.BL + 8 or r[1] < -8:
            continue
        if lo[2] < z + 62 < hi[2]:
            cut.append(r)
        elif z + 8 < hi[2] <= z + 62 and min(r[2] - r[0], r[3] - r[1]) < 400:
            low.append(r)
    for r in low:
        d.rectangle(box(*r), fill="#b9b1a0", outline="#8a8374")
    for r in cut:
        d.rectangle(box(*r), fill=wall)
    d.rectangle((0, 0, w - 1, h - 1), outline=wall, width=max(2, round(32 * s)))
    for t, x, y in rooms:
        d.multiline_text((x * s, h - y * s), t, font=font(size), fill=ink, anchor="mm", align="center", spacing=1, stroke_width=max(1, size // 7), stroke_fill=floor)
    return im


def marked(k, w, size):
    """Plan with the rooms that matter in colour, each with a label that can be read on the small map."""
    p = plan(k, w, [], 0)
    d, s, u = ImageDraw.Draw(p, "RGBA"), w / L.BW, size / 8
    for t, x, y, r, c in KEY.get(k, []):
        d.rectangle((r[0] * s, p.height - r[3] * s, r[2] * s, p.height - r[1] * s), fill=c + "90")
        if not size:                                                             # compass: it turns, only the colours
            continue
        at_, kw = (x * s, p.height - y * s), dict(font=font(size), anchor="mm", align="center", spacing=u)
        q = d.multiline_textbbox(at_, t, **kw)
        d.rounded_rectangle((q[0] - u, q[1] - u, q[2] + u, q[3] + u), 1.5 * u, fill=c)
        d.multiline_text(at_, t, fill="white", **kw)
    return p


def panel(im, S, k):
    """Box below the compound with the floor that shares the picture, see commandmap.LAYERS."""
    p = marked(k, 150 * S, 19 * S)
    w, h = p.width + 20 * S, p.height + 48 * S
    x0, y0 = im.width // 2 - w // 2 - 30 * S, im.height - h - 26 * S
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 8 * S, fill="#1f2320", outline="#c9a23a", width=2 * S)
    im.paste(p, (x0 + 10 * S, y0 + 38 * S))
    d.text((x0 + w // 2, y0 + 20 * S), NAMES[k], font=font(28 * S), fill="#f0e6c8", anchor="mm")
    return im


def textures():
    """One picture per sign, the red dot shows where it hangs."""
    for n, (k, x, y, side) in SIGNS.items():
        S = 2
        im = Image.new("RGB", (512 * S, 640 * S), "#f4f1e8")
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 512 * S, 74 * S), fill="#1d5a3a")
        d.text((18 * S, 37 * S), "FLOOR PLAN", font=font(38 * S), fill="#f4f1e8", anchor="lm")
        d.text((494 * S, 37 * S), NAMES[k], font=font(56 * S), fill="#f4f1e8", anchor="rm")
        w = 338 * S
        p = plan(k, w, ROOMS[k], 19 * S, floor="#fbf9f2")
        px, py = 18 * S, 88 * S
        im.paste(p, (px, py))
        s = w / L.BW
        dx, dy = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}[side]
        X, Y = px + (x + 44 * dx) * s, py + p.height - (y + 44 * dy) * s
        for r, c in ((13, "#fbf9f2"), (10, "#d0201a")):
            d.ellipse((X - r * S, Y - r * S, X + r * S, Y + r * S), fill=c)
        q = 434 * S                                                               # column on the right: north, legend
        d.polygon([(q, 96 * S), (q - 17 * S, 140 * S), (q, 130 * S), (q + 17 * S, 140 * S)], fill="#35322e")
        d.text((q, 158 * S), "N", font=font(26 * S), fill="#35322e", anchor="mm")
        for i, v in enumerate((2, 1, 0, -1, -2)):
            t = (q - 40 * S, (200 + 44 * i) * S, q + 40 * S, (238 + 44 * i) * S)
            d.rectangle(t, fill="#d0201a" if v == k else "#dcd6c6", outline="#35322e", width=S)
            d.text((q, (219 + 44 * i) * S), NAMES[v], font=font(25 * S), fill="#fbf9f2" if v == k else "#35322e", anchor="mm")
        d.ellipse((q - 10 * S, 452 * S, q + 10 * S, 472 * S), fill="#d0201a")
        d.multiline_text((q, 520 * S), "You are\nhere\nSie sind\nhier", font=font(22 * S), fill="#35322e", anchor="mm", align="center", spacing=3 * S)
        d.text((256 * S, 610 * S), "FALKENSTEIN DATACENTER", font=font(22 * S), fill="#5a564c", anchor="mm")
        d.rectangle((0, 0, 512 * S - 1, 640 * S - 1), outline="#4a4d50", width=9 * S)                    # metal frame
        d.rectangle((0, 0, 512 * S - 1, 640 * S - 1), outline="#9a9da0", width=3 * S)
        im.resize((512, 512), Image.LANCZOS).save(ROOT / "src" / "textures" / "wf_falkenstein" / f"floorplan_{n}.tga")
    print(f"floor plans: {len(SIGNS)}")


def build(m, terrain):
    for n, (k, x, y, side) in SIGNS.items():
        z = Z[k] + EYE - W // 2 - 4
        dx, dy = {"e": (1, 0), "w": (-1, 0), "n": (0, 1), "s": (0, -1)}[side]
        a, b = W // 2 * abs(dy), W // 2 * abs(dx)
        x0, x1, y0, y1 = min(x, x + 2 * dx) - a, max(x, x + 2 * dx) + a, min(y, y + 2 * dy) - b, max(y, y + 2 * dy) + b
        m.add(lb(x0, y0, z, x1, y1, z + H, {side: T(f"floorplan_{n}", fit=(1, 1)), "*": T("metal_soft", 0.25)}, True))      # not solid: nobody gets caught on it
        m.ent("light", origin=at(x + 46 * dx, y + 46 * dy, z + H + 18), light=55, spawnflags=3, _color="1 0.97 0.9")


if __name__ == "__main__":
    textures()
