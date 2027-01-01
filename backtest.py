"""Backtest the bottom-timing strategy against three benchmarks. Run with: python backtest.py

Rule: sell the S&P 500 at a death cross, then buy it back on the day the model predicts the bottom.
If the golden cross comes first, buy back then. Otherwise hold the index.
A signal uses closing prices up to that day. The trade happens one market day later, at the close.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from download_data import MARKETS

DATA = Path(__file__).resolve().parent / "data"
YEAR = 252          # market days in a year, used to annualize volatility
COST = 0.001        # 0.10% of the portfolio (an assumption), paid on every buy and every sell
LAG = 1             # market days between seeing a signal and trading on it
FIRST = 3           # bear markets to learn from before the first prediction
BEAR_DAYS = {pd.Timestamp(cross) for cross, _, _ in MARKETS.values()}    # day 0 of each bear market


def cross_signal(close, fast=50, slow=200):
    """1 to hold the index, 0 to hold cash, blank until the slow average exists."""
    fast_sma, slow_sma = close.rolling(fast).mean(), close.rolling(slow).mean()
    return (fast_sma > slow_sma).astype(float).where(slow_sma.notna())


def predict_from_peak(past, now):
    """The peak pattern: a straight line from the days since the 50-day average peaked to the days until the bottom."""
    line = np.polyfit(past["days since 50SMA peak"], past["bottom"], 1)
    return np.polyval(line, now["days since 50SMA peak"])


def predict_median(past, now):
    """Benchmark: guess the median of the earlier bear markets."""
    return past["bottom"].median()


def timed_signal(close, predict=predict_from_peak, bear_days=BEAR_DAYS, inputs=None, target=None):
    """Sell at each death cross and buy back at the predicted bottom, or at the golden cross if that comes first.

    Returns the signal and one row per death cross. Each prediction learns only from bear markets that had already
    ended. Until there are enough of them, the signal waits for the golden cross.
    `inputs` is the series that the peak and slope are measured on, and `target` is the series whose lowest day is
    predicted. Both are the 50-day average unless given.
    """
    signal, sma50 = cross_signal(close), close.rolling(50).mean()
    inputs, target = sma50 if inputs is None else inputs, sma50 if target is None else target
    change = signal.dropna().diff()
    death = [close.index.get_loc(day) for day in change.index[change == -1]]
    golden = [close.index.get_loc(day) for day in change.index[change == 1]]
    past, rows = pd.DataFrame(), {}
    for day in death:
        end = next((g for g in golden if g > day), len(close))
        before = inputs.iloc[max(0, day - 250) : day]
        now = {"year": close.index[day].year, "days after 1929": day - death[0],
               "days since 50SMA peak": day - close.index.get_loc(before.idxmax()),
               "recent slope": (1 - inputs.iloc[day - 10] / inputs.iloc[day]) * 1000}
        wait = np.nan
        if len(past) >= FIRST:
            # A bottom predicted in the past means it is already over, so the strategy does not sell.
            wait = max(0, round(predict(past, now)))
            signal.iloc[min(day + wait, end) : end] = 1
        rows[close.index[day]] = {"wait": wait, "days to golden cross": end - day}
        if close.index[day] in bear_days and end < len(close):    # used only once this bear market is over
            bottom = int(np.argmin(target.iloc[day : end + 1]))
            past = pd.concat([past, pd.DataFrame([now | {"bottom": bottom, "length": end - day}])], ignore_index=True)
    return signal, pd.DataFrame(rows).T


def first_prediction_day(close, bear_days=BEAR_DAYS):
    """The golden cross that ends the third bear market. Before it, the model has too little to learn from."""
    change = cross_signal(close).dropna().diff()
    last = sorted(bear_days)[FIRST - 1]
    return next(day for day in change.index[change == 1] if day > last)


def run_strategy(close, signal, cash_return=None, cost=COST, lag=LAG):
    """Daily returns, after costs, of following `signal`.

    A signal on day t is traded at the close of day t + lag, so the first return it can earn is on day t + lag + 1.
    Both the strategy and buy-and-hold start on the first day the strategy can hold a position.
    """
    market = close.pct_change()
    cash = pd.Series(0.0, index=close.index) if cash_return is None else cash_return.reindex(close.index).fillna(0)
    position = signal.shift(lag + 1)
    start = position.first_valid_index()
    market, cash, position = market[start:], cash[start:], position[start:]
    # The trade happens at the close before the position's first return, so its cost comes off that return.
    # The first purchase is charged too, and buy-and-hold pays it as well.
    traded = position.diff().abs().fillna(position.iloc[0])
    gross = position * market + (1 - position) * cash
    hold_cost = pd.Series(0.0, index=market.index)
    hold_cost.iloc[0] = cost
    return pd.DataFrame({"strategy": (1 - traded * cost) * (1 + gross) - 1,
                         "buy and hold": (1 - hold_cost) * (1 + market) - 1,
                         "position": position, "traded": traded, "cash": cash})


def drawdown(returns):
    """How far the portfolio is below its highest value so far, starting value included."""
    value = (1 + returns).cumprod()
    return value / value.cummax().clip(lower=1) - 1


def performance(returns, cash):
    """Annualized return (CAGR), volatility, Sharpe ratio (on the return above cash) and maximum drawdown of daily returns."""
    years = (returns.index[-1] - returns.index[0]).days / 365.25
    extra = returns - cash
    return {"annualized return": (1 + returns).prod() ** (1 / years) - 1,
            "volatility": returns.std() * np.sqrt(YEAR),
            "Sharpe": extra.mean() / extra.std() * np.sqrt(YEAR),
            "max drawdown": drawdown(returns).min()}


def compare(close, signals, cash_return=None, **settings):
    """One row for each named signal, and one for buy-and-hold, over the same days."""
    rows = {}
    for name, signal in signals.items():
        result = run_strategy(close, signal.reindex(close.index), cash_return, **settings)
        rows[name] = performance(result.strategy, result.cash) | {
            "time in market": result.position.mean(), "trades": result.traded.sum()}
    rows["Buy and hold"] = performance(result["buy and hold"], result.cash) | {"time in market": 1, "trades": 1}
    return pd.DataFrame(rows).T


def load(name):
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"]).set_index("date").close


def daily_cash_return(treasury_bill, days):
    """Daily return on cash, from the yearly Treasury bill rate known the day before."""
    return treasury_bill.reindex(days).ffill().shift(1) / 100 / YEAR


def show(table):
    """Format a results table for reading."""
    styles = {"annualized return": "{:.1%}", "volatility": "{:.1%}", "Sharpe": "{:.2f}", "max drawdown": "{:.1%}",
              "time in market": "{:.0%}", "trades": "{:.0f}"}
    return pd.DataFrame({c: table[c].map(styles[c].format) for c in table.columns})


if __name__ == "__main__":
    closes, total_return, bills = load("closes"), load("total_return"), load("treasury_bill")
    signals = {"Strategy (predicted bottom)": timed_signal(closes)[0],
               "Simple crossover (golden cross)": cross_signal(closes),
               "Median guess": timed_signal(closes, predict_median)[0]}
    start = first_prediction_day(closes)
    print(f"Price index since {start:%B %Y}, no dividends, cash earns nothing")
    print(show(compare(closes[start:], signals)).to_string())
    print("\nDividends reinvested since 1988, cash earns the Treasury bill rate")
    print(show(compare(total_return, signals, daily_cash_return(bills, total_return.index))).to_string())
