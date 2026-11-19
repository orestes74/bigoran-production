#!/usr/bin/env bash
set -euo pipefail
P=/home/westadmin/workspace/movie/m13/project
PY=/home/westadmin/Documents/Codex/2026-11-18/new-chat-2/work/wan-opt/venv/bin/python
if tmux has-session -t m13-production-v3 2>/dev/null; then
  echo 'm13-production-v3 already running'; exit 0
fi
curl -fsS --max-time 5 http://127.0.0.1:8198/queue > "$P/production_v3/logs/queue_before_start.json"
tmux new-session -d -s m13-production-v3 "$PY $P/production_v3/scripts/orchestrate.py >> $P/production_v3/logs/orchestrator.log 2>&1"
echo 'Started m13-production-v3'
