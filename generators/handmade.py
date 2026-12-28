"""Mixes maps made by hand in the editor (manual/*.map) into the generated one.

Such a map holds only the own parts, at the place where they belong in the map; a copy of the whole map in there would build
everything twice. Brushes of its worldspawn become a func_group, which the compiler treats like the world itself."""
import re

from mapfmt import ROOT


def entities(text):
    """The entities of a map as text without their outer brackets. Names like {grate} of textures do not count as brackets."""
    depth, cur = 0, []
    for line in text.splitlines():
        s = line.split("//")[0].strip() if line.lstrip().startswith("//") else line.strip()
        if s == "{":
            depth += 1
            if depth == 1:
                cur = []
                continue
        elif s == "}":
            depth -= 1
            assert depth >= 0, "one closing bracket too many"
            if depth == 0:
                yield "\n".join(cur)
                continue
        if depth:
            cur.append(line)
    assert depth == 0, "a closing bracket is missing"


def append(path):
    out = []
    for f in sorted((ROOT / "manual").glob("*.map")):
        n = 0
        for e in entities(f.read_text(encoding="latin-1")):
            head, brace, brushes = e.partition("\n{") if not e.startswith("{") else ("", "{", e[1:])
            if re.search(r'"classname"\s+"worldspawn"', head):
                if not brace:
                    continue                                       # nothing built in the world itself
                e = '"classname" "func_group"\n{' + brushes
            out.append(f"// {f.name}\n{{\n{e}\n}}\n")
            n += 1
        print(f"manual/{f.name}: {n} entities")
        assert n < 1500, f"manual/{f.name} looks like the whole map; it should only hold your own parts"
    if out:
        with open(path, "a", encoding="latin-1", newline="\n") as h:
            h.write("".join(out))
