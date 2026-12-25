"""Create the release pk3 from staged runtime files only."""
import sys
import zipfile

from common import *

name = sys.argv[1] if len(sys.argv) > 1 else MAPNAME
version = sys.argv[2] if len(sys.argv) > 2 else None
if version is None:
    sys.path.insert(0, str(ROOT / "generators"))
    from layout import VERSION as version
out = (ROOT / "dist" if name == MAPNAME else BUILD / "testbox") / f"{name}_{version}.pk3"
stage_assets()
files = [GAME / "maps" / f"{name}{s}" for s in (".bsp", ".script", ".objdata", "_tracemap.tga")]
if name == MAPNAME:
    for d, exts in (("textures", (".tga", ".jpg")), ("models", (".md3", ".tga", ".jpg", ".skin")),
                    ("sound", (".wav",)), ("levelshots", (".tga", ".jpg")), ("gfx", (".tga", ".jpg"))):
        files += [GAME / d / p.relative_to(ROOT / "src" / d) for p in (ROOT / "src" / d).rglob("*") if p.suffix in exts]
    files += [GAME / "scripts" / p.name for p in (ROOT / "src" / "scripts").glob("*") if p.suffix in (".shader", ".arena")]
    files += [GAME / "sound" / "maps" / f"{name}.sps"]
files = [f for f in dict.fromkeys(files) if f.exists()]
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in files:
        z.write(f, f.relative_to(GAME).as_posix())
    readme = ROOT / "docs" / "readme.txt"
    if name == MAPNAME and readme.exists():
        z.write(readme, f"{name}_readme.txt")
print(f"{out.relative_to(ROOT)}: {len(files)} files, {out.stat().st_size / 1e6:.2f} MB")
