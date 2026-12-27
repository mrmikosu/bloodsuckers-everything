# P10 Agentenprotokoll

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse task export --unit ID` gibt einen deterministischen Dispatch mit denselben Pflichten aus
- `bse task run --unit ID --adapter manual|cli|exec|local|api` liefert dieselbe Ergebnisstruktur über einen simulierten Anbieter
- T17: manueller, CLI- und API-Weg teilen Pflichten und Ergebnisschlüssel
- T26: der zweite Adapter erhält keinen Chat und keine Request-ID des ersten Laufs

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `task` ein unbekannter Befehl war. Danach: `python3 -m unittest tests.test_p10 -v` mit 2 Tests und `OK`.

## Nächster Schritt

P11 Budget und Kontext.
