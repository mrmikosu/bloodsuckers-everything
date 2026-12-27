# P06 Erster Blood-Port

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse bridge --unit gain.apply` erzeugt `blood/gain.apply` mit Paket, Signatur `gain.apply` und Treiber
- `bse build --unit gain.apply` kompiliert den Port nach `.bse/ports/gain.apply` mit eigenem `BLOOD_DB`
- `bse replay --unit gain.apply --port` und `bse diff --unit gain.apply --case ID --port` vergleichen den Port mit der Referenz
- `bse gate --unit gain.apply` spielt die Suite gegen den gebauten Port und meldet `PASS`
- Der Kontrollport, der nur Index 0 multipliziert, scheitert bei `[1]`

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `bridge` ein unbekannter Befehl war. Danach: `python3 -m unittest tests.test_p06 -v` mit 3 Tests und `OK`.

Der manuelle Port liefert `[1.0,-0.5]` ohne Modell. T24 besteht, wenn die korrekte Kontrollimplementierung alle anwendbaren Gates erfüllt.

## Nächster Schritt

P07 Analysegraph.
