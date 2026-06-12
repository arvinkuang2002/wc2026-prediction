"""Monte Carlo simulator for the 2026 48-team World Cup format.

Simulates: 12 groups of 4 -> top 2 + 8 best thirds -> R32 -> ... -> Final.
Supports mid-tournament state: pass --results with group games already played
and only the remaining matches are simulated.

Output: per-team probabilities of reaching each stage + (optionally) edge vs
bookmaker-implied probabilities.

Usage:
  python simulate.py --ratings ../data/ratings_example.csv --sims 20000
  python simulate.py --ratings ratings.csv --results results.csv --odds odds.csv -o report.csv

results.csv columns: home,away,home_goals,away_goals          (group stage only)
odds.csv columns:    team,champion_odds_decimal               (e.g. Argentina,6.5)
"""
from __future__ import annotations
import argparse, itertools, json, os
from collections import defaultdict
import numpy as np
import pandas as pd
from model import (DATA_DIR, load_config, load_ratings, build_strengths,
                   context_adjust, match_lambdas, dc_score_matrix, sample_score)

STAGES = ["group", "r32", "r16", "qf", "sf", "final", "champion"]


def load_json(name):
    with open(os.path.join(DATA_DIR, name)) as f:
        return json.load(f)


def play_match(a, b, ratings, S, cfg, rng, venue=None):
    dS, ma, mb = context_adjust(a, b, ratings, cfg, venue)
    la, lb = match_lambdas(S[a], S[b], cfg, dS, ma, mb)
    return sample_score(dc_score_matrix(la, lb, cfg), rng)


def rank_group(teams, stats, rng):
    """FIFA tiebreakers: points, GD, GF, head-to-head points among tied, then random.
    (Fair-play points and drawing of lots approximated by random.)"""
    def key(t):
        s = stats[t]
        return (s["pts"], s["gd"], s["gf"], rng.random())
    ordered = sorted(teams, key=key, reverse=True)
    # head-to-head correction for exact ties on (pts, gd, gf)
    i = 0
    while i < len(ordered) - 1:
        j = i + 1
        sig = lambda t: (stats[t]["pts"], stats[t]["gd"], stats[t]["gf"])
        while j < len(ordered) and sig(ordered[j]) == sig(ordered[i]):
            j += 1
        if j - i > 1:
            tied = ordered[i:j]
            h2h = {t: 0 for t in tied}
            for (h, a), (gh, ga) in stats["_played"].items():
                if h in h2h and a in h2h:
                    h2h[h] += 3 if gh > ga else (1 if gh == ga else 0)
                    h2h[a] += 3 if ga > gh else (1 if gh == ga else 0)
            ordered[i:j] = sorted(tied, key=lambda t: (h2h[t], rng.random()), reverse=True)
        i = j
    return ordered


def simulate_group(teams, played, ratings, S, cfg, rng):
    stats = {t: {"pts": 0, "gd": 0, "gf": 0} for t in teams}
    stats["_played"] = {}
    for h, a in itertools.combinations(teams, 2):
        if (h, a) in played:
            gh, ga = played[(h, a)]
        elif (a, h) in played:
            ga, gh = played[(a, h)]
        else:
            gh, ga = play_match(h, a, ratings, S, cfg, rng)
        stats["_played"][(h, a)] = (gh, ga)
        for t, gf, gc in ((h, gh, ga), (a, ga, gh)):
            stats[t]["gf"] += gf
            stats[t]["gd"] += gf - gc
            stats[t]["pts"] += 3 if gf > gc else (1 if gf == gc else 0)
    return rank_group(teams, stats, rng), stats


def simulate_knockout_match(a, b, ratings, S, cfg, rng, venue=None):
    ga, gb = play_match(a, b, ratings, S, cfg, rng, venue)
    if ga != gb:
        return a if ga > gb else b
    # extra time: 30-min mini match
    dS, ma, mb = context_adjust(a, b, ratings, cfg, venue)
    f = cfg["knockout"]["extra_time_lambda_factor"]
    la, lb = match_lambdas(S[a], S[b], cfg, dS, ma, mb)
    ea, eb = sample_score(dc_score_matrix(la * f, lb * f, cfg), rng)
    if ea != eb:
        return a if ea > eb else b
    # penalties: keeper edge
    ko = cfg["knockout"]
    p = 0.5 + ko["penalty_keeper_edge"] * (ratings.at[a, "keeper"] - ratings.at[b, "keeper"])
    p = min(max(p, ko["penalty_clip"][0]), ko["penalty_clip"][1])
    return a if rng.random() < p else b


def assign_thirds(third_ranked, bracket):
    """Approximation: qualified thirds assigned to T-slots in group-letter order.
    See bracket_2026.json _meta for how to refine to FIFA's official allocation."""
    by_letter = sorted(third_ranked, key=lambda x: x[1])  # (team, group_letter)
    t_slots = sorted(s for m in bracket["r32"] for s in m["slots"] if s.startswith("T"))
    return dict(zip(t_slots, (t for t, _ in by_letter)))


def simulate_once(groups, bracket, played, ratings, S, cfg, rng, venues):
    reached = {}
    winners, runners, thirds = {}, {}, []
    for letter, teams in groups.items():
        order, stats = simulate_group(teams, played, ratings, S, cfg, rng)
        winners[letter], runners[letter] = order[0], order[1]
        t3 = order[2]
        thirds.append((t3, letter, stats[t3]["pts"], stats[t3]["gd"], stats[t3]["gf"]))
        for t in teams:
            reached[t] = "group"
    thirds.sort(key=lambda x: (x[2], x[3], x[4], rng.random()), reverse=True)
    qualified_thirds = [(t, letter) for t, letter, *_ in thirds[:8]]
    slot_map = {f"W_{l}": winners[l] for l in groups} | {f"R_{l}": runners[l] for l in groups}
    slot_map |= assign_thirds(qualified_thirds, bracket)

    current = {}
    for m in bracket["r32"]:
        a, b = slot_map[m["slots"][0]], slot_map[m["slots"][1]]
        reached[a] = reached[b] = "r32"
        venue = venues.get(m["venue"]) if m.get("venue") else None
        current[m["id"]] = simulate_knockout_match(a, b, ratings, S, cfg, rng, venue)

    r16_pairs = [(current[x], current[y]) for x, y in bracket["r16"]]
    for stage, pairing in [("r16", None), ("qf", bracket["qf"]), ("sf", bracket["sf"])]:
        nxt = []
        pairs = r16_pairs if stage == "r16" else [(prev[i], prev[j]) for i, j in pairing]
        for a, b in pairs:
            reached[a] = reached[b] = stage
            nxt.append(simulate_knockout_match(a, b, ratings, S, cfg, rng))
        prev = nxt
    a, b = prev
    reached[a] = reached[b] = "final"
    champ = simulate_knockout_match(a, b, ratings, S, cfg, rng, venues.get(bracket["final_venue"]))
    reached[champ] = "champion"
    return reached


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ratings", default=os.path.join(DATA_DIR, "ratings_example.csv"))
    ap.add_argument("--results", default=None, help="CSV of group games already played")
    ap.add_argument("--odds", default=None, help="CSV: team,champion_odds_decimal")
    ap.add_argument("--sims", type=int, default=None)
    ap.add_argument("-o", "--output", default=None)
    args = ap.parse_args()

    cfg = load_config()
    n_sims = args.sims or cfg["simulation"]["n_sims"]
    rng = np.random.default_rng(cfg["simulation"]["seed"])
    groups = load_json("groups_2026.json")["groups"]
    bracket = load_json("bracket_2026.json")
    venues = load_json("venues_2026.json")["venues"]
    ratings = load_ratings(args.ratings)
    S = build_strengths(ratings, cfg)

    all_teams = [t for ts in groups.values() for t in ts]
    missing = set(all_teams) - set(ratings.index)
    if missing:
        raise SystemExit(f"Teams missing from ratings file: {missing}")

    played = {}
    if args.results:
        for _, r in pd.read_csv(args.results, comment="#").iterrows():
            played[(r["home"], r["away"])] = (int(r["home_goals"]), int(r["away_goals"]))

    stage_idx = {s: i for i, s in enumerate(STAGES)}
    counts = {t: np.zeros(len(STAGES)) for t in all_teams}
    for _ in range(n_sims):
        reached = simulate_once(groups, bracket, played, ratings, S, cfg, rng, venues)
        for t, st in reached.items():
            counts[t][: stage_idx[st] + 1] += 1  # reaching stage X implies all earlier

    rows = []
    for t in all_teams:
        c = counts[t] / n_sims
        rows.append({"team": t, "P_r32": c[1], "P_r16": c[2], "P_qf": c[3],
                     "P_sf": c[4], "P_final": c[5], "P_champion": c[6]})
    df = pd.DataFrame(rows).set_index("team").sort_values("P_champion", ascending=False)

    if args.odds:
        odds = pd.read_csv(args.odds, comment="#").set_index("team")
        raw = 1.0 / odds["champion_odds_decimal"]
        implied = raw / raw.sum()  # proportional margin removal
        df["mkt_implied"] = implied
        df["edge"] = df["P_champion"] - df["mkt_implied"]
        df["edge_ratio"] = df["P_champion"] / df["mkt_implied"]

    pd.set_option("display.float_format", lambda x: f"{x:.3f}")
    print(f"\n=== {n_sims} simulations | {len(played)} group results locked in ===")
    print(df.head(20).to_string())
    if args.output:
        df.to_csv(args.output)
        print(f"\nFull table written to {args.output}")


if __name__ == "__main__":
    main()
