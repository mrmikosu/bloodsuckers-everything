# P09 Verifikation

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse fuzz --unit ID --seed N --cases N` erzeugt verdeckte `gain.apply`-Fälle und speichert sie in der Partition `hidden`
- `bse cases --unit ID --stats` zählt sichtbare und verdeckte Fälle ohne verdeckte Erwartungen
- `bse verify --scope unit --unit ID` prüft sichtbare und verdeckte Fälle gegen den Port
- `bse mutate --unit ID` ersetzt die Multiplikation durch eine Addition und verlangt, dass die Suite den Mutanten erkennt
- T04: ein Port, der nur das sichtbare Ergebnis `[1.0,-0.5]` fest einträgt, scheitert an G4

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `fuzz` und `mutate` unbekannte Befehle waren. Danach: `python3 -m unittest tests.test_p09 -v` mit 3 Tests und `OK`.

T03, T05, T19 und T24 bleiben über die bestehenden P05- und P06-Tests abgedeckt.

## Nächster Schritt

P10 Agentenprotokoll.
