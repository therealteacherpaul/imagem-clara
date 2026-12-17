#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/start-native.sh python3 scripts/smoke.py "$@"
