#!/usr/bin/env bash
# Carries out the plan: bash run.sh [seed ...]. Needs the sampling server of training/serve, holding the 1.5B model.
# Start that server with SEED=<seed> before each seed. The arm `corrected` needs OPENROUTER_API_KEY and spends its credit.
# A run that already has a result is skipped, so an interrupted series can be started again.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../training"
mkdir -p "$here/runs"
for seed in ${@:-0 1 2}; do
  for arm in base weights harness harness-blind loop corrected; do
    [ -f "$here/results/$arm-s$seed.json" ] && continue
    echo "$(date +%H:%M) $arm seed $seed"
    uv run train run "$here/$arm.yaml" --seed "$seed" >>"$here/runs/log.txt" 2>&1 || echo "FAILED $arm seed $seed"
  done
done
echo "$(date +%H:%M) done"
