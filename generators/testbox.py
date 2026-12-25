"""Closed test room used to prove the toolchain works (milestone M0)."""
from mapfmt import ROOT, Map, box, hull

W = "textures/"
m = Map(message="wf_testbox", mapcoordsmins="-1024 1024", mapcoordsmaxs="1024 -1024")
wall, floor = "xlab_wall/xwall_c09", "xlab_floor/xfloor_c01"
R, H, T = 512, 256, 16
m.add(box(-R - T, -R - T, -T, R + T, R + T, 0, {"t": floor}),
      box(-R - T, -R - T, H, R + T, R + T, H + T, {"b": wall}),
      box(-R - T, -R, 0, -R, R, H, {"e": wall}), box(R, -R, 0, R + T, R, H, {"w": wall}),
      box(-R - T, -R - T, 0, R + T, -R, H, {"n": wall}), box(-R - T, R, 0, R + T, R + T, H, {"s": wall}))
m.add(box(-64, -64, 0, 64, 64, 64, "common/caulk", True),
      hull([(128, 128, 0), (256, 128, 0), (256, 256, 0), (128, 256, 0), (192, 192, 128)], wall, True))
for x, y in ((-256, -256), (256, -256), (0, 256)):
    m.ent("light", origin=(x, y, 224), light=400)
m.ent("script_multiplayer", origin=(0, 0, 200), scriptname="game_manager")
m.ent("info_player_intermission", origin=(-300, -300, 180), angles="15 45 0")
m.ent("info_player_deathmatch", origin=(0, -200, 40), angle=90)
for team, side, y in (("red", 1, -400), ("blue", 2, 400)):
    m.ent(f"team_CTF_{team}spawn", origin=(0, y, 32), angle=90 if y < 0 else 270, spawnflags=3)
    m.ent("team_WOLF_objective", origin=(64, y, 48), description="Base " + team, spawnflags=side)
m.save(ROOT / "build" / "testbox" / "maps" / "wf_testbox.map")
