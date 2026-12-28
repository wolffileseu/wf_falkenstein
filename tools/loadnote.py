"""Draw the briefing note of the loading screen as ET: Legacy does, with the font and background of the game, and check
that title and text stay inside the frame. Usage: loadnote.py   -> build/screenshots/loadnote.jpg"""
import io
import re
import struct
import sys
import zipfile

from PIL import Image

from common import *

Z = zipfile.ZipFile(ETDIR / "etmain" / "pak0.pk3")
pic = lambda n: Image.open(io.BytesIO(Z.read(n))).convert("RGBA")
dat = Z.read("fonts/courbd_21.dat")
GLYPH = [struct.unpack_from("<7i4fi32s", dat, 80 * i) for i in range(256)]
SCALE = struct.unpack_from("<f", dat, 80 * 256)[0]
SHEET = {}
K = 4                                             # pixels per unit of the 640 x 480 screen
X0 = 440


def width(t, s):
    return sum(GLYPH[ord(c)][4] for c in t) * s * SCALE


def factor(n):                                    # campaignNameTextScaleFactor
    return 0.8 if n >= 27 else 1 if n > 20 else 1.25 if n > 17 else 1.5 if n > 13 else 2


def draw(im, x, y, t, s, color):
    s *= SCALE
    for c in t:
        h, top, _, pitch, skip, w, ih, s0, t0, s1, t1, _, name = GLYPH[ord(c)]
        name = name.split(b"\0")[0].decode()
        if w and ih and name:
            sh = SHEET.setdefault(name, pic(name if name.endswith(".tga") else name + ".tga"))
            g = sh.crop([round(v) for v in (s0 * sh.width, t0 * sh.height, s1 * sh.width, t1 * sh.height)])
            a = g.getchannel("A").resize((max(1, round(w * s * K)), max(1, round(ih * s * K))), Image.LANCZOS).point(lambda v: int(v * color[3]))
            im.paste(color[:3], (round((x + pitch * s - X0) * K), round((y - top * s) * K)), a)
        x += skip * s


def wrap(text, s, limit):
    out = []
    for line in text.split("*"):
        cur = ""
        for word in line.split(" "):
            if cur and width(cur + " " + word, s) > limit:
                out.append(cur)
                cur = word
            else:
                cur = f"{cur} {word}" if cur else word
        out.append(cur)
    return out


arena = (ROOT / "src" / "scripts" / f"{MAPNAME}.arena").read_text("latin-1")
title, note = (re.search(rf'^\s*{k}\s+"([^"]*)"', arena, re.M)[1] for k in ("longname", "briefing"))
im = pic("gfx/loading/camp_side.tga").resize((200 * K, 480 * K), Image.LANCZOS).convert("RGB")
s = 0.22 * factor(len(title))
w = width(title, s)
draw(im, 464 + (152 - w) / 2, 40, title, s, (255, 255, 255, 0.6))
lines = wrap(note, 0.2, 144)
for i, l in enumerate(lines):
    draw(im, 464, 96 + 8 * i, l, 0.2, (0, 0, 0, 1))
out = BUILD / "screenshots" / "loadnote.jpg"
out.parent.mkdir(parents=True, exist_ok=True)
im.save(out, quality=92)
end = 96 + 8 * len(lines)
print(f"title {w:.0f} of 152 wide, text {len(lines)} lines down to {end} of 316, {len(note)} of 1023 characters")
if w > 152 or end > 316 or len(note) > 1023:
    sys.exit("the briefing note runs over its frame")
