# P07 Analysegraph

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse analyze` liest Python-AST aus `original/`, speichert Inventar, Einheiten und offene Pflichten
- Rekursive Aufrufgruppen werden zu einer Migrationseinheit verdichtet
- `bse plan` gibt die Einheiten in stabiler Reihenfolge aus, Blätter zuerst
- T01: zweimal analysieren liefert dieselbe Planreihenfolge ohne Modell
- T16: `even`/`odd` bilden eine planbare Einheit
- `bse profile -- PROGRAM ARGS` misst einen isolierten Originallauf
- `bse worth-it` meldet `unbekannt`, solange Laufzeitanteil und Beschleunigung fehlen

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `analyze` ein unbekannter Befehl war. Danach: `python3 -m unittest tests.test_p07 -v` mit 3 Tests und `OK`.

## Nächster Schritt

P08 Zword. P06-CI auf macOS 15 war zum Zeitpunkt dieses Berichts noch in der Warteschlange.
