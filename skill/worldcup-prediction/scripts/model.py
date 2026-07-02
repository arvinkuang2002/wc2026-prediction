"""worldcup-prediction core model.

Pipeline: ratings.csv -> composite strength -> context-adjusted Poisson lambdas
-> Dixon-Coles score matrix -> match outcome probabilities / sampled scores.

Pure math, no network access. The agent (Claude) is responsible for gathering
fresh data into the CSV inputs; these scripts are deterministic given inputs.
"""
from __future__ import annotations
import json, math, os
import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def load_config(path=None):
    with open(path or os.path.join(DATA_DIR, "config.json")) as f:
        return json.load(f)


def load_ratings(path):
    df = pd.read_csv(path, comment="#")
    req = {"team", "elo", "mv_meur"}
    missing = req - set(df.columns)
    if missing:
        raise ValueError(f"ratings file missing columns: {missing}")
    for col, default in [("adj", 0.0), ("keeper", 0.0), ("crowd", 0.1), ("altitude_ok", 0)]:
        if col not in df.columns:
            df[col] = default
    for col in ("elo", "mv_meur", "adj", "keeper", "crowd"):
        df[col] = df[col].astype(float)
    return df.set_index("team")


def build_strengths(ratings: pd.DataFrame, cfg) -> pd.Series:
    """Composite strength in z-units: blend of Elo and log market value, plus manual adj."""
    z_elo = (ratings["elo"] - ratings["elo"].mean()) / ratings["elo"].std()
    log_mv = np.log(ratings["mv_meur"].clip(lower=1.0))
    z_mv = (log_mv - log_mv.mean()) / log_mv.std()
    w = cfg["strength"]
    return w["w_elo"] * z_elo + w["w_mv"] * z_mv + ratings["adj"]


def context_adjust(team_a, team_b, ratings, cfg, venue=None, rest_diff_days=0.0):
    """Returns (dS extra strength for A in z-units, mult_a, mult_b) from venue context.

    Crowd: quasi-home advantage at nominally neutral venues, converted Elo->z (~1 z ≈ 170 Elo pts
    for a typical WC field; we use the configured crowd_elo and a fixed 170 conversion).
    Altitude: lambda penalty for the non-acclimatized side, scaled by venue altitude.
    Heat: suppresses both lambdas at uncovered hot venues.
    Rest: knockout-stage recovery-day advantage.
    """
    ctx = cfg["context"]
    mult_a = mult_b = 1.0
    dS = ctx["crowd_elo"] * (ratings.at[team_a, "crowd"] - ratings.at[team_b, "crowd"]) / 170.0
    if venue:
        alt = venue.get("altitude_m", 0)
        thr = ctx["altitude_threshold_m"]
        if alt > thr:
            frac = min(1.0, (alt - thr) / (2240 - thr))
            pen = 1.0 - frac * (1.0 - ctx["altitude_penalty_at_2240"])
            if not ratings.at[team_a, "altitude_ok"]:
                mult_a *= pen
            if not ratings.at[team_b, "altitude_ok"]:
                mult_b *= pen
        if not venue.get("covered", False):
            m = ctx["heat_total_mult"][int(venue.get("heat_risk", 0))]
            mult_a *= m
            mult_b *= m
    if rest_diff_days:
        mult_a *= 1.0 + ctx["rest_per_day"] * rest_diff_days
        mult_b *= 1.0 - ctx["rest_per_day"] * rest_diff_days
    return dS, mult_a, mult_b


def match_lambdas(S_a, S_b, cfg, dS=0.0, mult_a=1.0, mult_b=1.0):
    g = cfg["goals"]
    d = (S_a - S_b) + dS
    return g["base"] * math.exp(g["k"] * d) * mult_a, g["base"] * math.exp(-g["k"] * d) * mult_b


def dc_score_matrix(lam_a, lam_b, cfg):
    """Dixon-Coles adjusted bivariate Poisson score matrix, renormalized to sum to 1."""
    g = cfg["goals"]
    n = g["max_goals"] + 1
    rho = g["rho"]
    ga = np.array([math.exp(-lam_a) * lam_a ** i / math.factorial(i) for i in range(n)])
    gb = np.array([math.exp(-lam_b) * lam_b ** j / math.factorial(j) for j in range(n)])
    M = np.outer(ga, gb)
    M[0, 0] *= 1 - lam_a * lam_b * rho
    M[0, 1] *= 1 + lam_a * rho
    M[1, 0] *= 1 + lam_b * rho
    M[1, 1] *= 1 - rho
    return M / M.sum()


def outcome_probs(M):
    return float(np.tril(M, -1).sum()), float(np.trace(M)), float(np.triu(M, 1).sum())  # win_a, draw, win_b


def sample_score(M, rng):
    flat = rng.choice(M.size, p=M.ravel())
    return divmod(int(flat), M.shape[1])  # (goals_a, goals_b)


def predict(team_a, team_b, ratings, strengths, cfg, venue=None, rest_diff=0.0):
    dS, ma, mb = context_adjust(team_a, team_b, ratings, cfg, venue, rest_diff)
    la, lb = match_lambdas(strengths[team_a], strengths[team_b], cfg, dS, ma, mb)
    M = dc_score_matrix(la, lb, cfg)
    pa, pd_, pb = outcome_probs(M)
    return {"lambda_a": la, "lambda_b": lb, "p_win_a": pa, "p_draw": pd_, "p_win_b": pb, "matrix": M}


def tail_shrink_probs(p_win_a, p_draw, p_win_b, elo_a, elo_b, cfg):
    """Conditional favourite-tail shrinkage (1X2 overlay; see config tail_shrink._doc).

    Fires only when the favourite's win prob exceeds the cap AND the opponent's
    Elo is below the minnow threshold. The score matrix is deliberately left
    untouched — this corrects the documented blowout-bin over-confidence without
    disturbing spreads/totals or simulate.py.
    Returns (p_win_a, p_draw, p_win_b, triggered).
    """
    ts = cfg.get("tail_shrink")
    if not ts:
        return p_win_a, p_draw, p_win_b, False
    p = [p_win_a, p_draw, p_win_b]
    fav = 0 if p_win_a >= p_win_b else 2
    opp_elo = elo_b if fav == 0 else elo_a
    if p[fav] <= ts["cap"] or opp_elo >= ts["opponent_elo_below"]:
        return p_win_a, p_draw, p_win_b, False
    excess = (p[fav] - ts["cap"]) * (1.0 - ts["keep_excess"])
    p[fav] -= excess
    others = [i for i in range(3) if i != fav]
    rest = p[others[0]] + p[others[1]]
    p[others[0]] += excess * (p[others[0]] / rest)
    p[others[1]] += excess * (p[others[1]] / rest)
    return p[0], p[1], p[2], True


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Predict one match: python model.py 'Brazil' 'Morocco' [--venue 'Estadio Azteca']")
    ap.add_argument("team_a"); ap.add_argument("team_b")
    ap.add_argument("--venue", default=None)
    ap.add_argument("--ratings", default=os.path.join(DATA_DIR, "ratings_example.csv"))
    ap.add_argument("--rest-diff", type=float, default=0.0, help="rest days advantage for team_a (negative if disadvantage)")
    ap.add_argument("--tail-shrink", action="store_true",
                    help="apply the conditional minnow tail-shrinkage overlay to the 1X2 output (config: tail_shrink)")
    args = ap.parse_args()

    cfg = load_config()
    ratings = load_ratings(args.ratings)
    strengths = build_strengths(ratings, cfg)
    venue = None
    if args.venue:
        with open(os.path.join(DATA_DIR, "venues_2026.json")) as f:
            venue = json.load(f)["venues"][args.venue]
    r = predict(args.team_a, args.team_b, ratings, strengths, cfg, venue, args.rest_diff)
    print(f"\n{args.team_a} vs {args.team_b}" + (f" @ {args.venue}" if args.venue else " (neutral)"))
    print(f"  expected goals: {r['lambda_a']:.2f} - {r['lambda_b']:.2f}")
    print(f"  P({args.team_a} win) = {r['p_win_a']:.1%} | P(draw) = {r['p_draw']:.1%} | P({args.team_b} win) = {r['p_win_b']:.1%}")
    if args.tail_shrink:
        sa, sd, sb, hit = tail_shrink_probs(
            r["p_win_a"], r["p_draw"], r["p_win_b"],
            ratings.at[args.team_a, "elo"], ratings.at[args.team_b, "elo"], cfg)
        if hit:
            print(f"  tail-shrink ON : P({args.team_a}) = {sa:.1%} | P(draw) = {sd:.1%} | P({args.team_b}) = {sb:.1%}  [minnow-tail overlay triggered]")
        else:
            print("  tail-shrink ON : not triggered (favourite <= cap or opponent Elo >= threshold)")
    M = r["matrix"]
    top = sorted(((M[i, j], i, j) for i in range(M.shape[0]) for j in range(M.shape[1])), reverse=True)[:5]
    print("  most likely scores: " + ", ".join(f"{i}-{j} ({p:.1%})" for p, i, j in top))
