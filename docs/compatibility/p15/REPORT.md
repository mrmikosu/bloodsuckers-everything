# P15 HTTP-Gesamtmigration

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- eigenes lokales HTTP-Fixture `tests/fixtures/http_demo/server.py`
- `bse app capture|replay|write` gegen `127.0.0.1`
- T15: HTTP 200 mit verändertem Nutzdatenfeld erzeugt `DIFF_FAILED`
- derselbe Schreibauftrag wird nur einmal ausgeführt
- die Reihenfolge `write,read` scheitert mit `BLOCKED`

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `capture`, `write` und `replay` unbekannte App-Operationen waren. Danach: `python3 -m unittest tests.test_p15 -v` mit 3 Tests und `OK`.

## Nächster Schritt

P16 Brücken I.
