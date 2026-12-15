"""
Project 2: Risk profile -> optimized portfolio for the Carter household.

    python 02_portfolio_builder/run.py            # uses the Carters' answers
    python 02_portfolio_builder/run.py --ask      # take the questionnaire yourself
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common.household import CMA_EXPECTED_RETURN, RISK_FREE_RATE, ASSET_NAMES
from common.data import get_prices, monthly_returns
from common.charts import save, percent, NAVY, TEAL, CORAL, GOLD, GREY, PALETTE
from risk_profile import assess, ask_interactively
from optimizer import (annual_covariance, efficient_frontier, max_sharpe,
                       portfolio_for_profile, port_stats)

OUT = HERE / "output"
OUT.mkdir(exist_ok=True)
TICKERS = ["SPY", "EFA", "EEM", "VNQ", "AGG", "TLT", "GLD"]

# The Carters' questionnaire answers (0 = first option, 4 = last).
# Tolerance: would hold in a crash, want balance-to-growth, moderately
# experienced, comfortable with -12%..+18%.
# Capacity: ~17 years to retirement, stable incomes, 12 months cash,
# portfolio is most of their net worth.
CARTER_TOLERANCE = [2, 3, 2, 2]
CARTER_CAPACITY = [3, 3, 3, 1]


def main():
    print("\n=== Project 2: Risk profile -> portfolio (Carter household) ===")
    prof = ask_interactively() if "--ask" in sys.argv else assess(CARTER_TOLERANCE, CARTER_CAPACITY)
    print(f"Tolerance score {prof['tolerance_score']:.0f} | capacity score "
          f"{prof['capacity_score']:.0f} | final {prof['final_score']:.0f} "
          f"(limited by {prof['limited_by']})")
    min_eq = prof["equity"] - 0.05  # allow 5 points of flexibility below the model's equity share
    print(f"Risk profile: {prof['profile']}  (target volatility {prof['target_vol']:.1%}, "
          f"stocks/REITs at least {min_eq:.0%})")

    rets = monthly_returns(get_prices(TICKERS))
    cov = annual_covariance(rets).values
    mu = np.array([CMA_EXPECTED_RETURN[t] for t in TICKERS])
    rf = RISK_FREE_RATE

    frontier = efficient_frontier(mu, cov, rf)
    w_sharpe = max_sharpe(mu, cov, rf)
    w_prof = portfolio_for_profile(mu, cov, rf, TICKERS, prof["target_vol"], min_eq)
    r, v, s = port_stats(w_prof, mu, cov, rf)
    if v > prof["target_vol"] + 1e-4:
        print(f"Note: with this data, no mix with {min_eq:.0%}+ in stocks gets volatility down to "
              f"{prof['target_vol']:.0%}. Showing the lowest-risk mix that meets the stock minimum.")

    table = pd.DataFrame({"Asset": [ASSET_NAMES[t] for t in TICKERS], "Ticker": TICKERS,
                          "Weight": w_prof.round(4)}).sort_values("Weight", ascending=False)
    print("\nRecommended portfolio:")
    print(table[table.Weight > 0.001].to_string(index=False,
          formatters={"Weight": "{:.1%}".format}))
    print(f"\nExpected return {r:.2%} | volatility {v:.2%} | Sharpe {s:.2f}")
    rs, vs, ss = port_stats(w_sharpe, mu, cov, rf)
    print(f"(Max-Sharpe portfolio for comparison: return {rs:.2%}, vol {vs:.2%}, Sharpe {ss:.2f})")

    # Save for other projects and for updating common/household.py
    alloc = {t: round(float(w), 4) for t, w in zip(TICKERS, w_prof) if w > 0.001}
    (OUT / "recommended_allocation.json").write_text(json.dumps(
        {"profile": prof, "allocation": alloc,
         "expected_return": r, "volatility": v, "sharpe": s}, indent=2))
    print(f"  saved -> {OUT / 'recommended_allocation.json'}")

    # Chart 1: efficient frontier
    print("\nCharts:")
    fig, ax = plt.subplots()
    sc = ax.scatter(frontier.vol, frontier["return"], c=frontier.sharpe, cmap="viridis", s=18)
    fig.colorbar(sc, ax=ax, label="Sharpe ratio")
    vols = np.sqrt(np.diag(cov))
    for t, x, y in zip(TICKERS, vols, mu):
        ax.scatter(x, y, color=GREY, s=30)
        ax.annotate(t, (x, y), xytext=(4, 4), textcoords="offset points", fontsize=9)
    ax.scatter(vs, rs, marker="*", s=300, color=GOLD, edgecolor="k", label="Max Sharpe", zorder=5)
    ax.scatter(v, r, marker="D", s=120, color=CORAL, edgecolor="k",
               label=f"Carters ({prof['profile']})", zorder=5)
    ax.xaxis.set_major_formatter(percent)
    ax.yaxis.set_major_formatter(percent)
    ax.set_xlabel("Expected volatility")
    ax.set_ylabel("Expected return")
    ax.set_title("Efficient frontier (long-only, max 45% per asset)")
    ax.legend(loc="lower right")
    save(fig, OUT / "efficient_frontier.png")

    # Chart 2: allocation donut
    keep = table[table.Weight > 0.001]
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.pie(keep.Weight, labels=[f"{a}\n{w:.0%}" for a, w in zip(keep.Asset, keep.Weight)],
           colors=PALETTE[:len(keep)], startangle=90, wedgeprops=dict(width=0.38, edgecolor="w"))
    ax.set_title(f"Carter household: {prof['profile']} portfolio")
    ax.text(0, 0, f"{r:.1%}\nexpected\nreturn", ha="center", va="center", fontsize=12)
    ax.grid(False)
    save(fig, OUT / "allocation.png")


if __name__ == "__main__":
    main()
