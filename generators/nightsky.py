"""The night sky: a box of six pictures with moon, stars and haze, and a layer of clouds that drifts in front of it.
Writes src/env/wf_falkenstein/night_*.tga and the cloud pictures. Run again after a change; the shader is in shaders.py."""
import math

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from mapfmt import ROOT

SIZE = 512
MOON = (215, 33)                            # direction, height above the horizon: the light of q3map_sunExt comes from the same side
MOON_R = math.radians(3.3)                  # a dozen times the real one, as in films; the real one is a dot at this field of view
# face -> view direction of the middle, right, up (seen from inside)
FACES = {"rt": ((1, 0, 0), (0, -1, 0), (0, 0, 1)), "lf": ((-1, 0, 0), (0, 1, 0), (0, 0, 1)),
         "bk": ((0, 1, 0), (1, 0, 0), (0, 0, 1)), "ft": ((0, -1, 0), (-1, 0, 0), (0, 0, 1)),
         "up": ((0, 0, 1), (0, -1, 0), (-1, 0, 0)), "dn": ((0, 0, -1), (0, -1, 0), (1, 0, 0))}


def noise3(seed, size=48):
    """Smooth noise in space: no seam between the faces."""
    g = gaussian_filter(np.random.default_rng(seed).normal(size=(size,) * 3), 1.1, mode="wrap")
    g = (g - g.min()) / (g.max() - g.min())
    return lambda p, f: map_coordinates(g, ((p * f + 7.3) % size).reshape(-1, 3).T, order=1, mode="grid-wrap").reshape(p.shape[:-1])


def fbm(n, p, f, octaves=5):
    return sum(n(p, f * 2 ** o) * .5 ** o for o in range(octaves)) / sum(.5 ** o for o in range(octaves))


def moon_face(u, v):
    """The disc: seas, craters with rays; u, v from -1 to 1."""
    rng = np.random.default_rng(11)
    r2 = u * u + v * v
    w = np.sqrt(np.clip(1 - r2, 0, 1))
    p = np.stack([u, v, w], -1)
    n = noise3(5)
    sea = np.clip((fbm(n, p, 5, 4) - .5) * 5 + .35 - .55 * u, 0, 1)
    c = .86 - .36 * gaussian_filter(sea, 1) + .16 * (fbm(n, p, 24, 3) - .5)
    for _ in range(70):
        a, d, s = rng.uniform(0, 6.28), math.sqrt(rng.uniform(0, .9)), rng.uniform(.02, .07) * (1 + (rng.random() < .1))
        q = np.hypot(u - d * math.cos(a), v - d * math.sin(a)) / s
        c += .10 * np.exp(-((q - 1) / .22) ** 2) - .09 * np.exp(-(q / .7) ** 2)
    for x, y, s in ((-.12, -.68, .055), (-.32, .12, .05), (-.62, .2, .035)):          # the three bright craters with rays
        dx, dy = u - x, v - y
        q, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        c += .22 * np.exp(-q / (s * 2.2)) + .10 * np.exp(-q / (s * 7)) * (np.cos(a * 9 + 2 * np.sin(a * 4)) > .55)
    light = np.clip(.25 + .95 * (.80 * w - .52 * u + .12 * v), 0, 1)                   # a little before full moon
    return np.clip(c, 0, 1.05) * light * .88


def box():
    yaw, el = (math.radians(a) for a in MOON)
    m = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
    right = np.cross(m, (0, 0, 1)); right /= np.linalg.norm(right)
    up = np.cross(right, m)
    n, rng = noise3(3), np.random.default_rng(21)
    stars = rng.normal(size=(1500, 3)); stars /= np.linalg.norm(stars, axis=1)[:, None]
    stars = stars[stars[:, 2] > .05]
    power = rng.pareto(2.2, len(stars)) * .16 + .10
    out = ROOT / "src/env/wf_falkenstein"
    out.mkdir(parents=True, exist_ok=True)
    k = (np.arange(SIZE) + .5) / SIZE * 2 - 1
    for name, (f, r, t) in FACES.items():
        f, r, t = (np.array(q, float) for q in (f, r, t))
        d = f + k[None, :, None] * r - k[:, None, None] * t
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        h = np.clip(d[..., 2], 0, 1)[..., None]
        c = np.array([.088, .106, .140]) * (1 - h) ** 5 + np.array([.050, .064, .096]) * ((1 - h ** .55) - (1 - h) ** 5).clip(0) + np.array([.016, .023, .046]) * h ** .55
        ang = np.arccos(np.clip(d @ m, -1, 1))
        veil = fbm(n, d, 6)[..., None]
        c = c * (.75 + .5 * veil)
        s = np.zeros((SIZE, SIZE, 3))
        q = stars @ f
        for p, w, tint in zip(stars[q > .5], power[q > .5], rng.uniform(-.12, .12, (q > .5).sum())):
            p = p / (p @ f)
            x, y = (p @ r + 1) / 2 * SIZE - .5, (1 - p @ t) / 2 * SIZE - .5
            i, j = int(round(y)), int(round(x))
            if 0 <= i < SIZE and 0 <= j < SIZE:
                s[i, j] += min(w, .9) * np.array([1 + tint, 1, 1 - tint])
        c = c + (s + gaussian_filter(s, (.6, .6, 0)) * .8) * np.clip(h * 4, 0, 1)
        glow = .30 * np.exp(-ang / .055) + .10 * np.exp(-ang / .20)
        c = c + glow[..., None] * np.array([.80, .90, 1.05]) * (.7 + .6 * veil)
        u, v = d @ right / math.sin(MOON_R), d @ up / math.sin(MOON_R)
        edge = np.clip((MOON_R - ang) / (2 / SIZE) + .5, 0, 1)[..., None] * (d @ m > 0)[..., None]
        c = c * (1 - edge) + edge * moon_face(u, v)[..., None] * np.array([.97, .98, 1.0])
        Image.fromarray((np.clip(c, 0, 1) * 255 + rng.uniform(0, 1, c.shape)).clip(0, 255).astype("u1")).save(out / f"night_{name}.tga")


def clouds():
    """Two tiles with alpha: torn banks with a bright rim, and thin wisps. Darker than the sky in the thick parts, that gives them body."""
    for name, seed, cover, thick, soft in (("sky_clouds", 31, .40, .80, .46), ("sky_clouds2", 32, .50, .42, .42)):
        N = 512
        rng = np.random.default_rng(seed)
        fx, fy = np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None] * N
        k = np.hypot(fx, fy); k[0, 0] = 1
        def field(power, low):
            z = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * k ** -power * (k >= low)).real
            return (z - z.min()) / (z.max() - z.min())
        x, y = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
        w1, w2 = field(2.0, 2) - .5, field(2.0, 2) - .5                     # bend the field: torn edges instead of round blobs
        a = map_coordinates(field(1.75, 2), [x + 90 * w1, y + 90 * w2], order=1, mode="grid-wrap")
        q = np.quantile(a, cover)
        a = np.clip((a - q) / soft, 0, 1); a = a * a * (3 - 2 * a)
        body = gaussian_filter(a, 9, mode="wrap")
        lit = np.clip(gaussian_filter(a, 5, mode="wrap") - np.roll(gaussian_filter(a, 9, mode="wrap"), (7, 7), (0, 1)), -.3, .3)
        b = .088 + .10 * (1 - body) + .22 * lit
        rgb = np.dstack([b * .86, b * .97, b * 1.20])
        im = np.dstack([rgb, a * thick])
        Image.fromarray((np.clip(im, 0, 1) * 255).astype("u1"), "RGBA").save(ROOT / f"src/textures/wf_falkenstein/{name}.tga")


if __name__ == "__main__":
    box()
    clouds()
