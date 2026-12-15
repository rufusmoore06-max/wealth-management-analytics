# 2. Risk Profile and Portfolio Builder

**Client question:** "How should our money be invested?"

## What it does
1. **Questionnaire.** Eight questions score risk *tolerance* (how much risk the
   client is willing to take) and risk *capacity* (how much they can afford to
   take). The final score is the lower of the two, which is the usual
   suitability standard.
2. **Profile.** The score maps to one of five models, Conservative through
   Aggressive, each with a volatility target and a minimum stock share.
3. **Optimization.** Mean-variance optimization across seven ETFs finds the
   highest expected return that stays within the profile's risk target.
   Long-only, max 45% in any fund.

Run `python 02_portfolio_builder/run.py --ask` to take the questionnaire yourself.

## Outputs
- Recommended weights, expected return, volatility and Sharpe ratio
- `output/recommended_allocation.json` (Project 6 backtests this portfolio)
- `output/efficient_frontier.png` and `output/allocation.png`

## Why forward-looking returns
Historical average returns swing wildly depending on the start date, and an
optimizer leans hard into whatever looked best recently. So expected returns
come from capital market assumptions (the kind big firms publish each year),
while volatility and correlation come from history, where they're more stable.
