"""Contact sheets of a screenshot folder: contact.py M1 [cols] [per sheet]"""
import sys
from common import *
from PIL import Image, ImageDraw
d = BUILD / "screenshots" / sys.argv[1]
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 3
per = int(sys.argv[3]) if len(sys.argv) > 3 else 12
pat = sys.argv[4] if len(sys.argv) > 4 else ""
fs = [f for f in sorted(d.glob("*.jpg")) if not f.stem.startswith("sheet") and pat in f.stem]
w = 1900 // cols; h = w * 9 // 16
for s in range(0, len(fs), per):
    part = fs[s:s + per]
    im = Image.new("RGB", (w * cols, h * ((len(part) + cols - 1) // cols)))
    for i, f in enumerate(part):
        im.paste(Image.open(f).resize((w - 4, h - 4)), (i % cols * w, i // cols * h))
        ImageDraw.Draw(im).text((i % cols * w + 6, i // cols * h + 4), f.stem, fill="yellow")
    im.save(d / f"sheet_{s // per}.jpg", quality=88)
print("sheets:", (len(fs) + per - 1) // per)
