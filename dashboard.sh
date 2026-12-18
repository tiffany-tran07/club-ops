#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -f frontend/dist/index.html ]; then
  (cd frontend && npm ci && npm run build)
fi
exec .venv/bin/python -m uvicorn dashboard:app --host 127.0.0.1 --port 8765
