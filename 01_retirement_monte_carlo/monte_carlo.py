"""
Retirement Monte Carlo engine.

Simulates thousands of possible futures for a household's portfolio:
saving until retirement, then withdrawing spending (minus Social Security)
until the end of the plan. Each year's stock return, bond return and
inflation are drawn at random, with stocks and bonds correlated.

A path "succeeds" if the money never runs out.
"""
from __future__ import annotations
from dataclasses import dataclass

import numpy as np


@dataclass
class MarketAssumptions:
    stock_return: float = 0.065     # expected yearly return, nominal
    stock_vol: float = 0.17         # yearly volatility (standard deviation)
    bond_return: float = 0.045
    bond_vol: float = 0.06
    stock_bond_corr: float = 0.10
    inflation_mean: float = 0.025
    inflation_vol: float = 0.012
    fee: float = 0.0075             # advisory + fund fees per year


@dataclass
class PlanInputs:
    current_age: int
    retirement_age: int
    plan_to_age: int
    start_balance: float
    annual_savings: float           # today's dollars, grows with inflation
    retirement_spending: float      # today's dollars, grows with inflation
    social_security: float          # today's dollars, grows with inflation
    social_security_age: int
    stock_weight_working: float = 0.70
    stock_weight_retired: float = 0.55


@dataclass
class SimulationResult:
    ages: np.ndarray                # age at the end of each year
    balances: np.ndarray            # nominal dollars, shape (n_sims, n_years + 1)
    real_balances: np.ndarray       # in today's dollars
    success_rate: float
    depletion_ages: np.ndarray      # age money ran out (nan if never)

    def percentile(self, q, real=True):
        data = self.real_balances if real else self.balances
        return np.percentile(data, q, axis=0)


def simulate(plan: PlanInputs, mkt: MarketAssumptions = MarketAssumptions(),
             n_sims: int = 10_000, seed: int | None = 42) -> SimulationResult:
    rng = np.random.default_rng(seed)
    n_years = plan.plan_to_age - plan.current_age
    ages = np.arange(plan.current_age, plan.plan_to_age + 1)

    # Correlated normal draws for stocks and bonds
    cov = np.array([
        [mkt.stock_vol ** 2, mkt.stock_bond_corr * mkt.stock_vol * mkt.bond_vol],
        [mkt.stock_bond_corr * mkt.stock_vol * mkt.bond_vol, mkt.bond_vol ** 2],
    ])
    draws = rng.multivariate_normal([0, 0], cov, size=(n_sims, n_years))
    # Lognormal returns: arithmetic mean matches the assumption, and a
    # year can never lose more than 100%
    stock_r = np.exp(np.log1p(mkt.stock_return) - 0.5 * mkt.stock_vol ** 2 + draws[..., 0]) - 1
    bond_r = np.exp(np.log1p(mkt.bond_return) - 0.5 * mkt.bond_vol ** 2 + draws[..., 1]) - 1
    inflation = rng.normal(mkt.inflation_mean, mkt.inflation_vol, size=(n_sims, n_years))

    balances = np.zeros((n_sims, n_years + 1))
    balances[:, 0] = plan.start_balance
    price_level = np.ones((n_sims, n_years + 1))
    alive = np.ones(n_sims, dtype=bool)
    depletion_ages = np.full(n_sims, np.nan)

    for y in range(n_years):
        age = plan.current_age + y
        w = plan.stock_weight_working if age < plan.retirement_age else plan.stock_weight_retired
        port_r = w * stock_r[:, y] + (1 - w) * bond_r[:, y] - mkt.fee

        # Cash flow at the start of the year, in nominal dollars
        if age < plan.retirement_age:
            flow = plan.annual_savings * price_level[:, y]
        else:
            ss = plan.social_security if age >= plan.social_security_age else 0.0
            flow = -(plan.retirement_spending - ss) * price_level[:, y]

        b = (balances[:, y] + flow) * (1 + port_r)
        newly_broke = alive & (b <= 0)
        depletion_ages[newly_broke] = age
        alive &= ~newly_broke
        balances[:, y + 1] = np.where(alive, b, 0.0)
        price_level[:, y + 1] = price_level[:, y] * (1 + inflation[:, y])

    return SimulationResult(
        ages=ages,
        balances=balances,
        real_balances=balances / price_level,
        success_rate=float(alive.mean()),
        depletion_ages=depletion_ages,
    )


def max_sustainable_spending(plan: PlanInputs, target_success: float = 0.90,
                             mkt: MarketAssumptions = MarketAssumptions(),
                             n_sims: int = 5_000, tol: float = 500) -> float:
    """Highest yearly retirement spending (today's dollars) that keeps the
    success rate at or above the target. Uses binary search."""
    lo, hi = 0.0, plan.retirement_spending * 3
    while hi - lo > tol:
        mid = (lo + hi) / 2
        trial = PlanInputs(**{**plan.__dict__, "retirement_spending": mid})
        if simulate(trial, mkt, n_sims=n_sims, seed=1).success_rate >= target_success:
            lo = mid
        else:
            hi = mid
    return lo
