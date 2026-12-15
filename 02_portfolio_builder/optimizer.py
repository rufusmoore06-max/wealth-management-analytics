"""
Mean-variance portfolio optimization (Markowitz).

Inputs:
  * expected returns: forward-looking capital market assumptions
  * covariance matrix: estimated from historical monthly returns
Constraints: no shorting, weights sum to 100%, a cap per asset,
and a minimum equity share per risk profile.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

EQUITY = {"SPY", "EFA", "EEM", "VNQ"}


def annual_covariance(monthly_returns: pd.DataFrame) -> pd.DataFrame:
    return monthly_returns.cov() * 12


def port_stats(w, mu, cov, rf):
    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    return ret, vol, (ret - rf) / vol if vol > 0 else np.nan


def _solve(objective, n, extra_constraints=(), max_weight=0.45, x0=None):
    """Run SLSQP from several starting points and keep the best answer that
    meets every constraint. One starting point is not always enough: with
    real data the solver sometimes stalls on its first try."""
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}, *extra_constraints]
    rng = np.random.default_rng(0)
    starts = [np.full(n, 1 / n) if x0 is None else x0]
    for _ in range(12):
        z = np.minimum(rng.dirichlet(np.ones(n)), max_weight)
        starts.append(z / z.sum())
    best, best_val, last_msg = None, np.inf, ""
    for start in starts:
        res = minimize(objective, start, method="SLSQP", bounds=[(0, max_weight)] * n,
                       constraints=cons, options={"maxiter": 1000, "ftol": 1e-12})
        w = np.clip(res.x, 0, None)
        w = w / w.sum()
        ok = all(c["fun"](w) >= -1e-6 if c["type"] == "ineq" else abs(c["fun"](w)) < 1e-6
                 for c in cons) and (w <= max_weight + 1e-6).all()
        last_msg = res.message
        if ok and objective(w) < best_val:
            best, best_val = w, objective(w)
    if best is None:
        raise RuntimeError(last_msg)
    return best


def min_variance_for_return(target, mu, cov, max_weight=0.45):
    n = len(mu)
    return _solve(lambda w: w @ cov @ w, n,
                  [{"type": "eq", "fun": lambda w: w @ mu - target}], max_weight)


def efficient_frontier(mu, cov, rf, points=40, max_weight=0.45):
    lo = float(mu[np.argmin(np.diag(cov))])
    # Highest return reachable under the weight cap
    hi = -minimize(lambda w: -(w @ mu), np.full(len(mu), 1 / len(mu)), method="SLSQP",
                   bounds=[(0, max_weight)] * len(mu),
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}]).fun
    rows = []
    for t in np.linspace(lo, hi * 0.999, points):
        try:
            w = min_variance_for_return(t, mu, cov, max_weight)
        except RuntimeError:
            continue
        r, v, s = port_stats(w, mu, cov, rf)
        rows.append({"return": r, "vol": v, "sharpe": s, "weights": w})
    return pd.DataFrame(rows)


def max_sharpe(mu, cov, rf, max_weight=0.45):
    return _solve(lambda w: -port_stats(w, mu, cov, rf)[2], len(mu), max_weight=max_weight)


def portfolio_for_profile(mu, cov, rf, tickers, target_vol, min_equity, max_weight=0.45):
    """Highest expected return whose volatility stays at or under the
    profile's target, with at least `min_equity` in stocks/REITs."""
    eq_mask = np.array([t in EQUITY for t in tickers], dtype=float)
    eq_con = {"type": "ineq", "fun": lambda w: w @ eq_mask - min_equity}
    # Step 1: lowest-risk mix that meets the equity minimum (a feasible start)
    w0 = _solve(lambda w: w @ cov @ w * 100, len(mu), [eq_con], max_weight)
    if np.sqrt(w0 @ cov @ w0) > target_vol:
        return w0  # target unreachable: return the least risky mix that qualifies
    # Step 2: push expected return up until volatility hits the target.
    # Scaling the constraint by 100 helps the solver converge.
    vol_con = {"type": "ineq", "fun": lambda w: 100 * (target_vol ** 2 - w @ cov @ w)}
    return _solve(lambda w: -(w @ mu) * 100, len(mu), [vol_con, eq_con], max_weight, x0=w0)
