# 5. Roth Conversion Analyzer

**Client question:** "Should we convert part of our 401(k) to Roth before RMDs start?"

## What it does
Projects the Carters' balances to retirement at 62, then runs a year-by-year
tax projection to 95 under five strategies: no conversions, or converting each
year up to the top of the 12%, 22%, 24% or 32% bracket.

Each year it takes required minimum distributions (from 75, since Alex was born
after 1959), sizes the conversion to fill the chosen bracket after other income,
and pays spending and taxes from taxable, then traditional, then Roth. Conversion
taxes come out of the taxable account.

## Outputs
- Lifetime taxes, total converted, peak RMD and after-tax legacy per strategy
- Year-by-year CSVs for every strategy
- `output/traditional_balance.png`, `output/tax_timing.png`,
  `output/strategy_comparison.png`

## What I'd tell the client
Converting in the low-income years between retirement and Social Security
shrinks future RMDs. Convert too much and you pay high rates now to avoid lower
rates later. The answer depends on the heirs' tax rate and the state, so the
model makes both inputs.

## Tax figures
2026 IRS values for married filing jointly: brackets, the $32,200 standard
deduction, and the 0%/15%/20% capital gains thresholds. The model works in
today's dollars because brackets are indexed to inflation. Left out: the exact
Social Security taxation formula (85% assumed), Medicare IRMAA surcharges and
the NIIT.

## Results

![Strategy comparison](output/strategy_comparison.png)

| Strategy | Lifetime tax | Converted | After-tax legacy vs. no conversions |
|---|---|---|---|
| No conversions | $669K | $0 | baseline |
| Fill 12% bracket | $664K | $949K | +$108K |
| Fill 22% bracket | $661K | $1.69M | -$53K |
| Fill 24% bracket | $680K | $1.99M | -$173K |
| Fill 32% bracket | $723K | $2.03M | -$292K |

![Tax timing](output/tax_timing.png)

Modest conversions up to the top of the 12% bracket win. They shrink the RMDs that would otherwise push the Carters into higher brackets after 75. Converting more means paying 22% or more plus state tax now to avoid rates that turn out no higher later.
