# S&P 500 Bear Market Model

This project fits curves to the 50-day moving average of the S&P 500 in 12 bear markets, from 1929 to 2022, and tests whether the patterns in those curves can estimate when a bear market bottoms. The curves describe past bear markets well. They do not predict new ones.

![Fitted curves for 12 bear markets](charts/all_12_models.png)

The full analysis is in [bear_market_analysis.ipynb](bear_market_analysis.ipynb), with its outputs saved, so you can read it here without running it.

## How it works

- A **death cross** is when the 50-day average falls below the 200-day average. A **golden cross** is when it rises back above. I measure each bear market from one to the other.
- A bear market here is a death cross that meets four conditions:
  1. The index falls at least 20% from its peak before the golden cross.
  2. The peak is within the past 250 market days (about a year) and is the highest close in 3 years.
  3. At least two calendar months separate the death and golden crosses.
  4. The lowest close comes on or after the day of the death cross.
- The code applies these to all 50 completed death crosses since 1929, and 12 meet them. I picked the 12 by hand first, then wrote the conditions to state what they have in common.
- The 50-day average is turned into a percent return since the death cross.
- Each bear market gets a fifth-degree polynomial, fitted by least squares. Its derivatives give the peak, the bottom and the inflection points.

## Main results

- Desmos and Python give the same 12 equations to five decimal places. r² runs from 0.84 (1946) to 0.98 (1966).
- A high r² is easy to get here. The 50-day average is smooth, so nearby points are almost the same number. It does not mean the model can predict.
- I predicted when the 50-day average would bottom in each bear market, using only the ones before it. The first three were only used to learn from, which leaves 9 predictions. Neither of my patterns beats a simple guess:

| Method | Average miss (market days) |
|---|---|
| Median of earlier bear markets | 143 |
| Average of earlier bear markets | 152 |
| My slope pattern | 253 |
| My peak pattern | 273 |

![Average miss for each method](charts/held_out_test.png)

- On hidden stretches in the middle of a bear market, the quintic missed by 3.78 percentage points and the cubic by 3.93. On the first and last stretches, the quintic missed by 42.30 and the cubic by 12.22. A fifth-degree curve is risky to extend past its data.

## What didn't work

- **Peak versus bottom.** With 7 models, the day of a model's peak (negative, because it is before the death cross) and the day of its bottom have r = -0.91. That leaves out 1973 and 2000, which I removed by hand as outliers. With all 9 models that have both a peak and a bottom, r = -0.42.
- **Slope versus bottom.** The fit has an r² of 0.65 with the 8 models I kept. With all 11 that have a bottom, it is worse than using the average.
- **A repeating cycle.** The best sine curve through the 12 bear market lengths has a period of about 25 years and an r² of 0.62. But 12% to 26% of random orders of the same lengths fit just as well, so I don't count it as a cycle.

  ![Bear market lengths and the best sine curve](charts/length_cycle.png)

## Limits

12 bear markets is a small sample. The four conditions can only be checked once a bear market is over, so they can't identify one as it starts. This is not a prediction tool or a trading strategy.

## How to run it

Tested with Python 3.12.

```
pip install -r requirements.txt
jupyter notebook bear_market_analysis.ipynb
```

`pytest` runs the tests. The notebook needs two data files, which you have to rebuild first.

## Data

The closing prices for the 12 bear markets came from [Henry Han's S&P 500 dataset on Kaggle](https://www.kaggle.com/datasets/henryhan117/sp-500-historical-data) and [Nasdaq](https://www.nasdaq.com/market-activity/index/spx/historical), checked against [Yahoo Finance](https://finance.yahoo.com/quote/%5EGSPC/history/). The full price history, used to apply the four conditions, came from Yahoo Finance.

The data files are not in this repo. Kaggle lists its dataset under an [open database license](http://opendatacommons.org/licenses/dbcl/1.0/), but that file ends in November 2020. I found no license that lets me share the Nasdaq or Yahoo Finance prices.

To rebuild them, save the daily S&P 500 closing prices from December 30, 1927 onward as `data/closes.csv`, with the columns `date` and `close`. Then run this from the main folder to make the second file:

```python
import pandas as pd

markets = {  # first day after the death cross, first row, last row (in market days)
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
p = pd.read_csv("data/closes.csv", parse_dates=["date"]).sort_values("date", ignore_index=True)
p["sma50"] = p.close.rolling(50).mean()
p["sma200"] = p.close.rolling(200).mean()

parts = []
for year, (cross, first, last) in markets.items():
    day0 = p.index[p.date == cross][0]
    g = p.loc[day0 + first : day0 + last].copy()
    g.insert(0, "bear_market", year)
    g["market_days_since_death_cross"] = range(first, last + 1)
    g["sma50_return_pct"] = (g.sma50 / p.sma50[day0] - 1) * 100
    parts.append(g)
pd.concat(parts).to_csv("data/bear_market_data.csv", index=False)
```

Vansh Chauhan
