# P14 CLI-Gesamtmigration

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse app front-door|fallback|handoff|lift`, `enable`, `drift` und `rollback`
- T06: ein verbleibender Fallback lässt Release-G9 scheitern
- T07: ein geändertes Original erzeugt `DRIFT` und lässt die Baseline unverändert
- T14: Handoff in beide Richtungen
- T18: ein isolierter Release scheitert, wenn der Port das Original nachliest
- T25: Replay des Ports ohne `original/`
- T30: Rollback bei lokaler Zieländerung meldet `CONFLICT` und erhält die Nutzeränderung

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `app`, `enable`, `drift` und `rollback` unbekannte Befehle waren. Danach: `python3 -m unittest tests.test_p14 -v` mit 6 Tests und `OK`.

## Nächster Schritt

P15 HTTP-Gesamtmigration.
