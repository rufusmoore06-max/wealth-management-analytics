# 1. Retirement Monte Carlo Simulator

**Client question:** "Will we have enough to retire at 62 and spend $150K a year?"

## What it does
Simulates 10,000 possible futures for the Carters' portfolio. Each year draws a
random stock return, bond return and inflation rate (stocks and bonds are
correlated). The Carters save $71K a year until 62, then withdraw spending,
reduced by Social Security from 67. A path succeeds if the money lasts to 95.

## Outputs
- Probability of success, plus percentile outcomes at retirement and at 95
- The highest spending that keeps a 90% success rate (binary search)
- A stress test with lower expected returns
- `output/fan_chart.png`: range of outcomes by age
- `output/spending_sensitivity.png`: success rate at each spending level

## Method
- Lognormal yearly returns, so a year can't lose more than 100%
- Glide path: 70% stocks while working, 55% in retirement
- 0.75% yearly fees
- Everything reported in today's dollars

## What I'd tell the client
The plan as written works in most futures but not enough of them. Three
levers move the odds: spend less, retire later, or save more now. The
sensitivity chart shows how much each $10K of spending costs in success rate.

## Limits
Taxes aren't modeled here (Project 5 handles them), so treat spending as
pre-tax. Returns are independent from year to year, which understates
long bear markets.

## Results

![Fan chart](output/fan_chart.png)

The plan as written succeeds in 64% of 10,000 simulated futures. The median path reaches $3.15M (today's dollars) at 62, but in the failing paths the money runs out around 84.

![Spending sensitivity](output/spending_sensitivity.png)

Cutting retirement spending to about $112K a year raises the success rate to 90%. If returns come in lower (stocks 5%, bonds 3.5%), the original plan drops to 37%.
