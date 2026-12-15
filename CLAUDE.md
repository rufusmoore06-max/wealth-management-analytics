# Notes for Claude Code

Claude Code reads this file at the start of every session in this folder.

## About this repo
Six wealth management projects built around one fictional client family, the
Carters (`common/household.py`). Owner: Rufus Moore, finance and business
analytics student at the University of Miami, aiming for private wealth
management. The repo is a portfolio for recruiting, so code has to stay
readable and every number has to be explainable in an interview.

## How to work with me
- I'm new to coding. Explain what you're about to do in plain English before
  running commands, and explain errors in one or two sentences.
- Run the tests (`python -m pytest -q`) after any change to the math.
- Keep comments in plain English and aimed at a finance reader.
- Never put real client names, account numbers or personal data in this repo.
- Before any git push, show me what will be committed.

## Layout
- `common/` shared household data, price loader (yfinance with a CSV cache), chart style
- `01_retirement_monte_carlo/` Monte Carlo retirement success simulator
- `02_portfolio_builder/` risk questionnaire + mean-variance optimizer
- `03_client_dashboard/` builds the data tables for the Power BI client dashboard
- `04_rebalancing_tax_loss_harvesting/` drift bands, tax-lot selection, wash-sale checks
- `05_roth_conversion/` year-by-year retirement tax projection with conversion strategies
- `06_backtester/` monthly backtests with drawdown, Sharpe and Sortino
- `tests/` checks against hand-calculated answers

## Commands
- Set up: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Run everything: `python run_all.py`
- Run one project: `python 01_retirement_monte_carlo/run.py`
- Fresh prices: delete `data/prices_*.csv` and rerun

## Things to keep correct
- Tax figures in `05_roth_conversion/tax_engine.py` are 2026 IRS values for
  married filing jointly. Update them each year.
- If a chart says "SAMPLE DATA", the price download failed. Real data must
  be used before any result goes on a resume or GitHub.
