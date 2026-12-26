"""Levelshot from a real picture of the map: levelshot.py <screenshot.jpg|png>.
Square file, because the game stretches it to 4:3; worn photo with the title."""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from mapfmt import ROOT

W, H = 1024, 768                                   # picture is composed in 4:3
R = np.random.default_rng(7)
src = Image.open(sys.argv[1]).convert("RGB")
# the mod always draws a small cross in the middle: replace its bright pixels by the surroundings
box = (src.width // 2 - 26, src.height // 2 - 26, src.width // 2 + 26, src.height // 2 + 26)
part = src.crop(box)
soft = part.filter(ImageFilter.MedianFilter(15))
diff = np.asarray(part).astype(int).max(2) - np.asarray(soft).astype(int).max(2) > 14
src.paste(soft, box[:2], Image.fromarray((diff * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)))
k = min(src.width / 4, src.height / 3)
x, y = (src.width - 4 * k) / 2, (src.height - 3 * k) / 2
im = src.crop((round(x), round(y), round(x + 4 * k), round(y + 3 * k))).resize((W, H), Image.LANCZOS)
im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.12)).enhance(0.9)
yy, xx = np.mgrid[0:H, 0:W]
a = np.asarray(im).astype(np.float32) / 255
a = np.clip(a * 1.25, 0, 1) ** 0.88
v = 1 - 0.55 * np.clip(np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) - 0.55, 0, 1)
v *= 1 - 0.72 * np.clip((yy - H * 0.66) / (H * 0.3), 0, 1)          # dark foot for the title
im = Image.fromarray((np.clip(a * v[..., None] + R.normal(0, 0.012, (H, W, 1)), 0, 1) * 255).astype(np.uint8))
d = ImageDraw.Draw(im)


def text(x, y, s, size, fill, gap):
    f = ImageFont.load_default(size)
    w = sum(d.textlength(c, font=f) + gap for c in s) - gap
    x -= w / 2
    for c in s:
        d.text((x + 3, y + 3), c, font=f, fill="#050608", anchor="lm")
        d.text((x, y), c, font=f, fill=fill, anchor="lm")
        x += d.textlength(c, font=f) + gap


text(W / 2, 618, "FALKENSTEIN", 84, "#ece6d8", 14)
d.line((210, 668, W - 210, 668), fill="#c8322b", width=4)
text(W / 2, 700, "OPERATION: UPLINK", 36, "#d3cdbf", 9)
# worn white edge of a photograph
edge = Image.new("L", (W, H), 0)
q = ImageDraw.Draw(edge)
pts = [(16 + R.uniform(-3, 3), t) for t in range(H - 16, 16, -22)] + [(t, 16 + R.uniform(-3, 3)) for t in range(16, W - 16, 22)]
pts += [(W - 16 + R.uniform(-3, 3), t) for t in range(16, H - 16, 22)] + [(t, H - 16 + R.uniform(-3, 3)) for t in range(W - 16, 16, -22)]
q.polygon(pts, fill=255)
paper = Image.new("RGB", (W, H), "#d9d3c4")
im = Image.composite(im, paper, edge.filter(ImageFilter.GaussianBlur(1.2)))
im.resize((512, 512), Image.LANCZOS).save(ROOT / "src/levelshots/wf_falkenstein.tga")
im.save(ROOT / "build/analysis/levelshot.png")
