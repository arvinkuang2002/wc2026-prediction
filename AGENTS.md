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
  ├── data/                  # groups/venues/bracket/config (bracket VERIFIED official 2026-06-12; config k RECALIBRATED 0.38→0.34 on 2026-06-19; NOTE: this branch's 06-22~30 provisional predictions were computed at k=0.38 pre-merge — flagged for re-run at 0.34)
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

As of **2026-06-24** (see docs/sessions/2026-06-24.md; the 06-12 bootstrap below remains the methodology baseline):

> ✅ **Optimization landed 2026-07-02** (docs/sessions/2026-07-02.md): (1) the minnow
> blowout-bin fix is now IMPLEMENTED as an opt-in 1X2 overlay — `model.py --tail-shrink`,
> params in config `tail_shrink` (opponent Elo<1650, cap 0.70, keep 25% of excess;
> validated on n=54 time-split: fit LL 1.006→0.925, holdout ~unharmed). It does NOT touch
> the score matrix or simulate.py. (2) Root-cause data fix begun: Cape Verde 1550→1622
> (live eloratings.net 07-02; was a 1500 floor-default bootstrap). Remaining floor-default
> minnows are eliminated teams — fix on sight if any re-enter scope. (3) Global temperature
> scaling / lowering k REJECTED by holdout — do not revisit without new evidence.

> ⚠️ **k divergence note (merge 2026-07-01):** canonical `config.json` was RECALIBRATED **0.38→0.34 on 2026-06-19** (origin/main commit ded5042). This Current-state narrative and ALL 06-22~30 provisional R32 work on this branch were computed at **k=0.38**, and the R32 ratings snapshot is single-source. Both are flagged — re-run against k=0.34 + double-sourced results before treating any 06-22~30 edge as canonical. See docs/sessions/2026-06-30.md.

- **MD2 done; MD3 begun. 48 group matches recorded (through Day 13).** Day 13 (6/23, K/L MD2): **Portugal 5-0
  Uzbekistan** (Ronaldo brace), **Colombia 1-0 DR Congo** (+16pp edge cashed but only 1-0, DRC nearly held again),
  **England 0-0 Ghana** (model 80.3% H → **minnow hole #6**), **Panama 0-1 Croatia** (Budimir). Model **3/4 top-picks**,
  still beat market LL 0.704 vs 0.776 (won even England 0-0 on LL). (Day 12 6/22 I/J: France 3-0 Iraq, Norway 3-2 Senegal,
  Argentina 2-0 Austria [Messi → all-time WC top scorer; +7pp edge cashed], Algeria 2-1 Jordan — model 4/4.) Elo score-only.
- **Minnow over-confidence is THE systematic hole (6× confirmed).** Cape Verde 0-0 Spain, NZ 2-2 Iran, DR Congo 1-1
  Portugal, Egypt 1-1 Belgium, Ecuador 0-0 Curacao, **England 0-0 Ghana**. Calibration 06-24 (n=38): **0.8-0.9 bin
  realizes 0.20** (predicted 0.846 — the hole's epicentre, 5 picks/1 hit); 0.9-1.0 realizes 0.667; competitive bins
  GOOD (0.7-0.8 realized 0.857, 0.5-0.6→0.60). **Diagnosis locked: NOT overfitting — it's structural overconfidence
  in the 80-90% blowout bin. DO NOT lower k** (would break the good competitive bins); fix = soft minnow Elo floor / tail shrinkage.
- **Champion race** (model P from 06-24 ratings × 06-24 odds, conv.8): Argentina **24.8**, Spain **19.5**, France 16.2,
  England 9.4, Portugal 5.8, Brazil 4.4, Germany 3.9, Colombia 3.4, Norway 2.7, Netherlands 2.1. Edges: Argentina
  **+14.0pp** (biggest, GREW again — market still 7.50), Spain **+6.1**, Colombia +1.8 (best ratio 2.12) (positives);
  Netherlands **−2.7** (worst ratio), **England −2.1** (DROPPED: 0-0 Ghana cost 20 Elo, champ 10.8→9.4), Germany −1.9,
  Brazil −1.4, Portugal −1.0, France +0.1 (≈market, #1 at 5.00). odds.csv 06-24 = FanDuel board UNCHANGED from 06-23 (single-book, flagged).
- **Backtest (n=38 vs-market / 48 played)**: model LL **1.014** vs market **0.941** (gap narrowed to **0.073** from 0.090);
  top-pick **61% each**; calibration.py n=38: Brier 0.613, LL 1.014. Edge-bet: 6/22 Argentina +7pp & 6/23 Colombia +16pp both cashed.
- ratings.csv updated in place (8 Elo from 6/23: Portugal+19/Ghana+20/Croatia+13/Colombia+4 up; England−20/Uzbekistan−19/
  Panama−13/DRCongo−4 down; comments+adj kept); snapshot ratings_2026-06-24.csv. **report.csv = 06-24 baseline**; report_2026-06-23 archived.
- **Today predicted (6/24 Day 14, Group A/B/C MD3 — SIX matches/3 groups; ⚠️ standings/rotation context NOT in model)**:
  *A:* Czechia v **Mexico** 15/24/**61** (Azteca **ALTITUDE**; Mexico +12.6pp but already won group → rotation → discount; pred **Mexico 2-0**),
  South Africa v **South Korea** 10/20/**70** (BBVA; SK +12.9pp, cleanest edge; pred **SK 2-0**). *B:* Switzerland v Canada
  **43**/28/29 (BC Place, Canada de-facto host; ≈market toss-up; pred **1-1**), Bosnia v Qatar **55**/26/20 (Lumen; model
  −12.4pp on Bosnia, contrarian; dead rubber; pred **Bosnia 1-0**). *C (initially missed, added):* Scotland v **Brazil**
  7.5/17.5/**75** (Hard Rock; Brazil +5.7pp but already top group → rotation; pred **Brazil 2-0**), **Morocco** v Haiti
  **76**/16.5/7.5 (Mercedes-Benz; ≈market −4.2pp; pred **Morocco 2-0**). All six pre-logged.
- **adj state**: still live: Canada −0.10 (Bombito), Uruguay −0.15 (de Arrascaeta), Brazil −0.12,
  Netherlands −0.12, Germany −0.05, Spain −0.05, England −0.03, Argentina −0.03, France −0.02. Morocco 0 (Aguerd back).
- **Schedule note: MD3 runs 3 groups/day (6 matches).** 6/24 = A+B+C. **Next slate 6/25 (Day 15) = D+E+F MD3 (6 matches**,
  incl Group D: USA/Paraguay/Australia/Turkiye) — confirm exact fixtures/venues from schedule before running.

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

# single match (always pass --venue when known; add --tail-shrink vs minnow
# opponents — the validated blowout-bin overlay, see config tail_shrink._doc)
python3 skill/worldcup-prediction/scripts/model.py "Brazil" "Morocco" \
  --venue "Estadio BBVA" --ratings wc2026/ratings.csv --tail-shrink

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
