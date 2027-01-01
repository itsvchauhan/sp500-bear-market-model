"""Small tests for the models, the backtest and the Trial 1 notebook. Run with: pytest"""
import ast
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import backtest as bt  # noqa: E402
import models as m  # noqa: E402


def notebook_functions():
    """Collect every function defined in the Trial 1 notebook, without running the notebook."""
    cells = json.loads((ROOT / "trial_1_quintic_models.ipynb").read_text(encoding="utf-8"))["cells"]
    names = {"np": np, "pd": pd}
    for cell in cells:
        if cell["cell_type"] == "code":
            tree = ast.parse("".join(cell["source"]))
            tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
            exec(compile(tree, "notebook", "exec"), names)
    return names


nb = notebook_functions()


def test_moving_average():
    result = nb["moving_average"]([1, 2, 3, 4], 2)
    assert np.isnan(result[0])
    assert list(result[1:]) == [1.5, 2.5, 3.5]


def test_crosses():
    death, golden = nb["find_crosses"]([3, 1, 1, 3], [2, 2, 2, 2], [-1, 0, 1, 2])
    assert (death, golden) == ([0], [2])


def test_percent_return_is_zero_on_day_zero():
    assert list(nb["percent_return"]([110, 100, 90], [-1, 0, 1])) == [10, 0, -10]


def test_sampling_rule():
    # peak on day -2, bottom on day 3, last day 4: go back 1 more day than the peak
    assert nb["sample_start"]([-3, -2, -1, 0, 1, 2, 3, 4], [1, 5, 2, 0, -1, -2, -9, -3]) == -3


def test_fit_recovers_a_known_curve():
    x = np.linspace(-1, 3, 50)
    true = [0.5, -1, 2, -3, 4, 0]
    assert np.allclose(nb["fit_curve"](x, np.polyval(true, x)), true)


def test_r_squared():
    assert nb["r_squared"]([1, 2, 3], [1, 2, 3]) == 1
    assert nb["r_squared"]([1, 2, 3], [2, 2, 2]) == 0


def test_turning_and_inflection_points():
    # x^3 - 3x has a maximum at -1, a minimum at 1 and an inflection at 0
    points = nb["turning_points"]([1, 0, -3, 0])
    assert [kind for _, kind in points] == ["max", "min"]
    assert np.allclose([x for x, _ in points], [-1, 1])
    assert np.allclose(nb["inflection_points"]([1, 0, -3, 0]), [0])


def test_leave_one_out_never_sees_the_hidden_row():
    table = pd.DataFrame({"bottom": [10.0, 20.0, 60.0]}, index=[1, 2, 3])
    guesses = nb["leave_one_out"](table, "bottom", nb["by_average"])
    assert list(guesses) == [40, 35, 15]


def test_earlier_only_never_sees_later_rows():
    table = pd.DataFrame({"bottom": [10.0, 20.0, 60.0, 5.0]}, index=[1, 2, 3, 4])
    guesses = nb["predict_from_earlier"](table, "bottom", nb["by_average"], first=2)
    assert list(guesses) == [15, 30]


def made_up_prices(low):
    """Prices rise to 200, fall to `low`, then rise again: one death cross and one golden cross."""
    path = np.concatenate([np.linspace(100, 200, 600), np.linspace(200, low, 200), np.linspace(low, 260, 500)])
    return pd.Series(path, index=pd.date_range("2000-01-03", periods=len(path), freq="B"))


def test_rule_accepts_a_40_percent_fall():
    result = nb["find_bear_markets"](made_up_prices(low=120))
    assert len(result) == 1
    assert result.iloc[0].all()


def test_rule_rejects_a_15_percent_fall():
    result = nb["find_bear_markets"](made_up_prices(low=170))
    assert len(result) == 1
    assert not result.iloc[0]["fall"]


def test_best_sine_finds_a_real_wave():
    t = np.linspace(0, 230, 12)
    wave = 3 + np.sin(2 * np.pi * t / (40 * 2.51))
    r2, period = nb["best_sine"](t, wave, np.arange(20, 101))
    assert r2[0] == pytest.approx(1)
    assert period[0] == 40


def prices(values):
    return pd.Series(np.asarray(values, float), index=pd.date_range("2020-01-01", periods=len(values), freq="B"))


def test_trade_happens_one_day_after_the_signal():
    # The signal turns to cash on day 2, the trade is at day 3's close, so day 4 is the first day out.
    close = prices([100, 110, 121, 133.1, 66.55, 66.55])
    signal = pd.Series([1, 1, 0, 0, 0, 0], index=close.index, dtype=float)
    result = bt.run_strategy(close, signal, cost=0)
    assert list(result.position) == [1, 1, 0, 0]
    assert np.allclose(result.strategy, [0.1, 0.1, 0, 0])


def test_future_prices_never_change_past_positions():
    rng = np.random.default_rng(0)
    close = prices(100 * np.cumprod(1 + rng.normal(0, 0.01, 600)))
    changed = close.copy()
    changed.iloc[400:] *= 3
    before, after = (bt.run_strategy(c, bt.cross_signal(c)).position for c in (close, changed))
    # A price on day 400 can first affect the position that earns day 402's return.
    assert before[: close.index[401]].equals(after[: close.index[401]])
    assert not before.equals(after)


def test_every_trade_pays_the_cost():
    close = prices([100] * 6)
    signal = pd.Series([1, 1, 0, 1, 1, 1], index=close.index, dtype=float)
    result = bt.run_strategy(close, signal, cost=0.01, lag=0)
    assert list(result.traded) == [1, 0, 1, 1, 0]
    assert (1 + result.strategy).prod() == pytest.approx(0.99**3)
    assert (1 + result["buy and hold"]).prod() == pytest.approx(0.99)


def test_always_holding_is_buy_and_hold():
    close = prices([100, 120, 90, 130, 125])
    result = bt.run_strategy(close, pd.Series(1.0, index=close.index))
    assert np.allclose(result.strategy, result["buy and hold"])


def test_cash_is_earned_only_while_out():
    close = prices([100] * 5)
    signal = pd.Series([1, 0, 0, 0, 0], index=close.index, dtype=float)
    result = bt.run_strategy(close, signal, cash_return=pd.Series(0.01, index=close.index), cost=0)
    assert np.allclose(result.strategy, [0, 0.01, 0.01])


def test_performance_measures():
    days = pd.to_datetime(["2020-01-01", "2021-01-01", "2022-01-01"])
    returns = pd.Series([0.0, 0.5, -0.5], index=days)
    result = bt.performance(returns, pd.Series(0.0, index=days))
    assert result["max drawdown"] == pytest.approx(-0.5)
    assert result["average drawdown"] == pytest.approx(-0.5 / 3)
    assert result["annualized return"] == pytest.approx(0.75**0.5 - 1, abs=1e-3)
    assert bt.drawdown(pd.Series([-0.2, 0.1])).min() == pytest.approx(-0.2)


def made_up_cycles():
    """Eight rises and falls of different lengths, so there are several death and golden crosses."""
    rng = np.random.default_rng(1)
    steps = np.concatenate([np.r_[np.full(300 + 20 * i, 0.002), np.full(150 + 10 * i, -0.003)] for i in range(8)])
    return prices(100 * np.cumprod(1 + steps + rng.normal(0, 0.002, len(steps))))


def test_slices_start_and_end_at_the_crosses():
    (day, end), = m.find_slices(made_up_prices(low=120))
    signal = bt.cross_signal(made_up_prices(low=120))
    assert signal.iloc[day - 1] == 1 and (signal.iloc[day:end] == 0).all() and signal.iloc[end] == 1


def test_dataset_measures_the_peak_slope_and_bottom():
    close = made_up_prices(low=120)
    row = m.make_dataset(close).iloc[0]
    day = m.find_slices(close)[0][0]
    peak, low = day - int(row["days since peak"]), day + int(row["bottom"])
    assert close.iloc[peak] == close.max() or close.iloc[peak] == close.iloc[:day].max()
    assert close.iloc[low] == close.iloc[day : day + int(row["length"]) + 1].min()
    assert row["slope"] == pytest.approx((close.iloc[day] / close.iloc[peak] - 1) * 1e4 / (day - peak))
    assert bool(row["bear market"])


def test_models_recover_known_patterns():
    slope = np.array([-5.0, -10.0, -20.0, -40.0])
    past = pd.DataFrame({"slope": slope, "steepest fall": -400 / slope, "bottom": -800 / slope, "days since peak": [20, 40, 60, 80]})
    now = {"slope": -16.0, "days since peak": 50}
    assert m.steepest_fall(past, now) == pytest.approx(25)
    assert m.slope_to_bottom(past, now) == pytest.approx(50)
    assert m.peak_to_bottom(past.assign(bottom=3 * past["days since peak"] + 7), now) == pytest.approx(157)


def test_half_cycle_predicts_half_of_a_real_wave():
    t = np.linspace(0, 23000, 30)
    wave = lambda t: 300 + 100 * np.sin(2 * np.pi * t / (40 * 251))
    past = pd.DataFrame({"days since 1929": t, "length": wave(t)})
    assert m.half_cycle(past, {"days since 1929": 24000}) == pytest.approx(wave(24000) / 2)


def test_system_uses_the_most_accurate_model_so_far():
    # The bottom is always 3 times the days since the peak, so model 3 is exact and must be chosen.
    rng = np.random.default_rng(3)
    past = pd.DataFrame({"slope": -rng.uniform(5, 30, 12), "days since peak": rng.integers(30, 200, 12),
                         "days since 1929": np.arange(12) * 500, "length": rng.integers(50, 300, 12), "steepest fall": rng.integers(0, 200, 12)})
    past["bottom"] = 3 * past["days since peak"]
    system = m.BestSoFar()
    assert system(past, {"slope": -10.0, "days since peak": 50, "days since 1929": 6000}) == pytest.approx(150)
    assert system.picks == ["3. Days since peak"]


def test_buys_back_after_the_predicted_wait():
    close = made_up_cycles()
    signal, table = bt.timed_signal(close, lambda past, now: 20, first=3)
    slices = m.find_slices(close)
    assert len(table) == len(slices) - 3 and (table["predicted bottom"] == 20).all()
    for day, _ in slices[3:]:
        assert (signal.iloc[day : day + 20] == 0).all() and signal.iloc[day + 20] == 1


@pytest.mark.parametrize("make_model", [lambda: m.steepest_fall, lambda: m.peak_to_bottom, lambda: m.BestSoFar(learn=3)])
def test_model_never_uses_future_prices(make_model):
    close = made_up_cycles()
    full = bt.timed_signal(close, make_model(), first=4)[0]
    for cut in range(900, len(close), 97):
        assert bt.timed_signal(close.iloc[:cut], make_model(), first=4)[0].equals(full.iloc[:cut])


@pytest.mark.skipif(not (ROOT / "data/bear_market_data.csv").exists(), reason="data file not in the repo")
def test_data_file():
    data = pd.read_csv(ROOT / "data/bear_market_data.csv")
    assert len(data) == 5679
    assert data.bear_market.nunique() == 12
    for _, g in data.groupby("bear_market"):
        assert (g.market_days_since_death_cross.diff().dropna() == 1).all()
        death, _ = nb["find_crosses"](g.sma50, g.sma200, g.market_days_since_death_cross)
        assert 0 in death


@pytest.mark.skipif(not (ROOT / "data/closes.csv").exists(), reason="data file not in the repo")
def test_rule_gives_exactly_the_12_bear_markets():
    closes = pd.read_csv(ROOT / "data/closes.csv", parse_dates=["date"]).set_index("date").close
    result = nb["find_bear_markets"](closes)
    assert list(result.index[result.all(axis=1)].strftime("%Y-%m-%d")) == [
        "1929-11-22", "1937-05-21", "1946-08-28", "1962-05-07", "1966-04-28", "1969-06-23",
        "1973-04-18", "1981-07-02", "1987-11-05", "2000-10-30", "2007-12-21", "2022-03-14"]
    data = m.make_dataset(closes)
    assert len(data) == 50
    assert list(data.index[data["bear market"]]) == list(result.index[result.all(axis=1)])
