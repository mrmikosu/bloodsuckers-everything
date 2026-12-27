# P05 Erste Referenz

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- Fixture `tests/fixtures/gain_demo` mit Erfolg, leerer Liste, Fehler und Dateiänderung
- `bse record --unit ID --inputs FILE` nimmt jeden Fall dreimal auf und speichert stabile Beobachtungen
- `bse replay --unit ID` und `bse diff --unit ID [--case ID] [-- PROGRAM]` vergleichen Return, Error, Listen und Dateieffekte
- T03 meldet die erste abweichende Listenposition
- T05 scheitert bei doppeltem Dateischreiben
- T19 liefert `BLOCKED` bei leerem Fallbestand

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `record`, `replay` und `diff` unbekannte Befehle waren. Danach: `python3 -m unittest tests.test_p05 -v` mit 5 Tests und `OK`. Lokal: `python3 -m unittest discover -s tests -v` mit 46 Tests und `OK`.

Der Referenzfall liefert `[1.0,-0.5]`. Ein Treiber, der nur die letzte Listenposition verändert, scheitert bei Index `[1]`.

## Nächster Schritt

P06 erster Blood-Port. P04-Linux-Isolation wird in derselben CI erneut geprüft.
