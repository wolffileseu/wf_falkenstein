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

## Offene Fragen an den Autor
1. Liegt der Eingang wirklich an der langen Seite (wie in Skizze 02), oder soll die Fensterseite zum Tor zeigen?
2. Das Rechteck südlich des Gebäudes in Skizze 01 ist als Nebengebäude (Generatorhaus mit Tunnel) gebaut. Richtig?
3. Blaue Fläche um die Anlage: Flutlichtstreifen (gebaut) oder Wassergraben?
4. Sind die 16 Kreuze auf +2 Axis-Spawnpunkte?
5. Ist das Feld "AXIS" auf -1 ein begehbarer Raum (gebaut als Sammelraum) oder massiver Rack-Block?
