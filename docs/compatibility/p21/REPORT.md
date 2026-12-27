# P21 Leistungsprüfung

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse bench --unit gain.apply` misst Kaltstart und warme Originaläufe
- Rohwerte, Median, p95 und Batchgrößen `1,2,4,8` stehen im JSON
- fehlende Kosten stehen als `unknown`, nicht als Null
- `--matrix` nennt die Plattformzeilen für macOS ARM64 und Linux

## Abnahme

Zuerst schlug der neue Test fehl, weil `bench` kein bekannter Befehl war. Danach: `python3 -m unittest discover -s tests -p test_p21.py -v` und die volle Suite mit 89 Tests `OK`.

## Nächster Schritt

P22 Freigabe.
