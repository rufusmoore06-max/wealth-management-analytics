"""
Price data loader shared by every project.

1. If a cached file exists in data/, use it (fast, works offline).
2. Otherwise download adjusted prices from Yahoo Finance with yfinance
   and save them to data/ for next time.
3. If the download fails (no internet), fall back to generated SAMPLE
   prices so the code still runs. Sample prices are NOT real market data;
   every chart made from them is stamped "SAMPLE DATA".
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

UNIVERSE = ["SPY", "EFA", "EEM", "VNQ", "AGG", "TLT", "GLD", "SHY"]
DEFAULT_START = "2005-01-01"

# Set to True whenever sample data had to be used, so charts can say so
USING_SAMPLE_DATA = False


def _cache_path(start: str) -> Path:
    return DATA_DIR / f"prices_{start}.csv"


def _download(tickers, start) -> pd.DataFrame:
    """Download adjusted closes. Yahoo sometimes throttles a batch request and
    returns empty columns for some tickers, so any ticker that comes back
    empty is retried on its own, with a pause between attempts."""
    import logging
    import time
    import yfinance as yf  # imported here so tests run without it
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)

    prices = pd.DataFrame()
    try:
        raw = yf.download(tickers, start=start, auto_adjust=True, progress=False, threads=False)
        if raw is not None and not raw.empty:
            prices = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
            if isinstance(prices, pd.Series):
                prices = prices.to_frame(tickers[0])
    except Exception:
        prices = pd.DataFrame()
    if not prices.empty:
        prices.index = pd.to_datetime(prices.index).tz_localize(None).normalize()

    for t in tickers:
        have = t in prices.columns and prices[t].notna().sum() > 100
        attempt = 0
        while not have and attempt < 4:
            time.sleep([1, 3, 8, 15][attempt])
            attempt += 1
            try:
                h = yf.Ticker(t).history(start=start, auto_adjust=True)
                if h is not None and not h.empty:
                    col = h["Close"].copy()
                    col.index = pd.to_datetime(col.index).tz_localize(None).normalize()
                    prices = prices.join(col.rename(t), how="outer") if t not in prices.columns \
                        else prices.drop(columns=t).join(col.rename(t), how="outer")
                    have = prices[t].notna().sum() > 100
            except Exception:
                pass
        if not have:
            raise RuntimeError(f"Yahoo Finance returned no prices for {t} after retries")
    return prices[tickers].sort_index().dropna(how="all")


def make_sample_prices(tickers=UNIVERSE, start=DEFAULT_START, end=None, seed=6) -> pd.DataFrame:
    """Generate realistic-looking daily prices with correlated assets and
    three stress periods (2008, 2020, 2022). For offline testing only."""
    end = end or pd.Timestamp.today().normalize()
    dates = pd.bdate_range(start, end)
    rng = np.random.default_rng(seed)
    params = {  # yearly drift, yearly volatility, equity beta
        "SPY": (0.10, 0.18, 1.0), "EFA": (0.06, 0.19, 0.9), "EEM": (0.07, 0.24, 1.1),
        "VNQ": (0.08, 0.25, 1.0), "AGG": (0.035, 0.05, -0.05), "TLT": (0.04, 0.14, -0.3),
        "GLD": (0.07, 0.16, 0.05), "SHY": (0.02, 0.015, -0.02),
    }
    n = len(dates)
    market = rng.standard_normal(n)
    # Stress windows: market falls hard; rates rise in 2022 (bonds fall too)
    stress = np.zeros(n)
    rate_shock = np.zeros(n)
    for a, b, size in [("2008-09-01", "2009-03-06", -0.0025), ("2020-02-20", "2020-03-23", -0.008)]:
        stress[(dates >= a) & (dates <= b)] = size
    mask22 = (dates >= "2022-01-03") & (dates <= "2022-10-14")
    stress[mask22] = -0.0007
    rate_shock[mask22] = -0.0009
    out = {}
    for t in tickers:
        mu, vol, beta = params.get(t, (0.05, 0.15, 0.5))
        dvol = vol / np.sqrt(252)
        own = rng.standard_normal(n)
        b = np.clip(beta, -1, 1)
        shock = b * market + np.sqrt(1 - b ** 2) * own
        r = mu / 252 - 0.5 * dvol ** 2 + dvol * shock
        r += stress * max(beta, 0)
        if t in ("AGG", "TLT", "SHY"):
            r += rate_shock * {"AGG": 1.2, "TLT": 3.2, "SHY": 0.3}[t]
        out[t] = 100 * np.exp(np.cumsum(r))
    return pd.DataFrame(out, index=dates)


def get_prices(tickers=None, start=DEFAULT_START, refresh=False, allow_sample=True) -> pd.DataFrame:
    """Daily adjusted close prices, one column per ticker."""
    global USING_SAMPLE_DATA
    tickers = list(tickers or UNIVERSE)
    cache = _cache_path(start)

    if cache.exists() and not refresh:
        prices = pd.read_csv(cache, index_col=0, parse_dates=True)
        complete = all(t in prices.columns and prices[t].notna().sum() > 100 for t in tickers)
        if complete:
            if "_SAMPLE" in prices.columns:
                USING_SAMPLE_DATA = True
            return prices[tickers]

    try:
        prices = _download(UNIVERSE if set(tickers) <= set(UNIVERSE) else tickers, start)
        prices.to_csv(cache)
        USING_SAMPLE_DATA = False
        return prices[tickers]
    except Exception as exc:  # no internet, Yahoo changed, etc.
        if not allow_sample:
            raise
        print(f"WARNING: could not download prices ({exc}).\n"
              "         Using generated SAMPLE data. Results are for testing only, "
              "not real market history.")
        USING_SAMPLE_DATA = True
        return make_sample_prices(tickers, start)


def monthly_returns(prices: pd.DataFrame, drop_partial: bool = True) -> pd.DataFrame:
    """Month-end simple returns. Drops the current month if it isn't over."""
    m = prices.resample("ME").last()
    if drop_partial and prices.index[-1] < m.index[-1] - pd.offsets.BDay(1):
        m = m.iloc[:-1]
    return m.pct_change(fill_method=None).dropna(how="all")


def stamp_if_sample(fig):
    """Write a warning on a matplotlib figure when sample data was used."""
    if USING_SAMPLE_DATA:
        fig.text(0.5, 0.5, "SAMPLE DATA - NOT REAL MARKET HISTORY", ha="center", va="center",
                 fontsize=22, color="red", alpha=0.25, rotation=25)
    return fig
