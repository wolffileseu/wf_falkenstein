# wf_falkenstein — Complete Map Concept

**Project name:** `wf_falkenstein`
**Ingame title:** *Operation: Uplink — Datacenter Raid*
**Base game:** Wolfenstein: Enemy Territory / ET:Legacy
**Map type:** Multi-stage Objective (Allied attack vs. Axis defense)
**Target player count:** 6v6 to 12v12 (public-server friendly)
**Estimated round duration:** 25–30 minutes
**Commissioned by:** Wolffiles.eu Community

---

## 1. Vision and Concept

### The core idea

Wolffiles.eu has been the archive of the Wolfenstein/Enemy Territory community
for years. Thousands of maps, mods and files are hosted there — on real servers,
in a real Hetzner datacenter (Falkenstein, Saxony, Germany). This map flips the
concept: instead of a fictional WW2 setting, we show the **actual location where
the files live**, translated into a playable ET map.

The result is a **meta-map** about the community itself — playable game content
and a love letter to Wolffiles' history at the same time.

### Setting

A modern datacenter campus in Hetzner style: low-rise functional buildings,
double security fence with razor wire, massive AC units on the roof, backup
diesel generators outside, sodium flood lights, a truck loading bay. The play
time is **night with light drizzle**, creating an industrial-tactical atmosphere
similar to *Heat*, *Rainbow Six Siege*, or *Mr. Robot*.

### Story / briefing

> *"Two private security teams have been hired by competing corporations.
> **Blue Team** (Allied) was contracted to extract critical data from the
> 'Project Wolffiles' archive and transmit it via rooftop uplink to a recovery
> server before the provider seizes the racks. **Red Team** (Axis) is the
> in-house security crew — they're defending their workplace."*

This setting solves two problems with the classic ET map: it provides a
plausible reason for modern architecture instead of WW2 bunkers, and it gives
both teams a credible motivation beyond the "good guys vs. bad guys" framing.

### Stylistic inspirations

| Source | What we adopt |
|---|---|
| Hetzner Falkenstein datacenter | Architecture, rack design, exterior |
| Heat (1995, Michael Mann) | Tactical vibe, lighting, night atmosphere |
| Rainbow Six Siege (Bank, Border) | Multi-level layout, sightlines |
| Mr. Robot (Steel Mountain) | Server-hall aesthetic, cable management |
| ET classics (Radar, Battery) | Stage flow, spawn balance, objective pacing |

---

## 2. Areas and buildings in detail

The map consists of 9 connected areas arranged along a logical west-east axis.
Allied attack from the west, Axis defend toward the east.

### 2.1 Allied spawn — parking lot and forest edge

**Purpose:** Allied starting point. Forward operating base.

**Visual description:** An asphalted parking lot with a few parked civilian
vehicles (vans, SUVs), a small container unit as Allied HQ, forest edge in the
background, rain, flood-light from mast spotlights. Razor-wire fence on the
east side bounds the area against the datacenter.

**Gameplay:** Generous spawn zone, multiple exit points for different routes,
a crate pallet as an ammo cabinet, a radio station as a CP build location.
Allied have 2-3 class cabinets here for weapon swaps.

**Size:** approx. 1024 × 768 units, 2 stories deep

---

### 2.2 Perimeter fence and main gate (Stage 1)

**Purpose:** First line of defense. Allied must choose **one** of three options
to gain access:

1. **Bolt-cutter breach** at the north fence section (Engineer tool, 5 seconds)
2. **Demolition of the main gate** (dynamite, classic)
3. **Small tunnel** under the fence at the south side (Engineer can shovel it open)

The multi-option setup massively increases replayability — a coordinated team
switches routes depending on Axis positioning.

**Visual:** High NATO-style fence with razor-wire topping, large steel sliding
gate with Hetzner-style logo (custom "WF" logo), guardhouse, barrier arm,
camera masts.

**Axis defense:** Watchtower with MG nest covering all three options (sniper /
MG40 / Panzerfaust). However, the watchtower has only one narrow staircase, so
it's also a trap if Allied breach Stage 1.

---

### 2.3 Reception / lobby

**Purpose:** Transition area after Stage 1. First indoor zone.

**Visual description:** Clinical white reception hall, low desk with two
reception monitors, seating area with grey sofas, framed Hetzner-style awards
on the walls, plants in concrete pots, doormat with "Wolffiles" logo.

**Gameplay:** Mid-sized room with three exits — straight ahead to the mantrap
(main route), staircase up to the office wing (secondary route / sniper
platform), south door into the cafeteria (flank route). Cover: reception desk,
low seating groups, columns. Well lit, few shadows.

---

### 2.4 Mantrap corridor (Stage 2)

**Purpose:** Second objective. Narrow security corridor between reception and
the actual tech zone, only passable after hacking a card reader.

**Mechanic:** Allied must complete a **construction timer** at a card reader
(Engineer, 30-second build, can be interrupted by damage). Once built, both
mantrap doors open and stay open until end of round.

**Visual:** Two parallel glass sliding doors in a narrow corridor. Between the
doors a 4×4 meter room with camera, floor scale, blinking LED strip. While
Stage 2 is incomplete, both doors are closed and the card reader glows red.
After construction, green.

**Axis defense:** Allied are vulnerable during the 30-second construction
timer. Axis can flank from two sides (above through the mantrap, from the side
through a service window). Classic defensive choke point.

---

### 2.5 NOC — Network Operations Center (Stage 3)

**Purpose:** Third objective. **Forward spawn area for Allied** when captured.

**Mechanic:** Capture-flag mechanic similar to a "neutralizable forward base".
Allied must capture the flag in the center of the room (stand in zone for
10 seconds), Axis can recapture until Stage 4 is completed.

**Visual description:** Largest room past the mantrap. A central elevated
operator "pit" with 6 operator chairs, U-shaped consoles facing the
**video wall**: 12 large displays (4×3 grid) showing:
- Live feeds from security cameras around the map (easter egg!)
- A W:ET server browser with fake server list
- Network topology maps with Wolffiles IPs
- Tickets list (easter egg, see Section 6)

Above the pit hangs a second-floor gallery from which snipers have sightlines
into the NOC.

**Gameplay:** Multiple entrances (from mantrap, from server hall, from upper
gallery), plenty of cover from consoles, classic "King of the Hill" battle.

---

### 2.6 Server hall — cold and hot aisle

**Purpose:** Large central room, connection between NOC and tape vault.
**Not a direct objective**, but the visual centerpiece of the map.

**Visual description:** Long hall with two parallel server-rack rows.
- **Cold aisle:** white-blue lit, cool, well-maintained, raised floor with
  ventilation grates.
- **Hot aisle:** red-orange lit, "warm", less lighting.
- Massive cable trays, power rails, and fire-suppression sprinklers run
  across the ceiling.
- Hetzner-style racks labeled with real Wolffiles hostnames (see Section 6).
- One person high (~96 units), the racks block sightlines — great cover map.

**Gameplay:** Two long lanes (cold/hot) with short cross-connects between
racks. Ideal area for gunfights of all classes — snipers can shoot through
from the ends, SMG classes can dance around the racks, grenades are dangerous
in the tight corridors.

---

### 2.7 Tape vault / backup room (Stage 4)

**Purpose:** Fourth objective. Allied must steal LTO tapes and bring them to
the rooftop.

**Mechanic:** A single player can pick up the tapes object (slow run speed,
no sprint, can carry weapons). If the carrier dies, the object drops and can
be picked up by a teammate or by Axis. Allied must bring it to the rooftop
uplink area (Stage 5).

**Visual description:** Small secured room with armored door (automatically
unlocks after Stage 3). Inside: an **LTO tape robot** (automated backup
system), several rows of labeled LTO cartridges, thick vault aesthetic,
biometric scanner pedestal, an open briefcase with the "master tapes" as
pickup object.

**Axis defense:** Clear choke points at the entrance, little space inside the
vault itself — Axis defenders are better off using the corridor in front.
Once Allied has the tape, Axis is in retreat mode and must rush to the uplink.

---

### 2.8 Rooftop / uplink (Stage 5 — final objective)

**Purpose:** Final objective. Allied must deliver the stolen tape to the uplink
terminal and survive a 60-second transmit timer.

**Visual description:** Roof terrace of the server building. **Massive
satellite dish** as the central element, next to it a glass enclosure with the
uplink terminal (= device where the tape must be inserted).

Around it:
- AC units as cover
- Cable conduits and antenna masts
- A helipad to the north (not gameplay-relevant, atmosphere only)
- Sightlines down to the parking lot and into the forest
- Luxembourg flag on a pole (easter egg)
- Emergency exit stairs going down

**Mechanic:** Inserting tape into terminal (1 second) starts the 60-second
transmit timer. During the timer, Axis cannot retrieve the tape, but Allied
must defend the terminal — if all Allied in the area die and Axis can blow up
the terminal with dynamite, Stage 5 fails and the tape must be retrieved.

**Axis defense:** Two entrances to the roof (interior staircase from tape
vault, exterior fire escape on the south facade). Axis spawn close enough to
mount a final defensive action.

---

### 2.9 Axis spawn — security HQ

**Purpose:** Defender spawn. Located in a two-story security and admin
building to the east.

**Visual description:** Open-plan office look with rows of desks, monitor
wall, security lockers, weapons cabinet, small break room with couch and
coffee machine. Outside, a small fenced courtyard as spawn area.

**Gameplay:** Three exits — direct access to the server hall (main route),
via stairwell to the NOC gallery level, through the courtyard to the rooftop.
Axis spawn wave every 20 seconds, slightly reduced to 15 seconds when the
map is in Stage 4 or 5 (compensation for tighter defense window).

---

### 2.10 Side routes and Command Post

**South side route:** Cafeteria + employee entrance. Connection between
reception and server hall, does NOT bypass mantrap Stage 2 but offers flanking
options after Stage 2.

**North side route:** Maintenance tunnel (UPS room + generator room). Connects
Allied spawn area to server hall, initially **blocked** (smoking emergency
exit) and can only be cleared by Allied via demolition after Stage 2 as a
partial-optional objective. Once cleared, **alternative forward spawn point**
for Allied.

**Command Post:** Located in the reception area, in a former "manager's
office". When Allied build it → faster spawn wave and charge-bar boost.
When Axis hold it → small defense bonus for them. Classic ET CP mechanic.

---

## 3. Objective flow in detail (5 stages)

### Overview

| Stage | Allied action | Axis action | Time limit |
|---|---|---|---|
| 1 | Breach perimeter (3 options) | Hold watchtower | — (no timer) |
| 2 | Hack mantrap card reader | Interrupt the hack | — |
| 3 | Capture NOC (flag) | Defend / recapture flag | — |
| 4 | Steal master tapes | Prevent tape extraction | — |
| 5 | Transmit tape from rooftop | Stop transmission | 60 sec timer |

### Time pressure and pacing

- **Total duration:** 25–30 minutes (comparable to Goldrush, Fueldump)
- **Axis respawn:** 20 seconds default, reduced to 15 sec after Stage 3
- **Allied respawn:** 10 seconds default, no bonus from CP except charge bar
- **Allied must complete all 5 stages within the 30-min map time** or Axis win
- **Axis has no win conditions besides time** — no offensive push element

### Phase character

| Phase | Tempo | Character |
|---|---|---|
| Stages 1–2 | Fast | Outdoor → indoor transition, small skirmishes |
| Stage 3 | Medium | "Battle for the NOC" — highlight fight, multiple I/O |
| Stage 4 | Fast | Steal-and-run, very dynamic |
| Stage 5 | Very intense | Final stand, all players converge on roof |

---

## 4. Gameplay balance and class design

### Class weighting

| Class | Allied value | Axis value |
|---|---|---|
| **Engineer** | Very high (all 5 stages have construct/demo) | Medium (mantrap repair, CP defense) |
| **Soldier** | Medium | High (MG40 nests in watchtower, NOC, rooftop) |
| **Field Ops** | High (airstrikes on choke points) | Medium |
| **Medic** | Very high (long pushes need sustain) | High |
| **Covert Ops** | High (mantrap stealth, NOC flag steal) | Medium (sniper on watchtower, gallery) |

Recommended Allied class mix for pubs: **2 Engineer, 2 Medic, 1 Field Ops,
1 Covert Ops** (for a 6-player team).

### Sightlines and sniper spots

**Allied sniper positions:**
- Forest hill behind Allied spawn (long sightline to watchtower)
- Office wing gallery above reception (after Stage 1)
- NOC gallery upper floor (after Stage 3)
- Rooftop AC units as cover-sniper spots

**Axis sniper positions:**
- Watchtower (Stage 1, very strong, but a choke point)
- NOC gallery upper floor (defense)
- Rooftop cable conduits (for final defense)

### Route diversity

Allied have at least **2 routes** to each objective in every stage. This
prevents the classic choke-point-spam problem where one Axis MG blocks the
entire push.

---

## 5. Visual design and atmosphere

### Color palette

| Element | Color | Hex |
|---|---|---|
| Exterior concrete | Cool grey-blue | #5A6470 |
| Interior concrete | Warm light grey | #7C7770 |
| Steel/metal | Dark grey-blue tone | #404550 |
| Cold-aisle servers | Cyan blue | #2E8FB5 |
| Hot-aisle servers | Orange-red | #C7613A |
| Allied accent | Hetzner red | #DC0000 |
| Axis accent | Industrial yellow | #F2C500 |
| Emergency lighting | Deep red | #8B0000 |

The **electric-blue accent** recurs subtly in LED
strips, individual displays, and certain "WF" logos.

### Lighting concept

- **Exterior:** Few strong flood lights, lots of shadow play with rain drops
  as particle effect. Three-point lighting of the parking lot with one
  intentionally darkened corner as a stealth approach.
- **Reception:** Bright and even, clinical — should be impressive but also
  feel inhospitable.
- **Server hall:** Deliberate cold-vs-hot-aisle contrast as a visual hook.
  Server-rack LEDs as secondary light sources, slight dimming in the
  cross-connects.
- **NOC:** Dimmed ambient light, but **massive brightness from the video
  wall** — all players become silhouetted against the wall, creating dramatic
  sightline encounters.
- **Tape vault:** Sterile white emergency lighting, armored door with red
  status LEDs.
- **Rooftop:** Night, rain, yellow antenna-mast warning lights blink, moon
  behind clouds — dramatic final scene.

### Architectural style

Hetzner Falkenstein as main reference: **functional but not ugly**. Clear
geometry, visible cable trays, industrial materials, avoiding the
"sci-fi cyberpunk cliché". The map should look credibly like a real German
Tier-3 datacenter.

### Weather and ambient effects

- Light drizzle as particle effect (outdoor only)
- Puddles with reflections on parking lot
- Server-noise ambient (deep humming) in the server hall
- HVAC noise in technical rooms
- Distant thunder sounds (rare)
- Radio static from speakers in the NOC

---

## 6. Easter eggs (community tribute)

This section is **the heart of the map**. Wolffiles is a community platform —
the map must feel like a love letter to its members.

### Server-rack labels (cold aisle)

Generic hostnames in the Wolffiles theme:
- `web01` · `web02` · `db01` · `db02`
- `mail` · `cloud` · `forum` · `mirror`
- `backup01` · `monitoring` · `loadbalancer`

### Mod-server rack (hot aisle)

A dedicated cabinet for game mods, sticker per rack unit:
- `etpro.mod` · `noquarter.mod` · `jaymod.mod` · `silent.mod`
- `etpub.mod` · `etnam.mod` · `legacy.mod` · `nitmod.mod` · `etbot`

### NOC video wall

Content rotates on the 12 displays:
- Live CCTV feeds from 4 map cameras (= real ET camera-position views)
- ET server browser with historical server names from Wolffiles history
- One display shows Wolffiles.eu's frontpage (static asset)
- Network topology diagram with Hetzner datacenter locations

### Whiteboard in the NOC

Marked with real bug tickets (your own, with a wink!):
- `#1: Admin screenshots edit broken`
- `#2: RtCW subcategories wrong`
- `#7: RichEditor formatting lost on frontend`
- "Don't forget the canonical tags!" as a red marker note

### Break room

- Old CRT monitor playing W:ET intro on loop
- Shelf with physical game boxes (W:ET, RtCW, ET:QW)
- Pinball machine with "Wolfenstein" theme
- Trophy case with old clan tournament cups
- Poster: *"There's no cloud, it's just someone else's computer"*
- **Club-Mate bottles** everywhere (German hacker-culture classic)
- Stack of pizza boxes
- Lonely keyboard with no PC

### Hall of Fame — wall of honor

Dedicated small corridor between reception and cafeteria. **Plaques on the
wall with community member nicknames**. You collect the list via Discord/forum,
I'll engrave them all in.

Format per plaque:
```
┌────────────────────────┐
│  [NICKNAME]            │
│  Member since YYYY     │
│  [optional: role]      │
└────────────────────────┘
```

Central large plaque: **"Wolffiles.eu — Preserving the Legacy"** with your
Wolf logo.

### Framed map posters (cafeteria + corridor)

Classic ET maps as posters, with mock "Internal Memo" stamp:
Radar · Oasis · Goldrush · Fueldump · Battery · Würzburg · Braundorf ·
Frostbite · Supply · Venice · Adlernest · Caen · ETBeach

### Hidden hardware-museum room

Behind a **movable server rack** in the hot aisle (trigger by shooting or
pickaxe). Inside:
- Pentium-1 tower with beige case
- 17" CRT monitor
- LAN-party setup with old LAN cables
- Gaming mice from the 2000s (IntelliMouse, Razer Boomslang)
- Tournament flyers from 2003-2008 on the walls
- Tangle of cables under the desk

### More easter eggs

- Cable management wall: one perfect, one spaghetti chaos
- Server with RGB LED strips blinking to the beat of a hidden music source
- Discord notification sound as random ambient easter egg
- Permanently jammed printer in the office wing
- Red bakelite handset on a desk — when used, plays W:ET startup sound
- Hidden "wf" graffiti tag in every major zone (10 total)
- Skeleton at a desk with headset (for the devs-never-go-home joke)

---

## 7. Sound design

### Ambient loops per zone

| Zone | Ambient track |
|---|---|
| Allied spawn | Wind, rain, distant thunder, walkie-talkie static |
| Reception | AC humming, subtle lobby music |
| Mantrap | High-frequency security-system tone |
| NOC | Multiple keyboard clicks, soft server fans, radio static |
| Server hall | Deep 60-Hz hum, occasional HDD clicks |
| Tape vault | AC, occasional mechanical tape-robot clacking |
| Rooftop | Wind, rain, distant traffic, antenna hum |
| Axis spawn | Keyboard clicks, police radio, coffee machine sound |

### Specific sound FX

- **Stage 1 gate blow:** Deep dynamite boom + metal shredding
- **Stage 2 hack:** Keypad beeps, then double "Access Granted" tone
- **Stage 3 NOC capture:** Server power-down sound, then takeover jingle
- **Stage 4 tapes pickup:** Robot mechanics, "Ka-CHUNK"
- **Stage 5 transmit start:** Modem handshake sound (true classic!)
- **Stage 5 transmit complete:** Victory jingle + comm FX

### Voice-over (optional, later)

If budget/time allow: short voice lines at stage transitions in German and
English (Allied: American, Axis: German). Examples:
- *"Perimeter is breached, move move move!"* (Stage 1 done, Allied)
- *"Mantrap's compromised, fall back to NOC!"* (Stage 2 done, Axis)
- *"Get those tapes to the roof, NOW!"* (Stage 4 done, Allied)

Voice generation: Suno for atmosphere music, likely ElevenLabs or similar
for voice lines.

---

## 8. Technical specifications

### Map limits and performance targets

| Metric | Target | Notes |
|---|---|---|
| Map size | approx. 4096 × 3072 × 1024 units | Mid-large by ET standards |
| Brushes (final) | 8,000–12,000 | Complex but playable |
| Entities | 400–600 | incl. all lights and details |
| Lightmap resolution | Default 0.125 (before final tweaks) | Hi-detail at key spots |
| Texture memory | < 64 MB for custom textures | Reuse as much as possible |
| BSP size | < 30 MB | after compile with -light -filter -bounce 4 |

### Compile profiles

```
BSP: q3map2 -meta -patchmeta
VIS: q3map2 -vis
LIGHT (preview): q3map2 -light -fast -bounce 1
LIGHT (final):   q3map2 -light -filter -bounce 4 -samples 3 -gamma 1.6 -compensate 4
```

### Custom assets

- ~50 custom textures (concrete variants, server fronts, tape robot,
  Hetzner-style signage)
- ~12 custom models (server rack, mantrap, tape robot, sat dish, CRT monitor)
- ~8 custom shaders (LED effects, animated displays, water for puddles)
- ~15 custom sounds (ambient + stage FX)

### PK3 file structure

```
wf_falkenstein.pk3
├── maps/
│   ├── wf_falkenstein.bsp
│   ├── wf_falkenstein.arena
│   ├── wf_falkenstein.script
│   ├── wf_falkenstein.objdata
│   └── wf_falkenstein_cm.bsp        (commandmap overlay, optional)
├── levelshots/
│   └── wf_falkenstein.tga           (256×256)
├── textures/
│   └── wf_falkenstein/              (~50 .tga)
├── models/
│   └── mapobjects/wf/               (~12 .md3)
├── scripts/
│   ├── wf_falkenstein.shader
│   └── wf_falkenstein_models.shader
├── sound/
│   └── wf_falkenstein/              (~15 .wav)
├── ui/                              (briefing texts for German + English)
└── readme.txt                       (credits, version notes)
```

---


*Concept document v1.0*
