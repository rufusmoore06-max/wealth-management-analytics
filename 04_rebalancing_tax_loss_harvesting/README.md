# 4. Rebalancing and Tax-Loss Harvesting

**Client question:** "Are we still on target, and can we cut our tax bill?"

## What it does
Works on the Carters' joint brokerage account, lot by lot. Each lot's cost is
the real closing price on the day it was bought.

**Tax-loss harvesting**
- Flags lots with a loss of at least $1,000 and 5%
- Estimates the tax value at the Carters' short- and long-term rates
  (federal + 3.8% NIIT + California)
- Checks the wash-sale rule: a purchase of the same fund in any household
  account in the last 30 days blocks the loss
- Suggests a similar replacement fund so the client stays invested

**Rebalancing**
- Drift bands: rebalance a fund if it's more than 5 points or 25% (relative)
  away from target
- Picks the lots that create the least tax: losses first, then long-term lots
  with the highest cost, then short-term
- Skips loss lots on funds with wash-sale risk
- Reports realized short- and long-term gains and the estimated tax

## Outputs
`output/harvest_candidates.csv`, `output/rebalance_trades.csv`,
`output/tax_lots.csv`, `output/drift.png`, `output/lots.png`

## Limits
Whether two funds are "substantially identical" is a judgment call that each
firm decides for itself. The $3,000 yearly limit on deducting net losses
against ordinary income is noted but not tracked across years.

## Results

![Allocation drift](output/drift.png)

US large cap has drifted to 51% against a 42% target, and bonds have fallen to 16% against 24%. Both are outside the bands, so the account needs a rebalance.

![Tax lots](output/lots.png)

Two long-term Treasury lots (TLT) hold $12K of losses, worth about $3,400 in tax savings if harvested. The rebalance sells the least-taxed lots first, realizing about $8K of long-term gains for roughly $2,200 in tax, and buys VGLT instead of TLT so the harvested loss isn't cancelled by the wash-sale rule.
