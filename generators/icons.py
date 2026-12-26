"""Command map icons for the tapes and the Hall of Fame plaques (64 x 64 with alpha)."""
from PIL import Image, ImageDraw, ImageFont

from mapfmt import ROOT

OUT = ROOT / "src/gfx/wf_falkenstein"
METAL = {"gold": ("#ffd24a", "#8a5c08"), "silver": ("#eef2f6", "#6a7480"), "bronze": ("#e09a5c", "#6e3a14")}


def icon(name, fn):
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im))
    im.resize((64, 64), Image.LANCZOS).save(OUT / f"{name}.tga")


def plaque(c):
    hi, lo = METAL[c]

    def f(d):
        d.rounded_rectangle((44, 12, 212, 244), 18, fill="#101010")
        d.rounded_rectangle((52, 20, 204, 236), 14, fill=hi)
        d.rounded_rectangle((72, 40, 184, 216), 8, fill=lo)
        pts = []
        import math
        for i in range(10):
            r = 50 if i % 2 == 0 else 21
            a = math.radians(-90 + 36 * i)
            pts.append((128 + r * math.cos(a), 128 + r * math.sin(a)))
        d.polygon(pts, fill=hi)
    return f


def tapes(d):
    for k, c in enumerate(("#e8542a", "#f0c020", "#3a66c8")):
        y = 172 - 62 * k
        d.rounded_rectangle((28, y, 228, y + 58), 10, fill="#101010")
        d.rounded_rectangle((35, y + 6, 221, y + 52), 7, fill=c)
        d.rectangle((60, y + 16, 150, y + 42), fill="#f4f4f0")
        for i in range(8):
            d.rectangle((68 + 10 * i, y + 20, 72 + 10 * i, y + 38), fill="#202020")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for c in METAL:
        icon(f"cm_plaque_{c}", plaque(c))
    icon("cm_tapes", tapes)
