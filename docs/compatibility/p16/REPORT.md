# P16 Brücken I

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse bridge --unit gain.apply --kind python|c|js|ts`
- `--check` führt den Binding-Roundtrip für `[1.0,-0.5]` aus
- `--broken` erzeugt einen absichtlich falschen Port und lässt die Prüfung scheitern

## Abnahme

Zuerst schlug der neue Test fehl, weil `--check` kein Roundtrip-JSON lieferte. Danach: `python3 -m unittest tests.test_p16 -v` mit 1 Test und `OK`.

## Nächster Schritt

P17 Brücken II.
