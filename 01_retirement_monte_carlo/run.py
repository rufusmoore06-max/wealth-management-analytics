"""
Project 1: Retirement Monte Carlo simulator for the Carter household.

Run from the repo folder:
    python 01_retirement_monte_carlo/run.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import numpy as np
import matplotlib.pyplot as plt

from common.household import CARTERS
from common.charts import save, dollars, NAVY, TEAL, CORAL, GREY
from monte_carlo import PlanInputs, MarketAssumptions, simulate, max_sustainable_spending

OUT = HERE / "output"
OUT.mkdir(exist_ok=True)


def build_plan(h=CARTERS) -> PlanInputs:
    return PlanInputs(
        current_age=h.older_age,
        retirement_age=h.retirement_age,
        plan_to_age=h.plan_to_age,
        start_balance=h.total_investable,
        annual_savings=h.contrib_401k + h.contrib_roth + h.contrib_taxable,
        retirement_spending=h.retirement_spending,
        social_security=h.social_security_annual,
        social_security_age=h.social_security_age,
    )


def fan_chart(res, plan, path):
    fig, ax = plt.subplots()
    ages = res.ages
    p5, p25, p50, p75, p95 = (res.percentile(q) for q in (5, 25, 50, 75, 95))
    ax.fill_between(ages, p5, p95, color=TEAL, alpha=0.15, label="5th-95th percentile")
    ax.fill_between(ages, p25, p75, color=TEAL, alpha=0.35, label="25th-75th percentile")
    ax.plot(ages, p50, color=NAVY, lw=2.5, label="Median")
    ax.axvline(plan.retirement_age, color=GREY, ls="--", lw=1)
    ax.text(plan.retirement_age + 0.3, ax.get_ylim()[1] * 0.92, "Retire", color=GREY)
    ax.axvline(plan.social_security_age, color=GREY, ls=":", lw=1)
    ax.text(plan.social_security_age + 0.3, ax.get_ylim()[1] * 0.84, "Social Security", color=GREY)
    ax.yaxis.set_major_formatter(dollars)
    ax.set_xlabel("Age (Alex)")
    ax.set_ylabel("Portfolio value (today's dollars)")
    ax.set_title(f"Carter household: {len(res.balances):,} simulated futures "
                 f"| {res.success_rate:.0%} success")
    ax.legend(loc="upper left")
    save(fig, path)


def spending_sensitivity(plan, path):
    levels = np.arange(110_000, 200_001, 10_000)
    rates = [simulate(PlanInputs(**{**plan.__dict__, "retirement_spending": s}),
                      n_sims=4000, seed=3).success_rate for s in levels]
    fig, ax = plt.subplots()
    colors = [TEAL if r >= 0.85 else (CORAL if r < 0.70 else "#E9C46A") for r in rates]
    ax.bar([f"${s/1000:.0f}K" for s in levels], rates, color=colors)
    ax.axhline(0.85, color=GREY, ls="--", lw=1)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Probability of success")
    ax.set_xlabel("Yearly retirement spending (today's dollars)")
    ax.set_title("How spending changes the odds")
    for i, r in enumerate(rates):
        ax.text(i, r + 0.02, f"{r:.0%}", ha="center", fontsize=9)
    save(fig, path)
    return dict(zip(levels.tolist(), rates))


def main():
    plan = build_plan()
    print("\n=== Project 1: Retirement Monte Carlo (Carter household) ===")
    print(f"Starting portfolio: ${plan.start_balance:,.0f}")
    print(f"Saving ${plan.annual_savings:,.0f}/yr until age {plan.retirement_age}, "
          f"then spending ${plan.retirement_spending:,.0f}/yr (today's dollars)")

    res = simulate(plan)
    p10, p50, p90 = (res.percentile(q)[-1] for q in (10, 50, 90))
    ret_idx = plan.retirement_age - plan.current_age
    print(f"\nProbability of success:       {res.success_rate:.1%}")
    print(f"Median at retirement:         ${res.percentile(50)[ret_idx]:,.0f} (today's dollars)")
    print(f"At age {plan.plan_to_age}: 10th pct ${p10:,.0f} | median ${p50:,.0f} | 90th pct ${p90:,.0f}")
    failed = res.depletion_ages[~np.isnan(res.depletion_ages)]
    if failed.size:
        print(f"In failing paths, money runs out at a median age of {np.median(failed):.0f}")

    safe = max_sustainable_spending(plan, 0.90)
    print(f"Max spending with 90% success: ${safe:,.0f}/yr")

    print("\nCharts:")
    fan_chart(res, plan, OUT / "fan_chart.png")
    spending_sensitivity(plan, OUT / "spending_sensitivity.png")

    # Stress test: lower expected returns
    low = MarketAssumptions(stock_return=0.05, bond_return=0.035)
    print(f"\nStress test (stocks 5%, bonds 3.5%): success {simulate(plan, low).success_rate:.1%}")


if __name__ == "__main__":
    main()
