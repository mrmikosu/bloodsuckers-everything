# P20 Import und Sonderfälle

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse audit` prüft das Original und lässt die Quellen unverändert
- `bse spec init|approve|cases` versioniert Sollfälle; ohne Freigabe endet `cases` mit `BLOCKED`
- `bse report --out DIR` schreibt `report.json` und `report.md`

## Abnahme

Zuerst schlug der neue Test fehl, weil `audit` kein bekannter Befehl war. Danach: `python3 -m unittest discover -s tests -p test_p20.py -v` und die volle Suite mit 88 Tests `OK`.

## Nächster Schritt

P21 Leistungsprüfung.
