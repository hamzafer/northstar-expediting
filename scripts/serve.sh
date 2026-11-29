#!/usr/bin/env bash
# Run the app locally the way Vercel runs it: same entrypoint (api/index.py), several workers.
#   scripts/serve.sh            fast local mode: shared event log in data/runtime/ (no network)
#   scripts/serve.sh --redis    prod-like mode: shared event log in the project's Upstash Redis
#                               (needs `vercel env pull .env.vercel.local`)
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${PORT:-8000}"
if [[ "${1:-}" == "--redis" ]]; then
  set -a; source .env.vercel.local; set +a
  export NORTHSTAR_STORE=auto
else
  export NORTHSTAR_STORE=local
fi
exec uv run uvicorn api.index:app --host 127.0.0.1 --port "$PORT" --workers "${WORKERS:-2}" --no-access-log
