"""
Monthly portfolio backtester with risk metrics.

Strategies get a weight vector each month (fixed weights, or weights
computed only from data available at that time, so nothing looks ahead).
"""
from __future__ import annotations
import numpy as np
import pandas as pd

TRADING_MONTHS = 12


def run(returns: pd.DataFrame, weight_fn, cost_bps: float = 5.0) -> pd.Series:
    """returns: monthly simple returns. weight_fn(history) -> pd.Series of
    weights, called with returns strictly BEFORE the month being invested.
    cost_bps: trading cost per dollar traded, in basis points."""
    out, prev_w = [], None
    for i in range(len(returns)):
        hist = returns.iloc[:i]
        w = weight_fn(hist).reindex(returns.columns, fill_value=0.0)
        r = returns.iloc[i].fillna(0.0)
        turnover = w.sub(prev_w, fill_value=0).abs().sum() if prev_w is not None else 0.0
        out.append(float(w @ r) - turnover * cost_bps / 10_000)
        # Weights drift with returns until the next rebalance
        grown = w * (1 + r)
        prev_w = grown / grown.sum() if grown.sum() else w
    return pd.Series(out, index=returns.index)


def fixed(weights: dict):
    s = pd.Series(weights, dtype=float)
    return lambda hist: s


def risk_parity(tickers, lookback=12, min_history=6):
    """Each asset contributes about the same risk: weight ~ 1 / volatility."""
    def fn(hist):
        h = hist[tickers].dropna().tail(lookback)
        if len(h) < min_history:
            return pd.Series(1 / len(tickers), index=tickers)
        inv = 1 / h.std().replace(0, np.nan)
        return (inv / inv.sum()).fillna(0)
    return fn


# ---- metrics ----

def growth(r: pd.Series, start: float = 10_000) -> pd.Series:
    return start * (1 + r).cumprod()


def drawdown(r: pd.Series) -> pd.Series:
    w = (1 + r).cumprod()
    return w / w.cummax() - 1


def max_drawdown(r: pd.Series) -> float:
    return float(drawdown(r).min())


def recovery_months(r: pd.Series) -> float:
    """Months from the bottom of the worst drawdown back to the old high
    (nan if it hasn't recovered yet)."""
    dd = drawdown(r)
    bottom = dd.idxmin()
    after = dd.loc[bottom:]
    rec = after[after >= -1e-12]
    if rec.empty:
        return float("nan")
    return float(len(dd.loc[bottom:rec.index[0]]) - 1)


def cagr(r: pd.Series) -> float:
    years = len(r) / TRADING_MONTHS
    return float((1 + r).prod() ** (1 / years) - 1)


def volatility(r: pd.Series) -> float:
    return float(r.std() * np.sqrt(TRADING_MONTHS))


def sharpe(r: pd.Series, rf: pd.Series | float = 0.0) -> float:
    ex = r - rf
    return float(ex.mean() / ex.std() * np.sqrt(TRADING_MONTHS))


def sortino(r: pd.Series, rf: pd.Series | float = 0.0) -> float:
    """Like Sharpe, but only counts downside volatility."""
    ex = r - rf
    downside = np.sqrt((np.minimum(ex, 0) ** 2).mean()) * np.sqrt(TRADING_MONTHS)
    return float(ex.mean() * TRADING_MONTHS / downside)


def period_return(r: pd.Series, start: str, end: str) -> float:
    return float((1 + r.loc[start:end]).prod() - 1)


def summary(results: dict, rf_monthly) -> pd.DataFrame:
    rows = {}
    for name, r in results.items():
        rows[name] = {
            "CAGR": cagr(r), "Volatility": volatility(r), "Sharpe": sharpe(r, rf_monthly),
            "Sortino": sortino(r, rf_monthly), "Max drawdown": max_drawdown(r),
            "Recovery (months)": recovery_months(r), "Worst month": r.min(),
            "2008 crisis": period_return(r, "2007-11", "2009-02"),
            "COVID crash": period_return(r, "2020-02", "2020-03"),
            "2022": period_return(r, "2022-01", "2022-12"),
        }
    return pd.DataFrame(rows).T
