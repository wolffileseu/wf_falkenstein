"""Pictures for the Easter eggs: the endless light compile (three frames) and a cobweb with alpha."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from mapfmt import ROOT

MODELS = ROOT / "src/models/mapobjects/wf_falkenstein"
TEX = ROOT / "src/textures/wf_falkenstein"


def compile_screen(k, left):
    W, H = 512, 384
    font = ImageFont.truetype(str(next((ROOT / "_tools/blender").glob("*/datafiles/fonts/DejaVuSansMono.woff2"))), 19)
    norm, hi = (70, 222, 96), (170, 255, 180)
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for row, (s, c) in enumerate((("C:\\MAPS>q3map2 -light", hi), ("  -bounce 100 falkenst.map", hi), ("", norm), ("started  29.05.2003  03:14", norm), ("", norm),
                                  ("--- LightWorld ---", norm), ("0...1...2...3...4...5...", norm), ("6...7...8...9...", norm))):
        d.text((24, 22 + row * 25), s, font=font, fill=c)
    d.rectangle((24, 240, 487, 268), outline=norm, width=2)
    d.rectangle((29, 245, 29 + round(453 * 0.99) - 6, 263), fill=norm)
    d.text((24, 282), "99 % done", font=font, fill=hi)
    d.text((24, 310), f"time left: {left}", font=font, fill=hi)
    if k % 2:
        d.rectangle((24, 342, 35, 360), fill=hi)
    a = np.asarray(im, np.float32) + np.asarray(im.filter(ImageFilter.GaussianBlur(3.5)), np.float32) * 0.75 + np.array([4, 13, 7], np.float32)
    a[2::3] *= 0.62
    yy, xx = np.mgrid[0:H, 0:W]
    u, v = xx / (W - 1) * 2 - 1, yy / (H - 1) * 2 - 1
    a *= (1 - 0.7 * np.clip((u ** 6 + v ** 6) - 0.15, 0, 1) - 0.09 * (u * u + v * v))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((512, 512), Image.BICUBIC).save(MODELS / f"crt_compile{'' if k == 1 else f'_{k}'}.tga")


def cobweb():
    """Threads from the upper left corner, sagging cross threads between them."""
    s, rng = 1024, np.random.default_rng(5)
    a = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(a)
    ang = np.radians([0.5, 14, 27, 41, 54, 67, 79, 89.5])
    reach = np.array([0.98, 0.84, 0.92, 0.78, 0.88, 0.8, 0.9, 0.97]) * s
    pt = lambda i, r: (r * math.cos(ang[i]), r * math.sin(ang[i]))
    for i in range(len(ang)):
        d.line([(0, 0), pt(i, reach[i])], fill=215, width=4)
    for f in np.linspace(0.12, 0.95, 13):
        for i in range(len(ang) - 1):
            if f > 0.5 and rng.random() < 0.16:
                continue                                                  # torn
            p, q = np.array(pt(i, reach[i] * f)), np.array(pt(i + 1, reach[i + 1] * f))
            m = (p + q) / 2 * 0.9
            c = [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * m + t * t * q) for t in np.linspace(0, 1, 14)]
            d.line(c, fill=int(rng.integers(130, 200)), width=3)
    a = np.asarray(a.filter(ImageFilter.GaussianBlur(1.2)).resize((512, 512), Image.LANCZOS), np.float32)
    dust = np.asarray(Image.fromarray((rng.random((32, 32)) * 255).astype(np.uint8)).resize((512, 512), Image.BICUBIC), np.float32) / 255
    yy, xx = np.mgrid[0:512, 0:512] / 512
    a = np.clip(a * (0.55 + 0.6 * dust) + 26 * dust * np.clip(1 - np.hypot(xx, yy) * 1.5, 0, 1), 0, 255)
    rgb = np.full((512, 512, 3), (176, 178, 176), np.uint8)
    Image.fromarray(np.dstack([rgb, a.astype(np.uint8)]), "RGBA").save(TEX / "cobweb.tga")
    Image.fromarray(np.dstack([rgb, a.astype(np.uint8)])[:, ::-1], "RGBA").save(TEX / "cobweb_r.tga")


if __name__ == "__main__":
    for i, t in enumerate(("4 minutes", "4 minutes", "23 years"), 1):
        compile_screen(i, t)
    cobweb()
