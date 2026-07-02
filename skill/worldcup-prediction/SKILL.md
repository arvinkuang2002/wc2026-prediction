---
name: worldcup-prediction
description: >-
  Quantitative prediction engine for the 2026 FIFA World Cup (USA/Mexico/Canada,
  Jun 11 - Jul 19 2026). Builds team strength ratings from Elo + squad market
  value, predicts single matches with a Dixon-Coles model including venue
  context (altitude, heat, crowd, rest), runs full-tournament Monte Carlo under
  the 48-team format, updates ratings from results during the tournament, and
  finds divergence between model and bookmaker-implied probabilities. Use this
  skill whenever the user asks about World Cup predictions, match winners,
  champion probabilities, tournament simulation, group qualification chances,
  bracket paths, value vs betting odds, or updating predictions with new
  results. Triggers include: "predict the World Cup", "who wins X vs Y",
  "simulate the tournament", "champion probabilities", "is X overpriced by
  bookmakers", "世界杯预测", "模拟世界杯", "这场比赛谁赢", "夺冠概率", "晋级概率",
  "赔率有没有价值", "更新预测", and any casual mention of analyzing a 2026 World
  Cup match or team's chances.
---

# World Cup 2026 Prediction Engine

Expectation-gap philosophy: bookmaker odds are the market consensus; this
model's job is to be calibrated on average while finding **specific** points of
disagreement. The headline output is never "who wins" — it's "where does the
model diverge from the market, and why".

## Architecture: agent gathers, scripts compute

You (the agent) collect and judge data — Elo, market values, injuries, odds,
results — and write structured input files. The Python scripts do all math
deterministically. Never compute match probabilities in your head; never let
scripts guess data.

```
worldcup-prediction/
├── data/
│   ├── groups_2026.json     # all 48 teams, 12 groups — VERIFIED ✓
│   ├── venues_2026.json     # 16 venues: altitude / heat / roof
│   ├── bracket_2026.json    # R32 structure — PLACEHOLDER, verify before knockout analysis
│   ├── config.json          # all model parameters, documented inline
│   └── ratings_example.csv  # input format example (values approximate)
├── scripts/
│   ├── model.py             # single-match prediction (CLI + library)
│   ├── simulate.py          # full-tournament Monte Carlo
│   ├── update_ratings.py    # post-matchday Elo update (xG-blended)
│   └── calibration.py       # Brier / log-loss / reliability check
└── references/              # read as needed, see below
```

Read before acting:
- **references/factor-framework.md** — which factors enter the model, at what
  magnitude, and which to refuse (read this before setting any `adj` value).
- **references/data-sources.md** — where to fetch each input, caching rules.
- **references/format-2026.md** — 48-team format, tiebreakers, bracket asymmetry.
- **references/modeling.md** — calibration procedure, updating discipline,
  honest-output rules.

## Workflow A: first run (bootstrap)

1. Create a working directory (e.g. `wc2026/`) next to the skill; copy
   `ratings_example.csv` → `wc2026/ratings.csv`.
2. Fetch current data per references/data-sources.md and overwrite the
   approximate values: Elo (eloratings.net), squad market values
   (Transfermarkt), champion odds (any major book) → `wc2026/odds.csv`.
   Record played group results so far → `wc2026/results.csv`
   (`home,away,home_goals,away_goals[,xg_home,xg_away]` — names must match
   groups_2026.json exactly, e.g. "United States", "Turkiye", "Czechia").
3. Set `adj`/`keeper`/`crowd` columns per the factor framework; document every
   nonzero `adj` with a `#` comment line citing the reason and date.
4. Calibrate `k` against 5–10 match odds (procedure in modeling.md). Skipping
   this step produces an overconfident model — the example default (0.30) is a
   starting point, not a calibration.
5. Verify `bracket_2026.json` against the official FIFA R32 schedule (it ships
   as a flagged placeholder).
6. Run: `python scripts/simulate.py --ratings wc2026/ratings.csv
   --results wc2026/results.csv --odds wc2026/odds.csv -o wc2026/report.csv`

## Workflow B: single match ("X vs Y 谁赢")

```
python scripts/model.py "Brazil" "Morocco" --venue "Estadio Akron" --ratings wc2026/ratings.csv
```
Always pass `--venue` when the venue is known (fetch from the schedule) — at
Azteca/Guadalajara or hot uncovered venues it shifts results materially. For
knockouts with uneven rest, add `--rest-diff <days>`. Before presenting, check
for injury news for both squads and update `adj` if material. Log the
prediction to `wc2026/predictions_log.csv` for later calibration.

## Workflow C: after each matchday (update loop)

1. Append new results (+xG from FBref/FotMob if findable) to results.csv.
2. `python scripts/update_ratings.py --ratings wc2026/ratings.csv
   --results wc2026/new_results.csv -o wc2026/ratings_<date>.csv`
3. Re-simulate with updated ratings. Present what CHANGED since the last run
   and why (which results moved which probabilities).
4. After each round: `python scripts/calibration.py wc2026/predictions_log.csv`
   — report whether the model is over/underconfident and adjust `k` if a
   consistent bias shows across 15+ matches.
5. **Before any backtest / model-vs-market comparison, re-fetch market data
   first.** Refresh champion outright odds → `wc2026/odds.csv` and the 1X2
   lines for the matches in scope, re-stamp the `#` header with the new fetch
   date, then compute `edge`. Never compare the model against odds carried over
   from a previous day; if a live fetch isn't possible, label the odds stale
   (with date) and mark the edge provisional rather than reusing them silently.

## Output format

For tournament simulations, lead with a compact table (team, P_r16, P_qf,
P_sf, P_champion, market-implied, edge), then 3–5 sentences of insight
prioritizing: (1) largest |edge| teams and the driver behind each gap,
(2) bracket-path asymmetries, (3) what new information moved since last run.
For single matches: probabilities, top scorelines, and which context factors
moved the number from neutral. Always state the model's key assumptions when
they're load-bearing (e.g., "assumes X's striker plays").

## Honesty rules (non-negotiable)

- Probabilities, never verdicts. The favorite at ~20% is normal in this format.
- Never present approximate/example data as fetched data. Label staleness.
- If asked to add a noise-tier factor (H2H, "big-game DNA"), explain why it's
  excluded (factor-framework.md) and offer a labeled, reversible `adj` instead.
- This is analytical modeling, not betting advice; edge ≠ guaranteed profit,
  and single-elimination variance dominates any edge in small samples.

## Environment notes

- Requires numpy + pandas only. Scripts are network-free by design.
- For OpenAI Codex / other agents without a skills system: point the agent at
  this directory and have it read SKILL.md as its operating manual — the
  architecture works identically.
