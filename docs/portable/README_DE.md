# AnaChroma 1.2

[English](README_EN.md)

Full-SBS-Fotos in Anaglyphen umwandeln und verschiedene Verfahren vor dem Export vergleichen.

## Voraussetzungen und Start

Das vollständige Paket in einen beschreibbaren Ordner entpacken. Unter Windows `AnaChroma.exe` starten. Unter macOS die App im entpackten Ordner öffnen. Unter Linux `./AnaChroma` starten.

## Erste Schritte

1. Ein Einzelbild oder einen Bildordner öffnen. Bei einem Einzelbild stehen auch die benachbarten Bilder zur Navigation bereit.
2. Ein Anaglyphenverfahren wählen und die Vorschau prüfen.
3. Ausgabeordner und Größe wählen. Unter **Ausgabeverfahren** lassen sich mehrere Verfahren für die gleichzeitige Ausgabe auswählen.
4. **Bild speichern** oder **Alle verarbeiten** starten. Bei Ordnern können Unterordner einbezogen werden.

Unterstützt werden JPEG/JPG, PNG, TIFF/TIF, BMP, AVIF und WebP. Bei Full-SBS stehen das linke und das rechte Halbbild in dieser Reihenfolge nebeneinander, jeweils in voller Breite. EXIF-Orientation wird vor dem Teilen angewendet. Bei Full-SBS-Fotos mit ungerader Breite entfällt nur die mittlere Pixelspalte. Beide Halbbilder bleiben gleich breit, die Außenkanten bleiben erhalten.

## Bedienung

### Verfahren und Vorschau

18 Verfahren umfassen unter anderem Dubois LCD mit Rotkorrektur, Dubois, Compromise, Wimmer, Cosima, Rendepth, iaian7, Grey, Color, Grün/Magenta, Amber/Blau und CIELab Least Squares. Vorschau und Export verwenden dieselben Rechenregeln.

Die automatische Vorschau folgt der verfügbaren Fensterfläche bis maximal 1600 px lange Seite; CIELab verwendet maximal 1024 px. Beide nutzen dieselbe Anzeigefläche. Ein schwarzer Umraum macht vorhandene schwebende Scheinfenster sichtbar. Das originale SBS-Beispielbild mit 7680 × 2160 px ist enthalten.

**Eigenes Verfahren anlegen…** steht im Menü unter den Standardverfahren und öffnet einen kompakten Editor. Zwei 3×3-Matrizen lassen sich über präzise Zahlenfelder, Regler und das Mausrad einstellen. Dazu kommen optionale Berechnung in linearem Licht und RGB-Farbkorrektur. Änderungen erscheinen in der großen Hauptvorschau; gespeicherte Verfahren können erneut verwendet werden. Die Editor-Anleitung erklärt Koeffizienten und Korrekturwerte.

Tastatur: **Links/Rechts** oder **Bild auf/Bild ab** wechseln das Bild; **Strg+Links/Rechts** wechseln das Vorschauverfahren. Eingabefelder und ausgewählte Regler behalten ihre normale Bedienung.

## Eingabe und Ausgabe

Anaglyphen als JPEG mit 90 oder 95 und 4:4:4 oder als 16-Bit-PNG bzw. 16-Bit-TIFF speichern. Jedes gewählte Verfahren ergänzt den Dateinamen um sein Kürzel. Bei der Ordnerausgabe vor dem Start das Ziel prüfen.

## Einstellungen und Datenablage

Die persönlichen Einstellungen stehen in `settings.json`. Eigene Verfahren liegen in `presets/presets.json`. Zum Übernehmen einer früheren Sammlung die bisherige `presets.json` bei geschlossenem Programm dorthin kopieren. Bei Schreibschutz verwendet AnaChroma den Konfigurationsordner des Benutzers. Im Ausgabeziel bleibt die relative Ordnerstruktur der Eingabe erhalten.

## Tastenkürzel

Mit Tab und Umschalt+Tab zwischen den Bedienelementen wechseln. Die Leertaste schaltet das fokussierte Kontrollkästchen um. F1 öffnet die Bedienhilfe.

## Fehlerbehebung

Bei fehlender Ausgabe zuerst den Zielpfad und den freien Speicherplatz prüfen. Bei verschobenen Konturen prüfen, ob beide Halbbilder in voller Breite und in der richtigen Reihenfolge vorliegen.

## Lizenzen und Quellen

Für den eigenen Programmcode und die eigene Dokumentation gilt die [MIT-Lizenz](LICENSE.txt). Für Komponenten und Modelle Dritter gelten deren jeweilige Bedingungen.

Lizenzhinweise im Ordner `licenses/`.

[Projektseite](https://github.com/muelli1975/AnaChroma)
