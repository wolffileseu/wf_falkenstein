"""Bot-only match on a dedicated server: do the bots play through the whole map?

Starts etlded with Omni-Bot, our waypoints and scripts (src/omni-bot) and a private
copy of the bundled bot files under build/bots/, fills both teams, speeds the game
up and lists from the log which stages were completed, and when (game time).
Usage: bottest.py [--bots 12] [--axis n] [--minutes 30] [--speed 6] [--stage | --pk3 file]
                  [--limit 1200] [--difficulty 4] [--net] [--exec "cmd;cmd"]
  --stage   test the loose files of the last build instead of the newest pk3
  --zip     use the bot files from dist/wf_falkenstein_bots.zip instead of src/omni-bot
  --fill    let "bot maxbots" fill the teams, like in the instructions for players
  --limit   hard limit in real seconds, the server is killed then
  --net     only copy the omni-bot files, do not start anything"""
import argparse
import ctypes
import re
import subprocess
import time
import zipfile

import consolerun
from common import *

PORT = 27941
BOTS = BUILD / "bots"
STAGES = ["main gate", "rear turnstile", "culvert", "mantrap", "control room captured", "power", "vault", "tapes taken", "uplink established",
          "transmission complete", "hall of fame open", "plaque 1 loaded", "plaque 2 loaded", "plaque 3 loaded", "truck escaped, Allies win"]


def tie(process):
    """Windows job object: the server dies with this script, however that ends."""
    k = ctypes.WinDLL("kernel32")
    k.CreateJobObjectW.restype = ctypes.c_void_p
    job = ctypes.c_void_p(k.CreateJobObjectW(None, None))
    info = (ctypes.c_byte * (144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112))()
    ctypes.c_uint32.from_buffer(info, 16).value = 0x2000                     # KILL_ON_JOB_CLOSE
    k.SetInformationJobObject(job, 9, info, len(info))
    k.AssignProcessToJobObject(job, ctypes.c_void_p(int(process._handle)))
    return job                                           # closed with the process that holds it


def private_bots(port, packed=False, other=None):
    """Bundled Omni-Bot without the foreign maps, plus our own files."""
    src, dst = ETDIR / "legacy" / "omni-bot", BOTS / f"omni-bot_{port}"
    for d in ("global_scripts", "et/scripts"):
        sync_tree(src / d, dst / d)
    for d in ("et/nav", "et/user", "et/logs"):
        (dst / d).mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "omnibot_et.dll", dst / "omnibot_et.dll")
    for f in (dst / "et" / "user").glob("omni-bot.cfg"):
        f.unlink()                                       # saved settings of the last run
    if packed:                                           # what the players get
        with zipfile.ZipFile(ROOT / "dist" / f"{MAPNAME}_bots.zip") as z:
            z.extractall(dst.parent / f"unzipped_{port}")
        own = dst.parent / f"unzipped_{port}" / "omni-bot"
    else:
        own = Path(other) if other else ROOT / "src" / "omni-bot"
    for f in own.rglob("*.*"):
        shutil.copy2(f, dst / f.relative_to(own))
    return dst


TRACE = """
global TraceBots = function()
{
	for ( ;; )
	{
		foreach ( bot in BotTable )
		{
			if ( !bot.HasEntityFlag( ENTFLAG.DEAD ) )
			{
				p = bot.GetPosition();
				carry = "";
				if ( bot.HasEntityFlag( ENTFLAG.CARRYINGGOAL ) ) { carry = " CARRIER"; }
				print( "TRACE " + bot.GetTeam() + " " + ToInt( p.x ) + " " + ToInt( p.y ) + " " + ToInt( p.z ) + " " + bot.Name + " " + bot.GetHighLevelGoalName() + carry );
			}
		}
		sleep( 2 );
	}
};
global PlainJoin = OnBotJoin;
global OnBotJoin = function( bot )
{
	PlainJoin( bot );
	if ( !Map.Tracing ) { Map.Tracing = true; thread( TraceBots ); }
};
"""


def stuck(text):
    """Places where a bot gave up and killed itself or fell to death, from the last trace before it."""
    last, count = {}, {}
    for m in re.finditer(r"TRACE (\d) (-?\d+) (-?\d+) (-?\d+) (\S+) ?(.*)|killed (\S+) by (MOD_SUICIDE|MOD_FALLING)", text):
        if m[5]:
            last[m[5]] = (*(int(q) for q in m.group(1, 2, 3)), int(m[4]) - SHIFT, m[6])
        elif m[7] in last:
            t, x, y, z, goal = last[m[7]]
            k = (m[8][4:].lower(), t, round(x / 64) * 64, round(y / 64) * 64, z // 32 * 32, goal)
            count[k] = count.get(k, 0) + 1
    for k, n in sorted(count.items(), key=lambda q: -q[1])[:30]:
        print(f"   {n} x {k[0]:8s} {'Axis  ' if k[1] == 1 else 'Allies'} near {k[2:5]} {k[5]}")


def prepare_home(a):
    h = home("bots") if a.stage else BUILD / "home" / f"bots_{a.port}"
    (h / "legacy").mkdir(parents=True, exist_ok=True)
    for f in (h / "legacy").glob("*.pk3"):
        f.unlink()
    if not a.stage:
        # no junction to the stage folder here: nothing but the pk3 is tested
        pk3 = Path(a.pk3) if a.pk3 else max((ROOT / "dist").glob(f"{MAPNAME}_*.pk3"), key=lambda p: p.stat().st_mtime)
        shutil.copy2(pk3, h / "legacy" / pk3.name)
        print("map from", pk3.name)
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bots", type=int, default=12)
    ap.add_argument("--axis", type=int, help="number of Axis bots, default half")
    ap.add_argument("--minutes", type=int, default=30, help="time limit of the match")
    ap.add_argument("--speed", type=float, default=6)
    ap.add_argument("--limit", type=int, default=1200)
    ap.add_argument("--difficulty", type=int, default=4)
    ap.add_argument("--stage", action="store_true")
    ap.add_argument("--pk3")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--from", dest="other", help="folder with other bot files, for comparisons with an older version")
    ap.add_argument("--fill", action="store_true")
    ap.add_argument("--net", action="store_true")
    ap.add_argument("--exec", default="", help="further console commands, separated by ;")
    ap.add_argument("--trace", action="store_true", help="log all bot positions and list where they got stuck")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--debug", action="store_true", help="run under tools/crashtrace.py; a crash is written to build/logs/crash_<port>.txt")
    a = ap.parse_args()
    bots = private_bots(a.port, a.zip, a.other)
    if a.net:
        return 0
    if a.trace:
        f = bots / "et" / "nav" / f"{MAPNAME}.gm"
        f.write_text(f.read_text("utf-8") + TRACE, encoding="utf-8")
    h = prepare_home(a)
    axis = a.bots // 2 if a.axis is None else a.axis
    # classes: 1 soldier 2 medic 3 engineer 4 field ops 5 covert ops
    mix = [3, 2, 3, 4, 5, 1, 2, 3, 4, 2]
    add = [f"bot addbot {t} {mix[i % len(mix)]}" for t, n in ((1, axis), (2, a.bots - axis)) for i in range(n)]
    join = [f"bot maxbots {a.bots}", f"wait {a.bots * 12 + 40}"] if a.fill else ["bot maxbots -1", *[x for c in add for x in (c, "wait 4")]]
    cfg = ["wait 200", f"bot difficulty {a.difficulty}", *join, *a.exec.split(";"), f"timescale {a.speed}"]
    (h / "legacy" / "bottest.cfg").write_text(lower_cfg("\n".join(c for c in cfg if c.strip()) + "\n"))
    cmd = [ETDIR / "etlded.exe", *engine_args(h), "+set", "dedicated", "1", "+set", "fs_game", "legacy", "+set", "net_port", a.port, "+set", "sv_maxclients", str(max(24, min(64, a.bots + 2))),
           "+set", "omnibot_enable", "1", "+set", "omnibot_path", bots, "+set", "g_gametype", "2", "+set", "g_doWarmup", "0", "+set", "g_warmup", "5",
           "+set", "g_userTimeLimit", a.minutes, "+devmap", MAPNAME, "+exec", "bottest.cfg"]
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"bottest_{a.port}.log"
    if a.debug:
        report = LOGS / f"crash_{a.port}.txt"
        report.unlink(missing_ok=True)
        cmd = [sys.executable, ROOT / "tools" / "crashtrace.py", report, *cmd]
    for attempt in range(8):
        log.write_text("")
        p = consolerun.start(log, cmd, ETDIR)
        job = tie(p)
        t0, text = time.time(), ""
        try:
            while time.time() - t0 < a.limit and p.poll() is None:
                time.sleep(2)
                text = log.read_text("utf-8", "replace")
                if re.search(r"truck escaped|Timelimit hit|Exit: ", text, re.M):
                    time.sleep(1)
                    break
        finally:
            ctypes.WinDLL("kernel32").TerminateJobObject(job, 1)          # helper and server together
            p.wait()
        text = log.read_text("utf-8", "replace")
        if "InitGame" in text or "map script loaded" in text or p.returncode != 11:
            break                                        # etlded sometimes crashes before the map is loaded
    if "Received signal" in text:
        print("SERVER CRASHED:", re.search(r"Received signal \d+", text)[0])
    done = [(int(m[1]), m[2].strip()) for m in re.finditer(r"FALKENBOT (\d+) (.*)", text)]
    fmt = lambda s: f"{s // 60:2d}:{s % 60:02d}"
    print(f"{a.bots - axis} Allies against {axis} Axis, {time.time() - t0:.0f} s real time")
    for t, what in done:
        print("  ", fmt(t), what)
    seen = {w for _, w in done}
    ways = {"main gate", "rear turnstile", "culvert"}
    missing = [s for s in STAGES if s not in seen and s not in ways] + ([] if seen & ways else ["a way into the yard"])
    print("not reached:", ", ".join(missing) or "nothing, complete match")
    errors = [l for l in text.splitlines() if re.search(r"\.gm\(|runtime error|ERROR Loading|Invalid navigation|Invalid Waypoint|not found", l) and not re.search(r"\.cfg|config", l)]
    for l in list(dict.fromkeys(errors))[:15]:
        print("   script:", l[:200])
    if a.trace:
        stuck(text)
    return 1 if missing or errors else 0


if __name__ == "__main__":
    sys.exit(main())
