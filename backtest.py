"""Backtest the death cross strategy against buy-and-hold. Run with: python backtest.py

Rule: hold the S&P 500 while its 50-day average is above its 200-day average, and hold cash otherwise.
A signal uses closing prices up to that day. The trade happens one market day later, at the close.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
YEAR = 252          # market days in a year, used to annualize volatility
COST = 0.001        # 0.10% of the portfolio (an assumption), paid on every buy and every sell
LAG = 1             # market days between seeing a signal and trading on it


def cross_signal(close, fast=50, slow=200):
    """1 to hold the index, 0 to hold cash, blank until the slow average exists."""
    fast_sma, slow_sma = close.rolling(fast).mean(), close.rolling(slow).mean()
    return (fast_sma > slow_sma).astype(float).where(slow_sma.notna())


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


def compare(close, signal, cash_return=None, **settings):
    """Performance of the strategy beside buy-and-hold, over the same days."""
    result = run_strategy(close, signal, cash_return, **settings)
    table = pd.DataFrame({name: performance(result[name], result.cash) for name in ["strategy", "buy and hold"]}).T
    table["time in market"] = [result.position.mean(), 1.0]
    table["trades"] = [int(result.traded.sum()), 1]
    return table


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
    signal = cross_signal(closes)
    print("Price index since 1928, no dividends, cash earns nothing")
    print(show(compare(closes, signal)).to_string())
    print("\nDividends reinvested since 1988, cash earns the Treasury bill rate")
    cash = daily_cash_return(bills, total_return.index)
    print(show(compare(total_return, signal.reindex(total_return.index), cash)).to_string())
