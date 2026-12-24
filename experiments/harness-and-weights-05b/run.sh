#!/usr/bin/env bash
# Carries out one part of the plan in order: bash run.sh pilots|searches|weights|after
# Needs the sampling server of training/serve. A run that already has a result is skipped.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../training"
mkdir -p "$here/runs"
one() {
  [ -f "$here/results/$1-s$2.json" ] && return
  echo "$(date +%H:%M) $1 seed $2"
  uv run train run "$here/$1.yaml" --seed "$2" >>"$here/runs/log.txt" 2>&1 || echo "FAILED $1 seed $2"
}
case ${1:?pilots, searches, weights or after} in
  pilots) for arm in grpo passing self-distill; do for rate in 1e-4 3e-4; do one pilot-$arm-$rate 0; done; done ;;
  searches) for seed in 0 1 2; do for arm in informed blind list; do one search-$arm $seed; done; done ;;
  weights) for seed in 0 1 2; do for arm in base grpo grpo-mended passing shuffled self-harness self-distill; do one $arm $seed; done; done ;;
  after)
    for seed in 0 1 2; do
      # The adapter of step 48 is there even when its run failed later, and a repeated run replaces it.
      [ -f "$here/results/grpo-s$seed.json" ] || { echo "FAILED after, grpo seed $seed has no result"; continue; }
      for arm in swap loop; do one search-$arm $seed; done
    done ;;
esac
echo "$(date +%H:%M) done: $1"
