# Build guide: running and owning these projects with Claude Code

The code is already written and tested. Your job is to get it running on your
Mac with real market data, understand every number well enough to defend it
in an interview, and publish it on GitHub. Claude Code does the typing; you
make the decisions.

Plan on about 6 to 8 hours total, spread over a few sessions. Do Part A once,
then one project per sitting.

---

## Part A: One-time setup (about 30 minutes)

### A1. Open Terminal
Press `Cmd + Space`, type **Terminal**, press Enter. Everything below gets
typed or pasted there.

### A2. Install Claude Code
Paste this and press Enter:
```bash
curl -fsSL https://claude.ai/install.sh | bash
```
It shows no progress while it downloads. When it finishes, **close Terminal and
open a new window**, then check it worked:
```bash
claude --version
```
You should see a version number. If it says `command not found`, open a new
Terminal window and try again. If it still fails, see
https://code.claude.com/docs/en/troubleshoot-install

### A3. The project folder
The folder is already in place on your Mac:
**Desktop → Life Admin → Internships → 2026-12-15 Rufus Moore - Wealth management projects**

The first setup (Python, packages, real prices, all six projects) runs when you
double-click **Run me - setup and run all.command** in that folder. Rerun it
any time you want fresh prices.

To open Claude Code in the folder, open Terminal, type `cd ` with a space,
drag the folder from Finder into the Terminal window, and press Enter.

### A4. Start Claude Code
```bash
claude
```
The first time, it asks you to log in. Use your Claude account. It may ask
whether you trust this folder: say yes.

Claude Code reads `CLAUDE.md` automatically, so it already knows you're new to
coding and what each project does.

### A5. Python setup
If you double-clicked the setup file, this is done. Otherwise paste this
prompt into Claude Code:

> Set up this project on my Mac. Check that Python 3.11 or newer is installed and
> help me install it if not. Create a virtual environment in .venv, install
> requirements.txt, then run `python -m pytest -q`. Explain each step in one
> sentence before you run it.

Claude Code will ask permission before running commands. Read what it wants to
run, then approve. All 14 tests should pass.

**What a virtual environment is:** a private folder of Python packages for this
project only, so nothing here interferes with anything else on your Mac. Each
new Terminal session, turn it on with `source .venv/bin/activate` (Claude Code
handles this for you inside a session).

### A6. Download real market data
> Run `python 06_backtester/run.py`. Confirm that it downloaded real prices
> from Yahoo Finance and did NOT print the SAMPLE DATA warning. Then show me
> the first and last few rows of the price file in data/.

The prices are now cached in `data/`, so the other projects run quickly.

**Important:** I built and tested this code on generated sample prices,
because my environment couldn't reach Yahoo Finance. Every result changes
once you run it on real data. Don't put any number on your resume until
you've run it yourself and seen no "SAMPLE DATA" warning.

---

## Part B: The projects, in order

For each project, use the same four-step loop:
1. **Run it** and look at every chart.
2. **Understand it**: have Claude Code walk you through the code.
3. **Make it yours**: change one thing that reflects your own judgment.
4. **Write it up** in the project README in your own words.

Step 3 matters most. An interviewer can tell the difference between someone
who downloaded a project and someone who made a decision in it.

### Project 1: Retirement Monte Carlo
**Run**
> Run project 1 and open both charts for me. Explain what the success rate and
> the fan chart mean in plain English.

**Understand**
> Walk me through monte_carlo.py line by line like I'm a finance student who
> doesn't code. Stop after each section and ask me a question to check I followed.

**Make it yours** (pick one)
> Add Social Security claiming age as a lever: compare claiming at 62, 67 and 70,
> and show the success rate for each.

> Add a "guardrails" withdrawal rule: cut spending 10% after a year where the
> portfolio falls more than 15%, and show how that changes the success rate.

**Interview check**
> Quiz me with five questions an interviewer at a private bank might ask about
> this project. Wait for my answer to each one and tell me how to improve it.

### Project 2: Risk profile and portfolio builder
**Run**
> Run project 2 with --ask so I can take the questionnaire myself. Then rerun it
> without --ask and compare my result with the Carters'.

**Understand**
> Explain the efficient frontier chart. Why does the optimizer use capital
> market assumptions for returns but historical data for volatility?

**Make it yours** (pick one)
> Change the capital market assumptions in common/household.py to match a
> major firm's latest published long-term return estimates. Search for the
> latest ones, show me the sources, and update the file.

> Add a cap so no single asset class (equity, fixed income, real assets) goes
> above 70%.

**Then:** copy the recommended weights from
`02_portfolio_builder/output/recommended_allocation.json` into
`target_allocation` in `common/household.py`, so projects 3 to 6 use them.
> Update target_allocation in common/household.py with the weights from
> project 2's recommended_allocation.json, rounded so they sum to exactly 1.

### Project 3: Client review dashboard
**Run**
> Run 03_client_dashboard/build_dataset.py and explain the difference between
> the time-weighted and money-weighted returns it printed, using the Carters'
> actual cash flows.

**Build**: follow `03_client_dashboard/POWERBI_STEPS.md` in Power BI Desktop.
Power BI runs only on Windows, so use a campus computer lab or a Windows PC.
On your Mac you can build the same pages in Tableau instead (you used it in
BUS 150).

**Make it yours**
> Add a "Quarterly review" one-page PDF to project 3: a Python script that
> writes the household's quarter return, benchmark, allocation vs target and
> cash flows, the way an advisor would hand it to a client.

### Project 4: Rebalancing and tax-loss harvesting
**Run**
> Run project 4. For each harvest candidate, explain why it qualifies and what
> the wash-sale flag means.

**Understand**
> Explain how pick_lots_to_sell chooses which lots to sell and why that order
> saves tax. Give me a worked example with two lots.

**Make it yours** (pick one)
> Add household-level rebalancing: when the brokerage is overweight bonds, move
> the bond exposure into the 401(k) instead of selling in the taxable account
> (asset location).

> Track the $3,000 yearly limit on deducting net capital losses against ordinary
> income, with a loss carryforward that rolls into future years.

### Project 5: Roth conversion analyzer
**Run**
> Run project 5 and explain why the best strategy wins. What would have to
> change for the 22% strategy to come out on top?

**Make it yours** (pick one)
> Replace the flat 85% Social Security assumption with the IRS provisional
> income formula, and add tests for it.

> Add Medicare IRMAA surcharges from age 65 and show how they change the best
> conversion amount.

> Add a sensitivity table: best strategy across heir tax rates of 0%, 24% and
> 37%, and state tax rates of 0% (Florida) and 9.3% (California).

### Project 6: Backtester
**Run**
> Run project 6. Explain the drawdown chart, and why 2022 hurt the 60/40
> portfolio so badly.

**Make it yours** (pick one)
> Add quarterly and yearly rebalancing options and compare them with monthly.

> Add a "Carters' real history" view: run their actual portfolio from 2021 with
> their monthly contributions, and show the dollar value instead of growth of
> $10,000.

---

## Part C: Put it on GitHub (about 30 minutes)

1. Create a free account at https://github.com if you don't have one. Use a
   professional username (for example `rufusmoore`).
2. In Claude Code:
> Help me publish this folder to GitHub as a public repo called
> wealth-management-analytics. Install the GitHub CLI if I need it, walk me
> through logging in, make sure .venv and data/ are not committed, show me
> the list of files before the first commit, then push.
3. Add the charts to the READMEs so the page looks good at a glance:
> In each project README, add the output charts as images under a
> "Results" heading, with a one-sentence takeaway under each one. Use the real
> numbers from my latest run. Then commit and push.
4. Pin the repo on your GitHub profile.

---

## Part D: Use it in recruiting

**Resume line (fill in your real numbers after running):**
> Built a Python wealth-planning toolkit for a model client household: Monte
> Carlo retirement simulator (10,000 paths), mean-variance portfolio builder,
> tax-lot rebalancing with wash-sale checks, Roth conversion analyzer using 2026
> tax law, and a Power BI client review dashboard (TWR vs. MWR, benchmark, drift)

**LinkedIn:** one post when Projects 1 and 3 are done, with the fan chart and a
dashboard screenshot. Another when all six are up, linking the repo.

**Networking calls:** when an advisor asks what you've been working on, show
the Roth conversion result. It's the project closest to what planners do every
day, and it usually starts a real conversation.

**Before every interview**
> Read the whole repo and give me a 60-second spoken summary of each project
> that I can practice out loud. Then ask me the three hardest follow-up
> questions for each one.

---

## When something breaks
Copy the full error from Terminal and paste it into Claude Code with:
> This error came up when I ran ___. Explain what went wrong in one sentence,
> then fix it and rerun the tests.

Things that commonly happen:
- **SAMPLE DATA warning on your Mac:** Yahoo Finance blocked or changed
  something. Ask Claude Code to update yfinance (`pip install -U yfinance`)
  and retry.
- **`claude: command not found`:** open a new Terminal window.
- **`No module named numpy`:** the virtual environment isn't on. Run
  `source .venv/bin/activate`.
