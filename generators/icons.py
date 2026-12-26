"""Command map icons of all objectives (64 x 64 with alpha), made from the renders of
blender/icons.py: natural colours and a soft shadow like the icons of the game, no drawn outline."""
from PIL import Image, ImageChops, ImageEnhance, ImageFilter

from mapfmt import ROOT

SRC = ROOT / "build/renders/icons"
OUT = ROOT / "src/gfx/wf_falkenstein"
PLAIN = ("tapes", "plaque_gold", "plaque_silver", "plaque_bronze", "uplink", "supply", "culvert", "reader", "command_post", "truck", "gate", "turnstile", "power")
BLOW = ("gate", "turnstile", "power")


def cut(name, size, room):
    """Render scaled into size x size on its shadow; room is the space for the shadow."""
    im = Image.open(SRC / f"{name}.png").convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    k = (size - 2 * room) / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(im.convert("RGB")).enhance(1.12)
    at = ((size - im.width) // 2, (size - im.height) // 2)
    alpha = Image.new("L", (size, size))
    alpha.paste(im.getchannel("A"), at)
    c = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    c.paste(rgb, at)
    c.putalpha(alpha)
    # hairline of contact shadow all around, drop shadow to the lower right
    near = alpha.filter(ImageFilter.GaussianBlur(size / 64)).point(lambda q: min(255, round(q * 1.3)))
    far = ImageChops.offset(alpha, size // 28, size // 28).filter(ImageFilter.GaussianBlur(size / 40)).point(lambda q: round(q * 0.6))
    back = Image.new("RGBA", c.size, (8, 8, 10, 0))
    back.putalpha(ImageChops.lighter(near, far))
    return Image.alpha_composite(back, c)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in PLAIN:
        cut(n, 256, 12).resize((64, 64), Image.LANCZOS).save(OUT / f"cm_{n}.tga")
    for n in BLOW:                              # what the Allies have to blow up carries the charge
        im = cut(n, 256, 12)
        im.alpha_composite(cut("dynamite", 150, 8), (112, 106))
        im.resize((64, 64), Image.LANCZOS).save(OUT / f"cm_{n}_blow.tga")
