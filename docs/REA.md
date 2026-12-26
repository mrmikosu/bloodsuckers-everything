# REA → Bloodsuckers Everything · 1.3

**Spezifikation und Backlog.** Grundlage sind [Tool-Familien](https://github.com/morluto/rea/blob/5c5cba46fd0308fa5a72d716cfd367c98ffca043/src/contracts/toolFamilyIds.ts), [Zuordnung](https://github.com/morluto/rea/blob/5c5cba46fd0308fa5a72d716cfd367c98ffca043/src/contracts/toolFamilies.ts) und [Verträge](https://github.com/morluto/rea/blob/5c5cba46fd0308fa5a72d716cfd367c98ffca043/src/contracts/toolContracts.ts) von morluto/rea. Alle 20 Familien und die Teilansicht views sind erfasst. [Maschinenlesbarer Plan](development/rea-plan.json) · [Statischer Namensindex mit 290 Kandidaten](development/rea-inventory.json).

Der Index erfasst direkt lesbare Namen aus TypeScript. Dynamische Registrierungen und Aliasse erfordern den Laufzeitabgleich. Kein Eintrag gilt dadurch als implementiert. Die endgültige Prüfung in P00 vergleicht den zur fixierten Revision generierten Produktkatalog samt CLI und Prompts mit dem Index. Pro Eintrag Herkunft, Vertrag, CLI-/MCP-Namen, Disposition, Test und Abweichungsgrund in parity.json festhalten. Jede unbekannte Operation bleibt eine offene Pflicht. Bei Versionswechsel nur das Delta erneut bewerten.

| REA | Ticket | Ziel | Funktionsumfang | Abnahme |
|---|---|---|---|---|
| direct | R01 | Zword | Symbol- und Funktionsinventar, Pseudocode, Instruktionen, Querverweise, Kommentare und Aliasnamen in lokaler Overlay-Datei | Eigene C-Fixture mit zwei Symbolen, Alias bleibt nach Reload erhalten |
| enhanced | R02 | Zword + Graph | Aufrufpfade, Typbefunde, Funktionsvergleich, Batchanalyse, Dispatch-Metadaten, Konfidenz und unbekannte Grenzen | Zwei Builds paaren, mehrdeutige Zuordnung bleibt offen |
| native | R03 | Zword + Import | Mach-O, PE, ELF, Sektionen, Debug-Metadaten, Initialisierung, Symbolabgleich, native UI-Aufzeichnungen und Laufzeitbelege | Eigenes Mach-O mit und ohne Symbole, richtige Slice und Adressräume |
| artifact | R04 | Parser | Container, Ressourcen, Desktop-Bundles, Manifest- und Builddaten, Herkunft, Formatvergleich, Versionen und Nebenartefakte | Verschachteltes Paket erkennt Objekte ohne Ausführung und begrenzt Entpackgröße |
| managed | R05 | Parser | .NET-Metadaten, IL, Typen, Abhängigkeiten, BAML, Protobuf, Feature-Inventar, gespeicherte .NET-Traces | Bekannte Assembly liefert erwartete Signaturen und Ressourcen |
| firmware | R06 | Parser | Offline-Inventar freigegebener Firmwareabbilder, Regionen, Dateisystemzuordnung und Provenienz | Testabbild mit abgeschnittener Region liefert partial |
| uefi | R07 | Parser | UEFI-Volumes, Dateiköpfe, Abschnitte und Hierarchie | Synthetische verschachtelte Abschnitte mit konsistenten Offsets |
| android | R08 | Parser | APK-Inventar, Manifest, Klassen, DEX-Methoden, Ressourcen und native Bibliotheken | Test-APK ordnet Methoden und Ressourcen richtig zu |
| pcap | R09 | Import | Bereinigte Testmitschnitte, Zeitachsen, Flüsse und Zuordnung zu Anwendungsfällen | Trace mit Lücke weist unvollständigen Fluss aus |
| flutter | R10 | Parser | Flutter-Assets, Paketmerkmale, Dart-Artefakte und Buildvarianten | Zwei eigene Builds unterscheiden geänderte Assets |
| frida | R11 | Import | Bereits aufgezeichnete Ereignisse eigener Testprogramme und statische Korrelation | Geordnete Ereignisse einem Build zuordnen, Zeitkonflikte markieren |
| apktool | R12 | Parser | Vorhandene dekodierte Ressourcen, XML, Zuordnung und Vergleich mit Paketbestand | Manifest-Reihenfolge ohne semantische Änderung bleibt gleich |
| jvm | R13 | Parser | JAR, Klassen, Methoden, Felder, Bytecode-Verweise und Debug-Informationen | Testklasse trennt überladene Methoden |
| jeb | R14 | Import | Vorhandene exportierte JVM- und Android-Befunde mit externen IDs erhalten | Zweiter Import bleibt idempotent, keine JEB-Installation |
| adb | R15 | Import | Eigene Emulator-Testberichte, App-Status, UI-Snapshots, bereinigte Logs | Snapshot einer Testsitzung mit gleicher App-Version verbinden |
| browser | R16 | Replay | Lokale HTML-, DOM-, HAR- und Playwright-Snapshots, Szenarien, Navigation und sichtbare Zustände | Offline-Szenario unterscheidet geänderten Antwortinhalt trotz Status 200 |
| electron | R17 | Parser | ASAR-Inventar, Main-, Preload- und Renderer-Module, Assets und IPC-Verträge | Fixture bildet zwei IPC-Endpunkte und Zuordnung ab |
| javascript-runtime | R18 | Import | Protokollierte JavaScript-Ereignisse, Modulauflösung, Source Maps und Ereigniskorrelation | Bundlestelle auf Ursprungsmodul zurückführen |
| application | R19 | BSE Core | Analyseoptionen, Umgebungsdiagnose, Desktop-Builds, JS-Bundles, Modulgraph, Wiederherstellungsplan, Vergleich von Funktionen und Verhalten | Profilwechsel invalidiert ausschließlich abhängige Befunde |
| session | R20 | BSE Core | Öffnen, Schließen, Speichern, Reset, Evidence-Bundles, Suche, Vergleich, offene Fragen, Abbruch, Fortschritt und Wiederaufnahme | Abbruch während Import lässt altes Bundle konsistent |
| views | R21 | BSE Core | Paginierte Kurz- und Detailansichten über unveränderliche Evidence-IDs, Export und kompakte Schemata | Zwei Seiten ohne Duplikate, veralteter Cursor scheitert |

## Zusätzliche Formate R04

- Bibliotheken und Buildsysteme umfassen Cargo, Go, Rust, Maven/Gradle, NuGet, Python Wheels/PYC, Debian-Pakete, VSIX, OCI und Signaturmetadaten.
- Weitere Formate umfassen WASM, GPU-Kernelmetadaten, Modellinventare, IL2CPP, LabVIEW, BEAM, V8-Codecache, SQLite, EVM- und Solidity-ABI-Deklarationen, Quellenzuordnung und API-Verträge.
- Offline-Daten umfassen EVTX, NetTrace, gespeicherte Signal- und Messdaten, freigegebene Klassifikationsbefunde, Property Lists, Interface Builder, Asset-Kataloge und Archive. Pro Format gelten eigene Größen-, Tiefen- und Laufzeitgrenzen. Kein Start eingebetteter Programme.

## Vertrag und Reihenfolge

1. P00 inventarisiert die Quelle. Nach P03 zuerst R20 und R21 umsetzen. Danach P08 mit R01–R03 und R19 verbinden. Parser und Importer ab P09 entlang der betroffenen Zielprojekte ergänzen. R16–R18 mit P15 und P16 prüfen. P19 erzeugt die MCP-Ansichten. P21 führt die Nachweise zusammen.
2. Geplante CLI-Familie: `bse evidence import --artifact ID --family NAME`, `bse evidence list`, `bse evidence show ID`, `bse evidence compare A B`, `bse evidence export ID`, `bse evidence unknowns`, `bse evidence resume ID`. Analog zur Registry werden daraus bse_evidence_import usw. Schreibvorgänge erfordern W und registrierte Ressourcen. Keine freien Dateipfade über MCP.
3. Jede Antwort liefert family, adapter_revision, snapshot_id, object_id, source_range, observed, inferred, unknowns, coverage, redactions und next_cursor. Status complete, partial, unsupported oder failed. Zeitzonen, Adressraum, Byte- und UTF-16-Offsets explizit unterscheiden. Ressourcen- und Paketlimits vorab prüfen.
4. Signatur, Name, Struktur und Verhalten zum Paaren von Funktionen getrennt bewerten. Unsichere Paare offen lassen. Aliasse, Notizen und korrigierte Typen in einer versionierten Überlagerung führen. Ein Rekonstruktionsbericht trennt Beobachtungen, Hypothesen und bestandene Testfälle.
5. Pro Zeile einen korrekten Fall, eine beschädigte Eingabe, einen Abbruch und einen Export/Import-Rundlauf vorsehen. Jede externe Providerfunktion erhält eine eigene Entscheidung. Import vorhandener Aufzeichnungen belegt keine Gleichwertigkeit mit aktiver Live-Erfassung.

## Abgrenzung

Provider-spezifische Installation, Sitzungen und Steuerbefehle für Ghidra, Hopper, IDA, Cutter, JEB und andere konkurrierende native Analyseumgebungen entfallen. Zword ist das einzige native Backend. REA selbst wird nicht als Server installiert. Bei Laufzeitanalyse gelten eigene instrumentierte Testprogramme und bereinigte Offline-Exporte als Eingabe. Eingriffe in fremde Prozesse, invasive Geräteaktionen und die Umgehung technischer Schutzmaßnahmen sind kein Bestandteil dieses Workspace. Nicht unterstützte Vorgänge ausdrücklich als Lücke ausweisen. Keine pauschale Funktionsparität behaupten.
