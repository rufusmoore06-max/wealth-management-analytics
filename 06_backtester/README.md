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
