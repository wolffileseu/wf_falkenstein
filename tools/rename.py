"""Turns a copy of this project into a map with a name of its own: rename.py wf_uplink_xmas "Operation: Xmas"

Run it once, in your own clone, before the first build. A map of your own needs its own name: two pk3 files with the same
file names in etmain disturb each other. It renames files and folders and every mention of the name in generators, tools,
scripts, models and Blender files. README, STATUS and CREDITS stay as they are: the credits have to travel with your map."""
import re
import subprocess
import sys

from common import *

OLD, KEEP = "wf_falkenstein", ("README.md", "STATUS.md", "CREDITS.md", "tools/rename.py", "docs/MAKE_YOUR_OWN.md")
if len(sys.argv) < 2 or not re.fullmatch(r"[a-z0-9_]{3,14}", sys.argv[1]):
    sys.exit('usage: rename.py new_name ["Title of the map"]    (small letters, digits and _, 3 to 14 characters: the game takes no paths over 63)')
new, title = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
if MAPNAME != OLD:
    sys.exit(f"this copy is already called {MAPNAME}")
files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode().split("\0")
files = [f for f in files if f and f not in KEEP and (ROOT / f).exists()]
a, b = OLD.encode(), new.encode()


def model(data, f):
    """Names in an MD3 have 64 bytes each, filled up with zeros."""
    def one(m):
        s = m.group(0).rstrip(b"\0").replace(a, b)
        assert len(s) < 64, f"{f}: {s.decode()} is too long, take a shorter name"
        return s.ljust(len(m.group(0)), b"\0")
    return re.sub(rb"(?:models|textures)/[\x20-\x7e]*?" + a + rb"[\x20-\x7e]*\0+", one, data)


changed = 0
for f in files:
    p = ROOT / f
    if p.suffix in (".tga", ".png", ".jpg", ".wav", ".zip", ".blend", ".way", ".egn"):
        continue
    old = p.read_bytes()
    neu = model(old, f) if p.suffix == ".md3" else old.replace(a, b)
    if neu != old:
        p.write_bytes(neu)
        changed += 1
if title:
    p = ROOT / "generators" / "mapscript.py"
    s = p.read_text(encoding="utf-8")
    p.write_text(re.sub(r'(?m)^TITLE = .*$', lambda m: "TITLE = " + repr(title), s), encoding="utf-8", newline="\n")
    p = ROOT / "generators" / "build_map.py"
    s = p.read_text(encoding="utf-8")
    p.write_text(re.sub(r'message="[^"]*"', lambda m: f'message="{title}"', s, count=1), encoding="utf-8", newline="\n")
# names of files and folders, the deepest first
paths = {q for f in files for q in (Path(f), *Path(f).parents) if OLD in q.name}
for q in sorted(paths, key=lambda q: -len(q.parts)):
    if (ROOT / q).exists():
        (ROOT / q).rename(ROOT / q.with_name(q.name.replace(OLD, new)))
print(f"{changed} files changed, {len(paths)} renamed")
exe = TOOLS / "blender" / "blender.exe"
if exe.exists():
    code = ("import bpy,sys\n"
            "for f in sys.argv[sys.argv.index('--')+1:]:\n"
            "    bpy.ops.wm.open_mainfile(filepath=f,load_ui=False)\n"
            "    for i in bpy.data.images: i.filepath=i.filepath.replace('%s','%s')\n"
            "    bpy.context.preferences.filepaths.save_version=0\n"
            "    bpy.ops.wm.save_as_mainfile(filepath=f,compress=True)\n") % (OLD, new)
    blends = [str(p) for p in (ROOT / "blender").glob("*.blend")]
    r = subprocess.run([str(exe), "-b", "--factory-startup", "--python-expr", code, "--", *blends], capture_output=True, text=True)
    print(f"{r.stdout.count('Saved as')} of {len(blends)} Blender files linked to the new folder")
print("next: tools/build.ps1, then generators/bots.py for the bots, then tools/pack.ps1")
