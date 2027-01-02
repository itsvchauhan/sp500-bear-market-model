"""Backtest a strategy that sells at a death cross and buys back at a predicted bottom. Run with: python backtest.py

Rule: sell the S&P 500 at a death cross, then buy it back on the predicted day of the bottom. The prediction comes
from the best of the four models, scored using only the past. That was the steepest fall at every death cross.
If the golden cross comes first, buy back then. Otherwise hold the index.
A signal uses closing prices up to that day. The trade happens one market day later, at the close.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from models import MODELS, BestSoFar, cross_signal, find_slices, known_after, known_on_day, median_guess

DATA = Path(__file__).resolve().parent / "data"
YEAR = 252          # market days in a year, used to annualize volatility
COST = 0.001        # 0.10% of the portfolio (an assumption), paid on every buy and every sell
LAG = 1             # market days between seeing a signal and trading on it
FIRST = 10          # completed death crosses to learn from before the first prediction


def timed_signal(close, predict, first=FIRST, learn_from=None):
    """Sell at each death cross and buy back at the predicted bottom, or at the golden cross if that comes first.

    Returns the signal and one row for each prediction. A prediction learns only from slices that had already ended.
    Before the first one, the signal waits for the golden cross. `learn_from` can keep only some of the past slices.
    """
    signal, slices = cross_signal(close), find_slices(close)
    past, rows = [], {}
    for day, end in slices:
        now = known_on_day(close, day, slices[0][0])
        stop = len(close) if end is None else end
        if len(past) >= first:
            table = pd.DataFrame(past)
            if learn_from is not None:
                table = table[learn_from(table)]
            # A bottom predicted in the past means it is already over, so the strategy does not sell.
            wait = max(0, round(predict(table, now)))
            signal.iloc[min(day + wait, stop) : stop] = 1
            rows[close.index[day]] = {"predicted bottom": wait, "golden cross": stop - day}
        if end is not None:
            past.append(now | known_after(close, day, end))
    return signal, pd.DataFrame(rows).T


def first_trading_day(close, first=FIRST):
    """The golden cross that ends the last slice used only for learning."""
    return close.index[find_slices(close)[first - 1][1]]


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
    """Annualized return (CAGR), volatility, Sharpe ratio (on the return above cash), and maximum and average drawdown.

    The average drawdown counts every day, and a day at a new high counts as 0.
    """
    years = (returns.index[-1] - returns.index[0]).days / 365.25
    extra = returns - cash
    return {"annualized return": (1 + returns).prod() ** (1 / years) - 1,
            "volatility": returns.std() * np.sqrt(YEAR),
            "Sharpe": extra.mean() / extra.std() * np.sqrt(YEAR),
            "max drawdown": drawdown(returns).min(),
            "average drawdown": drawdown(returns).mean()}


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
              "average drawdown": "{:.1%}",
              "time in market": "{:.0%}", "trades": "{:.0f}"}
    return pd.DataFrame({c: table[c].map(styles[c].format) for c in table.columns})


if __name__ == "__main__":
    closes, total_return, bills = load("closes"), load("total_return"), load("treasury_bill")
    signals = {"Strategy, all 50 death crosses": timed_signal(closes, BestSoFar())[0],
               "Strategy, 12 bear markets": timed_signal(closes, BestSoFar(learn=2), learn_from=lambda past: past["bear market"])[0]}
    signals |= {name: timed_signal(closes, predict)[0] for name, predict in MODELS.items()}
    signals |= {"Median guess": timed_signal(closes, median_guess)[0], "Cross-only": cross_signal(closes)}
    start = first_trading_day(closes)
    print(f"Price index since {start:%B %Y}, no dividends, cash earns nothing")
    print(show(compare(closes[start:], signals)).to_string())
    print("\nDividends reinvested since 1988, cash earns the Treasury bill rate")
    print(show(compare(total_return, signals, daily_cash_return(bills, total_return.index))).to_string())
