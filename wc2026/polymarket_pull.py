"""Pull live 2026 WC winner prices from Polymarket's public Gamma API (no auth)
and score them against the model's champion probabilities (wc2026/report.csv).

Usage: python3 wc2026/polymarket_pull.py   (from repo root; needs network)
Outputs: per-team bid/ask, YES-EV, full-Kelly, NO-EV. Analysis only — not betting advice.
"""
from __future__ import annotations
import json, os, subprocess, sys
import pandas as pd

WD = os.path.dirname(os.path.abspath(__file__))
URL = "https://gamma-api.polymarket.com/events?slug=world-cup-winner"
NAME = {"USA": "United States", "Bosnia": "Bosnia and Herzegovina"}

raw = subprocess.run(["curl", "-s", "--max-time", "20", URL], capture_output=True, text=True).stdout
ev = json.loads(raw)[0]
pm = {}
for m in ev["markets"]:
    q = m.get("question", "").replace("Will ", "").replace(" win the 2026 FIFA World Cup?", "").strip()
    q = NAME.get(q, q)
    try:
        bid, ask = float(m.get("bestBid") or 0), float(m.get("bestAsk") or 0)
        if ask > 0:
            pm[q] = (bid, ask)
    except (TypeError, ValueError):
        pass

rep = pd.read_csv(os.path.join(WD, "report.csv")).set_index("team")
print(f"{'team':<14}{'model%':>7}{'bid':>6}{'ask':>6} | {'YES_EV':>7}{'ret%':>6}{'Kelly%':>7} | {'NO_EV':>6}")
for t, r in rep.sort_values("P_champion", ascending=False).head(16).iterrows():
    if t not in pm:
        continue
    bid, ask = pm[t]
    p = r.P_champion
    kelly = max(0.0, p - (1 - p) * ask / (1 - ask))
    print(f"{t:<14}{p*100:>7.1f}{bid*100:>6.1f}{ask*100:>6.1f} | "
          f"{(p-ask)*100:>+7.1f}{(p/ask-1)*100:>+6.0f}{kelly*100:>7.1f} | {(bid-p)*100:>+6.1f}")
