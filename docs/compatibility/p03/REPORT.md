# P03 Zustand und Speicher

Stand: macOS 27.3 ARM64. BSE-005 lief zusätzlich auf GitHub Actions `ubuntu-24.04`, `ubuntu-24.04-arm` und `macos-15` in Lauf `52112075403`. Crash-Test, T21 und Restore sind lokal umgesetzt.

## BSE-005

- `bse init` legt `.bse/state.sqlite` mit Schema 001 an
- Tabellen aus Kapitel 7.1 und 7.3, `schema_version` ist `1`
- Objekte liegen unter `.bse/objects/<erste-zwei-Zeichen>/<digest>`
- Digest ist SHA-256 über die Dateibytes
- `bse object put FILE` schreibt das Objekt dauerhaft und bucht Referenz und Event in derselben Transaktion
- erneuter Import desselben Inhalts belegt nur ein Objekt

## Journal und Absturz

- `bse log` gibt das Journal als JSONL aus der Datenbank aus
- `BSE_CRASH_AFTER_PUBLISH=1` bricht nach der Dateiveröffentlichung und vor der Datenbankbuchung ab
- danach existiert die Objektdatei, aber weder Referenz noch Event
- ein späterer Import desselben Inhalts bucht genau ein Objekt und ein Event
- `bse doctor` meldet `STORE_ERROR`, wenn eine gebuchte Objektdatei fehlt

## T21 und Restore

- `bse cache put|get --adapter REV FILE` bindet den Cache an Adapterrevision und Quelldigest
- identischer Quelltext mit geänderter Adapterrevision ergibt `miss`
- `bse backup PATH` kopiert Datenbank, WAL-Dateien, Objekte und Cache
- `bse restore PATH` stellt diesen Stand wieder her und prüft die Objektreferenzen

## Abnahme bisher

Zuerst schlugen die neuen Tests fehl, weil `cache` und `backup` unbekannte Befehle waren. Danach: `python3 -m unittest discover -s tests -v` mit 36 Tests und `OK`. In `bse/` liefen `blood test`, `blood check`, `blood lint` und `blood build cli.main`.

## Nächster Schritt

Linux-Nachweis für Journal, T21 und Restore über CI. P04 Runner bleibt unabhängig startbar.
