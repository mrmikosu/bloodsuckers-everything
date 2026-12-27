# P12 Einzelagent

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse migrate --unit ID` erzeugt, baut und prüft einen Port in einer Korrekturschleife
- `--fault-first` startet mit einem absichtlich falschen Port und korrigiert ihn im zweiten Versuch
- `--stagnate` wiederholt denselben Fehlerfingerabdruck und stoppt mit `BLOCKED`
- `bse pause` und `bse resume` sperren bzw. geben neue Vergaben frei
- Checkpoints liegen unter `.bse/checkpoints/migrate.json`

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `migrate` und `pause` unbekannte Befehle waren. Danach: `python3 -m unittest tests.test_p12 -v` mit 3 Tests und `OK`.

## Nächster Schritt

P13 Schwarm.
