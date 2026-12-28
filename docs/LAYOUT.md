# wf_falkenstein — Maßplan

Quelle der Wahrheit sind die Generatoren (`generators/layout.py`, `building.py`, `compound.py`, `terrain.py`). Diese Datei erklärt sie. Alle Angaben in Units; Weltachsen: x Ost, y Nord, z oben. Hofniveau z = 0. Die Höhen gelten für die Quellen: Die fertige Map liegt im Spiel 128 Units tiefer (`tools/lower.py`).

## Gelände (Skizze 01)

| Größe | Wert |
|---|---|
| Spielfläche | -5120..5120 (10240 × 10240), Kulissenring 1024 |
| Raster | 64 (aus der 128er CSV interpoliert), adaptives Netz |
| Höhen | Form aus der CSV × 0,30, dazu Hügel zwischen den Straßen |
| Straßen | Halbbreite 136, Bankett 120, größte Steigung 0,21 |
| Zaun | x -1792..1408, y -1152..2048 |
| Tor | Südzaun, x -160..160 |
| Zaunsegment (Nebenweg) | Nordzaun, x 192..320 |
| Bach | x um -2016, y -1408..2368, Sohle z -62..-150, fließt nach Süden Richtung Wolfsgrund |
| Kanalisation (zweiter Weg) | Auslauf am Bach (-1936, 0..128), Boden z -120, zwei Knicke unter dem Hof, mündet in den Südgang auf -1 (`generators/sewer.py`) |
| Gittertor C | Westgang auf -1, nur für die Achse; offen, sobald Schleuse oder Strom erledigt sind |
| Durchlässe des Bachs | hinter den Mauern bei y -1408 und 2368 je 320 Units unterirdisch weiter, nur zum Ansehen |
| Wachturm | (1072, 1664), Plattform z 288 |
| Anmeldehäuschen | (268, -1388)..(404, -1264), außen rechts neben dem Haupttor, nicht betretbar |
| Wegweiser | elf Stück an den Abzweigungen, aus dem Straßennetz berechnet (`generators/waysigns.py`) |
| Kameras | zehn, Liste in `generators/cctv.py` |
| Außenposten | NW (-1536, 1808), SO (1152, -864) |
| Nebengebäude | (-1280, -944)..(-512, -624), Treppe und Tunnel nach -2 |

CSV-Zeile 0 ist Norden, Spalte 0 Westen; das passt zur Skizze. Die Anlage ist gegenüber der Skizze vergrößert, damit ein bespielbares Gebäude hineinpasst; die Umrechnung ist abschnittsweise linear (`layout.sketch`).

## Gebäude

Ursprung (-1280, -416), 1408 × 2048, Außenwand 32, Innenwand 16. Die Grundrisse sind **nicht gedreht** (Norden oben): Skizze 02 zeigt den Eingang an der langen Ostseite und das Tor vor der schmalen Südseite.

| Ebene | Fußboden z | Räume |
|---|---|---|
| -2 | -336 | Axis-Spawn, Security Center mit Kameramonitor, Batterieraum, Gang, Ersatzteillager, Technikraum, Tunnel zum Nebengebäude |
| -1 | -120 | Rack-Labyrinth, Obj 1 (Vault), Obj 2 (Stromverteilung), Hall of Fame, Axis-Sammelraum, Museum, Warmgang (Abkürzung der Verteidiger) |
| EG | 96 | Empfang, Schleuse, Kern mit Treppe, Halle mit Treppe nach -1, zwei Trakte, Command Post im SW-Raum |
| +1 | 312 | Control Room (Nordhälfte), Flur, Toiletten, Büros, Kantine, Pausenraum, Feuertreppe West |
| +2 | 528 | offener Raum, Hall of Fame / Easter Eggs, Büro der Map-Tester, 16 Spawnpunkte, Dachleiter |
| Dach | 744 | Pyramide mit Schüssel, Uplink-Terminal, Luke, Außenleiter |

Geschosshöhe 216, Decke 16, lichte Höhe 200. Stufe 12/16, 18 Stufen je Geschoss. Türen 64 bis 195 breit, 112 hoch.

## Treppen

| Treppe | Verbindet |
|---|---|
| Ecke NW, Ecke SW (zweiläufig) | EG – +1 – +2 |
| Kern (einläufig, steigt nach Osten) | EG – +1 |
| Rückhalle (zweiläufig) | EG – -1 |
| Südost (zweiläufig) | -1 – -2 |
| Nebengebäude + Tunnel | Hof – -2 |
| Leiter innen (Nordwand +2) | +2 – Dach |
| Feuerleiter (Westfassade) | +1 – Dach |

## Laufzeiten

`tools/navcheck.py` sucht mit der echten Spielerbox (36 × 36 × 72, Stufe 18) Wege durch die erzeugte Geometrie, Tempo 256 ohne Sprint. Straßenlängen: SW 6579 (26 s), SO 5571 (22 s), NW 8272 (32 s), NO 9041 (35 s).

| Ziel | ab Tor | ab Spawn -2 |
|---|---|---|
| Haupteingang | 8 s | 16 s |
| Schleuse / Kern | 11 s | 19 s |
| NOC (+1) | 15 s | 23 s |
| Command Post | 14 s | 23 s |
| Uplink (Dach) | 20 s | 28 s |
