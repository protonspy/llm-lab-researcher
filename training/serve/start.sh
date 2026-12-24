#!/usr/bin/env bash
# The server that runs sample from. Usage, inside Linux or WSL: bash start.sh [model] [revision]
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH" UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$HOME/serve-env}"
export VLLM_NO_USAGE_STATS=1 VLLM_ALLOW_RUNTIME_LORA_UPDATING=True TOKENIZERS_PARALLELISM=false
model=${1:-Qwen/Qwen2.5-Coder-0.5B-Instruct}
revision=${2:-ea3f2471cf1b1f0db85067f1ef93848e38e88c25}
uv sync --frozen --quiet
# --generation-config vllm: otherwise the model's own top_k and repetition penalty are applied.
exec "$UV_PROJECT_ENVIRONMENT/bin/vllm" serve "$model" --revision "$revision" --tokenizer-revision "$revision" \
  --served-model-name base --host 127.0.0.1 --port "${PORT:-8077}" --generation-config vllm \
  --max-model-len 5120 --gpu-memory-utilization "${GPU_SHARE:-0.42}" --max-num-seqs 256 \
  --enable-lora --max-lora-rank 16 --max-loras 2 --max-cpu-loras 8 --seed "${SEED:-0}"
