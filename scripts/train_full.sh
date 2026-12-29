#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
: "${EC_MODEL:?Set EC_MODEL to a RynnBrain-8B model directory}"
: "${EC_TRAIN_DATA:?Set EC_TRAIN_DATA to the complete training split}"
: "${EC_EVAL_DATA:?Set EC_EVAL_DATA to the complete evaluation split}"
: "${EC_JUDGE_API:?Set EC_JUDGE_API to the judge chat completions endpoint}"
: "${EC_JUDGE_MODEL:?Set EC_JUDGE_MODEL to the independent judge model}"
EC_RUN="${EC_RUN:-$EC_ROOT/runs/rynnbrain}"
"$EC_PYTHON" -m pytest "$EC_ROOT/tests" -q
"$EC_PYTHON" -m ec_verl.train --model "$EC_MODEL" --train "$EC_TRAIN_DATA" --eval "$EC_EVAL_DATA" --output "$EC_RUN" --lora --sft-steps "${EC_SFT_STEPS:-1000}" --nepo-steps "${EC_NEPO_STEPS:-500}" --group-size "${EC_GROUP_SIZE:-4}" --max-new-tokens "${EC_MAX_NEW_TOKENS:-160}" --learning-rate "${EC_LEARNING_RATE:-2e-4}" --device "${EC_DEVICE:-cuda}" --dtype "${EC_DTYPE:-bfloat16}" --scope formal
