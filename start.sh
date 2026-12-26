#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
client="${1:-codex}"
mode="${2:---plan}"
python3 -c 'import sys; assert sys.version_info >= (3,11)' || { echo 'Python 3.11+ erforderlich'; exit 3; }
case "$mode" in
 --plan) python3 tools/bootstrap/prepare.py --client "$client" --plan ;;
 --apply) python3 tools/bootstrap/prepare.py --client "$client" --apply
          python3 tools/bootstrap/probe.py --client "$client" --phase W00 --json ;;
 *) echo 'start.sh [codex|cursor|antigravity-cli|antigravity-app] [--plan|--apply]'; exit 2 ;;
esac
