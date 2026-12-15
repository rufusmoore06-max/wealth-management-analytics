"""
Project 3: Build the data model behind the Carter client review dashboard.

Simulates the Carters' three accounts month by month (Jan 2021 to the
latest month), using real ETF prices, monthly contributions, a yearly
rebalance and one withdrawal. Then computes the performance numbers an
advisor shows clients:

  * Time-weighted return (TWR): how the INVESTMENTS did. Removes the
    effect of deposits and withdrawals. Used to judge the manager.
  * Money-weighted return (MWR / IRR): what the CLIENT actually earned,
    given when they added or removed money.

The output tables (CSV + one Excel file) load straight into Power BI.
Steps for the dashboard itself are in POWERBI_STEPS.md.

    python 03_client_dashboard/build_dataset.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from common.household import CARTERS, ASSET_NAMES
from common.data import get_prices

OUT = HERE / "output"
OUT.mkdir(exist_ok=True)
START = "2021-01-31"

ASSET_CLASS = {"SPY": "Equity", "EFA": "Equity", "EEM": "Equity", "VNQ": "Real Assets",
               "AGG": "Fixed Income", "TLT": "Fixed Income", "GLD": "Real Assets"}

# Benchmark the Carters agreed to in their investment policy:
# 45% US stocks, 15% international stocks, 40% US bonds
BENCHMARK = {"SPY": 0.45, "EFA": 0.15, "AGG": 0.40}

ACCOUNTS = pd.DataFrame([
    {"account_id": "A1", "account_name": "Alex 401(k)", "account_type": "401(k)",
     "tax_treatment": "Tax-deferred", "owner": "Alex"},
    {"account_id": "A2", "account_name": "Jordan Roth IRA", "account_type": "Roth IRA",
     "tax_treatment": "Tax-free", "owner": "Jordan"},
    {"account_id": "A3", "account_name": "Joint Brokerage", "account_type": "Taxable",
     "tax_treatment": "Taxable", "owner": "Joint"},
])

# Starting balances on the first date (smaller than today's balances,
# since they grew over the period) and monthly flows
START_BALANCE = {"A1": 440_000, "A2": 95_000, "A3": 330_000}
MONTHLY_CONTRIB = {"A1": CARTERS.contrib_401k / 12, "A2": 0, "A3": CARTERS.contrib_taxable / 12}
ROTH_JANUARY_CONTRIB = 7_000           # once a year, each January
ONE_OFF_WITHDRAWALS = [("2024-06-30", "A3", 40_000, "Home renovation")]


def monthly_irr(flows: np.ndarray) -> float:
    """IRR per month for evenly spaced monthly cash flows (investor's view:
    money in is negative, money out is positive)."""
    npv = lambda r: np.sum(flows / (1 + r) ** np.arange(len(flows)))
    return brentq(npv, -0.5, 0.5)


def simulate_accounts(prices_m: pd.DataFrame):
    target = CARTERS.target_allocation
    tickers = list(target)
    holdings, flows = [], []
    shares = {a: {t: START_BALANCE[a] * w / prices_m.iloc[0][t] for t, w in target.items()}
              for a in START_BALANCE}
    withdrawals = {pd.Timestamp(d): (a, amt, note) for d, a, amt, note in ONE_OFF_WITHDRAWALS}

    for i, (date, px) in enumerate(prices_m.iterrows()):
        for a in shares:
            if i > 0:
                # Cash flows happen at the start of the month at last month's prices
                prev_px = prices_m.iloc[i - 1]
                amount = MONTHLY_CONTRIB[a] + (ROTH_JANUARY_CONTRIB if a == "A2" and date.month == 1 else 0)
                w = withdrawals.get(date)
                if w and w[0] == a:
                    amount -= w[1]
                if amount:
                    flows.append({"date": date.date(), "account_id": a,
                                  "flow_type": "Contribution" if amount > 0 else "Withdrawal",
                                  "amount": round(amount, 2),
                                  "note": w[2] if (w and w[0] == a) else ""})
                    for t, wt in target.items():
                        shares[a][t] += amount * wt / prev_px[t]
                # Rebalance once a year, in January, back to target
                if date.month == 1:
                    value = sum(shares[a][t] * prev_px[t] for t in tickers)
                    shares[a] = {t: value * target[t] / prev_px[t] for t in tickers}
            for t in tickers:
                holdings.append({"date": date.date(), "account_id": a, "ticker": t,
                                 "shares": round(shares[a][t], 4), "price": round(px[t], 4),
                                 "market_value": round(shares[a][t] * px[t], 2)})
    return pd.DataFrame(holdings), pd.DataFrame(flows)


def performance(holdings, flows, prices_m):
    mv = holdings.groupby("date").market_value.sum()
    net = flows.groupby("date").amount.sum().reindex(mv.index, fill_value=0)
    begin = mv.shift(1)
    # Flows at the start of the month, so: return = end / (begin + flow) - 1
    ret = (mv / (begin + net) - 1).fillna(0.0)
    bench_r = sum(w * prices_m[t].pct_change(fill_method=None) for t, w in BENCHMARK.items()).fillna(0.0)
    bench_r.index = bench_r.index.date
    perf = pd.DataFrame({
        "date": mv.index, "begin_value": begin.values, "net_flow": net.values,
        "end_value": mv.values, "monthly_return": ret.values,
        "benchmark_return": bench_r.reindex(mv.index).values,
    })
    perf["cumulative_twr"] = (1 + perf.monthly_return).cumprod() - 1
    perf["benchmark_cumulative"] = (1 + perf.benchmark_return).cumprod() - 1
    perf["excess_cumulative"] = perf.cumulative_twr - perf.benchmark_cumulative
    # Money-weighted return over the whole period. Investor's view: the
    # starting value and each deposit are money in (negative), withdrawals
    # and the ending value are money out (positive). A flow at the start of
    # month k happens at the same moment as the end of month k-1.
    flows_grid = np.zeros(len(mv))
    flows_grid[0] = -mv.iloc[0]
    for k in range(1, len(mv)):
        flows_grid[k - 1] += -net.values[k]
    flows_grid[-1] += mv.iloc[-1]
    mwr_monthly = monthly_irr(flows_grid)
    return perf, (1 + mwr_monthly) ** 12 - 1


def main():
    print("\n=== Project 3: Client review dashboard data (Carter household) ===")
    tickers = list(CARTERS.target_allocation)
    prices = get_prices(sorted(set(tickers) | set(BENCHMARK)))
    prices_m = prices.resample("ME").last()
    prices_m = prices_m[prices_m.index >= START]
    if prices.index[-1] < prices_m.index[-1]:
        prices_m = prices_m.iloc[:-1]   # drop the unfinished month

    holdings, flows = simulate_accounts(prices_m)
    perf, mwr = performance(holdings, flows, prices_m)

    securities = pd.DataFrame([{"ticker": t, "security_name": ASSET_NAMES[t],
                                "asset_class": ASSET_CLASS[t],
                                "target_weight": CARTERS.target_allocation[t]} for t in tickers])

    tables = {"dim_account": ACCOUNTS, "dim_security": securities, "fact_holdings": holdings,
              "fact_cashflows": flows, "fact_performance": perf}
    for name, df in tables.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
    with pd.ExcelWriter(OUT / "carter_dashboard_data.xlsx") as xw:
        for name, df in tables.items():
            df.to_excel(xw, sheet_name=name, index=False)
    print(f"  saved 5 tables -> {OUT} (CSV files + carter_dashboard_data.xlsx)")

    years = (perf.date.iloc[-1] - perf.date.iloc[0]).days / 365.25
    twr = perf.cumulative_twr.iloc[-1]
    bench = perf.benchmark_cumulative.iloc[-1]
    print(f"\nPeriod: {perf.date.iloc[0]} to {perf.date.iloc[-1]} ({years:.1f} years)")
    print(f"Household value: ${perf.end_value.iloc[0]:,.0f} -> ${perf.end_value.iloc[-1]:,.0f}")
    print(f"Net contributions: ${flows.amount.sum():,.0f}")
    print(f"Time-weighted return:  {twr:.1%} total, {(1 + twr) ** (1 / years) - 1:.2%}/yr")
    print(f"Benchmark (45/15/40):  {bench:.1%} total, {(1 + bench) ** (1 / years) - 1:.2%}/yr")
    print(f"Money-weighted return: {mwr:.2%}/yr")
    print("(Put the money-weighted figure on the dashboard as a card; "
          "Power BI's XIRR can also compute it. See POWERBI_STEPS.md.)")


if __name__ == "__main__":
    main()
