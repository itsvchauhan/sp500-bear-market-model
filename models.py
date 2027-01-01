"""Slice the S&P 500 at its death crosses, build one row of data for each slice, and predict when the price will bottom.

Each model takes `past` (one row for each earlier death cross) and `now` (facts known on the day of the new one), and
returns a number of market days from the death cross to the predicted bottom.
"""
import numpy as np
import pandas as pd

PEAK_WINDOW = 250    # market days (about a year) to look back for the peak
FALL = 20            # market days used to measure the steepest fall


# 1. Slice with the moving averages

def cross_signal(close, fast=50, slow=200):
    """1 while the fast average is above the slow one, 0 while it is below, blank until the slow one exists."""
    fast_sma, slow_sma = close.rolling(fast).mean(), close.rolling(slow).mean()
    return (fast_sma > slow_sma).astype(float).where(slow_sma.notna())


def find_slices(close):
    """(death cross, golden cross) as row numbers. The last golden cross is None if it has not happened yet."""
    change = cross_signal(close).dropna().diff()
    death = [close.index.get_loc(day) for day in change.index[change == -1]]
    golden = [close.index.get_loc(day) for day in change.index[change == 1]]
    return [(day, next((g for g in golden if g > day), None)) for day in death]


def is_bear_market(close, day, end):
    """True if a slice meets the four conditions. Only known once the slice is over."""
    first = max(0, day - PEAK_WINDOW)
    peak = first + int(np.argmax(close.iloc[first : day + 1]))
    low = peak + int(np.argmin(close.iloc[peak : end + 1]))
    peak_date, cross_date, end_date = close.index[[peak, day, end]]
    return bool(close.iloc[low] <= close.iloc[peak] * 0.8                                        # fell at least 20%
                and close.iloc[peak] == close[peak_date - pd.DateOffset(years=3) : peak_date].max()    # from a 3-year high
                and end_date >= cross_date + pd.DateOffset(months=2)                             # lasted 2 months
                and low >= day)                                                                  # low after the cross


# 2. Create the dataset

def known_on_day(close, day, first_cross):
    """What an investor knows at the close on the day of a death cross."""
    before = close.iloc[max(0, day - PEAK_WINDOW) : day]
    since_peak = day - close.index.get_loc(before.idxmax())
    return {"days since 1929": day - first_cross,
            "days since peak": since_peak,
            "slope": (close.iloc[day] / before.max() - 1) * 100 / since_peak * 100}    # % per 100 market days


def known_after(close, day, end):
    """What is only known at the golden cross. Every value is in market days from the death cross."""
    fall = close.pct_change(FALL).iloc[day : end + 1]
    return {"steepest fall": int(np.argmin(fall)) - FALL // 2,      # the middle of the worst 20-day fall
            "bottom": int(np.argmin(close.iloc[day : end + 1])),
            "length": end - day,
            "bear market": is_bear_market(close, day, end)}


def make_dataset(close):
    """One row for each completed slice, labelled with the date of its death cross."""
    slices = find_slices(close)
    return pd.DataFrame({close.index[day]: known_on_day(close, day, slices[0][0]) | known_after(close, day, end)
                         for day, end in slices if end is not None}).T.infer_objects()


# 3. The four models, and the simple guess to beat

def fit_rational(x, y):
    """Least-squares k for y = k / x."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return (y / x).sum() / (1 / x**2).sum()


def fit_sine(t, y, periods=np.linspace(20, 100, 161)):
    """Best sine wave over the given periods, in years. Returns (r², period, function)."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    best = (-np.inf, None, None)
    for period in periods:
        def waves(t, period=period):
            angle = 2 * np.pi * np.asarray(t, float) / (period * 251)      # 251 market days a year
            return np.column_stack([np.sin(angle), np.cos(angle), np.ones_like(angle)])
        weights = np.linalg.lstsq(waves(t), y, rcond=None)[0]
        r2 = 1 - ((y - waves(t) @ weights) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        if r2 > best[0]:
            best = (r2, period, lambda t, waves=waves, weights=weights: waves(t) @ weights)
    return best


def steepest_fall(past, now):
    """Model 1: the slope since the peak gives the day of the steepest fall, k / slope."""
    return fit_rational(past["slope"], past["steepest fall"]) / now["slope"]


def slope_to_bottom(past, now):
    """Model 2: the slope since the peak gives the day of the bottom, k / slope."""
    return fit_rational(past["slope"], past["bottom"]) / now["slope"]


def peak_to_bottom(past, now):
    """Model 3: a straight line from the days since the peak to the day of the bottom."""
    return np.polyval(np.polyfit(past["days since peak"], past["bottom"], 1), now["days since peak"])


def half_cycle(past, now):
    """Model 4: a sine wave gives the length from the date, and the bottom is taken as halfway."""
    return fit_sine(past["days since 1929"], past["length"])[2]([now["days since 1929"]])[0] / 2


def median_guess(past, now):
    """The simple guess: the median bottom so far."""
    return past["bottom"].median()


MODELS = {"1. Steepest fall": steepest_fall, "2. Slope to bottom": slope_to_bottom,
          "3. Days since peak": peak_to_bottom, "4. Half the cycle": half_cycle}


class BestSoFar:
    """The strategy's model: score all four on the slices that are already over, then use the most accurate one.

    Each past slice is predicted using only the slices before it. Make a new one for each run, because it remembers
    the misses it has already worked out.
    """

    def __init__(self, learn=5):
        self.learn, self.misses, self.picks = learn, [], []

    def __call__(self, past, now):
        for i in range(self.learn + len(self.misses), len(past)):
            before, then = past.iloc[:i], past.iloc[i]
            self.misses.append({name: abs(max(0, predict(before, then)) - then["bottom"]) for name, predict in MODELS.items()})
        best = pd.DataFrame(self.misses).mean().idxmin()
        self.picks.append(best)
        return MODELS[best](past, now)
