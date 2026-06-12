# Factor Framework: What Drives Predictions and How Much

The model is layered by explanatory power. Do not flatten this hierarchy — the
most common failure mode in football prediction is giving narrative factors
(Tier 3 / noise) the same weight as the core signal (Tier 1).

## Tier 1 — Core signal (~70%+ of explainable variance)

| Factor | Model input | Operationalization |
|---|---|---|
| Team Elo rating | `elo` column | World Football Elo (eloratings.net), NOT FIFA ranking. Carries results, opponent quality, recency. |
| Squad market value | `mv_meur` column | Transfermarkt total squad value in EUR millions. Log-transformed in the model (the gap between 1500M and 1000M matters less than between 100M and 50M). Academic literature consistently finds this the strongest single hard covariate at national-team level. |
| Bookmaker odds | `odds.csv` | NOT a model input — the benchmark. The model's purpose is to find divergence from odds-implied probabilities, not to replicate them. |

Elo and market value are blended (default 60/40) because they fail differently:
Elo lags talent transitions (a golden generation maturing), market value ignores
team cohesion and management.

## Tier 2 — Squad and form corrections (±10–15% per match)

Applied through the `adj` column (z-units, sensible range −0.30 to +0.30) and
special-purpose columns:

- **Key injuries/suspensions**: not all absences are equal. A starting striker
  or playmaker out ≈ −0.10 to −0.20 adj; a rotation player ≈ −0.02. Estimate by
  the player's share of squad market value as a starting heuristic.
- **Club-season fatigue**: this WC starts ~2 weeks after European finals. Squads
  whose core played 55+ club matches (deep CL runs) get −0.05 to −0.10 early
  tournament, decaying as the tournament progresses.
- **Goalkeeper quality** (`keeper` column): negligible in 90 minutes, decisive in
  shootouts. Only used in the penalty model. Rate −1 to +1.
- **Set-piece efficiency**: ~30% of recent WC goals. No dedicated column; fold
  into `adj` (+0.05 for elite dead-ball teams, −0.05 for poor defensive setups).
- **Recent form**: already partly in Elo. Only add to `adj` for information Elo
  hasn't seen — e.g., a tactical overhaul or new manager since last matches.

**Discipline rule**: total |adj| should rarely exceed 0.30. If you find yourself
stacking +0.4 of adjustments, you are storytelling, not modeling.

## Tier 3 — Context (±3–8% per match; unusually important in 2026)

Handled automatically by `context_adjust()` when venue is supplied:

- **Altitude**: Mexico City (2240 m) and Guadalajara (1560 m) impose a real
  aerobic penalty on non-acclimatized squads. `altitude_ok=1` for CONMEBOL
  highland nations, Mexico, South Africa. Default penalty: λ ×0.90 at Azteca.
- **Heat**: June–July afternoon kickoffs (scheduled for European TV) in
  uncovered venues (Miami, Monterrey, Kansas City, Philadelphia). Suppresses
  tempo → both teams' λ reduced 3–6%. Covered/AC stadiums (Dallas, Houston,
  Atlanta, LA, Vancouver) neutralize this — check the venue file.
- **Quasi-home crowd** (`crowd` column): three hosts get full home advantage;
  Latin American teams get substantial support in US venues (Argentina, Brazil,
  Colombia, Panama, Haiti high). Converted to an Elo-equivalent bump (default
  60 pts per full crowd-share difference; classic home advantage ≈ 80–100).
- **Rest differential**: knockout stage only, `--rest-diff` or schedule data.
  ~2%/day λ effect.
- **Travel load**: with 16 venues across 4 time zones, cumulative travel varies
  enormously by group. Fold extreme cases into `adj` (−0.03 to −0.05); not
  separately modeled by default.

## Noise tier — deliberately excluded

Do not add these even if the user asks "shouldn't we consider...":

- **Head-to-head history**: near-zero predictive power at national level;
  different generations of players.
- **FIFA ranking**: methodologically inferior to Elo; never use as input.
- **Friendly results**: teams don't optimize for outcomes; exclude from Elo
  updates during the tournament.
- **"Tournament DNA" / "big-game mentality"**: survivorship narrative. Whatever
  is real in it is already priced into Elo and market value.
- **Historical titles count**: Italy (4 titles) failed to qualify three times
  running. The past is not the squad.

If the user insists on a noise-tier factor, implement it as a labeled `adj`
component so its effect is visible and reversible — and show them the
prediction with and without it.
