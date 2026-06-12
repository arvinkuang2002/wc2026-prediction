# Data Sources and Fetch Strategy

The scripts are deliberately network-free: **the agent gathers data, the
scripts do math**. This keeps the math reproducible and lets data collection
adapt to whatever access the current environment has (web search, fetch,
browser, MCP).

## Per-input sources

| Input | Primary source | Fallback / notes |
|---|---|---|
| `elo` | eloratings.net (World Football Elo) | Search "site Elo ratings <team>"; Wikipedia mirrors current values. Update via `update_ratings.py` during the tournament instead of re-scraping. |
| `mv_meur` | Transfermarkt squad pages (national team → squad total value) | Heavy anti-bot; prefer web search snippets ("Transfermarkt <team> national team squad value 2026") over direct scraping. Refresh only if rosters change. |
| Odds | football-data.co.uk (free CSVs), The Odds API (free tier), or search "World Cup 2026 winner odds <bookmaker>" | Convert decimal odds → implied prob with proportional margin removal (simulate.py does this). Outright champion odds are enough for edge analysis; match odds enable calibration anchoring. |
| Fixtures/results/venues | FIFA official schedule; Wikipedia "2026 FIFA World Cup" (well maintained, easy to parse) | Wikipedia is usually the most fetch-friendly. |
| xG per match | FBref (Opta data), FotMob | Optional but strongly recommended for `update_ratings.py` — xG-blended Elo updates are much less noisy than score-only. |
| Injuries/suspensions | Search per team before each matchday | Feed into `adj`, document each adjustment in a comment line in ratings.csv. |
| Bracket structure | FIFA official R32 schedule | **Required once**: data/bracket_2026.json ships as a flagged placeholder — verify and correct it before knockout-stage analysis. |

## Workflow discipline

1. **Cache everything**: write fetched data into the working files
   (ratings.csv, results.csv, odds.csv) with a dated comment line. Never
   re-fetch what hasn't changed.
2. **Date-stamp ratings files**: `ratings_2026-06-15.csv` — you will want to
   compare model snapshots over time.
3. **One source of truth per number**: if Elo comes from eloratings.net on day
   1, don't mix in another provider's Elo on day 5 (different scales).
4. **Network-restricted environments** (e.g., mainland China without proxy):
   Wikipedia and football-data.co.uk are often the most accessible; the user
   may also have a VPS/proxy route. If a source is unreachable, say so and
   fall back — never silently substitute guessed numbers for fetched ones.
   Approximate values are acceptable ONLY when labeled approximate in the file.

## Odds → implied probability

```
raw_i = 1 / decimal_odds_i
implied_i = raw_i / sum(raw)      # strips the bookmaker margin (overround)
```

Longshot bias warning: bookmakers systematically overprice 100-1 teams (demand
for lottery tickets). A model edge on a sub-1% team is usually margin artifact,
not alpha. Trust edges in the 3%–40% probability band most.
