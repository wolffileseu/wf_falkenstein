"""Create the release pk3 from staged runtime files only."""
import io
import re
import subprocess
import sys
import zipfile

from PIL import Image

from common import *

name = sys.argv[1] if len(sys.argv) > 1 else MAPNAME
version = sys.argv[2] if len(sys.argv) > 2 else None
if version is None:
    sys.path.insert(0, str(ROOT / "generators"))
    from layout import VERSION as version
out = (ROOT / "dist" if name == MAPNAME else BUILD / "testbox") / f"{name}_{version}.pk3"
stage_assets()
files = [GAME / "maps" / f"{name}{s}" for s in (".bsp", ".script", ".objdata", "_tracemap.tga", "_loc.dat")]
if name == MAPNAME:
    for d, exts in (("textures", (".tga", ".jpg")), ("models", (".md3", ".tga", ".jpg", ".skin")),
                    ("sound", (".wav",)), ("levelshots", (".tga", ".jpg")), ("gfx", (".tga", ".jpg"))):
        files += [GAME / d / p.relative_to(ROOT / "src" / d) for p in (ROOT / "src" / d).rglob("*") if p.suffix in exts]
    files += [GAME / "scripts" / p.name for p in (ROOT / "src" / "scripts").glob("*") if p.suffix in (".shader", ".arena")]
    files += [GAME / "sound" / "maps" / f"{name}.sps"]
files = [f for f in dict.fromkeys(files) if f.exists()]
# pictures that photo.py replaced are only needed for compiling (a texture without a shader of its own still needs them)
shaders = "\n".join(p.read_text(errors="replace") for p in (ROOT / "src" / "scripts").glob("*.shader"))
defined = set(re.findall(r"^(textures/\S+)", shaders, re.M))
files = [f for f in files if not (f.suffix == ".tga" and f.relative_to(GAME).with_suffix("").as_posix() in defined
                                  and (f.with_name(f.stem + "_p.jpg").exists() or f.with_name(f.stem + "_p.tga").exists()))]
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in files:
        rel = f.relative_to(GAME)
        # opaque pictures travel as JPG: the engine looks for .jpg when the .tga of a shader is missing
        if f.suffix == ".tga" and rel.parts[0] in ("models", "textures") and not f.with_suffix(".jpg").exists():
            im = Image.open(f)
            if im.mode == "RGB" and im.width >= 128:
                b = io.BytesIO()
                im.save(b, "JPEG", quality=93, subsampling=0)
                z.writestr(rel.with_suffix(".jpg").as_posix(), b.getvalue())
                continue
        z.write(f, rel.as_posix())
    if name == MAPNAME:
        z.write(ROOT / "docs" / "sound_credits.txt", f"{name}_sound_credits.txt")      # CC BY: the names travel with the files
    readme = ROOT / "docs" / "readme.txt"
    if name == MAPNAME and readme.exists():
        z.write(readme, f"{name}_readme.txt")
print(f"{out.relative_to(ROOT)}: {len(files)} files, {out.stat().st_size / 1e6:.2f} MB")
if name == MAPNAME and subprocess.run([sys.executable, str(ROOT / "tools/checkassets.py"), str(out)]).returncode:
    raise SystemExit("pictures are missing in the pk3")
