"""
Simplified federal + state income tax engine for retirement planning.

Uses 2026 IRS figures for married couples filing jointly (Rev. Proc. 2025-32,
after the One Big Beautiful Bill Act). The model works in TODAY'S dollars,
and brackets rise with inflation every year, so holding them fixed in
today's dollars is a fair approximation. Update these numbers each year.

Left out on purpose, to keep it readable: the exact Social Security
taxation formula (we assume 85% is taxable, which is true for most
retirees with this much income), Medicare IRMAA surcharges, the NIIT,
and the temporary senior deduction.
"""

STANDARD_DEDUCTION = 32_200

# (top of bracket in taxable income, rate)
ORDINARY_BRACKETS = [
    (24_800, 0.10),
    (100_800, 0.12),
    (211_400, 0.22),
    (403_550, 0.24),
    (512_450, 0.32),
    (768_700, 0.35),
    (float("inf"), 0.37),
]

# Long-term capital gains: 0% up to $98,900 of taxable income, 15% up to $613,700
LTCG_BRACKETS = [(98_900, 0.0), (613_700, 0.15), (float("inf"), 0.20)]

SS_TAXABLE_SHARE = 0.85


def bracket_top(rate: float) -> float:
    """Top of the bracket with this rate, as GROSS ordinary income (adds back
    the standard deduction). Used for 'fill the 22% bracket' conversions."""
    for top, r in ORDINARY_BRACKETS:
        if abs(r - rate) < 1e-9:
            return top + STANDARD_DEDUCTION
    raise ValueError(f"No bracket at {rate:.0%}")


def ordinary_tax(taxable_income: float) -> float:
    tax, prev = 0.0, 0.0
    for top, rate in ORDINARY_BRACKETS:
        if taxable_income <= prev:
            break
        tax += (min(taxable_income, top) - prev) * rate
        prev = top
    return tax


def federal_tax(ordinary_income: float, ltcg: float = 0.0) -> float:
    """Gross ordinary income (wages, IRA withdrawals, conversions, taxable
    Social Security) plus long-term gains. Gains stack on top of ordinary
    income when finding their rate."""
    taxable_ordinary = max(0.0, ordinary_income - STANDARD_DEDUCTION)
    leftover_deduction = max(0.0, STANDARD_DEDUCTION - ordinary_income)
    gains = max(0.0, ltcg - leftover_deduction)
    tax = ordinary_tax(taxable_ordinary)
    start = taxable_ordinary
    prev = 0.0
    for top, rate in LTCG_BRACKETS:
        lo, hi = max(start, prev), min(start + gains, top)
        if hi > lo:
            tax += (hi - lo) * rate
        prev = top
    return tax


def marginal_rate(ordinary_income: float) -> float:
    t = max(0.0, ordinary_income - STANDARD_DEDUCTION)
    for top, rate in ORDINARY_BRACKETS:
        if t < top:
            return rate
    return ORDINARY_BRACKETS[-1][1]


# IRS Uniform Lifetime Table (used for required minimum distributions)
UNIFORM_LIFETIME = {
    72: 27.4, 73: 26.5, 74: 25.5, 75: 24.6, 76: 23.7, 77: 22.9, 78: 22.0, 79: 21.1,
    80: 20.2, 81: 19.4, 82: 18.5, 83: 17.7, 84: 16.8, 85: 16.0, 86: 15.2, 87: 14.4,
    88: 13.7, 89: 12.9, 90: 12.2, 91: 11.5, 92: 10.8, 93: 10.1, 94: 9.5, 95: 8.9,
    96: 8.4, 97: 7.8, 98: 7.3, 99: 6.8, 100: 6.4,
}


def rmd_start_age(birth_year: int) -> int:
    """SECURE 2.0: 73 for people born 1951-1959, 75 for 1960 and later."""
    return 75 if birth_year >= 1960 else 73


def rmd(balance: float, age: int, birth_year: int) -> float:
    if age < rmd_start_age(birth_year):
        return 0.0
    return balance / UNIFORM_LIFETIME.get(age, 6.4)
