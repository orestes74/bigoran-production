#!/usr/bin/env bash
# M13 프로젝트 전용 ComfyUI (검증된 cu130+Sage venv, 커스텀 노드·API 노드 비활성)
set -euo pipefail
P=/home/westadmin/workspace/movie/m13/project
OPT=/home/westadmin/Documents/Codex/2026-11-18/new-chat-2/work/wan-opt
export PYTHONDONTWRITEBYTECODE=1 CUDA_HOME=/usr/local/cuda-13.0
export CPATH="$OPT/headers/extracted/usr/include:$OPT/headers/extracted/usr/include/python3.12"
export TRITON_CACHE_DIR="$OPT/cache/triton" TORCH_EXTENSIONS_DIR="$OPT/cache/torch-extensions"
export TORCHINDUCTOR_CACHE_DIR="$OPT/cache/inductor" CUDA_CACHE_PATH="$OPT/cache/cuda"
exec \
 "$OPT/venv/bin/python" /home/westadmin/models/ComfyUI/main.py \
 --listen 127.0.0.1 --port 8198 --disable-all-custom-nodes --disable-api-nodes --disable-auto-launch \
 --disable-dynamic-vram --use-sage-attention \
 --extra-model-paths-config "$P/scripts/models.yaml" \
 --user-directory "$P/comfy/user" --input-directory "$P/comfy/input" \
 --output-directory "$P/comfy/output" --temp-directory "$P/comfy/temp" --database-url sqlite:///:memory:
