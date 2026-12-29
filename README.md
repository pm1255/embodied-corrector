<div align="center">

# Embodied-Corrector

**Recover, don’t just continue.**

**Learning from Feedback for Physical Failure Understanding and Correction**

**English** · [中文](README_zh.md) · [Paper](https://arxiv.org/abs/2611.15651)

</div>

**Embodied-Corrector** builds on **RynnBrain-8B** to diagnose physical failures and plan corrections from execution feedback. It assesses the outcome (**Judge**), identifies the cause (**Cause**), selects a recovery subtask (**Sub**), and specifies the actions to carry it out (**Fine**).

**Evaluation-first SFT** teaches the model to assess outcomes and identify causes before learning to plan recoveries. **NEPO** then refines those plans using group-relative rewards and token-level feedback.

## Installation

Linux, Python 3.12, CUDA, and [uv](https://docs.astral.sh/uv/getting-started/installation/)

```bash
git clone https://github.com/pm1255/embodied-corrector.git
cd embodied-corrector
bash scripts/setup.sh
```

## Training

```bash
# Judge settings for training and evaluation
export EC_JUDGE_API="https://<host>/v1/chat/completions"
export EC_JUDGE_MODEL="<judge-model>"
# export EC_JUDGE_API_KEY="<api-key>"  # Only if authentication is required

bash scripts/train.sh \
  --model /models/RynnBrain-8B \
  --train /data/split/train.jsonl \
  --eval /data/split/eval.jsonl \
  --output runs/embodied-corrector \
  --device cuda --dtype bfloat16 --lora \
  --sft-steps 1000 --nepo-steps 500 --group-size 4
```

## Evaluation

```bash
bash scripts/evaluate.sh \
  --model runs/embodied-corrector/checkpoints/nepo-0500 \
  --data /data/split/eval.jsonl \
  --output runs/embodied-corrector/evaluation \
  --device cuda --dtype bfloat16
```

## Citation

```bibtex
@misc{pan2026recover,
  title         = {Recover, Don't Just Continue: Learning from Feedback for Physical Failure Understanding and Correction},
  author        = {Pan, Miao and Yao, Kaixiang and Zhou, Xiaohe and Wang, Xu and Li, Qinfeng and Zhang, Wenqi and Zhang, Xuhong},
  year          = {2026},
  eprint        = {2611.15651},
  archivePrefix = {arXiv},
  primaryClass  = {cs.RO},
  url           = {https://arxiv.org/abs/2611.15651}
}
```
