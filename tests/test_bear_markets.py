"""Small tests for the functions defined in the notebook. Run with: pytest"""
import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def notebook_functions():
    """Collect every function defined in the notebook, without running the notebook."""
    cells = json.loads((ROOT / "bear_market_analysis.ipynb").read_text(encoding="utf-8"))["cells"]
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
