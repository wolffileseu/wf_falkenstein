"""Pack the Omni-Bot files of the map: dist/wf_falkenstein_bots.zip.

Only our own files, with paths relative to the "legacy" folder of ET: Legacy,
plus a short German instruction. Run generators/bots.py first."""
import zipfile

from common import *

NAV = ROOT / "src" / "omni-bot" / "et" / "nav"
FILES = [f"{MAPNAME}.way", f"{MAPNAME}.gm", f"{MAPNAME}_goals.gm"]
README = """Omni-Bot-Dateien fuer die ET-Karte wf_falkenstein
=================================================

Mit diesen Dateien spielen Bots die Karte: Sie kennen Wege, Tueren, Leitern
und alle Missionsziele beider Teams.

1. Auspacken
   Den Inhalt dieser ZIP in den Ordner "legacy" der ET: Legacy-Installation
   entpacken (dort liegt schon ein Ordner "omni-bot"). Danach gibt es:
     legacy/omni-bot/et/nav/wf_falkenstein.way
     legacy/omni-bot/et/nav/wf_falkenstein.gm
     legacy/omni-bot/et/nav/wf_falkenstein_goals.gm
     legacy/falkenbots.cfg
   Die Karte selbst (wf_falkenstein_*.pk3) gehoert ebenfalls nach "legacy"
   oder nach "etmain". Omni-Bot ist bei ET: Legacy fuer Windows dabei,
   weitere Downloads sind nicht noetig.

2. Lokales Spiel mit Bots starten
   Am einfachsten: ET: Legacy starten, Konsole oeffnen, eingeben:
     /exec falkenbots
   Das laedt die Karte und fuellt auf 12 Spieler auf.

   Von Hand:
   ET: Legacy starten, Konsole oeffnen (Taste ^ oder Umschalt+Esc), eingeben:
     /set omnibot_enable 1
     /set sv_maxclients 20
     /set g_gametype 2
     /devmap wf_falkenstein
   (ohne Cheats: /map statt /devmap). Dann einem Team beitreten und Bots
   holen:
     /bot maxbots 12
   Omni-Bot fuellt jetzt auf 12 Spieler auf, dich eingerechnet. Getestet ist
   die Karte mit 12. Kommt nach dem Aufwaermen kein Bot, den Befehl einfach
   noch einmal eingeben.

   Alles in einem, als Verknuepfung oder Batch-Datei:
     etl.exe +set fs_game legacy +set omnibot_enable 1 +set sv_maxclients 20
             +set g_gametype 2 +devmap wf_falkenstein

3. Bots einstellen (in der Konsole)
     /bot minbots 8            mindestens 8 Bots, auch wenn Menschen dazukommen
     /bot maxbots 12           auffuellen bis 12 Spieler
     /bot maxbots -1           automatisches Auffuellen aus
     /bot difficulty 3         Staerke 0 (leicht) bis 6 (schwer)
     /bot addbot 1 3           ein Bot von Hand: Team 1 = Achse, 2 = Alliierte;
                               Klasse 1 Soldat, 2 Sanitaeter, 3 Techniker,
                               4 Feldoffizier, 5 Agent
     /bot kickbot 3            den Bot mit der Spielernummer 3 entfernen
                               (Nummern zeigt /status)
     /bot kickall              alle Bots entfernen (vorher maxbots -1 setzen,
                               sonst kommen sie wieder)

4. Den Bots zusehen
     /team s                   Zuschauer werden, mit der linken Maustaste
                               von Spieler zu Spieler wechseln
     /timescale 3              schneller laufen lassen (nur mit /devmap),
                               /timescale 1 wieder normal
     /bot show_goals           Ziele auflisten
     /bot waypoint_view 1      Wegpunkte einblenden (nur im lokalen Spiel)

5. Entfernen
   Die vier oben genannten Dateien loeschen.
"""


def main():
    missing = [f for f in FILES if not (NAV / f).exists()]
    if missing:
        sys.exit(f"packbots.py: missing {', '.join(missing)}, run generators/bots.py")
    out = ROOT / "dist" / f"{MAPNAME}_bots.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            z.write(NAV / f, f"omni-bot/et/nav/{f}")
        z.write(ROOT / "src" / "omni-bot" / "falkenbots.cfg", "falkenbots.cfg")
        z.writestr("LIESMICH.txt", README.replace("\n", "\r\n"))
    with zipfile.ZipFile(out) as z:
        for i in z.infolist():
            print(f"{i.file_size:8d}  {i.filename}")
    print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
