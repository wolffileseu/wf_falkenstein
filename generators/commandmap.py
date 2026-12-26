"""Command map (levelshots/wf_falkenstein_cc.tga), drawn from the terrain grid
and the generated brushes so that it always matches the geometry."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import building
import compound
import layout as L
import terrain as T
from mapfmt import ROOT, Brush, Map

SIZE, H = 1024, L.PLAY + 256               # same extent as mapcoordsmins/maxs
SS = 2                                     # supersampling


def px(x, y):
    k = SIZE * SS / (2 * H)
    return (x + H) * k, (H - y) * k


def draw():
    t = T.Terrain()
    n = SIZE * SS
    c = (np.arange(n) + 0.5) / n * 2 * H - H
    gi = np.clip(np.rint((c + T.HALF) / L.GRID).astype(int), 0, t.h.shape[0] - 1)
    h = np.asarray(Image.fromarray(t.h.astype(np.float32)).resize((t.h.shape[0] * 8,) * 2, Image.BICUBIC))
    fi = np.clip(((c + T.HALF) / L.GRID * 8 + 4).astype(int), 0, h.shape[0] - 1)
    hh = h[np.ix_(fi, fi[::-1])].T
    lay = t.layer[np.ix_(gi, gi[::-1])].T
    pal = np.zeros((5, 3))
    pal[T.PATH] = (150, 138, 108)
    pal[T.GRASS], pal[T.ROCK], pal[T.DIRT], pal[T.ROAD] = (92, 98, 62), (104, 98, 86), (106, 92, 64), (170, 160, 136)
    img = np.stack([np.asarray(Image.fromarray(pal[lay][..., i].astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))) for i in range(3)], -1).astype(float)
    gy, gx = np.gradient(hh, 2 * H / n)
    shade = np.clip(1 + 0.55 * (gx + gy), 0.45, 1.5)
    # contour lines every 128 units give it the look of a survey map
    lines = (np.floor(hh / 128) != np.floor(np.roll(hh, 2, 0) / 128)) | (np.floor(hh / 128) != np.floor(np.roll(hh, 2, 1) / 128))
    img = img * shade[..., None] * np.where(lines, 0.8, 1)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = L.C
    d.rectangle((*px(x0, y1), *px(x1, y0)), fill="#8d8b84")
    m = Map()
    compound.build(m)
    bs = sorted((b for b in m.world.brushes if isinstance(b, Brush)), key=lambda b: b.bounds()[1][2])
    for b in bs:
        lo, hi = b.bounds()
        name = " ".join(f[2].name for f in b.faces)
        if "clip" in name or hi[2] < 8 or (name.count("caulk") == len(b.faces)):
            continue
        v = int(min(70 + hi[2] * 0.25, 130))
        d.rectangle((*px(lo[0], hi[1]), *px(hi[0], lo[1])), fill=(v, v, v))
    d.rectangle((*px(x0, y1), *px(x1, y0)), outline="#2c2c2a", width=5)
    d.line((*px(L.GATE[0], y0), *px(L.GATE[1], y0)), fill="#c9a23a", width=9)
    m = Map()
    building.build(m)
    r = (*px(L.BX, L.BY + L.BL), *px(L.BX + L.BW, L.BY))
    d.rectangle(r, fill="#c4beb0", outline="#1c1c1c", width=6)
    for b in m.world.brushes:
        if isinstance(b, Brush):
            lo, hi = b.bounds()
            if lo[2] < L.Z[0] + 62 < hi[2] and hi[0] <= L.BX + L.BW + 8:
                d.rectangle((*px(lo[0], hi[1]), *px(hi[0], lo[1])), fill="#35322e")
    im = im.resize((SIZE, SIZE), Image.LANCZOS)
    out = ROOT / "src/levelshots/wf_falkenstein_cc.tga"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print("command map written")


if __name__ == "__main__":
    draw()
