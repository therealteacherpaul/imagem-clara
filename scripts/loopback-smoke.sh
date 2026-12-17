#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Linux ]]; then
  echo 'O bloqueio por LD_PRELOAD é um teste complementar para Linux.' >&2
  exit 2
fi
root="$PWD/.runtime/loopback"
mkdir -p "$root"
cc -O2 -shared -fPIC -o "$root/guard.so" test/loopback-guard.c -ldl
: > "$root/control.log"
: > "$root/api-egress.log"
: > "$root/browser-egress.log"
LD_PRELOAD="$root/guard.so" CLARA_NET_GUARD_LOG="$root/control.log" python3 - <<'PY'
import errno, socket
s = socket.socket()
try:
    s.connect(("192.0.2.1", 443))
    raise Exception("O controle de rede não foi aplicado.")
except OSError as err:
    assert err.errno == errno.ENETUNREACH, err
finally:
    s.close()
PY
test -s "$root/control.log"
LD_PRELOAD="$root/guard.so" CLARA_NET_GUARD_LOG="$root/api-egress.log" \
  scripts/native-smoke.sh --image examples/cafe.png --image2 examples/chelsea.png --out "$root/api"
test ! -s "$root/api-egress.log"
if (($# > 0)); then
  LD_PRELOAD="$root/guard.so" CLARA_NET_GUARD_LOG="$root/browser-egress.log" \
    scripts/start-native.sh python3 scripts/browser-smoke.py --loopback-only --chromium "$1" --out "$root/browser"
fi
