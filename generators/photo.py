"""Real material: surfaces put together from CC0 photographs (polyhaven.com, see CREDITS.md, fetched by tools/fetch_photos.py).

The painted <name>.tga of textures.py stays: it gives q3map2 the size and this file the mean colour, so that the baked
light still fits. The player sees <name>_p.jpg (<name>_p.tga with holes), which shaders.py puts into the shader."""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, zoom

import textures as T
from mapfmt import ROOT

SRC = ROOT / "build/downloads/polyhaven/diff"
OUT = ROOT / "src/textures/wf_falkenstein"
MOD = ROOT / "src/models/mapobjects/wf_falkenstein"
N = 1024
GREY = np.array((.299, .587, .114))
cache = {}


def photo(name, k=1, turn=False):
    """k x k repeats give the material its real size."""
    if (name, k) not in cache:
        a = np.asarray(Image.open(SRC / f"{name}.jpg").convert("RGB").resize((N // k, N // k), Image.LANCZOS), float)
        cache[name, k] = np.tile(a, (k, k, 1))
    a = cache[name, k]
    return np.transpose(a, (1, 0, 2)) if turn else a


def flat(a, r=100, k=.8):
    """Takes out big bright and dark areas, so that repeats do not show."""
    m = gaussian_filter(zoom(a, (1 / 8, 1 / 8, 1), order=1, grid_mode=True, mode="grid-wrap"), (r / 8, r / 8, 0), mode="wrap")
    m = zoom(m, (8, 8, 1), order=1, grid_mode=True, mode="grid-wrap")
    return a * (1 - k + k * m.mean((0, 1)) / m)


def mean(name):
    return np.asarray(Image.open(OUT / f"{name}.tga").convert("RGB"), float).mean((0, 1))


def grade(a, col, s=.4, c=1.):
    """Moves a photo to a mean colour, with its own variation kept."""
    g = (a @ GREY)[..., None]
    a = g + (a - g) * s
    m = a.mean((0, 1))
    return (a - m) * c * (np.mean(col) / m.mean()) + np.asarray(col, float)


def rel(a, c=1.):
    """A photo as pure brightness around 1."""
    g = a @ GREY
    return (1 + (g / g.mean() - 1) * c)[..., None]


def periodic(h, w, r, seed):
    n = gaussian_filter(np.random.default_rng(seed).random((h, w)), r, mode="wrap")
    return (n - n.mean()) / n.std()


def joints(h, w, xs=(), ys=(), t=3., depth=.5, light=.10):
    """Grooves with soft, slightly uneven edges, dirt beside them and a lit lower edge; wraps around."""
    m = np.ones((h, w))
    wob = periodic(h, w, 5, 7) * .35
    for horizontal, ps in ((False, xs), (True, ys)):
        n, q = (h, np.arange(h)[:, None]) if horizontal else (w, np.arange(w)[None])
        for p in ps:
            d = (q - p + n / 2) % n - n / 2 + wob
            m *= 1 - depth * np.exp(-(d / t) ** 2 * 2) - .07 * np.exp(-np.abs(d) / (t * 6))
            m *= 1 + light * np.exp(-((d - t * 1.7) / (t * .7)) ** 2)
    return m[..., None]


def streaks(h, w, seed, amount):
    """Rain and dirt running down."""
    n = periodic(1, w, (0, 4), seed) * .6 + periodic(1, w, (0, 22), seed + 1) * .6
    n = np.repeat(n, h, 0) * (.6 + .4 * np.tanh(periodic(h, w, (120, 26), seed + 2))) + .35 * periodic(h, w, (60, 2.5), seed + 3)
    return (1 - amount * np.clip(n * .5, 0, 1))[..., None]


def tiles(a, n, seed, v=.05, h=N, w=N):
    """Every tile shows another piece of the photo."""
    r = np.random.default_rng(seed)
    out, s = np.zeros((h, w, 3)), w // n
    for y in range(h // s):
        for x in range(n):
            p = np.roll(a, tuple(r.integers(0, N, 2)), (0, 1))[:s, :s]
            p = np.rot90(p, r.integers(4)) * (1 + v * r.normal())
            out[y * s:y * s + s, x * s:x * s + s] = p
    return out


def screw(a, x, y, r, dark=.55):
    yy, xx = np.ogrid[:a.shape[0], :a.shape[1]]
    d = np.hypot(xx - x, yy - y)
    m = 1 - dark * np.clip(r - d + .5, 0, 1) + .22 * np.exp(-((d - r - 1.5) / 1.3) ** 2) * (yy > y) - .2 * np.exp(-((d - r - 1.5) / 1.6) ** 2) * (yy < y)
    a *= m[..., None]


def save(name, a, size=None):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if size:
        im = im.resize(size, Image.LANCZOS)
    if a.shape[2] == 4:
        im.save(OUT / f"{name}_p.tga")
    else:
        im.save(OUT / f"{name}_p.jpg", quality=92, subsampling=0)


def paint(col, seed, scratch=1.):
    """Sheet metal with paint: orange peel, faint scratches and hand marks."""
    a = np.roll(flat(photo("green_metal_rust"), 70, .9), (seed * 131, seed * 277), (0, 1))
    b = rel(np.roll(flat(photo("blue_metal_plate"), 60, .9), (seed * 57, seed * 93), (0, 1)), .35 * scratch)
    a = grade(a, col, .12, .9 * scratch)
    k = (a @ GREY) / max(1., float(np.mean(a @ GREY)))                   # deep notches would show in every repeat: only traces of them stay
    return a / k[..., None] * (1 + .11 * np.tanh((k - 1) / .11))[..., None] * b


def walls():
    m = mean
    a = grade(flat(photo("concrete_wall_006"), 120, .75), m("ext_concrete"), .35, .8) * rel(photo("concrete_wall_008", 2), .5)
    a = a * joints(N, N, (0, 512), (0, 512), 5, .6) * streaks(N, N, 5, .30)
    for x in (64, 448, 576, 960):
        for y in (64, 448, 576, 960):
            screw(a, x, y, 11)
    save("ext_concrete", a * 1.1)
    # cladding: eight folded sheets with a shadow gap
    a = paint(m("ext_siding"), 1, 1.2) * 1.04
    yy = np.arange(N) % 128
    p = np.interp(yy, (0, 3, 8, 12, 20, 60, 110, 127), (.25, .22, .5, 1.25, 1.12, 1.02, .94, .74))
    a = a * gaussian_filter(p, 1, mode="wrap")[:, None, None]
    r = np.random.default_rng(303)
    for b in range(8):
        x = b * 394 % N
        a[b * 128 + 8:b * 128 + 124] *= r.uniform(.95, 1.05)
        a[b * 128 + 8:b * 128 + 124, x:x + 3] *= .5
        a[b * 128 + 8:b * 128 + 124, (x + 3) % N:(x + 3) % N + 2] *= 1.15
        for q in (x + 20, x - 18):
            screw(a, q % N, b * 128 + 64, 5, .4)
    save("ext_siding", a * streaks(N, N, 304, .10))
    save("ext_plinth", grade(flat(photo("dirty_concrete"), 80, .85), m("ext_plinth"), .3, .9) * joints(N, N, (0,), (0,), 5, .5) * streaks(N, N, 11, .3) * 1.1)
    save("ext_trim", (paint(m("ext_trim"), 3) * joints(N, N, (), (0, 512), 6, .4)), (512, 512))
    # rooms: fine plaster with paint, worn a little; the joints of the formwork stay on concrete only
    pl = rel(flat(photo("painted_plaster_wall"), 60, .9), .85)
    soft = rel(flat(photo("white_plaster_02"), 200, .85), .6)
    save("int_wall", np.ones((N, N, 3)) * m("int_wall") * pl * soft * joints(N, N, (0,), (), 3, .16, .04) * streaks(N, N, 21, .05))
    save("int_white", np.ones((N, N, 3)) * m("int_white") * (1 + (pl - 1) * .6) * (1 + (soft - 1) * .5) * joints(N, N, (0, 512), (0, 512), 3, .22, .04))
    a = grade(flat(photo("concrete_wall_007"), 120, .7), m("int_concrete"), .35, 1.1) * rel(flat(photo("brushed_concrete"), 80), .5)
    save("int_concrete", a * joints(N, N, (0,), (0, 512), 4, .45) * streaks(N, N, 29, .16) * 1.06)
    save("ceil_concrete", grade(flat(photo("concrete_wall_008"), 120, .8), m("ceil_concrete"), .35, 1.3) * joints(N, N, range(0, N, 128), (), 2.5, .3))
    s = rel(flat(photo("concrete_pavement"), 60, .9), .5)
    save("pyramid_tile", tiles_brick(grade(flat(photo("granular_concrete"), 60), m("pyramid_tile"), .3, 1.1) * rel(flat(photo("dirty_concrete")), .4)) * s ** 0 * streaks(N, N, 69, .22) * 1.08)


def tiles_brick(a):
    r, out, m = np.random.default_rng(5), a.copy(), np.ones((N, N, 1))
    xx, yy = np.arange(N)[None], np.arange(N)[:, None]
    for row in range(8):
        off = 128 if row % 2 else 0
        for c in range(4):
            ids = (np.arange(256) + off + c * 256) % N
            out[row * 128:row * 128 + 128][:, ids] = np.roll(a, tuple(r.integers(0, N, 2)), (0, 1))[:128, :256] * (1 + .06 * r.normal())
        d = (xx - off + 128) % 256 - 128
        k = (yy // 128 == row)
        m *= 1 - (.5 * np.exp(-(d / 3.) ** 2) * k)[..., None]
    return out * m * joints(N, N, (), range(0, N, 128), 3, .55)


def floors():
    m = mean
    st = grade(flat(photo("granular_concrete"), 60), m("floor_tile"), .25, .55) * rel(flat(photo("concrete_floor_worn_001"), 80), .9)
    save("floor_tile", tiles(st, 4, 3) * joints(N, N, range(0, N, 256), range(0, N, 256), 4, .42, .05) * 1.04)
    st = grade(flat(photo("granular_concrete"), 60), m("wc_floor"), .25, .5) * rel(flat(photo("concrete_floor_worn_001"), 80), .9)
    save("wc_floor", tiles(st, 4, 323) * joints(N, N, range(0, N, 256), range(0, N, 256), 4, .42, .05) * 1.04)
    save("floor_lino", np.ones((N, N, 3)) * m("floor_lino") * rel(flat(photo("concrete_floor_worn_001"), 60, .9), 1.) * rel(photo("leather_white", 2), .5), (512, 512))
    save("floor_concrete", grade(flat(photo("garage_floor"), 130, .75), m("floor_concrete"), .3, 1.) * rel(flat(photo("brushed_concrete")), .8) * joints(N, N, (0,), (0,), 5, .5))
    save("yard_concrete", grade(flat(photo("concrete_wall_006"), 90, .85), m("yard_concrete"), .3, .8) * rel(flat(photo("dirty_concrete"), 40, .95), .45) * rel(photo("granular_concrete", 2), .7) * joints(N, N, (0,), (0,), 5, .55))
    save("stair_step", grade(flat(photo("brushed_concrete"), 80), m("stair_step"), .3, 1.1), (512, 512))
    c = rel(photo("poly_wool_herringbone"), 1.1) * rel(np.roll(photo("hessian_230", 2), 90, 0), .35)
    save("floor_carpet", np.ones((N, N, 3)) * m("floor_carpet") * tiles(c * np.ones((1, 1, 3)), 2, 48, .04) * joints(N, N, (0, 512), (0, 512), 2.5, .25, 0), (512, 512))
    # raised floor: 2 x 2 plates with a hard, speckled surface; one with air holes
    pl = grade(flat(photo("granular_concrete", 2), 60), m("floor_raised") * 1.12, .1, .55) * rel(flat(photo("concrete_floor_worn_001"), 90), .7)
    a = tiles(pl, 2, 40, .02) * joints(N, N, (0, 512), (0, 512), 7, .7, .14)
    yy, xx = np.mgrid[:N, :N]
    for x in range(65, 470, 40):
        for y in range(65, 470, 40):
            q = np.hypot(xx - x, yy - y)[y - 20:y + 20, x - 20:x + 20]
            a[y - 20:y + 20, x - 20:x + 20] *= (1 - .88 * np.clip(10.5 - q, 0, 1) + .25 * np.exp(-((q - 12) / 1.4) ** 2) * (np.arange(-20, 20)[:, None] > 0))[..., None]
    for cx in (22, 490, 534, 1002):
        for cy in (22, 490, 534, 1002):
            screw(a, cx, cy, 6)
    save("floor_raised", a)
    # mineral fibre ceiling in a white metal grid
    a = grade(flat(photo("granular_concrete"), 60), m("ceil_panel"), .05, 1.0) * rel(flat(photo("ceiling_interior")), .5)
    r = np.random.default_rng(53)
    pin = np.zeros((N, N))
    pin[r.integers(0, N, 7000), r.integers(0, N, 7000)] = 1
    a *= (1 - np.clip(gaussian_filter(pin, 1.1, mode="wrap") * 3.2, 0, .5))[..., None]
    for k in (0, 512):
        for ax in (0, 1):
            d = np.arange(N) - k
            g = np.where((d >= 0) & (d < 16), 1.2, 1.) * np.where((d >= 16) & (d < 20), .5, 1.) * np.where((d >= 20) & (d < 34), .86 + (d - 20) / 100, 1.)
            a *= g[(slice(None), None, None) if ax == 0 else (None, slice(None), None)]
    save("ceil_panel", a)
    # roof felt: slate chippings, welded seams
    a = grade(flat(photo("tarred_gravel", 2), 60), m("roof_felt"), .3, 1.) * rel(flat(photo("asphalt_04"), 60, .9), .6)
    save("roof_felt", a * joints(N, N, (), (0, 512), 7, .4, .25) * (1 + .05 * periodic(N, N, 40, 3))[..., None])


def ground():
    m = mean
    a = grade(flat(photo("asphalt_04", 2), 60, .9), m("asphalt") * 1.08, .4, 1.5) * rel(flat(photo("tarred_gravel", 2), 50, .9), .45) * (1 + .06 * periodic(N, N, 60, 121))[..., None]
    save("asphalt", a)
    g = grade(flat(photo("forrest_ground_01")), m("grass"), .75, 1.1)
    g2 = grade(flat(photo("leafy_grass")), m("grass") * 1.06, .7, 1.1)
    w = np.clip(periodic(N, N, 70, 5) * 1.5 + .5, 0, 1)[..., None]
    save("grass", g * (1 - w) + g2 * w)
    save("dirt", grade(flat(photo("brown_mud_03")), m("dirt"), .9, 1.05))
    save("path", grade(flat(photo("rocks_ground_02", 2), 100), m("path") * .9, .7, .8))
    r = grade(flat(photo("rock_face_03")), m("rock") * 1.12, .35, 1.4)
    mo = photo("mossy_rock") @ GREY
    w = np.clip((gaussian_filter(mo, 6, mode="wrap") - mo.mean() - 4) / 30, 0, .5)[..., None]
    save("rock", r * (1 - w) + grade(photo("mossy_rock"), m("rock") * (.92, 1, .82), .7) * w)


def metals():
    m = mean
    for i, n in enumerate(("frame_white", "panel_red", "panel_blue", "panel_cream", "metal_dark", "metal_red")):
        save(n, paint(m(n), 20 + i), (512, 512))
    save("metal_light", grade(flat(photo("corrugated_iron"), 40, .95), m("metal_light"), .1, 1.6) * rel(flat(photo("blue_metal_plate"), 60, .9), .5), (512, 512))
    # paint that came off: undercoat and rust at the edges of the chips
    ru = photo("rusty_metal_02")
    chip = periodic(N, N, 12, 89) + .5 * periodic(N, N, 4, 90)
    e = np.clip((chip - 2.0) * 3, 0, 1)[..., None]
    halo = np.clip((chip - 1.5) * 1.5, 0, 1)[..., None] * (1 - e)
    y = paint(m("metal_yellow") * 1.04, 30)
    save("metal_yellow", (y * (1 - halo * .4) + grade(ru, (110, 74, 40), .8) * halo * .4) * (1 - e) + grade(ru, (82, 66, 54), .5) * e, (512, 512))
    yy, xx = np.mgrid[:N, :N]
    d = ((xx + yy) % 512) / 512
    s = np.clip(np.minimum(np.abs(d - .5), .5 - np.abs(d - .5)) * 260, 0, 1)
    w = np.where(d < .5, .5 + s / 2, .5 - s / 2)[..., None]
    a = paint((198, 158, 24), 31, 1.3) * w + paint((32, 32, 33), 32, 1.6) * (1 - w)
    wear = np.clip((periodic(N, N, 9, 92) + .7 * periodic(N, N, 2.5, 93) - 2.1) * 2, 0, 1)[..., None]
    a = (a * (1 - wear) + grade(photo("brushed_concrete"), (92, 90, 86)) * wear) * (1 - .18 * np.clip(periodic(N, N, 40, 94), 0, 1))[..., None]
    save("hazard", a, (512, 512))
    a = paint(m("rack_side") * 1.04, 33) * joints(N, N, (0, 342, 684), (0,), 7, .6, .3)
    save("rack_side", a)
    a = paint(m("rack_bulkhead") * 1.04, 34)[:512] * joints(512, N, (0, 342, 684), (0, 256), 6, .5, .25)
    save("rack_bulkhead", a)


def handle(a, x, y, s=1):
    """Lever with plate, lit from above, with its shadow."""
    im = Image.new("L", (a.shape[1], a.shape[0]), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 14 * s, y - 60 * s, x + 14 * s, y + 80 * s), 6 * s, fill=130)
    d.rounded_rectangle((x - 90 * s, y - 11 * s, x + 10 * s, y + 11 * s), 11 * s, fill=255)
    d.ellipse((x - 7 * s, y + 42 * s, x + 7 * s, y + 56 * s), fill=30)
    k = np.asarray(im, float)
    sh = np.roll(gaussian_filter((k > 0).astype(float), 6), (9, 4), (0, 1)) * (k == 0)
    a = a * (1 - .5 * sh)[..., None]
    h = gaussian_filter(k, 2.5)
    lit = np.clip(1 + (h - np.roll(h, 3, 0)) / 190, .5, 1.6)
    met = np.where(k == 30, 40, np.where(k > 200, 176, 128)) * lit
    w = np.clip(gaussian_filter((k > 0).astype(float), .8), 0, 1)[..., None]
    return a * (1 - w) + met[..., None] * (1, 1.01, 1.03) * w


def leaf(a, e=10):
    """Edge of a door leaf."""
    h, w = a.shape[:2]
    d = np.minimum(np.minimum(np.arange(w), np.arange(w)[::-1])[None], np.minimum(np.arange(h), np.arange(h)[::-1])[:, None])
    return a * np.interp(d, (0, e * .6, e, e * 1.8), (.35, .55, 1.12, 1.))[..., None]


def doors():
    m = mean
    oak = photo("oak_veneer_01")
    save("door_wood", handle(leaf(grade(np.concatenate([oak, oak]), m("door_wood"), .8, 1.2)[:, :N], 14), 900, 1010, 1.4), (512, 1024))
    a = np.concatenate([paint(m("door_metal") * 1.08, 41)] * 2)
    for y0, y1 in ((160, 944), (1104, 1888)):                          # pressed panels
        yy, xx = np.arange(2 * N)[:, None], np.arange(N)[None]
        q = np.minimum(np.minimum(xx - 144, 880 - xx), np.minimum(yy - y0, y1 - yy))
        up = np.minimum(yy - y0, xx - 144) == q
        a *= np.where((q >= 0) & (q < 14), np.where(up, .62, 1.25), np.where(q >= 14, .95, 1.))[..., None]
    save("door_metal", handle(leaf(a, 18), 910, 1010, 1.4), (512, 1024))
    v = photo("oak_veneer_01", 2)
    save("hpl_wood", grade(v, m("hpl_wood"), .8, 1.1), (512, 512))
    lam = rel(flat(photo("leather_white", 2), 40, .9), .8) * rel(flat(photo("concrete_floor_worn_001"), 60, .9), .5)
    blue = np.ones((N, N, 3)) * m("hpl_blue") * lam
    save("hpl_blue", blue, (512, 512))
    for n, base in (("hpl_blue_door", blue), ("hpl_blue_door_busy", blue), ("hpl_wood_door", grade(v, m("hpl_wood"), .8, 1.1))):
        a = leaf(np.concatenate([base] * 2), 14)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for y in (280, 1680):                                          # hinges
            d.rounded_rectangle((6, y + 8, 94, y + 112), 10, fill=(10, 14, 20))
            d.rounded_rectangle((8, y, 88, y + 104), 10, fill=(140, 144, 147))
            d.line((14, y + 6, 82, y + 6), fill=(196, 199, 201), width=5)
            for q in (28, 76):
                d.ellipse((40, y + q - 7, 54, y + q + 7), fill=(84, 88, 91))
        d.ellipse((878, 968, 990, 1080), fill=(14, 18, 24))
        d.ellipse((876, 958, 986, 1068), fill=(152, 156, 158), outline=(94, 98, 100), width=5)
        d.chord((896, 978, 966, 1048), 180, 360, fill=(150, 30, 24) if "busy" in n else (42, 118, 62))
        d.chord((896, 978, 966, 1048), 0, 180, fill=(214, 216, 214))
        d.rounded_rectangle((922, 984, 940, 1044), 8, fill=(182, 186, 188), outline=(90, 94, 96), width=3)
        save(n, np.asarray(im.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(1.2)), float) * rel(np.concatenate([photo("brushed_concrete")] * 2), .15), (512, 1024))
    # planks of the shoring, crates and pallets
    save("wood_plank", grade(flat(photo("old_planks_02")), m("wood_plank"), .7, 1.2).transpose(1, 0, 2) * joints(N, N, (), range(0, N, 256), 5, .6), (512, 512))
    # glazed wall tiles: every tile with its own tone and a soft reflection
    H = 768
    r = np.random.default_rng(321)
    a = np.ones((H, H, 3)) * m("wc_tile") * 1.1
    yy, xx = np.mgrid[:96, :192]
    for row in range(8):
        for c in range(4):
            x = c * 192 + (row % 2) * 96
            e = np.minimum(np.minimum(xx, 191 - xx), np.minimum(yy, 95 - yy))
            t = r.uniform(.95, 1.02) * np.interp(e, (0, 2, 4, 7, 12), (.60, .66, .92, 1.05, 1.)) * (1 + .05 * np.exp(-((xx - r.uniform(40, 150) + yy * .6) / 22) ** 2) - .04 * yy / 96)
            a[row * 96:row * 96 + 96][:, (np.arange(192) + x) % H] *= t[..., None]
    save("wc_tile", a * rel(flat(photo("leather_white"), 60, .9), .35)[:H, :H] * (1 - .05 * np.clip(periodic(H, H, 30, 4), 0, 1))[..., None])


def painted_on():
    """Signs, doors and devices with drawings on them: real sheet metal below, drawing kept."""
    for i, (n, size, k) in enumerate((("gate", (1024, 1024), 1.6), ("door_security", (512, 1024), 1.2), ("power_panel", (1024, 1024), 1.2), ("bypass_box", (512, 512), 1.5),
                                      ("reader", (512, 1024), .9), ("reader_hacked", (512, 1024), .9), ("door_steel", (512, 1024), .8), ("door_steel_win", (512, 1024), .8),
                                      ("door_fire", (512, 1024), .7), ("door_fire_mirror", (512, 1024), .7))):
        a = np.asarray(Image.open(OUT / f"{n}.tga").convert("RGB").resize(size, Image.LANCZOS), float)
        g = (a @ GREY)[..., None]
        p = paint(np.full(3, 128), 50 + (i if "mirror" not in n else i - 1))
        p = np.concatenate([p, p]) if size[1] > size[0] else p
        p = np.asarray(Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)).resize(size, Image.LANCZOS), float)
        if "mirror" in n:
            p = p[:, ::-1]
        a = (g + (a - g) * .82) * rel(p, k) * (1 - .06 * np.clip(periodic(size[1], size[0], 30, 60), 0, 1))[..., None]
        if n == "gate":
            a = a * streaks(*size, 201, .25)
        save(n, a)


def holes():
    """Wire and bars: round instead of flat stripes."""
    n = 512
    zinc = grade(flat(photo("corrugated_iron"), 40, .95), (150, 155, 160), .1, 1.6)[:n, :n]
    yy, xx = np.mgrid[:n, :n]
    d1, d2 = 32 - np.abs((xx + yy) % 64 - 32), 32 - np.abs((xx - yy) % 64 - 32)
    d1, d2 = d1 / 1.414, d2 / 1.414                                    # distance to the wire
    over = ((xx + yy) // 64 + (xx - yy) // 64) % 2 == 0
    r = 3.8
    s1, s2 = np.clip(1.15 - (d1 / r) ** 2 * .75, .2, 1.2), np.clip(1.0 - (d2 / r) ** 2 * .75, .2, 1.2)
    w1 = (d1 < r) & (over | (d2 >= r))
    save("fence", np.dstack([zinc * np.where(w1, s1, s2)[..., None], np.clip((r + .5 - np.minimum(d1, d2)) * 255, 0, 255)]))
    a = paint(mean("metal_grate") * 1.1, 61)[:n, :n]
    al = np.asarray(Image.open(OUT / "metal_grate.tga").resize((n, n), Image.NEAREST))[..., 3]
    px, py = (xx % 64) / 14, (yy % 64) / 10
    v, h = np.interp(px, (0, .15, .5, .9, 1), (.5, 1.2, 1.05, .7, .4)), np.interp(py, (0, .2, .6, 1), (.6, 1.1, .9, .4))
    save("metal_grate", np.dstack([a * np.where(px <= 1, v, h)[..., None], al]))


def models():
    """Sheets of the models: calmer colours and a real surface over the painted fields (originals in blender/painted)."""
    old = lambda n: Image.open(ROOT / "blender/painted" / f"{n}.tga")
    met, stone = paint(np.full(3, 128.), 71, 1.1), photo("brushed_concrete")
    for n, s, k in (("furniture_a", .85, .5), ("furniture_b", .85, .5), ("yard2", .82, .8), ("yard3", .82, .8), ("workshop", .82, .8), ("crate_transport", .85, .8), ("climate", .85, .8),
                    ("tech_a", .85, .8), ("tech_b", .85, .8), ("dctech_a", .82, .8), ("dctech_b", .85, .8), ("forklift", .85, .8), ("old_racks", .85, .8), ("power_panel", .85, .8),
                    ("washroom", .9, .5), ("roof_ac", .85, .8), ("ac_cassette", .85, .5), ("turnstile", .85, .8), ("siren_mast", .85, .8), ("fence", .8, .8), ("lancamp", .8, .7), ("tapes", .85, .5),
                    ("vending_a", .85, .4), ("vending_b", .85, .4), ("vending_drop", .85, .3), ("retro_pc", .85, .5), ("town_sign", .88, .6), ("tester_office", .85, .4)):
        q = old(n)
        a = np.asarray(q.convert("RGBA"), float).copy()
        size = q.size
        f = np.asarray(Image.fromarray(np.clip(met, 0, 255).astype(np.uint8)).resize(size, Image.LANCZOS), float)
        c = a[..., :3]
        g = (c @ GREY)[..., None]
        c = (g + (c - g) * s) * rel(f, k)
        if n == "furniture_a":
            c = veneer(c, a[..., :3])
        a[..., :3] = np.clip(c, 0, 255)
        Image.fromarray(a.astype(np.uint8)).convert(q.mode).save(MOD / f"{n}.tga")


def veneer(c, a):
    """The two wooden fields of the furniture sheet get real veneer."""
    h, w = a.shape[:2]
    oak = photo("oak_veneer_01")
    for x0, x1, y1 in ((0, .355, .80), (.355, .725, 1.)):
        X0, X1, Y1 = round(x0 * w), round(x1 * w), round(y1 * h)
        m = a[8:Y1 - 8, X0 + 8:X1 - 8].mean((0, 1))
        v = grade(oak, m, .8, 1.2)[:Y1, :X1 - X0]
        c[2:Y1 - 2, X0 + 2:X1 - 2] = v[2:Y1 - 2, 2:X1 - X0 - 2]
    return c


def run(part):
    globals()[part]()


def main():
    todo = sys.argv[1:] or ["walls", "floors", "ground", "metals", "doors", "painted_on", "holes", "models"]
    if len(todo) > 1:                                                  # side by side
        with ProcessPoolExecutor(4) as ex:
            list(ex.map(run, todo))
    else:
        run(todo[0])
    f = [p for p in sorted(OUT.glob("*_p.*"))]
    s = Image.new("RGB", (9 * 280, (len(f) + 8) // 9 * 280), (90, 0, 90))
    for i, p in enumerate(f):
        q = Image.open(p).convert("RGBA").resize((278, 278))
        s.paste(q, (i % 9 * 280, i // 9 * 280), q)
        ImageDraw.Draw(s).text((i % 9 * 280 + 3, i // 9 * 280), p.stem, fill="yellow")
    s.save(ROOT / "build/analysis/photo.jpg", quality=88)
    print(len(f), "photo surfaces")


if __name__ == "__main__":
    main()
