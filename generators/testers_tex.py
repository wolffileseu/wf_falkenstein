"""Pictures of the testers' office: whiteboard with the names in the colours of the game, door sign, screens."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from mapfmt import ROOT
from testers import COLORS, FRAMES, TESTERS, parse

SRC = ROOT / "assets_inbox/testers"


def font(name, size):
    return ImageFont.truetype(name, size)


def arr(im):
    return np.asarray(im.convert("RGB"), float) / 255


def name_tag(d, x, y, name, size):
    """Name as in the game; light colours get a dark outline, otherwise they vanish on the white board."""
    f = font("segoeprb.ttf", size)
    for text, c in parse(name):
        rgb = tuple(round(255 * v) for v in COLORS[c])
        light = .3 * rgb[0] + .59 * rgb[1] + .11 * rgb[2] > 120
        d.text((x, y), text, font=f, fill=rgb, anchor="ls", stroke_width=max(2, size // 22) if light else 1, stroke_fill=(24, 26, 34) if light else rgb)
        x += d.textlength(text, font=f)
    return x


def board():
    """2048 x 1024, drawn large and reduced to 1024 x 512."""
    W, H = 2048, 1024
    rng = random.Random(7)
    im = Image.new("RGB", (W, H), (236, 239, 240))
    d = ImageDraw.Draw(im)
    for _ in range(26):                                             # wiped writing
        x, y = rng.uniform(40, W - 400), rng.uniform(150, H - 60)
        d.line([(x, y), (x + 130, y + rng.uniform(-18, 18)), (x + 300, y + rng.uniform(-22, 22))], fill=(224, 228, 231), width=rng.randint(14, 34))
    im = im.filter(ImageFilter.GaussianBlur(7))
    d = ImageDraw.Draw(im)
    red, blue, black, green = (190, 24, 28), (26, 58, 160), (34, 36, 42), (22, 122, 58)
    d.text((W // 2, 118), "TESTED BY", font=font("segoeprb.ttf", 150), fill=red, anchor="mm")
    for k in (0, 10):
        d.line([(560, 214 + k), (1000, 206 + k), (1490, 216 + k)], fill=red, width=7)
    n = len(TESTERS)
    cols = 1 if n <= 4 else 2
    rows = max(3, math.ceil(n / cols))
    step = min(250 if n < 3 else 195, 640 // rows)
    size = min(118, round(step * .5))
    for i, (name, note) in enumerate(TESTERS):
        x, y = 110 + (i // rows) * 960, 390 + (i % rows) * step
        name_tag(d, x, y, name, size)
        s = round(size * .47)
        while d.textlength(note, font=font("segoepr.ttf", s)) > (1200 if cols == 1 else 860):
            s -= 2
        d.text((x + 50, y + size * .78), "- " + note, font=font("segoepr.ttf", s), fill=blue, anchor="ls")
    for i in range(n, rows if cols == 1 else n):                    # free lines invite new testers
        y = 390 + i * step
        d.text((130, y), "your name here?", font=font("segoepr.ttf", 62), fill=(150, 156, 164), anchor="ls")
        for x in range(120, 1000, 34):
            d.line([(x, y + 26), (x + 18, y + 26)], fill=(150, 156, 164), width=5)
    if cols == 1:                                                   # check list on the right
        for i, (text, done) in enumerate((("find bugs", 1), ("find MORE bugs", 1), ("sleep", 0), ("thunder", 1), ("eat vegetables", 0))):
            y = 370 + i * 92
            d.rectangle((1450, y - 24, 1498, y + 24), outline=black, width=6)
            if done:
                d.line([(1456, y - 4), (1474, y + 18), (1516, y - 40)], fill=green, width=10)
            d.text((1526, y), text, font=font("segoepr.ttf", 52), fill=black, anchor="lm")
    d.text((W // 2, H - 74), "Thank you! You make this map better.", font=font("segoeprb.ttf", 68), fill=green, anchor="mm")
    return arr(im.resize((1024, 512), Image.LANCZOS))


def sign():
    im = Image.new("RGB", (1024, 256), (28, 32, 38))
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, 1013, 245), outline=(196, 200, 204), width=5)
    d.text((512, 96), "MAP TESTERS", font=font("arialbd.ttf", 112), fill=(238, 240, 242), anchor="mm")
    d.text((512, 194), "Do not feed. Do not disturb.", font=font("arial.ttf", 50), fill=(240, 176, 60), anchor="mm")
    return arr(im.resize((512, 128), Image.LANCZOS))


def screen(i, k):
    """Picture k on screen i: a view of this map with a simple own HUD."""
    im = Image.open(SRC / f"play_{i * FRAMES + k + 1:02}.jpg").convert("RGB").resize((512, 256), Image.LANCZOS)
    d = ImageDraw.Draw(im, "RGBA")
    c = (235, 240, 235, 220)
    for a, b in (((244, 128), (252, 128)), ((260, 128), (268, 128)), ((256, 116), (256, 124)), ((256, 132), (256, 140))):
        d.line([a, b], fill=c, width=2)
    d.rectangle((8, 226, 150, 248), fill=(0, 0, 0, 120))
    d.rectangle((40, 233, 40 + (96, 58, 104)[i] - 9 * k, 241), fill=((70, 200, 90, 230), (230, 170, 50, 230), (70, 200, 90, 230))[i])
    d.text((14, 237), "HP", font=font("arialbd.ttf", 15), fill=c, anchor="lm")
    d.rectangle((410, 222, 504, 248), fill=(0, 0, 0, 120))
    d.text((496, 236), f"{(30, 12, 27)[i] - 3 * k} / 90", font=font("arialbd.ttf", 18), fill=c, anchor="rm")
    d.text((504, 14), f"{(12, 7, 3)[i]}:{47 - 9 * k:02}", font=font("arialbd.ttf", 16), fill=c, anchor="rm")
    return arr(im)
