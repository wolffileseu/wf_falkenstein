# wf_falkenstein — Komplettes Map-Konzept

**Projektname:** `wf_falkenstein`
**Ingame-Titel:** *Operation: Uplink — Datacenter Raid*
**Basis-Spiel:** Wolfenstein: Enemy Territory / ET:Legacy
**Map-Typ:** Multi-Stage Objective (Allied Attack vs. Axis Defense)
**Ziel-Spielerzahl:** 6v6 bis 12v12 (auch öffentliche Server)
**Geschätzte Rundendauer:** 25–30 Minuten
**Auftraggeber:** Wolffiles.eu Community

---

## 1. Vision und Konzept-Idee

### Die zentrale Idee

Wolffiles.eu ist seit Jahren das Archiv der Wolfenstein-/Enemy-Territory-Community.
Tausende Maps, Mods und Files liegen dort gehostet — auf echten Servern, in einem
echten Hetzner-Rechenzentrum (Falkenstein, Sachsen). Diese Map dreht das Konzept
um: Statt eines fiktiven WW2-Schauplatzes zeigen wir den **echten Ort, an dem
die Files leben**, übersetzt in eine spielbare ET-Map.

Das Ergebnis ist eine **Meta-Map** über die Community selbst — gleichzeitig
spielbar und ein Liebesbrief an die Wolffiles-Geschichte.

### Setting

Ein moderner Rechenzentrum-Campus im Hetzner-Stil: niedrige, zweckmäßige Zweckbauten,
doppelter Sicherheitszaun mit Stacheldraht, massive Klimaanlagen-Einheiten auf dem
Dach, Notstrom-Diesel draußen, gelbe Flutlichter, LKW-Anlieferung. Spielzeit ist
**Nacht mit leichtem Nieselregen**, was eine industrial-taktische Stimmung erzeugt
ähnlich wie in *Heat*, *Rainbow Six Siege* oder *Mr. Robot*.

### Story / Briefing

> *"Zwei private Sicherheitsteams sind im Auftrag rivalisierender Konzerne unterwegs.
> Das **Blue Team** (Allied) wurde beauftragt, kritische Daten aus dem
> 'Project Wolffiles'-Archiv zu extrahieren und über einen Rooftop-Uplink an einen
> Recovery-Server zu senden, bevor der Provider die Racks beschlagnahmt.
> Das **Red Team** (Axis) ist die hauseigene Security-Crew — sie verteidigen
> ihren Arbeitsplatz."*

Das Setting löst zwei Probleme der klassischen ET-Map: Es liefert eine plausible
Erklärung dafür, warum hier moderne Architektur statt WW2-Bunker steht, und es gibt
beiden Teams eine glaubwürdige Motivation jenseits von "Allies gut, Axis böse".

### Stilistische Inspirationen

| Quelle | Was wir übernehmen |
|---|---|
| Hetzner Falkenstein Datacenter | Architektur, Rack-Design, Außenbereich |
| Heat (1995, Michael Mann) | Tactical Vibe, Beleuchtung, Nachtatmosphäre |
| Rainbow Six Siege (Bank, Border) | Multi-Level-Layout, Sichtlinien |
| Mr. Robot (Steel Mountain) | Server-Hallen-Ästhetik, Cable-Management |
| ET Klassiker (Radar, Battery) | Stage-Flow, Spawn-Balance, Objective-Pacing |

---

## 2. Areale und Gebäude im Detail

Die Map besteht aus 9 zusammenhängenden Bereichen, die in einer logischen
West-Ost-Achse angeordnet sind. Allied attackieren von Westen, Axis verteidigen
nach Osten.

### 2.1 Allied Spawn — Parkplatz und Waldrand

**Zweck:** Ausgangspunkt für Allied. Forward Operating Base.

**Visuelle Beschreibung:** Ein asphaltierter Parkplatz mit ein paar abgestellten
zivilen Fahrzeugen (Lieferwagen, SUV), eine kleine Container-Einheit als Allied-HQ,
Waldrand im Hintergrund, Regen, Flutlicht von Mast-Strahlern.
Stacheldraht-Zaun an der Ostseite begrenzt den Bereich zum Datacenter.

**Spielerisch:** Großzügige Spawn-Zone, mehrere Ausgangspunkte für unterschiedliche
Routen, eine Kistenpalette als Munitions-Cabinet, eine Funkstation als CP-Bauplatz.
Allied haben hier 2–3 Klassen-Cabinets für Waffenwechsel.

**Größe:** ca. 1024 × 768 Units, 2 Etagen tief

---

### 2.2 Perimeter-Zaun und Haupttor (Stage 1)

**Zweck:** Erste Verteidigungslinie. Allied müssen hier **eine** der drei Optionen
wählen, um Zugang zu bekommen:

1. **Bolzenschneider-Brechpunkt** an der Nordseite (Engineer-Tool, 5 Sekunden)
2. **Sprengung des Haupttors** (Dynamit, klassisch)
3. **Klein-Tunnel** unter dem Zaun an der Südseite (von Engineer freischippbar)

Die Multi-Option erhöht die Wiederspielbarkeit massiv — ein eingespieltes Team
wechselt die Route je nach Axis-Aufstellung.

**Visuell:** Hoher NATO-Zaun mit Stacheldraht-Topping, große Schiebe-Toranlage
aus Stahl mit Hetzner-ähnlichem Logo (eigenes "WF"-Logo), Wachhäuschen, Schranke,
Kamera-Masten.

**Axis-Defense:** Wachturm mit MG-Nest, der alle drei Optionen abdeckt (Sniper /
MG40 / Panzerfaust). Aber: der Wachturm hat selbst nur eine schmale Treppe, ist
also auch Falle wenn Allied Stage 1 schaffen.

---

### 2.3 Empfang / Reception / Foyer

**Zweck:** Übergangs-Areal nach Stage 1. Erste Innen-Zone.

**Visuelle Beschreibung:** Klinisch-weiße Empfangshalle, niedriger Pult mit
2 Empfangsmonitoren, Sitzecke mit grauen Sofas, gerahmte Hetzner-Stil-Awards
an den Wänden, Pflanzen in Beton-Töpfen, Fußmatte mit "Wolffiles"-Logo.

**Spielerisch:** Mittelgroßer Raum mit drei Ausgängen — geradeaus zur Mantrap
(Hauptweg), Treppe nach oben zum Bürotrakt (Nebenweg / Sniper-Plattform), Tür
nach Süden ins Cafeteria (Flank-Route). Deckung: Empfangstresen, niedrige
Sitzgruppen, Säulen. Gut ausgeleuchtet, wenig Schatten.

---

### 2.4 Mantrap-Korridor (Stage 2)

**Zweck:** Zweites Objective. Schmaler Sicherheitskorridor zwischen Empfang
und der eigentlichen Tech-Zone, der nur durch Hacken eines Kartenlesers passierbar wird.

**Mechanik:** Allied müssen einen **Construction-Timer** an einem Karten-Reader
abschließen (Engineer, 30 Sekunden Construct, kann durch Schaden unterbrochen werden).
Sobald gebaut, öffnen sich beide Mantrap-Türen und bleiben offen bis Map-Ende.

**Visuell:** Zwei parallele Glas-Schiebetüren in einem schmalen Korridor.
Zwischen den Türen ein 4×4 Meter Raum mit Kamera, Bodenwaage, blinkendem LED-Streifen.
Wenn Stage 2 noch nicht abgeschlossen, sind beide Türen geschlossen und der
Karten-Reader leuchtet rot. Nach Construction grün.

**Axis-Defense:** Allied sind während des 30-Sekunden-Construction-Timers
verwundbar. Axis können von zwei Seiten flankieren (oben durch Mantrap, von der
Seite durch ein Service-Fenster). Klassischer Verteidigungs-Choke.

---

### 2.5 NOC — Network Operations Center (Stage 3)

**Zweck:** Drittes Objective. **Forward-Spawn-Area für Allied** wenn eingenommen.

**Mechanik:** Capture-Flag-Mechanik wie eine "neutralizable forward base".
Allied müssen die Flag in der Mitte des Raumes einnehmen (10 Sekunden im Bereich
stehen), Axis können sie zurückerobern bis Stage 4 abgeschlossen ist.

**Visuelle Beschreibung:** Größter Raum nach der Mantrap. Ein zentraler erhöhter
Bedien-"Pit" mit 6 Operator-Stühlen, U-förmige Konsolen, vor sich die
**Video-Wand**: 12 große Bildschirme (4×3 Grid) zeigen:
- Live-Feeds von Sicherheitskameras der Map (Easter Egg!)
- Einen W:ET-Server-Browser mit Fake-Server-Liste
- Network-Topology-Maps mit Wolffiles-IPs
- Tickets-Liste (Easter Egg, siehe Section 6)

Über dem Pit hängt eine zweite Etage als Galerie, von der aus Sniper Sichtlinien
in den NOC haben.

**Spielerisch:** Mehrere Eingänge (von Mantrap, von Server-Hall, von Galerie oben),
viel Deckung durch die Konsolen, klassischer "King of the Hill"-Kampf.

---

### 2.6 Server-Halle — Cold und Hot Aisle

**Zweck:** Großer Mittel-Raum, Verbindung zwischen NOC und Tape-Vault.
Ist **kein direktes Objective**, aber das visuelle Herzstück der Map.

**Visuelle Beschreibung:** Lange Halle mit zwei parallelen Server-Rack-Reihen.
- **Cold Aisle:** weiß-blau beleuchtet, kühl, gepflegt, Doppel-Boden mit Belüftungsgittern.
- **Hot Aisle:** rot-orange beleuchtet, "warm", weniger Beleuchtung.
- Über die Decke laufen massive Kabeltrassen, Stromschienen, Brandschutz-Sprinkler.
- Hetzner-Style Racks, beschriftet mit echten Wolffiles-Hostnames (siehe Section 6).
- Eine Person hoch (ca. 96 Units) blockieren die Racks die Sicht — gute Cover-Map.

**Spielerisch:** Zwei lange Lanes (Cold/Hot) mit kurzen Cross-Connects zwischen
den Racks. Ideales Areal für Gunfights aller Klassen — Sniper können von den
Enden aus rein, SMG-Klassen können um die Racks herumtanzen, Grenades sind
gefährlich wegen der engen Korridore.

---

### 2.7 Tape-Vault / Backup-Room (Stage 4)

**Zweck:** Viertes Objective. Allied müssen LTO-Bänder stehlen und zum Rooftop bringen.

**Mechanik:** Ein einzelner Spieler kann das Tapes-Objekt aufheben (langsamer Run-Speed,
keine Sprintmöglichkeit, kann Waffen tragen). Stirbt der Träger, fällt das Objekt
zu Boden und kann von einem Teamkollegen oder Axis aufgehoben werden. Allied
müssen es in den Rooftop-Uplink-Bereich (Stage 5) bringen.

**Visuelle Beschreibung:** Kleiner abgesicherter Raum mit gepanzerter Tür
(die nach Stage 3 automatisch entriegelt wird). Drinnen: ein **LTO-Tape-Roboter**
(automatisches Backup-System), mehrere Reihen mit beschrifteten LTO-Kassetten,
dicker Tresorraum-Look, biometrischer Scanner-Pult, eine offene Aktentasche
mit den "Master Tapes" als Pickup-Objekt.

**Axis-Defense:** Klare Choke-Points am Eingang, wenig Platz im Vault selbst —
Axis-Verteidiger nutzen besser den Korridor davor. Once Allied das Tape hat, ist
Axis im Rückzug-Modus und muss zum Uplink rennen.

---

### 2.8 Rooftop / Uplink (Stage 5 — Final Objective)

**Zweck:** Finales Objective. Allied müssen das gestohlene Tape am Uplink-Terminal
abliefern und einen 60-Sekunden-Transmit-Timer überstehen.

**Visuelle Beschreibung:** Die Dachterrasse des Server-Gebäudes. **Riesige
Satellitenschüssel** als zentrales Element, daneben ein Glas-Container mit dem
Uplink-Terminal (= Gerät, an dem das Tape eingelegt werden muss).

Drumherum:
- Klimaanlagen-Einheiten als Deckung
- Kabelkanäle und Antennenmasten
- Ein Hubschrauber-Landeplatz im Norden (nicht spielrelevant, nur Atmosphäre)
- Sichtlinien hinunter zum Parkplatz und in den Wald
- Luxemburg-Flagge auf einer Stange (Easter Egg)
- Notausgang-Treppe nach unten

**Mechanik:** Tape ins Terminal einlegen (1 Sekunde) startet den 60-Sekunden-
Transmit-Timer. Während des Timers können Axis das Tape nicht zurücknehmen, aber
Allied müssen das Terminal verteidigen — wenn alle Allied im Bereich sterben und
Axis das Terminal mit Dynamit sprengen kann, scheitert Stage 5 und das Tape
muss zurückgeholt werden.

**Axis-Defense:** Zwei Eingänge zum Dach (Innen-Treppe von Tape-Vault aus,
Außen-Feuerleiter auf der Süd-Fassade). Axis spawnen nahe genug, um eine letzte
Defensiv-Aktion zu starten.

---

### 2.9 Axis-Spawn — Security-Zentrale

**Zweck:** Verteidiger-Spawn. Lokalisiert in einem zweistöckigen Sicherheits-
und Verwaltungsgebäude im Osten.

**Visuelle Beschreibung:** Großraumbüro-Look mit Schreibtisch-Reihen,
Bildschirm-Monitoring-Wand, Security-Lockern, Waffenkammer, kleiner Ruheraum
mit Couch und Kaffeemaschine. Außen ein kleiner umzäunter Innenhof als Spawn-Bereich.

**Spielerisch:** Drei Ausgänge — direkter Zugang zur Server-Halle (Hauptweg),
über das Treppenhaus zum NOC-Galerie-Niveau, durch den Innenhof zum Rooftop.
Axis-Spawn-Wave alle 20 Sekunden, leicht reduziert auf 15 Sekunden wenn die
Map in Stage 4 oder 5 ist (compensation für engeres Defense-Window).

---

### 2.10 Side Routes und Command Post

**Side Route Süd:** Cafeteria + Personal-Eingang. Verbindung zwischen Empfang
und Server-Halle, umgeht die Mantrap-Stage 2 NICHT, aber bietet Flank-Optionen
nach Stage 2.

**Side Route Nord:** Wartungs-Tunnel (UPS-Raum + Generator-Raum). Verbindet
Allied-Spawn-Bereich mit Server-Halle, ist initial **versperrt** (rauchender
Notausgang) und kann erst nach Stage 2 von Allied freigesprengt werden als
Teil-Optional-Objective. Wenn frei, **alternativer Forward-Spawn-Punkt** für Allied.

**Command Post:** Lokalisiert im Empfangs-Bereich, in einem ehemaligen
"Manager-Büro". Wenn Allied bauen → schnellerer Spawn-Wave und Charge-Bar-Boost.
Wenn Axis halten → kleines Defense-Bonus für sie. Klassische ET-CP-Mechanik.

---

## 3. Objective-Flow im Detail (5 Stages)

### Übersicht

| Stage | Allied Aktion | Axis Aktion | Time-Limit |
|---|---|---|---|
| 1 | Perimeter durchbrechen (3 Optionen) | Wachturm halten | — (no timer) |
| 2 | Mantrap-Karten-Reader hacken | Hack abbrechen | — |
| 3 | NOC einnehmen (Flag) | Flag verteidigen / zurücknehmen | — |
| 4 | Master-Tapes stehlen | Tape verhindern | — |
| 5 | Tape am Rooftop senden | Transmission stoppen | 60 Sek Timer |

### Time-Pressure und Pacing

- **Gesamtdauer:** 25–30 Minuten (vergleichbar mit Goldrush, Fueldump)
- **Axis-Respawn:** 20 Sekunden default, wird auf 15 Sek reduziert nach Stage 3
- **Allied-Respawn:** 10 Sekunden default, kein Bonus durch CP außer Charge-Bar
- **Allied muss alle 5 Stages innerhalb der 30-Min-Karten-Zeit schaffen**, sonst Axis-Win
- **Axis hat keine Win-Conditions außer Time** — also kein offensives Push-Element

### Phasen-Charakter

| Phase | Tempo | Charakter |
|---|---|---|
| Stage 1–2 | Schnell | Outdoor → Indoor Übergang, kleine Skirmishes |
| Stage 3 | Mittel | "Battle for the NOC" — Highlight-Kampf, mehrere Ein/Ausgänge |
| Stage 4 | Schnell | Steal-and-Run, sehr dynamisch |
| Stage 5 | Sehr intensiv | Final Stand, alle Spieler konvergieren am Dach |

---

## 4. Gameplay-Balance und Klassen-Design

### Klassen-Ausbalancierung

| Klasse | Allied-Wert | Axis-Wert |
|---|---|---|
| **Engineer** | Sehr hoch (alle 5 Stages haben Construction/Demo) | Mittel (Mantrap-Repair, CP-Defense) |
| **Soldier** | Mittel | Hoch (MG40-Nests im Wachturm, NOC, Rooftop) |
| **Field Ops** | Hoch (Airstrikes auf Choke-Points) | Mittel |
| **Medic** | Sehr hoch (lange Pushes brauchen Sustain) | Hoch |
| **Covert Ops** | Hoch (Mantrap-Sneaky, NOC-Flag-Steal) | Mittel (Sniper auf Wachturm, Galerie) |

Empfehlenswerter Allied-Class-Mix für Pubs: **2 Engineer, 2 Medic, 1 Field Ops, 1 Covert Ops** (bei 6er Team).

### Sichtlinien und Sniper-Spots

**Allied-Sniper-Positionen:**
- Wald-Hügel hinter Allied Spawn (lange Sichtlinie auf Wachturm)
- Bürotrakt-Galerie über dem Empfang (nach Stage 1)
- NOC-Galerie obere Etage (nach Stage 3)
- Rooftop-Klima-Einheiten als Cover-Sniper-Spots

**Axis-Sniper-Positionen:**
- Wachturm (Stage 1, sehr stark, aber ein Choke-Point)
- NOC-Galerie obere Etage (Verteidigung)
- Rooftop-Kabelkanäle (für Final Defense)

### Routen-Diversität

Allied haben in jeder Stage mindestens **2 Wege** zum Objective. Das verhindert
das Klassiker-Choke-Point-Spam-Problem (wo eine Axis-MG den ganzen Push blockiert).

---

## 5. Visual Design und Atmosphäre

### Farb-Palette

| Element | Farbe | Hex |
|---|---|---|
| Außen-Beton | Kühles Grau-Blau | #5A6470 |
| Innen-Beton | Warmes Hellgrau | #7C7770 |
| Stahl/Metall | Dunkler Grau-Blauton | #404550 |
| Cold-Aisle Server | Cyan-Blau | #2E8FB5 |
| Hot-Aisle Server | Orange-Rot | #C7613A |
| Allied Akzent | Hetzner-Rot | #DC0000 |
| Axis Akzent | Industrial Yellow | #F2C500 |
| Notbeleuchtung | Tiefrot | #8B0000 |

Der **Electric-Blue-Akzent** findet sich subtil
wieder in LED-Streifen, einzelnen Bildschirmen und einigen "WF"-Logos.

### Beleuchtungs-Konzept

- **Außen:** Wenige starke Flutlichter, viel Schatten-Spiel mit Regen-Tropfen
  als Partikel-Effekt. Drei-Punkt-Beleuchtung des Parkplatzes mit einer
  ungenutzten dunklen Ecke als Stealth-Approach.
- **Empfang:** Hell und gleichmäßig, klinisch — soll Eindruck machen aber auch
  unwirtlich wirken.
- **Server-Halle:** Bewusster Cold-vs-Hot-Aisle-Kontrast als visueller Hook.
  Serverrack-LEDs als sekundäre Lichtquellen, leichte Dimmung in den
  Cross-Connects.
- **NOC:** Gedimmtes Umgebungslicht, dafür **massive Helligkeit von der
  Video-Wall** — alle Spieler werden silhouettiert vor der Wall, was
  Sichtlinien-Spektakel schafft.
- **Tape-Vault:** Sterile weiße Notbeleuchtung, gepanzerte Tür mit roten
  Status-LEDs.
- **Rooftop:** Nacht, Regen, gelbe Antennenmast-Warnlichter blinken,
  Mond hinter Wolken — dramatische finale Szene.

### Architekturstil

Hetzner Falkenstein als Hauptreferenz: **funktional, aber nicht hässlich**.
Klare Geometrie, sichtbare Kabeltrassen, Industrial-Materialien, vermeidet
"Sci-Fi-Cyberpunk-Klischees". Die Map soll glaubwürdig wie ein echtes
deutsches Tier-3-Datacenter aussehen.

### Wetter und Ambient-Effekte

- Leichter Nieselregen als Partikel-Effekt (nur outdoor)
- Pfützen mit Reflexionen auf dem Parkplatz
- Servergeräusch-Ambient (tiefes Brummen) in der Server-Halle
- HVAC-Rauschen in technischen Räumen
- Ferne Donner-Geräusche (selten)
- Funk-Statics aus Lautsprechern in der NOC

---

## 6. Easter Eggs (Community-Tribut)

Diese Section ist **das Herz der Map**. Wolffiles ist eine
Community-Plattform — die Map muss sich anfühlen wie ein Liebesbrief
an die Mitglieder.

### Server-Rack-Beschriftungen (Cold Aisle)

Generische Hostnames im Wolffiles-Theme:
- `web01` · `web02` · `db01` · `db02`
- `mail` · `cloud` · `forum` · `mirror`
- `backup01` · `monitoring` · `loadbalancer`

### Mod-Server-Rack (Hot Aisle)

Ein dedizierter Schrank für Game-Mods, Aufkleber pro Höheneinheit:
- `etpro.mod` · `noquarter.mod` · `jaymod.mod` · `silent.mod`
- `etpub.mod` · `etnam.mod` · `legacy.mod` · `nitmod.mod` · `etbot`

### NOC-Video-Wand

Auf den 12 Bildschirmen rotieren Inhalte:
- Live-CCTV-Feeds von 4 Map-Kameras (= echte ET-Sicht-Position-Cameras)
- ET-Server-Browser mit historischen Server-Namen aus der Wolffiles-Geschichte
- Ein Bildschirm zeigt Wolffiles.eu's Frontpage (statisches Asset)
- Network-Topology-Diagramm mit Hetzner-Rechenzentrum-Standorten

### Whiteboard im NOC

Beschriftet mit echten Bug-Tickets (deine eigenen, augenzwinkernd!):
- `#1: Admin screenshots edit broken`
- `#2: RtCW subcategories wrong`
- `#7: RichEditor formatting lost on frontend`
- "Don't forget the canonical tags!" als roter Marker-Strich

### Pausenraum / Break Room

- Alter CRT-Monitor mit W:ET-Intro im Loop
- Regal mit physischen Game-Boxen (W:ET, RtCW, ET:QW)
- Flipper-Automat mit "Wolfenstein"-Theme
- Trophäen-Vitrine mit alten Clan-Tournament-Pokalen
- Poster: *"There's no cloud, it's just someone else's computer"*
- **Club-Mate-Flaschen** überall (deutscher Hacker-Kultur-Klassiker)
- Pizzaschachtel-Stack
- Einsame Tastatur ohne PC

### Hall of Fame — Ehrenwand

Eigener kleiner Korridor zwischen Empfang und Cafeteria. **Plaketten an der Wand
mit Community-Member-Nicknames**. Du sammelst die Liste über Discord/Forum,
ich bau alle ein.

Format pro Plakette:
```
┌────────────────────────┐
│  [NICKNAME]            │
│  Member since YYYY     │
│  [optional: Rolle]     │
└────────────────────────┘
```

Zentrale große Plakette: **"Wolffiles.eu — Preserving the Legacy"** mit
deinem Wolfs-Logo.

### Gerahmte Map-Poster (Cafeteria + Korridor)

Klassische ET-Maps als Plakate, mit fingiertem "Internal Memo"-Stempel:
Radar · Oasis · Goldrush · Fueldump · Battery · Würzburg · Braundorf ·
Frostbite · Supply · Venice · Adlernest · Caen · ETBeach

### Versteckter Hardware-Museum-Raum

Hinter einem **beweglichen Server-Rack** in der Hot Aisle (Trigger durch
schießen oder mit Pickaxe). Drinnen:
- Pentium-1-Tower mit beigem Gehäuse
- 17"-CRT-Monitor
- LAN-Party-Setup mit alten LAN-Kabeln
- Gaming-Mäuse aus den 2000ern (IntelliMouse, Razer Boomslang)
- Turnier-Flyer aus 2003-2008 an den Wänden
- Kabel-Wirrwarr unterm Tisch

### Weitere Easter Eggs

- Cable-Management-Wand: eine perfekte, eine Spaghetti-Chaos
- Server mit RGB-LED-Streifen, die zum Beat einer versteckten Musikquelle blinken
- Discord-Notification-Sound als zufälliges Ambient-Easter-Egg
- Permanent gestauter Drucker im Bürotrakt
- Roter Bakelit-Hörer auf einem Tisch — wenn benutzt, spielt W:ET-Startup-Sound
- Versteckter "wf"-Graffiti-Tag in jeder größeren Zone (10 Stück insgesamt)
- Ein Skelett am Schreibtisch mit Headset (für den Devs-die-nie-nach-hause-gehen-Witz)

---

## 7. Sound Design

### Ambient Loops pro Zone

| Zone | Ambient-Track |
|---|---|
| Allied Spawn | Wind, Regen, ferner Donner, Walkie-Talkie-Static |
| Empfang | Klimaanlagen-Brummen, dezente Lobby-Musik |
| Mantrap | Hochfrequenter Sicherheitssystem-Ton |
| NOC | Mehrere Tastatur-Klacker, leise Server-Lüfter, Funk-Statics |
| Server-Halle | Tiefes 60-Hz-Brummen, gelegentliches HDD-Klacken |
| Tape-Vault | Klimaanlage, gelegentliches mechanisches Tape-Roboter-Klacken |
| Rooftop | Wind, Regen, ferner Verkehr, Antennen-Hum |
| Axis Spawn | Tastatur-Klacker, Polizeifunk, Kaffeemaschinen-Geräusch |

### Spezifische Sound-FX

- **Stage-1-Tor sprengen:** Tiefer Dynamit-Boom + Metall-Schreddern
- **Stage-2-Hack:** Keypad-Beeps, dann doppelter "Access Granted"-Ton
- **Stage-3-NOC-Capture:** Server-Power-Down-Sound, dann Takeover-Jingle
- **Stage-4-Tapes-Pickup:** Roboter-Mechanik, "Ka-CHUNK"
- **Stage-5-Transmit-Start:** Modem-Handshake-Sound (echter Klassiker!)
- **Stage-5-Transmit-Complete:** Sieger-Jingle + Kommunikations-FX

### Voice-Over (Optional, später)

Wenn Budget/Zeit reicht: kurze Voice-Lines bei Stage-Wechseln in Deutsch
und Englisch (Allied: amerikanisch, Axis: deutsch). Beispiele:
- *"Perimeter is breached, move move move!"* (Stage 1 done, Allied)
- *"Mantrap's compromised, fall back to NOC!"* (Stage 2 done, Axis)
- *"Get those tapes to the roof, NOW!"* (Stage 4 done, Allied)

Voice-Generation: Suno für Atmo-Musik, vermutlich ElevenLabs oder ähnliches
für die Voice-Lines.

---

## 8. Technische Spezifikationen

### Map-Grenzen und Performance-Targets

| Metrik | Ziel | Hinweise |
|---|---|---|
| Map-Größe | ca. 4096 × 3072 × 1024 Units | Mid-large für ET-Verhältnisse |
| Brushes (final) | 8.000–12.000 | Komplex aber spielbar |
| Entities | 400–600 | inkl. aller Lichter und Details |
| Lightmap-Auflösung | Default 0.125 (vor Final-Tweaks) | Hi-Detail an key spots |
| Texture-Memory | < 64 MB für Custom-Texturen | Reuse so viel wie möglich |
| BSP-Größe | < 30 MB | nach Compile mit -light -filter -bounce 4 |

### Compile-Profile

```
BSP: q3map2 -meta -patchmeta
VIS: q3map2 -vis
LIGHT (preview): q3map2 -light -fast -bounce 1
LIGHT (final):   q3map2 -light -filter -bounce 4 -samples 3 -gamma 1.6 -compensate 4
```

### Custom Assets

- ~50 Custom-Texturen (Beton-Varianten, Server-Front, Tape-Roboter, Hetzner-Style-Schilder)
- ~12 Custom-Models (Server-Rack, Mantrap, Tape-Roboter, Sat-Schüssel, CRT-Monitor)
- ~8 Custom-Shader (LED-Effekte, animierte Bildschirme, Wasser für Pfützen)
- ~15 Custom-Sounds (Ambient + Stage-FX)

### Pak-File-Struktur

```
wf_falkenstein.pk3
├── maps/
│   ├── wf_falkenstein.bsp
│   ├── wf_falkenstein.arena
│   ├── wf_falkenstein.script
│   ├── wf_falkenstein.objdata
│   └── wf_falkenstein_cm.bsp        (commandmap-overlay, optional)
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
├── ui/                              (Briefing-Texte für deutsch + englisch)
└── readme.txt                       (Credits, Versionshinweise)
```

---


*Konzept-Dokument v1.0*
