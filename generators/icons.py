"""Command map icons of our own objectives (64 x 64 with alpha), made from the renders of blender/icons.py.

They follow the look of the icons of the game: real things, dark and worn, thin black edge, soft shadow. Command Post,
cabinets and truck are the pictures of the game itself, used by name (gfx/limbo/cm_*)."""
from PIL import Image, ImageChops, ImageEnhance, ImageFilter

from mapfmt import ROOT

SRC = ROOT / "build/renders/icons"
OUT = ROOT / "src/gfx/wf_falkenstein"
PLAIN = ("tapes", "keycard", "plaque_gold", "plaque_silver", "plaque_bronze", "uplink", "culvert", "reader", "gate", "turnstile", "power")
BLOW = ("gate", "turnstile", "power")            # the Allies see them with dynamite in front


def cut(name, size, room):
    """Render scaled into size x size on its shadow; room is the space for the shadow."""
    im = Image.open(SRC / f"{name}.png").convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    k = (size - 2 * room) / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    rgb = ImageEnhance.Color(im.convert("RGB")).enhance(.72)
    rgb = ImageEnhance.Brightness(ImageEnhance.Contrast(rgb).enhance(1.3)).enhance(.92)
    at = ((size - im.width) // 2, (size - im.height) // 2)
    alpha = Image.new("L", (size, size))
    alpha.paste(im.getchannel("A"), at)
    c = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    c.paste(rgb, at)
    c.putalpha(alpha)
    edge = alpha.filter(ImageFilter.MaxFilter(2 * (size // 90) + 1)).filter(ImageFilter.GaussianBlur(size / 200))
    far = ImageChops.offset(alpha, size // 24, size // 24).filter(ImageFilter.GaussianBlur(size / 34)).point(lambda q: round(q * .7))
    back = Image.new("RGBA", c.size, (6, 6, 7, 0))
    back.putalpha(ImageChops.lighter(edge, far))
    return Image.alpha_composite(back, c)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in PLAIN:
        cut(n, 256, 20).resize((64, 64), Image.LANCZOS).save(OUT / f"cm_{n}.tga")
    for n in BLOW:
        im = cut(n, 256, 20)
        im.alpha_composite(cut("dynamite", 170, 8), (84, 100))
        im.resize((64, 64), Image.LANCZOS).save(OUT / f"cm_{n}_blow.tga")
