# Modeling Notes: Methodology, Calibration, Updating

## Goal model: why Dixon-Coles over plain Poisson

Football scores are approximately Poisson, but independent Poisson misprices
low-scoring outcomes (0-0, 1-1 occur more often than independence implies;
1-0/0-1 less). Dixon-Coles applies a correlation correction τ to the four
low-score cells with parameter ρ (default −0.10), then renormalizes. For
knockout matches where draws matter (extra time/penalty paths), this correction
is worth real probability mass.

Strength → goals mapping:
```
λ_A = base · exp(k·(S_A − S_B + context)) · context_mults
```
- `base` = 1.30 (average goals per team per WC match)
- `k` controls how strongly the rating gap converts to goal expectation.
  **k is the single most important calibration knob.** Default 0.30.

## Calibration: do this before trusting any output

1. Pick 5–10 upcoming matches with liquid bookmaker 1X2 odds.
2. Run `model.py` on each; compare model probabilities to margin-stripped
   implied probabilities.
3. If the model is systematically more confident than the market in favorites →
   lower `k` (or shrink `adj` values). Systematically less confident → raise `k`.
4. Sanity anchors: an evenly-matched WC game runs ≈ 35/30/35; a top-5 vs
   bottom-8 mismatch ≈ 80/13/7.

The market is the most efficient aggregator available — being calibrated to it
on AVERAGE while disagreeing on SPECIFIC matches is precisely the goal. (Same
logic as expectation-gap equity analysis: don't fight the market's average
pricing, find the specific mispricings.)

During the tournament, log every pre-match prediction to predictions_log.csv
(`p_home,p_draw,p_away,outcome`) and run `calibration.py` after each round.
With 72 group matches you get a genuinely meaningful calibration sample by the
end of the group stage.

## In-tournament updating (Bayesian spirit, Elo mechanics)

After each matchday:
1. Append results (with xG if available) to results.csv.
2. `update_ratings.py` → new ratings file. The xG blend (default 40%) matters:
   a 1-0 win with xG 0.4–2.1 is bad news in disguise; score-only updating
   would reward it.
3. Re-run `simulate.py --results results.csv` with the updated ratings —
   played group matches are locked to their actual outcomes, the rest is
   simulated fresh.

Restraint principles:
- K=50 over 3 group games moves ratings ±40–60 pts max. That's intended.
  Three matches is a tiny sample; a model that swings violently on group
  results is chasing noise (the football equivalent of momentum-chasing after
  one earnings print).
- Do NOT manually pile `adj` changes on top of Elo updates for the same
  information — that double-counts.
- Big legitimate updates come from NEW information: injury to a key player,
  a tactical identity revealed (e.g., a team pressing far better than its
  pre-tournament Elo "knows").

## Penalty shootouts

~25–30% of knockout matches historically reach penalties. Treated as
near-coin-flip with a keeper-quality tilt (default ±6% per keeper z-unit,
clipped to 35–65%). Resist the urge to model "penalty-taking culture" — the
sample sizes behind those narratives are tiny.

## Honest output: what the model can and cannot say

- It CANNOT reliably pick the champion. Best-in-class models give the favorite
  15–25% in this format. Anyone claiming more confidence is miscalibrated.
- It CAN say: which teams the market misprices (edge table), where each team's
  path gets hard (stage-probability profile), how much a specific injury or
  venue shifts a given match (counterfactual runs).
- Always report probabilities, never verdicts. "Argentina 21% vs market 17% —
  model sees +4pp of unpriced value, driven mainly by an easy bracket half" is
  a complete sentence. "Argentina will win" is not a model output.
