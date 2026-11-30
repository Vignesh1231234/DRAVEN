#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

start_api() {
  echo "Starting DRAVEN cognitive engine on 127.0.0.1:8777"
  (cd "$ROOT" && python -m draven.cli serve) &
}

start_rust() {
  echo "Starting DRAVEN neural core on 127.0.0.1:8788"
  "$ROOT/rust/target/release/draven-neural-core" &
}

start_frontend() {
  echo "Starting DRAVEN application engine on 127.0.0.1:5173"
  (cd "$ROOT/app" && npm run dev) &
}

case "${1:-api}" in
  api) start_api ;;
  rust) start_rust ;;
  frontend) start_frontend ;;
  all) start_api; start_rust; start_frontend ;;
  *) echo "usage: $0 {api|rust|frontend|all}" >&2; exit 1 ;;
esac
wait
