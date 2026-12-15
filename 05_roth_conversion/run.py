"""
Project 5: Roth conversion and withdrawal-order analysis for the Carters.

    python 05_roth_conversion/run.py

Question it answers: in the years between retiring (62) and required
minimum distributions (75), should the Carters convert part of their
401(k) to Roth? If so, up to which tax bracket?
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import matplotlib.pyplot as plt
import pandas as pd

from common.household import CARTERS, CMA_EXPECTED_RETURN, INFLATION
from common.charts import save, dollars, NAVY, TEAL, GOLD, CORAL, GREY, PALETTE
from roth_analyzer import RetireeInputs, Strategy, project, summarize
from tax_engine import rmd_start_age

OUT = HERE / "output"
OUT.mkdir(exist_ok=True)

STRATEGIES = [
    Strategy("No conversions"),
    Strategy("Fill 12% bracket", 0.12),
    Strategy("Fill 22% bracket", 0.22),
    Strategy("Fill 24% bracket", 0.24),
    Strategy("Fill 32% bracket", 0.32),
]


def balances_at_retirement(h=CARTERS, real_return=None):
    """Grow today's balances to retirement in today's dollars."""
    alloc = h.target_allocation
    nominal = sum(w * CMA_EXPECTED_RETURN[t] for t, w in alloc.items()) - 0.0075  # minus fees
    r = real_return if real_return is not None else nominal - INFLATION
    years = h.retirement_age - h.older_age
    grow = lambda bal, add: bal * (1 + r) ** years + add * (((1 + r) ** years - 1) / r)
    return {
        "traditional": grow(h.traditional_401k, h.contrib_401k),
        "roth": grow(h.roth, h.contrib_roth),
        "taxable": grow(h.taxable, h.contrib_taxable),
        "taxable_basis": h.taxable_cost_basis + h.contrib_taxable * years,
        "real_return": r,
    }


def main():
    h = CARTERS
    alex = max(h.people, key=lambda p: p.age)
    b = balances_at_retirement(h)
    inp = RetireeInputs(
        start_age=h.retirement_age, end_age=h.plan_to_age, birth_year=alex.birth_year,
        traditional=b["traditional"], roth=b["roth"], taxable=b["taxable"],
        taxable_basis=b["taxable_basis"], spending=h.retirement_spending,
        ss_age=h.social_security_age, ss_benefit=h.social_security_annual,
        real_return=b["real_return"],
    )
    print("\n=== Project 5: Roth conversion analysis (Carter household) ===")
    print(f"Projected balances at {inp.start_age} (today's dollars, "
          f"{inp.real_return:.1%} real return):")
    print(f"  Traditional 401(k)/IRA ${inp.traditional:,.0f} | Roth ${inp.roth:,.0f} "
          f"| Taxable ${inp.taxable:,.0f}")
    print(f"RMDs start at {rmd_start_age(inp.birth_year)} (born {inp.birth_year}). "
          f"Conversion window: ages {inp.start_age}-{rmd_start_age(inp.birth_year) - 1}.")

    results, paths = [], {}
    for s in STRATEGIES:
        df = project(inp, s)
        paths[s.name] = df
        results.append(summarize(df, inp, s.name))
        df.to_csv(OUT / f"projection_{s.name.lower().replace(' ', '_').replace('%', 'pct')}.csv",
                  index=False)
    res = pd.DataFrame(results).set_index("strategy")
    base = res.loc["No conversions", "after_tax_legacy"]
    res["legacy_vs_none"] = res.after_tax_legacy - base

    def fmt(x):
        sign = "-" if x < 0 else ""
        x = abs(x)
        return f"{sign}${x/1e6:,.2f}M" if x >= 1e6 else f"{sign}${x/1e3:,.0f}K"
    cols = ["lifetime_tax", "total_converted", "peak_rmd", "after_tax_legacy", "legacy_vs_none"]
    print("\n" + res[cols].to_string(formatters={c: fmt for c in cols}))
    best = res.after_tax_legacy.idxmax()
    print(f"\nBest for after-tax wealth: {best} "
          f"({fmt(res.loc[best, 'legacy_vs_none'])} more than no conversions).")
    print("After-tax legacy = taxable + Roth + traditional x (1 - heirs' 32% tax rate).")
    if res.ran_short.any():
        print("Warning: money ran out in:", ", ".join(res.index[res.ran_short]))
    res.to_csv(OUT / "strategy_comparison.csv")

    print("\nCharts:")
    fig, ax = plt.subplots()
    for (name, df), c in zip(paths.items(), PALETTE):
        ax.plot(df.age, df.traditional_end, label=name, color=c, lw=2)
    ax.yaxis.set_major_formatter(dollars)
    ax.set_xlabel("Age (Alex)")
    ax.set_title("Traditional 401(k)/IRA balance by strategy (today's dollars)")
    ax.legend()
    save(fig, OUT / "traditional_balance.png")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    for ax, name in zip(axes, ["No conversions", best]):
        df = paths[name]
        ax.bar(df.age, df.total_tax, color=CORAL if name == "No conversions" else TEAL)
        ax.set_title(name)
        ax.set_xlabel("Age")
        ax.yaxis.set_major_formatter(dollars)
    axes[0].set_ylabel("Taxes paid that year")
    fig.suptitle("Pay tax now at known rates, or later when RMDs force it", fontweight="bold")
    save(fig, OUT / "tax_timing.png")

    fig, ax = plt.subplots()
    x = range(len(res))
    ax.bar([i - 0.2 for i in x], res.lifetime_tax, width=0.4, label="Lifetime taxes", color=CORAL)
    ax.bar([i + 0.2 for i in x], res.after_tax_legacy, width=0.4, label="After-tax legacy", color=NAVY)
    ax.set_xticks(list(x), res.index, rotation=15)
    ax.yaxis.set_major_formatter(dollars)
    ax.set_title("Lifetime taxes vs. what's left for heirs")
    ax.legend()
    save(fig, OUT / "strategy_comparison.png")


if __name__ == "__main__":
    main()
