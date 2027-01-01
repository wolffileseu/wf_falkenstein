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

### Korrekturrunde a04 (Mängelliste des Autors, 25.12.2026, erledigt)
Grundlage: 15 Screenshots mit Koordinaten zu a02 sowie die Hinweise danach.
- 0037 Lampen: alle Straßen- und Spawnlampen stehen jetzt auf dem Bankett und zeigen zur Straße.
- 0039 Die gelbe Kiste war die Überbrückung des Kartenlesers. Sie hat jetzt eine eigene Textur ("BYPASS"), der Leser zeigt danach OPEN.
- 0040/0041 Boden fehlt: Über dem Servicetunnel hatte die Hofplatte ein Loch von 160 x 368 Units. Geschlossen.
- 0044 Leiter am Wachturm: Gitterplatte dahinter, nur von innen besteigbar.
- 0045/0069 MGs: standen zu hoch, die Engine lässt höchstens 40 Units Höhenunterschied zu. Turm: je ein MG auf dem Geländer nach Norden, Osten und Süden. +2: MGs liegen auf der Fensterbank.
- 0001/0046 Spalte an beiden Treppen geschlossen.
- 0050 Hintere Halle: Treppe nach -1 hat ein gemauertes Treppenhaus, der Block aus Skizze 04 ist ein Pfeiler bis zur Decke. Abweichung von der Skizze: Der nördliche Durchgang liegt neben dem Treppenhaus statt an der Außenwand, weil dort die Treppe nach -1 sitzt.
- 0052 Command Post steht an der Westwand. 0056 Wand auf +1 versetzt, sie schnitt das Fenster. 0060 Schränke im NOC an die Nordwand. 0063 Rack-Ecke bündig.
- 0072 Uplink-Terminal animiert: blinkende Aufforderung, Ladebalken in sechs Stufen, Abschlussbild.
- LKW fuhr am Ziel die Wand hoch: Wegpunkte hinter dem Tunnel lagen auf Berghöhe. Behoben, der Tunnel ist jetzt länger als der LKW.
- Ränder: Man konnte auf allen vier Seiten bis zur unsichtbaren Wand hochlaufen. Jetzt umlaufender Felshang, Schlucht vor dem Tunnel, zweite Bergkette. Dafür ist die Welt je Seite 1024 Units größer, die Spielfläche ist gleich.
- Neu: Überwachungskameras und Monitorwand in der Sicherheitszentrale (-2). Der große Schirm zeigt echte Live-Bilder von vier Kameras im Wechsel (Portal-Technik der Engine). Bei `r_fastsky 1` oder `r_noportals 1` bleibt er ohne Bild.
- Neu: Am Tunnelende sieht man das nächste Dorf. **Platzhalter** (`village_view`), wird durch ein Bild der echten Map 2 ersetzt.
- Neue Prüfwerkzeuge: `tools/geocheck.py` (Böden, Spalte, Fenster, Türen, MGs, LKW-Strecke, Fluchtwege, Lampen), `tools/featuretest.py` (MGs und Leiter im Spiel), `tools/packtest.py` (nur das fertige pk3 auf einem Server).
- Nicht geprüft: Live-Monitor unter Vanilla 2.60b (kommt mit M5), Bildrate mit vielen Spielern.
- Wünsche für M3: Tafeln in Gold, Silber und Bronze (3D, Inhalt liefert der Autor), sichtbar auf der Ladefläche; LTO-Tapes mit Logo; echte Racks; Oldschool-PC mit grünem WolfDOS; Möbel; Poster mit Levelshots echter Maps.

### Testversionen
- Dateiname, Map-Titel und eine Meldung kurz nach Rundenstart nennen die Version (`VERSION` in `generators/layout.py`). a02 = Stand M2, a03 = mit LKW-Finale, a04 = Mängelliste, Monitorraum, neue Berge, a05 = eigene Modelle, Racks, Wald, Regen.

## M3 — Optik (in Arbeit, Zwischenstand a05)
- Eigene Blender-Modelle (Skripte in `blender/`): Racks mit 3D-Fronten und einzeln blinkenden LEDs, Tapes, Tafeln, WolfDOS-PC, Terminal, Stromverteilung (heil und zerstört), bewegliche Schüssel, Sirenenmasten, Büromöbel, Automaten, Stapler und Alt-Racks, Dach- und Hoftechnik, Einsatzcontainer, Bäume, Büsche, Felsen, Fassadenlogo.
- Räume im Labyrinth auf -1 haben eigene Wände, davor stehen Rackreihen mit voller Tiefe (44 Units, 88 hoch).
- Regen im Freien. Die Höhenkarte dafür schreibt `tools/tracemap.py`; nach Änderungen an Dächern oder Gelände neu erzeugen.
- Poster: beliebig viele Bilder aus `assets_inbox/posters/`, der Dateiname wird zum Titel. Bis dahin Platzhalter.
- Einsatzcontainer nur in drei Camps: im Südosten fährt der LKW.

### Entscheidung zum Uplink (von mir festgelegt)
- Nach der Abgabe muss ein Alliierter am Terminal bleiben, insgesamt 60 Sekunden. Geht er weg, pausiert die Übertragung und die Schüssel senkt sich. Wird das Terminal gesprengt, beginnt sie von vorn.
- Die Schüssel richtet sich auf, wenn die Tapes aus dem Tresor sind und irgendein Alliierter in der Nähe ist. Den Träger selbst kann das Script nicht sicher erkennen.

### Geprüft und offen
- Bestanden: geocheck, navcheck, playtest (allies, defence, truck), packtest. `etlded` 2.86.2 stürzt beim Start zeitweise mit Signal 11 ab, auch mit der Original-Map radar; es liegt nicht an dieser Map.
- Noch nicht im Bild geprüft: Beam, Schüsselbewegung, Tafeln auf der Ladefläche, zerstörte Modelle. Sirenen nicht gehört (Tests laufen ohne Ton). Bildrate nicht gemessen.
- Offen: feinere Wand- und Bodentexturen, Lichtstimmung je Zone, Paketgröße (48 MB, vor allem unkomprimierte Modelltexturen), Lichtberechnung dauert rund 5 Minuten.

### Runde a06 (Rückmeldungen und Wünsche des Autors, 25./26.12.2026, Testversion a06)
- Ablauf: Der Tresor öffnet erst, wenn Kontrollraum **und** Stromverteilung erledigt sind. "NOC" heißt in der Map jetzt "Control Room".
- Warmgang hinter den Racks auf -1: Abkürzung nur für die Verteidiger, vom Spawn auf -2 bis vor den Tresor in rund 7 statt 13 Sekunden (Laufzeit aus dem Navcheck).
- Hinterer Zaun: ein Drehkreuz statt des Zaunfelds, sprengbar durch Covert Ops. Heller Pfad durch die Wiese dorthin.
- Regenrohr neben dem Drehkreuz ist kletterbar bis aufs Dach. Ein unsichtbarer Clip sperrt es, bis die Schleuse offen ist, sonst wäre der Uplink ohne die Vorstufen erreichbar.
- Drei Bäume mit Hochsitz auf Lichtungen (`STANDS` in `generators/nature.py`), gewählt nach freier Sicht auf Hof und Straßen und ohne Sicht auf die Spawns.
- Technik als zusammenhängendes System: Batterien, Sicherungskasten, Trasse, USV, Stromverteilung; CO2-Flaschen, Rohrnetz, Düsen; Dachgeräte, Leitungen, Deckenkassetten in den Kaltgängen. Büros haben Splitgeräte. Jeder Kabelabgang endet an einem Gerät (`RUNS` in `generators/dctech.py`).
- Maßstab für Geräte: 1 Unit = 2,5 cm.
- Fassade: waagerechte Metallverkleidung, weiße Fensterrahmen mit farbigen Feldern, Regenrohre, Attikablech.
- Leere Räume (Empfang, hintere Halle, mittlere Flure, Vorplatz +1, Ring auf +2, Spawn -2): Entwurf liegt in `generators/rooms.py`, abgeschaltet mit `EMPTY_ROOMS = False`. Der Autor hat eigene Ideen dafür.
- Toiletten für Frauen und Männer im Westflur auf +1 (`generators/washroom.py`), nach Referenzbildern des Autors. Spülungen, Wasserhähne und Urinale laufen mit der Benutzen-Taste (`func_invisible_user`, wie in Battery und Fueldump), Geräusche aus `generators/sound_wc.py`.
- Easter Egg: Der Autor sitzt als Spielfigur in der hinteren Herrenkabine und am alten Computer in der Hall of Fame (ausdrücklicher Wunsch des Autors). Modell und Textur sind komplett modelliert und gemalt (`blender/author*.py`); seine Fotos waren nur Vorlage und liegen nicht im Repository.
- Tafeln und Poster hängen auf Augenhöhe (Mitte 64 Units). Vier Poster in N2 und S2 steckten in der Wand, der Treppenkopf nach -1 war unbeleuchtet: beides behoben.
- Paketgröße: `tools/pack.py` speichert undurchsichtige Texturen als JPG (rund 35 statt 83 MB).

#### Sichtbarkeit und Bildrate
- Bisher gab es weder Hints noch Areaportals. Neu in `generators/vis.py`: Hint-Ebenen an den vier Gebäudefluchten und über dem Dach, Areaportals in neun Türen. Türen, die das Script unsichtbar schaltet, bekommen keins, weil es sonst geschlossen bliebe.
- Volles VIS dauert rund 40 Sekunden und läuft jetzt auch im Vorschau-Build. `tools/viscount.py` zeigt je Kamera, was VIS für sichtbar hält, `tools/perf.py` misst die gezeichneten Dreiecke.
- Mittel über 74 Kameras: 107.000 auf 81.000 Dreiecke, obwohl neue Modelle dazukamen. Drinnen stark besser, im Freien weiter bis 330.000. Dagegen: einfache Bäume an den fernen Hängen.

### Runde a07/a08 (Rückmeldungen des Autors, 26.12.2026)
- **Absturz a06 "Hunk_Alloc failed" behoben:** Die Tests liefen mit mehr Speicher (`com_hunkmegs 512`) als ein normaler Client (128). Häufige Modelle sind jetzt clientseitige `misc_gamemodel` (`generators/instances.py`), die nur einmal im Speicher liegen: BSP 30 statt 56 MB, belegter Hunk 60 statt 90 MB. Alle Tests laufen seitdem mit der Voreinstellung, `tools/hunktest.py` misst nach.
- **Tresor:** Tafel über der Tür mit zwei Lampen (Kontrollraum, Stromverteilung), Hinweis beim Herantreten und Meldungen, was noch fehlt, für beide Reihenfolgen.
- **Spiegel in den Toiletten** sind echte Spiegel. Die Engine zeichnet pro Bild nur einen Spiegel oder Monitor; der Bildschirm auf -2 ist davon nicht betroffen. Mit `r_noportals 1` bleiben beide ohne Bild.
- **LKW-Strecke:** Hinter dem Tor schnitt der LKW die Kurve über die Böschung. Dort liegt jetzt ein ausgerundetes Straßenstück (`link` in `L.ROADS`), abweichend von Skizze 01.
- **Türspalt:** Bei Tor A auf -1 fehlte ein Wandstück von 16 Units. Alle übrigen Türen sind dicht.
- **Kameras:** Die am Regenrohr versperrte den Aufstieg, die am Eingang steckte in der Wand. Beide versetzt.
- **CO2-Tank:** Leiter kletterbar, oben begehbar, Rohr angeschlossen. Schilder außen "NICHT BETRETEN", innen "VERLASSEN".
- Kleinere Korrekturen: Klimaschrank in der Rackreihe, Splitgerät aus der Trennwand, Stühle mit Clip, Hofmasten gedreht, Fahrradkorb mit Innenseiten, doppelte Rauchmelder entfernt, Kragen am Ende der Kabeltrasse.
- **Tor B auf -1** fuhr offen durch die Wand in den Warmgang und versperrte ihn. Es hebt sich jetzt zweiteilig in den Sturz.
- **Klimageräte im Freien** waren kurz zerstörbar, sind es auf Wunsch des Autors aber nicht mehr.
- **NATO-Draht** liegt außen rund um den ganzen Zaun, frei bleiben nur die Durchgänge. Er kostet 8 Lebenspunkte je Sekunde.
- **Geräusche an den Geräten:** acht Schleifen des Autors (CC0 und CC BY, siehe `CREDITS.md`), 118 Schallquellen mit kurzer Reichweite (`generators/ambience.py`), keine Entities.
- Kollision ergänzt: Materialkiste am Durchlass, Pflanzen, Baumstämme. Generatorhaus mit durchgehendem Boden.
- Easter Egg Toilette: Jeans an den Knöcheln, darunter karierte Boxershorts (Wunsch des Autors).
- **Galerie der ET-Mods** im Gang "Hall of Fame" auf -1: zwölf beleuchtete Schilder, VanguardMod (Mod des Autors) groß an der Stirnwand (`generators/gallery.py`, Logos in `assets_inbox/logos/`). Omni-Bot hat kein eigenes Logo und fehlt deshalb.
- **Poster:** neun Levelshots hängen abwechselnd an allen 25 Plätzen. Weitere Dateien in `assets_inbox/posters/` werden beim Build automatisch aufgenommen.
- **Durchlass (Culvert):** Bau in drei Stufen, von beiden Seiten des Zauns möglich. Das alte Gitter wird sichtbar zerlegt, Holzstapel statt Kisten.
- **Kompass- und Kartensymbole** sind aus eigenen Modellen gerendert (`blender/icons.py`) und verschwinden, wenn das Ziel erledigt ist.
- **Easter Eggs unter den Ecktreppen (EG):** ein Entwickler, dessen Light-Compile seit 2003 bei 99 % steht, und ein LAN-Party-Lager mit rotem Telefon (benutzbar, Modemton).
- **Außengeräusche, Nebel, Funkgeräte, Ortsschild und Trefferton am Draht** ergänzt. Der LKW ist bis zum Start still und vor dem Finale nicht beschädigbar.
- **Eingang:** Wolffiles-Schild mittig über dem Keypad. Doppeltüren schließen ohne Spalt, Regale stehen frei vor den Wänden.
- **Bots:** Wegpunkte und Ziele für Omni-Bot (`generators/bots.py`), Paket `dist/wf_falkenstein_bots.zip`, Start mit `/exec falkenbots`.
- `tools/checkassets.py` bricht das Packen ab, wenn der pk3 ein Bild oder Shader fehlt.
- Neue Prüfungen bei jedem Build (`tools/geocheck.py`): offene Schiebetüren stehen nicht im Raum, Spalte an Türen, LKW auf der Fahrbahn und frei von Bäumen und Masten. `tools/featuretest.py` klettert zusätzlich Tank und Regenrohr hinauf.

## Version 1.0 (26.12.2026)
Auf Wunsch des Autors direkt nach der a08. Änderungen gegenüber a08:
- **Wasser in den Toiletten war stumm** (Spülung, Urinale, Waschbecken, dazu das rote Telefon im Versteck): Ein `misc_gamemodel` gibt per `playsound` keinen hörbaren Ton ab. Die Sounds kommen jetzt aus eigenen `target_speaker`. Neue Messung: `tools/usesound.py`.
- Spülung und Telefon lassen sich leichter treffen (größere Benutzen-Bereiche).
- **Bots:** Die Alliierten verteilen sich am Start auf alle vier Spots und greifen Haupttor, Drehkreuz und Durchlass getrennt an. Danach starten sie nahe an einem offenen Zugang, mit dem Kontrollraum in alliierter Hand wählt das Spiel.
- Der Test der Alliierten schlug auf der a08 dreimal fehl, weil seine Wartezeiten in Bildern zählen und im Spiel nur halb so lang waren. Mit doppelten Wartezeiten bestanden: Haupttor, Stromverteilung, Tresor und Übertragung funktionieren.
- Entscheidung des Autors: Die 1.0 soll spielbar sein, nicht vollständig. Die 24 Felder der drei Tafeln (WF-Zeichen) und die elf leeren Räume folgen in einem Update.
- **Licht:** Der Release-Build rechnet mit `-fast -filter -bounce 4 -samples 3 -patchshadows` (5½ Minuten). Ohne `-fast` war nach 1½ Stunden erst einer von vier Durchgängen fertig.
- **Bot-Match** (6 gegen 6): alle Ziele erreicht, Alliierte gewinnen nach 12:16. Mit der alten Verteilung dauerte es 28:08, die Bots der Alliierten sind also deutlich stärker geworden.
- **Server:** Kartenwechsel und Neustarts laufen (`tools/rotationtest.py`, 7 von 7 Starts). Beim Beenden des Programms stürzt `etlded` manchmal ab, nachdem die Runde geschlossen ist; mit der Original-Map radar ebenso (1 von 4, unsere Map 3 von 5).
- Noch nicht getestet: das originale W:ET 2.60b. Dort auch die Türsounds prüfen: `door1_*.wav` liegt im Paket von ET: Legacy, in pak0 bis pak2 war es nicht zu finden.
- Bekannt und ohne Folgen: `geocheck` meldet einen 11 Units breiten Spalt zwischen zwei Mod-Schildern in einer Ecke der Galerie.

## Version 1.0.1 (26.12.2026)
Funde des ersten Testers (=WF= Dennis) und Wünsche des Autors:
- **Himmel:** Der Nebel der Map überdeckte den ganzen Himmel. Zwischen Nebel und Himmelsflächen bleibt jetzt ein Spalt, Wolken und Bergkämme sind zu sehen.
- **Gewitter** (`generators/storm.py`): sechs Blitze über den Bergen, alle 14 bis 38 Sekunden, Aufleuchten der Landschaft, Donner je nach Entfernung später. Eigene Sounds (`generators/sound_storm.py`).
- **Berge:** Steile Flächen werden von der Seite texturiert und nicht mehr in die Länge gezogen. Die Straße endet am Fels. Dreiecke mit drei Bodenarten (harte grüne Ecken) gibt es nicht mehr.
- **Doppelte Flagge im Kontrollraum** nach dem Diebstahl der Bänder behoben, geprüft mit `tools/playtest.py lock`.
- **Kabel** am Transformator und zwischen den Masten im Hof, Lichtschein an den Außenlampen, Außengeräte im Hof nach den Vorlagen des Autors.
- **Toiletten:** Zuschauer sahen beim Fliegen durch die Wand schwarze Flächen (Area-Portale der Türen). Die Portale sind dort entfernt.
- **Tests:** alle Durchläufe von `tools/playtest.py`, Sounds mit Donner, packtest, rotationtest bestanden. Bot-Match 6 gegen 6: Alliierte gewinnen nach 12:38. Bildrate gegen 1.0 (GTX 1080, 1600 x 900): draußen 3 bis 12 % weniger, mindestens 119 fps.
- **Büro der Map-Tester** auf +2 gegenüber der Hall of Fame: Whiteboard mit den Namen in Ingame-Farben (Liste in `generators/testers.py`), drei frei erfundene Spieler im Stil von 2003, Röhrenmonitore, Energydrinks einer erfundenen Marke, Notizzettel.

## Version 1.0.9 (Vorabversionen 1.0.9-rc1 bis -rc3 zum Testen, 28. und 29.12.2026)
Rückmeldungen des Autors zu 1.0.8.
- **Eigener Punkt auf -1 fehlte** in Kompass und großer Karte (die Angabe bei 1.0.8, im Kompass sei man immer da, war falsch). Die Engine schickt Höhen nur in 128er-Schritten zur 0 hin abgeschnitten, -1 und Erdgeschoss fielen in denselben Schritt. Die fertige BSP liegt im Spiel jetzt 128 tiefer (`tools/lower.py`), damit hat jede Etage ihren eigenen Schritt. Alle Quellen, Generatoren und Tests behalten ihre Höhen; `common.lower_z`, `lower_cfg` und `raise_log` rechnen um. `viewpos` im Spiel zeigt dadurch 128 weniger als die Quellen. `tools/toicheck.py` prüft das Bild jeder Etage und jedes Symbols.
- **Schneise im Westhang** (Fund des Autors): Die flache Uferböschung des Bachs hörte nach Westen nicht auf und schnitt durch Hügel und Bergkette, Bäume schwebten darüber. Die Böschung endet jetzt am Hang. Bäume und Steine stehen auf dem fertigen Boden (`generators/nature.py`), ebenso die Lampe am Bachufer, unter der das Ufer weggegraben war. Neue Prüfung `tools/floatcheck.py`: Nichts draußen schwebt.
- **Nach rc1:** Die Kuppe zwischen Weg und Bach (-2430, -640) brach zu steil ab, einzelne Dreiecke waren schwarz (Fund des Autors). Abgerundet, das ganze Westufer läuft flacher in den Hügel.
- **Neu in rc3 (Liste und Wünsche des Autors):**
  - **Kartensymbole:** Haupttor und Stromverteilung zeigen den Alliierten das Original-Dynamit des Spiels, das Drehkreuz die Original-Satchel, nur per Name verwendet. Die eigenen Bilder mit Dynamit sind entfallen.
  - **Bach:** Hinter beiden Mauern geht es unterirdisch weiter, nur zum Ansehen (`culvert()` in `generators/sewer.py`, Länge `DEPTH`). Vorher stand dort das Gelände direkt hinter den Stäben.
  - **Eigene Versionen:** Anleitung `docs/MAKE_YOUR_OWN.md`, `tools/rename.py` gibt einer Kopie einen eigenen Namen, `tools/editor.cmd` zeigt die Map im Editor. `manual/*.map` wird jetzt wirklich dazugemischt (`generators/handmade.py`), das hatte bisher gefehlt.
  - **Ladebild:** Titel auf "Operation: Uplink" gekürzt, er lief über den Rahmen. Auf dem Zettel stehen jetzt die Ziele. `tools/loadnote.py` zeichnet ihn mit der Schrift des Spiels und prüft, ob alles hineinpasst.
  - **Tafeln in der Hall of Fame** tragen jetzt Namen: Gold die Modder, Silber die Mapper der meistgespielten Community-Maps, Bronze der Autor, die Tester, DrEvil (Omni-Bot), Maleficus (Fritz Bot), Splash Damage, das Team von ET: Legacy und ydnar (Q3Map2). Alle 24 Felder sind belegt. Namen der Modder aus den Credits der Mods, Mapper und Spielzahlen von Trackbase.
  - **Poster der sechs Originalmaps** (Wunsch des Autors) an der Türwand der Hall of Fame auf +2: Oasis, Goldrush, Battery, Fueldump, Radar, Railgun. Der Shader zeigt die Levelshots aus der `pak0.pk3` des Spielers, im Paket liegen nur Rahmen und Titel (`ORIGINALS` in `generators/pictures.py`). Community-Maps hängen in der Hall of Fame nur noch neben den Tafeln.
  - **25 weitere Community-Maps als Poster** aus der Liste der meistgespielten Maps des Autors, Bilder über die Wolffiles-API. Zusammen 34, die meisten hängen nur einmal. 14 neue Plätze in den Gängen links und rechts vom Haupteingang (`generators/rooms.py`). Weggelassen: Minas Tirith und Warbell (Readme verbietet die Verwendung einzelner Teile, auf Warbell außerdem ein Clan-Logo), School (nur unverändert weiterzugeben, Foto eines echten Gebäudes).
  - **Sechs Easter Eggs** (`generators/eggs2.py`, Wunsch des Autors): Fundbüro mit Sachen aus den Originalmaps (hintere Halle EG), fünf Gartenzwerge zum Zerschießen mit Meldung beim letzten, schlafende Katze auf dem warmen Rack im Kontrollraum (schnurrt, miaut auf Benutzen), roter Knopf "DO NOT PRESS" (Treppenabsatz +1, danach 90 Sekunden Ruhe), Spielautomat "Tape Runner" (Pausenraum), Drucker mit ewigem Papierstau (Büro +1). Prüfung: `tools/eggtest.py`.
  - **Stumme Lautsprecher:** Sechs Schleifen saßen in massiven Wänden und wurden von der Engine nie abgespielt (Klimagerät im Serverraum, drei Bürogeräte, zwei Racks), schon in den Vorversionen. `generators/ambience.py` prüft jetzt jede Stelle am fertigen BSP und rückt sie heraus, `tools/build.py` ruft das nach dem BSP-Schritt auf.
  - **Tests rc3:** acht Spieltests, Easter Eggs, Automaten, Monitor, Sound, Paket, Texturen, Wege und 2.60b (alle Kamerapunkte, `com_hunkMegs 128`) bestanden. Zehn Bot-Runden zu Ende gespielt, 8:00 bis 24:49, Mitte 12:08, die Alliierten gewannen wieder alle zehn. `geocheck` meldet zusätzlich den Server im Fundbüro, dessen unsichtbare Rückseite 8 Units in der Wand steckt; `restcheck` neun harmlose Stellen.
- **Nach rc3, noch nicht veröffentlicht:**
  - **Schwere Türen mit eigenem Klang** (`generators/sound_doors.py`, Wunsch des Autors): Tresortüren (Riegel, Rollen, dumpfer Schlag), Sicherheitsschiebetüren (Motor, Metallschlag, Klappern bei verschlossener Tür), Stahl- und Brandschutztüren (Klinke, Scharnier, Zufallen); beim Schleichen leiser. Im originalen 2.60b hatten diese Türen vorher gar keine Tondateien. Das Tor zur Hall of Fame öffnet mit 44 statt 60 Units je Sekunde, damit Ton und Bewegung zusammenpassen. Prüfung: `tools/doorsound.py`.
  - **Eigener Punkt fehlt auf der großen Karte (Fund eines Testers):** Wer die Karte dauerhaft offen lässt (`+mapexpand` als Schalter), sieht weiter das Bild der Etage, auf der er sie geöffnet hat. ET: Legacy wählt die Etage nur beim Zeichnen des kleinen Kompasses (`CG_DrawAutoMap`). Kein Fehler der Map; Karte schließen und wieder öffnen hilft.
  - **Drehkreuz** bleibt mit Satchel sprengbar (Entscheidung des Autors), auch wenn die Achse das ebenfalls kann.
  - **Dokumente:** Konzept (DE und EN) neu geschrieben, wie die Map heute ist. Bauvorgabe als historisch gekennzeichnet, Maßplan ergänzt.
  - **Lizenz:** CC BY-NC-SA 4.0 (Entscheidung des Autors, 28.12.2026). Fremde Sounds, Logos und Levelshots und das Wolffiles-Logo sind ausgenommen.
- **Neu in rc2 (Funde und Wünsche des Autors):**
  - **Gitter am Ende des Kanals** nur noch mit Dynamit. Eine Satchel der Achse konnte es öffnen, denn Satchels prüfen bei `func_explosive` kein Team; außerdem sah die Achse das Satchel-Symbol. Das Drehkreuz nimmt weiter Satchels, damit Covert Ops allein hineinkommen; dort bleibt dieselbe Eigenheit.
  - **Spalt an der Treppe auf -2** geschlossen (Eckpfosten). `tools/cornercheck.py` sucht solche Spalte über Eck, `geocheck.py` sah nur gerade Linien.
  - **Automaten** geben dreimal hintereinander aus, jedes genommene Teil ist nach 15 Sekunden wieder da.
  - **Überwachungskameras** als Modell (Wetterdach, Gelenk, Wandarm, Mast, Deckenhalter), nach einem Bildbeispiel des Autors selbst gebaut. Drei standen falsch und sind versetzt: Haupttor (sah gegen den Balken), Wachturm (im Eckpfosten), -1 (in der Wand). `geocheck.py` prüft jetzt alle zehn.
  - **Wegweiser** (`generators/waysigns.py`) an elf Stellen. Die Pfeile werden aus dem Straßennetz berechnet und so gedreht, dass man sie aus jeder Laufrichtung lesen kann.
  - **Anmeldehäuschen** (`generators/hut.py`) rechts neben dem Haupttor mit Wachmann und Donut, nicht betretbar. `geocheck.py` prüft den Abstand zum LKW.
  - **Monitor im Security Center** zeigt alle zehn Kameras live, reihum alle 4 Sekunden. Zwei Knöpfe auf dem Tisch schalten vor und zurück, danach bleibt das Bild einige Takte stehen (`generators/cctv.py`, `HOLD`). Die Engine zeichnet nur ein Livebild zur selben Zeit, deshalb nacheinander und nicht als Kachelwand. Prüfung: `tools/cctvtest.py`.
  - **Bots am hinteren Gitter:** Seit nur noch Dynamit hilft, ließen die Bots es in zehn Runden links liegen. Jetzt geht meist ein Engineer durch den Kanal weiter.
  - **Tests rc2:** acht Spieltests, Paket, Texturen, Wege, Automaten, Monitor und 2.60b (alle Kamerapunkte, `com_hunkMegs 128`) bestanden. Zehn Bot-Runden zu Ende gespielt, 8:39 bis 19:54, Mitte 13:54, Gitter in neun von zehn gesprengt. Die Alliierten gewannen alle zehn, die Balance zeigt erst ein Test mit Menschen. `geocheck` meldet weiter den bekannten Schlitz in der Mod-Galerie, `restcheck` neun harmlose Stellen (zwei davon Wandarme der Kameras).
- **Gitter am Bach** wird mit Dynamit gesprengt statt in drei Schritten aufgeschnitten, verbogene Stäbe bleiben. Nur das hintere Gitter kann die Achse wieder schließen.
- **Zweites Gitter:** breiterer Durchgang, die Reste sind nicht solide.
- **Zuschauer** stoßen in Höhe 1400 (Quellen) an eine unsichtbare Decke (`FLY_TOP`), Geschosse und Luftschläge nicht.

## Version 1.0.8 (28.12.2026)
Wunsch des Autors: je Etage eine eigene Karte, dazu die Etagenpläne an den Wänden und kleinere Symbole.
- Kompass, große Karte und Limbo-Menü wechseln mit der Höhe des Spielers (`cclayers`, Grenzen in `generators/commandmap.py`, `LAYERS`): vier Bilder: -2, -1, Erdgeschoss mit +1, +2 mit Dach.
- **Abweichung:** Nicht jede Etage hat ein eigenes Bild. Das originale 2.60b hat nur Platz für vier; mit einem fünften verschwanden dort alle Symbole und -2 zeigte das Dach (gefunden mit `MAPS=r tools/test260.py`). Erdgeschoss und +1 gehören zusammen (+1 steht daneben im Kasten): Die Hügel mit den Alliierten-Spawns liegen so hoch wie +1, und die Engine unterscheidet nur nach Höhe.
- Alle Spawnflaggen liegen auf der Ebene des Erdgeschosses. Sie sind im Limbo-Menü sichtbar, wenn man es draußen, im Erdgeschoss oder auf +1 öffnet.
- Zehn Etagenpläne "You are here / Sie sind hier" an Treppen und Eingang (`generators/floorplans.py`, aus den gebauten Wänden gezeichnet), nicht solide.
- Symbole der Karte (Wunsch des Autors): Command Post, Vorratsschränke und LKW sind die Original-Bilder des Spiels, nur per Name verwendet. Unsere Objectives sind neu gerendert, mit den Fotomaterialien der Map, dunkel und abgenutzt wie die Originale (`blender/icons.py`, `generators/icons.py`); Sprengziele zeigen das Ziel mit Dynamit davor, ebenfalls eigenes Modell: Das Original-Dynamit per Shader zu verkleinern klappt auf 2.60b, ET: Legacy kachelt es aber.
- **Bekannte Grenzen (Engine):** Wer das Limbo-Menü auf -2, -1, +2 oder dem Dach öffnet, sieht keine Spawnflaggen; die Spawnwahl davor und der automatische Spawn gelten weiter. Der Server schickt Höhen nur in 128er-Schritten, -1 (Spieler bei z -96) zählt deshalb als Erdgeschoss: Mitspieler auf -1 erscheinen dort, und auf der großen Karte von -1 fehlt die eigene Position (im Kompass ist man immer die Mitte). Abhilfe wäre, die ganze Map 36 Units tiefer zu legen, mit Bot-Wegpunkten, Kameras und Ortsnamen. Das originale 2.60b schickt für Zielsymbole gar keine Höhe, dort liegen sie alle auf dem Bild des Erdgeschosses. Das Symbol der Stromverteilung erscheint ebenfalls dort, auf -1 steht dafür die Beschriftung "POWER".
- **Bach und Kanalisation** (Idee des Autors, `generators/sewer.py`): Das offene Loch im Westzaun ist weg, der Zaun läuft durch. Davor fließt jetzt ein Bach nach Süden und unter der Straße weiter nach Wolfsgrund (Karte 2). In seinem Ufer steht ein Auslaufbauwerk mit Gitter, das der Engineer wie bisher in drei Schritten aufschneidet. Dahinter führt ein Kanal mit zwei Knicken unter dem Hof durch in den Südgang auf -1, direkt vor die Stromverteilung.
- Damit die Schleuse nicht umgangen wird, gibt es auf -1 ein drittes Kellertor (`gate_c`, nur für die Achse). Es verschwindet, sobald die Schleuse offen oder der Strom gesprengt ist. Wer den Strom durch den Kanal sprengt, kommt danach auch ohne Kartenleser in das Gebäude.
- Der Kanal öffnet den Hof nicht. Die Vorposten der Achse bleiben, bis Tor oder Drehkreuz offen sind oder der Strom weg ist.
- Bots kennen den neuen Weg. Im Kanal: Nische mit altem PC und eine Gummiente.
- Der Kanal ist ein rundes Gewölbe (Patches vor strukturellen Wänden), die Lücken zur Gebäudewand sind zu (Hinweis des Autors zum ersten Video).
- **Gitter am Ende des Kanals** (`sewer_grate`, `sewer_gate`, Wunsch des Autors): am Rundenstart ganz und zu. Die Alliierten sprengen es, verbogene Stäbe bleiben stehen. Engineers der Achse können es beliebig oft mit Brettern vernageln, die Alliierten sprengen die Bretter mit Satchel oder Dynamit weg. Mit der Schlüsselkarte sind alle 18 `trigger_objective_info` der Engine vergeben.
- **Funde von Dennis:** Schränke, Regale, Whiteboard und Wandkasten standen im Raum statt an der Wand, 17 Stück an sieben Stellen. Neue Prüfung `tools/backcheck.py` misst jetzt alle Wandmöbel. Das Licht der beiden Lager unter den Ecktreppen schien am Podest darüber durch, die Wände dort haben jetzt eine eigene Verkleidung mit eigener Lightmap. Am Transporter lagen Schriftzug und Logo über Radkasten und Türfuge.
- **Schlüsselkarte** (Entscheidung des Autors): Schloss 1 des Tresors öffnet jetzt eine Karte aus dem südlichen Büro auf +1, die ein Alliierter zum Leser neben der Tresortür trägt. Schloss 2 bleibt der Strom, Reihenfolge egal. Die Flagge im Kontrollraum ist nur noch der vordere Spawn. Ort der Karte: `CARD` in `generators/gameplay.py`.
- Der Uplink nimmt erst etwas an, wenn die Bänder gestohlen sind: Die Engine unterscheidet getragene Gegenstände nicht, er hätte sonst die Karte oder eine Tafel geschluckt. Die drei Tafeln der Hall of Fame teilen sich ein Symbol auf der Karte (Limit 18).
- **Kontrolle der ganzen Map** (Wunsch des Autors): über 600 Bilder aus festen Kamerapunkten (`tools/auditcams.py` und `tools/cameras.json`), von mehreren Agents gesichtet, jeder Fund nachgeprüft. Keine fehlenden Texturen. Behoben: Schlitz und Farblicht an den Treppenpodesten, Fensterbänke, Displays der Racks, Kabel ohne Buchse, heller Streifen in der Serverhalle, rotes Licht durch Boden und Tunneltür, Naht im Fels hinter dem Lager im Nordwesten, Schachtdeckel im Kanal, offene Rohre der Klimageräte, Steine am Bach.
- **Bewegliche Modelle waren fast schwarz** (Vorratsschränke, Command Post, LKW): Das Lichtraster hatte eine Grundhelligkeit von 6 bis 14, die Original-Maps haben 48 bis 64. Jetzt `_mingridlight 44`.
- **Neue Prüfungen:** `toicheck.py` (Zielbereiche liegen an ihrem Ziel; ein Fehler hatte das Bachgitter unbenutzbar gemacht, nie veröffentlicht), `restcheck.py` (Möbel stehen auf), `botseries.py` (mehrere Bot-Runden), `crashtrace.py`, `consolerun.py`.
- **Serverabstürze in den Bot-Tests** ("Received signal 11") lagen am Testaufbau: Der Windows-Server malt eine Eingabezeile in seine Konsole. Ist die Ausgabe in eine Datei umgeleitet, liest er dabei über den Stapel hinaus (`CON_Show` in `con_win32.c`). `bottest.py` gibt ihm jetzt eine eigene, versteckte Konsole.
- **Bots:** Beim Vernageln des Kanals brach das Bot-Skript ab, die Bots hielten den Weg weiter für offen, und die Bauenden wurden von ihren eigenen Brettern erdrückt (Omni-Bot läuft in die Mitte des Zielbereichs). Beides korrigiert.
- **Bot-Runden** (`tools/botseries.py`, je 4 gegen 4 bis 8 gegen 8, fertige pk3): 15 von 15 zu Ende gespielt, ohne Absturz, Dauer 8:53 bis 22:16. Die ersten zehn lagen in der Mitte bei 14:12, die fünf mit den letzten Bot-Dateien bei 10:51. Die Alliierten gewannen alle; Bots verteidigen schwach. Ob die Map für Menschen ausgeglichen ist, zeigt erst ein Test mit Spielern.
- **Tests:** alle sieben Spieltests, Paket, Texturen, Wege und Zielbereiche bestanden. `geocheck` meldet weiter den bekannten Schlitz in der Mod-Galerie, `restcheck` sechs harmlose Stellen.
- Alle 18 `trigger_objective_info` der Engine sind belegt, ein weiteres Objective braucht den Platz eines vorhandenen.

## Version 1.0.7 (27.12.2026)
Wunsch des Autors: Der Tunnelausgang soll echt wirken, bei Nacht. Der Autor hat die Bilder bestätigt.
- Statt der gemalten Bildwand liegt hinter dem Tunnel eine gebaute Schlucht mit Straße, Laterne, Fichten und dem echten Himmel der Map. Das Dorf in der Tiefe ist ein Bild der Map Wolfsgrund, mit Nachtlicht neu berechnet (`village_night_1/2`).
- Spieler können durch den Tunnel bis kurz hinter die Mündung gehen.
- Der LKW fährt durch den ganzen Tunnel, erst draußen gewinnen die Alliierten. Die Achse kann ihn also noch im Tunnel stoppen.
- Alle übrigen Bäume stehen, wo sie standen.
- **Tests:** LKW-Finale, ganze Runde, Paket, Wege, Texturen und 2.60b (alle Kamerapunkte, `com_hunkMegs 128`) bestanden. Bot-Match komplett, Sieg der Alliierten nach 11:11.

## Version 1.0.6 (27.12.2026)
Fund von La-Co@sT (steht jetzt mit den eigenen Namensfarben auf dem Whiteboard der Map-Tester und in den Readmes): Das originale W:ET 2.60b brach beim Laden ab (`plaque_silver_bed.md3 has more than 1025 verts on a surface`). Bis dahin war nur mit ET: Legacy getestet, das viel größere Modelle annimmt. Betroffen war jede Version mit diesen Modellen.
- Sieben Modelle (sechs Tafeln, Ortsschild) sind in mehrere Flächen geteilt (`tools/md3split.py`), das Aussehen ist gleich.
- Fünf Bilder hatten Kantenlängen, die keine Zweierpotenz sind, und fehlten in 2.60b. `tools/pack.py` passt solche Bilder jetzt beim Packen an.
- `tools/md3limits.py` prüft bei jedem Packen alle Modelle gegen die Grenzen von 2.60b.
- `tools/test260.py` startet das echte 2.60b (Paket des Herstellers, ohne PunkBuster) mit der fertigen pk3 und fährt alle Kamerapunkte ab: 150 Bilder, keine Warnung.
- Speicher: 2.60b gibt einer Map von Haus aus 56 MB. Falkenstein braucht mehr als 80, mit 96 läuft es; Empfehlung `com_hunkMegs 128`. Der größte Teil sind 525.000 Eckpunkte fest eingebauter Modelle (`tools/bspverts.py`). Unter 56 MB käme die Map nur mit etwa halb so vielen Details.
- Neuer NVIDIA-Treiber und 2.60b: Die Liste der Grafikerweiterungen wird abgeschnitten, das Spiel zeichnet dann Punkt für Punkt (2 fps). Mit `r_primitives 2` sind es 80 fps.
- Nicht geprüft unter 2.60b: ein ganzer Spieldurchlauf und mehrere Spieler.

## Version 1.0.5 (27.12.2026)
Wunsch des Autors: Die Assets sollen lebhaft und nicht nach Comic aussehen, mit echtem Material. Aufbau, Spielablauf und Licht sind unverändert.
- `generators/photo.py` setzt 56 Oberflächen aus CC0-Fotos zusammen (Poly Haven, `tools/fetch_photos.py`). Die gemalte `.tga` bleibt als Größen- und Farbvorgabe, der Spieler sieht `<name>_p.jpg` in doppelter Auflösung.
- Fichten, Birken, Büsche, Rinde und Felsbrocken kommen aus Wolfsgrund (Karte 2).
- 28 Modelltexturen haben ruhigere Farben und eine echte Blechoberfläche, Tischplatten echtes Furnier. Die Originale liegen in `blender/painted/`.
- Unverändert gemalt: Figuren, Bildschirme, Tafeln, Racks, Poster.

## Version 1.0.4 (26.12.2026)
Innen über den Türen von Bandtresor und Stromverteilung hing "CO2-Raum verlassen" (Fund des Autors). Dort steht jetzt "Bandarchiv" und "Serverhalle, Ausgang". Im USV-Raum und außen am Tresor bleiben die CO2-Schilder.

Ortsnamen: `tools/locations.py` erzeugt `maps/wf_falkenstein_loc.dat` aus den begehbaren Stellen, `tools/loctest.py` prüft sie im Spiel. Teamnachrichten, Sprachbefehle und die Trupp-Anzeige von ET: Legacy nennen damit den Ort, auch bei Bots. Vanilla 2.60b zeigt weiter das Planquadrat.

## Version 1.0.3 (26.12.2026)
Die 1.0.2 wurde nie veröffentlicht: Zwei neue Schilder hatten die gemeinsame Textur `dctech_a` verschoben, Rauchmelder, Brandmeldezentrale und CO2-Anlage trugen falsche Bilder (Fund des Autors). Alle Modelle dieser Textur sind neu exportiert, `tools/texcheck.py` vergleicht ab jetzt jedes Modell mit der letzten Version.
Funde und Wünsche des Autors:
- **Automaten** (`generators/vending.py`, `generators/sound_vend.py`): Die beiden Automaten in der Kantine (+1) geben mit der Benutzen-Taste abwechselnd zwei Sorten Dosen oder Chips aus. Die Dose rollt über den Boden, benutzen heilt einmal 20 Punkte, danach 15 Sekunden Pause. Die Heilung macht ein kurz eingeschaltetes `trigger_heal`; `target_give` mit `item_health` wirkt nicht. Test: `tools/vendtest.py` (Gesundheit vorher und nachher).
- **Tor B in der Serverhalle:** Nach der Sprengung der Stromverteilung blieb eine der zwei Torhälften stehen. Von zwei verbundenen Türen kann das Skript nur die erste entfernen (`setstate` und `remove` wirken bei der zweiten nicht). Das Tor ist jetzt aus einem Stück und fährt ganz in den Sturz, `tools/playtest.py allies` läuft hindurch.
- **Command Post** nur noch für die Alliierten (Entscheidung des Autors), die Achse kann ihn sprengen.
- **Schilder** an USV-Anlage und Stromverteilung, dort stand "CO2-Raum". Am Tape Vault bleibt das CO2-Schild.
- **Naher Donner** neu: Die kurzen Rauschstöße am Anfang klangen wie Tastenklimpern.
- **Büro der Map-Tester:** Flächen an Monitor und Maus zeigten nach innen, Kabel verlängert. Neuer Prüfer `tools/insideout.py`.
- **Baumstämme** folgen dem Hang. Einer steckte fast ganz im Boden.
- **Blitz:** eine der beiden Aufhellungen gedämpft, sie überstrahlte Böden hinter Fenstern.

## Blender-Dateien (26.12.2026)
Auf Wunsch des Autors liegen die eigenen Modelle als 17 `.blend`-Dateien in `blender/`, 184 Modelle, nach Themen sortiert. Jedes Modell wurde mit seiner MD3 verglichen (Dreiecke, Maße, Materialien: keine Abweichung). Die Python-Skripte dazu gehören nicht mehr ins Repo. Vom Generator abgeleitete Varianten (`*_ent`, `*_bed`, `crt_compile`, `logo_letters`, `turnstile_n`) und das ungenutzte `battery_rack` fehlen dort absichtlich.

## Weg zu 1.0 (Entscheidung des Autors, 26.12.2026)
Nach dem Test der a08 mit Mitspielern folgt das Release 1.0, nicht wie geplant eine b1. Offen bis dahin: Funde aus dem Spielertest, Inhalt der drei Hall-of-Fame-Tafeln, die elf leeren Räume, FPS draußen und im Kontrollraum, Final-Compile, Test auf W:ET 2.60b, `.blend`-Dateien und Klon-Test für GitHub.

## Security Center auf -2 (29.12.2026, nach der rc3)
Der erste Spawn der Achse war kahl. Wünsche des Autors, gebaut in `generators/guardroom.py`:
- **Büro** vor der Kamerawand, **Waffenkammer** mit 20 beschrifteten Waffen und Geräten, **Asservatenkammer**, **Gewahrsam** mit zwei Festgenommenen, dritte Person am **Erfassungstisch** mit Terminal, Messlatte und Spiegelreflexkamera, **Spinde** mit Uniformen (einer gehört RendeL), Donuts, zwei Wandkalender.
- **Originalwaffen:** Die Map nennt nur die Pfade der Modelle in `pak0.pk3` (`misc_gamemodel` ohne Name). Es wird nichts kopiert, und sie belegen keinen Entity-Platz.
- **Kalender:** Eine Playboy-Seite oder Nacktbilder kommen nicht in die Map. Stattdessen "PLAYBYTE" mit einem offenen Server und ein gemeinfreies Strandfoto von 1920.
- **Katze** auf +1: Wer auf sie schießt, löst eine Meldung an alle aus. Sie faucht, verschwindet und kommt nach 40 Sekunden zurück, insgesamt drei Mal beschießbar. Sie wird nicht verletzt gezeigt.
- **Rache der Katze** (nach der rc4, Wunsch: Map drauf, zocken, fertig): Ein Map-Skript kennt keine Spielernamen, aber jeder Mod nennt allen den Namen eines Toten. Wer die Katze trifft, liest "YOU are an animal killer!" und stirbt 0,8 Sekunden später durch `target_kill`; daneben steht die Meldung der Map. Das Lua-Skript aus der rc4 entfällt. Test: `tools/cattest.py`.
- **Katze als `func_explosive`:** Als `script_mover` mit `health` hatte sie einen Lebensbalken und blutete, außerdem kennt sein Skript den Schützen nicht. Die zweite und dritte Katze starten versteckt und werden mit `alertentity` eingeschaltet.
- **Prüfungen (30.12.2026):** alle Spieltests bestanden, 10 von 10 Bot-Matches gewinnen die Alliierten (9:04 bis 14:01), die Map startet in 2.60b mit 128 MB. Die Rache der Katze ist in ET: Legacy und im originalen 2.60b getestet, in Jaymod noch nicht.
- **Spawn auf -2** (Frage des Autors): `tools/spawntest.py` lässt 8, 12 und 16 Spieler der Achse dreimal gleichzeitig dort erscheinen. Jeder bekommt einen eigenen Punkt, alle kommen heraus, niemand bleibt hängen.
- Veröffentlicht als **1.0.9-rc4** (30.12.2026). Mit der Rache der Katze als **1.0.9-rc5** (30.12.2026).
- Endgültig veröffentlicht als **1.0.9** (30.12.2026, auf Wort des Autors). Gegenüber der rc5 neu: RendeL auf dem Whiteboard der Tester, Readme ergänzt. Eine ganze Runde mit echten Spielern und Jaymod sind noch nicht geprüft.

## Version 1.0.10 (nach den Rückmeldungen der Spieler zur 1.0.9, 30.12.2026)
- **Gelände:** Höhen geglättet, der scharfe Felskeil im Südosten läuft sanft aus. Fels wird je nach Lage von Osten, Norden oder oben projiziert (sieben Schichten), das nahm Nähte, Dreiecke und Streifen weg.
- **Pflanzen** stehen auf dem vereinfachten Netz, das auch gezeichnet wird. Vorher galten die feinen Höhen, deshalb schwebten Bäume. Mehr Büsche, Gras und Steine.
- **Wasser im Kanal** fließt aus der Halle zum Bach, je Abschnitt ein eigener Shader. Richtung im Spiel gemessen.
- **Licht:** Straßentunnel schwächer, Gang zum Schuppen warm mit einer schwachen roten Lampe, draußen etwas mehr Himmelslicht.
- **Treppenhaus EG nach -1:** Stahlwinkel zwischen hellem und dunklem Beton.
- **Stadt am Tunnelende:** Unter dem Bild schaute der Himmel durch, sichtbar für schwebende Zuschauer. Eine Geländekuppe verdeckt die Unterkante.
- **Weiche Schatten in Ecken** (`tools/build.py --dirty`): ab rc3 in der Map, der Lichtdurchgang dauert damit rund 12 Minuten.
- **Tests rc1:** acht Spieltests, Paket, Texturen, Wege, Easter Eggs, Automaten, Monitor, Katze und Laden in 2.60b bestanden. Drei Bot-Runden (9:02 bis 15:04), die Alliierten gewannen alle. Bildrate noch nicht neu gemessen. Jaymod: `target_kill` arbeitet laut Quellcode wie benutzt, im Spiel nicht getestet.
- Veröffentlicht als **1.0.10-rc1** (30.12.2026, auf Wort des Autors).
- **Bildrate (rc2, Rückmeldung von papywolf91):** `tools/fps.py` misst echte Bilder pro Sekunde und schaltet auf Wunsch einzelne Teile ab. Gebremst hat der Prozessor. Größter Posten waren die rund 900 `misc_gamemodel`, immer in voller Qualität, davon allein 170 Drahtrollen.
  - `generators/lod.py` erzeugt je Modell zwei einfachere Stufen (`_inst_1`, `_inst_2`), die Engine nimmt sie von selbst in der Ferne, auch 2.60b. Ein Versatz der Textur zählt als Kosten, Kabelbahnen bleiben ausgenommen.
  - Die Wände des Büros der Tester waren `detail` und hielten keine Sicht auf, der Raum wurde auf dem Hof mitgezeichnet. Ferne Fichten ab 700 statt 900 Units vom Weg als einfaches Modell.
  - Ergebnis an neun Stellen (GTX 1080, 1600 x 900, ohne Mitspieler): 13 bis 26 % mehr, 111 bis 175 statt 88 bis 144 fps.
  - Der Nebel kostet weitere 13 bis 35 %. Er bleibt: Der Nebel der Grafikkarte würde auch die Räume vernebeln.
- **Tests rc2:** wie rc1, alle bestanden. Drei Bot-Runden (8:23 bis 17:52), die Alliierten gewannen alle.
- Veröffentlicht als **1.0.10-rc2** (30.12.2026, auf Wort des Autors).
- **Gelände (für rc3, vier Bilder des Autors):**
  - Streifen: seitlich projizierter Fels lag auf ebenem Boden. Jeder Felspunkt nimmt jetzt die Richtung mit der geringsten Verzerrung (`generators/terrain.py`).
  - Harte Dreiecke: q3map2 zerschneidet die Dreiecke und las an den Schnittpunkten die Textur eines fremden Nachbarpunkts. Die Indexkarte gehört nun zu den Dreiecken, `tools/blend.py` setzt danach in der fertigen BSP die weichen Übergänge.
  - An steilen Wänden stehen Fels statt gezogenem Gras und Asphalt. Von den geplanten Materialien weichen 140 statt 673 Punkte ab.
  - Der ebene Asphalt bleibt fest, an den Wänden der Lager ist das Netz am Fuß feiner, Felstextur größer gekachelt. Harte Kanten: 2 statt 56 (`build/audit/seams.py`).
- **Durchsicht der ganzen Map (rc3):** 217 Bilder geprüft, 92 Funde, rund 85 bestätigt und gesammelt behoben:
  - Licht: Lampen strahlen tiefer und dichter (keine Lichtkreise und dunklen Keile), Gehäuse nicht mehr schwarz (`lamp_housing`), Masten ohne eigenen Schattenbalken, Treppenhäuser mit Licht je Lauf.
  - Gebäude: Sockelleisten und Zargen (nicht fest, niemand bleibt hängen), Wangen und Handlauf an der mittleren Treppe, Blechprofile an den fensterlosen Seiten, Fassade mit weniger Rostläufern.
  - Einrichtung: Generatorhaus, Logo über dem Haupttor, Blech an freien Rackenden, Podeste, Sockel der Bänder, Schloss am Gitter, Etagenpläne mit Fels und Büro der Tester.
  - Modelle: Birken mit Laub statt ovaler Flächen, Stämme am Boden nicht mehr schwarz, Zaunstäbe verschwinden in der Ferne nicht mehr, Racks, Regale, Lüfter und Retro-PC weniger grell.
  - Bewusst so gelassen: leere Räume auf +2 (Ideen des Autors), fensterlose Seiten (Skizzen), Command Post und Führerhaus des Trucks (Originalmodelle).
- **Tests rc3:** acht Spieltests, Paket, Easter Eggs, Automaten, Monitor, Katze und Laden in 2.60b bestanden. Drei Bot-Runden (10:25, 15:05, 20:56), die Alliierten gewannen alle. Bildrate im direkten Wechsel mit rc2 gleichauf (+0,7 %, je drei Läufe).
- Bekannt: Die schmalen Stirnseiten zweier Wände im EG (lokal x = 400) bleiben fast schwarz, kleinere Lichtpunkte halfen nicht.
- Veröffentlicht als **1.0.10-rc3** (30.12.2026, auf Wort des Autors).
- **1.0.10** am 30.12.2026 kurz veröffentlicht (dieselbe Datei wie rc3) und auf Wort des Autors wieder zurückgezogen, er hat noch etwas gefunden.
- Funde des Autors nach dem Zurückziehen, behoben für den nächsten Kandidaten: Rauchmelder in der Kante der Treppe nach -1; Lampen auf +2 lagen aus drei Feldern dicht beieinander, jetzt ein Feld am Deckenraster (EG und +1 auch am Raster); die Räume neben den Westtreppen im EG hatten nur eine Lampe (harter Schatten der Tür), jetzt zwei; Zeilen `UPLINK` und `MAIN GATE` der Statustafel werden im Finale rot; Glasfront im Security Center an Treppe und Decke angeschlossen.
- Neue Prüfungen: `geocheck.py` (Rauchmelder, Abstand und Raster der Lampen), `mapscript.py` (jede Zeile der Statustafel), Bild der Tafel in `playtest.py truck`.
- Als **1.0.10-rc4** veröffentlicht (30.12.2026, Vorabversion, auf Wort des Autors): 8 Testläufe, Easter Eggs, Automaten, Kameras und Katze bestanden, lädt in 2.60b. Botrunden, Bildrate mit vielen Spielern und Jaymod mit diesem Stand nicht geprüft.
- Als **1.0.10** veröffentlicht (30.12.2026, auf Wort des Autors), dieselbe Datei wie rc4.

## Version 1.0.11, Vorabversionen rc1 bis rc3 (31.12.2026)
- **Statustafel:** `MASTER TAPES` blieb nach dem Zurückbringen der Bänder rot, jetzt wieder grün. `mapscript.py` prüft beim Erzeugen, dass jede umkehrbare Zeile zurückschaltet.
- **Leuchtschilder:** „STROMVERTEILUNG“ (-1) und „USV-ANLAGE“ (-2, beide Seiten) hingen 5 und 3 Units unter der Türkante, jetzt ganz an der Wand. Neue Prüfung `signs` in `geocheck.py`. Beides hat der Map-Prüfer von ET Knowledge gefunden.
- **Tests rc1:** acht Spieltests, Paket, Easter Eggs, Automaten, Monitor, Katze, Statustafel im Spiel und Laden in 2.60b bestanden. Der Dedicated Server von ET: Legacy 2.86.2 stürzt manchmal vor dem Laden oder beim Beenden ab (Code 11), mit 1.0.10 genauso. Botrunden nicht gelaufen.
- Als **1.0.11-rc1** veröffentlicht (31.12.2026, Vorabversion, auf Wort des Autors).
- **Bildrate:** papywolf91 meldet weiter 40 bis 80 fps (31.12.2026). Neuer letzter Bauschritt `farcull.py` mit `occlude.py`: Modelle hinter Wänden und zu klein im Nebel werden nicht mehr gezeichnet. rc1 gegen rc2 auf dem Baurechner: im Schnitt +17 %, Südost-Spawn +42 %. Der Schritt läuft als eigener Prozess, weil seine Helfer sonst den ganzen Bau neu starten.
- **Speicher:** mehr gleiche Modelle als `misc_gamemodel` (höchstens 960). Die Map lädt mit `com_hunkMegs 110`, kleinere Werte sind nicht geprüft; rc1 brauchte 114.
- **Command Post:** hellere Kiste und Schild, Sprecheransagen wie in den Originalmaps, Lebenslauf mit `playtest.py post` geprüft. Rest eines alten Ziels der Alliierten aus dem Bot-Script entfernt.
- **Rückmeldungen der Tester:** Leiter +2, echte Leiter am Regenrohr (mit Blech versperrt, bis die Schleuse offen ist), Bachmündung, Teppiche, Leuchten im Deckenraster, weniger und schwächer, Lüftungskanal, Rohre und Kisten auf +2, neun Freileitungen. Neue Prüfung `coplanar.py`.
- **Offen nach rc2:** Dennis muss die Deckenkeile bestätigen. Einschusslöcher auf eingebackenen Modellen erscheinen vermutlich nicht mehr, ungeprüft. Abnutzung und Schmutz auf Wänden und Böden sind nicht umgesetzt. Botrunden und viele Spieler nicht geprüft.
- Als **1.0.11-rc2** veröffentlicht (31.12.2026, Vorabversion, auf Wort des Autors).
- **Korrektur zu rc2:** Die Vermutung zu den Einschusslöchern war falsch. An 14 eingebackenen Modellen verglichen: Sie erscheinen wie vor dem Filter.
- **Neu in rc3, Gebrauchsspuren:** `tools/wear.py` legt nach der Lichtberechnung Schmutz in Ecken, Sockel und Laufwege der Lightmaps und setzt Laufspuren, feuchte Stellen und Flecken (Texturen aus CC0-Fotos, `generators/wear_tex.py`). Linoleum, Doppelboden und Kanal bleiben ohne Flecken, dort sahen sie aufgeklebt aus.
- **Deckenkeile:** auch Kellerdecken, Betonböden, Doppelboden, Dach und Hofbeton feiner unterteilt (`q3map_tessSize 256`). `tools/slivers.py` listet lange dünne Dreiecke. Dennis muss es noch bestätigen.
- **ETPro** brach beim Lesen der Ortsnamen ab, Namen stehen jetzt in Anführungszeichen (`tools/locations.py`).
- **Mod-Test** (`tools/modtest.py`): Laden im originalen 2.60b in ETPro, ETPub, Jaymod, No Quarter, silEnT, N!tmod, xmod und ohne Mod, VanguardMod in ET: Legacy. Omni-Bot-Spiele in den Mods, die ihn kennen. VanguardMod 0.25.8 (Windows, 32 Bit) stürzt beim ersten Bot ab, auch auf Radar: nicht unsere Map. ETPub und silEnT brauchen normales Tempo, bei sechsfachem bleiben die Bots hängen, auf Radar ebenso. ETJump und TJMod auf Wunsch des Autors nicht.
- **Bildrate auf schwacher Hardware** (Idee des Autors: ohne Grafikkarte messen, mit Mesa llvmpipe): Von draußen wurden Leisten, Leuchten und Kleinteile im Gebäude mitgezeichnet, ebenso die Modelle, die das Spiel selbst zeichnet. `farcull.py` nimmt jetzt auch Flächen unter 200 Units, das neue `entcull.py` gibt jedem `misc_gamemodel` eine eigene kleine Zelle im Sichtbarkeitsbaum. Ohne Grafikkarte (i7-7700, 640 × 360) an den zwölf langsamsten Blicken im Schnitt +25 %, Haupttor 29 auf 41 fps; mit der GTX 1080 dort etwa +7 %. Bildvergleich an 150 Orten ohne fehlende Teile.
- **Speicher:** lädt mit `com_hunkMegs 114`, 110 reicht nicht mehr. Empfohlen bleiben 128.
- **Tests rc3:** zehn Spieltests, Easter Eggs, Automaten, Monitor, Katze, Paket, Texturen, 2.60b mit 128 MB (alle Kamerapunkte) und neun Mods bestanden. Botspiele mit der fertigen Datei: ET: Legacy 12 Bots 12:45 und 24 Bots 24:37, No Quarter 12:17, Jaymod 10:17, alle von den Alliierten gewonnen. Mit rc2 hielt die Achse bei 48 und 62 Bots bis zum Zeitlimit, der Testserver stockte dabei stark.
- Als **1.0.11-rc3** veröffentlicht (31.12.2026, Vorabversion, auf Wort des Autors).
- **Offen nach rc3:** Bildrate bei papywolf91, Deckenkeile bei Dennis, eine ganze Runde mit Spielern.

## Version 1.0.11 (fertige Version, 01.01.2027)
- **Zwei Fehler, gefunden von Pinn:** (1) Dynamit am Uplink-Terminal, das nach der Übertragung hochging, beendete den Server: das Terminal war noch zerstörbar, sein `trigger_objective_info` schon entfernt. Im Finale wird es jetzt unsichtbar gestellt, eine feste Kopie bleibt stehen. (2) Der Kontrollraum ließ sich nicht mehr einnehmen, wenn die Flagge zwischen Diebstahl und Sperre berührt wurde. Die ganze Map wurde nach beiden Mustern durchsucht, es gab keine weitere Stelle. Betroffen sind auch 1.0.10 und rc1 bis rc3.
- **Neue Prüfungen:** `toicheck.py` meldet ein zerstörbares Objekt, dessen Auslöser entfernt wird. `playtest.py` hat die Läufe `late`, `race`, `fence` und `trees` und wertet einen Serverabsturz als Fehler (vorher „PASSED").
- **Übernommen von Pinn:** fünf Kletterbäume, unsichtbare Wand über dem Zaun bis 928 (vorher 480/520, das Dach liegt auf 744), Bot-Dateien mit 187 statt 104 Zielen, `gridcut`, `planes`, `joinfaces`, `shrink`.
- **Verworfen:** Pflanzen gleicher Form nur einmal speichern (`foliage`). Spart 7 MB, kostet aber 2 bis 7 % Bildrate, weil eine Gruppe immer ganz gezeichnet wird und so gegen `farcull` arbeitet.
- **Tests:** 14 Spieltests, Easter Eggs, Automaten, Monitor, Katze, Paket, Texturen und 2.60b mit 128 MB (216 von 217 Bildern) bestanden. In ET: Legacy reichen 90 MB, 80 nicht (rc3: 114). Gegen 1.0.10: 28 % weniger Flächen, im Median +7 % fps, an den langsamsten Stellen +16 % (GTX 1080). Sieben Bot-Runden mit 10 bis 14 Bots, 19:40 bis 28:51, alle von den Alliierten gewonnen.
- **Rückmeldung zu rc3:** papywolf91 (GTX 1070, 2.60b, N!tmod) 54 fps vor dem Haupttor, 74 im Hof, 114 bis 129 sonst, vorher 40 bis 80. Dennis (Laptop, GTX 1050) 64 bis 125.
- **Testserver:** `etlded` bricht hier oft beim Start ab, mit 1.0.10 und rc3 genauso häufig, meist vor dem Laden der Map. Ursache offen.
- **Offen:** `com_hunkMegs 56` im originalen 2.60b. Dafür müssten Möbel und Technik als Spielmodelle nur einmal im Speicher liegen. Nachteil: keine bleibenden Einschusslöcher daran.

## Rückmeldung von Dennis zur Optik draußen (01.01.2027, für die nächste Version)
- **Bäume:** schweben an Hängen, Stämme ohne Anschluss an den Boden, wiederholen sich; mehr Vielfalt in Größe, Drehung und Verteilung, mehr Büsche und Gras. Einschüsse in Stämme klingen und wirken nicht wie Holz.
- **Gelände:** Berge wirken wie eine Arena, kantige Flächen, gestreckter oder unscharfer Fels, härtere Übergänge, Steine wie hingestreut.
- **Licht:** zu viele Straßenlampen, nach unten gerichtete Lampen beleuchten die Felsen darüber, zu hell für Nacht, mehr Kontrast, Satellitenschüssel zu hell, Gras zu hell oder zu satt.
- **Bach:** kantige Ufer, unnatürliche Übergänge, Anschluss an Beton prüfen; Steine, Pflanzen und nasser Boden am Ufer.
- **Stimmung:** feiner Nebel in der Ferne, realistischerer Himmel mit ziehenden Wolken, Mond und Gewitter.
- **Wachhaus:** Tastatur und Maus fehlen, Licht zu gleichmäßig, Kontaktschatten unter Stuhl und Möbeln, Fensterrahmen zu hell.

## Version 1.0.12 (in Arbeit, 01.01.2027)
- **Ablauf laut Autor (01.01.2027):** rc1 bauen, durch den Map-Prüfer des Wolffiles MCP laufen lassen, Test durch den Autor und Dennis, danach Bots optimieren, dann Veröffentlichung als 1.2.0.
- **Command Post orange (Fehler in 1.0.11):** zwei `.skin`-Dateien fehlten im Paket. `checkassets.py` prüft jetzt auch Skins, `orangecheck.py` sucht das Orange des fehlenden Bilds in Aufnahmen von allen Kamerapunkten.
- **Himmel und Licht:** neuer Himmel mit Mond, Sternen und zwei Wolkenschichten (`nightsky.py`), dunklerer Nebel. Straßenlampen alle 1500 statt 950 Units, ihr Licht fällt als Kegel nach unten.
- **Gelände:** Steile Dreiecke neben Straßen und am Kartenrand trugen Gras oder Asphalt, jetzt Fels (`two_layers` in `terrain.py`). Ufer des Bachs schwingen auf beiden Seiten verschieden.
- **Pflanzen:** Bäume von 0,7- bis 1,43-facher Größe, Wurzelansatz am Stamm, 350 Stellen mehr für Büsche und Gras, Treffer am Stamm gelten als Holz.
- **Wachhaus:** Tastatur, Maus, dunkle Fensterrahmen, weniger Licht, Schatten unter Stuhl, Eimer, Regal und Kartons.
- **Fahrräder** standen falsch herum im Ständer. **Rote Lampe** an der Feuertreppe ist jetzt ein eigenes Modell an der Wand.
- **Zuschauer** blieben an der unsichtbaren Wand über dem Zaun hängen. Sie ist jetzt ein `func_static`: Zuschauer fliegen durch, Spieler nicht (in ET: Legacy an allen vier Seiten geprüft).
- **Wachturm** (Wunsch des Autors): Boden geschlossen, Leiter außen an der Seite zum Gebäude, Brüstung dort offen. Die frühere Gitterplatte „nur von innen besteigbar“ ist weg. `featuretest.py` klettert im Spiel bis auf die Plattform.
- **Bildfehler beim Flug durch geschlossene Türen** (gemeldet von Dennis): Ursache waren die Areaportals in neun Türen, mit `cm_noAreas` nachgewiesen. Sie sind entfernt, Hint-Flächen trennen die Räume weiter. Kosten in ET: Legacy an zwölf Stellen gemessen: meist nichts, zweimal 5 bis 7 %, im Technikraum auf -2 1,4 auf 1,9 ms.
- **Bildrate, letzte Runde:** einfachere Kopien ferner Modelle (`fardetail.py`), eine Nebelnummer für alle Flächen (`onefog.py`), kleinere Sichtzellen (`cells.py`), Dreiecke in besserer Reihenfolge (`strips.py`). Messwerte in der Tabelle unten. Verworfen: Stacheldraht ab 1000 Units als gebackene Flächen, kein messbarer Gewinn.
- **Einzeln gemessen (2.60b, GTX 1080, Tor, `r_primitives 2`, Ausgangswert 219 bis 226 fps):** ohne Draht am Boden 236, ganz ohne Draht 247, ohne Bäume am Rand 224, ohne Wachmann 232, ohne Logos 223.
- **Daraus umgesetzt:** Draht am Boden entfernt, mitsamt seinem Schaden von 8 pro Sekunde. Der Draht auf dem Zaun wird ab dem Zehnfachen seines Radius ein flaches Bild (242 fps). Wachmann von 6991 auf 2200 Dreiecke. Bäume jenseits von 5000 Units, wo kein Spieler hinkommt, sind zwei gekreuzte Bilder mit 4 Dreiecken (`treecards.py`). Sie drehen sich nicht mit, das müsste 2.60b in jedem Bild neu rechnen.
- **Bildrate der fertigen rc1** (01.01.2027, GTX 1080, 1600 x 900, freier Rechner, Mittel aus Tor, Straße, Südost-Spawn und Hof, zwei Läufe im Wechsel, 200 bis 600 Bilder je Wert, höchstens 3 % Abweichung):

| | 1.0.9 | 1.0.11 | 1.0.12-rc1 | seit 1.0.9 | seit 1.0.11 |
|---|---|---|---|---|---|
| 2.60b ohne Befehl (`r_primitives 0`) | 46 | 73 | 151 | +230 % | +106 % |
| 2.60b mit `r_primitives 2` | 134 | 193 | 300 | +124 % | +56 % |
| ET: Legacy | 156 | 214 | 335 | +114 % | +56 % |
| ET: Legacy ohne Grafikkarte (Mesa llvmpipe, 640 x 360, kurze Reihen) | 19 | 25 | 45 | +134 % | +76 % |

- **Was bremst:** ein einzelner CPU-Kern zu 100 %, die Grafikkarte ist zu 19 bis 30 % ausgelastet. Kurze Messreihen zeigen zu wenig, weil jeder Screenshot rund 40 ms kostet. OBS oder WolfTV auf demselben Rechner senken die Werte um bis zu 40 %.
- **Tests rc1:** 14 Spieltests, Easter Eggs, Monitor, Katze, Automaten, Paket, Texturen und fehlende Bilder bestanden. Der Automatentest scheiterte einmal unter Last und lief allein durch. Zuschauer fliegen mit der fertigen Datei an allen vier Seiten durch den Zaun (ET: Legacy).
- **Veröffentlicht** als Vorabversion 1.0.12-rc1. Der Map-Prüfer von ET Knowledge (`0.1+742f83a7`) meldet keine Fehler, eine Warnung (Speicher in 2.60b) und drei bekannte Hinweise.

## Offene Punkte
1. Drei Felder der dritten Tafel in der Hall of Fame sind noch frei, gedacht für weitere Tester (`hall_of_fame.txt`). Autor von Caen 2 unbekannt.
2. Ideen für die Räume, die noch leer sind.
3. Balance mit echten Spielern. Gefragt sind vor allem: Verteidigung der Achse, Dauer der Runden, Nutzen des Kanals.

Erledigt oder durch die Veröffentlichung entschieden: Lage des Eingangs, Nebengebäude mit Tunnel, Flutlichtstreifen statt Wassergraben, Spawnpunkte auf +2, Sammelraum auf -1, Karte je Etage, Poster, Name des nächsten Dorfs (Wolfsgrund).
