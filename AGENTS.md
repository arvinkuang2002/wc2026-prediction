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

As of **2026-06-16** (see docs/sessions/2026-06-16.md; the 06-12 bootstrap below remains the methodology baseline):

- Day 5 in — **all four were DRAWS** (double-sourced ESPN+FOX+FIFA): Spain 0-0
  Cape Verde (40yo GK Vozinha heroics; biggest upset so far), Belgium 1-1 Egypt,
  Saudi Arabia 1-1 Uruguay, Iran 2-2 New Zealand. Every model top-pick (the
  favourite) failed to win. Elo updated score-only (Spain −24 → 2133 the biggest
  hit). P_r32 swings: Cape Verde 13%→37%, Saudi Arabia 25%→45%, Egypt 73%→82%;
  Iran 69%→45%, Uruguay 96%→85%. Champion top 15: **Spain 22.1→20.0 (−2.08, the
  0-0) and Argentina 17.7→19.6 (+1.94) — now nearly level (0.4pp apart)**;
  Uruguay 1.3→0.75. Edges: **Argentina now +11.7pp (strongest, widening)**,
  Spain +4.8pp (weakened by the draw); negatives Brazil −2.8 / Portugal −2.4 /
  Netherlands −2.0.
- **Backtest 14 model-vs-market matches: gap widened back out** (model log-loss
  1.468 vs market 1.259, gap 0.209 > 6/15's 0.144 — Day-5 all-draws dragged it).
  Edge bets 11 × −7.35u (−67% ROI); Day-5's four bets all lost. Model-only
  log-loss 1.264 > 1.099 coin-flip; top-pick 6/16 (38%).
- **calibration.py (n=14) shows textbook over-confidence**: 0.6-0.9 predicted
  bins realized ~0%, low 0.1-0.2 bin over-realized → points to **k too high**.
  BUT predictions_log has only **14 outcomes (threshold 15, short by 1)** and the
  signal is heavily amplified by one extreme variance day (4 straight draws).
  **k held at 0.38 this run.** Next run (Day-6 results → 18) run calibration.py
  formally and decide whether to cut k.
- Registered divergence record now **0/3** (USA lost, Ecuador lost, Uruguay only
  drew). All three headline divergences were "model more bullish on one side" and
  all failed.
- **adj change: Uruguay −0.15 → −0.08** (2026-06-16): Saudi match now played, so
  the match-specific CB doubts (R. Araujo/Gimenez) are retired; retained penalty
  reflects only de Arrascaeta's broken collarbone (multi-week, carries forward).
  Applied to report.csv (Uruguay champ 0.75%). (NB the late equaliser was Maxi
  Araujo, a winger — different player from the injured CB.)
- Next-day headline divergence (6/16, registered, watch only): **Argentina v
  Algeria — model Argentina 78% vs market 67% (+10pp).** Same "more bullish on the
  favourite" pattern that went 0-for yesterday — treat with caution. Day 6 is more
  mixed though: France & Austria are the rare cases where the model is LESS
  confident than the market on the favourite (each −4pp).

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
