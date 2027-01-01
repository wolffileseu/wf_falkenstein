"""By Pinn (github.com/pinickitty/wf_falkenstein). What pack.py leaves out or stores smaller. The files in src stay as they are.

W:ET 2.60b reads every picture completely into the memory of com_hunkMegs while the map itself is still in there,
so the largest file counts: run-length TGA for pictures with transparency, JPG for all others."""
import io
import re
import struct
import zlib

import numpy as np
from PIL import Image

REL = "models/mapobjects/wf_falkenstein/"
HALF = {f"{REL}author_hair.tga"}      # 150 texels per unit: twice as fine as a screen shows them right in front of the hair


def lumps(bsp):
    """Shader names of the BSP, its entity text."""
    b = bsp.read_bytes()
    e, en, s, sn = struct.unpack_from("<4i", b, 8)
    return [b[i:i + 64].split(b"\0")[0].decode("latin1") for i in range(s, s + sn, 72)], b[e:e + en].decode("latin1")


def unused(files, game, name):
    """Models that are baked into the BSP, pictures that only the compiler or an earlier version needed; and the shaders of both."""
    stem = lambda n: re.sub(r"\.(tga|jpg|md3)$", "", n.lower().replace("\\", "/"))
    have = {f.relative_to(game).as_posix().lower(): f for f in files}
    shaders, todo = {}, []
    names, text = lumps(game / "maps" / f"{name}.bsp")
    for n, f in have.items():
        if n.endswith(".shader"):
            for s, body in re.findall(r"(?ms)^(\S+)\s*\n\{(.*?)^\}", f.read_text("latin1")):
                shaders[s.lower()] = {stem(p) for l in re.findall(r"(?im)^\s*(?:clamp)?(?:anim)?map\s+(.+)$", body) for p in l.split() if "/" in p}
        elif n.endswith((".script", ".objdata", ".arena")):
            text += f.read_text("latin1")
    said = re.findall(r'[^\s"*]+/[^\s"*]+', text)
    models = {stem(n) for n in said}                       # a model has to be named there; many a shader in the BSP is called like one that is baked
    todo = [*names, *(s for s in shaders if s.startswith("levelshots/")), f"levelshots/{name}", f"levelshots/{name}_cc", *said]
    done, used, keep = set(), set(), set()                 # names seen, shaders, files
    while todo:
        n = stem(todo.pop())
        if n in done:
            continue
        done.add(n)
        for lod in ("", "_1", "_2"):
            if n in models and f"{n}{lod}.md3" in have:
                keep.add(f"{n}{lod}.md3")
                b = have[f"{n}{lod}.md3"].read_bytes()
                o = struct.unpack_from("<i", b, 100)[0]
                for _ in range(struct.unpack_from("<i", b, 84)[0]):
                    k, a, end = (struct.unpack_from("<i", b, o + q)[0] for q in (76, 92, 104))
                    todo += [b[p:p + 64].split(b"\0")[0].decode("latin1") for p in range(o + a, o + a + 68 * k, 68)]
                    o += end
        if n.endswith(".skin") and n in have:               # named by an entity: one "surface,shader" per line
            keep.add(n)
            todo += [l.split(",", 1)[1].strip() for l in have[n].read_text("latin1").splitlines() if "," in l]
        if n in shaders:                                    # a shader hides the picture of the same name
            used.add(n)
        for p in shaders.get(n, {n}):
            keep |= {p + ".tga", p + ".jpg"}
    return {f for n, f in have.items() if n.startswith(("models/", "textures/", "gfx/", "levelshots/")) and n not in keep}, set(shaders) - used


def prune(text, names):
    """The shader script without the shaders that nothing uses, and without the lines that only the compiler and the editor read:
    the game keeps the whole text in its memory, tabs and empty lines too (the sun stays, the engine knows that line)."""
    text = re.sub(r"(?mi)^[ \t]*(?:qer_|q3map_(?!sun)|//).*\n", "", text)
    text = re.sub(r"(?ms)^(\S+)\s*\n\{.*?^\}\n*", lambda m: "" if m[1].lower() in names else m[0], text)
    return re.sub(r"\n\s+", "\n", text)


def half(im):
    """Half the size; the colour of the transparent pixels does not bleed into the edges."""
    a = np.asarray(im, np.float64)
    h, w = a.shape[0] // 2, a.shape[1] // 2
    a = a.reshape(h, 2, w, 2, 4).swapaxes(1, 2).reshape(h, w, 4, 4)
    k = a[..., 3:] + 1e-3
    return Image.fromarray(np.dstack([(a[..., :3] * k).sum(2) / k.sum(2), a[..., 3].mean(2)]).round().astype(np.uint8), "RGBA")


def tga(im):
    """The smaller of plain and run-length TGA; big ones always run-length, see above."""
    im, out = im if im.mode == "RGBA" else im.convert("RGB"), []          # the engine knows no run-length grey
    for kind in (None, "tga_rle"):
        b = io.BytesIO()
        im.save(b, "TGA", compression=kind, orientation=-1)
        out.append(b.getvalue())
    plain, rle = out
    return rle if len(plain) > 1 << 21 or len(zlib.compress(rle, 9)) < len(zlib.compress(plain, 9)) else plain


def jpg(im, quality=93):
    """Same picture as before with its own Huffman tables. Colour at half size only where nobody can see it (concrete, earth, plaster)."""
    im = im.convert("RGB")
    a, out = np.asarray(im, int), []
    for sub in (0, 2):
        b = io.BytesIO()
        im.save(b, "JPEG", quality=quality, subsampling=sub, optimize=True)
        out.append((b.getvalue(), np.abs(np.asarray(Image.open(b).convert("RGB"), int) - a)))
    (full, e0), (small, e2) = out
    return small if np.percentile(e2, 99.9) <= max(8, np.percentile(e0, 99.9) + 2) and e2.max() <= 32 and (e2 ** 2).mean() ** .5 <= 2 else full
