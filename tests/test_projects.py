"""
Tests that check the math in every project against answers worked out
by hand. Run from the repo folder:

    python -m pytest -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
for d in ["01_retirement_monte_carlo", "02_portfolio_builder", "04_rebalancing_tax_loss_harvesting",
          "05_roth_conversion", "06_backtester"]:
    sys.path.insert(0, str(ROOT / d))

import monte_carlo as mc
import risk_profile as rp
import optimizer as opt
import tax_tools as tt
import tax_engine as te
import roth_analyzer as ra
import backtest as bt


# ---------- Project 1 ----------

def test_monte_carlo_matches_hand_calculation_with_no_randomness():
    """With zero volatility and zero inflation, every path is identical and
    must equal a simple compound-interest calculation."""
    mkt = mc.MarketAssumptions(stock_return=0.05, stock_vol=0.0, bond_return=0.05, bond_vol=1e-9,
                               stock_bond_corr=0.0, inflation_mean=0.0, inflation_vol=0.0, fee=0.0)
    plan = mc.PlanInputs(current_age=60, retirement_age=62, plan_to_age=64, start_balance=100_000,
                         annual_savings=10_000, retirement_spending=20_000, social_security=0,
                         social_security_age=70)
    res = mc.simulate(plan, mkt, n_sims=10)
    b = 100_000
    for _ in range(2):
        b = (b + 10_000) * 1.05
    for _ in range(2):
        b = (b - 20_000) * 1.05
    assert res.balances[0, -1] == pytest.approx(b, rel=1e-6)
    assert res.success_rate == 1.0


def test_monte_carlo_fails_when_spending_is_impossible():
    plan = mc.PlanInputs(current_age=65, retirement_age=65, plan_to_age=90, start_balance=100_000,
                         annual_savings=0, retirement_spending=100_000, social_security=0,
                         social_security_age=70)
    assert mc.simulate(plan, n_sims=500).success_rate < 0.01


# ---------- Project 2 ----------

def test_risk_score_uses_lower_of_tolerance_and_capacity():
    out = rp.assess([4, 4, 4, 4], [0, 0, 1, 1])
    assert out["final_score"] == out["capacity_score"]
    assert out["profile"] == "Conservative"
    assert out["limited_by"] == "capacity"


def test_optimizer_weights_are_valid():
    rng = np.random.default_rng(0)
    rets = pd.DataFrame(rng.normal(0.006, 0.04, (120, 4)), columns=["SPY", "EFA", "AGG", "GLD"])
    cov = opt.annual_covariance(rets).values
    mu = np.array([0.07, 0.07, 0.045, 0.04])
    w = opt.max_sharpe(mu, cov, 0.03)
    assert w.sum() == pytest.approx(1.0)
    assert (w >= -1e-9).all() and (w <= 0.45 + 1e-6).all()


# ---------- Project 4 ----------

def _lots():
    today = pd.Timestamp("2026-12-15")
    lots = pd.DataFrame([
        {"lot_id": "L1", "ticker": "SPY", "purchase_date": "2020-01-02", "shares": 100, "cost_per_share": 300},
        {"lot_id": "L2", "ticker": "SPY", "purchase_date": "2026-06-01", "shares": 100, "cost_per_share": 700},
        {"lot_id": "L3", "ticker": "AGG", "purchase_date": "2021-01-04", "shares": 500, "cost_per_share": 115},
    ])
    prices = pd.Series({"SPY": 600.0, "AGG": 100.0})
    return tt.add_market_values(lots, prices, today), today


def test_tax_lot_terms_and_gains():
    lots, _ = _lots()
    l1, l2 = lots.set_index("lot_id").loc[["L1", "L2"]].itertuples()
    assert l1.term == "Long" and l1.unrealized == 30_000
    assert l2.term == "Short" and l2.unrealized == -10_000


def test_wash_sale_detection():
    _, today = _lots()
    purchases = pd.DataFrame([{"date": "2026-12-01", "ticker": "AGG"}])
    assert tt.wash_sale_blocked("AGG", purchases, today)
    assert not tt.wash_sale_blocked("SPY", purchases, today)


def test_lot_picker_sells_losses_first():
    lots, _ = _lots()
    sales = tt.pick_lots_to_sell(lots, "SPY", 30_000)
    assert sales[0]["lot_id"] == "L2" and sales[0]["gain"] < 0


# ---------- Project 5 ----------

def test_federal_tax_known_value():
    # $150,000 ordinary income, married filing jointly, 2026:
    # taxable = 150,000 - 32,200 = 117,800
    # 10% x 24,800 + 12% x 76,000 + 22% x 17,000 = 2,480 + 9,120 + 3,740 = 15,340
    assert te.federal_tax(150_000) == pytest.approx(15_340)


def test_capital_gains_stack_on_top_of_ordinary_income():
    # Ordinary 60,000 -> taxable 27,800. Gains 100,000 fill the 0% band up to
    # 98,900 (71,100 at 0%), the remaining 28,900 at 15% = 4,335
    ordinary_tax = te.federal_tax(60_000)
    assert te.federal_tax(60_000, 100_000) - ordinary_tax == pytest.approx(4_335)


def test_rmd_start_age_and_amount():
    assert te.rmd_start_age(1959) == 73
    assert te.rmd_start_age(1981) == 75
    assert te.rmd(1_000_000, 74, 1981) == 0
    assert te.rmd(1_000_000, 75, 1981) == pytest.approx(1_000_000 / 24.6)


def test_conversions_never_exceed_bracket_ceiling():
    inp = ra.RetireeInputs(start_age=62, end_age=80, birth_year=1981, traditional=2_000_000,
                           roth=100_000, taxable=1_000_000, taxable_basis=600_000, spending=120_000,
                           ss_age=67, ss_benefit=50_000)
    df = ra.project(inp, ra.Strategy("22%", 0.22))
    window = df[df.age <= 74]
    assert (window.ordinary_income <= te.bracket_top(0.22) + 1).all()
    assert df.conversion.sum() > 0


# ---------- Project 6 ----------

def test_drawdown_and_cagr():
    r = pd.Series([0.10, -0.50, 0.20, 0.0], index=pd.period_range("2020-01", periods=4, freq="M"))
    assert bt.max_drawdown(r) == pytest.approx(-0.50)
    assert bt.cagr(pd.Series([0.01] * 12)) == pytest.approx(1.01 ** 12 - 1)


def test_backtest_fixed_weights_without_costs():
    rets = pd.DataFrame({"A": [0.10, 0.00], "B": [0.00, 0.10]})
    out = bt.run(rets, bt.fixed({"A": 0.5, "B": 0.5}), cost_bps=0)
    assert list(out.round(6)) == [0.05, 0.05]


# ---------- Project 3 ----------

def test_monthly_irr():
    sys.path.insert(0, str(ROOT / "03_client_dashboard"))
    import build_dataset as bd
    # Invest 100 now, get 110 after 12 months -> 10%/yr
    flows = np.zeros(13)
    flows[0], flows[-1] = -100, 110
    assert (1 + bd.monthly_irr(flows)) ** 12 - 1 == pytest.approx(0.10, abs=1e-9)
