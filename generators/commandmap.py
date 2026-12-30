"""Command map (levelshots/wf_falkenstein_cc.tga), drawn from the terrain grid
and the generated brushes so that it always matches the geometry."""
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import compound
import floorplans
import layout as L
import sewer
import terrain as T
from mapfmt import ROOT, Brush, Map

SIZE, H = 1024, L.PLAY + 256               # same extent as mapcoordsmins/maxs
SS = 2                                     # supersampling
# Pictures the game picks by the height of the player: (floor, highest origin). An origin is 24 above the floor.
# The hills with the Allied camps are as high as floor +1, so ground floor and +1 share one picture: with a picture of its own
# +1 would show up outside, and the limbo menu draws only the spawn flags whose height belongs to the picture shown.
# All flags therefore lie between 0 and 511 (gameplay.spawn_group). The server sends the heights of icons and players, one's own
# dot as well, in steps of 128 cut off towards 0. Limits are heights in the game, 128 below the sources (tools/lower.py), and
# lie between two such steps: the dot is on the same picture as the player. tools/toicheck.py checks all icons.
# The original 2.60b has room for four pictures (MAX_COMMANDMAP_LAYERS); a fifth overwrites the first one and the zoom,
# and all icons are gone. So +2 and the roof share a picture as well. BOX: the second floor on a shared picture.
LAYERS = [(-2, -256), (-1, -128), (0, 383), (2, 8192)]
BOX = {0: 1, 2: 3}
assert len(LAYERS) <= 4


def layer_keys():
    return {"cclayers": len(LAYERS), **{f"cclayerceil{n}": z for n, (_, z) in enumerate(LAYERS)}}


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
    pal = np.zeros((T.LAYERS, 3))
    pal[T.PATH], pal[T.ROCK_Y], pal[T.ROCK_T] = (150, 138, 108), (104, 98, 86), (104, 98, 86)
    pal[T.GRASS], pal[T.ROCK], pal[T.DIRT], pal[T.ROAD] = (92, 98, 62), (104, 98, 86), (106, 92, 64), (170, 160, 136)
    img = np.stack([np.asarray(Image.fromarray(pal[lay][..., i].astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))) for i in range(3)], -1).astype(float)
    gy, gx = np.gradient(hh, 2 * H / n)
    shade = np.clip(1 + 0.55 * (gx + gy), 0.45, 1.5)
    # contour lines every 128 units give it the look of a survey map
    lines = (np.floor(hh / 128) != np.floor(np.roll(hh, 2, 0) / 128)) | (np.floor(hh / 128) != np.floor(np.roll(hh, 2, 1) / 128))
    xx, yy = np.meshgrid(c, c[::-1])
    wet = (np.abs(xx - sewer.middle(yy)) < 62) & (yy > sewer.Y0) & (yy < sewer.Y1)
    img[wet] = (58, 104, 128)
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
    out = ROOT / "src/levelshots"
    out.mkdir(parents=True, exist_ok=True)
    save = lambda q, name: q.resize((SIZE, SIZE), Image.LANCZOS).save(out / f"wf_falkenstein{name}.tga")
    for n, (k, _) in enumerate(LAYERS):
        q = im if k == 0 else ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(.5)).enhance(.5)      # inside: only the floor counts
        save(floor(q.copy(), k, False), f"_{n}_compass")
        q = floor(q.copy(), k)
        if k in BOX:
            floorplans.panel(q, SS, BOX[k])
        if k == 0:
            save(q, "_cc")                                              # the one picture for menus
        save(q, f"_{n}_cc")
    print(f"command map written, {len(LAYERS)} layers")


def floor(im, k, text=True):
    """Plan of one floor at the place of the building, with labels and a plate that names the floor."""
    x0, y0, x1, y1 = (round(v) for v in (*px(L.BX, L.BY + L.BL), *px(L.BX + L.BW, L.BY)))
    if k == -1:                                                         # the sewer between the brook and the server hall
        d = ImageDraw.Draw(im)
        for grow, col in ((14, "#35322e"), (0, "#b9c4c2")):
            for a, b, c, e in sewer.PASSAGE:
                d.rectangle((*px(a - grow, e + grow), *px(c + grow, b - grow)), fill=col)
    p = floorplans.marked(k, x1 - x0, 15 * SS if text else 0)
    im.paste(p, (x0, y0))
    if not text:
        return im
    d = ImageDraw.Draw(im)
    f, t = floorplans.font(26 * SS), floorplans.NAMES[k]
    w = d.textlength(t, font=f) + 14 * SS
    d.rounded_rectangle((x1 + 5 * SS, y0, x1 + 5 * SS + w, y0 + 34 * SS), 5 * SS, fill="#1f2320", outline="#c9a23a", width=2 * SS)
    d.text((x1 + 5 * SS + w / 2, y0 + 17 * SS), t, font=f, fill="#f0e6c8", anchor="mm")
    return im


if __name__ == "__main__":
    draw()
