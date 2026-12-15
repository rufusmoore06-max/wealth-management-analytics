"""
Year-by-year retirement tax projection, with and without Roth conversions.

Each year from retirement to the end of the plan:
  1. Take any required minimum distribution (RMD) from the traditional account.
  2. Convert extra traditional money to Roth, up to the top of a chosen
     tax bracket (only before RMDs begin).
  3. Fund spending + taxes from: Social Security, the RMD, then the
     taxable account, then traditional, then Roth (the usual order).
  4. Grow what's left at the real (after-inflation) return.

All figures are in today's dollars.
"""
from __future__ import annotations
from dataclasses import dataclass, field

import pandas as pd

from tax_engine import (federal_tax, bracket_top, rmd, rmd_start_age, SS_TAXABLE_SHARE)


@dataclass
class RetireeInputs:
    start_age: int
    end_age: int
    birth_year: int
    traditional: float
    roth: float
    taxable: float
    taxable_basis: float
    spending: float
    ss_age: int
    ss_benefit: float
    real_return: float = 0.04
    state_rate: float = 0.06        # flat stand-in for state income tax
    heir_tax_rate: float = 0.32     # heirs' rate on inherited traditional money


@dataclass
class Strategy:
    name: str
    fill_to_rate: float | None = None   # e.g. 0.22 = convert up to the top of the 22% bracket
    stop_age: int | None = None         # last conversion age (default: year before RMDs)


def _taxes(ordinary, gains, taxable_ss, state_rate):
    # Flat state tax on income other than Social Security (California, like
    # most states, does not tax Social Security benefits)
    return federal_tax(ordinary, gains) + state_rate * max(0.0, ordinary - taxable_ss + gains)


def project(inp: RetireeInputs, strat: Strategy) -> pd.DataFrame:
    trad, roth, tax_acct, basis = inp.traditional, inp.roth, inp.taxable, inp.taxable_basis
    stop = strat.stop_age or rmd_start_age(inp.birth_year) - 1
    rows = []
    for age in range(inp.start_age, inp.end_age + 1):
        ss = inp.ss_benefit if age >= inp.ss_age else 0.0
        req = min(rmd(trad, age, inp.birth_year), trad)
        trad -= req
        base_ordinary = req + SS_TAXABLE_SHARE * ss

        converting = strat.fill_to_rate is not None and age <= stop
        ceiling = bracket_top(strat.fill_to_rate) if converting else 0.0

        # Solve for withdrawals and the conversion together: cash must cover
        # spending + this year's taxes, and the conversion fills whatever room
        # is left in the target bracket after other income. Taxes depend on
        # both, so iterate until the numbers settle.
        conv = from_tax = from_trad = from_roth = gains = tax = 0.0
        ordinary = base_ordinary
        for _ in range(60):
            need = inp.spending + tax - ss - req
            from_tax = min(max(need, 0.0), tax_acct)
            need -= from_tax
            from_trad = min(max(need, 0.0), trad)
            need -= from_trad
            from_roth = min(max(need, 0.0), roth + conv)
            if converting:
                conv = max(0.0, min(trad - from_trad, ceiling - base_ordinary - from_trad))
            gain_share = 1 - basis / tax_acct if tax_acct > 0 else 0.0
            gains = from_tax * max(gain_share, 0.0)
            ordinary = base_ordinary + conv + from_trad
            new_tax = _taxes(ordinary, gains, SS_TAXABLE_SHARE * ss, inp.state_rate)
            if abs(new_tax - tax) < 0.01:
                tax = new_tax
                break
            tax = new_tax
        trad -= conv
        roth += conv

        if tax_acct > 0:
            basis -= basis * (from_tax / tax_acct)
        tax_acct -= from_tax
        trad -= from_trad
        roth -= from_roth
        shortfall = max(0.0, inp.spending + tax - ss - req - from_tax - from_trad - from_roth)
        shortfall = 0.0 if shortfall < 1 else shortfall

        g = 1 + inp.real_return
        trad, roth, tax_acct = trad * g, roth * g, tax_acct * g
        rows.append({
            "age": age, "social_security": ss, "rmd": req, "conversion": conv,
            "from_taxable": from_tax, "from_traditional": from_trad, "from_roth": from_roth,
            "ordinary_income": ordinary, "capital_gains": gains, "total_tax": tax,
            "shortfall": shortfall, "traditional_end": trad, "roth_end": roth,
            "taxable_end": tax_acct,
        })
    return pd.DataFrame(rows)


def summarize(df: pd.DataFrame, inp: RetireeInputs, name: str) -> dict:
    last = df.iloc[-1]
    after_tax_legacy = (last.taxable_end + last.roth_end
                        + last.traditional_end * (1 - inp.heir_tax_rate))
    return {
        "strategy": name,
        "lifetime_tax": df.total_tax.sum(),
        "total_converted": df.conversion.sum(),
        "peak_rmd": df.rmd.max(),
        "max_yearly_tax": df.total_tax.max(),
        "ending_traditional": last.traditional_end,
        "ending_roth": last.roth_end,
        "ending_taxable": last.taxable_end,
        "after_tax_legacy": after_tax_legacy,
        "ran_short": bool((df.shortfall > 1).any()),
    }
