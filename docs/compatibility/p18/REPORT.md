# P18 Brücken III

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse bridge --unit gain.apply --kind php|csharp|powershell|swift`
- `--check` rechnet `[0.5,-0.25]*2` und prüft `[1.0,-0.5]`
- `--optional` lässt den Faktor weg und nutzt den sprachlichen Default `2.0`
- `--error` verlangt `TypeError` / `invalid_factor`
- `--broken` lässt die Prüfung scheitern

## Abgleich mit P00

P00 `doctor` auf diesem Host: PHP und Swift vorhanden, `dotnet` und `pwsh` fehlten. Für P18 wurden Homebrew `dotnet` 11.0.101 und `pwsh` 7.7.1 lokal ergänzt. C# parst und schreibt Zahlen invariant, weil der Host `de_DE`-artige Dezimaltrennung nutzt.

Ubuntu-CI `52175178393` scheiterte, weil der Swift-Treiber nur `import Darwin` enthielt. macOS-CI `52176386637` konnte `./gain` nach `swiftc` nicht starten. Der Treiber importiert Darwin oder Glibc bedingt und startet das Binary über den aufgelösten Pfad.

## Abnahme

Zuerst schlug der neue Test fehl, weil `php` kein bekannter Bridge-Kind war. Danach: `python3 -m unittest discover -s tests -p test_p18.py -v` und die volle Suite mit 86 Tests `OK`.

Nach dem CI-Befund schlug der ergänzte Test fehl, weil `gain.swift` kein `Glibc` enthielt. Danach: `python3 -m unittest discover -s tests -p test_p18.py -v` und die volle Suite mit 89 Tests `OK`.

## Nächster Schritt

P19 MCP und Bedienung.
