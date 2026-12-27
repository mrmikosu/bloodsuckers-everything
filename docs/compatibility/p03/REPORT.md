# P03 Zustand und Speicher

Stand: macOS 27.3 ARM64. BSE-005 ist umgesetzt. Crash-Test, T21 und Restore bleiben offen.

## BSE-005

- `bse init` legt `.bse/state.sqlite` mit Schema 001 an
- Tabellen aus Kapitel 7.1 und 7.3, `schema_version` ist `1`
- Objekte liegen unter `.bse/objects/<erste-zwei-Zeichen>/<digest>`
- Digest ist SHA-256 über die Dateibytes
- `bse object put FILE` schreibt das Objekt dauerhaft und bucht die Referenz
- erneuter Import desselben Inhalts belegt nur ein Objekt

## Abnahme BSE-005

Lokal: `python3 -m unittest tests.test_p03 -v` mit 4 Tests und `OK`. In `bse/` liefen `blood test`, `blood check`, `blood lint` und `blood build cli.main`. Die Gesamtsuite lief mit 31 Tests und `OK`.

## Nächster Schritt

Eventjournal, Crash-Test zwischen Datei und Datenbank, T21 und Restore.
