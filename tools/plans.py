"""Horizontal sections of every level (from the generated brushes) next to the sketches."""
import sys

from common import *

sys.path.insert(0, str(ROOT / "generators"))
from PIL import Image, ImageDraw

import building
import compound
import layout as L
from mapfmt import Brush, Map

out = BUILD / "plans"
out.mkdir(parents=True, exist_ok=True)


def section(brushes, z, box, scale, colors):
    x0, y0, x1, y1 = box
    im = Image.new("RGB", (int((x1 - x0) * scale), int((y1 - y0) * scale)), "white")
    d = ImageDraw.Draw(im)
    for b in brushes:
        if not isinstance(b, Brush):
            continue
        lo, hi = b.bounds()
        name = b.faces[2][2].name if len(b.faces) > 2 else ""
        if "clip" in name or "ladder" in name or not (lo[2] < z < hi[2]):
            continue
        pts = [((v[0] - x0) * scale, (y1 - v[1]) * scale) for v in b.faces[0][1]] if len(b.faces) == 6 else None
        col = "#404040"
        for key, c in colors:
            if any(key in f[2].name for f in b.faces):
                col = c
                break
        r = ((lo[0] - x0) * scale, (y1 - hi[1]) * scale, (hi[0] - x0) * scale, (y1 - lo[1]) * scale)
        d.rectangle(r, fill=col)
    return im


m = Map()
building.build(m)
compound.build(m)
B = m.world.brushes
bb = (L.BX - 130, L.BY - 20, L.BX + L.BW + 230, L.BY + L.BL + 20)
col = [("rack", "#d03030"), ("stair_step", "#60c030"), ("hazard", "#00c000"), ("grate", "#c0a000")]
names = {-2: None, -1: "03_ebene_-1", 0: "04_ebene_EG", 1: None, 2: "05_ebene_+2", 3: None}
for lv, sk in names.items():
    im = section(B, L.Z[lv] + (60 if lv != 0 else 62), bb, 0.5, col)
    if sk:
        s = Image.open(ROOT / "referenzen/skizzen" / f"{sk}.png").convert("RGB")
        s = s.resize((int(s.width * im.height / s.height), im.height))
        c = Image.new("RGB", (im.width + s.width + 10, im.height), "#8080ff")
        c.paste(s, (0, 0)); c.paste(im, (s.width + 10, 0))
        im = c
    im.save(out / f"level_{lv}.png")
c = L.C
section(B, 60, (c[0] - 120, c[1] - 60, c[2] + 120, c[3] + 60), 0.25, col).save(out / "compound.png")
print("plans written to", out.relative_to(ROOT))
