"""Spawns, objectives and all scripted entities."""
import layout as L


def build(m, terrain):
    m.ent("script_multiplayer", origin=(L.BX + 200, L.BY + 1700, L.Z[1] + 100), scriptname="game_manager")
    m.ent("info_player_intermission", origin=(1100, -1500, 420), angles="8 135 0")
    m.ent("info_player_deathmatch", origin=(0, -900, 60), angle=90)
    for team, side, (x, y, z) in (("red", 1, (L.BX + 800, L.BY + 600, L.Z[-2] + 40)), ("blue", 2, (*map(round, L.SPAWN["SW"]), round(terrain.spawn_z["SW"]) + 40))):
        m.ent("team_WOLF_objective", origin=(x, y, z + 20), description=team, spawnflags=side)
        for i in range(8):
            m.ent(f"team_CTF_{team}spawn", origin=(x + (i % 4) * 64, y + (i // 4) * 64, z), angle=90, spawnflags=3)
