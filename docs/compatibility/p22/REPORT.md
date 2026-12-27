# P22 Freigabe

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse release` prüft die gepinnte Blood-Version `0.0.24`
- Restore aus einem Projektbackup
- Offline-Replay des Ports ohne `original/`
- Lizenzinventar aus `LICENSE` und `licenses/`
- Plattformzeilen für macOS ARM64, Linux x86-64, Linux ARM64 und Windows
- bekannte Lücken, ohne Funktionsparität zu beanspruchen

## Plattformmatrix

| Plattform | Status in diesem Lauf |
|---|---|
| macOS ARM64 | lokal geprüft, volle Suite 91 Tests `OK` |
| Linux x86-64 | P01 belegt; aktuelle Produktsuite-CI zu diesem Commit noch offen |
| Linux ARM64 | ungeprüft in diesem Lauf; vorheriger ARM-Job `52180247983` scheiterte, weil `setup-swift` ein nicht startbares Binary lieferte |
| Windows x86-64 | experimentell, ungeprüft |

`functional_parity` bleibt `false`, weil `docs/compatibility/parity.json` weiter `missing` enthält.

## Bekannte Lücken

- P00-Funktionsparität bleibt offen
- Windows x86-64 bleibt experimentell und ungeprüft
- Linux ARM64 Produktsuite ohne abgeschlossenen CI-Beleg in diesem Lauf
- REA R01–R21 sind nicht vollständig umgesetzt
- P16–P18 nutzen Prozessbrücken statt nativer ABI
- P19 MCP ist nur stdio
- P21 misst Original-Python und nicht den Blood-Port

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `release` kein bekannter Befehl war. Danach: `python3 -m unittest discover -s tests -p test_p22.py -v` und die volle Suite mit 91 Tests `OK`.

Eine leere Suite endet mit `BLOCKED`. Der Offline-Lauf verlangt, dass `original/` fehlt.

## Nächster Schritt

CI für diesen Stand auf Ubuntu x86-64, Ubuntu ARM64 und macOS 15 abwarten. P23 bleibt optional.
