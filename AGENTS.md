# 2026 World Cup Prediction Engine — Agent Operating Guide

Canonical instructions for **every** coding agent working in this repo.
`CLAUDE.md` (Claude Code) and `GEMINI.md` (Gemini CLI) are symlinks to this file;
Codex/Cursor/others read `AGENTS.md` natively.

## What this project is

A quantitative prediction engine for the 2026 FIFA World Cup (USA/Mexico/Canada,
Jun 11 – Jul 19 2026). Expectation-gap philosophy: bookmaker odds are the market
consensus; the model's job is to be calibrated on average while finding
**specific** divergences. The headline output is never "who wins" — it is
"where does the model disagree with the market, and why".

## First rule: read the operating manual

**`skill/worldcup-prediction/SKILL.md` is the operating manual.** Read it before
any prediction work. It defines the architecture (agent gathers data, scripts
compute), the three workflows (A bootstrap / B single match / C matchday
update), output format, and non-negotiable honesty rules. Detailed references
live in `skill/worldcup-prediction/references/` (factor framework, data
sources, 2026 format, modeling/calibration notes).

## Layout

```
AGENTS.md                    # this file (CLAUDE.md / GEMINI.md symlink here)
requirements.txt             # numpy + pandas — the only deps
skill/worldcup-prediction/   # the engine (canonical copy — see note below)
  ├── SKILL.md               # operating manual — READ FIRST
  ├── data/                  # groups/venues/bracket/config (bracket VERIFIED official 2026-06-12; config k CALIBRATED 0.38)
  ├── scripts/               # model.py / simulate.py / update_ratings.py / calibration.py (network-free, deterministic)
  └── references/            # factor-framework / data-sources / format-2026 / modeling
wc2026/                      # working state (live data + outputs)
  ├── ratings.csv            # 48 teams: elo + market value + adj/keeper/crowd/altitude_ok (provenance in # comments)
  ├── odds.csv               # 3-book champion-odds consensus
  ├── results.csv            # played group matches (locked into sims)
  ├── calib_matches.csv      # 1X2 anchors used to calibrate k
  ├── calibrate_k.py         # k-sweep vs market (rerunnable)
  ├── review_checks.py       # sensitivity checks: margin method / Elo source / Spain-pin
  ├── report.csv             # CURRENT baseline (20k sims, official Elo)
  └── report_*.csv           # archived/sensitivity runs
docs/sessions/               # dated session records (decisions, registered predictions, todos) — read the latest to recover context
.github/workflows/           # daily-report-issue.yml: turns each pushed session report into a GitHub Issue (assigned to owner -> email)
archive/                     # original pristine skill zip (pre-calibration)
```

Note: `~/.claude/skills/worldcup-prediction` is a **symlink into this repo** so
Claude Code auto-triggers the skill. Edit files here, never break that link.
There is exactly one copy of `config.json` / `bracket_2026.json` — treat them
as the single source of truth.

## Current state (agents: update this section when it materially changes)

As of **2026-06-20** (see docs/sessions/2026-06-20.md; the 06-12 bootstrap below remains the methodology baseline):

- **MD2 underway.** 32 group matches recorded (through Day 9). Day 9 (6/19, Group C/D
  MD2) double-sourced (CBS + Yahoo + ESPN/FOX): **USA 2-0 Australia**, Scotland 0-1
  **Morocco**, **Brazil 3-0 Haiti**, **Turkiye 0-1 Paraguay** (upset — Galarza 64s, 10-man
  Paraguay held). 3/4 model hits; the Turkiye miss was a coin-flip (model 51%, market 48%),
  normal variance, NOT the minnow hole. Elo score-only.
- **Minnow over-confidence remains the one systematic hole (4× confirmed).** Cape Verde
  0-0 Spain, New Zealand 2-2 Iran, DR Congo 1-1 Portugal, Egypt 1-1 Belgium. Calibration
  06-20: high bins still overconfident (0.8-0.9 realized 0.33, 0.9-1.0 realized 0.50),
  competitive bins fine. **Diagnosis locked: DO NOT lower k**; fix is the soft minnow Elo
  floor / tail shrinkage on blowout slates.
- **Champion race** (model P from 06-20 ratings × 06-20 refreshed odds, conv.8): Argentina
  20.7, Spain 18.5, France 18.1, England 10.9, Portugal 5.2, Brazil 5.0, Germany 3.9,
  Colombia 3.6. **6/19 did NOT reshape the top** (mid-tier results only). Edges: Argentina
  **+11.4pp** (still biggest, robust), Spain +6.4, France +1.4, Colombia +1.9 (positives);
  Portugal **−2.5** (worst), Netherlands −2.4, Brazil −1.9, Germany −1.7, Morocco −1.4,
  England −1.0. odds.csv 06-20 = FOX 06-19/20 blended into prior 3-book consensus (top 15);
  longshot tail 06-12 carryover (flagged).
- **Backtest (n=26 vs-market / n=32 model-only)**: model LL **1.168** vs market **1.030**
  (gap narrowed to **0.138** from 0.191 — model beat market on Scotland-Morocco & Brazil-Haiti);
  top-pick 50% each; model-only LL **0.951** (< 1.099), top-pick **59%**. Edge-bet P&L **20
  bets −10.02u / −50%** (only real winner still Netherlands draw +2.65u).
- ratings.csv updated in place (8 Elo: USA+40/Paraguay+31/Turkiye−31/Morocco+15/Brazil+6…,
  comments+adj kept); snapshot ratings_2026-06-20.csv. **report.csv = 06-20 baseline (06-20
  ratings × 06-20 odds)**; report_2026-06-20 archived, report_2026-06-19 kept.
- **Next four predicted (6/20 Day 10, Group E/F MD2)**: Germany 62% v Ivory Coast (BMO, ≈market),
  **Ecuador 87%** v Curacao (Arrowhead, +6.7pp but in the overconfidence bin → low conviction),
  Netherlands 59% v Sweden (NRG, +3pp), **Tunisia v Japan 9/19/73** (Est. BBVA — model loves
  **Japan 73% vs market ~60%, +12.8pp, slate's biggest gap**, but flagged: favourite-vs-weak-side,
  the known hole + odds spread). All four pre-logged; outcomes pending.
- **adj state**: Morocco reset to 0 (Aguerd back, done 06-19). Still live: Canada −0.10
  (Bombito season-ending), Uruguay −0.15 (de Arrascaeta), Brazil −0.12, Netherlands −0.12,
  Germany −0.05, England −0.03, Argentina −0.03, France −0.02, Spain −0.05.
- **Next slate (6/21 Day 11, Group G/H MD2)** to predict: Belgium/Iran/Egypt/New Zealand (G),
  Spain/Uruguay/Saudi Arabia/Cape Verde (H) — Spain's edge will hinge on its MD2 result.

Methodology baseline (2026-06-12 bootstrap):

- Workflow A bootstrap complete + same-day sensitivity review.
- `k` calibrated **0.30 → 0.38** against 5 group-match 1X2 anchors
  (default was under-confident in favourites by ~4.6pp; rechecked under both
  Elo sources, fav_bias ≈ 0 at 0.38).
- `bracket_2026.json` verified against the official FIFA R32 schedule
  (pairings, venues, R16→QF→SF tree). Thirds-to-slot mapping in simulate.py
  remains the documented letter-order approximation.
- `results.csv`: only 2 matches locked (Jun 11: Mexico 2-0 South Africa,
  South Korea 2-1 Czechia).
- Elo: top-18 = Wikipedia 10-Jun official eloratings.net values; rest =
  trueline mirror. **Minnow tail is soft** (several 1500/1550 floor defaults).
- Reviewed edge picture (20k sims): **Argentina +8~10pp is the robust edge**
  (survives all sensitivity checks); **Spain is a conditional [0,+7pp] range**
  (entirely "trust Elo vs trust market"); Colombia/Ecuador small positive
  watchlist; Portugal/Brazil/Germany negative edges robust; USA flagged —
  model far more bearish than market on Group D advancement.

## How to run

```bash
pip install -r requirements.txt   # numpy + pandas only

# full tournament Monte Carlo (current baseline)
python3 skill/worldcup-prediction/scripts/simulate.py \
  --ratings wc2026/ratings.csv --results wc2026/results.csv \
  --odds wc2026/odds.csv --sims 20000 -o wc2026/report.csv

# single match (always pass --venue when known)
python3 skill/worldcup-prediction/scripts/model.py "Brazil" "Morocco" \
  --venue "Estadio BBVA" --ratings wc2026/ratings.csv

# after a matchday: append results to wc2026/results.csv, then
python3 skill/worldcup-prediction/scripts/update_ratings.py \
  --ratings wc2026/ratings.csv --results wc2026/new_results.csv \
  -o wc2026/ratings_$(date +%F).csv

# recheck k calibration / rerun the review
python3 wc2026/calibrate_k.py --ratings wc2026/ratings.csv --calib wc2026/calib_matches.csv
python3 wc2026/review_checks.py
```

## Conventions (non-negotiable, from SKILL.md — enforced on all agents)

1. **Agent gathers, scripts compute.** Never hand-compute match probabilities;
   never let scripts guess data.
2. **Provenance discipline.** Every data file carries dated `#` comment lines
   citing sources. Keep that when editing. Never present approximate data as
   fetched; label staleness.
3. **One Elo provider, one scale** (eloratings.net). FIFA rankings are never
   an input. Friendlies excluded from in-tournament Elo updates.
4. **`adj` column** is for injury/availability/tactical news only, documented
   with reason + date, |adj| ≤ 0.30 total. No head-to-head, no "tournament
   DNA", no titles-count narratives (see references/factor-framework.md).
   Don't stack adj on top of Elo updates for the same information.
5. **Date-stamp ratings snapshots** when updating (`ratings_YYYY-MM-DD.csv`);
   keep old reports for before/after comparison.
6. **Probabilities, never verdicts.** A ~20% favourite is normal in the
   48-team format. This is analytical modeling, not betting advice; edge ≠
   profit; single-elimination variance dominates small samples.
7. Log every pre-match prediction to `wc2026/predictions_log.csv`
   (`p_home,p_draw,p_away,outcome`) and run `calibration.py` once 15+ matches
   accumulate; only then consider re-tuning k.
8. **Re-fetch market data before every backtest / model-vs-market run.** Any
   time you compute `edge` or compare the model against the market (daily
   report's "模型vs市场", champion-edge table, single-match value calls),
   first refresh the relevant odds — champion outright → `wc2026/odds.csv`,
   plus the 1X2 lines for the matches in scope — and re-stamp the file's `#`
   header with the new fetch date. Never run the comparison against odds from a
   prior day. If a live fetch genuinely isn't possible, do NOT silently reuse
   stale numbers: label them stale with their fetch date in the output and flag
   that the edge is provisional.

## Environment

Python ≥ 3.9 with numpy + pandas (`requirements.txt`). Scripts are network-free
by design — fetching fresh Elo/odds/injuries is the agent's job, per
`skill/worldcup-prediction/references/data-sources.md`.
