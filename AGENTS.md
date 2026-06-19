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
  ├── data/                  # groups/venues/bracket/config (bracket VERIFIED official 2026-06-12; config k RECALIBRATED 0.38→0.34 on 2026-06-19)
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

As of **2026-06-19** (see docs/sessions/2026-06-19.md; the 06-12 bootstrap below remains the methodology baseline):

- Day 8 in — **A/B MD2, three favourites home + one draw** (double-sourced ESPN+
  FOX+FIFA+Sky/CBC/Yahoo/Al Jazeera/Opta): Czechia 1-1 South Africa (Sadilek 6',
  Mokoena 83' pen), Switzerland 4-1 Bosnia (Manzambi brace; Bosnia red 80'),
  Canada 6-0 Qatar (J.David hat-trick; Qatar two reds; Koné stretchered off —
  Canada's first-ever WC win + record CONCACAF WC margin), Mexico 1-0 South Korea
  (Romo 50' off GK error; Mexico first into KO, tops Group A). Elo score-only:
  Mexico +19.5→1902, Switzerland +14.7→1887, Canada +23.2→1814, Czechia −13.9→1696.
- **★ k RECALIBRATED 0.38 → 0.34** (executed yesterday's pre-registered trigger).
  calibration.py (n=26) shows a CONSISTENT over-confidence signature — predictions
  >~0.55 realize lower (0.6-0.7 0.641 vs 0.429; 0.8-0.9 0.842 vs 0.333; 0.9-1.0
  0.938 vs 0.500), <~0.5 realize higher (0.1-0.2 0.150 vs 0.278, n=18) = distribution
  too spread; model log-loss 1.112 now slightly worse than uniform 1.099. Empirical
  k-sweep over all 28 played matches: log-loss falls monotonically as k drops
  (0.38=0.999→0.34=0.978→0.30=0.965). Stepped ONE notch to 0.34 (not to the 0.30
  sweep-optimum — avoid overfitting the draw-heavy opening fortnight; stay anchored
  to original market calibration). Documented in config.json _doc.
- Champion top 15 (k=0.34 baseline) — **the k recalibration, NOT Day-8 results, is
  the dominant driver**; deltas split in docs/sessions/2026-06-19.md. New baseline:
  Argentina 18.50, Spain 17.20, France 16.63, England 10.35, Portugal 5.51,
  Brazil 4.54, Germany 4.23, Colombia 4.13. k cut compresses the title race
  (Spain −2.4 / France −1.2 / Argentina −1.1 from k alone) and lifts mid-tier
  (Germany/Norway/Netherlands/Mexico/Switzerland). **Edge picture rewritten by k:**
  Spain/France/England positive edges shrank (+3.8/+4.1/+1.1 → +2.0/+2.6/+0.3) —
  evidence they were partly over-confidence artifacts. **Argentina +10.6pp is now
  the lone robust large edge**; Colombia +2.2. Negatives Portugal −3.9 / Brazil
  −3.4 / Netherlands −1.8.
- **Backtest 26 model-vs-market matches: gap narrowed to 0.131** (model 1.112 vs
  market 0.981, < 6/18's 0.154). Day-8 single day ≈ tie (model 0.726 vs 0.721;
  model better on Switzerland/Canada/Mexico, lost the Czechia divergence). Edge
  bets 21 × −9.80u (−47% ROI, up from −57%; Day-8 Switzerland[H]+0.58 & Mexico[H]
  +0.95 cashed, Czechia[H] lost → **first positive day +0.53u**).
- Registered divergence record: "model more bullish on the favourite" now **1/6**
  (USA✗/Ecuador✗/Uruguay drew/Argentina✓/Portugal✗/**Czechia +11.6pp drew/MISS**).
  Only clean hit remains Argentina. Switzerland +5pp secondary same-direction HIT.
- **One adj change this run: United States −0.05** (Pulisic fitness hedge — calf,
  3 missed sessions, individual training only, not cleared 6/18 but staff "confident
  he'll play"; reversible if he starts; Yahoo/NBC/CBS). Neymar out vs Haiti is
  pre-tournament, already inside Brazil's −0.12 (not double-counted). Uruguay −0.08
  & Canada −0.10 held (Koné new injury to re-assess next game).
- Next-day headline divergence (6/19 ET, Day 9 C/D MD2, registered, watch only):
  **United States v Australia — model USA 51% vs market 60% (−8.5pp), model now
  BEARISH on the favourite** (opposite of last week's tilt; driven by k compression
  + USA Elo 1801 + Pulisic adj). Secondary same-direction: **Brazil v Haiti −4.0pp**.
  Scotland-Morocco & Turkiye-Paraguay ≈ market.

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

## Environment

Python ≥ 3.9 with numpy + pandas (`requirements.txt`). Scripts are network-free
by design — fetching fresh Elo/odds/injuries is the agent's job, per
`skill/worldcup-prediction/references/data-sources.md`.
