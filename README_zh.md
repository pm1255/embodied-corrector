<div align="center">

# Embodied-Corrector

**Recover, don’t just continue.**

**Learning from Feedback for Physical Failure Understanding and Correction**

[English](README.md) · **中文** · [论文](https://arxiv.org/abs/2611.15651)

</div>

**Embodied-Corrector** 基于 **RynnBrain-8B**，根据机器人执行动作后的观察和反馈，诊断失败原因并规划纠正动作。模型依次判断执行结果（**Judge**）、定位失败原因（**Cause**）、选择恢复子任务（**Sub**），再给出具体动作（**Fine**）。

训练采用评估优先的监督微调（SFT），先学习判断与归因，再学习恢复规划。随后通过 **NEPO** 结合组内相对奖励和逐词元反馈，优化纠正动作。

## 安装

Linux、Python 3.12、CUDA 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)

```bash
git clone https://github.com/pm1255/embodied-corrector.git
cd embodied-corrector
bash scripts/setup.sh
```

## 训练

```bash
# 训练与评测共用以下判分配置
export EC_JUDGE_API="https://<host>/v1/chat/completions"
export EC_JUDGE_MODEL="<judge-model>"
# export EC_JUDGE_API_KEY="<api-key>"  # 仅在需要认证时设置

bash scripts/train.sh \
  --model /models/RynnBrain-8B \
  --train /data/split/train.jsonl \
  --eval /data/split/eval.jsonl \
  --output runs/embodied-corrector \
  --device cuda --dtype bfloat16 --lora \
  --sft-steps 1000 --nepo-steps 500 --group-size 4
```

## 评测

```bash
bash scripts/evaluate.sh \
  --model runs/embodied-corrector/checkpoints/nepo-0500 \
  --data /data/split/eval.jsonl \
  --output runs/embodied-corrector/evaluation \
  --device cuda --dtype bfloat16
```

## 引用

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
