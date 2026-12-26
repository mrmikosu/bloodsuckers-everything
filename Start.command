#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! python3 -c 'import sys; assert sys.version_info >= (3,11)' 2>/dev/null; then echo 'Bitte Python 3.11+ installieren (README.md).'; exit 3; fi
if ! xcode-select -p >/dev/null 2>&1; then echo 'Zuerst xcode-select --install ausführen.'; exit 3; fi
echo '1 Cursor   2 Codex   3 Antigravity CLI   4 Antigravity App'
read -r -p 'Client wählen [1]: ' pick
case "${pick:-1}" in 1) c=cursor;;2) c=codex;;3) c=antigravity-cli;;4) c=antigravity-app;;*) exit 2;;esac
python3 tools/bootstrap/prepare.py --client "$c" --plan
read -r -p 'Pakete herunterladen und lokal einrichten und Clientkonfiguration ergänzen? [j/N] ' ok
case "$ok" in j|J|ja) ;;*) exit 0;; esac
python3 tools/bootstrap/prepare.py --client "$c" --apply
python3 tools/bootstrap/probe.py --client "$c" --phase W00 --json
