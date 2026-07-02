# Contributing · 贡献指南

Thanks for your interest. This is a calibration-first prediction engine, and its
value depends entirely on discipline. Please read
[`skill/worldcup-prediction/SKILL.md`](skill/worldcup-prediction/SKILL.md) and the
conventions in [`AGENTS.md`](AGENTS.md) before opening a PR.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # numpy + pandas only
python3 skill/worldcup-prediction/scripts/calibration.py wc2026/predictions_log.csv
```

## Non-negotiable rules · 硬性规则

These come straight from `SKILL.md` and are enforced on every change:

1. **Agent gathers, scripts compute.** Never hand-compute a match probability;
   never let a script fabricate data.
2. **Provenance discipline.** Every data file carries dated `#` comments citing
   sources. Keep them when editing. Never present approximate/example data as
   fetched; label staleness.
3. **One Elo provider, one scale** (eloratings.net). FIFA rankings are not an input.
4. **`adj` column** is for injury/availability/tactical news only — documented with a
   reason and date, `|adj| ≤ 0.30` total. No head-to-head, no "big-game DNA".
5. **Re-fetch market data before any model-vs-market comparison.** Never score an
   edge against carried-over odds; if a live fetch is impossible, label the odds
   stale and mark the edge provisional.
6. **Probabilities, never verdicts.** Report misses honestly — a wrong high-confidence
   call is a finding, not something to bury.
7. **Calibrate, don't guess.** Re-tune `k` only against real market lines and only
   once ≥15 outcomes have accumulated.

## Scope of changes

- **Model / scripts** (`skill/worldcup-prediction/scripts/`): keep them deterministic
  and network-free. Add a short rationale in the PR and, where relevant, a calibration
  before/after (`calibration.py`).
- **Data** (`skill/worldcup-prediction/data/`): `config.json` and `bracket_2026.json`
  are single sources of truth — edit in place, document the change.
- **Working state** (`wc2026/`): append results/predictions with provenance; keep
  dated snapshots rather than overwriting history.
- Don't relocate the `skill/` tree — it is symlinked into `~/.claude/skills/` so the
  skill auto-triggers.

## Commit / PR style

- Clear messages describing *what* changed and *why*.
- One coherent concern per PR where practical.
- If a change affects predictions, include the calibration impact.

## Disclaimer

This project is analytical modeling, not betting advice. Contributions should
preserve that framing.
