#!/bin/bash
set -eu
cd "$(dirname "$0")"
.venv/bin/python serve.py init
chmod 600 private_keys.json
port=8137
for name in handoff organizer onboarding statistics event_planner calendar sponsor_finder; do
  if ! curl -fsS "http://127.0.0.1:$port/agent_info" >/dev/null 2>&1; then
    if [ "$name" = handoff ]; then
      .venv/bin/python -u handoff.py >agent.log 2>&1 &
    else
      .venv/bin/python -u serve.py "$name" >"$name.log" 2>&1 &
    fi
  fi
  port=$((port+1))
done
wait
