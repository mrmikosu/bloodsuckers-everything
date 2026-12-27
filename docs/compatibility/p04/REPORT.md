# P04 Runner

Stand: macOS 27.3 ARM64. Linux-Nachweis folgt über GitHub Actions nach Installation von `bubblewrap`.

## Umfang

- `bse exec --timeout N -- PROGRAM ARGS` kopiert `original/` nach `.bse/worktrees/` und startet das Programm in der Kopie
- macOS isoliert mit `sandbox-exec`: Schreibzugriff nur im Worktree, Netzwerk standardmäßig gesperrt
- Linux isoliert mit `bwrap`: Root nur lesend, Worktree beschreibbar, `--unshare-net`
- Timeout beendet den Kindprozess und meldet `DEADLINE`
- Testdaten werden nicht ausgewertet; eine `chmod`-Zeile ändert keine Rechte
- Fehlt die Isolation, bleibt `exec` mit `SANDBOX_UNAVAILABLE` blockiert
- `bse doctor` meldet die Isolation als `available`, wenn der Plattformisolator eine Netzprobe besteht

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `exec` ein unbekannter Befehl war. Danach: `python3 -m unittest discover -s tests -v` mit 41 Tests und `OK`. In `bse/` liefen `blood test`, `blood check`, `blood lint` und `blood build cli.main`.

Lokal auf diesem Mac: Original bleibt unverändert, Schreiben ins Original und Netzverbindung scheitern, T12 lässt `0644` unverändert, ein hängender Prozess endet mit `DEADLINE`.

## Nächster Schritt

P05 erste Referenz, sobald P03 und P04 auf den Pflichtplattformen belegt sind.
