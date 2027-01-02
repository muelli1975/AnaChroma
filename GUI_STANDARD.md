# AnaChroma 1.2 · Entwicklungsstand

[Programmordner, Dokumentation und Prüfablauf](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#programmordner-und-projektstruktur)

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.17](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md). Er enthält die Regeln für Ausgabeprofile, Abstände, Bedienhilfen, Vorschau und Fensterstart. Die folgenden Nachweise sind versionsgebunden.

## Geltungsbereich und Nachweise

- [Startgeschwindigkeit und Bedienbarkeit](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#startgeschwindigkeit-und-bedienbarkeit) gelten für die Paketprüfung. Fassung 0.17 regelt die getrennte [Eingabe und Ausgabe](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#eingabe-und-ausgabe) und [ExifTool und Bildmetadaten](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#exiftool-und-bildmetadaten). Fassung 0.16 legt die beiden Varianten für [Status und Fortschritt](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#status-und-fortschritt) fest. Fassung 0.15 ergänzt die [Rückmeldung direkt am Auslöser](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#rückmeldung-direkt-am-auslöser). Weiterhin gelten die Regeln für den [sichtbaren Tastaturfokus](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#sichtbarer-tastaturfokus) und die [Sicherheitsabfrage beim Zurücksetzen](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#sicherheitsabfrage-beim-zurücksetzen). Der Tk-Baustein 0.15 verwendet die gemeinsame Zeichenroutine für Auswahlzeichen.

- Die [lokale Normfassung 0.17](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md) entspricht dem [festen Stand in StereoFine](https://github.com/muelli1975/StereoFine/blob/855bbec6cb4d5a915cde74bc3fbfbc408d9896ae/docs/standards/Gestaltungs-und-Bedienstandard_0.17.md). Die Git-Dateikennung lautet `a573aebdd6c72af15068599afc7b88ba6d8d01a2`. Der Abgleich funktioniert ohne Netzwerk.
- Die Konstante `STANDARD` in [`ui_standard.py`](src/anachroma/ui_standard.py) nennt die Fassung des gemeinsamen Tk-Bausteins. Für Kopfzeilen und das Anwendungsfenster ist der jeweilige Aufrufer zuständig.
- Der lokale CustomTkinter-Adapter in [`src/anachroma/ui_ctk.py`](src/anachroma/ui_ctk.py) setzt die Interaktion für zusammengesetzte Felder um. Die lokale Prüfsumme in `tests/test_ui_standard.py` erfasst seine programmspezifische Fassung.
- Die Windows-Messung 0.5 prüft in der Messfassung zusätzliche interne Zustände. Die reguläre Fassung wird von außen auf Fensterstart, Bedienung und Schließen geprüft. Maßgeblich sind die tatsächlich ausgeführten Fälle mit Archivprüfsumme. Eine bestandene Quellprüfung lässt noch keine Aussage über den Paketstart zu.
- `python tests/test_ui_actions.py` prüft Normkopie, Baustein, Pflichtaktionen und Gegenproben. Bei einer neuen Fassung Referenz, lokale Kopie und Prüfwerte gemeinsam aktualisieren. Vor dem Austausch die unten aufgeführten Besonderheiten am Programm nachprüfen.

## Besonderheiten und Prüffälle

Das Verfahrensfeld reserviert zwei Zeilen. Der vollständige Cosima-Name muss auch nach dem Schließen des Menüs lesbar sein. Die Mehrfachauswahl für den Export bleibt unabhängig.

## Zuständigkeiten bei der Bedienung

Die Maße sind logische Pixel. `gui.py` steuert die Aktion und ihre Verfügbarkeit. `ui_ctk.py` zeichnet Fläche, Beschriftung und Rand aus der jeweiligen Rolle in `ui_standard.py`. Die Tastaturbindung `Standard04Keys` liegt vor der Tk-Klassenbindung. Eingabe, Eingabe am Nummernblock und Leertaste dürfen bei gedrückter Taste nur einmal auslösen.

| Element | Aktion und Maße | Sperren und Ausnahmen |
| --- | --- | --- |
| Bild speichern oder alle verarbeiten | `primary_action`, Rolle Start, Höhe 38 | Einzelbild und Ordner teilen sich die Taste. Ohne Quelle, während des Auftrags oder bei offenem Editor gesperrt |
| Abbrechen | `cancel_job`, Rolle Gefahr, Höhe 32 | Nur im Betrieb aktiv |
| Vorheriges und nächstes Bild | Neutrale Tasten, Höhe 32 | Verfügbarkeit nach Bildindex und Auftragsstatus. Die Bedienung des Preseteditors bleibt lokal |
| F1 und Bedienhilfe | Neutrale Taste, 112 × 28 | Beschriftung und Kante in beiden Sprachen bei allen drei Skalierungen prüfen. Escape schließt die Hilfe |

`scripts/check_family_ui.py` prüft die gezeichneten Zustände im lokalen Programm. Beim Tabwechsel muss die Seitenleiste das Ziel in den sichtbaren Bereich holen. Tab und Umschalt+Tab überspringen verborgene und gesperrte Ziele.

## Prüfung der Dialoge und Pakete

Vor dem Einblenden müssen Dialogtasten dieselben Maße anfordern wie im sichtbaren Fenster. Die Tasten der Hauptanwendung verwenden die gemeinsame Tastatursteuerung. Eigenständig geöffnete Dialoge behalten die lokale Steuerung.

Mit `[startup-test] LAUFNUMMER SHA256` lassen sich die ersten sichtbaren Bilder und die sofortige Tab-Reaktion getrennt mit wechselnder Skalierungsreihenfolge am selben regulären ZIP-Archiv prüfen.

Die drei nativen Archiv- und Startdateiprüfsummen lassen sich mit `[identity-test] LAUFNUMMER` anhand der Inventare aus demselben nativen Paketlauf belegen. Alle drei Paketaufträge müssen erfolgreich sein.

Beim erneuten Öffnen eines Dialogs darf eine weitere Taste den bereits eingerichteten Stil im selben Tk-Thema nicht neu konfigurieren. Die Maße, die Schriften und die sichtbaren Zustände müssen sich mit denen der ersten Taste decken.

## Wartung

Die lokalen Module [ui_standard.py](src/anachroma/ui_standard.py), [ui_ctk.py](src/anachroma/ui_ctk.py), [ui_sidebar.py](src/anachroma/ui_sidebar.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
