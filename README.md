# 2026 世界杯预测引擎 / World Cup 2026 Prediction Engine

Elo + Transfermarkt 身价 → Dixon-Coles 比分模型 → 48 队全赛程蒙特卡洛,
输出夺冠/晋级概率与博彩市场隐含概率的分歧(edge)。

**Agent 入口 / Agent entry point:** [`AGENTS.md`](AGENTS.md)(`CLAUDE.md`、`GEMINI.md` 为其符号链接)。
任何 agent 接手前先读 `skill/worldcup-prediction/SKILL.md` 操作手册。

## 快速开始 / Quickstart

```bash
pip install -r requirements.txt
python3 skill/worldcup-prediction/scripts/simulate.py \
  --ratings wc2026/ratings.csv --results wc2026/results.csv \
  --odds wc2026/odds.csv --sims 20000 -o wc2026/report.csv
```

## 目录 / Layout

| 路径 | 内容 |
|---|---|
| `AGENTS.md` | 所有 agent 的权威操作指令(含当前状态、运行命令、纪律) |
| `skill/worldcup-prediction/` | 引擎本体:SKILL.md 手册 + 数据 + 脚本 + 参考文档 |
| `wc2026/` | 工作区:实时数据、校准脚本、模拟报告 |
| `archive/` | 原始未校准的技能 zip 存档 |

当前状态(2026-06-12):k 已校准 0.38,bracket 已按官方核实,基线报告
`wc2026/report.csv`(20k 模拟)。详见 `AGENTS.md` 的 Current state 一节。

> 仅为分析建模,非投注建议。Probabilities, not verdicts.
