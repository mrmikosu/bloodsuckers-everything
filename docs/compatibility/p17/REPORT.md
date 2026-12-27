# P17 Brücken II

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse bridge --unit gain.apply --kind go|ruby|java|kotlin`
- `--check` rechnet die Referenzfälle `[0.5,-0.25]*2` und prüft `[1.0,-0.5]`
- `--broken` erzeugt einen absichtlich falschen Port und lässt die Prüfung scheitern
- `--error` verlangt den Fehlertyp `TypeError` / `invalid_factor`
- `--batch` prüft zwei Fälle hintereinander
- Paketgrenzen: `go.mod`, `Gemfile`, `deps.txt`

## Abnahme

Zuerst schlug der neue Test fehl, weil `go` kein bekannter Bridge-Kind war. Danach: `python3 -m unittest tests.test_p17 -v` und die volle Suite mit 85 Tests `OK`.

## Nächster Schritt

P18 Brücken III.
