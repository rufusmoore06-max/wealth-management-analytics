# Power BI steps: Carter quarterly review dashboard

Time: about 2 to 3 hours. You've built Power BI reports before, so this sticks
to what's specific to wealth reporting.

## 1. Load the data
1. Run `python 03_client_dashboard/build_dataset.py`.
2. In Power BI Desktop: **Get data → Excel workbook** →
   `03_client_dashboard/output/carter_dashboard_data.xlsx`. Tick all five sheets → **Transform Data**.
3. In Power Query, check the types: `date` columns = Date; `market_value`,
   `amount`, `price`, `shares` = Decimal; all `*_return`, `cumulative_*` and
   `target_weight` columns = Decimal (format them as % later). **Close & Apply**.

## 2. Model view (relationships)
- `dim_account[account_id]` 1 → * `fact_holdings[account_id]`
- `dim_account[account_id]` 1 → * `fact_cashflows[account_id]`
- `dim_security[ticker]` 1 → * `fact_holdings[ticker]`

Optional but good practice: add a date table (**Modeling → New table**):
```DAX
Calendar = CALENDAR(DATE(2021,1,1), DATE(2026,12,31))
```
Mark it as a date table and relate `Calendar[Date]` to the `date` column in
`fact_holdings`, `fact_cashflows` and `fact_performance`.

## 3. Measures
Create a blank table named `_Measures` to hold these.

```DAX
Market Value =
VAR LastDate = MAX ( fact_holdings[date] )
RETURN CALCULATE ( SUM ( fact_holdings[market_value] ), fact_holdings[date] = LastDate )

Net Contributions = SUM ( fact_cashflows[amount] )

Allocation % =
DIVIDE ( [Market Value], CALCULATE ( [Market Value], ALL ( dim_security ) ) )

Target % = SUM ( dim_security[target_weight] )

Drift = [Allocation %] - [Target %]

Cumulative TWR =
VAR EndDate = MAX ( fact_performance[date] )
RETURN
    PRODUCTX (
        FILTER ( ALLSELECTED ( fact_performance ), fact_performance[date] <= EndDate ),
        1 + fact_performance[monthly_return]
    ) - 1

Cumulative Benchmark =
VAR EndDate = MAX ( fact_performance[date] )
RETURN
    PRODUCTX (
        FILTER ( ALLSELECTED ( fact_performance ), fact_performance[date] <= EndDate ),
        1 + fact_performance[benchmark_return]
    ) - 1

Excess Return = [Cumulative TWR] - [Cumulative Benchmark]

YTD TWR =
VAR EndDate = MAX ( fact_performance[date] )
RETURN
    PRODUCTX (
        FILTER ( ALL ( fact_performance ),
            YEAR ( fact_performance[date] ) = YEAR ( EndDate )
                && fact_performance[date] <= EndDate ),
        1 + fact_performance[monthly_return]
    ) - 1

Annualized TWR =
VAR Months = COUNTROWS ( ALLSELECTED ( fact_performance ) ) - 1
RETURN ( 1 + [Cumulative TWR] ) ^ DIVIDE ( 12, Months ) - 1
```

Money-weighted return: use the figure the Python script prints as a card, or
compute it in DAX with `XIRR` over a table that combines the starting value,
each cash flow (sign flipped) and the ending value. Building that table is a
good stretch goal, and Claude Code can write it with you.

Formatting: the % measures as Percentage with 1 decimal; Market Value as
Currency with 0 decimals.

## 4. Pages
**Page 1: Overview** (what a client sees first)
- Cards: Market Value, YTD TWR, Annualized TWR, Excess Return, Net Contributions
- Line chart: `fact_performance[date]` on the axis, Cumulative TWR and
  Cumulative Benchmark as values
- Date slicer (between) so you can show "last quarter" or "since inception"

**Page 2: Allocation**
- Donut: Market Value by `dim_security[asset_class]`
- Clustered bar: Allocation % and Target % by `dim_security[security_name]`
- Table: security name, Allocation %, Target %, Drift. Conditional formatting
  on Drift: red past ±5 points, amber past ±2.5

**Page 3: Accounts**
- Matrix: rows `dim_account[account_name]`, columns `dim_security[asset_class]`,
  values Market Value
- Stacked area: `fact_holdings[market_value]` by date, legend `dim_account[tax_treatment]`
  (shows the taxable / tax-deferred / tax-free mix, which matters for Project 5)

**Page 4: Cash flows**
- Column chart: `fact_cashflows[amount]` by month, legend `flow_type`
- Table of withdrawals with the `note` column

## 5. Polish
- One theme: navy #1F3A5F, teal #2A9D8F, gold #E9C46A, coral #E76F51
- Title bar on each page: "Carter Household | Quarterly Review | as of [date]"
- Footer text: "Fictional client. For illustration only."
- Export screenshots of each page into `03_client_dashboard/screenshots/` for
  the GitHub README

## Interview talking points
- Why TWR for judging the portfolio and MWR for the client's experience
- Why the benchmark is a blend and not just the S&P 500
- How drift bands decide when to rebalance (Project 4)
- This is the same Power BI and DAX work you did for Wastequip leadership,
  pointed at a client review
