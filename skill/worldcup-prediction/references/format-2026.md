# 2026 Tournament Format (first 48-team World Cup)

Dates: June 11 – July 19, 2026. Hosts: USA (11 venues) / Mexico (3) / Canada (2).
104 matches total: 72 group + 32 knockout. Final: MetLife Stadium, July 19.

## Group stage

12 groups (A–L) of 4; single round-robin (3 matches each). Advance to the
Round of 32: **all 12 winners, all 12 runners-up, and the 8 best third-placed
teams** (32 of 48 teams advance — 67%, the most forgiving group stage in WC
history; upsets in group play matter less than people intuit, what matters is
seeding into an easier knockout path).

**In-group tiebreakers** (FIFA order): points → goal difference → goals scored
→ head-to-head points among tied teams → h2h GD → h2h GF → fair play points →
drawing of lots. The simulator implements through h2h points and randomizes
the rest (fair-play data isn't worth modeling).

**Third-place ranking** (for the 8 qualifying spots): points → GD → GF → fair
play → lots. Simulator randomizes after GF.

## Knockout

R32 (Jun 28–Jul 3) → R16 (Jul 4–7) → QF (Jul 9–11) → SF (Jul 14–15) → Final.
Single elimination; level after 90' → 30' extra time → penalties.

**Critical modeling note — bracket asymmetry**: FIFA placed the top two seeds
on opposite bracket halves, but with 12 group winners and path difficulty
depending on *which* groups supply the qualifying thirds, knockout paths vary
enormously in difficulty. This is exactly where Monte Carlo beats intuition:
two teams of equal strength can have 2x different semifinal probabilities
purely from bracket position. Always interpret a team's champion probability
jointly with its path (the P_r16/P_qf/P_sf columns show where the wall is).

**Third-place allocation**: FIFA maps the 8 qualified thirds to specific R32
matches via an official combination table (which depends on which 8 of the 12
groups they come from). The simulator approximates with group-letter ordering.
Refine `assign_thirds()` in simulate.py against the official table if doing
serious bracket-path analysis.

## Why this format changes prediction strategy vs 2022

1. **Group survival is near-guaranteed for top-30 teams** → group-stage upsets
   are about seeding, not survival. A favorite finishing 2nd instead of 1st can
   matter more than a favorite drawing a minnow.
2. **One extra knockout round** → even the best team must win 5 straight
   knockout matches (was 4). Compounding randomness: champion probabilities are
   structurally lower than past WCs. A 20% favorite is a HUGE favorite in this
   format.
3. **Geography is a real variable** → 4 time zones, altitude range 0–2240 m,
   climate from Vancouver to Monterrey. Check venue context for every
   prediction; it's free accuracy.
