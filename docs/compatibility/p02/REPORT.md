# P02 Projektkern

Stand: macOS 27.3 ARM64 und Linux x86-64. Das Produkt liegt unter `bse/`, damit `probe/p01` ein eigenes Blood-Paket bleibt.

## Umfang

- Workspace mit `core`, `config`, `registry` und `cli`
- Fehlercodes und CLI-Exitstatus aus dem Vertrag
- Registry für `init` und `doctor`; die Hilfe kommt aus dieser Tabelle
- `bse.yaml` wird gelesen und geprüft
- `bse init PATH` legt `original/`, `blood/`, `bse.yaml`, `bse.lock.json` und `.bse/state.sqlite` an
- `bse doctor` prüft Blood, Zword, Git, Clang, SQLite/FTS5 und die Projektkonfiguration

## Abnahme

- Zweiter `init`-Lauf lässt vorhandene Dateien unverändert
- Unbekannter Schlüssel `extra_flag` endet mit Exit 2 und nennt das Feld
- `execution.heartbeat_s` muss kleiner als die halbe Lease-Dauer sein

`doctor` meldet die Prozessisolation als `missing`, weil der Runner erst in P04 entsteht. Das blockiert den Exitstatus nicht.

Lokal auf macOS ARM64: `python3 -m unittest discover -s tests -v` mit 24 Tests und `OK`. In `bse/` liefen `blood test`, `blood check` und `blood build cli.main`; `bse --help` und `bse --version` antworteten. Dieselbe Suite lief auf GitHub Actions `ubuntu-24.04` mit 24 Tests und `OK`.

## Nächster Schritt

P03 Zustand und Speicher.
