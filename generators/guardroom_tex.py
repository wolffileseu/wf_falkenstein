"""Signs, screens and calendars of the Security Center on -2. Functions return RGB 0..1, registered in textures.py."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from mapfmt import ROOT

SRC = ROOT / "assets_inbox" / "guardroom"
INK = (38, 34, 30)
BOARD_W, BOARD_H = 352, 88                           # units of the weapon board
# name, x of the middle, height of the hook above the lower edge; the models hang there, see guardroom.py
ROWS = [(68, ("K43", "M1 GARAND", "FG42", "MG42", "THOMPSON", "MP40")), (40, ("STEN", "PANZERFAUST", "COLT", "LUGER", "KNIFE", "FLAMETHROWER")),
        (12, ("STICK GRENADE", "FRAG GRENADE", "SMOKE", "DYNAMITE", "LANDMINE", "SYRINGE", "PLIERS", "BINOCULARS"))]


def slots():
    return [(n, BOARD_W * (i + .5) / len(row), z) for z, row in ROWS for i, n in enumerate(row)]


def font(size, bold=True):
    try:
        return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def mid(d, xy, s, size, fill, width=None, anchor="mm", bold=True):
    while width and font(size, bold).getlength(s) > width:
        size -= 1
    d.text(xy, s, fill, font(size, bold), anchor=anchor)


def aged(im, seed, k=.12):
    """Paper and enamel that has hung there for years."""
    w, h = im.size
    r = np.random.default_rng(seed)
    big = np.asarray(Image.fromarray((r.random((7, 7)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
    fine = r.random((h, w))
    a = np.asarray(im.convert("RGB"), float) / 255 * (1 + k * (big - .5) + .05 * (fine - .5))[..., None]
    yy, xx = np.mgrid[0:h, 0:w]
    e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    return np.clip(a * (1 - .25 * np.exp(-e / 5))[..., None], 0, 1)


def weapon_board():
    k = 2048 / BOARD_W
    im = Image.new("RGB", (2048, 512), (74, 80, 62))
    d = ImageDraw.Draw(im)
    for y in range(12, 512, 24):                               # pegboard
        for x in range(12, 2048, 24):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), (30, 32, 26))
    for n, x, z in slots():
        y = 512 - (z - 9.4) * k
        w = font(17).getlength(n) / 2 + 9
        d.rectangle((x * k - w, y - 12, x * k + w, y + 12), (204, 198, 178), (40, 38, 32))
        mid(d, (x * k, y), n, 17, INK)
    d.rectangle((0, 0, 2047, 511), None, (40, 42, 38), 8)
    return aged(im, 1, .16)


def sign(top, sub, col):
    im = Image.new("RGB", (512, 128), col)
    d = ImageDraw.Draw(im)
    d.rectangle((7, 7, 504, 120), None, (232, 228, 214), 3)
    mid(d, (256, 48), top, 52, (238, 234, 222), 470)
    mid(d, (256, 96), sub, 24, (238, 234, 222), 470, bold=False)
    for x, y in ((18, 18), (493, 18), (18, 109), (493, 109)):
        d.ellipse((x - 4, y - 4, x + 4, y + 4), (150, 150, 146), (50, 50, 50))
    return aged(im, len(top), .1)


def height_chart():
    """64 x 128 units; one unit is 2.5 cm, the lines stand every 10 cm."""
    im = Image.new("RGB", (512, 1024), (214, 208, 192))
    d = ImageDraw.Draw(im)
    for cm in range(20, 320, 10):
        y = 1024 - cm / 2.5 * 8
        big = cm % 50 == 0
        d.line((0, y, 512, y), (52, 50, 48) if big else (128, 124, 116), 5 if big else 2)
        if cm <= 210 and cm >= 100:
            for x in (44, 468):
                mid(d, (x, y - 15), str(cm), 24, INK)
    return aged(im, 5, .16)


PEOPLE = (("a", "UNKNOWN, 'AFK'", "SLEEPING IN SPAWN", "0815"), ("b", "UNKNOWN, 'LAG'", "BLAMED THE PING", "1337"), ("c", "UNKNOWN, 'CAMPER'", "STOLE 6 DONUTS", "2003"))


def booking(i, step):
    """Screen of the booking terminal: record of one person, three steps."""
    who, name, charge, case = PEOPLE[i]
    im = Image.new("RGB", (512, 512), (10, 22, 38))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 511, 52), (34, 70, 112))
    mid(d, (16, 26), "PERSONAL DATA  /  CUSTODY", 25, (226, 236, 244), None, "lm")
    pic = Image.open(SRC / f"mug_{who}.jpg").convert("L").resize((200, 200), Image.LANCZOS)
    im.paste(Image.merge("RGB", [pic.point(lambda v, q=q: int(v * q)) for q in (.86, .96, 1.0)]), (18, 72))
    d.rectangle((17, 71, 218, 272), None, (120, 160, 190), 2)
    rows = [("CASE", case), ("NAME", name), ("CHARGE", charge), ("SEIZED", ("1 blanket", "1 mouse", "1 empty box")[i])]
    for k, (a, b) in enumerate(rows[:1 + step + (step > 0)]):
        mid(d, (238, 82 + 50 * k), a, 15, (110, 160, 196), None, "lm")
        mid(d, (238, 104 + 50 * k), b, 20, (232, 238, 240), 258, "lm")
    mid(d, (18, 300), "FINGERPRINTS", 15, (110, 160, 196), None, "lm")
    for k in range(5):
        x, y = 20 + 96 * k, 316
        d.rectangle((x, y, x + 84, y + 100), (20, 38, 58), (80, 116, 146))
        if k < step * 2 + 1:
            r = random.Random(i * 10 + k)
            for q in range(4, 38, 5):
                d.arc((x + 42 - q, y + 52 - q * 1.2, x + 42 + q, y + 52 + q * 1.2), r.randrange(0, 60), r.randrange(250, 350), (150, 196, 220), 2)
    d.rectangle((18, 446, 493, 470), (20, 38, 58), (80, 116, 146))
    d.rectangle((21, 449, 21 + 469 * (step + 1) // 3, 467), (70, 150, 96))
    mid(d, (18, 432), "OFFICER ON DUTY:  RendeL", 16, (170, 200, 220), None, "lm")
    mid(d, (256, 492), ("TAKING FINGERPRINTS ...", "CHECKING BAN LIST ...", "RECORD SAVED TO TAPE")[step], 18, (220, 230, 180))
    return np.asarray(im, float) / 255


def calendar(pic, title, line, month, first, days, crop, col):
    """Wall calendar 28 x 56 units: photo above, month below."""
    im = Image.new("RGB", (512, 1024), (226, 220, 204))
    d = ImageDraw.Draw(im)
    p = Image.open(SRC / pic).convert("RGB")
    w, h = p.size
    p = p.crop(tuple(round(q * s) for q, s in zip(crop, (w, h, w, h)))).resize((472, 560), Image.LANCZOS)
    im.paste(p, (20, 92))
    mid(d, (256, 48), title, 62, col, 470)
    mid(d, (256, 676), line, 24, INK, 470, bold=False)
    mid(d, (256, 722), month, 40, col, 470)
    for k, n in enumerate(("MO", "TU", "WE", "TH", "FR", "SA", "SU")):
        mid(d, (52 + 68 * k, 768), n, 22, (110, 104, 96))
    for q in range(days):
        c, r = (first + q) % 7, (first + q) // 7
        mid(d, (52 + 68 * c, 806 + 38 * r), str(q + 1), 25, (160, 40, 32) if c == 6 else INK)
    for x in range(24, 512, 24):                               # wire binding
        d.ellipse((x - 5, 6, x + 5, 16), (40, 40, 42))
        d.line((x, 0, x, 11), (150, 150, 152), 3)
    return aged(im, len(title), .12)


REG = {
    "weapon_board": weapon_board, "height_chart": height_chart,
    "sign_armoury": lambda: sign("ARMOURY", "Waffenkammer - sign for every weapon", (52, 60, 44)),
    "sign_evidence": lambda: sign("EVIDENCE ROOM", "Asservatenkammer - do not touch, do not eat", (96, 36, 28)),
    "sign_office": lambda: sign("SECURITY OFFICE", "Sicherheitszentrale - knock first", (34, 48, 72)),
    "sign_custody": lambda: sign("CUSTODY", "Gewahrsam - do not feed", (70, 62, 40)),
    # May 1920 began on a Saturday, December 2003 on a Monday
    "calendar_beach": lambda: calendar("kellerman_1920.jpg", "BEACH 1920", "Annette Kellerman, swimmer", "MAY 1920", 5, 31, (0, .08, 1, .92), (36, 74, 92)),
    "calendar_server": lambda: calendar("server.jpg", "PLAYBYTE", "Server of the month: topless, 4 U, 19 inches", "DECEMBER 2003", 0, 31, (.08, 0, .92, 1), (146, 26, 30)),
}
for _i in range(3):
    for _s in range(3):
        REG[f"booking_{_i}{_s}" if _i + _s else "booking"] = lambda i=_i, s=_s: booking(i, s)
SIGNS = [n for n in REG if n.startswith(("sign_", "calendar_"))] + ["height_chart", "weapon_board"]
BOOKING = [f"booking_{i}{s}" if i + s else "booking" for i in range(3) for s in range(3)]
