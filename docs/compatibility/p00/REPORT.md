# P00 Referenz einfrieren

Stand: macOS 27.3 ARM64. Referenz ist der gebaute Checkout, nicht das spätere Tag `v6.4.0`.

## Referenz

| Feld | Wert |
|---|---|
| Quelle | erkamyaman/rust-anything |
| Revision | `91f5989c34d030e5924d5f39fd864cf651ef81e4` |
| Version der Binary | `rust-anything 6.4.0` |
| Binary SHA-256 | `cead7d080e9903a01d877a67624ef0eaedda61b4fc2a257eeb600df6f9785ed8` |
| Öffentliche Blattoperationen | 57 |
| REA-Namenskandidaten | 290, Revision `5c5cba46fd0308fa5a72d716cfd367c98ffca043` |

`v6.4.0` zeigt auf `fd46a0fc8378563295dc6b7ce59103c4155fb5c5`. Der Lock-Pin liegt 272 Commits danach. Deshalb gilt der gebaute Pin, nicht das Release-Archiv.

## Hilfe und Matrix

`help.json` enthält die rekursiv gelesene `--help`-Ausgabe. `docs/compatibility/parity.json` hat je Operation, Sprache und Plattform eine Zeile. BSE-Status ist `missing`, solange das Produkt fehlt. Sprachverbote der Referenz (`shadow`, `profile`) sind `not_applicable`. Linux-Zeilen sind `missing`, weil dieser Lauf nur macOS ARM64 ausgeführt hat.

Ungepinnte Vergleiche (`--require-revision main`) enden mit `unpinned comparison is not reproducible`.

## Proben auf diesem Host

- `doctor` Exit 1: Agent-Registrierung fehlt. Es wurde kein globales MCP und kein `setup --agent` ausgeführt.
- Optionale Lücken: Ruby 2.6, `kotlinc`, `dotnet`, `pwsh`, `wasm-bindgen`, Android NDK.
- MCP der Referenzbinary antwortete mit 41 Tools.
- `selftest --lang ts --only hard-coded-table --only good-port`: der hartcodierte Port wurde von `gate: literals` gefangen, der korrekte Port bestand.

## Nächster Schritt

P01 ist auf macOS ARM64 und Linux x86-64 belegt. Die Linux-Zeilen der Referenzmatrix bleiben `missing`, bis derselbe Rust-Anything-Pin auf einem Linux-Host die Hilfekatalogprobe ausführt.
