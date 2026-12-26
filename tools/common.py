"""Shared paths and helpers for the build scripts (no absolute paths)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "_tools"
BUILD = ROOT / "build"
STAGE = BUILD / "stage"            # used as fs_homepath by q3map2 and the game
GAME = STAGE / "etmain"
LOGS = BUILD / "logs"
ETDIR = TOOLS / "etlegacy"
Q3MAP2 = TOOLS / "netradiant" / "q3map2.exe"
SEVENZIP = TOOLS / "7zip" / "7za.exe"
MAPNAME = "wf_falkenstein"


def run_logged(cmd, log, timeout=None, cwd=None):
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / log, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.Popen([str(c) for c in cmd], stdout=fh, stderr=subprocess.STDOUT, cwd=cwd,
                             stdin=subprocess.DEVNULL)
        try:
            p.wait(timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            return None, (LOGS / log).read_text("utf-8", "replace")
    return p.returncode, (LOGS / log).read_text("utf-8", "replace")


def sync_tree(src, dst):
    """Copy new or changed files; never deletes."""
    n = 0
    for p in src.rglob("*"):
        if p.is_file() and p.name != ".gitkeep":
            q = dst / p.relative_to(src)
            if not q.exists() or q.stat().st_mtime < p.stat().st_mtime or q.stat().st_size != p.stat().st_size:
                q.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, q)
                n += 1
    return n


def stage_assets():
    """Mirror src/ into the staging game directory and write the shader list."""
    for d in ("textures", "models", "scripts", "sound", "maps", "levelshots", "gfx"):
        if (ROOT / "src" / d).exists():
            sync_tree(ROOT / "src" / d, GAME / d)
    names = {p.stem for p in (BUILD / "ref" / "scripts").glob("*.shader")}
    names |= {p.stem for p in (ROOT / "src" / "scripts").glob("*.shader")}
    names |= {p.stem for p in (GAME / "scripts").glob("q3map2_*.shader")}
    (GAME / "scripts").mkdir(parents=True, exist_ok=True)
    (GAME / "scripts" / "shaderlist.txt").write_text("\n".join(sorted(names)) + "\n")


def home(name):
    """Separate fs_homepath per process; all share the staged etmain via a junction."""
    h = BUILD / "home" / name
    h.mkdir(parents=True, exist_ok=True)
    if not (h / "etmain").exists():
        GAME.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(h / "etmain"), str(GAME)], check=True, stdout=subprocess.DEVNULL)
    return h


def run_client(cmd, homedir, log, timeout):
    """Run the graphical client. It writes nothing to stdout, so its own console
    log is evaluated; the old one is removed first."""
    con = homedir / "legacy" / "etconsole.log"
    con.unlink(missing_ok=True)
    rc, _ = run_logged(cmd, log, timeout=timeout, cwd=ETDIR)
    text = con.read_text("utf-8", "replace") if con.exists() else ""
    (LOGS / log).write_text(text, encoding="utf-8")
    if not text:
        sys.exit("client wrote no console log")
    return rc, text


def engine_args(homedir):
    return ["+set", "fs_basepath", ETDIR, "+set", "fs_homepath", homedir, "+set", "sv_pure", "0",
            "+set", "logfile", "2", "+set", "com_introplayed", "1"]     # memory stays at the default a player has
