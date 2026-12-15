# 3. Client Review Dashboard (Power BI)

**Client question:** "How are we doing?"

## What it does
`build_dataset.py` simulates the Carters' three accounts month by month since
January 2021, using real ETF prices: monthly 401(k) and brokerage contributions,
a yearly January Roth contribution, a yearly rebalance, and a $40K withdrawal in
June 2024 for a home renovation. It then builds a star-schema data model for
Power BI.

| Table | What's in it |
|-------|--------------|
| `dim_account` | 3 accounts with type, tax treatment and owner |
| `dim_security` | 7 funds with asset class and target weight |
| `fact_holdings` | Month-end shares, price and value by account and fund |
| `fact_cashflows` | Every contribution and withdrawal |
| `fact_performance` | Household monthly return, cumulative TWR, benchmark and excess return |

## Two kinds of return
- **Time-weighted (TWR)** removes the effect of deposits and withdrawals. It
  measures the investment decisions, so it's the number compared with the benchmark.
- **Money-weighted (MWR / IRR)** includes the timing of the client's cash flows.
  It's what the client actually earned.

The script prints both. The benchmark is 45% US stocks, 15% international
stocks and 40% US bonds.

## Build the dashboard
Follow [POWERBI_STEPS.md](POWERBI_STEPS.md). Power BI Desktop runs on Windows
only. On a Mac, use a Windows PC (many campus computer labs have Power BI)
or a Windows virtual machine, or build the same pages in Tableau, which runs on Mac.

## Results

From January 2021 to November 2026 the household grew from $865K to $1.91M, including $409K of net contributions.

| Measure | Yearly |
|---|---|
| Time-weighted return | 8.10% |
| Benchmark (45/15/40) | 7.53% |
| Money-weighted return | 8.38% |

The portfolio beat its benchmark by about 0.6 points a year. The money-weighted return is higher than the time-weighted one because the Carters kept adding money through a rising market.
