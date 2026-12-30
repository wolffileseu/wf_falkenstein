"""Does a full Axis team get out of its first spawn on -2? Axis bots only; all are killed at once several times and
come back in one wave. Every used spawn point must be left within ten seconds, nobody may be stuck in somebody else.
Usage: spawntest.py [bots] [port]"""
import argparse
import re
import sys
import time

import bottest
from common import *

n, port = int(sys.argv[1]) if len(sys.argv) > 1 else 8, int(sys.argv[2]) if len(sys.argv) > 2 else 27931
WAVES = 3
LUA = """
local now, BASE = 0, 7                -- seventh spawn flag of the map: Security Center
local born, wave, nextkill, tele = {}, 0, 0, 0
local function pos(c) return et.gentity_get(c, "r.currentOrigin") end
local function alive(c) return et.gentity_get(c, "pers.connected") == 2 and et.gentity_get(c, "sess.sessionTeam") == 1 and et.gentity_get(c, "health") > 0 end
function et_InitGame(t) nextkill = t + %d end
function et_Obituary(v, k, mod) if wave > 0 and k ~= 1022 then local p = pos(v) et.G_Print(string.format("SPAWNTEST death mod %%d at %%d %%d %%d\\n", mod, p[1]//1|0, p[2]//1|0, p[3]//1|0)) end end
function et_ClientSpawn(c, revived)
  if wave > 0 and et.gentity_get(c, "sess.sessionTeam") == 1 then born[c] = { t = now, p = pos(c), w = wave, far = 0 } end
end
function et_RunFrame(t)
  now = t
  for c = 0, 23 do if et.gentity_get(c, "pers.connected") == 2 then et.gentity_set(c, "sess.userSpawnPointValue", BASE) end end
  for c, b in pairs(born) do
    if alive(c) then
      local p = pos(c)
      local d = math.sqrt((p[1]-b.p[1])^2 + (p[2]-b.p[2])^2)
      if d > b.far then b.far = d end
      if b.far > 100 and not b.left then b.left = t - b.t end
    end
  end
  if t > nextkill then
    for c, b in pairs(born) do
      et.G_Print(string.format("SPAWNTEST wave %%d bot %%d at %%d %%d %%d far %%d left %%d\\n", b.w, c, b.p[1]//1|0, b.p[2]//1|0, b.p[3]//1|0, b.far//1|0, (b.left or -1)//1|0))
    end
    born = {}
    if wave == %d then et.G_Print("SPAWNTEST DONE\\n") nextkill = t + 999999 return end
    wave = wave + 1
    nextkill = t + 20000
    for c = 0, 23 do if alive(c) then et.G_Damage(c, 1022, 1022, 500, 8, 0) end end
  end
end
""" % (20000 + 600 * n, WAVES)
bots = bottest.private_bots(port)
h = bottest.prepare_home(argparse.Namespace(stage=False, port=port, pk3=None))
(h / "legacy" / "spawntest.lua").write_text(LUA)
mix = [3, 2, 3, 4, 5, 1, 2, 3, 4, 2]
(h / "legacy" / "spawn.cfg").write_text("\n".join(["wait 200", "bot maxbots -1", *[x for i in range(n) for x in (f"bot addbot 1 {mix[i % 10]}", "wait 4")], "timescale 2"]) + "\n")
cmd = [ETDIR / "etlded.exe", *engine_args(h), "+set", "dedicated", "1", "+set", "fs_game", "legacy", "+set", "net_port", port, "+set", "sv_maxclients", "24", "+set", "omnibot_enable", "1", "+set", "omnibot_path", bots,
       "+set", "g_gametype", "2", "+set", "g_doWarmup", "0", "+set", "g_warmup", "5", "+set", "lua_modules", "spawntest.lua", "+set", "g_userAxisRespawnTime", "5", "+devmap", MAPNAME, "+exec", "spawn.cfg"]
log = LOGS / f"spawntest_{n}.log"
for _ in range(8):
    log.write_text("")
    p = bottest.consolerun.start(log, cmd, ETDIR)
    job, t0, text = bottest.tie(p), time.time(), ""
    while time.time() - t0 < 130 and p.poll() is None and "SPAWNTEST DONE" not in text:
        time.sleep(1)
        text = log.read_text("utf-8", "replace")
    bottest.ctypes.WinDLL("kernel32").TerminateJobObject(job, 1)
    p.wait()
    if "InitGame" in text or "SPAWNTEST" in text:
        break
rows = [tuple(map(int, m)) for m in re.findall(r"SPAWNTEST wave (\d+) bot (\d+) at (-?\d+) (-?\d+) (-?\d+) far (-?\d+) left (-?\d+)", text)]
deaths = re.findall(r"SPAWNTEST death mod (\d+ at .*)", text)
bad = [r for r in rows if r[6] < 0]
slow = max((r[6] for r in rows), default=0)
spots = {r[2:4] for r in rows}
double = [k for k in {(r[0], *r[2:4]) for r in rows} if sum((r[0], *r[2:4]) == k for r in rows) > 1]
print(f"{n} bots: {len(rows)} spawns in {WAVES} waves on {len(spots)} points, slowest left after {slow / 1000:.1f} s, on -2: {sum(r[4] < -300 for r in rows)}, never left: {bad}, two on one point: {double}, other deaths: {deaths}")
ok = "SPAWNTEST DONE" in text and len(rows) == n * WAVES and not bad and not deaths and all(r[4] < -300 for r in rows)
print("spawntest", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
