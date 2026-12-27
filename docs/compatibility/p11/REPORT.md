# P11 Budget und Kontext

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse context --unit ID [--adapter REV]` baut ein Kontextpaket mit sichtbaren Fall-IDs
- `bse budget reserve|abort|settle|status` bucht Tokenreservierungen atomar
- T08: zwei Worker können das Restbudget nicht gemeinsam überschreiten
- T13: strikter Modus stoppt eine API-Anfrage ohne Verbrauchsgrenze
- T21: ein geänderter Adapter invalidiert den Kontextcache bei identischer Quelle
- T23: ein Abbruch lässt die Reservierung bis zum Abgleich gebunden
- Verdeckte Fälle erscheinen nicht im Kontextpaket

## Abnahme

Zuerst schlugen die neuen Tests fehl, weil `context` und `budget` unbekannte Befehle waren und `task run --adapter api` ohne Deckel durchlief. Danach: `python3 -m unittest tests.test_p11 -v` mit 6 Tests und `OK`.

## Nächster Schritt

P12 Einzelagent.
