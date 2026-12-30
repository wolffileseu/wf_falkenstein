"""Procedural, tileable textures for wf_falkenstein (TGA) and the shader file.

Every texture is a function returning a float RGB(A) array 0..1. Run directly to
regenerate all of them; a contact sheet goes to build/analysis/.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

import guardroom_tex
import testers_tex
from mapfmt import ROOT
from pictures import MODS, N_POSTERS, ORIGINALS, POSTERS

OUT = ROOT / "src" / "textures" / "wf_falkenstein"
REG = {}


def tex(fn):
    REG[fn.__name__] = fn
    return fn


def hexc(s):
    return np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


def noise(w, h, beta=1.8, seed=0, lo=0):
    """Periodic noise with a 1/f^beta spectrum, normalised to -1..1."""
    rng = np.random.default_rng(seed)
    fx, fy = np.fft.rfftfreq(w) * w, np.fft.fftfreq(h) * h
    f = np.hypot(fx[None, :], fy[:, None])
    f[0, 0] = 1
    amp = f ** (-beta / 1.0)
    amp[f < lo] = 0
    amp[0, 0] = 0
    n = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(h, w))) * amp, s=(h, w))
    return n / (np.abs(n).max() + 1e-9)


def flat(w, h, col):
    return np.ones((h, w, 3)) * (hexc(col) if isinstance(col, str) else np.array(col))


def mul(img, m):
    return img * m[..., None]


def lines(w, h, xs=(), ys=(), t=2, depth=0.45, light=0.12):
    """Panel joints: dark groove with a light edge; wraps around."""
    m = np.ones((h, w))
    for x in xs:
        for k in range(t):
            m[:, (x + k) % w] *= 1 - depth
        m[:, (x + t) % w] *= 1 + light
    for y in ys:
        for k in range(t):
            m[(y + k) % h, :] *= 1 - depth
        m[(y + t) % h, :] *= 1 + light
    return m


def speck(w, h, seed, n, amount):
    rng = np.random.default_rng(seed)
    m = np.ones((h, w))
    m[rng.integers(0, h, n), rng.integers(0, w, n)] = 1 - amount * rng.random(n)
    return m


def dirt_down(w, h, seed, amount=0.25):
    """Rain streaks: noise stretched vertically (periodic)."""
    n = noise(w, h, 1.0, seed)
    n = np.repeat(n[:1, :], h, 0) * 0.6 + noise(w, h, 1.6, seed + 1) * 0.4
    return 1 - amount * np.clip(n * 1.6, 0, 1)


def concrete(w, h, col, seed, big=0.10, fine=0.05):
    return mul(flat(w, h, col), (1 + big * noise(w, h, 1.7, seed)) * (1 + fine * noise(w, h, 0.35, seed + 1)) * speck(w, h, seed, w * h // 700, 0.3))


# --- structure ------------------------------------------------------------------
@tex
def ext_concrete():
    i = concrete(512, 512, "#66707c", 1)
    m = lines(512, 512, (0, 256), (0, 256), 3)
    for x in (32, 224, 288, 480):
        for y in (32, 224, 288, 480):
            yy, xx = np.ogrid[:512, :512]
            r = np.hypot(xx - x, yy - y)
            m[r < 6] *= 0.6
            m[(r >= 6) & (r < 7.5)] *= 1.1
    return mul(mul(i, m), dirt_down(512, 512, 5, 0.28))


@tex
def ext_siding():
    """Horizontal metal cladding: eight boards, 16 units each, with a shadow gap and staggered butt joints."""
    h = 512
    i = mul(flat(h, h, "#64788f"), 1 + 0.05 * noise(h, h, 1.6, 301) + 0.04 * noise(h, h, 0.3, 302))
    yy = np.arange(h) % 64
    shade = np.where(yy < 5, 0.3, np.where(yy < 9, 1.35, 1.04 - 0.12 * yy / 64))
    i = mul(i, np.repeat(shade[:, None], h, 1))
    tint = np.random.default_rng(303).uniform(0.94, 1.06, 16)
    m = np.ones((h, h))
    for b in range(8):
        x = (b * 197) % 512
        m[b * 64 + 4:b * 64 + 64] *= tint[b]
        m[b * 64 + 4:b * 64 + 64, x:x + 2] *= 0.55
        for q in (x + 10, x - 10):
            m[b * 64 + 30:b * 64 + 34, q % 512:q % 512 + 4] *= 0.7
    return mul(mul(i, m), dirt_down(h, h, 304, 0.16))


@tex
def frame_white():
    return metal("#b9bdc0", 310)


@tex
def panel_red():
    return metal("#a81814", 311)


@tex
def panel_blue():
    return metal("#7f94a8", 312)


@tex
def panel_cream():
    return metal("#b3a67c", 313)


@tex
def wc_tile():
    """Wall tiles 60 x 30 cm (24 x 12 units), light grey glaze, half offset."""
    w, h = 384, 384
    i = mul(flat(w, h, "#c3c8c8"), 1 + 0.02 * noise(w, h, 1.6, 320))
    m = np.ones((h, w))
    rng = np.random.default_rng(321)
    for r in range(8):
        for c in range(4):
            x = (c * 96 + (r % 2) * 48) % w
            m[r * 48:r * 48 + 48, x:x + 96] *= rng.uniform(0.95, 1.03)
            if x + 96 > w:
                m[r * 48:r * 48 + 48, :x + 96 - w] *= rng.uniform(0.95, 1.03)
            m[r * 48:r * 48 + 48, x:x + 2] = 0.62
        m[r * 48:r * 48 + 2, :] = 0.62
        m[r * 48 + 2:r * 48 + 4, :] *= 1.1
    return mul(i, m)


@tex
def wc_floor():
    i = concrete(512, 512, "#4c5054", 322, 0.1, 0.03)
    m = np.kron(1 + 0.05 * np.random.default_rng(323).normal(size=(4, 4)), np.ones((128, 128)))
    return mul(mul(i, m), lines(512, 512, range(0, 512, 128), range(0, 512, 128), 2, 0.4, 0.05))


@tex
def hpl_blue():
    return mul(flat(256, 256, "#24405f"), 1 + 0.03 * noise(256, 256, 0.6, 324) + 0.04 * noise(256, 256, 1.8, 325))


@tex
def hpl_wood():
    n = noise(256, 256, 1.1, 326)
    yy, xx = np.mgrid[0:256, 0:256]
    grain = np.sin((xx + 9 * noise(256, 256, 2.0, 327)) * 2 * np.pi / 16) * 0.05 + 0.06 * np.repeat(noise(256, 256, 0.4, 328)[:1], 256, 0)
    return mul(flat(256, 256, "#8a6a47"), 1 + grain + 0.04 * n)


def cubicle_door(img, free):
    """Leaf 48 x 73 units with edge, hinges and the occupied / vacant indicator."""
    i = np.kron(img, np.ones((1, 1, 1)))
    i = np.concatenate([i, i], 0)
    m = np.ones((512, 256))
    m[:4], m[-4:], m[:, :4], m[:, -4:] = 0.55, 0.55, 0.55, 0.55
    i = mul(i, m)
    im = Image.fromarray((np.clip(i, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for y in (70, 420):
        d.rounded_rectangle((3, y, 22, y + 26), 3, fill="#8d9296", outline="#55595c")
    d.ellipse((220, 240, 246, 266), fill="#a3a8ab", outline="#5a5e61", width=2)
    d.pieslice((225, 245, 241, 261), 180, 360, fill="#2c8a45" if free else "#a01c18")
    return np.asarray(im, float) / 255


@tex
def hpl_blue_door():
    return cubicle_door(hpl_blue(), True)


@tex
def hpl_blue_door_busy():
    return cubicle_door(hpl_blue(), False)


@tex
def hpl_wood_door():
    return cubicle_door(hpl_wood(), True)


@tex
def ext_plinth():
    return mul(mul(concrete(512, 512, "#474d55", 9, 0.16), lines(512, 512, (0,), (0,), 3)), dirt_down(512, 512, 11, 0.35))


@tex
def ext_trim():
    return mul(concrete(256, 256, "#3b424c", 12, 0.06, 0.03), lines(256, 256, (), (0, 128), 2, 0.3))


@tex
def int_wall():
    # 512 px high = 256 units; skirting is a separate brush where needed
    return mul(mul(concrete(512, 512, "#8d8a83", 20, 0.05, 0.025), lines(512, 512, (0,), (), 2, 0.18, 0.05)), dirt_down(512, 512, 21, 0.08))


@tex
def int_white():
    return mul(concrete(512, 512, "#b9bcbd", 24, 0.035, 0.015), lines(512, 512, (0, 256), (0, 256), 2, 0.2, 0.04))


@tex
def int_concrete():
    i = concrete(512, 512, "#77756f", 28, 0.14, 0.05)
    return mul(mul(i, lines(512, 512, (0,), (0, 256), 2, 0.35)), dirt_down(512, 512, 29, 0.2))


@tex
def floor_tile():
    i = concrete(512, 512, "#75787b", 32, 0.08, 0.02)
    m = np.kron(1 + 0.05 * np.random.default_rng(3).normal(size=(4, 4)), np.ones((128, 128)))
    return mul(mul(i, m), lines(512, 512, range(0, 512, 128), range(0, 512, 128), 3, 0.35, 0.06))


@tex
def floor_lino():
    return mul(flat(256, 256, "#56606a"), 1 + 0.05 * noise(256, 256, 1.2, 36) + 0.07 * noise(256, 256, 0.1, 37))


@tex
def floor_raised():
    # 512 px = 128 units: 2 x 2 raised floor tiles, one of them perforated
    i = concrete(512, 512, "#8a9096", 40, 0.05, 0.03)
    m = lines(512, 512, (0, 256), (0, 256), 5, 0.55, 0.12)
    for x in range(28, 236, 20):
        for y in range(28, 236, 20):
            m[y:y + 9, x:x + 9] = 0.15
            m[y + 9, x:x + 9] = 1.2
    for cx in (10, 246, 266, 502):
        for cy in (10, 246, 266, 502):
            m[cy - 3:cy + 3, cx - 3:cx + 3] = 0.45
    return mul(i, m)


@tex
def floor_concrete():
    return mul(concrete(512, 512, "#64635f", 44, 0.2, 0.05), lines(512, 512, (0,), (0,), 3, 0.4))


@tex
def floor_carpet():
    n = noise(256, 256, 0.05, 48)
    i = mul(flat(256, 256, "#3a4350"), 1 + 0.35 * n)
    return mul(i, lines(256, 256, (0, 128), (0, 128), 1, 0.25, 0.0))


@tex
def ceil_panel():
    i = mul(flat(512, 512, "#a3a5a4"), 1 + 0.03 * noise(512, 512, 1.5, 52))
    m = speck(512, 512, 53, 9000, 0.35)
    for k in (0, 256):
        m[:, k:k + 8] = 1.12
        m[k:k + 8, :] = 1.12
        m[:, k + 8] = 0.5
        m[k + 8, :] = 0.5
    return mul(i, m)


@tex
def ceil_concrete():
    return mul(concrete(512, 512, "#55544f", 56, 0.12, 0.05), lines(512, 512, range(0, 512, 64), (), 1, 0.25, 0.05))


@tex
def stair_step():
    i = concrete(256, 256, "#7a7a78", 60, 0.1, 0.04)
    return i


@tex
def roof_felt():
    i = mul(flat(512, 512, "#3b3d40"), (1 + 0.2 * noise(512, 512, 1.5, 64)) * (1 + 0.25 * noise(512, 512, 0.1, 65)))
    return mul(i, lines(512, 512, (), (0, 256), 3, 0.35, 0.2))


@tex
def pyramid_tile():
    w = h = 512
    i = concrete(w, h, "#8b8f94", 68, 0.08, 0.04)
    m = np.ones((h, w))
    rng = np.random.default_rng(5)
    for r in range(8):
        off = 64 if r % 2 else 0
        m[r * 64:r * 64 + 3, :] *= 0.45
        m[r * 64 + 3, :] *= 1.15
        for c in range(4):
            x0 = (off + c * 128) % w
            ids = (np.arange(128) + x0) % w
            m[r * 64 + 4:(r + 1) * 64][:, ids] *= 1 + 0.08 * rng.normal()
            m[r * 64:(r + 1) * 64][:, ids[:3]] *= 0.5
    return mul(mul(i, m), dirt_down(w, h, 69, 0.2))


# --- metal ------------------------------------------------------------------------
def metal(col, seed, w=256, h=256, scr=0.08):
    n = noise(w, h, 0.5, seed)
    brushed = np.repeat(noise(w, h, 0.3, seed + 1)[:, :1], w, 1)
    return mul(flat(w, h, col), 1 + scr * n + 0.05 * brushed + 0.1 * noise(w, h, 1.8, seed + 2))


@tex
def metal_dark():
    return metal("#40454f", 80)


@tex
def metal_light():
    return metal("#868d95", 84)


@tex
def metal_yellow():
    i = metal("#c9a50a", 88)
    chip = noise(256, 256, 1.2, 89) > 0.55
    i[chip] = hexc("#4b4a45")
    return i


@tex
def metal_red():
    """Pipes of the fire suppression."""
    return metal("#b01410", 90)


@tex
def hazard():
    yy, xx = np.mgrid[:256, :256]
    s = ((xx + yy) // 64) % 2
    i = np.where(s[..., None] == 0, hexc("#d3ab10"), hexc("#1b1b1c"))
    return mul(i, 1 + 0.12 * noise(256, 256, 0.8, 92))


@tex
def metal_grate():
    i = metal("#6b7078", 96)
    a = np.zeros((256, 256))
    for k in range(0, 256, 32):
        a[:, k:k + 7] = 1
        a[k:k + 5, :] = 1
    m = np.ones((256, 256))
    m[:, ::32] = 1.3
    return np.dstack([mul(i, m), a])


@tex
def fence():
    # 256 px = 128 units, diamond mesh of 16 units
    n = 256
    yy, xx = np.mgrid[:n, :n]
    d1 = np.abs(((xx + yy) % 32) - 16)
    d2 = np.abs(((xx - yy) % 32) - 16)
    a = ((d1 > 13.4) | (d2 > 13.4)).astype(float)
    i = flat(n, n, "#9aa0a6") * (0.8 + 0.3 * (((xx + yy) // 16) % 2))[..., None]
    return np.dstack([i, a])


@tex
def razorwire():
    w, h = 512, 128
    im = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(im)
    for k in range(-1, 17):
        cx = k * 64 + 32
        d.ellipse((cx - 62, 22, cx + 62, 234), outline=255, width=5)
        for t in np.linspace(0, 2 * np.pi, 11):
            x, y = cx + 62 * np.cos(t), 128 + 106 * np.sin(t)
            d.line((x - 9, y - 5, x + 9, y + 5), fill=255, width=4)
    for y in (60, 128, 196):
        d.line((0, y, w * 2, y), fill=255, width=3)
    a = np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0
    return np.dstack([flat(w, h, "#a7adb3"), np.clip(a * 1.6, 0, 1)])


@tex
def door_metal():
    i = metal("#59636f", 100, 256, 512, 0.05)
    m = np.ones((512, 256))
    m[:, :6] = m[:, -6:] = 0.5
    m[:6] = m[-6:] = 0.5
    for a, b in ((40, 236), (276, 472)):
        m[a:b, 36:220] *= 0.88
        m[a:a + 3, 36:220] = 0.5
        m[b - 3:b, 36:220] = 1.3
    i = mul(i, m)
    i[250:262, 190:232] = hexc("#b9bdc0")
    i[240:272, 226:236] = hexc("#8d9194")
    return i


@tex
def door_wood():
    n = np.repeat(noise(256, 8, 1.0, 104), 64, 0)
    i = mul(flat(256, 512, "#7a5c3c"), 1 + 0.12 * n + 0.08 * noise(256, 512, 0.6, 105))
    m = np.ones((512, 256))
    m[:, :5] = m[:, -5:] = 0.55
    m[:5] = 0.55
    i = mul(i, m)
    i[250:260, 196:234] = hexc("#b9bdc0")
    return i


@tex
def door_glass():
    i = flat(256, 512, "#9fc4cf")
    a = np.full((512, 256), 0.22)
    a[:, :14] = a[:, -14:] = 1
    a[:18] = a[-18:] = 1
    i[a == 1] = hexc("#5a626b")
    i[236:276, :] = hexc("#c2271f")
    a[236:276, 14:-14] = 0.7
    return np.dstack([i, a])


@tex
def glass():
    n = noise(256, 256, 1.6, 108)
    yy, xx = np.mgrid[:256, :256]
    s = np.clip(np.cos((xx + yy) / 256 * 2 * np.pi) * 0.5 + 0.2, 0, 1)
    return np.dstack([flat(256, 256, "#8fb0bd"), 0.16 + 0.1 * s + 0.04 * n])


@tex
def wood_plank():
    n = np.repeat(noise(256, 32, 0.9, 112), 8, 0)
    return mul(mul(flat(256, 256, "#6e5a41"), 1 + 0.25 * n), lines(256, 256, (), range(0, 256, 64), 3, 0.6, 0.1))


# --- ground -----------------------------------------------------------------------
@tex
def asphalt():
    i = mul(flat(512, 512, "#3d3f42"), (1 + 0.22 * noise(512, 512, 0.15, 120)) * (1 + 0.25 * noise(512, 512, 1.7, 121)))
    return i


@tex
def yard_concrete():
    return mul(concrete(512, 512, "#5b5e61", 124, 0.2, 0.09), lines(512, 512, (0,), (0,), 3, 0.5))


@tex
def grass():
    g = noise(512, 512, 0.45, 128)
    b = noise(512, 512, 1.8, 129)
    i = flat(512, 512, "#38461f") * (1 + 0.55 * g + 0.25 * b)[..., None]
    i[..., 0] *= 1 + 0.35 * np.clip(b, 0, 1)
    return i


@tex
def dirt():
    return mul(flat(512, 512, "#4a3d2b"), 1 + 0.35 * noise(512, 512, 1.3, 132) + 0.3 * noise(512, 512, 0.3, 133))


@tex
def path():
    """Trodden gravel path, clearly lighter than the grass."""
    a = mul(flat(512, 512, "#8f8368"), 1 + 0.18 * noise(512, 512, 1.5, 231) + 0.22 * noise(512, 512, 0.3, 232))
    return mul(a, speck(512, 512, 233, 900, 0.45))


@tex
def rock():
    a = noise(512, 512, 1.5, 136)
    r = 1 - np.abs(noise(512, 512, 1.35, 137))
    gx = np.roll(a, 2, 1) - np.roll(a, -2, 1)
    return mul(flat(512, 512, "#5a564f"), np.clip(0.55 + 0.5 * r ** 3 + 2.6 * gx + 0.2 * noise(512, 512, 0.4, 138), 0.15, 1.6))


# --- racks (512 px high = 144 units is set through fit / scale) --------------------
def rack_base(seed, back=False):
    """Three 42U cabinets, 512 x 512."""
    w = h = 512
    rng = np.random.default_rng(seed)
    i = flat(w, h, "#24272c")
    for c in range(3):
        x0 = c * 171
        i[:, x0:x0 + 8] = hexc("#3a3f46")
        i[:, x0 + 163:x0 + 171] = hexc("#33383e")
        y = 14
        while y < 490:
            u = int(rng.choice([1, 1, 2, 2, 4]))
            hh = u * 11
            if y + hh > 496:
                break
            shade = rng.uniform(0.75, 1.25)
            i[y:y + hh - 2, x0 + 12:x0 + 159] = hexc("#2f343a") * shade
            i[y, x0 + 12:x0 + 159] = hexc("#59616b") * shade
            if back:
                for f in range(x0 + 20, x0 + 150, 26):
                    i[y + 2:y + hh - 3, f:f + 14] *= 0.45
            else:
                i[y + 3:y + hh - 4:3, x0 + 18:x0 + 110] *= 0.55
            y += hh
    i[:10] = hexc("#3a3f46")
    i[-12:] = hexc("#1a1c1f")
    return mul(i, 1 + 0.05 * noise(w, h, 0.4, seed))


def leds(seed, colors, density):
    rng = np.random.default_rng(seed)
    g = np.zeros((512, 512, 3))
    for c in range(3):
        for y in range(20, 488, 11):
            for x in range(c * 171 + 118, c * 171 + 156, 7):
                if rng.random() < density:
                    g[y:y + 3, x:x + 3] = hexc(colors[rng.integers(len(colors))])
    im = Image.fromarray((g * 255).astype(np.uint8))
    glow = np.asarray(im.filter(ImageFilter.GaussianBlur(3))) / 255.0
    return np.clip(g + glow * 1.5, 0, 1)


@tex
def rack_side():
    i = metal("#2c3036", 158, 512, 512, 0.04)
    return mul(i, lines(512, 512, (0, 171, 342), (0,), 4, 0.5, 0.25))


@tex
def rack_bulkhead():
    i = metal("#4a5058", 160, 512, 256, 0.04)
    return mul(i, lines(512, 256, (0, 171, 342), (0, 128), 3, 0.45, 0.2))


# --- lights -----------------------------------------------------------------------
def lamp(col, tubes=2):
    i = flat(256, 64, "#d8dcdf")
    m = np.full((64, 256), 0.55)
    for t in range(tubes):
        c = int((t + 0.5) * 64 / tubes)
        m += np.exp(-((np.arange(64) - c) / 6.0) ** 2)[:, None]
    m[:, :8] = m[:, -8:] = 0.3
    m[:3] = m[-3:] = 0.3
    return np.clip(i * m[..., None] * hexc(col), 0, 1)


for _n, _c in (("light_white", "#ffffff"), ("light_cold", "#bfe6ff"), ("light_hot", "#ff8a4a"), ("light_red", "#ff2a1a"),
               ("light_yellow", "#ffd070"), ("light_warm", "#ffe9c4")):
    REG[_n] = (lambda c: lambda: lamp(c))(_c)


def text(d, xy, s, size, fill, anchor="mm"):
    d.text(xy, s, fill=fill, font=ImageFont.load_default(size), anchor=anchor)


def painted(base, fn):
    """Draw on a float image with PIL and return it as float again."""
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    fn(ImageDraw.Draw(im), im)
    return np.asarray(im) / 255.0


@tex
def gate():
    i = metal("#4b545f", 200, 512, 512, 0.05)
    m = lines(512, 512, range(0, 512, 64), (), 3, 0.4, 0.25)
    m[:, :18] = m[:, -18:] = 1.2
    m[:18] = m[-18:] = 1.2
    i = mul(mul(i, m), dirt_down(512, 512, 201, 0.35))
    h = hazard()
    i[400:448, 18:-18] = np.tile(h, (1, 2, 1))[:48, 18:-18] * 0.85

    def f(d, im):
        d.rectangle((150, 150, 362, 262), fill="#d8d8d4", outline="#b01414", width=8)
        text(d, (256, 185), "RESTRICTED AREA", 22, "#b01414")
        text(d, (256, 220), "SPERRBEREICH", 26, "#222222")
    return painted(i, f)


@tex
def door_security():
    i = metal("#6a727b", 204, 256, 512, 0.05)
    m = np.ones((512, 256))
    for y in range(0, 512, 128):
        m[y:y + 4] = 0.5
        m[y + 4:y + 6] = 1.25
    m[:, :8] = m[:, -8:] = 0.55
    i = mul(i, m)
    i[232:280] = np.asarray(hazard())[:48]

    def f(d, im):
        d.rectangle((168, 300, 222, 372), fill="#22262b", outline="#9aa2aa", width=2)
        d.rectangle((178, 310, 212, 322), fill="#e02018")
        for a in range(3):
            for b in range(3):
                d.rectangle((179 + a * 12, 330 + b * 12, 187 + a * 12, 338 + b * 12), fill="#8d959c")
        for x in (20, 236):
            for y in (20, 148, 276, 404, 492):
                d.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#3d434a", outline="#a0a7ae")
    return painted(i, f)


def reader_face(ok):
    i = metal("#2b3036", 208, 128, 256, 0.03)

    def f(d, im):
        d.rectangle((3, 3, 124, 252), outline="#7d868f", width=3)
        c = "#28e060" if ok else "#ff2a18"
        d.rectangle((18, 18, 110, 62), fill="#0b1512", outline=c, width=2)
        text(d, (64, 40), "OPEN" if ok else "LOCKED", 22, c)
        d.rectangle((18, 80, 110, 88), fill="#050505", outline="#69727b")
        for a in range(3):
            for b in range(4):
                d.rectangle((22 + a * 30, 110 + b * 32, 44 + a * 30, 134 + b * 32), fill="#79828b", outline="#1a1d20")
    return painted(i, f)


@tex
def reader():
    return reader_face(False)


@tex
def reader_hacked():
    i = reader_face(True)

    def f(d, im):
        rng = np.random.default_rng(3)
        for c in ("#e03020", "#30a0ff", "#f0d020", "#30c050"):
            y = rng.integers(90, 240)
            d.line([(0, y), (40, y + rng.integers(-30, 30)), (84, y + rng.integers(-30, 30)), (128, y + rng.integers(-30, 30))], fill=c, width=5)
    return painted(i, f)


@tex
def power_panel():
    i = metal("#59626b", 212, 512, 512, 0.04)

    def f(d, im):
        for k in range(2):
            x = k * 256
            d.rectangle((x + 8, 10, x + 248, 500), outline="#23272b", width=5)
            d.polygon([(x + 128, 40), (x + 178, 126), (x + 78, 126)], fill="#f2c500", outline="#111111")
            d.line([(x + 134, 62), (x + 118, 92), (x + 138, 90), (x + 122, 118)], fill="#111111", width=6)
            for r in range(3):
                for c in range(4):
                    a, b = x + 30 + c * 52, 160 + r * 76
                    d.rectangle((a, b, a + 36, b + 54), fill="#1e2226", outline="#9aa2aa")
                    d.rectangle((a + 12, b + 8, a + 24, b + 30), fill="#d02018" if (r + c + k) % 3 else "#20b048")
            text(d, (x + 128, 440), "SECURITY POWER", 24, "#e6e6e0")
            text(d, (x + 128, 470), f"FEED {'AB'[k]}", 20, "#f2c500")
    return painted(i, f)


def term_face(rows, frac=None, tick=0):
    """Terminal screen; frac draws the progress bar, tick moves its highlight."""
    i = metal("#30353b", 216, 256, 256, 0.03)

    def f(d, im):
        d.rectangle((12, 12, 243, 190), fill="#04120a", outline="#7d868f", width=4)
        for k, (r, c) in enumerate(rows):
            text(d, (24, 34 + k * 24), r, 15, c, "lm")
        if frac is not None:
            d.rectangle((24, 142, 232, 176), outline="#40f080", width=2)
            w = int(200 * frac)
            for x in range(0, w, 10):
                d.rectangle((28 + x, 146, 28 + min(x + 7, w), 172), fill="#c8ffd8" if (x // 10 + tick) % 4 == 0 else "#28c060")
            text(d, (232, 130), f"{int(frac * 100)} %", 17, "#c8ffd8", "rm")
        d.rectangle((40, 206, 216, 240), fill="#0a0b0c", outline="#b0b7be", width=3)
        d.rectangle((50, 218, 206, 226), fill="#000000" if frac is None else "#20d060")
    return painted(i, f)


GR, YE = "#40f080", "#ffd040"


def term_idle(on):
    return term_face([("UPLINK TERMINAL", GR), ("DISH ......... LOCKED ON", GR), ("CARRIER ...... OK", GR), ("TAPE DRIVE ... EMPTY", GR), ("", GR),
                      ("> INSERT MASTER TAPES <" if on else "", YE)])


@tex
def terminal():
    return term_idle(True)


@tex
def terminal_b():
    return term_idle(False)


def _progress(n, t):
    dots = "." * (t % 4)
    return lambda: term_face([("UPLINK TERMINAL", GR), (f"SENDING TAPE {n // 2 + 1} OF 3 {dots}", YE), ("CARRIER ...... OK", GR), (f"BLOCK {n * 1712 + t * 37 + 208:06d}", GR)],
                             n / 6 + 0.02 + t * 0.035, t)


for _n in range(6):
    for _t in range(4):
        REG[f"term_p{_n}" + (f"_{_t}" if _t else "")] = _progress(_n, _t)


@tex
def term_done():
    return term_face([("UPLINK TERMINAL", GR), ("", GR), ("TRANSMISSION COMPLETE", "#c8ffd8"), ("ALL TAPES RECEIVED", GR)], 1.0)


@tex
def grate_lock():
    """Lock case of the sewer grate: worn steel, keyhole, four screws, rust from the edges."""
    n = noise(128, 128, 2.2, 77)[..., None]
    i = metal("#5b5650", 76, 128, 128, 0.10)
    yy, xx = np.mgrid[:128, :128]
    e = np.clip(1 - np.minimum(np.minimum(xx, 127 - xx), np.minimum(yy, 127 - yy)) / 34, 0, 1)[..., None]
    k = np.clip(e * 0.9 + (n - n.min()) / (np.ptp(n) + 1e-6) * 0.75 - 0.45, 0, 1)
    i = i * (1 - k) + np.array([0.36, 0.20, 0.11]) * (0.75 + 0.5 * (n - n.min()) / (np.ptp(n) + 1e-6)) * k

    def f(d, im):
        d.rectangle((3, 3, 124, 124), outline="#2a2420", width=3)
        d.rectangle((40, 30, 88, 104), fill="#4a443d", outline="#241f1b", width=2)
        d.line([(42, 32), (86, 32)], fill="#8a8274", width=2)
        d.ellipse((55, 48, 73, 66), fill="#0c0a09")
        d.polygon([(60, 60), (68, 60), (72, 88), (56, 88)], fill="#0c0a09")
        for x, y in ((16, 16), (112, 16), (16, 112), (112, 112)):
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill="#6d665c", outline="#201b17")
            d.line([(x - 4, y - 3), (x + 4, y + 3)], fill="#201b17", width=2)
    return painted(i, f)


@tex
def bypass_box():
    """Improvised box the engineer wires to the card reader."""
    i = metal("#c9a50a", 88, 128, 128, 0.05)

    def f(d, im):
        d.rectangle((6, 6, 121, 121), outline="#2a2a28", width=4)
        d.rectangle((16, 16, 112, 48), fill="#0b1512", outline="#111111", width=2)
        text(d, (64, 32), "BYPASS", 20, "#30ff70")
        for k, c in enumerate(("#e03020", "#30a0ff", "#f0d020", "#30c050")):
            d.ellipse((20 + k * 24, 60, 36 + k * 24, 76), fill="#1a1a1a", outline="#666666")
            d.line([(28 + k * 24, 68), (22 + k * 26, 96), (30 + k * 22, 127)], fill=c, width=5)
    return painted(i, f)


@tex
def cctv_live():
    """Overlay on the live picture: scan lines, dark edge, REC mark (with alpha)."""
    w, h = 512, 320
    a = np.zeros((h, w))
    a[::4] = 0.22
    yy, xx = np.mgrid[:h, :w]
    a = np.clip(a + 0.6 * np.clip(np.maximum(abs(xx - w / 2) / (w / 2), abs(yy - h / 2) / (h / 2)) - 0.86, 0, 1) / 0.14, 0, 1)
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    d.ellipse((28, 26, 44, 42), fill=255)
    text(d, (54, 34), "LIVE", 22, 255, "lm")
    t = np.asarray(im) / 255.0
    rgb = np.stack([t * 1.0, t * 0.15, t * 0.1], -1)
    return np.dstack([rgb, np.maximum(a, t)])


@tex
def cctv_static():
    n = np.random.default_rng(5).random((128, 256))
    return np.dstack([n * 0.35, n * 0.4, n * 0.45])


def _label(n, s):
    def f(d, im):
        text(d, (128, 16), f"CAM {n}  {s}", 19, "#ffd040")
    return lambda: painted(flat(256, 32, "#101418"), f)


def _button(right):
    """Worn key of the camera switch with a lit arrow."""
    def f(d, im):
        d.rounded_rectangle((8, 8, 119, 87), 10, fill="#2a2e33", outline="#5b6269", width=3)
        x = [(44, 22), (88, 48), (44, 74)]
        d.polygon([(a if right else 127 - a, b) for a, b in x], fill="#ffb428")
    return lambda: painted(flat(128, 96, "#14171a"), f)


REG["cctv_prev"], REG["cctv_next"] = _button(False), _button(True)
CAMS = ("MAIN GATE", "DRIVEWAY", "EAST YARD", "WATCHTOWER", "TURNSTILE", "WEST FENCE", "LOBBY", "CONTROL ROOM", "LEVEL -1", "ROOF UPLINK")      # as in cctv.py
for _n, _s in enumerate(CAMS, 1):
    REG[f"cctv_label_{_n}"] = _label(_n, _s)


@tex
def mon_site():
    """Status board, 4 pixels per unit before scaling; the script puts red alarm lamps over the green ones."""
    im = Image.new("RGB", (480, 320), "#06141c")
    d = ImageDraw.Draw(im)
    d.rectangle((4, 4, 475, 315), outline="#2a5060", width=3)
    text(d, (240, 28), "SITE STATUS", 32, "#a0e0ff")
    for k, r in enumerate(("MAIN GATE", "TURNSTILE", "CULVERT", "MANTRAP", "CONTROL ROOM", "POWER DISTRIBUTION", "MASTER TAPES", "UPLINK")):
        text(d, (24, 72 + 32 * k), r, 24, "#c0d8e0", "lm")
        d.rectangle((340, 62 + 32 * k, 451, 82 + 32 * k), fill="#1c9a48")
        text(d, (396, 72 + 32 * k), "OK", 20, "#e0ffe8")
    return np.asarray(im.resize((512, 512), Image.LANCZOS)) / 255.0


@tex
def mon_alarm():
    im = Image.new("RGB", (256, 64), "#d02818")
    text(ImageDraw.Draw(im), (128, 32), "ALARM", 48, "#fff0e0")
    return np.asarray(im) / 255.0


@tex
def mon_nosignal():
    return painted(flat(256, 256, "#05070a"), lambda d, im: text(d, (128, 128), "NO SIGNAL", 30, "#55606a"))


@tex
def mon_net():
    """Network load curves."""
    rng = np.random.default_rng(4)

    def f(d, im):
        d.rectangle((3, 3, 252, 188), outline="#2a5060", width=2)
        text(d, (128, 18), "NETWORK LOAD  24 H", 16, "#a0e0ff")
        for k in range(5):
            d.line([(14, 40 + 30 * k), (242, 40 + 30 * k)], fill="#12303c")
        for c, base in (("#28e060", 120), ("#40a0ff", 90), ("#ffb030", 145)):
            y = base + np.cumsum(rng.normal(0, 5, 58)) * 0.8
            y = np.clip(y - np.linspace(0, y[-1] - base, 58), 36, 172)
            d.line([(14 + 4 * i, float(v)) for i, v in enumerate(y)], fill=c, width=2)
    return painted(flat(256, 192, "#06141c"), f)


def _logo():
    """Logo of the author cropped to the lettering (65, 5, 2845, 705)."""
    return Image.open(ROOT / "branding/wolffiles_logo_hires.png").convert("RGBA").crop((65, 5, 2845, 705))


@tex
def logo_tag():
    """Second line of the logo with its own transparency."""
    im = _logo().crop((1530, 381, 2780, 700))
    a = np.asarray(im).astype(np.float32) / 255
    red = np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2]) * 0.5) * 3, 0, 1) * a[..., 3]      # without the grey shadow
    a = np.dstack([np.maximum(a[..., :3], 0.02) , red])
    a[..., :3][red < 0.02] = (0.8, 0.06, 0.03)
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8), "RGBA").resize((1024, 256), Image.LANCZOS)) / 255.0


@tex
def logo_halo():
    """Soft light on the wall behind the letters."""
    im = _logo().resize((904, 172), Image.LANCZOS)              # 480 x 121 units on a plate of 544 x 180
    p = Image.new("L", (1024, 256), 0)
    p.paste(im.getchannel("A"), (60, 42))
    b = np.asarray(p.filter(ImageFilter.GaussianBlur(14))).astype(np.float32) / 255
    fade = np.minimum(1, np.minimum.outer(np.minimum(np.arange(256), 255 - np.arange(256)) / 24, np.minimum(np.arange(1024), 1023 - np.arange(1024)) / 24))
    return (b * fade)[..., None] * np.array([0.55, 0.05, 0.03])


@tex
def mon_log():
    rng = np.random.default_rng(9)

    def f(d, im):
        d.rectangle((3, 3, 252, 188), outline="#204828", width=2)
        rows = ("DOOR SEC-N CLOSED", "BADGE 0417 OK", "MOTION STRIP WEST", "PATROL CHECK-IN", "BADGE 0032 DENIED", "RAIN SENSOR ON", "DISH AZ 192.2", "UPS LOAD 61 %")
        for k, r in enumerate(rows):
            text(d, (12, 18 + k * 22), f"02:{10 + k * 5:02d}  {r}", 14, "#ff6050" if "DENIED" in r else "#50e080", "lm")
    return painted(flat(256, 192, "#04100a"), f)


@tex
def poster(n):
    """Framed levelshot. The author drops pictures into assets_inbox/posters (jpg, png, tga);
    they are used in alphabetical order, the file name becomes the title."""
    files = POSTERS
    im = Image.new("RGB", (512, 512), "#0d0f12")
    d = ImageDraw.Draw(im)
    if n <= len(files):
        pic = Image.open(files[n - 1]).convert("RGB")
        w, h = pic.size
        # crop to 4:3; square files are levelshots, which the game itself stretches to 4:3
        k = (w, h) if w == h else (min(w, h * 4 / 3), min(h, w * 3 / 4))
        pic = pic.crop((round((w - k[0]) / 2), round((h - k[1]) / 2), round((w + k[0]) / 2), round((h + k[1]) / 2))).resize((472, 400), Image.LANCZOS)
        title = files[n - 1].stem.replace("_", " ").upper()
    else:
        pic, title = Image.new("RGB", (472, 400), "#1b222b"), f"LEVELSHOT {n}"
        q = ImageDraw.Draw(pic)
        for k in range(-400, 472, 36):
            q.line([(k, 400), (k + 400, 0)], fill="#212a35", width=12)
        q.text((236, 185), "YOUR MAP", font=ImageFont.load_default(54), fill="#c8322b", anchor="mm")
        q.text((236, 240), "COULD HANG HERE", font=ImageFont.load_default(26), fill="#8b97a5", anchor="mm")
    im.paste(pic, (20, 20))
    d.rectangle((17, 17, 494, 422), outline="#8d8f92", width=3)
    size = 34
    while d.textlength(title, font=(f := ImageFont.load_default(size))) > 460:
        size -= 2
    d.text((256, 462), title, font=f, fill="#e8e4da", anchor="mm")
    return np.asarray(im).astype(np.float32) / 255


@tex
def keyboard():
    """Beige PC keyboard, seen by the person in front of it (top of the picture = away)."""
    im = Image.new("RGB", (512, 192), "#a79f8a")
    d = ImageDraw.Draw(im)

    def key(x, y, w, h=24, c="#cfc8b4"):
        d.rounded_rectangle((x, y, x + w, y + h), 4, fill="#6f6959")
        d.rounded_rectangle((x + 2, y + 1, x + w - 3, y + h - 5), 3, fill=c)
    for i in range(13):
        key(12 + 26 * i + 8 * ((i + 3) // 4), 12, 23, c="#cfc8b4" if (i - 1) // 4 % 2 == 0 and i else "#b3ab97")
    for r, off in enumerate((0, 12, 18, 30)):
        for i in range(13 - (r > 1) - (r > 2)):
            key(12 + off + 26 * i, 50 + 27 * r, 23)
        x = 12 + off + 26 * (13 - (r > 1) - (r > 2))
        key(x, 50 + 27 * r, 372 - x, c="#b3ab97")
        if off:
            key(12 - 2, 50 + 27 * r, off - 1, c="#b3ab97")
    key(12, 158, 40, c="#b3ab97"), key(56, 158, 40, c="#b3ab97"), key(100, 158, 150), key(254, 158, 40, c="#b3ab97"), key(330, 158, 42, c="#b3ab97")
    for r in range(5):
        for i in range(4):
            key(396 + 27 * i, 50 + 27 * r, 24, c="#b3ab97" if i == 3 or r == 0 else "#cfc8b4")
    for i in range(3):
        d.ellipse((410 + 30 * i, 20, 418 + 30 * i, 28), fill="#4bd05a" if i == 0 else "#4a4a3c")
    return np.asarray(im).astype(np.float32) / 255


# logos of the ET mods for the gallery on -1 (assets_inbox/logos, sources in CREDITS.md)
def mod_sign(n):
    """Dark metal plate with a soft light behind the logo and the name below."""
    pic = Image.open(ROOT / "assets_inbox/logos" / f"{n}.png").convert("RGBA")
    y, x = np.mgrid[0:512, 0:512]
    glow = np.exp(-(((x - 256) / 190) ** 2 + ((y - 215) / 150) ** 2))
    base = 0.075 + 0.02 * noise(512, 512, 1.2, 77) + 0.16 * glow
    im = Image.fromarray((np.clip(np.dstack([base * 0.95, base, base * 1.12]), 0, 1) * 255).astype(np.uint8))
    k = min(390 / pic.width, 320 / pic.height)
    pic = pic.resize((round(pic.width * k), round(pic.height * k)), Image.LANCZOS)
    if k > 1.5:
        pic = pic.filter(ImageFilter.UnsharpMask(3, 90, 2))
    pos = (256 - pic.width // 2, 218 - pic.height // 2)
    shade = Image.new("L", im.size, 0)
    shade.paste(pic.getchannel("A").point(lambda v: v * 0.7), (pos[0] + 5, pos[1] + 7))
    im.paste((4, 5, 7), (0, 0), shade.filter(ImageFilter.GaussianBlur(6)))
    im.paste(pic, pos, pic)
    d = ImageDraw.Draw(im)
    d.line((150, 420, 362, 420), fill="#6d7076", width=2)
    d.text((256, 454), MODS[n], font=ImageFont.load_default(36), fill="#dcdad2", anchor="mm")
    d.rectangle((3, 3, 508, 508), outline="#7f8389", width=6)
    d.rectangle((10, 10, 501, 501), outline="#1a1c20", width=3)
    for q in ((26, 26), (486, 26), (26, 486), (486, 486)):
        d.ellipse((q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7), fill="#9a9da2", outline="#303338", width=2)
    return np.asarray(im).astype(np.float32) / 255


for _n in MODS:
    REG[f"mod_{_n}"] = lambda n=_n: mod_sign(n)


for _n in range(1, N_POSTERS + 1):
    REG[f"poster_{_n}"] = lambda n=_n: poster(n)


@tex
def half_rack():
    """Front of the low rack in the control room, put together from the front plates on the sheet of the racks."""
    q = Image.open(ROOT / "src/models/mapobjects/wf_falkenstein/rack_a.tga").convert("RGB")
    im = Image.new("RGB", (512, 1024), "#15171a")
    y = 40
    for b in ((2, 803, 509, 846), (2, 849, 509, 893), (2, 897, 509, 940), (322, 609, 702, 749), (322, 753, 830, 795), (515, 803, 1021, 892), (2, 945, 509, 988), (2, 897, 509, 940)):
        p = q.crop(b)
        p = p.resize((448, round(p.height * 448 / p.width)), Image.LANCZOS)
        im.paste(p, (32, y))
        y += p.height + 4
    d = ImageDraw.Draw(im)
    while y < 960:                              # blind plates
        d.rectangle((32, y, 479, min(y + 40, 980)), fill="#23262b", outline="#0c0d0f", width=2)
        y += 44
    for x in (8, 486):                          # rails with their holes
        d.rectangle((x, 24, x + 18, 1000), fill="#34383e")
        for k in range(36, 990, 14):
            d.rectangle((x + 6, k, x + 12, k + 6), fill="#08090a")
    d.rectangle((0, 0, 511, 1023), outline="#2b2e33", width=8)
    return np.asarray(im).astype(np.float32) / 255


@tex
def button_plate():
    """Yellow plate of the red button; the button itself sits on the lower part."""
    im = Image.new("RGB", (512, 768), "#c9a11d")
    d = ImageDraw.Draw(im)
    for k in range(-768, 1280, 96):
        d.polygon([(k, 0), (k + 48, 0), (k + 48 - 768, 768), (k - 768, 768)], fill="#17171a")
    d.rectangle((40, 40, 471, 727), fill="#d0cbbd")
    d.rectangle((40, 40, 471, 727), outline="#17171a", width=4)
    f = ImageFont.truetype("arialbd.ttf", 82)
    d.text((256, 108), "DO NOT", font=f, fill="#a3201a", anchor="mm")
    d.text((256, 200), "PRESS", font=f, fill="#a3201a", anchor="mm")
    d.text((256, 270), "Really. - IT", font=ImageFont.truetype("segoepr.ttf", 38), fill="#20304e", anchor="mm")
    for p in ((62, 62), (450, 62), (62, 705), (450, 705)):
        d.ellipse((p[0] - 11, p[1] - 11, p[0] + 11, p[1] + 11), fill="#84878a", outline="#3a3c3f", width=2)
    a = np.asarray(im).astype(np.float32) / 255
    n = np.random.default_rng(9).normal(0, .018, (768, 512, 1)).astype(np.float32)
    y = np.linspace(0, 1, 768)[:, None, None]
    return np.clip(a * (1.02 - .14 * y) + n, 0, 1).astype(np.float32)


def original_frame(name):
    """Frame and title for a map of the game itself; the picture is not ours and hangs in front of it (props.original)."""
    im = Image.new("RGB", (512, 512), "#0d0f12")
    d = ImageDraw.Draw(im)
    d.rectangle((17, 17, 494, 422), outline="#8d8f92", width=3)
    d.text((256, 455), name.upper(), font=ImageFont.load_default(34), fill="#e8e4da", anchor="mm")
    d.text((256, 488), "ORIGINAL MAP", font=ImageFont.load_default(20), fill="#c9a24a", anchor="mm")
    return np.asarray(im).astype(np.float32) / 255


for _n in ORIGINALS:
    REG[f"frame_{_n}"] = lambda n=_n: original_frame(n)


def _bolt(seed):
    """Lightning with branches in a glowing cloud, drawn additively on the sky; black at the borders."""
    from PIL import Image, ImageDraw
    rng, w, h = np.random.default_rng(seed), 512, 1024
    core, thin = Image.new("L", (w, h)), Image.new("L", (w, h))

    def run(x, y, drift, length, width, depth):
        im = ImageDraw.Draw(core if depth == 0 else thin)
        while length > 0 and y < h - 40:
            nx, ny = x + drift + rng.normal(0, 13), y + rng.uniform(9, 26)
            nx = float(np.clip(nx, 60, w - 60))
            im.line((x, y, nx, ny), fill=255 if depth == 0 else 150, width=max(1, round(width)))
            length -= ny - y
            if depth < 2 and rng.random() < (.16 if depth == 0 else .1):
                run(nx, ny, rng.choice((-1, 1)) * rng.uniform(5, 13), rng.uniform(120, 330) / (depth + 1), width * .5, depth + 1)
            x, y = nx, ny
    run(w * rng.uniform(.42, .58), 60, rng.uniform(-2, 2), 2000, 5, 0)
    c = (np.asarray(core, float) + .6 * np.asarray(thin, float)) / 255
    y, x = np.mgrid[0:h, 0:w]
    cloud = np.exp(-((x - w / 2) / 135) ** 2 - ((y - 130) / 105) ** 2) * (.55 + .5 * noise(w, h, 1.8, seed))
    edge = np.clip(np.minimum(np.minimum(x, w - 1 - x) / 50, np.minimum(y, h - 1 - y) / 40), 0, 1)
    a = (np.clip(c, 0, 1) + gaussian_filter(c, 5) * 1.6 + gaussian_filter(c, 26) * 2.4 + cloud * .75) * edge
    return np.clip(np.dstack([a * .80, a * .87, a * 1.05]), 0, 1)


for _n in (1, 2, 3):
    REG[f"bolt_{_n}"] = lambda n=_n: _bolt(500 + n)


@tex
def sky_clouds():
    n = np.clip(noise(512, 512, 1.9, 170) * 0.5 + 0.45 + 0.12 * noise(512, 512, 1.0, 171), 0, 1)
    return np.dstack([0.035 + 0.10 * n, 0.045 + 0.115 * n, 0.07 + 0.145 * n])


@tex
def sky_clouds2():
    n = np.clip(noise(512, 512, 1.7, 174), 0, 1)
    return np.dstack([0.09 * n, 0.105 * n, 0.14 * n])


@tex
def wc_mirror():
    """Film on the mirror: almost clear, a little dust towards the edges (RGBA)."""
    n = noise(512, 512, 1.4, 311)
    y, x = np.mgrid[0:512, 0:512] / 511
    edge = np.clip(1 - np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) / 0.06, 0, 1)
    a = 0.05 + 0.05 * n + 0.16 * edge ** 2
    return np.dstack([np.full_like(a, 0.62), np.full_like(a, 0.70), np.full_like(a, 0.72), a])


@tex
def wc_mirror_far():
    n = noise(64, 64, 1.0, 312)
    return np.dstack([0.50 + 0.05 * n, 0.56 + 0.05 * n, 0.58 + 0.05 * n])


@tex
def vault_locks():
    im = Image.new("RGB", (1024, 512), (24, 27, 31))
    d = ImageDraw.Draw(im)
    d.rectangle((8, 8, 1015, 503), outline=(120, 126, 134), width=6)
    text(d, (512, 80), "TAPE VAULT - 2 LOCKS", 84, (240, 196, 40))
    for y, a, b in ((256, "1  KEY CARD", "from the office, 1st floor"), (411, "2  POWER DISTRIBUTION", "server hall - dynamite")):
        d.rectangle((26, y - 66, 716, y + 66), fill=(38, 43, 49))
        text(d, (44, y - 24), a, 58, (236, 238, 240), "lm")
        text(d, (44, y + 32), b, 42, (170, 178, 186), "lm")
        d.rectangle((732, y - 64, 996, y + 64), fill=(150, 18, 14))
        text(d, (864, y), "LOCKED", 62, (255, 224, 216))
    return np.asarray(im, float) / 255


@tex
def key_board():
    """Sheet above the cabinet with the key card."""
    im = Image.new("RGB", (512, 256), (196, 193, 182))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 511, 74), fill=(40, 47, 56))
    text(d, (256, 38), "KEY CARD - TAPE VAULT", 40, (244, 236, 224))
    text(d, (256, 122), "Basement -1, reader beside the door", 26, (40, 42, 46))
    text(d, (256, 164), "Sign out before you take it!", 26, (40, 42, 46))
    text(d, (256, 212), "Last user: Dennis, 2003", 28, (38, 50, 92))
    return np.asarray(im, float) / 255


@tex
def card_slot():
    """Card reader of the vault: slot, lamp, arrow."""
    im = Image.new("RGB", (160, 256), (44, 47, 52))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, 153, 249), 12, (58, 62, 68), (16, 17, 19), 5)
    d.ellipse((66, 22, 94, 50), fill=(206, 34, 22), outline=(16, 17, 19), width=3)
    text(d, (80, 78), "KEY CARD", 26, (232, 226, 210))
    d.polygon([(80, 128), (54, 98), (106, 98)], fill=(240, 196, 40))
    d.rectangle((26, 140, 134, 158), fill=(6, 6, 7), outline=(120, 124, 130), width=3)
    for k in range(12):
        d.rounded_rectangle((34 + 32 * (k % 3), 174 + 17 * (k // 3), 60 + 32 * (k % 3), 187 + 17 * (k // 3)), 3, (150, 152, 150))
    return np.asarray(im, float) / 255


@tex
def lock_open():
    im = Image.new("RGB", (256, 128), (16, 122, 44))
    text(ImageDraw.Draw(im), (128, 64), "OPEN", 72, (224, 255, 228))
    return np.asarray(im, float) / 255


REG["tester_board"], REG["tester_sign"] = testers_tex.board, testers_tex.sign
for _i in range(3):
    for _k in range(testers_tex.FRAMES):
        REG[f"tester_play_{_i + 1}{_k + 1}"] = lambda i=_i, k=_k: testers_tex.screen(i, k)


REG.update(guardroom_tex.REG)


def save(name, arr):
    OUT.mkdir(parents=True, exist_ok=True)
    a = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(a).save(OUT / f"{name}.tga")


def main(names):
    for n in names or REG:
        save(n, REG[n]())
    files = sorted(OUT.glob("*.tga"))
    W = 9
    sheet = Image.new("RGB", (W * 170, ((len(files) + W - 1) // W) * 186), (30, 0, 40))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA").resize((164, 164))
        x, y = (i % W) * 170, (i // W) * 186
        sheet.paste(im, (x, y), im)
        d.text((x + 2, y + 166), f.stem, fill="white")
    sheet.save(ROOT / "build" / "analysis" / "textures.png")
    print(len(files), "textures")


if __name__ == "__main__":
    main(sys.argv[1:])
