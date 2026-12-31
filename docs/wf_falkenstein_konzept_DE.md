# wf_falkenstein — Konzept

**Operation: Uplink** · Objective-Map für Wolfenstein: Enemy Territory 2.60b und ET: Legacy
Von **wahke** für die Community von [Wolffiles.eu](https://wolffiles.eu)

Dieses Dokument beschreibt die Map, wie sie heute gebaut ist (Stand 1.0.10, Dezember 2026). Maße und Räume stehen in [LAYOUT.md](LAYOUT.md), der Verlauf in [STATUS.md](../STATUS.md). Der ursprüngliche Plan von vor dem Bau liegt in der Git-Historie.

## 1. Idee

Seit Jahren sammelt Wolffiles.eu die Maps und Mods der Enemy-Territory-Szene. Diese Map zeigt einen erfundenen Ort, an dem dieses Archiv leben könnte: ein Rechenzentrum in einem Talkessel, nachts, im Regen. Sie ist eine richtige Objective-Map und zugleich eine Verbeugung vor der Community, mit Mods, Maps und Testern an den Wänden.

**Story:** Zwei private Sicherheitsteams streiten um das Archiv von "Project Wolffiles". Die Alliierten sollen die Master Tapes stehlen und über die Schüssel auf dem Dach senden, bevor die Racks beschlagnahmt werden. Die Achse ist die Nachtschicht des Hauses und verteidigt ihren Arbeitsplatz.

| | |
|---|---|
| Spieler | 6 gegen 6 bis 12 gegen 12 |
| Zeitlimit | 30 Minuten, läuft es ab, gewinnt die Achse |
| Respawn Alliierte | 10 Sekunden |
| Respawn Achse | 20 Sekunden, 15 nach der ersten Einnahme des Kontrollraums |
| Bots | Omni-Bot mit eigenen Wegpunkten (`dist/wf_falkenstein_bots.zip`) |

## 2. Schauplatz

Grundlage sind die Handskizzen und Geländedaten des Autors (`referenzen/`).

- **Tal:** 10240 × 10240 Units, ringsum Felswände. Aus allen vier Ecken führen Straßen zur Anlage, Hügel dazwischen nehmen die Sicht. In jeder Ecke liegt ein Spawn der Alliierten, der Start ist im Südwesten. Wegweiser zeigen an jeder Abzweigung zu Haupttor, Drehkreuz, Abwasserkanal und Tunnel.
- **Anlage:** hoher Zaun mit Stacheldraht, Haupttor im Süden mit Anmeldehäuschen, Drehkreuz im Norden, Wachturm mit MGs, zwei Außenposten der Achse, Generatorhaus mit Tunnel nach -2.
- **Bach:** fließt im Westen am Zaun entlang nach Süden, Richtung Wolfsgrund. Ein Kanal führt von dort unter dem Hof bis neben die Stromverteilung auf -1.
- **Straßentunnel** im Südosten: der Weg nach Wolfsgrund, dem Dorf der zweiten Map.

| Ebene | Inhalt |
|---|---|
| Dach | große bewegliche Satellitenschüssel, Uplink-Terminal, Klimageräte, Solarpaneele |
| +2 | Hall of Fame mit den drei Tafeln, Büro der Map-Tester, MG-Fenster, später Spawn der Achse |
| +1 | Kontrollraum, Büros (hier liegt die Schlüsselkarte), Kantine, Pausenraum, Toiletten |
| EG | Empfang, Schleuse, hintere Halle, zwei Trakte, Command Post |
| -1 | Serverhalle als Labyrinth aus Racks, Bandtresor, Stromverteilung, Galerie der ET-Mods |
| -2 | Spawn der Achse, Security Center mit Kameramonitor, Batterien und Technik |

## 3. Ablauf

1. **Hinein in die Anlage.** Drei Wege stehen zur Wahl:
   - das **Haupttor** mit Dynamit
   - das **Drehkreuz** hinten mit Satchel oder Dynamit, so kommt auch ein Covert Ops allein hinein
   - der **Abwasserkanal** am Bach: ein Gitter am Eingang und eines am Ende, beide mit Dynamit. Techniker der Achse können das hintere Loch wieder vernageln. Dieser Weg öffnet den Hof nicht, führt aber direkt zur Stromverteilung.
2. **Schleuse.** Ein Techniker überbrückt den Kartenleser im Erdgeschoss. Damit öffnen sich auch der Servicetunnel und die Leiter am Regenrohr aufs Dach.
3. **Kontrollraum** auf +1: Wer die Flagge hält, hat einen vorderen Spawn. Die Achse kann ihn zurückholen, bis die Bänder zum ersten Mal gestohlen sind.
4. **Bandtresor** mit zwei Schlössern, die Reihenfolge ist egal:
   - die **Schlüsselkarte** aus dem Büro auf +1 zum Leser an der Tresortür tragen
   - die **Stromverteilung** auf -1 sprengen, das öffnet auch die Gittertore im Keller
5. **Uplink.** Die Master Tapes aufs Dach bringen und 60 Sekunden lang in der Nähe des Terminals bleiben. Geht der letzte Alliierte weg, hält die Übertragung an. Sprengt die Achse das Terminal, muss es repariert werden und die Zeit beginnt neu.
6. **Finale mit dem LKW.** Nach der Übertragung öffnet die Hall of Fame. Drei Tafeln kommen auf den LKW im Hof, dann geht es durch das Haupttor zum Tunnel. Der LKW fährt nur mit einem Alliierten in der Nähe, die Achse kann ihn mit Dynamit stoppen. Die Alliierten gewinnen, wenn er durch den Tunnel ist.

Dazu der **Command Post** im Erdgeschoss, den beide Teams bauen und sprengen können.

## 4. Was die Teams können

| Klasse | Alliierte | Achse |
|---|---|---|
| Techniker | Sprengen, Schleuse, Terminal und LKW reparieren | Kanal vernageln, Minen, Dynamit entschärfen, Terminal und LKW sprengen |
| Covert Ops | Drehkreuz mit Satchel, Hochsitze im Wald | Wachturm und Fenster |
| Feldagent | Munition, Artillerie auf den Hof | Artillerie auf die Straßen |
| Sanitäter | hält die langen Vorstöße am Leben | hält die engen Stellen |
| Soldat | Kontrollraum und Treppen räumen | MGs auf dem Turm und auf +2 |

Abkürzungen nur für die Achse: der Warmgang hinter den Racks auf -1 und die Gittertore, solange der Strom läuft.

## 5. Stil

- **Glaubwürdig statt Science-Fiction:** Beton, Blech, Kabeltrassen, echte Technik in logischer Anordnung. Batterien, Sicherungen, USV und Stromverteilung hängen zusammen, jedes Kabel endet an einem Gerät.
- **Nacht und Regen:** wenige warme Lampen, viel Schatten, Gewitter über den Bergen.
- **Licht je Bereich:** Empfang hell, Kaltgänge blau, Warmgänge rot, Technikräume gelblich, Kontrollraum gedimmt.
- **Oberflächen** aus echten Fotos von Poly Haven (CC0), Modelle selbst gebaut.
- **Orientierung:** Etagenpläne an den Treppen, Karte und Kompass wechseln mit der Etage.
- **Ton:** rund 250 Schallquellen, Lüfter, Summen, Bach, Wald, Donner je nach Entfernung.

## 6. Leben und Easter Eggs

- **Drei Tafeln in der Hall of Fame:** Modder, Mapper und die Leute hinter dieser Map (`hall_of_fame.txt`).
- **Poster** echter Maps im ganzen Gebäude, die sechs Originalmaps des Spiels neben der Tür der Hall of Fame.
- **Überwachung:** zehn Kameras, alle live auf dem Monitor im Security Center, mit zwei Knöpfen zum Umschalten.
- **Automaten** im Pausenraum geben Dosen und Tüten aus, die heilen.
- **Wachmann** mit Donut im Anmeldehäuschen.
- **Entwickler**, dessen Lichtberechnung seit 2003 bei 99 % steht, und ein **LAN-Party-Lager** mit rotem Telefon, beides unter den Ecktreppen.
- **Büro der Map-Tester** mit ihren Namen auf dem Whiteboard.
- **Galerie der ET-Mods** auf -1 und Levelshots bekannter Custom-Maps an den Wänden.
- **Kanal:** eine Gummiente und eine Nische, in der jemand mit einem alten PC eingezogen ist.
- **WolfDOS-PC** in der Hall of Fame und der Autor als Figur, an mehr als einem Ort.
- **Toiletten**, in denen alles funktioniert.
- **Fundbüro** mit vergessenen Sachen aus den sechs Originalmaps, in der hinteren Halle.
- **Fünf Gartenzwerge**, versteckt auf der ganzen Map. Wer den letzten zerschießt, löst eine Meldung für alle aus.
- **Katze** auf dem warmen Rack im Kontrollraum, **roter Knopf**, den niemand drücken soll, **Spielautomat** mit eigenem Spiel und ein **Drucker** mit ewigem Papierstau.
- **Hinweise auf Wolfsgrund:** Ortsschild, Tunnel, Schriftzug am Bach.

## 7. Technik

| | |
|---|---|
| Bauweise | alles aus Code erzeugt (`generators/`), Handarbeit aus `manual/` wird dazugemischt |
| Brushes | rund 12.600, davon 11.500 Detail |
| BSP und pk3 | rund 41 MB und 79 MB |
| Original 2.60b | braucht `+set com_hunkMegs 128`; ET: Legacy braucht nichts |
| Engine-Grenzen | alle 18 `trigger_objective_info` sind belegt; nur ein Livebild oder Spiegel zur selben Zeit; Dateipfade bis 63 Zeichen |
| Prüfungen | Lücken, Wege, Kollisionen, acht automatische Spieltests, Bot-Runden, Start im originalen 2.60b |

## 8. Noch offen

- Balance mit Menschen: In den Bot-Runden gewinnen bisher immer die Alliierten, Bots verteidigen schwach.
- Einige Räume sind noch leer.

Eigene Version bauen? Siehe [MAKE_YOUR_OWN.md](MAKE_YOUR_OWN.md). Lizenz: CC BY-NC-SA 4.0.
