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

As of **2026-06-18** (see docs/sessions/2026-06-18.md; the 06-12 bootstrap below remains the methodology baseline):

- Day 7 in — **K/L openers, two hits / two upsets** (double-sourced ESPN+FIFA+
  FOX/NBC/England Football/Outlook): England 4-2 Croatia (Kane brace, Bellingham +
  Rashford), Uzbekistan 1-3 Colombia (L.Díaz), Portugal 1-1 DR Congo (Ronaldo
  blank, Wissa equaliser), Ghana 1-0 Panama (Yirenkyi 90+5'). Elo score-only:
  England +25.8→2050 (biggest gain), Colombia +14.1→1996, **Portugal −21.3→1968**
  (drew a minnow), Ghana +32.9→1653. Champion top 15: **England 8.80→11.11 (+2.31,
  biggest mover, edge flips to +1.10pp); Portugal 7.11→5.54 (−1.57, biggest faller,
  edge −3.89); Colombia 3.33→4.04 (+0.71)**. Argentina passively +0.33→19.99 holds
  #1. Edges: **Argentina +12.1pp (strongest, stable), France +4.1, Spain +3.8,
  Colombia +2.1**; negatives Portugal −3.9 (widened) / Brazil −3.3 / Netherlands −2.2.
- **Backtest 22 model-vs-market matches: gap slightly narrowed** (model log-loss
  1.182 vs market 1.028, gap 0.154 < 6/17's 0.158). Model better on Colombia +
  England(≈tie), market better on Portugal + Ghana. Edge bets 18 × −10.33u (−57%
  ROI; Day-7 Colombia[A]+0.40 cashed, Portugal[H] & Panama[A] lost). Model-only
  log-loss keeps falling: **1.047 < 1.099**; top-pick 13/24 (54%).
- **calibration.py (n=22, run formally): still over-confident in high bins**
  (0.6-0.7 pred 0.636 vs realized 0.40; 0.8-0.9 pred 0.84 vs 0.33; 0.9-1.0 pred
  0.94 vs 0.50). **k held at 0.38** — n=22 has NOT yet reached the documented ~26
  trigger, the high bins still include the Day-5 four-draw + Spain 0-0 events plus
  the fresh Day-7 Portugal draw, and bins are only 2-5 each. **Forward trigger now
  imminent: if Day-8 (→~26 matches, Day-5 fading) still shows high-bin
  over-confidence, cut k 0.38 → ~0.34 (document in _doc).**
- Registered divergence record: "model more bullish on the favourite" now **1/5**
  (USA lost, Ecuador lost, Uruguay drew, Argentina HIT, **Portugal +11pp drew/MISS**).
  Altitude-type divergence **Colombia +7pp HIT** (Azteca 2240m, first win for that
  family). Panama +6pp underdog watch MISSED (Ghana won late).
- **No adj changes this run.** Uruguay held at −0.08 (de Arrascaeta collarbone,
  source comment restored to ratings.csv after the pandas snapshot stripped it).
  Canada held at −0.10 (Davies back in training but used cautiously — not a new
  injury); Mexico's Malagón Achilles already priced (Ochoa in).
- Next-day headline divergence (6/18, registered, watch only): **Czechia v South
  Africa — model Czechia 65% vs market 54% (+11.6pp).** Same "more bullish on the
  favourite" pattern (1/5 record, Portugal just missed). Secondary same-direction:
  **Switzerland +5pp**. Canada/Mexico ≈ market.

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
