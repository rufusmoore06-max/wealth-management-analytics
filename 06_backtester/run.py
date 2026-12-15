"""
Project 6: Backtest four portfolios through 2008, COVID and 2022.

    python 06_backtester/run.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import matplotlib.pyplot as plt

from common.household import CARTERS
from common.data import get_prices, monthly_returns
from common.charts import save, dollars, percent, PALETTE, GREY
import backtest as bt

OUT = HERE / "output"
OUT.mkdir(exist_ok=True)


def carter_allocation():
    """Use Project 2's recommended portfolio if it has been run, else the
    target in common/household.py."""
    f = HERE.parent / "02_portfolio_builder" / "output" / "recommended_allocation.json"
    if f.exists():
        return json.loads(f.read_text())["allocation"], "Carter model (Project 2)"
    return CARTERS.target_allocation, "Carter target"


def main():
    print("\n=== Project 6: Backtester ===")
    prices = get_prices(["SPY", "EFA", "EEM", "VNQ", "AGG", "TLT", "GLD", "SHY"])
    rets = monthly_returns(prices).dropna()
    rf = rets["SHY"]  # short Treasuries stand in for the risk-free rate

    carter_w, carter_name = carter_allocation()
    strategies = {
        "All equity (SPY)": bt.fixed({"SPY": 1.0}),
        "60/40 (SPY/AGG)": bt.fixed({"SPY": 0.6, "AGG": 0.4}),
        "Risk parity": bt.risk_parity(["SPY", "TLT", "AGG", "GLD"]),
        carter_name: bt.fixed(carter_w),
    }
    results = {name: bt.run(rets, fn) for name, fn in strategies.items()}
    table = bt.summary(results, rf)
    print(f"Period: {rets.index[0]:%b %Y} to {rets.index[-1]:%b %Y}, monthly rebalancing, "
          "5 bps trading cost\n")
    pct_cols = ["CAGR", "Volatility", "Max drawdown", "Worst month", "2008 crisis",
                "COVID crash", "2022"]
    fmts = {c: "{:.1%}".format for c in pct_cols}
    fmts.update({"Sharpe": "{:.2f}".format, "Sortino": "{:.2f}".format,
                 "Recovery (months)": "{:.0f}".format})
    print(table.to_string(formatters=fmts, na_rep="not yet"))
    table.to_csv(OUT / "backtest_summary.csv")

    print("\nCharts:")
    fig, ax = plt.subplots()
    for (name, r), c in zip(results.items(), PALETTE):
        ax.plot(bt.growth(r), label=name, color=c, lw=1.8)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(dollars)
    for start, end in [("2007-11", "2009-02"), ("2020-02", "2020-03"), ("2022-01", "2022-12")]:
        ax.axvspan(start, end, color=GREY, alpha=0.15)
    ax.set_title("Growth of $10,000 (log scale; shaded = stress periods)")
    ax.legend()
    save(fig, OUT / "growth.png")

    fig, ax = plt.subplots()
    for (name, r), c in zip(results.items(), PALETTE):
        ax.plot(bt.drawdown(r), label=name, color=c, lw=1.4)
    ax.yaxis.set_major_formatter(percent)
    ax.set_title("Drawdowns: how far below the previous high")
    ax.legend(loc="lower left")
    save(fig, OUT / "drawdowns.png")

    fig, ax = plt.subplots()
    for (name, r), c in zip(results.items(), PALETTE):
        ax.scatter(table.loc[name, "Volatility"], table.loc[name, "CAGR"], s=140, color=c, label=name)
    ax.xaxis.set_major_formatter(percent)
    ax.yaxis.set_major_formatter(percent)
    ax.set_xlabel("Volatility")
    ax.set_ylabel("Yearly return (CAGR)")
    ax.set_title("Return vs. risk")
    ax.legend()
    save(fig, OUT / "risk_return.png")


if __name__ == "__main__":
    main()
