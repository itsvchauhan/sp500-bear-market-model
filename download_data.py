"""Download the price data and rebuild the files in data/. Run with: python download_data.py

The files are not in the repo because Yahoo Finance prices are not mine to share.
"""
import json
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
LAST_DAY = "2026-12-28"    # fixed, so everyone gets the same results. Change it to add newer prices.
SERIES = {                 # file name: Yahoo Finance symbol
    "closes": "%5EGSPC",           # S&P 500 price index, from December 1927
    "total_return": "%5ESP500TR",  # S&P 500 with dividends reinvested, from January 1988
    "treasury_bill": "%5EIRX",     # 13-week Treasury bill rate in percent a year, from January 1960
}
MARKETS = {  # first day after the death cross, first row, last row (in market days)
    1929: ("1929-11-22", -88, 707),
    1937: ("1937-05-21", -73, 297),
    1946: ("1946-08-28", -134, 284),
    1962: ("1962-05-07", -175, 166),
    1966: ("1966-04-28", -113, 194),
    1969: ("1969-06-23", -181, 338),
    1973: ("1973-04-18", -141, 475),
    1981: ("1981-07-02", -140, 313),
    1987: ("1987-11-05", -147, 162),
    2000: ("2000-10-30", -58, 634),
    2007: ("2007-12-21", -157, 378),
    2022: ("2022-03-14", -88, 224),
}


def download(symbol):
    """Daily closes from December 30, 1927 (or the first day Yahoo has) to LAST_DAY."""
    end = int(pd.Timestamp(LAST_DAY, tz="UTC").timestamp()) + 2 * 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1=-1325583000&period2={end}&interval=1d"
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as reply:
        result = json.load(reply)["chart"]["result"][0]
    dates = pd.to_datetime(pd.Series(result["timestamp"]), unit="s", utc=True).dt.tz_convert("America/New_York")
    table = pd.DataFrame({"date": dates.dt.strftime("%Y-%m-%d"), "close": result["indicators"]["quote"][0]["close"]})
    table = table.dropna().drop_duplicates("date")
    return table[table.date <= LAST_DAY]


def bear_market_rows(closes):
    """One row per market day for each of the 12 bear markets."""
    p = closes.assign(date=pd.to_datetime(closes.date)).sort_values("date", ignore_index=True)
    p["sma50"] = p.close.rolling(50).mean()
    p["sma200"] = p.close.rolling(200).mean()
    parts = []
    for year, (cross, first, last) in MARKETS.items():
        day0 = p.index[p.date == cross][0]
        g = p.loc[day0 + first : day0 + last].copy()
        g.insert(0, "bear_market", year)
        g["market_days_since_death_cross"] = range(first, last + 1)
        g["sma50_return_pct"] = (g.sma50 / p.sma50[day0] - 1) * 100
        parts.append(g)
    return pd.concat(parts)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for name, symbol in SERIES.items():
        table = download(symbol)
        table["close"] = table.close.round(3 if name == "treasury_bill" else 2)
        table.to_csv(DATA / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(table):,} days, {table.date.iloc[0]} to {table.date.iloc[-1]}")
        if name == "closes":
            rows = bear_market_rows(table)
            rows.to_csv(DATA / "bear_market_data.csv", index=False)
            print(f"bear_market_data.csv: {len(rows):,} rows")
