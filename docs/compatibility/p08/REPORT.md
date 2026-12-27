# P08 Zword

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- Eigenes C-Fixture `tests/fixtures/native_probe/probe.c` mit der Referenzfunktion `bse_probe`
- `bse native lookup|inspect|sweep|page` ruft die JSON-CLI von Zword auf
- Lookup findet `bse_probe` (Mach-O: `_bse_probe`), die erfundene Suche bleibt leer
- Inspect liefert die Referenz `a + 13` als `0xd`
- T02: ein begrenzter Sweep lässt eine offene Lücke, Resume setzt ohne doppelte Namen fort
- T27: ein ungültiger Sweep-Cursor scheitert ohne fremde Treffer

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `native` ein unbekannter Befehl war. Danach: `python3 -m unittest tests.test_p08 -v` mit 3 Tests und `OK`.

## Nächster Schritt

P09 Verifikation.
