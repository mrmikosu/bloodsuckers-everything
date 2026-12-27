# P19 MCP und Bedienung

Stand: macOS 27.3 ARM64. Linux folgt über GitHub Actions.

## Umfang

- `bse mcp --transport stdio` spricht JSON-RPC mit Content-Length
- Tools: `bse_task`, `bse_write`, `bse_result`, `bse_enable_writes`
- Schreibrechte sind sitzungsweise gesperrt, bis `bse_enable_writes` sie freigibt
- T17: CLI- und MCP-Task liefern dieselben Schlüssel und Pflichten
- T22: derselbe `request_id` liefert dieselbe `result_id`
- T27: veralteter Cursor ergibt `STALE_CURSOR` ohne fremde Daten

## Abnahme

Zuerst schlug der neue Test fehl, weil `mcp` kein bekannter Befehl war. Danach: `python3 -m unittest discover -s tests -p test_p19.py -v` und die volle Suite mit 87 Tests `OK`.

## Nächster Schritt

P20 Import und Sonderfälle.
