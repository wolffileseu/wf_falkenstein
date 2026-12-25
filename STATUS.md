# STATUS

## M0 — Toolchain (erledigt)
- `tools/setup.ps1` lädt alle Werkzeuge mit festen SHA-256-Werten nach `_tools/` (Liste: `tools/toolchain.json`).
- Testbox wird generiert, kompiliert, gepackt, vom Server geladen und im Client per `+devmap` fotografiert.
- Der Client bekommt auch in der RDP-Sitzung OpenGL (NVIDIA, 4.6).
- `etlded` 2.86.2 (x86) stürzt manchmal beim Start ab, bevor eine Map geladen ist. `tools/test.ps1` wiederholt nur diesen Fall und meldet ihn.


## M1 — Blockout (erledigt)
- Maßplan: `docs/LAYOUT.md`. Gelände, Straßen, Zaunanlage, Wachturm, Außenposten, Nebengebäude und alle Ebenen (-2, -1, EG, +1, +2, Dach) sind als Geometrie vorhanden, leakfrei, VIS läuft.
- `tools/plans.py` legt Schnitte der erzeugten Geometrie neben die Skizzen 03, 04 und 05. `tools/navcheck.py` prüft mit der echten Spielerbox, dass jeder Raum und jede Treppe begehbar ist, und berechnet Laufzeiten (Tabelle in `docs/LAYOUT.md`).
- Platzhaltertexturen sind schon die ersten eigenen, prozeduralen Texturen.

### Entscheidungen und Abweichungen
- **Grundrisse nicht gedreht.** Skizze 02 zeigt den Eingang an der langen Ostseite und das Tor vor der schmalen Südseite. Das widerspricht Annahme 5 der Bauvorgabe; die Skizze hat Vorrang.
- **Höhen × 0,30** und vergrößerte Anlage, damit Straßen begehbar und das Gebäude bespielbar sind.
- **NOC auf +1**, weil die EG-Halle die Treppe nach -1 aufnimmt und zu klein ist.
- **Ergänzt, nicht gezeichnet:** Lücke in der Rack-Wand nördlich von Obj 2 (sonst kämen die Allies ohne die Axis-Tore nicht zu Obj 2), Feuertreppe an der Westseite, Tunnel vom Nebengebäude nach -2.
- **Süd-Fenster:** Skizze 02 zeigt eins je Etage, Skizze 05 zwei auf +2, Skizze 04 keins im EG. Gebaut: +2 zwei, +1 eins, EG keins.

## M2 — Gameplay (erledigt)
- Alle Objectives sind geskriptet: Perimeter (3 Wege), Schleuse, NOC als Forward-Spawn, Master Tapes, Uplink mit 60-Sekunden-Übertragung, Stromverteilung, Command Posts beider Teams. Dazu `.objdata`, `.arena`, Limbo-Kameras und Command-Map (`generators/commandmap.py`, aus Gelände und Geometrie gezeichnet).
- Nachweis: `tools/playtest.py allies` und `defence` spielen die Kette im echten Client durch und prüfen die Ansagen im Log. Beide bestehen. Der Testspieler wird per `setviewpos` versetzt; die Laufwege prüft getrennt `tools/navcheck.py`.
- `tools/doortest.py` öffnet alle Flügeltüren im Spiel und fotografiert sie.
- `tools/play.ps1` startet die Map im Fenster. F9 macht einen Screenshot mit eingeblendeten Koordinaten (für ein eigenes ET: `tools/wf_screens.cfg`).

### Entscheidungen und Abweichungen
- Nach der Abgabe bleiben die Tapes im Terminal. Die Axis können es sprengen, dann stoppt die Übertragung; ein alliierter Techniker baut es wieder auf und die 60 Sekunden beginnen neu.
- Das NOC ist nicht mehr umkämpfbar, sobald die Allies es halten und die Tapes einmal gestohlen wurden.
- Mit der Schleuse öffnet auch der Servicetunnel. Der Axis-Spawn auf +2 wird mit dem ersten Tape-Diebstahl aktiv.

### Vom Autor gemeldet
- Flügeltüren gingen gegenläufig auf: behoben, beide Flügel schwingen zur selben Seite. Griffe sitzen jetzt auf der Seite des Spalts.

### Bekannte Mängel
- Vorschaulicht: dunkler Fleck auf der Straße südöstlich des Tors (etwa 650, -1700). Mit dem Final-Licht prüfen.

## M2b — LKW-Finale (neue Vorgabe des Autors, 25.12.2026, erledigt)
- Vorgabe: Zusätzliches Objective. 2 bis 3 Stücke aus der Hall of Fame kommen in einen LKW, der LKW fährt zu einer der vier Ecken. Dort deutet etwas das nächste Dorf an, in dem Map 2 spielt. Aus der Map wird eine Serie.
- Umsetzung (von mir festgelegt): Der Uplink bleibt erstes Finale, danach öffnet die Hall of Fame auf +2 mit drei Tafeln. Ziel ist die Ecke im Südosten, weil die Straße dort direkt vom Haupttor hinführt.
- Der LKW fährt nur, solange ein Alliierter in der Nähe ist. Eine Dynamitladung setzt ihn außer Gefecht (zwei gleichzeitige zählen in ET: Legacy nur einmal), ein alliierter Techniker repariert ihn.
- Beim Start des Finales öffnet sich das Haupttor, falls es noch steht. Der Axis-Spawn wechselt von +2 zurück nach -2, damit niemand direkt neben den Tafeln einsteigt. Der alliierte Spawn im Südosten schließt, weil dort der LKW fährt.
- Beide Command Posts teilen sich jetzt Objective 7, weil ET nur 8 Objectives erlaubt. Objective 8 ist das LKW-Finale.
- Im Südosten führt ein Straßentunnel aus der Map, davor steht ein Ortsschild. Der Dorfname "WOLFSGRUND" ist ein Platzhalter (`NEXT_VILLAGE` in `generators/layout.py`).
- Nachweis: `tools/playtest.py truck` (Uplink, drei Tafeln, Sprengung, Reparatur, Fahrt, Sieg) besteht, ebenso `allies` und `defence`.
- Offen für M3: eigenes Tafel-Modell (derzeit Platzhalter-Kiste), Tafeln sichtbar auf der Ladefläche.

### Testversionen
- Dateiname, Map-Titel und eine Meldung kurz nach Rundenstart nennen die Version (`VERSION` in `generators/layout.py`). a02 = Stand M2, a03 = mit LKW-Finale.

## Offene Fragen an den Autor
1. Liegt der Eingang wirklich an der langen Seite (wie in Skizze 02), oder soll die Fensterseite zum Tor zeigen?
2. Das Rechteck südlich des Gebäudes in Skizze 01 ist als Nebengebäude (Generatorhaus mit Tunnel) gebaut. Richtig?
3. Blaue Fläche um die Anlage: Flutlichtstreifen (gebaut) oder Wassergraben?
4. Sind die 16 Kreuze auf +2 Axis-Spawnpunkte?
5. Ist das Feld "AXIS" auf -1 ein begehbarer Raum (gebaut als Sammelraum) oder massiver Rack-Block?
6. Kompasskarte je Etage? Die Engine kann das, zeigt dann aber nur Symbole und Spawn-Flaggen der eigenen Etage, auch im Limbo-Menü. Bis zur Antwort: eine Karte für alles, dazu Etagenpläne an den Treppenhauswänden (M3).
7. Wie heißt das nächste Dorf (Map 2)? Bis dahin steht "WOLFSGRUND" auf dem Schild.
