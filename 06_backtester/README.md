# 6. Portfolio Backtester

**Client question:** "How would this portfolio have held up in a crash?"

## What it does
Monthly backtest from 2005 of four portfolios:
- All equity (SPY)
- 60/40 (SPY/AGG)
- Risk parity: each of stocks, long Treasuries, bonds and gold sized by the
  inverse of its trailing 12-month volatility, using only past data
- The Carter model from Project 2

Includes a 5 bps cost on every dollar traded.

## Metrics
CAGR, volatility, Sharpe and Sortino (against short Treasuries), max drawdown,
months to recover, worst month, and returns in three stress periods: the 2008
crisis, the COVID crash, and 2022, when stocks and bonds fell together.

## Outputs
`output/backtest_summary.csv`, `output/growth.png`, `output/drawdowns.png`,
`output/risk_return.png`

## Limits
ETF data only goes back to the mid-2000s, so this misses the 1970s inflation
and the 2000-02 bear market. Past results don't predict future ones.

## Results (Feb 2005 to Nov 2026)

![Growth of $10,000](output/growth.png)

| Portfolio | CAGR | Volatility | Sharpe | Max drawdown | 2022 |
|---|---|---|---|---|---|
| All equity (SPY) | 10.7% | 14.8% | 0.62 | -50.8% | -18.2% |
| 60/40 | 7.8% | 9.5% | 0.63 | -32.3% | -15.8% |
| Risk parity | 5.9% | 6.4% | 0.70 | -19.6% | -15.7% |
| Carter model | 6.2% | 10.0% | 0.46 | -34.6% | -16.6% |

![Drawdowns](output/drawdowns.png)

Risk parity had the best risk-adjusted return and barely moved in 2008. The Carter model lagged a plain 60/40 because US stocks beat international markets over this period, which is the bet Project 2's assumptions made in the other direction. In 2022 every mix fell, since stocks and bonds dropped together.
