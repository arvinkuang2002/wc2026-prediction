"""Post-hoc review of the 2026-06-12 bootstrap run. Three quantified checks:

A. Margin-removal method: proportional (used in simulate.py) vs power method
   (corrects longshot bias). How much of the favourites' edge is a stripping artifact?
B. Elo source sensitivity: trueline mirror vs Wikipedia 10-Jun official top-18
   (writes ratings_wiki.csv for a re-sim).
C. Spain anchor sensitivity: how much adj would pin Spain to the market's 58.4%
   on the Spain-Uruguay anchor (writes ratings_spainpin.csv for a re-sim).
"""
from __future__ import annotations
import os, sys
import numpy as np
import pandas as pd

# resolve the skill relative to this repo so any agent can run it from a checkout
SKILL = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "..", "skill", "worldcup-prediction"))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
from model import load_config, load_ratings, build_strengths, predict  # noqa: E402

WD = os.path.dirname(os.path.abspath(__file__))

# ---------- A. margin removal: proportional vs power ----------
odds = pd.read_csv(os.path.join(WD, "odds.csv"), comment="#").set_index("team")
raw = 1.0 / odds["champion_odds_decimal"]
prop = raw / raw.sum()

lo, hi = 1.0, 3.0          # find c>1 with sum(raw^c)=1  (power method)
for _ in range(100):
    c = (lo + hi) / 2
    if (raw ** c).sum() > 1:
        lo = c
    else:
        hi = c
power = raw ** c

rep = pd.read_csv(os.path.join(WD, "report.csv")).set_index("team")
print(f"A) overround = {raw.sum():.3f}; power exponent c = {c:.3f}")
print(f"{'team':<12}{'model':>8}{'prop':>8}{'power':>8}{'edge_prop':>10}{'edge_power':>11}")
for t in ["Spain", "Argentina", "France", "England", "Portugal", "Brazil",
          "Colombia", "Germany", "Netherlands", "Ecuador"]:
    print(f"{t:<12}{rep.at[t,'P_champion']:>8.3f}{prop[t]:>8.3f}{power[t]:>8.3f}"
          f"{rep.at[t,'P_champion']-prop[t]:>+10.3f}{rep.at[t,'P_champion']-power[t]:>+11.3f}")
tail = odds.index[odds["champion_odds_decimal"] >= 200]
print(f"tail (odds>=200, n={len(tail)}): prop mass {prop[tail].sum():.3f} -> power mass {power[tail].sum():.3f}")

# ---------- B. Wikipedia 10-Jun Elo overrides ----------
WIKI = {"Spain": 2157, "Argentina": 2115, "France": 2063, "England": 2024,
        "Brazil": 1991, "Portugal": 1989, "Colombia": 1982, "Netherlands": 1948,
        "Ecuador": 1938, "Germany": 1932, "Norway": 1914, "Croatia": 1912,
        "Turkiye": 1911, "Japan": 1906, "Belgium": 1894, "Uruguay": 1892,
        "Switzerland": 1891, "Mexico": 1875}
ratings = load_ratings(os.path.join(WD, "ratings.csv"))
rw = ratings.copy()
for t, e in WIKI.items():
    rw.at[t, "elo"] = e
rw.reset_index().to_csv(os.path.join(WD, "ratings_wiki.csv"), index=False)
diffs = {t: int(WIKI[t] - ratings.at[t, "elo"]) for t in WIKI}
print(f"\nB) wrote ratings_wiki.csv; deltas (wiki - trueline): {diffs}")

# ---------- C. pin Spain to the market on the Spain-Uruguay anchor ----------
cfg = load_config()   # k = 0.38 (calibrated)
S = build_strengths(ratings, cfg)
r0 = predict("Spain", "Uruguay", ratings, S, cfg)
m = np.array([1/1.645, 1/4.00, 1/5.50]); m /= m.sum()
print(f"\nC) k={cfg['goals']['k']}: model Spain-Uruguay {r0['p_win_a']:.3f}, market {m[0]:.3f}")

def pwin(delta):
    S2 = S.copy(); S2["Spain"] += delta
    return predict("Spain", "Uruguay", ratings, S2, cfg)["p_win_a"]

lo, hi = -0.8, 0.0
for _ in range(60):
    mid = (lo + hi) / 2
    if pwin(mid) > m[0]:
        hi = mid
    else:
        lo = mid
print(f"   delta to match market on this anchor: {mid:+.3f} z  (=> Spain adj {ratings.at['Spain','adj']+mid:+.3f})")
rp = ratings.copy()
rp.at["Spain", "adj"] = ratings.at["Spain", "adj"] + mid
rp.reset_index().to_csv(os.path.join(WD, "ratings_spainpin.csv"), index=False)
print("   wrote ratings_spainpin.csv (NOTE: attributes the whole anchor gap to the Spain side — an upper bound on the haircut)")
