# P13 Schwarm

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse swarm start --workers 4` startet mindestens vier simulierte Worker
- Leases tragen Worker und Epoche; eine verspätete Epoche wird mit `STALE_LEASE` abgewiesen und die Nutzung verbucht
- überlappende Schreibpfade erzeugen `CONFLICT`
- das Integrationsjournal erkennt einen Commit nach Absturz und wiederholt ihn nicht
- T08 und T23 gelten weiter über das gemeinsame Budgetjournal

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `swarm` ein unbekannter Befehl war. Danach: `python3 -m unittest tests.test_p13 -v` mit 5 Tests und `OK`.

## Nächster Schritt

P14 CLI-Gesamtmigration.
