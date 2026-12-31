# wf_falkenstein — Concept

**Operation: Uplink** · objective map for Wolfenstein: Enemy Territory 2.60b and ET: Legacy
By **wahke** for the community of [Wolffiles.eu](https://wolffiles.eu)

This document describes the map as it is built today (1.0.10, December 2026). Measures and rooms are in [LAYOUT.md](LAYOUT.md), the history in [STATUS.md](../STATUS.md) (both German). The original plan from before the first build is in the Git history.

## 1. Idea

For years Wolffiles.eu has been collecting the maps and mods of the Enemy Territory scene. This map shows an invented place where that archive could live: a datacenter in a valley, at night, in the rain. It is a proper objective map and a bow to the community at the same time, with mods, maps and testers on its walls.

**Story:** Two private security teams fight over the archive of "Project Wolffiles". The Allies are to steal the Master Tapes and send them through the dish on the roof before the racks are seized. The Axis are the night shift of the house and defend their workplace.

| | |
|---|---|
| Players | 6 on 6 to 12 on 12 |
| Time limit | 30 minutes; when it runs out, the Axis win |
| Allied respawn | 10 seconds |
| Axis respawn | 20 seconds, 15 after the Control Room was taken for the first time |
| Bots | Omni-Bot with waypoints of its own (`dist/wf_falkenstein_bots.zip`) |

## 2. The place

It is based on the hand sketches and terrain data of the author (`referenzen/`).

- **Valley:** 10240 × 10240 units with cliffs all around. Roads lead from all four corners to the compound, hills between them block the view. Every corner has an Allied spawn, the start is in the southwest. Finger posts at every fork point to the main gate, the turnstile, the drainage culvert and the tunnel.
- **Compound:** a high fence with razor wire, the main gate in the south with a registration hut, a turnstile in the north, a watchtower with machine guns, two Axis outposts, a generator house with a tunnel to -2.
- **Brook:** runs south along the western fence, towards Wolfsgrund. A sewer leads from it below the yard to the Power Distribution on -1.
- **Road tunnel** in the southeast: the way to Wolfsgrund, the village of the second map.

| Level | What is there |
|---|---|
| Roof | large moving satellite dish, Uplink Terminal, air conditioning, solar panels |
| +2 | Hall of Fame with the three plaques, office of the map testers, machine gun windows, later an Axis spawn |
| +1 | Control Room, offices (the Key Card is here), canteen, break room, washrooms |
| 0 | reception, mantrap, rear hall, two wings, Command Post |
| -1 | server hall as a maze of racks, Tape Vault, Power Distribution, gallery of the ET mods |
| -2 | Axis spawn, Security Center with the camera monitor, batteries and plant rooms |

## 3. How it is played

1. **Into the compound.** There are three ways:
   - the **main gate** with dynamite
   - the **turnstile** at the rear with a satchel charge or dynamite, so a Covert Ops can get in alone
   - the **sewer** at the brook: one grate at its entrance and one at its end, both need dynamite. Axis engineers can board up the inner hole again. This way does not open the yard, but it leads straight to the Power Distribution.
2. **Mantrap.** An engineer bypasses the card reader on the ground floor. That also opens the service tunnel and the ladder beside the rain pipe to the roof.
3. **Control Room** on +1: whoever holds the flag has a forward spawn. The Axis can take it back until the tapes have been stolen for the first time.
4. **Tape Vault** with two locks, in any order:
   - carry the **Key Card** from the office on +1 to the reader at the vault door
   - blow up the **Power Distribution** on -1, which also opens the basement gates
5. **Uplink.** Take the Master Tapes to the roof and stay near the terminal for 60 seconds. When the last Ally walks away, the transmission pauses. If the Axis blow up the terminal, it has to be repaired and the time starts again.
6. **Finale with the truck.** After the transmission the Hall of Fame opens. Three plaques go onto the truck in the yard, then through the main gate to the tunnel. The truck only drives with an Ally near it, the Axis can stop it with dynamite. The Allies win when it is through the tunnel.

And there is the **Command Post** on the ground floor, which both teams can build and blow up.

## 4. What the teams can do

| Class | Allies | Axis |
|---|---|---|
| Engineer | blow things up, mantrap, repair terminal and truck | board up the sewer, mines, defuse dynamite, blow up terminal and truck |
| Covert Ops | turnstile with a satchel charge, tree stands in the forest | watchtower and windows |
| Field Ops | ammunition, artillery on the yard | artillery on the roads |
| Medic | keeps the long pushes alive | keeps the narrow places alive |
| Soldier | clears the Control Room and the stairs | machine guns on the tower and on +2 |

Shortcuts for the Axis only: the hot aisle behind the racks on -1, and the basement gates while the power is on.

## 5. Style

- **Believable, not science fiction:** concrete, sheet metal, cable trays, real equipment in a logical order. Batteries, breakers, UPS and distribution belong together, every cable ends at a device.
- **Night and rain:** few warm lamps, much shadow, a thunderstorm over the mountains.
- **Light by area:** reception bright, cold aisles blue, hot aisles red, plant rooms yellowish, Control Room dimmed.
- **Surfaces** from real photographs by Poly Haven (CC0), models of our own.
- **Orientation:** floor plans at the stairs; map and compass change with the floor.
- **Sound:** about 250 sources, fans, hum, brook, forest, thunder depending on the distance.

## 6. Life and easter eggs

- **Three plaques in the Hall of Fame:** modders, mappers and the people behind this map (`hall_of_fame.txt`).
- **Posters** of real maps all over the building, the six original maps of the game beside the door of the Hall of Fame.
- **Surveillance:** ten cameras, all live on the monitor in the Security Center, with two buttons to switch.
- **Vending machines** in the break room sell cans and bags that heal.
- **A guard** with a donut in the registration hut.
- **A developer** whose light compile has been standing at 99 % since 2003, and a **LAN party camp** with a red telephone, both under the corner stairs.
- **Office of the map testers** with their names on the whiteboard.
- **Gallery of the ET mods** on -1, and levelshots of well-known custom maps on the walls.
- **Sewer:** a rubber duck, and a nook where somebody moved in with an old PC.
- **WolfDOS PC** in the Hall of Fame, and the author in more than one place.
- **Lost & Found** with forgotten things from the six original maps, in the rear hall.
- **Five garden gnomes** hidden all over the map. Whoever shoots the last one triggers a message for everybody.
- **Cat** on the warm rack in the control room, a **red button** nobody should press, a **games machine** with a game of its own and a **printer** with an eternal paper jam.
- **Washrooms** where everything works.
- **Hints at Wolfsgrund:** the town sign, the tunnel, the lettering at the brook.

## 7. Technology

| | |
|---|---|
| How it is made | everything is generated by code (`generators/`), handmade parts from `manual/` are mixed in |
| Brushes | about 12,600, of them 11,500 detail |
| BSP and pk3 | about 41 MB and 79 MB |
| Original 2.60b | needs `+set com_hunkMegs 128`; ET: Legacy needs nothing |
| Limits of the engine | all 18 `trigger_objective_info` are in use; only one live picture or mirror at a time; file paths up to 63 characters |
| Checks | gaps, ways, collisions, eight automatic play tests, bot matches, start in the original 2.60b |

## 8. Still open

- Balance with human players: in the bot matches the Allies have always won so far, bots defend badly.
- Some rooms are still empty.

Want to build your own version? See [MAKE_YOUR_OWN.md](MAKE_YOUR_OWN.md). License: CC BY-NC-SA 4.0.
