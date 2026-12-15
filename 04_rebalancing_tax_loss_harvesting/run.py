"""
Project 4: Rebalancing + tax-loss harvesting for the Carters' joint brokerage.

    python 04_rebalancing_tax_loss_harvesting/run.py

The tax lots are built from real purchase dates: each lot's cost is the
actual closing price on the day it was bought, so gains and losses match
real market history.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import pandas as pd
import matplotlib.pyplot as plt

from common.household import CARTERS, ASSET_NAMES
from common.data import get_prices
from common.charts import save, percent, dollars, NAVY, TEAL, CORAL, GREY
from tax_tools import (TaxRates, add_market_values, harvest_candidates, rebalance_trades,
                       REPLACEMENTS)

OUT = HERE / "output"
OUT.mkdir(exist_ok=True)

# (ticker, purchase date, dollars invested). Prices on those dates set the cost basis.
PURCHASES = [
    ("SPY", "2019-03-15", 60_000), ("SPY", "2021-12-28", 45_000), ("SPY", "2024-07-15", 25_000),
    ("SPY", "2026-02-02", 15_000),
    ("EFA", "2020-06-10", 25_000), ("EFA", "2021-08-16", 20_000),
    ("EEM", "2021-02-16", 18_000), ("EEM", "2023-05-01", 8_000),
    ("VNQ", "2022-01-03", 14_000), ("VNQ", "2025-09-10", 6_000),
    ("AGG", "2020-08-04", 40_000), ("AGG", "2021-07-30", 35_000), ("AGG", "2025-03-03", 15_000),
    ("TLT", "2020-07-31", 20_000), ("TLT", "2021-11-01", 12_000),
    ("GLD", "2022-03-08", 12_000), ("GLD", "2025-04-21", 6_000),
]
NEW_CASH = 2_000   # this month's contribution, waiting to be invested
money = lambda x: f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def build_lots(prices: pd.DataFrame) -> pd.DataFrame:
    rows = []
    # A small dividend-reinvestment buy of EFA 12 days ago (always recent,
    # whenever you run this) to show the wash-sale check in action
    recent = (prices.index[-1] - pd.Timedelta(days=12)).strftime("%Y-%m-%d")
    for i, (t, d, amount) in enumerate(PURCHASES + [("EFA", recent, 3_000)], 1):
        day = prices.index[prices.index.get_indexer([pd.Timestamp(d)], method="nearest")[0]]
        px = prices.loc[day, t]
        rows.append({"lot_id": f"L{i:02d}", "ticker": t, "purchase_date": day.date(),
                     "shares": round(amount / px, 4), "cost_per_share": round(px, 4)})
    return pd.DataFrame(rows)


def main():
    print("\n=== Project 4: Rebalancing + tax-loss harvesting (Carter joint brokerage) ===")
    target = CARTERS.target_allocation
    prices = get_prices(list(target), start="2019-01-01")
    today = prices.index[-1]
    raw_lots = build_lots(prices)
    raw_lots.to_csv(OUT / "tax_lots.csv", index=False)
    lots = add_market_values(raw_lots, prices.iloc[-1], today)
    # Every purchase across the household counts for wash sales. Here: the
    # brokerage lots plus a 401(k) buy of EEM from automatic contributions.
    purchases = pd.concat([
        raw_lots.rename(columns={"purchase_date": "date"})[["date", "ticker"]],
        pd.DataFrame([{"date": (today - pd.Timedelta(days=9)).date(), "ticker": "EEM"}]),
    ])
    rates = TaxRates()

    print(f"As of {today.date()} | account value ${lots.market_value.sum():,.0f} "
          f"| unrealized gain ${lots.unrealized.sum():,.0f}")

    # Step 1: tax-loss harvesting
    cands = harvest_candidates(lots, purchases, today, rates)
    print("\n-- Tax-loss harvesting candidates --")
    if cands.empty:
        print("No lots meet the $1,000 and 5% loss thresholds.")
    else:
        show = cands[["lot_id", "ticker", "purchase_date", "term", "unrealized",
                      "est_tax_value", "wash_sale_risk", "replacement"]]
        print(show.to_string(index=False, formatters={
            "unrealized": money, "est_tax_value": money}))
        ok = cands[~cands.wash_sale_risk]
        print(f"\nHarvestable now: ${-ok.unrealized.sum():,.0f} of losses, about "
              f"${ok.est_tax_value.sum():,.0f} in tax value (losses offset gains, "
              f"then up to $3,000 of ordinary income a year; the rest carries forward).")
        blocked = cands[cands.wash_sale_risk]
        if not blocked.empty:
            print(f"Wait on {', '.join(blocked.ticker.unique())}: bought in the last 30 days, "
                  "so selling at a loss now would trigger a wash sale.")
        cands.to_csv(OUT / "harvest_candidates.csv", index=False)

    # Step 2: rebalancing
    blocked = {t for t in target if t in set(cands.ticker[cands.wash_sale_risk])} if not cands.empty else set()
    rep, trades, tax = rebalance_trades(lots, target, cash=NEW_CASH, rates=rates, blocked=blocked)
    print("\n-- Allocation drift (bands: 5 points absolute or 25% relative) --")
    print(rep[["current", "target", "drift", "breach"]].to_string(formatters={
        "current": "{:.1%}".format, "target": "{:.1%}".format, "drift": "{:+.1%}".format}))
    if trades.empty:
        print("\nAll positions within bands. No rebalance needed: invest new cash toward "
              "the most underweight fund.")
    else:
        print("\n-- Proposed trades (least-tax lots chosen) --")
        # Coordinate with harvesting: if we sell a fund at a loss, buying it back
        # within 30 days would cancel the loss, so buy the partner fund instead
        harvested = set(cands.ticker[~cands.wash_sale_risk]) if not cands.empty else set()
        swap = trades.action.eq("BUY") & trades.ticker.isin(harvested)
        trades["note"] = ""
        trades.loc[swap, "note"] = trades.loc[swap, "ticker"].map(
            lambda t: f"buy {REPLACEMENTS[t].split(' ')[0]} instead (harvesting {t})")
        show = trades.copy()
        show["amount"] = show.amount.map(money)
        show["gain"] = show.gain.map(lambda g: "" if pd.isna(g) else money(g))
        print(show.fillna("").to_string(index=False))
        print(f"\nRealized gains: short-term {money(tax['st_gain'])}, long-term "
              f"{money(tax['lt_gain'])} | estimated tax {money(tax['est_tax'])}")
        trades.to_csv(OUT / "rebalance_trades.csv", index=False)

    # Charts
    print("\nCharts:")
    fig, ax = plt.subplots()
    labels = [ASSET_NAMES[t] for t in rep.index]
    x = range(len(rep))
    ax.bar([i - 0.2 for i in x], rep.current, width=0.4, label="Current", color=NAVY)
    ax.bar([i + 0.2 for i in x], rep.target, width=0.4, label="Target", color=TEAL)
    for i, (t, r) in enumerate(rep.iterrows()):
        if r.breach:
            ax.text(i, max(r.current, r.target) + 0.01, "rebalance", ha="center", color=CORAL, fontsize=9)
    ax.set_xticks(list(x), labels, rotation=20)
    ax.yaxis.set_major_formatter(percent)
    ax.set_title("Joint brokerage: current vs. target allocation")
    ax.legend()
    save(fig, OUT / "drift.png")

    fig, ax = plt.subplots()
    lots_sorted = lots.sort_values("unrealized")
    colors = [CORAL if u < 0 else TEAL for u in lots_sorted.unrealized]
    ax.barh(lots_sorted.lot_id + " " + lots_sorted.ticker, lots_sorted.unrealized, color=colors)
    ax.axvline(0, color=GREY, lw=1)
    ax.xaxis.set_major_formatter(dollars)
    ax.set_title("Unrealized gain/loss by tax lot (red = harvest opportunity)")
    save(fig, OUT / "lots.png")


if __name__ == "__main__":
    main()
