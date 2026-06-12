"""Calibrate the goal-sensitivity parameter k against bookmaker 1X2 odds.

Procedure (references/modeling.md): for a grid of k, run the model on each anchor
match, compare model 3-way probabilities to margin-stripped market-implied probs.
Pick k minimizing mean-absolute deviation; report systematic confidence bias
(model favourite win prob minus market) to diagnose over/under-confidence.

The agent supplies anchors (calib_matches.csv); this script only does math.
Usage: python calibrate_k.py --ratings ratings.csv --calib calib_matches.csv [--apply]
"""
from __future__ import annotations
import argparse, json, os, sys
import numpy as np
import pandas as pd

# resolve the skill relative to this repo so any agent can run it from a checkout
SKILL = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "..", "skill", "worldcup-prediction"))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
from model import load_config, load_ratings, build_strengths, predict  # noqa: E402

CFG_PATH = os.path.join(SKILL, "data", "config.json")


def implied(oh, od, oa):
    raw = np.array([1 / oh, 1 / od, 1 / oa])
    return raw / raw.sum()  # proportional margin (overround) removal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--calib", required=True)
    ap.add_argument("--apply", action="store_true", help="write the chosen k back into the skill config.json")
    args = ap.parse_args()

    cfg = load_config()
    ratings = load_ratings(args.ratings)
    S = build_strengths(ratings, cfg)
    anchors = pd.read_csv(args.calib, comment="#")

    mkt = {}
    for _, r in anchors.iterrows():
        mkt[(r["home"], r["away"])] = implied(r["oh"], r["od"], r["oa"])

    grid = np.round(np.arange(0.16, 0.421, 0.01), 2)
    rows = []
    for k in grid:
        cfg["goals"]["k"] = float(k)
        abs_errs, fav_bias = [], []
        for _, r in anchors.iterrows():
            a, b = r["home"], r["away"]
            res = predict(a, b, ratings, S, cfg)
            model = np.array([res["p_win_a"], res["p_draw"], res["p_win_b"]])
            m = mkt[(a, b)]
            abs_errs.extend(np.abs(model - m))
            # favourite = side the MARKET makes the bigger win prob
            if m[0] >= m[2]:
                fav_bias.append(model[0] - m[0])
            else:
                fav_bias.append(model[2] - m[2])
        rows.append((float(k), float(np.mean(abs_errs)), float(np.mean(fav_bias))))

    res_df = pd.DataFrame(rows, columns=["k", "MAE", "fav_bias"])
    best = res_df.loc[res_df["MAE"].idxmin()]
    base = res_df.loc[res_df["k"] == 0.30].iloc[0]

    pd.set_option("display.float_format", lambda x: f"{x:.4f}")
    print("=== k sweep vs market-implied 1X2 (5 anchors, 15 probability cells) ===")
    print(res_df.to_string(index=False))
    print(f"\nDefault k=0.30 : MAE={base['MAE']:.4f}  fav_bias={base['fav_bias']:+.4f}"
          f"  ({'over' if base['fav_bias']>0 else 'under'}-confident in favourites)")
    print(f"Best     k={best['k']:.2f} : MAE={best['MAE']:.4f}  fav_bias={best['fav_bias']:+.4f}")
    print(f"\nMAE improvement: {(base['MAE']-best['MAE'])/base['MAE']*100:.1f}%")

    # per-match detail at best k
    cfg["goals"]["k"] = float(best["k"])
    print(f"\n=== per-match: model (at k={best['k']:.2f}) vs market ===")
    print(f"{'match':28s} {'model H/D/A':22s} {'market H/D/A':22s}")
    for _, r in anchors.iterrows():
        a, b = r["home"], r["away"]
        res = predict(a, b, ratings, S, cfg)
        mod = (res["p_win_a"], res["p_draw"], res["p_win_b"])
        m = mkt[(a, b)]
        print(f"{a+' v '+b:28s} {mod[0]:.2f}/{mod[1]:.2f}/{mod[2]:.2f}        "
              f"{m[0]:.2f}/{m[1]:.2f}/{m[2]:.2f}")

    if args.apply:
        with open(CFG_PATH) as f:
            full = json.load(f)
        full["goals"]["k"] = float(best["k"])
        with open(CFG_PATH, "w") as f:
            json.dump(full, f, indent=2)
        print(f"\nApplied k={best['k']:.2f} to {CFG_PATH}")


if __name__ == "__main__":
    main()
