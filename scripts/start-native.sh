#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .runtime/logs
export MODEL_DIR="${MODEL_DIR:-$PWD/.runtime/models}"
export TTS_URL=http://127.0.0.1:5001
export HOST=127.0.0.1
export PORT=3000
"${PYTHON:-.runtime/venv/bin/python}" -m gunicorn --bind 127.0.0.1:5001 --workers 1 --threads 2 --timeout 80 tts.app:app >.runtime/logs/tts.log 2>&1 &
tts_pid=$!
node server/index.mjs >.runtime/logs/server.log 2>&1 &
node_pid=$!
trap 'kill "$node_pid" "$tts_pid" 2>/dev/null || true' EXIT
for _ in {1..30}; do
  if curl -fsS http://127.0.0.1:3000/api/health >/dev/null; then
    if (($#)); then
      "$@"
    else
      printf '%s\n' 'Imagem Clara em http://127.0.0.1:3000 (Ctrl+C para parar).'
      wait "$node_pid"
    fi
    exit
  fi
  sleep 1
done
printf '%s\n' 'Serviços não ficaram prontos. Consulte .runtime/logs/.' >&2
exit 1
