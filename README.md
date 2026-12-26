# Bloodsuckers Everything

**Entwicklungsworkspace 1.3 · Linux x86-64 / ARM64 · macOS 15+ Apple Silicon**

BSE soll bestehende Software in überprüfbaren Einheiten nach Blood migrieren. Dieser Workspace liefert die Entwicklungsumgebung, den Installer für die nativen Werkzeugpakete, den Plan und die Agentenanweisungen. Die eigentliche BSE-Anwendung, ihr eigener MCP-Server und die REA-Adapter entstehen erst in den Arbeitspaketen.

[Technische Spezifikation](Bloodsuckers_Everything_Technische_Spezifikation.md) · [REA-Matrix](docs/REA.md) · [Arbeitsplan](docs/development/plan.json) · [Lizenzen](#herkunft-und-lizenzen)

## Schnellstart unter Linux

Vorausgesetzt sind Bash, Git, curl, Python 3.11+ mit SQLite/FTS5, Clang ab 16 und ein natives glibc-System ab 2.34. Für x86-64 wird eine moderne CPU mit x86-64-v3 empfohlen. Für ARM64 ist ein aktueller Prozessor mit Dot-Product-Unterstützung vorgesehen. Alpine/musl, 32 Bit und Intel-Macs sind nicht freigegeben.

**Debian 13 oder Ubuntu 24.04** · Pakete über die Systemverwaltung installieren. Das Setup selbst ohne sudo ausführen.

```bash
sudo apt update
sudo apt install git curl ca-certificates python3 clang build-essential
cd Bloodsuckers-Everything
bash start.sh codex --plan
bash start.sh codex --apply
```

Ersetze codex bei Bedarf durch cursor, antigravity-cli oder antigravity-app. Auf einem Server ohne grafische Oberfläche bietet sich ein installierter CLI-Client an. Das Setup installiert keinen Editor. Bei reinem SSH-Betrieb muss der Client auf den selben Host und dieselben absoluten Pfade zugreifen können. Die erste Hostprüfung endet bei Erfolg mit **Exit 7** für die ausstehende Bestätigung im Editor. Weiter mit [Clientprobe](#clientprobe-zum-einfügen). Für jedes neue Terminal im Projektstamm `source ./env.sh` verwenden. Bei ausschließlich versioniertem Clang ggf. vorher `export BLOOD_CC="$(command -v clang-19)"` setzen.

### Downloads und Offline-Betrieb

Die GitHub-Fassung enthält keine ausführbaren Fremdpakete. Der erste Apply-Lauf lädt die beiden passenden Release-Archive über HTTPS von GitHub, prüft SHA-256 und extrahiert sie ausschließlich unter .bse-dev. Ein vorhandener geprüfter Stand benötigt keinen erneuten Download. Je Plattform etwa 175–185 MB Download einplanen. Für Offline-Installationen beide im [Lockfile](docs/development/toolchain.lock.json) genannten Dateien für denselben Plattformschlüssel unter ihrem Originalnamen in vendor/ ablegen und `export BSE_OFFLINE=1` setzen. Lokale Archive werden von Git ignoriert.

## Schnellstart auf dem Mac

1. ZIP mit dem macOS-Archivierungsprogramm entpacken. Den vollständigen Ordner **Bloodsuckers-Everything** an seinen endgültigen Platz verschieben, beispielsweise nach ~/Developer. Den Ordner nicht direkt aus dem Archiv starten.
2. Prüfe im Terminal mit `uname -m`, `sw_vers -productVersion`, `xcode-select -p` und `python3 --version` die Voraussetzungen. Erwartet werden arm64, macOS ab 15, die Apple Command Line Tools und Python ab 3.11 mit FTS5. Falls nötig `xcode-select --install` ausführen und [Python für macOS](https://www.python.org/downloads/macos/) installieren. Bei eingerichtetem Homebrew ist `brew install python` eine Alternative. Verwende ein natives Terminal ohne Rosetta.
3. **Start.command** öffnen oder im Terminal im entpackten Ordner `bash Start.command` ausführen. Client wählen und den Änderungsplan prüfen. Vorhandene Installationen außerhalb des Workspace bleiben erhalten. Die erste Extraktion kann etwas dauern. Bei einer macOS-Sicherheitsmeldung Herkunft und Signatur prüfen. Keine globalen Sicherheitsfunktionen deaktivieren.
4. Den kompletten Ordner im gewählten Client öffnen und dessen MCP-Server neu laden. Bei Antigravity App zuerst die Importanleitung unten beachten. Die erste Probe endet absichtlich mit **pending / Exit 7**, wenn der Host bereit ist und die Clientbestätigung fehlt. Bei **blocked / Exit 6** den ersten fehlgeschlagenen Test im Bericht beheben.
5. Die folgende Clientprobe ausführen, anschließend den passenden Masterprompt aus dem Ordner [prompts](prompts/) als Auftrag senden. Auf einem M4 mit 16 GB zunächst mit einem lokalen Modellslot arbeiten.

### Clientprobe zum Einfügen

> Prüfe den Workspace vor der Implementierung. Lies AGENTS.md. Ermittle die aktiven Projekt-Skills und ihre Pfade. Lies über bse-workspace die Kennung aus .bse-dev/challenge.json. Rufe im aktuellen Client über den Server bse-zword-dev das Tool find_function für path "probe" und name "bse_probe" auf. Falls erforderlich verwende "_bse_probe". Prüfe anschließend, dass ein frei erfundener Symbolname keinen passenden Treffer ergibt. Zeige mir Kennung, aktive Skillpfade, tatsächlichen Toolnamen und Ergebnis. Ändere keine Dateien, bestätige nichts selbst und beginne noch nicht mit der Implementierung.

Die Kontrolle unterscheidet den direkten Prozessaufruf des Bootstrap-Skripts von der tatsächlichen Einbindung in den Editor. Bei erfolgreicher Prüfung im Terminal des Projektordners den Clientnamen und die zurückgemeldete Kennung einsetzen. Die Kennung ist eine **manuelle Bestätigung**, kein kryptografischer Beweis für einen erfolgreichen Toolaufruf.

```bash
source ./env.sh
python3 tools/bootstrap/probe.py --client cursor --phase W00 --json --confirm KENNUNG
```

Der Abschlussbericht liegt in `.bse-dev/evidence/<client>.json`. Erst bei pass den Entwicklungsauftrag starten. In neuen Terminals `source ./env.sh` aus dem Workspace-Stamm aufrufen. Bei geänderten Werkzeugen oder Clientwechsel erneut prüfen. Für jeden weiteren Worktree einen eigenen BLOOD_DB-Pfad verwenden.

## Clients

| Auswahl | Profil und lokale Konfiguration | Startauftrag |
|---|---|---|
| 1 · Cursor | cursor · .cursor/mcp.json und .cursor/rules/bse.mdc | [Cursor](prompts/cursor.md) |
| 2 · Codex | codex · .codex/config.toml und AGENTS.md | [Codex](prompts/codex.md) |
| 3 · Antigravity CLI | antigravity-cli · .agents/mcp_config.json | [Antigravity](prompts/antigravity.md) |
| 4 · Antigravity App | antigravity-app · .bse-dev/local/antigravity-import.json | [Antigravity](prompts/antigravity.md) |

Die gemeinsamen Skills liegen unter .agents/skills. Enthalten sind blood, zword, bse-workspace, bse-ticket, bse-verify, bse-zword, bse-rea und bse-context. Für die App nur den Eintrag bse-zword-dev aus der erzeugten Importdatei im MCP-Manager ergänzen. Das Skript überschreibt keine globale Gemini-Konfiguration. Konfigurationen werden erst nach dem Entpacken mit den absoluten lokalen Pfaden erzeugt. Beispiele liegen unter [tools/bootstrap/clients](tools/bootstrap/clients/). Bei einer Verschiebung zuerst den alten Eintrag zurücknehmen und am neuen Ort erneut einrichten.

Die drei Editoren, Benutzerkonten, Modellgewichte und API-Zugänge werden nicht mitgeliefert. Für W00 sind keine zusätzlichen Marketplace-Plugins erforderlich. Der Client muss lokale Dateien, Terminal, Projekt-Skills und MCP unterstützen. Codex kann eine Vertrauensentscheidung für das Projekt verlangen. Mit macOS ausgelieferte Werkzeuge, spätere Sprachlaufzeiten und Rust Anything für P00/P21 sind getrennte Abhängigkeiten. Nach dem ersten Setup liegen die Archive lokal vor. Clientanmeldung, Modellaufrufe und spätere Build-Abhängigkeiten können Netzwerkzugriff erfordern.

## Betrieb und Wiederherstellung

```bash
python3 tools/bootstrap/prepare.py --client codex --plan
python3 tools/bootstrap/prepare.py --client codex --apply
python3 tools/bootstrap/probe.py --client codex --phase W00 --json
python3 -m unittest discover -s tests -v
```

- Für ein neues lokales Git-Repository optional im entpackten Stamm `git init` ausführen. Keine Credentials einchecken. Die Archive werden bewusst nicht eingecheckt.
- Bei einer geänderten MCP-Datei wird die Backup-ID ausgegeben. `python3 tools/bootstrap/prepare.py --client codex --restore BACKUP_ID` stellt nur die zugehörige Datei wieder her, sofern sie seither unverändert ist. App-Import manuell entfernen. Backups unter .bse-dev können vertrauliche bestehende Einstellungen enthalten. Diesen Ordner weder teilen noch einchecken.
- Bei fehlerhafter JSON- oder TOML-Syntax stoppt das Setup. JSON mit Kommentaren zuerst sichern und den Eintrag bei Bedarf manuell ergänzen. Bei bestehenden abweichenden Server-IDs keine automatische Überschreibung.
- Das Skript prüft die Archive gegen [toolchain.lock.json](docs/development/toolchain.lock.json). Bei Prüfsummenfehlern die unveränderten Originalarchive aus den dort verlinkten Releases neu beziehen. Die Integritätsprüfung ersetzt keine unabhängige Signaturprüfung.
- Für die Wiederaufnahme [resume.md](prompts/resume.md) verwenden. Der kompakte Ticketmodus steht in Kapitel 27.5. Ein erfolgreicher Host-Test sagt noch nichts über die Güte eines eingesetzten Sprachmodells aus.

## Umfang und Grenzen

Die [REA-Matrix](docs/REA.md) enthält 20 Werkzeugfamilien und views. 290 statisch ermittelte Namenskandidaten dienen als Arbeitsgrundlage für den vollständigen Abgleich. Funktionen mit konkurrierenden nativen Analyseanbietern werden auf Zword abgebildet oder als nicht unterstützt markiert. Laufzeitspuren werden als autorisierte Aufzeichnungen behandelt. REA-Liveinstrumentierung und invasive Gerätezugriffe sind nicht eingebaut. Für den BSE-MCP entsteht in P19 eine eigene Registrierung. Keine Parität vor bestandenen Vergleichstests beanspruchen.

Der vorliegende Hosttest unter Linux prüft Paketintegrität, Extraktion, Konfigurationszusammenführung, Wiederholung, Restore, JSON und MCP-Kommunikation mit einem Testprozess. Auf Debian 13 mit x86-64 und Clang 19 wurden außerdem alle acht Hostproben einschließlich Blood-Build und echter Zword-MCP-Abfrage bestanden. macOS und ARM64 sowie die tatsächliche Clientanbindung müssen separat geprüft werden. Blood ist eine frühe Entwicklungsversion. Nur eigene oder ausdrücklich autorisierte Artefakte in den Projektbereich übernehmen.

## Veröffentlichung auf GitHub

Das entpackte Verzeichnis selbst ist die Repository-Wurzel. Git nimmt auch versteckte Projektdateien wie .agents und .github auf. Vor dem ersten Commit die vorgemerkten Dateien kontrollieren. Die folgenden Befehle setzen ein neues, leeres Remote-Repository voraus. REPO_URL durch dessen tatsächliche Adresse ersetzen.

```bash
git init -b main
git add .
git diff --cached --stat
git status --short
git commit -m "Bloodsuckers Everything 1.3 – Linux and Apple Silicon workspace"
git remote add origin REPO_URL
git push -u origin main
```

[GitHub Actions](.github/workflows/workspace.yml) prüft Linux x86-64, Linux ARM64 und macOS 15, sofern die Runner verfügbar sind. Der Workflow bestätigt keinen Editorzugriff. Die Datei SHA256SUMS deckt den ausgelieferten Quellstand ab. Nach bewussten Änderungen vor dem Commit mit `python3 tools/checksums.py` aus dem Git-Stamm neu erzeugen und erneut vormerken. Den eigenen Quellcode erst nach Wahl einer geeigneten Projektlizenz als Open Source kennzeichnen.

## Herkunft und Lizenzen

| Projekt | Fassung und Verwendung | Lizenz und Hinweise |
|---|---|---|
| [Blood · Anomaly](https://github.com/anomalyco/blood/releases/tag/v0.0.24) | v0.0.24, plattformabhängiger Release-Download und offizieller Skill mit Beispielen | [MIT](licenses/blood-LICENSE) · [Drittanbieter](licenses/blood-THIRD-PARTY-NOTICES.md) · [Unicode](licenses/blood-UNICODE-LICENSE.txt) |
| [Zword · sai2fast](https://github.com/sai2fast/zword/releases/tag/v0.2.5) | v0.2.5, plattformabhängiges Archiv mit CLI, MCP und offiziellem Skill | [Apache-2.0](licenses/zword-LICENSE) · [Drittanbieter](licenses/zword-THIRD-PARTY-NOTICES.txt) |
| [Rust Anything · Erkam Yaman](https://github.com/erkamyaman/rust-anything/tree/91f5989c34d030e5924d5f39fd864cf651ef81e4) | Referenz für Migration und Abnahme, kein ausgeliefertes Programm | [MIT](licenses/rust-anything-LICENSE) |
| [Reverse Engineer Anything · morluto](https://github.com/morluto/rea/tree/5c5cba46fd0308fa5a72d716cfd367c98ffca043) | Referenz für Funktionsmatrix und Namensindex, kein ausgeliefertes Programm | [MIT](licenses/rea-LICENSE) · [externe Bestandteile](https://github.com/morluto/rea/blob/5c5cba46fd0308fa5a72d716cfd367c98ffca043/THIRD_PARTY_NOTICES.md) |

Die Archive werden beim Setup in .bse-dev/downloads/ zwischengespeichert oder aus vendor/ gelesen. Ihre enthaltenen Hinweise und Lizenzen bleiben maßgeblich. Die Blood-Skill-Dateien entsprechen dem [Release-Stand](https://github.com/anomalyco/blood/tree/41b020de0f8213cccfbd1d538d937ca0eb4b9c1a/skills/blood). Der Zword-Skill stammt aus dem ausgelieferten Archiv. Die Lizenztexte der Referenzprojekte gelten nur für deren jeweilige Bestandteile. Für eigene BSE-Dateien ist noch keine öffentliche Lizenz festgelegt. Vor Weiterverteilung die Lizenzentscheidung dokumentieren. Keine Zugehörigkeit zu oder Unterstützung durch die genannten Anbieter wird behauptet.

**Integrationsdokumentation** · [Cursor](https://cursor.com/docs/rules) · [Codex MCP](https://developers.openai.com/codex/mcp/) · [Antigravity](https://antigravity.google/docs/mcp/) · [Model Context Protocol](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)
