# P01 Blood-Prototyp

Stand: macOS 27.3 ARM64 und Linux x86-64.

## Compiler

| Feld | macOS ARM64 | Linux x86-64 |
|---|---|---|
| Version | `blood 0.0.24` | `blood 0.0.24` |
| Store | `#e480e909` | `#e480e909` |
| Binary SHA-256 | `18d0656a4d78e459193b85099d68138313fe48c24ee2c2792162dc885c24fa2c` | `d3a0e24a5fc91c127fc4adf8ea4be7aa233795ffec217e6ed886522de62c35c9` |
| Lock-Archiv | `092cfc0b1a1b47b59e237d0ccf419a0c39ccc57e2f88b348fea947490574fac7` | `e17a873659d8efbc8b772a50fdfda5d4caa34918f03d69b7bbc519028aceda94` |

`BLOOD_DB` liegt außerhalb des Checkouts. Blood weist einen Store im Checkout zurück.

Vor dem Lauf braucht `probe/p01` einmal `blood pkg fetch`. Ohne die Provenienzquittung für `bsqlite` lehnt der Compiler das Lockfile ab.

## Proben auf macOS ARM64

Paket: `probe/p01`.

- Hello-CLI: `hello from p01`
- JSONL: gültige Nachricht `call_1` läuft durch; `{not-json` endet mit Exit 2
- Datei: Rundlauf einer Testdatei
- Prozessabbruch: `/bin/sleep 30` mit 2 s Budget, Ausgabe `aborted`, kein Restprozess
- SQLite: `sql.tx_write` rollt nach `sql.Error.Internal` zurück; FTS5 `MATCH` findet `probe token`
- C-ABI über `bse_invoke_v1`: leerer Puffer Status 0, exakter Puffer Status 0, zu kleiner Puffer Status 1, Wiederholung ohne zweite Ausführung

T20: `python3 tools/p01/pin.py` bestätigt `0.0.24`; `--expect-version 0.0.0` endet mit `toolchain change blocked`.

T29: zu kleiner ABI-Puffer liefert Status 1 und die benötigte Länge; der Shim speichert das Ergebnis und spielt es ohne zweiten Blood-Aufruf erneut aus.

## Proben auf Linux x86-64

Host: GitHub Actions `ubuntu-24.04`, Kennung `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39`, Clang 18.1.3. Beleg: Lauf `52066449026`, Job `bootstrap (ubuntu-24.04)`.

Dieselben Proben wie auf macOS ARM64 sind bestanden, einschließlich T20 und T29. `tools/p01/abi.py` baut die C-Bibliothek als `.so`. `python3 -m unittest discover -s tests -v` lief dort mit 24 Tests und `OK`.

## Nächster Schritt

P02 Projektkern: `bse init` und `bse doctor`.
