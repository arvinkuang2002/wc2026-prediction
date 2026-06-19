"""Workflow B batch runner: predict an upcoming slate of matches and append
them to predictions_log.csv (p_home,p_draw,p_away,outcome — outcome filled in
after the matches; calibration.py needs it non-empty).

Edit MATCHES below per matchday, then: python3 predict_slate.py
"""
from __future__ import annotations
import json, os, sys

SKILL = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "..", "skill", "worldcup-prediction"))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
from model import load_config, load_ratings, build_strengths, predict  # noqa: E402

WD = os.path.dirname(os.path.abspath(__file__))

# (date_ET, home, away, venue-key from venues_2026.json) — Day 9 slate fetched 2026-06-19
MATCHES = [
    ("2026-06-19", "United States", "Australia", "Lumen Field"),               # Group D MD2, Seattle (covered/temperate; Pulisic doubt -> USA adj -0.05)
    ("2026-06-19", "Scotland",      "Morocco",   "Gillette Stadium"),          # Group C MD2, Foxborough
    ("2026-06-19", "Brazil",        "Haiti",     "Lincoln Financial Field"),   # Group C MD2, Philadelphia (Neymar out, already in Brazil adj)
    ("2026-06-19", "Turkiye",       "Paraguay",  "Levi's Stadium"),            # Group D MD2, Santa Clara
]

cfg = load_config()
ratings = load_ratings(os.path.join(WD, "ratings.csv"))
S = build_strengths(ratings, cfg)
venues = json.load(open(os.path.join(SKILL, "data", "venues_2026.json")))["venues"]

log_path = os.path.join(WD, "predictions_log.csv")
new_file = not os.path.exists(log_path)
log = open(log_path, "a")
if new_file:
    log.write("# Workflow B prediction log; fill `outcome` (H/D/A) after each match, then calibration.py works on it.\n")
    log.write("date,home,away,venue,p_home,p_draw,p_away,mkt_oh,mkt_od,mkt_oa,outcome\n")

for date, h, a, vname in MATCHES:
    r = predict(h, a, ratings, S, cfg, venues[vname])
    M = r["matrix"]
    top = sorted(((M[i, j], i, j) for i in range(M.shape[0]) for j in range(M.shape[1])), reverse=True)[:4]
    print(f"{date} | {h} vs {a} @ {vname}")
    print(f"   xG {r['lambda_a']:.2f}-{r['lambda_b']:.2f} | "
          f"{h} {r['p_win_a']:.0%} / draw {r['p_draw']:.0%} / {a} {r['p_win_b']:.0%}")
    print("   top scores: " + ", ".join(f"{i}-{j} ({p:.0%})" for p, i, j in top))
    # market odds columns left blank — fetch pre-match decimal 1X2 and fill, so model-vs-market can be scored later
    log.write(f"{date},{h},{a},{vname},{r['p_win_a']:.4f},{r['p_draw']:.4f},{r['p_win_b']:.4f},,,,\n")

log.close()
print(f"\nlogged {len(MATCHES)} predictions -> {log_path} (fill outcome H/D/A post-match)")
