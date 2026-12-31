"""Loads the map in other mods, with the original W:ET 2.60b (VanguardMod: ET: Legacy). Usage: modtest.py file.pk3 load|bots [mod ...]

load: the game itself with the mod, pictures from a few places; the log must have no script errors and no missing files of ours.
bots: a server with Omni-Bot plays whole matches; every mod has its own code for the map script. Only mods that know Omni-Bot.
The mods come from the archives in build/downloads/mods (wolffiles.eu, github.com/vanguardmod); nothing of them goes into the repository."""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import bottest
import consolerun
from common import *

D, GAME260, RUN = BUILD / "downloads" / "mods", BUILD / "downloads" / "et260b_game", BUILD / "modtest"
MODS = {                                                                      # folder of the mod: (its files, knows Omni-Bot)
    "etpro": (["x_etpro-3-2-6/etpro/*"], False), "etpub": (["x_etpub-v0-9-1/etpubc-20100628.pk3", "x_etpub-v0-9-1/in/win32/*.dll"], True),
    "jaymod": (["../jaymod220/x/jaymod-2.2.0/*"], True), "nq": (["x_nq-1-2-9-b5/*.pk3", "x_nq-1-2-9-b5/without_lua/*.dll"], True),
    "silent": (["x_silent-090/in/silent/*"], True), "nitmod": (["x_nitmod-235/*"], True),
    "xmod": (["x_xmod/xmod-2.0.4/xmod/*.pk3", "x_xmod/xmod-2.0.4/xmod/qagame-binaries-server/windows-x86/*.dll"], True),
    "vanguard": (["x_vanguard/**/*.pk3", "x_vanguard/**/*mp_x86.dll"], True), "etmain": ([], False)}
PLACES = "yard_entrance eg_lobby m1_power p1_noc p2_hof s_brook_n".split()
BAD = re.compile(r"error|couldn.t|could not|unknown|missing|failed|overflow|exceed|MAX_|bad ", re.I)


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def prepare(mod, pk3, kind):
    """A game folder of its own for every mod."""
    g = RUN / f"{mod}_{kind}{os.environ.get('TAG', '')}"
    legacy = mod == "vanguard"
    if not legacy:
        for f in ("et.exe", "etded.exe"):
            link(GAME260 / f, g / f)
        for f in (GAME260 / "etmain").iterdir():
            if f.is_file() and f.suffix in (".pk3", ".dll", ".dat"):
                link(f, g / "etmain" / f.name)
    for old in (g / "etmain").glob("wf_*.pk3"):
        old.unlink()
    link(pk3, g / "etmain" / pk3.name)
    for pat in MODS[mod][0]:
        for f in D.glob(pat):
            if f.is_file() and f.suffix in (".pk3", ".dll", ".cfg", ".dat", ".bin"):
                link(f, g / mod / f.name)
                if f.suffix == ".pk3":                                          # client modules of the mod
                    with zipfile.ZipFile(f) as z:
                        for n in z.namelist():
                            if re.fullmatch(r"(cgame|ui)_mp_x86\.dll", n):
                                (g / mod / n).write_bytes(z.read(n))
    return g


def clean_log(p):
    return p.read_text("latin-1") if p.exists() else ""


def judge(text):
    seen = dict.fromkeys(l.strip()[:170] for l in text.splitlines() if BAD.search(l))
    return [l for l in seen if re.search(r"falkenstein|script|G_Script|entity|ERROR|MAX_|overflow", l, re.I)]


def load(mod, pk3, i):
    g = prepare(mod, pk3, "load")
    cams = {c["name"]: c["view"] for c in json.loads((ROOT / "tools/cameras.json").read_text())[MAPNAME]}
    lines = ["wait 250", "team s", "wait 60", "cg_draw2D 0"]
    for n in PLACES:
        x, y, z, pitch, yaw = cams[n]
        z = lower_z(z)
        lines += [f"setviewpos {x} {y} {z} {pitch} {yaw} 0 1" if mod == "vanguard" else f"setviewpos {x} {y} {z} {yaw}", "wait 40", f"screenshotJPEG {n}", "wait 10"]
    (g / mod).mkdir(exist_ok=True)
    (g / mod / "mt.cfg").write_text("\n".join(lines + ["quit"]) + "\n")
    log = g / mod / "etconsole.log"
    log.unlink(missing_ok=True)
    shutil.rmtree(g / mod / "screenshots", ignore_errors=True)
    exe = [ETDIR / "etl.exe", "+set", "fs_basepath", ETDIR] if mod == "vanguard" else [g / "et.exe", "+set", "fs_basepath", g]
    args = dict(fs_homepath=g, logfile=2, r_fullscreen=0, r_mode=4, s_initsound=0, sv_pure=0, cl_punkbuster=0, sv_punkbuster=0, com_introplayed=1, com_hunkMegs=128, com_maxfps=60, g_gametype=2, net_port=28700 + i)
    if mod != "etmain":
        args["fs_game"] = mod
    p = subprocess.Popen([str(q) for q in exe + [w for k, v in args.items() for w in ("+set", k, v)] + ["+devmap", MAPNAME, "+exec", "mt.cfg"]], cwd=ETDIR if mod == "vanguard" else g)
    t = time.time()
    while time.time() - t < 75 and p.poll() is None:
        time.sleep(1)
    done = p.poll() is not None
    if not done:
        p.kill()
    text = clean_log(log)
    (LOGS / f"mod_{mod}_load.log").write_text(text, "utf-8")
    shots = [f for f in (g / mod / "screenshots").glob("*.jpg")] if (g / mod / "screenshots").exists() else []
    out = BUILD / "screenshots" / "mods"
    out.mkdir(parents=True, exist_ok=True)
    for f in shots:
        shutil.copy2(f, out / f"{mod}_{f.name}")
    ok = len(shots) == len(PLACES) and not re.search(r"^\*+\s*\nERROR", text, re.M)
    return mod, ok, f"{len(shots)}/{len(PLACES)} pictures, {time.time() - t:.0f} s", judge(text)


MAP = os.environ.get("MAP", MAPNAME)                       # another map to compare the bots of a mod


def rcon(port, text):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(b"\xff\xff\xff\xffrcon mt " + text.encode(), ("127.0.0.1", port))


def bots(mod, pk3, i, count=12, speed=int(os.environ.get("SPEED", 6)), limit=560):
    g, port = prepare(mod, pk3, "bots"), int(os.environ.get("PORT", 28720)) + i
    omni = bottest.private_bots(port)
    if mod == "vanguard" and os.environ.get("OWNBOT"):
        shutil.copytree(D / "x_vanguard/vanguard/omni-bot", omni, dirs_exist_ok=True)
    if MAP != MAPNAME:
        for f in (ETDIR / "legacy" / "omni-bot" / "et" / "nav").glob(f"{MAP}*"):
            shutil.copy2(f, omni / "et" / "nav" / f.name)
    mix = [3, 2, 3, 4, 5, 1, 2, 3, 4, 2]
    add = [w for t in (1, 2) for k in range(count // 2) for w in (f"bot addbot {t} {mix[k % 10]}", "wait 4")]
    (g / mod / "mt.cfg").write_text("\n".join(["bot difficulty 4", "bot maxbots -1", *add, f"timescale {speed}"]) + "\n")
    log = LOGS / f"mod_{mod}_bots.log"
    con = g / mod / "etconsole.log"
    con.unlink(missing_ok=True)
    exe = [ETDIR / "etlded.exe", "+set", "fs_basepath", ETDIR] if mod == "vanguard" else [g / "etded.exe", "+set", "fs_basepath", g]
    args = dict(fs_homepath=g, fs_game=mod, dedicated=1, logfile=2, net_port=port, sv_pure=0, sv_punkbuster=0, sv_maxclients=24, com_hunkMegs=128, omnibot_enable=1, omnibot_path=omni,
                g_gametype=2, g_doWarmup=0, g_warmup=5, g_userTimeLimit=30, sv_cheats=1, rconPassword="mt")
    p = consolerun.start(log, exe + [w for k, v in args.items() for w in ("+set", k, v)] + ["+devmap", MAP], ETDIR if mod == "vanguard" else g)
    job, t, text, joined = bottest.tie(p), time.time(), "", False
    while time.time() - t < limit and p.poll() is None:
        time.sleep(2)
        text = clean_log(con) + log.read_text("latin-1")
        if not joined and time.time() - t > 25:                # the warmup and its map restart are over, bots that join before it get lost in some mods
            rcon(port, "exec mt.cfg")
            joined = True
        if re.search(r"truck escaped|Timelimit hit", text):
            time.sleep(1)
            break
    bottest.ctypes.WinDLL("kernel32").TerminateJobObject(job, 1)
    p.wait()
    text = clean_log(con) + log.read_text("latin-1")
    (LOGS / f"mod_{mod}_bots_full.log").write_text(text, "utf-8")
    seen = {}
    for m in re.finditer(r"FALKENBOT (\d+) (.*)", text):
        seen.setdefault(m[2].strip(), int(m[1]))
    end = next((s for w, s in seen.items() if "Allies win" in w), None)
    note = f"Allies win at {end // 60}:{end % 60:02d}" if end else "Axis hold until the time limit" if "Timelimit hit" in text else "NO RESULT"
    return mod, note != "NO RESULT", f"{note}, {len(seen)} stages, {time.time() - t:.0f} s", judge(text)


if __name__ == "__main__":
    pk3, kind = Path(sys.argv[1]).resolve(), sys.argv[2]
    todo = sys.argv[3:] or [m for m, (_, bot) in MODS.items() if kind == "load" or bot]
    with ThreadPoolExecutor(2 if kind == "load" else 3) as ex:
        res = list(ex.map(lambda q: globals()[kind](q[1], pk3, q[0]), enumerate(todo)))
    for mod, ok, note, bad in res:
        print(f"{mod:9s} {'OK    ' if ok else 'FAILED'} {note}")
        for l in bad[:8]:
            print("            ", l)
    sys.exit(not all(r[1] for r in res))
