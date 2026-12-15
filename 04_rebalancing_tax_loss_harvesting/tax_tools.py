"""
Tax-aware rebalancing and tax-loss harvesting for a taxable account.

Key rules built in:
  * Short-term gains (held 1 year or less) are taxed as ordinary income;
    long-term gains get lower rates.
  * Wash-sale rule: a loss is disallowed if the same or a "substantially
    identical" security is bought within 30 days before or after the sale,
    in ANY of the household's accounts (IRAs included).
  * Lot selection: when selling, pick the lots that create the least tax
    (losses first, then the highest cost basis, long-term before short-term).
"""
from __future__ import annotations
from dataclasses import dataclass

import pandas as pd

# Harvest partner for each fund: similar exposure, different index, so a
# swap keeps the client invested. Whether two funds count as "substantially
# identical" is a judgment call; firms set their own lists.
REPLACEMENTS = {
    "SPY": "VOO (different issuer) or SCHX (different index)",
    "EFA": "IEFA (broader index) or SCHF",
    "EEM": "IEMG (broader index) or SCHE",
    "VNQ": "SCHH or USRT",
    "AGG": "BND or SCHZ",
    "TLT": "VGLT or SPTL",
    "GLD": "GLDM or SGOL",
}


@dataclass
class TaxRates:
    # The Carters: ~$280K income, married filing jointly, California.
    # Federal 24% bracket + 3.8% net investment income tax + 9.3% CA.
    short_term: float = 0.24 + 0.038 + 0.093
    # Federal 15% long-term rate + 3.8% NIIT + 9.3% CA (CA has no LTCG break)
    long_term: float = 0.15 + 0.038 + 0.093


def add_market_values(lots: pd.DataFrame, prices: pd.Series, today: pd.Timestamp) -> pd.DataFrame:
    df = lots.copy()
    df["price"] = df.ticker.map(prices)
    df["market_value"] = df.shares * df.price
    df["cost"] = df.shares * df.cost_per_share
    df["unrealized"] = df.market_value - df.cost
    df["days_held"] = (today - pd.to_datetime(df.purchase_date)).dt.days
    df["term"] = df.days_held.apply(lambda d: "Long" if d > 365 else "Short")
    return df


def wash_sale_blocked(ticker: str, purchases: pd.DataFrame, today: pd.Timestamp) -> bool:
    """True if the ticker was bought in any household account in the last 30 days."""
    recent = purchases[(purchases.ticker == ticker) &
                       (pd.to_datetime(purchases.date) >= today - pd.Timedelta(days=30))]
    return not recent.empty


def harvest_candidates(lots: pd.DataFrame, purchases: pd.DataFrame, today: pd.Timestamp,
                       rates: TaxRates = TaxRates(), min_loss: float = 1_000,
                       min_loss_pct: float = 0.05) -> pd.DataFrame:
    loss = lots[(lots.unrealized <= -min_loss) & (lots.unrealized / lots.cost <= -min_loss_pct)].copy()
    if loss.empty:
        return loss
    loss["wash_sale_risk"] = loss.ticker.apply(lambda t: wash_sale_blocked(t, purchases, today))
    loss["est_tax_value"] = -loss.unrealized * loss.term.map(
        {"Short": rates.short_term, "Long": rates.long_term})
    loss["replacement"] = loss.ticker.map(REPLACEMENTS)
    loss["do_not_rebuy_until"] = (today + pd.Timedelta(days=31)).date()
    return loss.sort_values("est_tax_value", ascending=False)


def drift_report(lots: pd.DataFrame, target: dict, cash: float = 0.0,
                 abs_band: float = 0.05, rel_band: float = 0.25) -> pd.DataFrame:
    mv = lots.groupby("ticker").market_value.sum().reindex(target.keys(), fill_value=0)
    total = mv.sum() + cash
    rep = pd.DataFrame({"market_value": mv, "current": mv / total,
                        "target": pd.Series(target)})
    rep["drift"] = rep.current - rep.target
    rep["rel_drift"] = rep.drift / rep.target
    rep["breach"] = (rep.drift.abs() > abs_band) | (rep.rel_drift.abs() > rel_band)
    rep["trade_value"] = rep.target * total - rep.market_value
    return rep


def pick_lots_to_sell(lots: pd.DataFrame, ticker: str, dollars: float,
                      wash_sale_risk: bool = False) -> list[dict]:
    """Choose lots for a sale, least tax first:
    1) losses (biggest loss per share first), 2) long-term gains with the
    highest cost basis, 3) short-term gains with the highest cost basis.
    If the ticker was bought in the last 30 days, a loss would be
    disallowed, so loss lots go last instead of first."""
    lt = lots[lots.ticker == ticker].copy()
    lt["gain_per_share"] = lt.price - lt.cost_per_share
    lt["bucket"] = 2
    lt.loc[lt.gain_per_share < 0, "bucket"] = 3 if wash_sale_risk else 0
    lt.loc[(lt.gain_per_share >= 0) & (lt.term == "Long"), "bucket"] = 1
    lt = lt.sort_values(["bucket", "gain_per_share"])
    sales, left = [], dollars
    for _, lot in lt.iterrows():
        if left <= 0.01:
            break
        sell_value = min(left, lot.market_value)
        sh = sell_value / lot.price
        sales.append({"lot_id": lot.lot_id, "ticker": ticker, "shares": sh, "proceeds": sell_value,
                      "gain": sh * lot.gain_per_share, "term": lot.term})
        left -= sell_value
    return sales


def rebalance_trades(lots: pd.DataFrame, target: dict, cash: float = 0.0,
                     rates: TaxRates = TaxRates(), blocked: set = frozenset(), **band_kwargs):
    """`blocked`: tickers bought in the last 30 days (wash-sale risk)."""
    rep = drift_report(lots, target, cash, **band_kwargs)
    if not rep.breach.any():
        return rep, pd.DataFrame(), {"st_gain": 0, "lt_gain": 0, "est_tax": 0}
    sells = []
    for t, row in rep[rep.trade_value < 0].iterrows():
        sells += pick_lots_to_sell(lots, t, -row.trade_value, wash_sale_risk=t in blocked)
    sells = pd.DataFrame(sells)
    buys = pd.DataFrame([{"ticker": t, "action": "BUY", "amount": row.trade_value}
                         for t, row in rep[rep.trade_value > 0].iterrows()])
    sell_summary = (sells.assign(action="SELL", amount=-sells.proceeds)
                    [["ticker", "action", "amount", "lot_id", "gain", "term"]]) if len(sells) else pd.DataFrame()
    trades = pd.concat([sell_summary, buys], ignore_index=True)
    st = sells.loc[sells.term == "Short", "gain"].sum() if len(sells) else 0.0
    lt = sells.loc[sells.term == "Long", "gain"].sum() if len(sells) else 0.0
    # Netting: losses of one term offset gains of the other
    net_st, net_lt = st, lt
    if net_st < 0 < net_lt:
        net_lt, net_st = max(net_lt + net_st, 0), min(net_st + net_lt, 0)
    elif net_lt < 0 < net_st:
        net_st, net_lt = max(net_st + net_lt, 0), min(net_lt + net_st, 0)
    tax = max(net_st, 0) * rates.short_term + max(net_lt, 0) * rates.long_term
    return rep, trades, {"st_gain": st, "lt_gain": lt, "est_tax": tax}
