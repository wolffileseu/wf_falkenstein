# wf_falkenstein — Bauvorgabe

> **Historisch.** So wurden die Skizzen vor dem Bau gelesen (Dezember 2026). Was daraus geworden ist, steht in `wf_falkenstein_konzept_DE.md` und `LAYOUT.md`, die Abweichungen in `STATUS.md`. Verweise auf Abschnitte des Konzepts meinen die erste Fassung.

Diese Datei übersetzt die Skizzen des Autors in eine Bauanleitung. Stimmung, Mechanik-Details, Farben, Sound und Easter Eggs stehen ausführlich in `wf_falkenstein_konzept_DE.md`.

- **Dateiname:** `wf_falkenstein` · **Ingame-Titel:** Operation: Uplink — Datacenter Raid
- **Spiel:** Wolfenstein: Enemy Territory 2.60b / ET: Legacy
- **Typ:** mehrstufige Objective-Map, Allies greifen an, Axis verteidigt
- **Spieler:** 6v6 bis 12v12 · **Rundenzeit:** 30 Minuten
- **Zeit und Wetter:** Nacht, leichter Nieselregen

Einträge mit **[Annahme]** sind meine Lesart einer mehrdeutigen Skizze. Sie gelten, bis der Autor etwas anderes sagt, und stehen gesammelt am Ende.

## 1. Gelände (`01_gelaende.png`, `gelaende/`)

- Ein Talkessel. Die Ränder sind hohe, steile Hügel (in der Skizze dunkel), die Mitte liegt tief. Höhendaten: `terrain_heights_81x81.csv`, Fläche 10240 × 10240 Units.
- Die Rechenzentrums-Anlage liegt etwas rechts unterhalb der Mitte auf einer ebenen Fläche. Zufahrt von Süden durch das Tor.
- **Straßen** (braun, mit grünem Bankett): Von allen vier Ecken führen Straßen zur Anlage. Von Nordwesten kommt eine geschwungene Straße, die sich westlich der Anlage teilt; von Nordosten eine Straße, die östlich an der Anlage vorbei nach Süden läuft; am Ostrand verläuft eine lange gerade Straße von der Nordost- zur Südostecke; von Südwesten und Südosten laufen Straßen zusammen und treffen sich südlich der Anlage am Tor.
- **Spawn-Markierungen** (rote Kreise, Legende "SPAWN"): je einer in allen vier Ecken, die Ecke unten links ist als "Allied Spawn" beschriftet. **[Annahme]** Unten links ist der Start-Spawn der Allies. Die drei anderen Ecken sind zusätzliche Allied-Spawns, die im Limbo-Menü wählbar sind (so greifen die Allies aus mehreren Richtungen an).
- Drei rote Kreise innerhalb der Anlage (Nordwestecke, im Gebäude, Südostecke). **[Annahme]** Das sind Axis-Positionen: zwei Außenposten am Zaun und der Spawn im Gebäude.
- Die blaue Fläche um die Anlage. **[Annahme]** Ein freier, von Flutlicht ausgeleuchteter Sicherheitsstreifen ohne Deckung. Als Parameter bauen, damit daraus mit einer Änderung ein Wassergraben werden kann.
- Angabe des Autors zur Gesamtgröße: 24576 × 24576 × 24576. **[Annahme]** Das ist der Rahmen, nicht die Spielfläche: Gespielt wird auf den 10240 × 10240 des Geländes, darum herum nur Kulisse (Hügelkämme, Himmel).

## 2. Anlage und Gebäude außen (`02_gebaeude_aussen.png`)

- **Zaun:** hoher Gitterzaun rund um die Anlage, oben durchgehend Stacheldrahtrollen. Annähernd rechteckig.
- **Haupttor:** in der Zaunfront zur Zufahrtsstraße.
- **Wachturm:** in der hinteren Ecke der Anlage, offenes Gestell mit Leiter und überdachter Plattform.
- **Gebäude:** ein hoher, schmaler Block mit mehreren Geschossen und Fensterreihen, innerhalb des Zauns freistehend. Eingang auf der Torseite, über eine kurze Außentreppe oder Rampe erreichbar.
- **Dach:** flach, mit Dachluke. Darauf ein pyramidenförmiger Sockel (gemauert/gekachelt), auf dessen Spitze die große Satellitenschüssel sitzt. Das ist das Wahrzeichen der Map und muss von jeder Zufahrtsstraße aus zu sehen sein.
- Maße: Proportionen aus den Skizzen übernehmen, absolute Größen nach Spielbarkeit wählen. Richtwert: Gebäudegrundfläche um 1400 × 2000 Units, Anlage um 3000 × 3000, Geschosshöhe 192 bis 256.

## 3. Ebenen

Geschosse von unten nach oben: **-2, -1, EG, +1, +2, Dach**. Gezeichnet sind -1, EG und +2. Alle Pläne haben dasselbe Hochformat (Verhältnis ca. 0,7) und liegen deckungsgleich übereinander. **[Annahme]** Die Fensterseite (in den Plänen rechts) ist die Eingangs- und Torseite; die Pläne sind also gegenüber dem Geländeplan gedreht.

### Erdgeschoss (`04_ebene_EG.png`)
Legende: grau = Wand, braun = Tür, blau = Fenster, grün mit Pfeil = Treppe (Pfeil zeigt die Laufrichtung nach oben).

- Eingang mit Treppe in der Mitte der Fensterseite, dahinter ein Vorraum mit je einer Tür nach links und rechts.
- Mittelachse quer durchs Gebäude: Vorraum → zentrales Treppenhaus (Treppe im Kern) → durch eine Tür in eine große Halle auf der gegenüberliegenden Seite mit einem freistehenden Block (Pfeiler oder Tresen).
- Beidseits der Mittelachse je ein Trakt aus langen, schmalen Räumen, getrennt durch lange Wände, untereinander durch Türen an wechselnden Enden verbunden. So entstehen pro Trakt mehrere parallele Gänge.
- Fenster: zwei auf der Eingangsseite (eins je Trakt).
- Treppenhäuser in beiden Ecken der Rückseite (grün, eigene kleine Räume, Tür zum Trakt).
- Jeder Trakt hat an der Rückseite zusätzlich einen kleinen Eckraum mit Tür.

Nutzung laut Konzept: Vorraum = Empfang mit Mantrap-Schleuse vor dem Kern; große Halle = NOC, falls sie groß genug ist, sonst kommt der NOC nach +1; Command Post in einem der Eckräume.

### Untergeschoss -1 (`03_ebene_-1.png`)
Legende: rot = Server-Rack-Reihen (massiv, sichtblockierend), blau = begehbare Gänge zwischen den Racks, grün = Objective bzw. Tor/Tür zu einem Objective, grau = Raum.

- Das ganze Geschoss ist die Serverhalle als Labyrinth aus Rack-Reihen. Die Gänge laufen in ineinander geschachtelten Winkeln; es gibt keine lange gerade Sichtlinie durch das ganze Geschoss.
- **Obj 1:** abgeschlossener Raum in der Ecke oben rechts, Zugang über eine Tür von unten.
- **Obj 2:** kleiner Raum am unteren Rand in der Mitte, vom unteren Quergang aus erreichbar.
- **Hall of Fame:** grauer Raum links der Mitte, von einem U-förmigen Rack-Block umschlossen, Zugang von rechts.
- Zwei grüne Tore: eines am rechten Rand auf halber Höhe, eines unten rechts vor der Treppe.
- Treppe von oben (EG) am linken Rand auf halber Höhe.
- Treppe nach **-2** unten rechts.
- Beschriftung "AXIS" im Feld unten links und "AXIS SPAWN" über dem Plan. **[Annahme]** Der Axis-Spawn liegt im Untergeschoss: Spawn-Räume auf -2, Aufgang über die Treppe unten rechts; das beschriftete Feld auf -1 ist der Sammelbereich der Axis.
- Kalt-/Warmgang-Licht laut Konzept: blaue Gänge kühl weiß-blau, Bereiche zwischen den Rack-Rückseiten rot-orange.

### Untergeschoss -2 (nicht gezeichnet)
**[Annahme]** Axis-Spawn (Sicherheitszentrale mit Umkleide, Waffenkammer, Pausenraum), dazu USV- und Generatorraum. Nur über die Treppe von -1 erreichbar; Spawn-Räume gegen Spawnkill schützen (Einbahntüren oder Team-Türen).

### Ebene +1 (nicht gezeichnet)
**[Annahme]** Bürotrakt nach dem Raster des EG: NOC mit Videowand, falls er im EG keinen Platz hat, sonst Büros, Pausenraum, Cafeteria. Verbunden über die Ecktreppen und das zentrale Treppenhaus.

### Ebene +2 (`05_ebene_+2.png`)
Legende: grün = Treppen, blau = Fenster, Kästen = beschriftete Einbauten.

- Ein großer, offener Raum über die ganze Geschossfläche.
- Treppen (je zwei Läufe) in beiden Ecken der Rückseite.
- Zwei Munitionsschränke ("AMMO") an der Rückwand, je einer neben jedem Treppenhaus.
- Zwei MG-Stellungen an den Fenstern der Eingangsseite, eine je Ecke.
- Fenster: drei auf der Eingangsseite, zwei auf einer Schmalseite.
- **Leiter aufs Dach** an der anderen Schmalseite.
- In der Mitte ein eigener Raum mit offenem Zugang: **"Hall of Fame / Easter Eggs — diese Zeichnungen"**. Dort hängen die fünf Skizzen aus `referenzen/skizzen/` als gerahmte Zeichnungen, dazu Plaketten aus `hall_of_fame.txt`.
- 16 rot nummerierte Kreuze rund um den Mittelraum (1, 3, 5, 7, 9 auf einer Seite; 2, 4, 6, 8, 10 gegenüber; 11 bis 16 an der Fensterseite). **[Annahme]** Das sind 16 Spawnpunkte, also ein Spawn auf dieser Ebene. Da hier MGs und Munition stehen, ist es ein Axis-Spawn für die Verteidigung des Dachs in der Schlussphase.

### Dach
Flachdach mit Dachluke (Leiter von +2), Pyramidensockel mit Satellitenschüssel, Uplink-Terminal am Sockel, Klimageräte als Deckung, Antennenmasten mit gelbem Warnlicht. Zweiter Zugang über eine Außenleiter oder Feuertreppe an der Fassade, damit das Dach nie nur einen Weg hat.

## 4. Objectives

Mechanik wie im Konzept (Abschnitt 3 dort), Orte nach den Skizzen. Nur Standard-Entities und Standard-Script-Befehle.

| Stage | Ort | Allies | Umsetzung |
|---|---|---|---|
| 1 Perimeter | Zaunanlage | Durchbruch | Haupttor per Dynamit (Hauptziel). Zwei Nebenwege: ein per Satchel/Dynamit zerstörbares Zaunsegment auf der Rückseite, ein räumbarer Durchlass auf einer Seite. |
| 2 Mantrap | EG, zwischen Vorraum und Kern | Kartenleser überbrücken | Constructible für Allied-Engineer. Danach fahren die Schleusentüren auf und bleiben offen. |
| 3 NOC | EG-Halle oder +1 | Flagge einnehmen | Checkpoint-Flagge als Allied-Forward-Spawn. Axis kann zurückerobern, bis die Tapes erstmals aufgenommen wurden. Erste Einnahme entriegelt die Tür zu Obj 1. |
| 4 Tape-Vault | -1, **Obj 1** | Master-Tapes stehlen | Tragbares Objective. Fällt beim Tod des Trägers, Axis kann es zurückbringen. |
| 5 Uplink | Dach | Tapes am Terminal abgeben, Übertragung halten | Abgabe startet einen 60-Sekunden-Timer mit Ansagen. Läuft er ab, gewinnen die Allies. |

**Obj 2** (-1, unten Mitte). **[Annahme]** Zentrale Stromverteilung der Sicherheitstechnik als Nebenziel: Sprengen die Allies sie mit Dynamit, öffnen sich die beiden grünen Tore auf -1 dauerhaft und der Weg zu Obj 1 wird kürzer. Ohne Obj 2 bleibt nur der längere Weg durch das Rack-Labyrinth.

**Zeiten:** Rundenlimit 30 min, Axis gewinnt bei Ablauf. Allied-Respawn 10 s. Axis-Respawn 20 s, ab erster NOC-Einnahme 15 s.
**Command Post:** neutral, im EG.

Jede Stage braucht mindestens zwei Wege zum Ziel. Der Weg der Tapes führt von -1 über mehrere Geschosse bis aufs Dach; die drei Treppenhäuser und die Leiter sorgen dafür, dass die Axis nicht alle Wege zugleich halten kann.

## 5. Optik, Sound, Easter Eggs

Gilt wie im Konzept beschrieben (dort Abschnitte 5, 6, 7), mit diesen Anpassungen:
- Schauplatz ist die Anlage aus den Skizzen: Turmgebäude im Talkessel statt flacher Hallen mit Parkplatz. Zivile Fahrzeuge und ein Container-HQ stehen am Allied-Start-Spawn.
- Branding: Wolffiles-Logo aus `branding/`, sonst neutraler Rechenzentrums-Stil.
- Die Hall of Fame gibt es zweimal, wie gezeichnet: als Raum auf -1 (Plaketten) und als Mittelraum auf +2 (Plaketten und die Skizzen).
- Sounds, die das Konzept aus Apps oder Spielen zitiert (Benachrichtigungston, Startsound), werden als eigene, ähnlich klingende Sounds synthetisiert.

## 6. Technische Ziele

| Metrik | Ziel |
|---|---|
| Brushes | 8.000–12.000 |
| Entities zur Laufzeit | deutlich unter 600 |
| Eigene Texturen | ca. 50, zusammen unter 64 MB |
| Eigene Modelle | ca. 12 Typen |
| BSP | unter 30 MB |
| pk3 | unter 50 MB |
| Framerate | flüssig bei 12v12 auf Mittelklasse-PCs, auch im Freien |

## 7. Fertig, wenn

- alle Stages ohne Fehler durchspielbar sind,
- Gelände, Anlage und die gezeichneten Ebenen in der Draufsicht den Skizzen entsprechen,
- die Map leakfrei mit vollem VIS und finalem Licht kompiliert,
- sie auf Vanilla W:ET und ET: Legacy läuft,
- Credits vollständig sind und das Repository ohne `_tools/` und `build/` sauber klonbar ist.

## 8. Annahmen zum Bestätigen

1. Die vier Ecken sind Allied-Spawns, unten links der Start-Spawn.
2. Die roten Kreise in der Anlage sind Axis-Positionen.
3. Die blaue Fläche ist ein freier Flutlichtstreifen, kein Wasser.
4. 24576 ist der Rahmen, gespielt wird auf 10240 × 10240.
5. Die Fensterseite der Grundrisse ist die Eingangsseite zum Tor.
6. Axis-Spawn liegt auf -2, mit Sammelbereich auf -1.
7. Die 16 Kreuze auf +2 sind Spawnpunkte (Axis).
8. Obj 1 = Tape-Vault, Obj 2 = Stromverteilung als Nebenziel.
9. +1 und -2 sind nicht gezeichnet und werden nach dem Raster der anderen Ebenen frei gestaltet.
