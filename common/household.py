"""
The Carter household: one fictional client family used by all six projects.

Every project reads from this file, so the portfolio tells one story:
a complete plan for a single family. Change a number here and every
project picks it up.

All people and figures are invented for portfolio purposes.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Person:
    name: str
    age: int
    birth_year: int
    salary: float


@dataclass
class Household:
    family_name: str
    city: str
    filing_status: str
    people: list
    # Account balances today, in dollars
    traditional_401k: float      # pre-tax (401k + traditional IRA)
    roth: float                  # Roth IRA / Roth 401k
    taxable: float               # joint brokerage account
    taxable_cost_basis: float    # what they paid for the brokerage holdings
    cash: float                  # emergency fund, not invested
    # Yearly savings, in today's dollars
    contrib_401k: float
    contrib_roth: float
    contrib_taxable: float
    # Retirement goals, in today's dollars
    retirement_age: int          # age of the older spouse at retirement
    plan_to_age: int             # plan until the older spouse reaches this age
    retirement_spending: float   # yearly spending wanted in retirement
    social_security_age: int
    social_security_annual: float  # combined benefit at claiming age, today's dollars
    # Target allocation from Project 2 (tickers -> weights). Updated by hand
    # after running the portfolio builder.
    target_allocation: dict = field(default_factory=dict)

    @property
    def total_investable(self) -> float:
        return self.traditional_401k + self.roth + self.taxable

    @property
    def older_age(self) -> int:
        return max(p.age for p in self.people)

    @property
    def household_income(self) -> float:
        return sum(p.salary for p in self.people)


CARTERS = Household(
    family_name="Carter",
    city="Los Angeles, CA",
    filing_status="married_joint",
    people=[
        Person(name="Alex Carter", age=45, birth_year=1981, salary=185_000),
        Person(name="Jordan Carter", age=43, birth_year=1983, salary=95_000),
    ],
    traditional_401k=620_000,
    roth=140_000,
    taxable=480_000,
    taxable_cost_basis=310_000,
    cash=60_000,
    contrib_401k=47_000,
    contrib_roth=0,
    contrib_taxable=24_000,
    retirement_age=62,
    plan_to_age=95,
    retirement_spending=150_000,
    social_security_age=67,
    social_security_annual=58_000,
    target_allocation={
        "SPY": 0.42,   # US large-cap stocks
        "EFA": 0.15,   # developed international stocks
        "EEM": 0.05,   # emerging market stocks
        "VNQ": 0.04,   # US real estate (REITs)
        "AGG": 0.24,   # US investment-grade bonds
        "TLT": 0.05,   # long-term Treasuries
        "GLD": 0.05,   # gold
    },
)

# Plain-English names, used in charts and reports
ASSET_NAMES = {
    "SPY": "US Large Cap",
    "EFA": "Intl Developed",
    "EEM": "Emerging Markets",
    "VNQ": "US REITs",
    "AGG": "US Agg Bonds",
    "TLT": "Long Treasuries",
    "GLD": "Gold",
    "SHY": "Short Treasuries",
}

# Forward-looking capital market assumptions (yearly, nominal).
# Advisors use estimates like these instead of raw historical averages,
# because past averages are noisy and depend heavily on the period chosen.
# These are illustrative round numbers in the range big firms publish.
# Update them once a year.
CMA_EXPECTED_RETURN = {
    "SPY": 0.065, "EFA": 0.070, "EEM": 0.075, "VNQ": 0.060,
    "AGG": 0.045, "TLT": 0.045, "GLD": 0.040, "SHY": 0.038,
}
RISK_FREE_RATE = 0.038
INFLATION = 0.025
