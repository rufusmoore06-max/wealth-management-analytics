# Wealth Management Analytics Portfolio

Six projects that model the core work of a private wealth advisor, built
around one fictional client family, **the Carters**: a dual-income couple in
Los Angeles, ages 45 and 43, with $1.24M invested across a 401(k), a Roth IRA
and a joint brokerage account.

Each project answers a question a client would ask.

| # | Project | Client question | Tools |
|---|---------|-----------------|-------|
| 1 | [Retirement Monte Carlo](01_retirement_monte_carlo) | "Will we have enough to retire at 62?" | Python, NumPy |
| 2 | [Risk profile and portfolio builder](02_portfolio_builder) | "How should our money be invested?" | Python, SciPy optimization |
| 3 | [Client review dashboard](03_client_dashboard) | "How are we doing?" | Python, Power BI, DAX |
| 4 | [Rebalancing and tax-loss harvesting](04_rebalancing_tax_loss_harvesting) | "Are we on target, and can we save on taxes?" | Python, pandas |
| 5 | [Roth conversion analyzer](05_roth_conversion) | "Should we convert to Roth before RMDs?" | Python |
| 6 | [Backtester](06_backtester) | "How would this have held up in 2008?" | Python, pandas |

The projects connect. Project 2's recommended portfolio feeds the backtest in
Project 6. The same household numbers in `common/household.py` drive all six.

## Headline results (real prices through Nov 2026)
- **Retirement:** 64% chance the Carters' plan lasts to 95; about $112K a year of spending gets them to 90%.
- **Portfolio:** Moderate profile, 10% volatility target, 5.9% expected return.
- **Performance:** 8.1% a year time-weighted since 2021, against 7.5% for the benchmark.
- **Taxes:** $12K of harvestable losses; filling the 12% bracket with Roth conversions adds about $108K for heirs.
- **Stress test:** the Carter model fell 35% in 2008 against 51% for the S&P 500.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py
```

Charts and tables land in each project's `output/` folder. Prices come from
Yahoo Finance through `yfinance` and are cached in `data/`.

## Main assumptions
- Expected returns are forward-looking capital market assumptions
  (`common/household.py`), not historical averages. Volatility and
  correlation come from monthly returns since 2005.
- Taxes use 2026 federal brackets for married filing jointly, plus a flat
  state rate. Social Security is assumed 85% taxable.
- The Carters and every figure about them are invented.

## Tests
`python -m pytest -q` checks the math against hand-worked answers: compound
growth, 2026 tax calculations, capital gains stacking, RMD start ages,
wash-sale detection, drawdowns and IRR.

---
Built by Rufus Moore, University of Miami Herbert Business School (BBA Finance
and Business Analytics, 2028). This is an educational project, not investment,
tax or legal advice.
