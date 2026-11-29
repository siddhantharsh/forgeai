#!/usr/bin/env bash
# Serve the local agent/builder model with llama.cpp (OpenAI-compatible, port 8080).
#   LLAMA_BIN  path to llama-server   (default: llama-server on PATH)
#   MODEL      path to a GGUF file    (default: models/qwen2.5-3b-instruct-q4_k_m.gguf)
# 4 GB GPU is enough for the 3B model with 4 parallel slots sharing a 24k context.
set -euo pipefail
LLAMA_BIN=${LLAMA_BIN:-llama-server}
MODEL=${MODEL:-models/qwen2.5-3b-instruct-q4_k_m.gguf}
# hybrid-graphics laptops: Vulkan may pick the integrated GPU; point it at the NVIDIA driver when present
if [ -z "${VK_DRIVER_FILES:-}" ] && [ -f /usr/share/vulkan/icd.d/nvidia_icd.json ]; then
  export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json
fi
# --cache-ram: llama.cpp's default prompt cache may grow to 8 GB of system RAM, more than a small laptop has
exec "$LLAMA_BIN" -m "$MODEL" -ngl 99 -c 24576 --parallel 4 --kv-unified --cache-ram 256 --ctx-checkpoints 2 \
  --host 127.0.0.1 --port 8080 --jinja "$@"
