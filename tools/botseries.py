"""Several bot matches side by side: how long does a round take, and who wins?

Runs tools/bottest.py with different team sizes on ports of their own and prints one line per match.
Usage: botseries.py [--pk3 file] [--sizes 12,12,12,12,8,8,16,16] [--jobs 4] [--speed 6] [--debug]"""
import argparse
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from common import *

SHOW = ("culvert", "sewer grate", "sewer boarded up", "power", "control room captured", "key card taken", "vault", "tapes taken", "transmission complete")


def match(job):
    i, bots, a = job
    port = a.port + i
    cmd = [sys.executable, ROOT / "tools" / "bottest.py", "--bots", bots, "--port", port, "--speed", a.speed, "--limit", a.limit]
    r = subprocess.run([str(c) for c in cmd + (["--pk3", a.pk3] if a.pk3 else []) + (["--from", a.other] if a.other else []) + (["--debug"] if a.debug else [])], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    (LOGS / f"botseries_{port}.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
    log = (LOGS / f"bottest_{port}.log").read_text("utf-8", "replace")
    seen = {}
    for m in re.finditer(r"FALKENBOT (\d+) (.*)", log):
        seen.setdefault(m[2].strip(), int(m[1]))
    end = next((s for w, s in seen.items() if "Allies win" in w), None)
    winner = "Allies" if end is not None else "Axis" if "Timelimit hit" in log else "crash" if "Received signal" in log else "?"
    return i, bots, winner, end, seen, r.stdout


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pk3")
    p.add_argument("--sizes", default="12,12,12,12,8,8,16,16")
    p.add_argument("--port", type=int, default=27960)
    p.add_argument("--from", dest="other")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--speed", type=int, default=6)
    p.add_argument("--debug", action="store_true")
    p.add_argument("--limit", type=int, default=560)
    a = p.parse_args()
    fmt = lambda s: "  -  " if s is None else f"{s // 60:2d}:{s % 60:02d}"
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(match, [(i, int(n), a) for i, n in enumerate(a.sizes.split(","))]))
    print("match  bots  winner  end    " + "  ".join(f"{s[:14]:14s}" for s in SHOW))
    for i, n, w, end, seen, _ in res:
        print(f"{i:5d}  {n:4d}  {w:6s}  {fmt(end)}  " + "  ".join(f"{fmt(seen.get(s)):14s}" for s in SHOW))
    ends = [r[3] for r in res if r[3] is not None]
    if ends:
        print(f"Allies won {len(ends)} of {len(res)}: shortest {fmt(min(ends))}, median {fmt(int(statistics.median(ends)))}, longest {fmt(max(ends))}")
    print("without a result:", [r[0] for r in res if r[2] in ("?", "crash")] or "none")
    return 1 if any(r[2] in ("?", "crash") for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
