"""Calibration check: is the model honest about its own uncertainty?

A model that says "60%" should be right ~60% of the time. This matters more
than picking winners -- single-elimination football is high-variance and a
well-calibrated 20% champion probability is a GOOD output, not a vague one.

Input CSV (one row per predicted match, written before kickoff):
  p_home,p_draw,p_away,outcome     where outcome is H, D, or A

Usage: python calibration.py predictions_log.csv
"""
from __future__ import annotations
import sys
import numpy as np
import pandas as pd

OUT_IDX = {"H": 0, "D": 1, "A": 2}


def main(path):
    df = pd.read_csv(path, comment="#")
    # Skip pending predictions (blank outcome) -- the log holds future matches too.
    df = df[df["outcome"].isin(OUT_IDX)].reset_index(drop=True)
    P = df[["p_home", "p_draw", "p_away"]].to_numpy()
    y = df["outcome"].map(OUT_IDX).to_numpy()
    onehot = np.eye(3)[y]

    brier = float(((P - onehot) ** 2).sum(axis=1).mean())
    logloss = float(-np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1)).mean())
    # reference: always predicting the WC base rate (~46/26/28 for stronger side) ~ Brier 0.62
    print(f"matches: {len(df)}")
    print(f"multiclass Brier score: {brier:.4f}  (uniform 1/3 baseline = 0.6667, lower is better)")
    print(f"log loss:               {logloss:.4f} (uniform baseline = 1.0986)")

    # reliability table over all (probability, hit) pairs
    flat_p = P.ravel()
    flat_hit = onehot.ravel()
    bins = np.linspace(0, 1, 11)
    idx = np.digitize(flat_p, bins) - 1
    print("\nreliability (predicted vs realized frequency):")
    print("  bin        n     predicted  realized")
    for b in range(10):
        mask = idx == b
        if mask.sum() == 0:
            continue
        print(f"  {bins[b]:.1f}-{bins[b+1]:.1f}  {mask.sum():5d}   {flat_p[mask].mean():8.3f}  {flat_hit[mask].mean():8.3f}")
    print("\nIf realized consistently > predicted in high bins, the model is underconfident (raise k);")
    print("if realized < predicted, it's overconfident (lower k or shrink adjustments).")


if __name__ == "__main__":
    main(sys.argv[1])
