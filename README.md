# World Cup 2026 Prediction Engine · 2026 世界杯预测引擎

> A quantitative, calibration-first prediction engine for the 2026 FIFA World Cup
> (USA · Mexico · Canada, Jun 11 – Jul 19 2026). The headline output is never
> "who wins" — it is **where the model disagrees with the betting market, and why.**

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![deps: numpy · pandas](https://img.shields.io/badge/deps-numpy%20%C2%B7%20pandas-orange.svg)](requirements.txt)

---

## Philosophy — the expectation gap · 期望差哲学

Bookmaker odds are the sharpest freely-available consensus on a match. A model that
just reproduces them is useless; a model that ignores them is overconfident. This
engine's job is to be **calibrated on average** (its 70%-calls should win ~70% of the
time) while surfacing **specific, explainable divergences** from the market — an
"edge" — and honestly reporting when those edges are provisional.

> 博彩赔率是市场共识;模型的价值不在于"谁赢",而在于**在哪里、为什么与市场分歧**,
> 同时保持整体校准。这是分析建模,**不是投注建议**。

## What it does · 功能

- **Single-match prediction** — Dixon-Coles scoreline model with venue context
  (altitude, heat, roof, crowd, rest), producing 1X2 probabilities and a full
  score matrix (spreads, totals, correct-score all fall out of it).
- **Full-tournament Monte Carlo** — simulates the 48-team format end-to-end
  (groups → best-thirds allocation → R32 → final), yielding advancement and
  champion probabilities.
- **Rating updates** — post-matchday Elo update (score-based, xG-blendable),
  date-stamped snapshots for before/after comparison.
- **Market comparison & calibration** — de-vigs bookmaker lines, computes per-bet
  edge and EV, and scores the model head-to-head vs the market with log-loss,
  Brier, and reliability bins.

## Architecture — *agent gathers, scripts compute* · 架构

The one non-negotiable rule: **the human/AI agent collects and judges data
(Elo, market values, injuries, odds, results) and writes structured input files;
the Python scripts do all the math deterministically.** Scripts never guess data;
the agent never hand-computes a probability.

```
        agent (gathers data)                    scripts (compute, network-free)
   ┌────────────────────────────┐          ┌──────────────────────────────────┐
   │ Elo (eloratings.net)       │          │ model.py        single match      │
   │ squad value (Transfermarkt)│ ──CSV──▶ │ simulate.py     tournament MC     │
   │ injuries, odds, results    │ ──JSON─▶ │ update_ratings  post-match Elo    │
   └────────────────────────────┘          │ calibration.py  Brier/LL/bins     │
                                            └──────────────────────────────────┘
```

The modeling chain: Elo + squad market value → a blended team strength → per-team
Poisson goal rates → a Dixon-Coles low-score correction → venue/context multipliers
→ the score matrix. `k` (the strength→goals sensitivity) is **calibrated against real
market lines**, not guessed.

## Quick start · 快速开始

```bash
pip install -r requirements.txt        # numpy + pandas — the only dependencies

# 1) Full-tournament Monte Carlo (champion / advancement probabilities)
python3 skill/worldcup-prediction/scripts/simulate.py \
  --ratings wc2026/ratings.csv --results wc2026/results.csv \
  --odds wc2026/odds.csv --sims 20000 -o wc2026/report.csv

# 2) A single match (always pass --venue when known — altitude/heat move the number)
python3 skill/worldcup-prediction/scripts/model.py "Brazil" "Morocco" \
  --venue "Estadio Azteca" --ratings wc2026/ratings.csv

# 3) After a matchday: append results, then update ratings
python3 skill/worldcup-prediction/scripts/update_ratings.py \
  --ratings wc2026/ratings.csv --results wc2026/new_results.csv \
  -o wc2026/ratings_$(date +%F).csv

# 4) Score the model's calibration once ≥15 predictions have outcomes
python3 skill/worldcup-prediction/scripts/calibration.py wc2026/predictions_log.csv
```

## Results so far · 阶段性结果

Live, self-scored during the 2026 tournament. Snapshot as of **2026-07-02**
(group stage + 10 of 16 Round-of-32 matches scored; see
[`docs/sessions/`](docs/sessions/) for the dated running log and
[`docs/scoreboard.md`](docs/scoreboard.md) for the model-vs-market tally):

| Metric (n = 64 logged predictions) | Value | Baseline |
|---|---|---|
| Multiclass Brier | **0.511** | 0.667 (uniform) |
| Log-loss | **0.875** | 1.099 (uniform) |
| Top-pick hit rate | **64%** | — |
| Model vs market log-loss (n = 44 with odds) | 0.99 vs **0.91** | market still ahead |

**Honest findings, kept in the open:**
- The one **systematic weakness is over-confidence in the 80–90% "blowout" bin**
  (predicted ~0.84, realized ~0.56): minnows hold favourites to a draw more often
  than an Elo+value model expects. Diagnosed as a *data* issue (soft 1500/1550 Elo
  floors on the minnow tail), **not** a reason to lower `k` — which would break the
  well-calibrated competitive bins. Two fixes landed 2026-07-02: a validated
  conditional tail-shrinkage overlay (`model.py --tail-shrink`, params documented in
  `config.json`) and floor-default Elo replacement with live eloratings.net values
  (Cape Verde 1550→1622). Global temperature scaling was **rejected** by holdout
  testing — the model is only over-confident against minnows, not overall.
- The engine's biggest single market disagreement to date (backing Ecuador vs
  Mexico at altitude) **lost** — logged, not buried. Edge ≠ profit; single-elim
  variance dominates small samples.

## Project structure · 目录结构

| Path | Contents |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Authoritative operating guide for any agent (live state, run commands, conventions). `CLAUDE.md` / `GEMINI.md` symlink to it. |
| `skill/worldcup-prediction/SKILL.md` | The operating manual — read first. |
| `skill/worldcup-prediction/scripts/` | `model.py` · `simulate.py` · `update_ratings.py` · `calibration.py` (deterministic, network-free). |
| `skill/worldcup-prediction/data/` | `groups_2026` · `venues_2026` · `bracket_2026` · `config.json` (single source of truth) · `ratings_example.csv`. |
| `skill/worldcup-prediction/references/` | factor framework · data sources · 2026 format · modeling & calibration notes. |
| `wc2026/` | Live working state: ratings, odds, results, prediction log, dated snapshots, reports. |
| `docs/sessions/` | Dated session records (decisions, registered predictions) — the running research diary. |
| `archive/` | Original pristine skill zip (pre-calibration). |

> Note: `~/.claude/skills/worldcup-prediction` is a symlink into this repo so the
> skill auto-triggers in Claude Code. Edit files in place; don't relocate the skill
> tree, and treat `config.json` / `bracket_2026.json` as single copies.

## Data & provenance discipline · 数据纪律

Non-negotiable rules enforced across the project (full text in `AGENTS.md`):

1. **One Elo provider, one scale** (eloratings.net). FIFA rankings are never an input.
2. **Every data file carries dated `#` provenance comments** citing sources. Never
   present approximate/example data as fetched; label staleness explicitly.
3. **Re-fetch market data before every model-vs-market comparison** — never score an
   edge against yesterday's odds.
4. The `adj` column is for injury/availability/tactical news only, documented with a
   reason and date, capped at |adj| ≤ 0.30 — no head-to-head, no "big-game DNA".
5. **Probabilities, never verdicts.** A ~20% favourite is normal in a 48-team field.

## For AI agents · 面向 AI agent

This repo is designed to be driven by a coding agent (Claude Code, Gemini CLI, Codex,
Cursor, …). Start at [`AGENTS.md`](AGENTS.md) and then
`skill/worldcup-prediction/SKILL.md`. The three workflows (bootstrap / single match /
matchday update) and the honesty rules are defined there.

## Contributing · 贡献

See [`CONTRIBUTING.md`](CONTRIBUTING.md). In short: keep provenance comments, never
hand-compute probabilities, calibrate rather than guess, and preserve the honest
reporting of misses.

## Disclaimer · 免责声明

This is analytical modeling and calibration research. It is **not betting advice**.
An "edge" is not guaranteed profit, and single-elimination variance dominates any
edge over small samples. Odds and results embedded here reflect what was fetched on
the dates stamped in each file.

## License · 许可

[MIT](LICENSE) © 2026 Arvin Kuang
