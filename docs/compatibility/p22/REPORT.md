# P22 Freigabe

Stand: macOS 27.3 ARM64 lokal; Linux x86-64 und Linux ARM64 über GitHub Actions.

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
| macOS ARM64 | lokal geprüft, volle Suite 91 Tests `OK`. CI `macos-15` in `52181450580` und `52186860685` ohne Runner zugewiesen und `cancelled` |
| Linux x86-64 | CI `52181450580` Job `bootstrap (ubuntu-24.04)` und Dispatch `52186860685`: 91 Tests `OK` |
| Linux ARM64 | CI `52181450580` Job `bootstrap (ubuntu-24.04-arm)` und Dispatch `52186860685`: 91 Tests `OK` |
| Windows x86-64 | experimentell, ungeprüft |

`functional_parity` bleibt `false`, weil `docs/compatibility/parity.json` weiter `missing` enthält.

## Bekannte Lücken

- P00-Funktionsparität bleibt offen
- Windows x86-64 bleibt experimentell und ungeprüft
- GitHub-Actions `macos-15` blieb ohne Runner und endete `cancelled`
- REA R01–R21 sind nicht vollständig umgesetzt
- P16–P18 nutzen Prozessbrücken statt nativer ABI
- P19 MCP ist nur stdio
- P21 misst Original-Python und nicht den Blood-Port

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `release` kein bekannter Befehl war. Danach: `python3 -m unittest discover -s tests -p test_p22.py -v` und die volle Suite mit 91 Tests `OK`.

Eine leere Suite endet mit `BLOCKED`. Der Offline-Lauf verlangt, dass `original/` fehlt.

## Nächster Schritt

P23 Command Center bleibt optional. Ein erneuter `macos-15`-Lauf braucht einen verfügbaren GitHub-Runner.
