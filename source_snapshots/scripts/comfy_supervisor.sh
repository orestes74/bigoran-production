#!/usr/bin/env bash
# ComfyUI가 죽으면 최대 3회까지 재시작
P=/home/westadmin/workspace/movie/m13/project
for i in 1 2 3 4; do
  echo "[$(date '+%F %T %Z')] comfy start #$i" >> $P/logs/comfy.log
  $P/scripts/run_comfy.sh >> $P/logs/comfy.log 2>&1
  echo "[$(date '+%F %T %Z')] comfy exited code=$?" >> $P/logs/comfy.log
  sleep 10
done
echo "[$(date '+%F %T %Z')] comfy restart limit reached" >> $P/logs/comfy.log
