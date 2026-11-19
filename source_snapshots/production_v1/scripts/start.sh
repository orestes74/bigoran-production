#!/usr/bin/env bash
set -euo pipefail
P=/home/westadmin/workspace/movie/m13/project
PY=/home/westadmin/Documents/Codex/2026-11-18/new-chat-2/work/wan-opt/venv/bin/python
if tmux has-session -t m13-production-v1 2>/dev/null; then
  echo 'm13-production-v1 already running'; exit 0
fi
curl --fail --silent --max-time 5 http://127.0.0.1:8198/queue > "$P/production_v1/logs/queue_before_start.json"
tmux new-session -d -s m13-production-v1 "$PY $P/production_v1/scripts/batch.py >> $P/production_v1/logs/batch_stdout.log 2>&1"
echo 'Started tmux m13-production-v1'
