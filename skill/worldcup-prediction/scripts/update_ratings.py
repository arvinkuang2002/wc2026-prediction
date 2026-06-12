"""Update Elo ratings from played matches (run after each matchday).

Follows eloratings.net conventions: K=50 for World Cup finals matches,
margin-of-victory multiplier, expected score from logistic curve.
Optional xG blend: if results.csv has xg_home/xg_away columns, the 'actual'
performance is blended between the real result and an xG-implied result --
this de-noises updates (a lucky 1-0 win with xG 0.4-2.1 shouldn't move
ratings as much as a deserved one).

Usage:
  python update_ratings.py --ratings ratings.csv --results results.csv -o ratings_updated.csv

Then re-run simulate.py with the updated ratings. Market values (mv_meur)
are NOT updated here -- refresh those manually from Transfermarkt if rosters change.
"""
from __future__ import annotations
import argparse, os
import pandas as pd
from model import DATA_DIR, load_config, load_ratings


def expected(ra, rb):
    return 1.0 / (1.0 + 10 ** (-(ra - rb) / 400.0))


def mov_multiplier(margin):
    if margin <= 1:
        return 1.0
    if margin == 2:
        return 1.5
    return (11 + margin) / 8.0


def result_value(gf, ga):
    return 1.0 if gf > ga else (0.5 if gf == ga else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()

    cfg = load_config()["elo_update"]
    ratings = load_ratings(args.ratings)
    results = pd.read_csv(args.results, comment="#")
    has_xg = {"xg_home", "xg_away"}.issubset(results.columns)

    for _, m in results.iterrows():
        h, a = m["home"], m["away"]
        if h not in ratings.index or a not in ratings.index:
            print(f"  ! skipping {h} vs {a}: team not in ratings")
            continue
        gh, ga = int(m["home_goals"]), int(m["away_goals"])
        actual = result_value(gh, ga)
        if cfg["use_xg_blend"] and has_xg and pd.notna(m["xg_home"]):
            xg_diff = float(m["xg_home"]) - float(m["xg_away"])
            xg_result = 1.0 / (1.0 + 10 ** (-xg_diff / 1.2))  # logistic on xG diff
            actual = (1 - cfg["xg_weight"]) * actual + cfg["xg_weight"] * xg_result
        exp = expected(ratings.at[h, "elo"], ratings.at[a, "elo"])
        delta = cfg["k_factor"] * mov_multiplier(abs(gh - ga)) * (actual - exp)
        ratings.at[h, "elo"] += delta
        ratings.at[a, "elo"] -= delta
        print(f"  {h} {gh}-{ga} {a}: {h} {delta:+.1f} -> {ratings.at[h,'elo']:.0f}, {a} {-delta:+.1f} -> {ratings.at[a,'elo']:.0f}")

    ratings.reset_index().to_csv(args.output, index=False)
    print(f"\nUpdated ratings written to {args.output}")


if __name__ == "__main__":
    main()
