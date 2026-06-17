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

As of **2026-06-17** (see docs/sessions/2026-06-17.md; the 06-12 bootstrap below remains the methodology baseline):

- Day 6 in — **first no-draw matchday since Day 4; model rebounded** (double-sourced
  ESPN+FIFA+FOX/AlJazeera/CBS): France 3-1 Senegal (Mbappé brace, breaks France
  scoring record), Iraq 1-4 Norway (Haaland brace), Argentina 3-0 Algeria (**Messi
  hat-trick, ties Klose's 16 WC goals**), Austria 3-1 Jordan. **All four model
  top-picks hit.** Elo score-only: France +18.5→2081, Norway +12.3→1926, Argentina
  +8.5→2124, Austria +24.2→1842 (biggest). Champion top 15: **France 15.78→18.19
  (+2.41, the 3-1) — biggest mover; Argentina 19.6→19.66 now #1, Spain 20.0→19.12
  (−0.88, passive) now #2; Norway 1.78→2.27 (+0.49)**. Edges: **Argentina +11.7pp
  (strongest, stable), France +4.2pp (widened on the rout), Spain +3.9pp (passively
  narrowed)**; negatives Brazil −3.1 / Portugal −2.3 / Netherlands −2.0 (all stable).
- **Backtest 18 model-vs-market matches: gap narrowed back in** (model log-loss
  1.215 vs market 1.057, gap 0.158 < 6/16's 0.209). Model won 2 of Day 6's 4
  (Iraq-Norway, Argentina-Algeria). Edge bets 15 × −8.73u (−58% ROI, up from −67%;
  Day-6 Argentina[H]+0.40 & Norway[A]+0.22 cashed). Model-only log-loss **back
  below coin-flip: 1.067 < 1.099**; top-pick 10/20 (50%).
- **calibration.py (n=18 ≥ threshold, run formally): still over-confident in high
  bins** (0.6-1.0 predicted realized 0.40-0.50 < predicted), BUT signal is
  dominated by two extreme-variance events (Day-5 four draws + Spain 0-0); the
  clean Day-6 normal matchday had favourites all win. **k held at 0.38** —
  anchor-based calibration (fav_bias≈0@0.38) not overturned by one week with two
  high-variance days; bins only 1-5 each. **Forward trigger: if high-bin
  over-confidence persists after Day 7-8 (→~26 matches) once the Day-5 event no
  longer dominates, cut k 0.38 → ~0.34 (document in _doc).**
- Registered divergence record now **1/4**: Day-6 headline **Argentina +11pp (78%
  vs 67%) HIT** — first win for the "model more bullish on the favourite" pattern
  after it went 0-for through Day 5 (USA lost, Ecuador lost, Uruguay drew).
- **No adj changes this run.** Uruguay held at −0.08 (de Arrascaeta collarbone,
  multi-week; source comment restored to ratings.csv after the pandas snapshot
  stripped it). England's Livramento→Chalobah and Croatia's Modrić cheek doubt
  both below the confirmed-out + double-source threshold.
- Next-day headline divergence (6/17, registered, watch only): **Portugal v DR
  Congo — model Portugal 86% vs market 74% (+11pp).** Same "more bullish on the
  favourite" pattern (1/4 record). Secondary, opposite-direction watches:
  **Colombia +7pp** (Azteca 2240m altitude, Colombia altitude_ok=1 vs Uzbekistan 0)
  and **Panama +6pp / Ghana −7pp** (rare case of model favouring the underdog).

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
