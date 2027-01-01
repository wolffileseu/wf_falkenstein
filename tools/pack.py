"""Create the release pk3 from staged runtime files only."""
import io
import re
import subprocess
import sys
import zipfile

from PIL import Image

import shrink
import strips
from common import *

name = sys.argv[1] if len(sys.argv) > 1 else MAPNAME
version = sys.argv[2] if len(sys.argv) > 2 else None
if version is None:
    sys.path.insert(0, str(ROOT / "generators"))
    from layout import VERSION as version
out = (ROOT / "dist" if name == MAPNAME else BUILD / "testbox") / f"{name}_{version}.pk3"
stage_assets()
files = [GAME / "maps" / f"{name}{s}" for s in (".bsp", ".script", ".objdata", "_lms.script", "_lms.objdata", "_tracemap.tga", "_loc.dat")]
if name == MAPNAME:
    for d, exts in (("textures", (".tga", ".jpg")), ("models", (".md3", ".tga", ".jpg", ".skin")),
                    ("sound", (".wav",)), ("levelshots", (".tga", ".jpg")), ("gfx", (".tga", ".jpg")), ("env", (".tga", ".jpg"))):
        files += [GAME / d / p.relative_to(ROOT / "src" / d) for p in (ROOT / "src" / d).rglob("*") if p.suffix in exts]
    files += [GAME / "scripts" / p.name for p in (ROOT / "src" / "scripts").glob("*") if p.suffix in (".shader", ".arena")]
    files += [GAME / "sound" / "maps" / f"{name}.sps"]
files = [f for f in dict.fromkeys(files) if f.exists()]
# pictures that photo.py replaced are only needed for compiling (a texture without a shader of its own still needs them)
shaders = "\n".join(p.read_text(errors="replace") for p in (ROOT / "src" / "scripts").glob("*.shader"))
defined = set(re.findall(r"^(textures/\S+)", shaders, re.M))
files = [f for f in files if not (f.suffix == ".tga" and f.relative_to(GAME).with_suffix("").as_posix() in defined
                                  and (f.with_name(f.stem + "_p.jpg").exists() or f.with_name(f.stem + "_p.tga").exists()))]
idle = set()
if name == MAPNAME:
    left, idle = shrink.unused(files, GAME, name)
    print(f"left out, nothing in the finished map uses them: {len(left)} files, {sum(f.stat().st_size for f in left) / 1e6:.2f} MB, {len(idle)} shaders")
    files = [f for f in files if f not in left]
out.parent.mkdir(exist_ok=True)


def power(v):
    """W:ET 2.60b only loads pictures whose sides are powers of two."""
    up = 1 << (v - 1).bit_length()
    return up if up <= 2048 and v > up * 0.6 else up // 2


resized = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in files:
        rel = f.relative_to(GAME)
        if f.suffix in (".tga", ".jpg") and rel.parts[0] != "maps":           # the game reads the tracemap itself, it stays as it is
            im = Image.open(f)
            size = tuple(v if v & (v - 1) == 0 else power(v) for v in im.size)
            odd = size != im.size
            # opaque pictures travel as JPG: the engine looks for .jpg when the .tga of a shader is missing
            small = (f.suffix == ".tga" and rel.parts[0] in ("models", "textures", "levelshots", "env") and not f.with_suffix(".jpg").exists()
                     and im.mode == "RGB" and im.width >= 128)
            if rel.as_posix() in shrink.HALF:
                im = shrink.half(im)
            if odd:
                im = im.resize(size, Image.LANCZOS)
                resized += 1
            if small or f.suffix == ".jpg":
                b = shrink.jpg(im) if small or odd else f.read_bytes()
                rel = rel.with_suffix(".jpg")
            else:
                b = shrink.tga(im)
            z.writestr(rel.as_posix(), b)
            continue
        if f.suffix == ".shader":
            z.writestr(rel.as_posix(), shrink.prune(f.read_text("latin1"), idle))
            continue
        if f.suffix == ".md3":                                                # fewer corners for W:ET 2.60b, same model
            z.writestr(rel.as_posix(), strips.md3(f.read_bytes())[0])
            continue
        z.write(f, rel.as_posix())
    if name == MAPNAME:
        z.write(ROOT / "docs" / "sound_credits.txt", f"{name}_sound_credits.txt")      # CC BY: the names travel with the files
    readme = ROOT / "docs" / "readme.txt"
    if name == MAPNAME and readme.exists():
        z.write(readme, f"{name}_readme.txt")
print(f"{out.relative_to(ROOT)}: {len(files)} files, {out.stat().st_size / 1e6:.2f} MB, {resized} pictures brought to powers of two")
if name == MAPNAME and subprocess.run([sys.executable, str(ROOT / "tools/checkassets.py"), str(out)]).returncode:
    raise SystemExit("pictures are missing in the pk3")
if name == MAPNAME and subprocess.run([sys.executable, str(ROOT / "tools/md3limits.py"), str(out)]).returncode:
    raise SystemExit("models are too big for W:ET 2.60b, see tools/md3split.py")
