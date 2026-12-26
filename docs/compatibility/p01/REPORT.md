# P01 Blood-Prototyp

Stand: macOS 27.3 ARM64. Linux x86-64 wurde auf diesem Host nicht ausgeführt.

## Compiler

| Feld | Wert |
|---|---|
| Version | `blood 0.0.24` |
| Store | `#e480e909` |
| Binary SHA-256 | `18d0656a4d78e459193b85099d68138313fe48c24ee2c2792162dc885c24fa2c` |
| Lock-Archiv | `092cfc0b1a1b47b59e237d0ccf419a0c39ccc57e2f88b348fea947490574fac7` |

`BLOOD_DB` liegt außerhalb des Checkouts unter `$HOME/.cache/bse/…/blood-db`. Blood weist einen Store im Checkout zurück.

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

## Linux x86-64

Nicht ausgeführt. Auf diesem Mac läuft kein Docker-Daemon, es gibt keine Lima-Instanz und kein `qemu-system-x86_64`. Die Linux-Zeilen bleiben offen.

## Nächster Schritt

P01 bleibt offen, bis derselbe Pin auf Linux x86-64 dieselben Proben besteht. Danach P02.
