# Project guide: how to view, update and understand each project

This guide covers all six projects. For each one it explains what it answers,
where to look at the results, how to change and rerun it, and how to read the
output well enough to explain it in an interview.

All six projects use one invented client family, the Carters. Their details live
in a single file, `common/household.py`. Change a number there and every project
picks it up the next time it runs.

---

## Part 1: Things that work the same for every project

### Where everything is
Desktop → Life Admin → Internships → **2026-12-15 Rufus Moore - Wealth management projects**

| Folder or file | What it is |
|---|---|
| `01_...` to `06_...` | One folder per project. Each has the code, a README and an `output` folder |
| `output/` (inside each project) | The results: charts (.png) and tables (.csv, .xlsx, .json) |
| `common/household.py` | The Carters' ages, balances, savings, spending and target portfolio |
| `common/data.py` | Downloads market prices from Yahoo Finance and saves them in `data/` |
| `common/charts.py` | Shared chart colors and style |
| `tests/` | Checks that the math matches answers worked out by hand |
| `Run me - setup and run all.command` | Double-click to refresh prices and rerun everything |
| `setup_log.txt` | Everything the last run printed |

### How to view results
- **On your Mac:** open a project's `output` folder in Finder. Select a chart and
  press the **space bar** for a quick preview. Double-click a `.csv` or `.xlsx` to
  open it in Excel.
- **On GitHub:** go to github.com/rufusmoore06-max/wealth-management-analytics and
  click a project folder. Its README shows the charts and a short summary.
- **The printed numbers:** open `setup_log.txt`. It has every number each project
  printed on its last run.

### How to rerun everything
Double-click **Run me - setup and run all.command**. A Terminal window opens,
downloads fresh prices, runs all six projects, then runs the tests. The last line
says `STATUS: DONE` if everything worked. It takes about a minute.

If it says `DONE_BUT_SAMPLE_DATA`, the price download failed and the results
aren't real. Run it again later.

### How to run just one project
In Terminal:
```bash
cd ~/Desktop/"Life Admin"/Internships/"2026-12-15 Rufus Moore - Wealth management projects"
source .venv/bin/activate
python 01_retirement_monte_carlo/run.py
```
Swap the last line for the project you want:
```bash
python 02_portfolio_builder/run.py
python 03_client_dashboard/build_dataset.py
python 04_rebalancing_tax_loss_harvesting/run.py
python 05_roth_conversion/run.py
python 06_backtester/run.py
```
To check the math after any change: `python -m pytest -q`. It should say `14 passed`.

### How to change a number
1. Open the file in **TextEdit**: right-click it in Finder → **Open With → TextEdit**.
   Or open it in any code editor if you install one (VS Code is free).
2. Change the number. Keep the format: no commas inside numbers, so `150_000` or
   `150000`, never `150,000`.
3. Save, then rerun (double-click the Run me file).

The numbers most worth playing with are in `common/household.py`:

| Line | What it controls |
|---|---|
| `retirement_age=62` | When Alex retires |
| `retirement_spending=150_000` | Yearly spending in retirement, today's dollars |
| `contrib_401k=47_000`, `contrib_taxable=24_000` | How much they save each year |
| `social_security_age=67`, `social_security_annual=58_000` | When they claim and how much |
| `traditional_401k`, `roth`, `taxable` | Today's account balances |
| `target_allocation` | The portfolio Projects 3, 4 and 5 use |
| `CMA_EXPECTED_RETURN` | Expected yearly return for each fund (Projects 2 and 5) |

### How to put changes on GitHub
1. Open **GitHub Desktop**. Your changed files show on the left.
2. Type a short summary in the box at the bottom left, for example `Retire at 65 instead of 62`.
3. Click **Commit to main**, then **Push origin** at the top.

---

## Part 2: The projects

### Project 1: Retirement Monte Carlo

**The client question:** "Will we have enough to retire at 62 and spend $150K a year?"

**What it does:** It plays out 10,000 possible futures for the Carters' money. In
each future, every year gets a random stock return, bond return and inflation
rate. The Carters save until 62, then spend, with Social Security covering part
of it from 67. A future counts as a success if the money lasts to age 95.

**Where to look**
- `output/fan_chart.png`: the range of outcomes by age
- `output/spending_sensitivity.png`: the success rate at each spending level
- The printed results, in `setup_log.txt` under "Project 1"

**How to read the fan chart**
- The dark line is the **median**: half of the futures end above it, half below.
- The darker band holds the middle 50% of futures; the lighter band holds 90%.
- The line climbs while they save, peaks at retirement, then falls as they spend.
- Where the bottom of the light band hits $0, the unluckiest futures have run out.

**The current results**
- 64% chance of success. Most planners aim for 80 to 90%, so this plan needs work.
- Median portfolio at 62: about $3.15M in today's dollars.
- Spending about $112K a year raises the odds to 90%.
- If returns come in lower than expected, success falls to 37%.

**Things to try**
- Change `retirement_age` to 65 and rerun. Working longer is usually the strongest lever.
- Change `retirement_spending` to 130_000.
- In `monte_carlo.py`, the `MarketAssumptions` section holds expected returns,
  volatility and fees. Raise the fee from 0.0075 to 0.01 to see what an extra
  quarter point of fees costs.

**Key terms**
- **Monte Carlo simulation:** running a model thousands of times with random inputs to see the range of outcomes, not one guess.
- **Volatility:** how much returns swing from year to year (standard deviation).
- **Today's dollars:** values adjusted for inflation, so $1M at 80 means what $1M buys now.

**How to explain it in an interview:** "Instead of assuming a 7% return every year,
I simulated 10,000 random market paths. The Carters' plan works in 64% of them.
That told me to look at the levers: spending, retirement age and savings. At $112K
of spending, the success rate gets to 90%."

**Limits:** Taxes aren't included, so treat spending as before tax. Each year's
returns are independent, so it can understate long bear markets.

---

### Project 2: Risk profile and portfolio builder

**The client question:** "How should our money be invested?"

**What it does**
1. **Questionnaire:** eight questions. Four measure risk **tolerance** (how much
   risk the client is willing to take) and four measure risk **capacity** (how much
   they can afford to take, based on time horizon, income stability, emergency fund
   and how much of their wealth is in the portfolio).
2. **Profile:** the lower of the two scores picks one of five profiles, from
   Conservative to Aggressive. Each profile has a volatility limit.
3. **Optimizer:** it searches every mix of seven funds and picks the one with the
   highest expected return that stays inside the volatility limit.

**Where to look**
- `output/efficient_frontier.png`: every best-possible portfolio, by risk and return
- `output/allocation.png`: the recommended mix as a donut chart
- `output/recommended_allocation.json`: the exact weights (Project 6 backtests these)

**How to read the efficient frontier**
- The x-axis is risk (volatility) and the y-axis is expected return.
- Each dot on the curve is the best return you can get for that much risk. Anything
  below the curve is a worse deal.
- The grey dots are the individual funds. Most sit below the curve, which shows why
  mixing funds beats holding any one of them.
- The gold star is the portfolio with the best return per unit of risk (max Sharpe).
  The red diamond is the Carters' portfolio.

**The current results**
- Tolerance score 56, capacity 62, so tolerance decides: **Moderate**, with a 10% volatility limit.
- Mix: 34% US bonds, 24% international developed, 21% US large cap, 13% emerging
  markets, 8% long Treasuries.
- Expected return 5.9%, volatility 10.0%.

**Why it leans international:** the expected returns in `common/household.py`
assume international and emerging markets will beat US stocks over the next
decade. The optimizer follows those assumptions. Project 6 shows this would have
hurt over the last 20 years, which makes a good interview discussion.

**Things to try**
- Take the questionnaire yourself:
  `python 02_portfolio_builder/run.py --ask`
- Change the expected returns in `CMA_EXPECTED_RETURN` (for example, raise SPY to
  0.075) and watch the mix shift toward US stocks.
- Change `max_weight=0.45` in `optimizer.py` to 0.30 to force more diversification.

**Key terms**
- **Mean-variance optimization:** Harry Markowitz's method for finding the best
  return for a given level of risk, using expected returns and how assets move together.
- **Sharpe ratio:** return above the risk-free rate, divided by volatility. Higher is better.
- **Capital market assumptions:** forward-looking return estimates that firms like
  Vanguard and J.P. Morgan publish each year.
- **Suitability:** the rule that a recommendation has to fit the client's situation,
  not just their stated wishes.

**How to explain it in an interview:** "I scored tolerance and capacity separately
and used the lower one, which is how suitability works in practice. Then I ran a
mean-variance optimization with forward-looking return assumptions, because
historical averages depend heavily on the start date."

---

### Project 3: Client review dashboard

**The client question:** "How are we doing?"

**What it does:** It rebuilds the Carters' three accounts (Alex's 401(k), Jordan's
Roth IRA and a joint brokerage account) month by month since January 2021, using
real fund prices, monthly deposits, a yearly rebalance and a $40K withdrawal in June
2024. It then calculates the returns an advisor shows in a quarterly review, and
saves the data in the shape Power BI needs.

**Where to look**
- `output/carter_dashboard_data.xlsx`: all five tables in one Excel file
- `output/fact_performance.csv`: the monthly return history
- `POWERBI_STEPS.md`: how to build the dashboard

**The five tables**
| Table | What's in it |
|---|---|
| `dim_account` | The 3 accounts and their tax treatment |
| `dim_security` | The 7 funds, asset class and target weight |
| `fact_holdings` | Shares, price and value for each fund in each account, every month |
| `fact_cashflows` | Every deposit and withdrawal |
| `fact_performance` | Household return each month, running total, benchmark |

"Dim" tables describe things and "fact" tables hold numbers that change over time.
This setup is called a star schema, and it's the standard layout for Power BI.

**The two kinds of return (the core idea of this project)**
- **Time-weighted return (TWR)** removes the effect of deposits and withdrawals.
  It measures how the investments did, so it's the number you compare with a
  benchmark and use to judge an advisor.
- **Money-weighted return (MWR, also called IRR)** includes when the client added or
  took out money. It's what the client actually earned.

**The current results**
- Value grew from $865K to $1.91M, including $409K of deposits.
- TWR: 8.10% a year. Benchmark (45% US stocks, 15% international, 40% bonds): 7.53% a year.
- MWR: 8.38% a year. It's higher than TWR because the Carters kept adding money
  while markets rose.

**How to build the dashboard:** follow `POWERBI_STEPS.md`. Power BI only runs on
Windows, so use a campus lab PC. On your Mac, Tableau can build the same pages.

**Things to try**
- Change `ONE_OFF_WITHDRAWALS` in `build_dataset.py` (for example, a $100K
  withdrawal in 2022) and see how TWR barely moves while MWR changes more.
- Change the `BENCHMARK` weights.

**How to explain it in an interview:** "I built the data model behind a client
review dashboard. The key distinction is time-weighted versus money-weighted
return: one judges the investment decisions, the other shows what the client
experienced. The Carters beat their benchmark by about half a point a year."

---

### Project 4: Rebalancing and tax-loss harvesting

**The client questions:** "Are we still on target?" and "Can we cut our tax bill?"

**What it does:** It looks at every individual purchase (tax lot) in the Carters'
brokerage account. Each lot's cost is the real price on the day it was bought.
Then it does two jobs.

**Job 1: tax-loss harvesting**
- It finds lots that are down at least $1,000 and 5%.
- Selling them creates a loss that offsets gains elsewhere, which lowers taxes.
- To stay invested, the client buys a similar fund (TLT → VGLT, for example).
- **Wash-sale rule:** if the same fund was bought in the 30 days before or after the
  sale, in any of the household's accounts, the IRS disallows the loss. The code
  checks for this.

**Job 2: rebalancing**
- Funds drift from their targets as markets move. A fund needs rebalancing when it's
  more than 5 points away, or 25% away in relative terms (a 4% target drifting to 5%+).
- When selling, it picks the lots that create the least tax: losses first, then
  long-term lots with the highest cost, then short-term lots.

**Where to look**
- `output/drift.png`: current vs. target for each fund
- `output/lots.png`: gain or loss on every lot (red = harvest opportunity)
- `output/harvest_candidates.csv`, `output/rebalance_trades.csv`, `output/tax_lots.csv`

**The current results**
- Account value $545K, with $166K of unrealized gains.
- US large cap has drifted to 51% (target 42%), and bonds have dropped to 16% (target 24%).
- Two TLT lots bought in 2020 and 2021 hold $12K of losses, worth about $3,400 in tax savings.
- The rebalance realizes about $8K of long-term gains, for roughly $2,200 of tax,
  and buys VGLT instead of TLT so the harvested loss still counts.

**Things to try**
- In `run.py`, edit the `PURCHASES` list to add your own lots (fund, date, dollar amount).
- In `tax_tools.py`, the `TaxRates` section sets the Carters' tax rates. Switch the
  9.3% California rate to 0 to see what living in Florida would change.

**Key terms**
- **Tax lot:** one purchase of a fund, with its own date and price.
- **Short-term vs. long-term:** held one year or less is taxed like salary; held
  more than a year gets lower rates.
- **Unrealized gain:** a profit on paper that isn't taxed until you sell.
- **Drift bands:** the tolerance before a rebalance is triggered.

**How to explain it in an interview:** "Rebalancing in a taxable account isn't free,
so I picked lots to minimize the tax and coordinated it with harvesting. One catch
the code handles: if you harvest a loss on TLT and the rebalance then buys TLT, the
wash-sale rule cancels the loss, so it buys a similar fund instead."

---

### Project 5: Roth conversion analyzer

**The client question:** "Should we move money from our 401(k) to a Roth before
required withdrawals start?"

**The background:** money in a traditional 401(k) has never been taxed. At 75,
the IRS forces yearly withdrawals called **required minimum distributions
(RMDs)**, all taxed as income. A **Roth conversion** moves money to a Roth IRA
now. You pay tax on the amount converted, but it then grows tax-free with no
RMDs. The years between retiring and RMDs, when income is low, are the usual window.

**What it does:** It projects the Carters' balances to retirement at 62, then runs
year by year to 95 under five strategies: no conversions, or converting each year
up to the top of the 12%, 22%, 24% or 32% bracket. Each year it works out RMDs,
the conversion, withdrawals for spending, and federal and state tax, using 2026 IRS
brackets.

**Where to look**
- `output/strategy_comparison.png` and `.csv`: lifetime tax and what's left for heirs, by strategy
- `output/tax_timing.png`: tax paid each year, no conversions vs. the best strategy
- `output/traditional_balance.png`: how fast each strategy drains the 401(k)
- `output/projection_*.csv`: the full year-by-year numbers for each strategy. Open
  these in Excel to follow the math line by line.

**How to read tax_timing.png:** with no conversions, taxes are low in the early
retirement years and jump at 75 when RMDs begin. With conversions, the Carters pay
more early on purpose, so the later jump is smaller.

**The current results**
| Strategy | Lifetime tax | After-tax legacy vs. no conversions |
|---|---|---|
| No conversions | $669K | baseline |
| Fill 12% bracket | $664K | +$108K |
| Fill 22% bracket | $661K | -$53K |
| Fill 24% bracket | $680K | -$173K |
| Fill 32% bracket | $723K | -$292K |

Small conversions win. Big ones mean paying 22% or more, plus state tax, today to
avoid rates that turn out no higher later.

**After-tax legacy** is what heirs would keep: taxable account + Roth + the
traditional account after an assumed 32% heir tax rate.

**Things to try**
- In `roth_analyzer.py`, change `heir_tax_rate` (for example, to 0.37 for high-earning
  children). Conversions look better the higher the heirs' rate.
- Change `state_rate` to 0 (Florida) and rerun.
- Each January, update the brackets in `tax_engine.py` from the new IRS figures.

**How to explain it in an interview:** "I built a year-by-year tax projection using
2026 brackets and RMD rules. For the Carters, converting up to the top of the 12%
bracket between 62 and 74 leaves heirs about $108K more. Converting more backfires,
because they'd pay higher rates now than they'd face later."

**Limits:** Social Security is assumed to be 85% taxable. Medicare surcharges
(IRMAA) and the 3.8% investment income tax aren't included.

---

### Project 6: Backtester

**The client question:** "How would this portfolio have held up in a crash?"

**What it does:** It tests four portfolios month by month from February 2005 to
November 2026, using real prices, with a small trading cost:
- **All equity:** 100% S&P 500 (SPY)
- **60/40:** 60% stocks, 40% bonds, the classic balanced portfolio
- **Risk parity:** stocks, long Treasuries, bonds and gold, each sized so it adds
  about the same risk. Less volatile assets get bigger weights. It only uses past
  data at each point, so it never sees the future.
- **Carter model:** the portfolio from Project 2

**Where to look**
- `output/growth.png`: growth of $10,000 (log scale, shaded crash periods)
- `output/drawdowns.png`: how far each portfolio fell below its previous high
- `output/risk_return.png`: return vs. risk for the four portfolios
- `output/backtest_summary.csv`: every metric

**How to read the charts**
- **Log scale:** each gridline is a multiple (×2, ×10), so equal slopes mean equal
  percentage growth.
- **Drawdown:** 0% means at a new high. -50% means it's half of its peak value.

**The current results**
| Portfolio | Yearly return | Volatility | Sharpe | Worst drop | 2022 |
|---|---|---|---|---|---|
| All equity | 10.7% | 14.8% | 0.62 | -50.8% | -18.2% |
| 60/40 | 7.8% | 9.5% | 0.63 | -32.3% | -15.8% |
| Risk parity | 5.9% | 6.4% | 0.70 | -19.6% | -15.7% |
| Carter model | 6.2% | 10.0% | 0.46 | -34.6% | -16.6% |

**What it shows**
- Stocks earned the most but halved in 2008.
- Risk parity earned less but had the best return per unit of risk, and barely moved in 2008.
- The Carter model lagged a plain 60/40 because US stocks beat international markets
  over these 20 years, the opposite of what Project 2's assumptions expect next.
- In 2022 every portfolio fell, because stocks and bonds dropped together when rates rose.

**Things to try**
- In `run.py`, add a portfolio to `strategies`, for example
  `"80/20": bt.fixed({"SPY": 0.8, "AGG": 0.2}),`
- Change `cost_bps=5.0` in `backtest.py` to see how trading costs eat returns.

**Key terms**
- **CAGR:** compound annual growth rate, the steady yearly return that gets you to the same end value.
- **Sortino ratio:** like Sharpe, but only counts downside swings.
- **Max drawdown:** the biggest drop from a peak to a low.
- **Recovery:** months from the low back to the old high.

**How to explain it in an interview:** "I backtested four portfolios through 2008,
COVID and 2022. Risk parity had the best risk-adjusted return. My client's
optimized portfolio lagged a simple 60/40 because it tilted international, and that
led to a useful question: how much should we trust forward-looking assumptions over history?"

**Limits:** the fund data only starts in the mid-2000s, so it misses the 1970s
inflation and the 2000-02 crash. Past results don't predict future ones.

---

## Part 3: If something breaks
- **The Run me file says `FAILED`:** open `setup_log.txt`, scroll to the error, and
  send it to Claude.
- **`No module named ...`:** you skipped `source .venv/bin/activate`. Run it and try again.
- **A number change caused an error:** check for a missing comma between items, a
  comma inside a number, or a deleted bracket. In GitHub Desktop, right-click the
  changed file → **Discard changes** to undo it.
- **Tests fail after a change:** the change altered the math. That's fine if you
  meant it to. If not, discard the change.
