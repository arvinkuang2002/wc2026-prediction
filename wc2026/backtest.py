"""Rolling backtest: score the model's pre-registered match predictions against
actual results, head-to-head vs the market. Reusable — re-run after every matchday
as predictions_log.csv accumulates filled `outcome` rows.

Two scoreboards:
  (1) MODEL-vs-MARKET on matches that have BOTH a logged prediction AND market odds
      AND a filled outcome (the honest out-of-sample test).
  (2) MODEL-only calibration on every finished match in results.csv (wider sample,
      includes matches with no logged market line), using current ratings.

Also reports the P&L of actually betting the model's edge at the logged market odds,
flat 1u stakes, so "edge" is judged by money, not just log-loss.

Usage: python3 wc2026/backtest.py   (from repo root)
"""
from __future__ import annotations
import os, sys
import numpy as np
import pandas as pd

WD = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(WD, "..", "skill", "worldcup-prediction"))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import json
from model import load_config, load_ratings, build_strengths, predict  # noqa: E402

OUT = {"H": 0, "D": 1, "A": 2}
EPS = 1e-12


def strip(oh, od, oa):
    r = np.array([1 / oh, 1 / od, 1 / oa])
    return r / r.sum()


def ll(p, k):       # log-loss of distribution p on realized class k
    return float(-np.log(max(p[k], EPS)))


def brier(p, k):
    oneh = np.eye(3)[k]
    return float(((np.array(p) - oneh) ** 2).sum())


# ---------- (1) model vs market, pre-registered ----------
log = pd.read_csv(os.path.join(WD, "predictions_log.csv"), comment="#")
done = log[log["outcome"].isin(OUT)].copy()
print(f"=== (1) MODEL vs MARKET — {len(done)} pre-registered matches with results ===")
if len(done):
    hdr = f"{'match':<26}{'result':>7}{'model H/D/A':>20}{'mkt H/D/A':>20}{'mLL':>6}{'mktLL':>6}"
    print(hdr)
    rows = []
    for _, r in done.iterrows():
        k = OUT[r["outcome"]]
        mp = [r.p_home, r.p_draw, r.p_away]
        kp = strip(r.mkt_oh, r.mkt_od, r.mkt_oa)
        res = ["H", "D", "A"][k]
        mll, kll = ll(mp, k), ll(kp, k)
        rows.append((r.home, r.away, k, mp, kp, mll, kll))
        print(f"{r.home[:12]+' v '+r.away[:10]:<26}{res:>7}"
              f"{mp[0]:.2f}/{mp[1]:.2f}/{mp[2]:.2f}".rjust(20)
              + f"{kp[0]:.2f}/{kp[1]:.2f}/{kp[2]:.2f}".rjust(20)
              + f"{mll:>6.2f}{kll:>6.2f}")
    mLL = np.mean([x[5] for x in rows]); kLL = np.mean([x[6] for x in rows])
    mBR = np.mean([brier(x[3], x[2]) for x in rows]); kBR = np.mean([brier(x[4], x[2]) for x in rows])
    mhit = np.mean([np.argmax(x[3]) == x[2] for x in rows]); khit = np.mean([np.argmax(x[4]) == x[2] for x in rows])
    print(f"\n  avg log-loss : model {mLL:.3f} | market {kLL:.3f} | uniform 1.099  -> "
          f"{'MARKET' if kLL<mLL else 'MODEL'} better by {abs(mLL-kLL):.3f} nats")
    print(f"  avg Brier    : model {mBR:.3f} | market {kBR:.3f}")
    print(f"  top-pick hit : model {mhit:.0%} | market {khit:.0%}")

    # ---- P&L: bet the model's edge at logged odds, flat 1u, +2% edge threshold ----
    print(f"\n  --- P&L of betting model edge >=2pp at logged decimal odds (flat 1u) ---")
    bank = 0.0; nbets = 0
    for _, r in done.iterrows():
        k = OUT[r["outcome"]]
        mp = [r.p_home, r.p_draw, r.p_away]; kp = strip(r.mkt_oh, r.mkt_od, r.mkt_oa)
        odds = [r.mkt_oh, r.mkt_od, r.mkt_oa]
        sidx = int(np.argmax(np.array(mp) - kp))           # model's biggest +edge side
        if mp[sidx] - kp[sidx] < 0.02:
            continue
        nbets += 1
        pnl = (odds[sidx] - 1) if sidx == k else -1.0
        bank += pnl
        lab = ['H', 'D', 'A'][sidx]
        print(f"    bet {r.home[:10]} v {r.away[:8]} [{lab}] @ {odds[sidx]:.2f}: "
              f"{'WON +'+format(odds[sidx]-1,'.2f') if sidx==k else 'LOST -1.00'}")
    print(f"    {nbets} bets, net {bank:+.2f}u, ROI {bank/nbets*100 if nbets else 0:+.0f}%")

# ---------- (2) model-only calibration on all finished matches ----------
cfg = load_config(); ratings = load_ratings(os.path.join(WD, "ratings.csv"))
S = build_strengths(ratings, cfg)
venues = json.load(open(os.path.join(SKILL, "data", "venues_2026.json")))["venues"]
VEN = {("Mexico", "South Africa"): "Estadio Azteca", ("South Korea", "Czechia"): "Estadio Akron",
       ("Canada", "Bosnia and Herzegovina"): "BMO Field", ("United States", "Paraguay"): "SoFi Stadium"}
res = pd.read_csv(os.path.join(WD, "results.csv"), comment="#")
print(f"\n=== (2) MODEL-only calibration — {len(res)} finished matches (current ratings) ===")
rows = []
for _, m in res.iterrows():
    h, a = m["home"], m["away"]
    v = venues.get(VEN.get((h, a)))
    pr = predict(h, a, ratings, S, cfg, v)
    p = [pr["p_win_a"], pr["p_draw"], pr["p_win_b"]]
    gh, ga = int(m["home_goals"]), int(m["away_goals"])
    k = 0 if gh > ga else (1 if gh == ga else 2)
    rows.append((h, a, gh, ga, p, k))
    print(f"  {h[:12]+' '+str(gh)+'-'+str(ga)+' '+a[:12]:<30} "
          f"model {p[0]:.0%}/{p[1]:.0%}/{p[2]:.0%}  -> {'✓' if np.argmax(p)==k else '✗'} (LL {ll(p,k):.2f})")
mLL = np.mean([ll(x[4], x[5]) for x in rows]); hit = np.mean([np.argmax(x[4]) == x[5] for x in rows])
print(f"  avg model log-loss {mLL:.3f} (uniform 1.099) | top-pick hit {hit:.0%} | n={len(rows)}")
print("\nNOTE: n is tiny — single-match football variance dominates. This is a running")
print("scoreboard, not a verdict; needs ~15+ matches before log-loss differences mean anything.")
