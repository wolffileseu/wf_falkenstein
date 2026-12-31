"""Picture of the stains (textures/.../wear.tga) that tools/wear.py puts on walls and floors: photographs of ambientcg.com (CC0, see
CREDITS.md, fetched by tools/fetch_photos.py) with soft edges. Four runs from above, two damp walls, four floor stains."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from mapfmt import ROOT

SRC = ROOT / "build/downloads/ambientcg"
N = 1024


def load(name, box, size, kind="Color"):
    k = f"{name}_1K-JPG_"
    a = Image.open(SRC / name / f"{k}{kind}.jpg").convert("RGB" if kind == "Color" else "L").crop(box).resize(size, Image.LANCZOS)
    return np.asarray(a, float)


def side(w, e):
    x = np.arange(w)
    return np.clip(np.minimum(x, w - 1 - x) / e, 0, 1) ** 1.2


def rough(h, w, r, seed):
    n = gaussian_filter(np.random.default_rng(seed).random((h, w)), r)
    return (n - n.mean()) / n.std()


def main():
    out = np.zeros((N, N, 4))
    for i, (name, x) in enumerate((("Leaking001", 0), ("Leaking001", 560), ("Leaking004", 60), ("Leaking004", 540))):
        box = (x, 0, x + 440, 880)
        a = np.dstack([load(name, box, (256, 512)), load(name, box, (256, 512), "Opacity")])
        fade = np.clip((512 - np.arange(512)) / 90, 0, 1)[:, None]
        a[..., 3] *= side(256, 60)[None] * fade * .85
        out[:512, i * 256:i * 256 + 256] = a
    for i, name in enumerate(("Leaking007", "Leaking009")):
        box = (0, 100, 1024, 1024)
        a = np.dstack([load(name, box, (512, 256)), load(name, box, (512, 256), "Opacity")])
        a[..., 3] *= side(512, 90)[None] * np.clip(np.arange(256) / 40, 0, 1)[:, None] * .9
        out[512:768, i * 512:i * 512 + 512] = a
    yy, xx = np.mgrid[:256, :256] / 127.5 - 1
    for i, (name, col, k, seed) in enumerate((("SurfaceImperfections012", (30, 26, 22), .75, 3), ("SurfaceImperfections003", (44, 38, 30), .6, 5),
                                              ("SurfaceImperfections013", (24, 22, 20), .7, 8), ("SurfaceImperfections012", (52, 40, 28), .55, 13))):
        f = next(iter(sorted((SRC / name).glob("*_Opacity.jpg")) or sorted((SRC / name).glob("*.jpg"))))
        m = np.asarray(Image.open(f).convert("L").crop((i * 90, 200, i * 90 + 600, 800)).resize((256, 256), Image.LANCZOS), float)
        m = np.clip((m - np.percentile(m, 5)) / (np.percentile(m, 95) - np.percentile(m, 5) + 1), 0, 1)
        r = np.hypot(xx, yy) + .16 * rough(256, 256, 22, seed) + .05 * rough(256, 256, 6, seed + 1)
        blob = np.clip((.74 - r) / .22, 0, 1)
        ring = np.exp(-((r - .55) / .05) ** 2)                              # dried up from the edge inwards
        a = blob * (.45 + .55 * m) * k + ring * .22 * blob
        a *= np.clip((.97 - np.maximum(abs(xx), abs(yy))) / .1, 0, 1)
        out[768:, i * 256:i * 256 + 256] = np.dstack([np.broadcast_to(np.array(col, float) * 1., (256, 256, 3)), np.clip(a, 0, 1) * 255])
    # colour runs on below the transparent parts, else light seams appear in the small steps of the picture
    w = out[..., 3:] / 255 + 1e-4
    for y0, y1, n in ((0, 512, 4), (512, 768, 2), (768, 1024, 4)):
        for i in range(n):
            q = np.s_[y0:y1, i * N // n:(i + 1) * N // n]
            soft = gaussian_filter(out[q][..., :3] * w[q], (12, 12, 0)) / gaussian_filter(w[q], (12, 12, 0))
            out[q][..., :3] = out[q][..., :3] * np.clip(w[q] * 4, 0, 1) + soft * (1 - np.clip(w[q] * 4, 0, 1))
    Image.fromarray(np.clip(out, 0, 255).astype("u1"), "RGBA").save(ROOT / "src/textures/wf_falkenstein/wear.tga", compression="tga_rle")


if __name__ == "__main__":
    main()
