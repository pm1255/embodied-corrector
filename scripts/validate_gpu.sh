#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
: "${EC_MODEL:?Set EC_MODEL to a local RynnBrain-8B checkpoint}"
: "${EC_TRAIN_DATA:?Set EC_TRAIN_DATA to the complete training split}"
: "${EC_EVAL_DATA:?Set EC_EVAL_DATA to the complete evaluation split}"
: "${EC_JUDGE_API:?Set EC_JUDGE_API to the judge chat completions endpoint}"
: "${EC_JUDGE_MODEL:?Set EC_JUDGE_MODEL to the independent judge model}"
EC_RUN="${EC_RUN:-$EC_ROOT/runs/rynnbrain}"
mkdir -p "$EC_RUN"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
"$EC_PYTHON" -m pytest "$EC_ROOT/tests" -q --junitxml="$EC_RUN/tests.xml"
"$EC_PYTHON" -m ec_verl.integration_check --model "$EC_MODEL" --data "$EC_TRAIN_DATA" --output "$EC_RUN/model_checks.json"
"$EC_PYTHON" -m ec_verl.train --model "$EC_MODEL" --train "$EC_TRAIN_DATA" --eval "$EC_EVAL_DATA" --output "$EC_RUN" --device cuda --dtype bfloat16 --lora --sft-steps "${EC_SFT_STEPS:-1000}" --nepo-steps "${EC_NEPO_STEPS:-500}" --group-size "${EC_GROUP_SIZE:-4}" --max-new-tokens "${EC_MAX_NEW_TOKENS:-192}" --learning-rate "${EC_LEARNING_RATE:-2e-4}" --scope formal
EC_FINAL_CHECKPOINT="$EC_RUN/checkpoints/nepo-$(printf '%04d' "${EC_NEPO_STEPS:-500}")"
"$EC_PYTHON" -m ec_verl.evaluate --model "$EC_FINAL_CHECKPOINT" --data "$EC_EVAL_DATA" --output "$EC_RUN/reloaded-evaluation" --device cuda --dtype bfloat16 --max-new-tokens "${EC_MAX_NEW_TOKENS:-192}"
