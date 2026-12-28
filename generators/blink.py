"""LEDs that blink one by one. Every connected light spot of a glow picture gets its own
pattern over FRAMES pictures (shader: animMap); the lights are darkened in the base picture.
Usage: blink.py        (after blender/racks.py)"""
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, find_objects, label

from mapfmt import ROOT

MOD = ROOT / "src/models/mapobjects/wf_falkenstein"
FRAMES = 8


def frames(glow, out, seed):
    """Steady lamps, slow blinkers and busy network / disk lights; big displays stay on."""
    a = np.asarray(glow.convert("RGB")).astype(np.float32)
    lab, n = label(a.max(2) > 40, np.ones((3, 3)))
    size = np.bincount(lab.ravel(), minlength=n + 1)
    rng = np.random.default_rng(seed)
    on = np.ones((FRAMES, n + 1), np.float32)
    big = size > a.shape[0] * a.shape[1] / 6000
    word, k = label(binary_dilation(a.max(2) > 40, np.ones((1, 5))))               # letters of a display belong together and stay on
    wide = [s[1].stop - s[1].start > 16 for s in find_objects(word)]
    for i, s in enumerate(find_objects(lab), 1):
        big[i] |= wide[word[s][lab[s] == i][0] - 1]
    for i in range(1, n + 1):
        kind = 0 if big[i] else rng.choice(3, p=(0.3, 0.2, 0.5))
        if kind == 1:
            on[:, i] = np.roll(np.repeat([1, 0.05], FRAMES // 2), rng.integers(FRAMES))
        elif kind == 2:
            on[:, i] = np.where(rng.random(FRAMES) < 0.55, 1, 0.05)
    for f in range(FRAMES):
        q = a * on[f][lab][..., None]
        im = Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)
        q = np.clip(np.asarray(im).astype(np.float32) * 1.35, 0, 255).astype(np.uint8)
        Image.fromarray(q).save(out.parent / f"{out.name}_{f}.jpg", quality=93, subsampling=0)
    return n


def darken(base, glow):
    a = np.asarray(base.convert("RGB")).astype(np.float32)
    m = binary_dilation(np.asarray(glow.convert("RGB")).max(2) > 40, iterations=1)
    a[m] *= 0.3
    return Image.fromarray(a.astype(np.uint8))


if __name__ == "__main__":
    for i, n in enumerate(("rack_a", "rack_b")):
        b, g = Image.open(MOD / f"{n}.tga"), Image.open(MOD / f"{n}_glow.tga")
        darken(b, g).save(MOD / f"{n}_off.tga")
        print(n, frames(g, MOD / f"{n}_led", 20 + i), "lights")
