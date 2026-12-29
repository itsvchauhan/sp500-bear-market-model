<p align="center">
  <img src="docs/animations/banner.svg" alt="The 50-day average of the S&P 500 in 12 bear markets from 1929 to 2022, each with its fitted curve" width="100%">
</p>

**A study of the shape of 12 S&P 500 bear markets, from 1929 to 2022.** I fitted a curve to the 50-day average of each one, used calculus to find its peak, steepest fall and bottom, then tested whether those patterns could work as a signal for when a bear market ends.

The curves describe past bear markets well, but they don't predict new ones. I treat this as a learning project in quant research: turning an idea into a signal, testing it fairly and being honest about the result.

**Jump to:** [How it works](#how-it-works) · [Does it work as a signal?](#does-it-work-as-a-signal) · [What I learned](#what-i-learned) · [What I'd improve](#what-id-improve) · [Run it](#run-it)

---

## How it works

### 1. Find the bear markets

<img src="docs/animations/crosses.svg" alt="In the 2007 bear market the 50-day average fell below the 200-day average on December 21, 2007 and rose back above it on June 23, 2009, 377 market days later" width="100%">

Each bear market runs from its **death cross**, when the 50-day average falls below the 200-day, to its **golden cross**, when it rises back above. I picked 12 by hand, then wrote four rules that state what they have in common. Of the 50 completed death crosses since 1929, exactly those 12 pass.

<details>
<summary>The four rules</summary>

1. The index falls at least 20% from its peak before the golden cross.
2. The peak is within the past 250 market days (about a year) and is the highest close in 3 years.
3. At least two calendar months separate the death and golden crosses.
4. The lowest close comes on or after the day of the death cross.

</details>

### 2. Fit a curve to each one

<img src="docs/animations/fit.svg" alt="Curves fitted to the 2007 bear market: a straight line has an r squared of 0.81, a cubic 0.95 and a quintic 0.98" width="100%">

The 50-day average becomes a percent return since the death cross, so a crash in 1929 can be compared with one in 2022. Each bear market then gets a fifth-degree polynomial, fitted by least squares. I first did this in Desmos, and Python gives the same 12 equations to five decimal places.

### 3. Use calculus to read the curve

<img src="docs/animations/derivatives.svg" alt="A tangent line slides along the 2007 fitted curve. It is flat at the peak, 86 market days before the death cross, steepest 238 days after it, and flat again at the bottom, 328 days after it" width="100%">

The first derivative finds the peak and the bottom, and the second finds where the fall is steepest. For 2007, the curve bottoms on day 328. The real 50-day average bottomed on day 326.

### All 12 models

<img src="charts/all_12_models.png" alt="Fitted curves for all 12 bear markets, with r squared from 0.84 in 1946 to 0.98 in 1966, 1973 and 2007" width="100%">

r² runs from 0.84 to 0.98. That sounds strong, but a 50-day average is smooth, so a high r² is easy to get and doesn't mean the model can predict.

---

## Does it work as a signal?

**No.** I predicted each bottom using only the bear markets that came before it, which leaves 9 predictions. My two patterns missed by 253 and 273 market days on average. Guessing the median of the earlier bear markets missed by 143.

The full tests are in the [notebook](bear_market_analysis.ipynb).

## What I learned

- **Fitting isn't predicting.** A curve drawn through a finished bear market already knows where the bottom is. An investor on the day of the death cross doesn't.
- **Removing outliers can create a pattern.** The link between peak and bottom looked strong with 7 models (r = -0.91). With all 9 that have both points, it fell to -0.42.
- **More flexible isn't better.** The quintic fits best, but on hidden stretches at either end it missed by 42.30 percentage points, against 12.22 for a cubic.
- **Check patterns against chance.** Bear market lengths seemed to follow a 25-year cycle, but 12% to 26% of random orders fit just as well.
- **Always have a baseline.** Without the simple guess to compare against, I wouldn't know the signal was weak.

## What I'd improve

- **More data.** 12 bear markets is a small sample. Running the same rules on other countries' indexes would add more.
- **Better inputs.** Use only what is known on the day, such as volatility, how far the index has already fallen, interest rates and credit spreads.
- **A better question.** Estimate the chance that the bottom comes within the next few months, instead of naming one day.
- **Simpler models.** Start with fewer parameters, and add more only if they help on data the model hasn't seen.

---

## Run it

Everything is in [`bear_market_analysis.ipynb`](bear_market_analysis.ipynb), with its outputs saved, so you can read it on GitHub without running anything.

To run it yourself (tested with Python 3.12):

```
pip install -r requirements.txt
jupyter notebook bear_market_analysis.ipynb
```

`pytest` runs the tests. The notebook needs two data files, which you have to rebuild first.

<details>
<summary>Data sources and how to rebuild the files</summary>
<br>

The closing prices for the 12 bear markets came from [Henry Han's S&P 500 dataset on Kaggle](https://www.kaggle.com/datasets/henryhan117/sp-500-historical-data) and [Nasdaq](https://www.nasdaq.com/market-activity/index/spx/historical), checked against [Yahoo Finance](https://finance.yahoo.com/quote/%5EGSPC/history/). The full price history, used to apply the four rules, came from Yahoo Finance.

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

</details>

## Built with

Python, pandas, NumPy, Matplotlib and Jupyter. First done in Excel and Desmos for a math report, then rebuilt in Python to check it.

This is not a prediction tool or a trading strategy.

Vansh Chauhan
